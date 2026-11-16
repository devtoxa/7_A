"""6회차: 데이터 드리프트(PSI) 측정."""
from datetime import timedelta

import numpy as np
import pandas as pd

from app.config import FEATURE_COLS, PSI_CRITICAL, PSI_WARN
from app.db import upsert
from app.loader import load_sales


def psi(base: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    """구간 경계는 반드시 '학습 데이터' 기준으로 만듭니다."""
    base = np.asarray(base, dtype=float)
    current = np.asarray(current, dtype=float)
    if len(base) < bins or len(current) < bins:
        return 0.0

    edges = np.quantile(base, np.linspace(0, 1, bins + 1))
    edges = np.unique(edges)
    if len(edges) < 3:
        return 0.0
    edges[0], edges[-1] = -np.inf, np.inf

    a, _ = np.histogram(base, bins=edges)
    b, _ = np.histogram(current, bins=edges)
    a = np.clip(a / a.sum(), 1e-6, None)
    b = np.clip(b / b.sum(), 1e-6, None)
    return float(((b - a) * np.log(b / a)).sum())


def level_of(value: float) -> str:
    if value >= PSI_CRITICAL:
        return "경고"
    if value >= PSI_WARN:
        return "주의"
    return "안정"


def drift_report(base_df: pd.DataFrame, recent_df: pd.DataFrame) -> list:
    out = []
    for col in FEATURE_COLS:
        value = psi(base_df[col].to_numpy(float), recent_df[col].to_numpy(float))
        out.append({"feature": col, "psi": round(value, 4), "level": level_of(value)})
    return sorted(out, key=lambda r: -r["psi"])


def compute_drift(db, report_date, recent_days: int = 14, base_days: int = 365,
                  scope: str = "ALL") -> list:
    """최근 구간과 학습 구간의 분포를 비교합니다."""
    end = pd.Timestamp(report_date)
    recent_start = end - timedelta(days=recent_days - 1)
    base_end = recent_start - timedelta(days=1)
    base_start = base_end - timedelta(days=base_days)

    base = load_sales(db, base_start.date(), base_end.date())
    recent = load_sales(db, recent_start.date(), end.date())
    if base.empty or recent.empty:
        return []

    if scope != "ALL":
        # scope 는 카테고리 이름으로 받습니다 (예: '음료')
        from app.db import fetch_all
        codes = {r["sku_code"] for r in fetch_all(
            db, "SELECT sku_code FROM sku WHERE category = :c", c=scope)}
        base = base[base["sku_code"].isin(codes)]
        recent = recent[recent["sku_code"].isin(codes)]
        if base.empty or recent.empty:
            return []

    rows = drift_report(base, recent)
    for r in rows:
        r.update(report_date=str(report_date), scope=scope,
                 base_period=f"{base_start.date()}~{base_end.date()}",
                 recent_period=f"{recent_start.date()}~{end.date()}")
    return rows


def save_drift(db, rows: list) -> int:
    return upsert(db, "drift_report", rows, ["report_date", "feature", "scope"])


def summarize(drift_rows: list, metric_rows: list) -> str:
    """6회차: 진단 요약 문장 자동 생성."""
    if not drift_rows:
        return "드리프트를 계산할 데이터가 부족합니다."
    worst = drift_rows[0]
    # 정확도 추세: 하루끼리 비교하면 요일 차이에 휘둘리므로
    # 앞쪽 절반과 뒤쪽 절반의 평균을 비교하고, 5% 넘게 나빠졌을 때만 '상승' 으로 봅니다.
    trend = "상승"
    if len(metric_rows) >= 2:
        half = len(metric_rows) // 2
        first = sum(float(r["mape"]) for r in metric_rows[:half]) / half
        last = sum(float(r["mape"]) for r in metric_rows[half:]) / (len(metric_rows) - half)
        trend = "상승" if last > first * 1.05 else "안정"

    if worst["level"] == "안정" and trend == "상승":
        return "입력 분포는 안정적이나 정확도가 나빠졌습니다. 컨셉 드리프트를 의심합니다."
    if worst["level"] != "안정" and trend == "상승":
        return (f"{worst['feature']} 분포가 크게 이동했고(PSI {worst['psi']}) "
                f"정확도도 나빠졌습니다. 재학습을 검토하세요.")
    if worst["level"] != "안정":
        return f"{worst['feature']} 분포가 이동했으나(PSI {worst['psi']}) 정확도는 유지되고 있습니다. 관찰하세요."
    return "특이 사항 없음."
