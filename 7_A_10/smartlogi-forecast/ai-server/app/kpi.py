"""10회차: 물류 KPI 계산."""
from dataclasses import dataclass
from datetime import timedelta
from typing import Callable

import pandas as pd

from app.db import fetch_all, fetch_one, upsert
from app.dispatch import outbound_volume, plan_dispatch
from app.suggest import accept_rate


@dataclass(frozen=True)
class KpiSpec:
    code: str
    name: str
    fn: Callable
    target: float
    unit: str
    higher_better: bool


# --- 개별 계산 함수 ------------------------------------------------------
def calc_turnover(db, kpi_date, scope="ALL") -> float | None:
    """재고회전율 = 연간 출고금액 ÷ 평균 재고금액 (최근 30일 → 연환산)"""
    start = str(pd.Timestamp(kpi_date) - timedelta(days=29))
    row = fetch_one(db, """
        SELECT SUM(a.qty * s.unit_price) AS out_amount
        FROM   sales_actual a JOIN sku s ON s.sku_code = a.sku_code
        WHERE  a.sale_date BETWEEN :f AND :t
    """, f=start, t=str(kpi_date))
    stock = fetch_one(db, """
        SELECT SUM(d.stock_qty * s.unit_price) AS stock_amount
        FROM   daily_stock d JOIN sku s ON s.sku_code = d.sku_code
    """)
    if not row or not row["out_amount"] or not stock or not stock["stock_amount"]:
        return None
    return round(float(row["out_amount"]) / float(stock["stock_amount"]) * 12, 1)


def calc_stockout(db, kpi_date, scope="ALL") -> float | None:
    """결품률 = 재고가 그날 수요를 못 채운 품목 비율 (최근 30일 근사)"""
    start = str(pd.Timestamp(kpi_date) - timedelta(days=29))
    rows = fetch_all(db, """
        SELECT a.sku_code, AVG(a.qty) AS avg_qty, MAX(d.stock_qty) AS stock
        FROM   sales_actual a
        LEFT   JOIN daily_stock d ON d.sku_code = a.sku_code
        WHERE  a.sale_date BETWEEN :f AND :t
        GROUP  BY a.sku_code
    """, f=start, t=str(kpi_date))
    if not rows:
        return None
    short = sum(1 for r in rows if r["stock"] is not None and float(r["stock"]) < float(r["avg_qty"]) * 3)
    return round(short / len(rows) * 100, 2)


def calc_load_rate(db, kpi_date, scope="ALL") -> float | None:
    rows = fetch_all(db, """
        SELECT sku_code, AVG(qty) AS q FROM sales_actual
        WHERE sale_date BETWEEN :f AND :t GROUP BY sku_code
    """, f=str(pd.Timestamp(kpi_date) - timedelta(days=6)), t=str(kpi_date))
    if not rows:
        return None
    preds = {r["sku_code"]: float(r["q"]) for r in rows}
    plan = plan_dispatch(outbound_volume(db, preds))
    return plan["load_rate"]


def calc_freight(db, kpi_date, scope="ALL") -> float | None:
    rows = fetch_all(db, """
        SELECT sku_code, AVG(qty) AS q FROM sales_actual
        WHERE sale_date BETWEEN :f AND :t GROUP BY sku_code
    """, f=str(pd.Timestamp(kpi_date) - timedelta(days=6)), t=str(kpi_date))
    if not rows:
        return None
    preds = {r["sku_code"]: float(r["q"]) for r in rows}
    plan = plan_dispatch(outbound_volume(db, preds))
    return plan["fare_per_box"]


def calc_mape(db, kpi_date, scope="ALL") -> float | None:
    row = fetch_one(db, """
        SELECT AVG(mape) AS m FROM prediction_metric
        WHERE metric_date BETWEEN :f AND :t AND horizon_days = 1 AND scope = 'ALL'
          AND model_version = (SELECT version FROM model_version WHERE status = 'active' LIMIT 1)
    """, f=str(pd.Timestamp(kpi_date) - timedelta(days=6)), t=str(kpi_date))
    return round(float(row["m"]), 2) if row and row["m"] is not None else None


def calc_accept_rate(db, kpi_date, scope="ALL") -> float | None:
    v = accept_rate(db, pd.Timestamp(kpi_date) - timedelta(days=29), kpi_date)
    return v or None


# 목표치는 실습 데이터(120품목·리드타임 3~10일) 기준으로 잡았습니다.
# 교안의 숫자(재고회전율 140회 등)는 대형 센터를 가정한 예시이므로 값이 다릅니다.
# 현장에 적용할 때는 10회차에서 배운 대로 과거 분포를 보고 다시 정하세요.
KPI_SPECS = [
    KpiSpec("INV_TURNOVER", "재고회전율", calc_turnover, 45.0, "회", True),
    KpiSpec("STOCKOUT_RATE", "결품률", calc_stockout, 6.0, "%", False),
    KpiSpec("LOAD_RATE", "평균 적재율", calc_load_rate, 90.0, "%", True),
    KpiSpec("FREIGHT_PER_BOX", "박스당 운임", calc_freight, 400.0, "원", False),
    KpiSpec("FORECAST_MAPE", "예측 MAPE", calc_mape, 11.0, "%", False),
    KpiSpec("ACCEPT_RATE", "제안 수용률", calc_accept_rate, 80.0, "%", True),
]

SPEC_BY_CODE = {s.code: s for s in KPI_SPECS}


def compute_kpis(db, kpi_date, scopes=("ALL",)) -> list:
    rows = []
    for spec in KPI_SPECS:
        for scope in scopes:
            value = spec.fn(db, kpi_date, scope)
            if value is None:
                continue
            rows.append(dict(kpi_date=str(kpi_date), kpi_code=spec.code, scope=scope,
                             kpi_value=float(value), target_value=spec.target,
                             unit=spec.unit))
    return rows


def save_kpis(db, rows: list) -> int:
    return upsert(db, "kpi_daily", rows, ["kpi_date", "kpi_code", "scope"])


def achieved(spec: KpiSpec, value: float) -> bool:
    return value >= spec.target if spec.higher_better else value <= spec.target


def load_kpis(db, kpi_date, scope="ALL") -> list:
    rows = fetch_all(db, """
        SELECT * FROM kpi_daily WHERE kpi_date = :d AND scope = :s
    """, d=str(kpi_date), s=scope)
    out = []
    for r in rows:
        spec = SPEC_BY_CODE.get(r["kpi_code"])
        if not spec:
            continue
        v = float(r["kpi_value"])
        out.append({**r, "name": spec.name, "achieved": achieved(spec, v),
                    "higher_better": spec.higher_better})
    return out


# 값이 없어 저장되지 않은 KPI 를 화면에 안내하기 위한 이유
MISSING_REASON = {
    "ACCEPT_RATE": "승인된 발주 제안이 없습니다 — 발주 제안 탭에서 승인하면 채워집니다",
    "FORECAST_MAPE": "정확도 지표가 없습니다 — backfill_metrics 를 먼저 실행하세요",
}


def missing_kpis(items: list) -> list:
    """KPI_SPECS 중 items 에 없는 지표와 그 이유."""
    have = {k["kpi_code"] for k in items}
    return [{"kpi_code": s.code, "name": s.name, "target_value": s.target, "unit": s.unit,
             "reason": MISSING_REASON.get(s.code, "계산에 필요한 데이터가 없습니다")}
            for s in KPI_SPECS if s.code not in have]
