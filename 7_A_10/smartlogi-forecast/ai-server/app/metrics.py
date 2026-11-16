"""5회차: 예측 정확도 계산과 저장."""
from datetime import date, timedelta

import numpy as np

from app.config import (HORIZONS_TO_TRACK, MIN_ACTUAL_FOR_MAPE,
                        MIN_SAMPLE_FOR_METRIC)
from app.db import fetch_all, fetch_one, upsert

MATCH_SQL = """
SELECT p.model_version,
       CAST(julianday(date(p.target_date)) - julianday(date(p.predicted_at)) AS INTEGER) AS horizon_days,
       a.sku_code, s.category, s.grade,
       a.qty            AS actual_qty,
       p.predicted_qty  AS predicted_qty
FROM   prediction_result p
JOIN   sales_actual a ON a.sku_code = p.sku_code AND a.sale_date = p.target_date
JOIN   sku s          ON s.sku_code = a.sku_code
WHERE  p.target_date = :metric_date
  AND  a.qty >= :min_actual
"""

MATCH_SQL_PG = MATCH_SQL.replace(
    "CAST(julianday(date(p.target_date)) - julianday(date(p.predicted_at)) AS INTEGER)",
    "(p.target_date - CAST(p.predicted_at AS DATE))",
)


def fetch_matched(db, metric_date) -> list:
    sql = MATCH_SQL if db.bind.dialect.name == "sqlite" else MATCH_SQL_PG
    rows = fetch_all(db, sql, metric_date=str(metric_date), min_actual=MIN_ACTUAL_FOR_MAPE)
    for r in rows:
        r["horizon_days"] = int(round(float(r["horizon_days"])))
    return rows


def compute_metrics(actual: np.ndarray, pred: np.ndarray) -> dict:
    """MAE · MAPE · WAPE · bias 를 한 번에 계산합니다."""
    err = actual - pred
    abs_err = np.abs(err)
    return {
        "mae": round(float(abs_err.mean()), 3),
        "mape": round(float((abs_err / actual).mean() * 100), 3),
        "wape": round(float(abs_err.sum() / actual.sum() * 100), 3),
        "bias": round(float(err.mean()), 3),          # + 면 과소예측
        "sample_count": int(len(actual)),
    }


def compute_daily(db, metric_date, scopes=("ALL",)) -> list:
    """horizon 별 · scope 별로 나눠 계산합니다 (섞으면 문제가 가려집니다)."""
    rows = fetch_matched(db, metric_date)
    if not rows:
        return []

    results = []
    versions = {r["model_version"] for r in rows}
    for version in versions:
        for h in HORIZONS_TO_TRACK:
            for scope in scopes:
                sub = [r for r in rows
                       if r["model_version"] == version and r["horizon_days"] == h
                       and (scope == "ALL" or r["category"] == scope or r["grade"] == scope)]
                if len(sub) < MIN_SAMPLE_FOR_METRIC:
                    continue
                actual = np.array([float(r["actual_qty"]) for r in sub])
                pred = np.array([float(r["predicted_qty"]) for r in sub])
                m = compute_metrics(actual, pred)
                m.update(metric_date=str(metric_date), model_version=version,
                         horizon_days=h, scope=scope)
                results.append(m)
    return results


def save_metrics(db, rows: list) -> int:
    return upsert(db, "prediction_metric", rows,
                  ["metric_date", "model_version", "horizon_days", "scope"])


def active_version(db) -> str | None:
    """7회차: 운영 중인(active) 모델 버전. 섀도 평가 중에도 경보 · 화면은 이 버전 기준입니다."""
    row = fetch_one(db, "SELECT version FROM model_version WHERE status = 'active' LIMIT 1")
    return row["version"] if row else None


def recent_metrics(db, metric_date, horizon: int = 1, days: int = 14,
                   scope: str = "ALL", version: str | None = None) -> list:
    start = str(date.fromisoformat(str(metric_date)) - timedelta(days=days - 1))
    sql = """
        SELECT * FROM prediction_metric
        WHERE metric_date BETWEEN :f AND :t AND horizon_days = :h AND scope = :sc
    """
    if version:
        sql += " AND model_version = :v"
    sql += " ORDER BY metric_date"
    return fetch_all(db, sql, f=start, t=str(metric_date), h=horizon, sc=scope, v=version)



result = compute_metrics(
    np.array([440, 410, 505, 480]), 
    np.array([428, 455, 470, 512])
)
print(result)