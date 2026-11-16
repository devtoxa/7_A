"""8회차: 안전재고 · 재주문점 · EOQ · 발주량."""
import math

import numpy as np
from scipy.stats import norm

from app.config import (HOLDING_COST_RATE, MIN_SAMPLE_FOR_METRIC, ORDER_COST,
                        SERVICE_LEVEL_BY_GRADE)
from app.db import fetch_all, fetch_one


# --- 기본 계산식 -------------------------------------------------------
def z_value(service_level: float) -> float:
    return float(norm.ppf(service_level))


def safety_stock(sigma_d: float, lead_days: int, service_level: float,
                 daily_demand: float | None = None, sigma_lead: float = 0.0) -> float:
    """안전재고 = Z × √( L×σ² + d²×σL² )"""
    z = z_value(service_level)
    var = lead_days * sigma_d ** 2
    if sigma_lead and daily_demand:
        var += (daily_demand ** 2) * (sigma_lead ** 2)
    return float(z * math.sqrt(max(var, 0.0)))


def reorder_point(daily_demand: float, lead_days: int, ss: float) -> float:
    return float(daily_demand * lead_days + ss)


def eoq(annual_demand: float, order_cost: float = ORDER_COST,
        holding_cost: float = 1.0) -> float:
    if holding_cost <= 0:
        raise ValueError("보관 비용은 0보다 커야 합니다")
    return float(math.sqrt(2 * annual_demand * order_cost / holding_cost))


def order_quantity(eoq_qty: float, moq: int, pack_size: int,
                   max_qty: float | None = None) -> int:
    qty = max(eoq_qty, float(moq))
    pack = max(int(pack_size), 1)
    qty = math.ceil(qty / pack) * pack                 # 포장 단위로 올림
    if max_qty is not None:
        qty = min(qty, (int(max_qty) // pack) * pack)  # 상한은 내림
    return int(max(qty, pack))


# --- DB 연동 -----------------------------------------------------------
def demand_sigma(db, sku_code: str, days: int = 90, horizon: int = 1) -> float:
    """5회차 잔차의 표준편차 = 일일 수요 변동. 표본이 적으면 과거 수요로 대체.

    운영 중인(active) 모델의 horizon 일 앞 예측만 씁니다.
    섀도 모델 · 다른 horizon 의 잔차가 섞이면 모델을 바꿔도 안전재고가 따라 움직이지 않습니다.
    """
    sql = """
        SELECT a.qty - p.predicted_qty AS resid
        FROM   prediction_result p
        JOIN   sales_actual a ON a.sku_code = p.sku_code AND a.sale_date = p.target_date
        WHERE  p.sku_code = :s
          AND  p.target_date >= date(:t, :off)
          AND  p.model_version = (SELECT version FROM model_version WHERE status = 'active' LIMIT 1)
          AND  CAST(julianday(date(p.target_date)) - julianday(date(p.predicted_at)) AS INTEGER) = :h
    """ if db.bind.dialect.name == "sqlite" else """
        SELECT a.qty - p.predicted_qty AS resid
        FROM   prediction_result p
        JOIN   sales_actual a ON a.sku_code = p.sku_code AND a.sale_date = p.target_date
        WHERE  p.sku_code = :s AND p.target_date >= (CAST(:t AS DATE) - INTERVAL '90 day')
          AND  p.model_version = (SELECT version FROM model_version WHERE status = 'active' LIMIT 1)
          AND  (p.target_date - CAST(p.predicted_at AS DATE)) = :h
    """
    rows = fetch_all(db, sql, s=sku_code, t=str(_today(db)), off=f"-{days} day", h=horizon)
    resid = np.array([float(r["resid"]) for r in rows if r["resid"] is not None])
    if len(resid) >= MIN_SAMPLE_FOR_METRIC:
        return float(resid.std(ddof=1))
    return fallback_sigma(db, sku_code, days)


def fallback_sigma(db, sku_code: str, days: int = 90) -> float:
    rows = fetch_all(db, """
        SELECT qty FROM sales_actual WHERE sku_code = :s ORDER BY sale_date DESC LIMIT :n
    """, s=sku_code, n=days)
    qty = np.array([float(r["qty"]) for r in rows])
    return float(qty.std(ddof=1)) if len(qty) >= MIN_SAMPLE_FOR_METRIC else 0.0


def _today(db):
    row = fetch_one(db, "SELECT MAX(sale_date) AS d FROM sales_actual")
    return row["d"] if row and row["d"] else "2026-03-31"


def service_level_of(grade: str) -> float:
    return SERVICE_LEVEL_BY_GRADE.get((grade or "B").upper(), 0.95)


def available_stock(db, sku_code: str, stock_date=None) -> dict:
    """9회차: 가용재고 = 실재고 + 입고 예정 − 출고 예약"""
    on_hand_row = fetch_one(db, """
        SELECT stock_qty FROM daily_stock
        WHERE sku_code = :s ORDER BY stock_date DESC LIMIT 1
    """, s=sku_code)
    on_hand = float(on_hand_row["stock_qty"]) if on_hand_row else 0.0

    on_order_row = fetch_one(db, """
        SELECT COALESCE(SUM(order_qty - received_qty), 0) AS q
        FROM   purchase_order
        WHERE  sku_code = :s AND status IN ('ORDERED', 'SHIPPING')
    """, s=sku_code)
    on_order = float(on_order_row["q"]) if on_order_row else 0.0

    return {"on_hand": on_hand, "on_order": on_order, "allocated": 0.0,
            "available": on_hand + on_order}
