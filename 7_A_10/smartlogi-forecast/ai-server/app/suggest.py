"""8 · 9회차: 발주 제안 생성과 승인."""
from datetime import date, datetime, timedelta

from app.config import HOLDING_COST_RATE, ORDER_COST
from app.db import fetch_all, fetch_one, upsert
from app.errors import SkuNotFound, SuggestionNotFound
from app.inventory import (available_stock, demand_sigma, eoq, order_quantity,
                           reorder_point, safety_stock, service_level_of)
from app.loader import daily_demand, get_sku, list_active_skus


def suggest_orders(db, base_date, skus: list | None = None) -> list:
    """가용재고가 ROP 아래면 발주를 제안합니다."""
    codes = skus or list_active_skus(db)
    out = []
    for code in codes:
        sku = get_sku(db, code)
        d = daily_demand(db, code, base_date)
        if d <= 0:
            continue

        sigma = demand_sigma(db, code)
        sl = service_level_of(sku["grade"])
        ss = safety_stock(sigma, int(sku["lead_days"]), sl)
        rop = reorder_point(d, int(sku["lead_days"]), ss)

        stock = available_stock(db, code)
        if stock["available"] >= rop:
            continue

        holding = float(sku["unit_price"]) * HOLDING_COST_RATE
        q_eoq = eoq(d * 365, ORDER_COST, holding)
        qty = order_quantity(q_eoq, int(sku["moq"]), int(sku["pack_size"]))

        out.append(dict(
            base_date=str(base_date), sku_code=code,
            on_hand=int(stock["on_hand"]), available=int(stock["available"]),
            rop=round(rop, 2), safety_stock=round(ss, 2),
            suggest_qty=qty, final_qty=None, adjust_reason=None,
            approved_by=None, approved_at=None,
        ))
    return out


def save_suggestions(db, rows: list) -> int:
    """이미 승인된 제안은 덮어쓰지 않습니다 (승인 기록 · 중복 발주 방지)."""
    if not rows:
        return 0
    approved = {r["sku_code"] for r in fetch_all(db, """
        SELECT sku_code FROM order_suggestion
        WHERE base_date = :d AND approved_at IS NOT NULL""", d=str(rows[0]["base_date"]))}
    rows = [r for r in rows if r["sku_code"] not in approved]
    return upsert(db, "order_suggestion", rows, ["base_date", "sku_code"]) if rows else 0


def expected_arrival(db, order_date, lead_days: int) -> date:
    """9회차: 주말·공휴일을 건너뛴 영업일 기준 입고 예정일."""
    d = date.fromisoformat(str(order_date))
    remain = int(lead_days)
    while remain > 0:
        d += timedelta(days=1)
        row = fetch_one(db, "SELECT is_workday FROM calendar WHERE cal_date = :d", d=str(d))
        workday = int(row["is_workday"]) if row else (0 if d.weekday() >= 5 else 1)
        if workday:
            remain -= 1
    return d


def next_po_no(db, order_date) -> str:
    prefix = f"PO-{str(order_date).replace('-', '')}"
    row = fetch_one(db, "SELECT COUNT(*) AS c FROM purchase_order WHERE order_date = :d",
                    d=str(order_date))
    return f"{prefix}-{int(row['c']) + 1:04d}"


def approve(db, base_date, sku_code: str, final_qty: int,
            reason: str | None = None, user: str = "trainee") -> dict:
    """제안을 승인해 발주서를 만듭니다. 중복 승인은 막습니다."""
    sug = fetch_one(db, """
        SELECT * FROM order_suggestion WHERE base_date = :d AND sku_code = :s
    """, d=str(base_date), s=sku_code)
    if sug is None:
        get_sku(db, sku_code)                            # 없는 품목이면 SKU_NOT_FOUND
        raise SuggestionNotFound(sku_code, base_date)    # 품목은 있지만 제안이 없음
    if sug.get("approved_at"):
        from app.errors import ForecastError

        class AlreadyApproved(ForecastError):
            status_code, code = 409, "ALREADY_APPROVED"
            message = "이미 승인된 제안입니다"
        raise AlreadyApproved()

    sku = get_sku(db, sku_code)
    po_no = next_po_no(db, base_date)
    exp = expected_arrival(db, base_date, int(sku["lead_days"]))
    now = datetime.now().isoformat(timespec="seconds")

    upsert(db, "purchase_order", [dict(
        po_no=po_no, sku_code=sku_code, vendor_code=sku["vendor_code"],
        order_qty=int(final_qty), received_qty=0,
        order_date=str(base_date), expected_date=str(exp),
        status="ORDERED", suggest_qty=int(sug["suggest_qty"]),
        created_by=user, created_at=now,
    )], ["po_no"])

    upsert(db, "order_suggestion", [dict(
        base_date=str(base_date), sku_code=sku_code,
        on_hand=sug["on_hand"], available=sug["available"], rop=sug["rop"],
        safety_stock=sug["safety_stock"], suggest_qty=sug["suggest_qty"],
        final_qty=int(final_qty), adjust_reason=reason,
        approved_by=user, approved_at=now,
    )], ["base_date", "sku_code"])

    return {"poNo": po_no, "skuCode": sku_code, "orderQty": int(final_qty),
            "expectedDate": str(exp), "status": "ORDERED"}


def accept_rate(db, date_from, date_to) -> float:
    """9회차: 제안 수용률 = 조정 없이 승인된 비율."""
    row = fetch_one(db, """
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN final_qty = suggest_qty THEN 1 ELSE 0 END) AS same
        FROM   order_suggestion
        WHERE  base_date BETWEEN :f AND :t AND approved_at IS NOT NULL
    """, f=str(date_from), t=str(date_to))
    if not row or not row["total"]:
        return 0.0
    return round(float(row["same"] or 0) / float(row["total"]) * 100, 1)
