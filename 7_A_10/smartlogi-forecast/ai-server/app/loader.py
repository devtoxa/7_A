"""DB 에서 학습·서빙용 데이터를 읽어오는 함수들 (2 · 7회차)."""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.config import FEATURE_COLS, WINDOW
from app.db import fetch_all, fetch_one
from app.errors import NotEnoughHistory, SkuNotFound
from app.features import add_features

SALES_SQL = """
SELECT a.sale_date, a.sku_code, a.qty,
       COALESCE(a.promo, 0)      AS promo,
       COALESCE(c.is_holiday, 0) AS holiday
FROM   sales_actual a
LEFT   JOIN calendar c ON c.cal_date = a.sale_date
WHERE  a.sale_date BETWEEN :date_from AND :date_to
"""


def load_sales(db, date_from, date_to, sku_code: str | None = None) -> pd.DataFrame:
    sql = SALES_SQL + (" AND a.sku_code = :sku" if sku_code else "")
    rows = fetch_all(db, sql + " ORDER BY a.sku_code, a.sale_date",
                     date_from=str(date_from), date_to=str(date_to), sku=sku_code)
    if not rows:
        return pd.DataFrame(columns=["sale_date", "sku_code", "qty", "promo", "holiday"])
    return add_features(pd.DataFrame(rows))


def list_active_skus(db) -> list:
    return [r["sku_code"] for r in fetch_all(db, "SELECT sku_code FROM sku WHERE active = 1 ORDER BY sku_code")]


def get_sku(db, sku_code: str) -> dict:
    row = fetch_one(db, "SELECT * FROM sku WHERE sku_code = :s", s=sku_code)
    if row is None:
        raise SkuNotFound(sku_code)
    return row


def load_history(db, sku_code: str, base_date, window: int = WINDOW) -> np.ndarray:
    """2회차 실습: 예측에 필요한 최근 window 일치 배열 (window, 컬럼수)."""
    get_sku(db, sku_code)                                  # 없는 품목이면 여기서 404
    start = pd.Timestamp(base_date) - pd.Timedelta(days=window * 3)
    df = load_sales(db, start.date(), base_date, sku_code)
    df = df[df["sale_date"] <= pd.Timestamp(base_date)]
    if len(df) < window:
        raise NotEnoughHistory(need=window, got=len(df))
    return df[FEATURE_COLS].to_numpy(dtype="float32")[-window:]


def load_history_bulk(db, base_date, window: int = WINDOW) -> dict:
    """배치 예측용: 전체 품목의 최근 window 일치를 한 번에 읽습니다."""
    start = pd.Timestamp(base_date) - pd.Timedelta(days=window * 3)
    df = load_sales(db, start.date(), base_date)
    out = {}
    for sku, g in df.groupby("sku_code"):
        if len(g) >= window:
            out[sku] = g[FEATURE_COLS].to_numpy(dtype="float32")[-window:]
    return out


def daily_demand(db, sku_code: str, base_date, days: int = 28) -> float:
    """8회차: 일평균 수요 (최근 days 일 실적 평균)."""
    row = fetch_one(db, """
        SELECT AVG(qty) AS d FROM sales_actual
        WHERE sku_code = :s AND sale_date BETWEEN :f AND :t
    """, s=sku_code, f=str(pd.Timestamp(base_date) - timedelta(days=days)), t=str(base_date))
    return float(row["d"]) if row and row["d"] is not None else 0.0
