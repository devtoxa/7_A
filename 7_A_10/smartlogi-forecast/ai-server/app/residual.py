"""6회차: 잔차를 여러 각도로 쪼개 원인 가설을 세웁니다."""
from datetime import timedelta

import numpy as np
import pandas as pd

from app.config import MIN_ACTUAL_FOR_MAPE
from app.db import fetch_all

RANGE_SQL = """
SELECT p.target_date, p.sku_code, s.category, s.grade,
       a.qty AS actual_qty, p.predicted_qty,
       CAST(julianday(date(p.target_date)) - julianday(date(p.predicted_at)) AS INTEGER) AS horizon_days
FROM   prediction_result p
JOIN   sales_actual a ON a.sku_code = p.sku_code AND a.sale_date = p.target_date
JOIN   sku s          ON s.sku_code = a.sku_code
WHERE  p.target_date BETWEEN :date_from AND :date_to
  AND  a.qty >= :min_actual
"""
RANGE_SQL_PG = RANGE_SQL.replace(
    "CAST(julianday(date(p.target_date)) - julianday(date(p.predicted_at)) AS INTEGER)",
    "(p.target_date - CAST(p.predicted_at AS DATE))",
)


def residual_frame(db, date_from, date_to, horizon: int = 1) -> pd.DataFrame:
    sql = RANGE_SQL if db.bind.dialect.name == "sqlite" else RANGE_SQL_PG
    rows = fetch_all(db, sql, date_from=str(date_from), date_to=str(date_to),
                     min_actual=MIN_ACTUAL_FOR_MAPE)
    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    df["horizon_days"] = df["horizon_days"].astype(float).round().astype(int)
    df = df[df["horizon_days"] == horizon].copy()
    if df.empty:
        return df

    df["target_date"] = pd.to_datetime(df["target_date"])
    df["actual_qty"] = df["actual_qty"].astype(float)
    df["predicted_qty"] = df["predicted_qty"].astype(float)
    df["residual"] = df["actual_qty"] - df["predicted_qty"]      # + 면 과소예측
    df["ape"] = (df["residual"].abs() / df["actual_qty"]) * 100
    df["dow"] = df["target_date"].dt.dayofweek
    df["band"] = pd.cut(df["actual_qty"], [0, 200, 500, 1000, 10**9],
                        labels=["소", "중", "대", "특대"])
    return df


def by_dow(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("dow")[["ape", "residual"]].mean().round(2)


def by_category(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("category")[["ape", "residual"]].mean().round(2).sort_values("ape", ascending=False)


def by_band(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("band", observed=False)[["ape", "residual"]].mean().round(2)


def by_date(df: pd.DataFrame) -> pd.DataFrame:
    return df.groupby("target_date")[["ape", "residual"]].mean().round(2)


def worst_skus(db, date_to, days: int = 7, limit: int = 5) -> list:
    """최근 days 일 동안 정확도가 나쁜 품목 상위 목록."""
    date_from = pd.Timestamp(date_to) - timedelta(days=days - 1)
    df = residual_frame(db, date_from.date(), date_to, horizon=1)
    if df.empty:
        return []
    g = (df.groupby(["sku_code", "category"])
           .agg(mape=("ape", "mean"), bias=("residual", "mean"), n=("ape", "size"))
           .reset_index().sort_values("mape", ascending=False).head(limit))
    return [{"sku_code": r.sku_code, "category": r.category,
             "mape": round(float(r.mape), 1), "bias": round(float(r.bias), 1),
             "sample": int(r.n)} for r in g.itertuples()]
