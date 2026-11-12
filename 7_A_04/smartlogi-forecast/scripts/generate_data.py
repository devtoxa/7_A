"""
합성 데이터 생성기 (전 회차 공통)
--------------------------------
BSP 스마트물류센터를 본뜬 가상 데이터를 만듭니다.
 - 40개 품목 · 4개 카테고리 · 3년치 일별 출고
 - 요일 효과 · 연간 계절성 · 완만한 성장 추세 · 프로모션 효과
 - 마지막 30일 동안 '음료' 카테고리에 물량 상승 드리프트를 주입합니다
   → 6회차 드리프트 진단 실습에서 실제로 탐지됩니다.

실행:  python -m scripts.generate_data
"""
import argparse
import random
from datetime import date, timedelta

import numpy as np
import pandas as pd

from app.config import DATA_DIR

RNG_SEED = 42

CATEGORIES = [
    # (카테고리, 품목수, 기본수요, 변동계수, 등급비율)
    ("생활용품", 36, 430, 0.060, "B"),
    ("식품", 30, 310, 0.065, "B"),
    ("음료", 24, 900, 0.055, "A"),
    ("기획상품", 15, 95, 0.220, "C"),
    ("기타", 15, 260, 0.070, "C"),
]

HOLIDAYS_MMDD = {(1, 1), (3, 1), (5, 5), (6, 6), (8, 15), (10, 3), (10, 9), (12, 25)}


def day_of_week(days: pd.DatetimeIndex) -> np.ndarray:
    """요일 인덱스(월=0 … 일=6)를 돌려줍니다.

    pandas 3.x 에서 `dayofweek` 가 deprecated 되어 `day_of_week` 를 쓰되,
    pandas 2.x 와도 호환되도록 둘 다 지원합니다.
    """
    attr = "day_of_week" if hasattr(days, "day_of_week") else "dayofweek"
    return np.asarray(getattr(days, attr))


def build_sku_master() -> pd.DataFrame:
    rng = random.Random(RNG_SEED)
    rows, idx = [], 0
    prefix = {"생활용품": "A", "식품": "F", "음료": "B", "기획상품": "C", "기타": "E"}
    for cat, n, base, cv, grade in CATEGORIES:
        for i in range(n):
            idx += 1
            code = f"{prefix[cat]}-{100 + i:03d}"
            rows.append(dict(
                sku_code=code,
                sku_name=f"{cat} 상품{i + 1:02d}",
                category=cat,
                grade=grade,
                vendor_code=f"V-{rng.randint(1, 6):02d}",
                lead_days=rng.choice([3, 5, 7, 7, 10]),
                moq=rng.choice([0, 500, 1000]),
                pack_size=rng.choice([24, 32, 40, 48]),
                unit_price=float(rng.randrange(3000, 24000, 500)),
                box_weight_kg=round(rng.uniform(2.5, 12.5), 1),
                box_volume_cbm=round(rng.uniform(0.012, 0.05), 4),
                box_per_pallet=rng.choice([24, 32, 40, 48]),
                active=1,
                _base=base,
                _cv=cv,
            ))
    return pd.DataFrame(rows).drop_duplicates(subset=["sku_code"]).reset_index(drop=True)


def build_sales(sku: pd.DataFrame, start: date, end: date, drift_days: int) -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED)
    days = pd.date_range(start, end, freq="D")
    drift_start = pd.Timestamp(end) - pd.Timedelta(days=drift_days - 1)

    dow_factor = np.array([1.05, 1.00, 0.98, 1.08, 1.18, 0.86, 0.55])  # 월~일
    frames = []

    for _, s in sku.iterrows():
        base, cv = s["_base"], s["_cv"]
        t = np.arange(len(days))

        trend = 1.0 + 0.00018 * t                                   # 완만한 성장
        season = 1.0 + 0.12 * np.sin(2 * np.pi * (t / 365.0) - 0.6)  # 연간 계절성
        dow = dow_factor[day_of_week(days)]

        promo = (rng.random(len(days)) < 0.035).astype(float)        # 약 3.5% 확률
        promo_effect = 1.0 + promo * rng.uniform(0.4, 1.1)

        holiday = np.array([1.0 if (d.month, d.day) in HOLIDAYS_MMDD else 0.0 for d in days])
        holiday_effect = 1.0 - holiday * 0.45

        # ------------------------------------------------------------------
        # 드리프트 주입 (6 · 7회차 실습용)
        #   음료 카테고리에만, 마지막 drift_days 동안
        #   ① 물량이 완만히 상승  ② 요일 패턴이 바뀜(주말 급증 · 평일 감소)
        #   ②가 있어야 "모델이 자동으로 따라가지 못하는" 진짜 드리프트가 됩니다.
        # ------------------------------------------------------------------
        drift = np.ones(len(days))
        if s["category"] == "음료":
            mask = np.asarray(days >= drift_start)
            ramp = np.zeros(len(days))
            ramp[mask] = np.linspace(0, 1, mask.sum())
            drift *= 1.0 + 0.35 * ramp                               # ① 레벨 상승

            weekend = day_of_week(days) >= 5
            shift = np.where(weekend, 2.1, 0.82)                     # ② 요일 패턴 변화
            drift = np.where(mask, drift * shift, drift)

        mean = base * trend * season * dow * promo_effect * holiday_effect * drift
        noise = rng.normal(1.0, cv, len(days))
        qty = np.clip(np.round(mean * noise), 0, None)

        frames.append(pd.DataFrame({
            "sale_date": days.date,
            "sku_code": s["sku_code"],
            "qty": qty,
            "promo": promo,
            "holiday": holiday,
        }))

    return pd.concat(frames, ignore_index=True)


def build_calendar(start: date, end: date) -> pd.DataFrame:
    days = pd.date_range(start, end + timedelta(days=90), freq="D")
    holiday = [1 if (d.month, d.day) in HOLIDAYS_MMDD else 0 for d in days]
    workday = [0 if (d.weekday() >= 5 or h) else 1 for d, h in zip(days, holiday)]
    return pd.DataFrame({"cal_date": days.date, "is_holiday": holiday, "is_workday": workday})


def build_stock(sales: pd.DataFrame, sku: pd.DataFrame) -> pd.DataFrame:
    """마지막 날짜 기준 재고 스냅숏 (8 · 9회차 실습용)."""
    last = sales["sale_date"].max()
    recent = sales[sales["sale_date"] > last - timedelta(days=28)]
    avg = recent.groupby("sku_code")["qty"].mean()
    rng = np.random.default_rng(RNG_SEED)
    rows = []
    for _, s in sku.iterrows():
        d = float(avg.get(s["sku_code"], 100.0))
        lead = int(s["lead_days"])
        factor = rng.uniform(0.6, 1.6)          # 일부러 발주가 필요한 품목이 생기도록
        rows.append(dict(stock_date=last, sku_code=s["sku_code"],
                         stock_qty=round(d * lead * factor)))
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", type=int, default=3)
    ap.add_argument("--drift-days", type=int, default=30)
    args = ap.parse_args()

    end = date(2026, 3, 31)
    start = end - timedelta(days=365 * args.years)

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    sku = build_sku_master()
    sales = build_sales(sku, start, end, args.drift_days)
    cal = build_calendar(start, end)
    stock = build_stock(sales, sku)

    sku_out = sku.drop(columns=["_base", "_cv"])
    sku_out.to_csv(DATA_DIR / "sku.csv", index=False)
    sales.to_csv(DATA_DIR / "sales_actual.csv", index=False)
    cal.to_csv(DATA_DIR / "calendar.csv", index=False)
    stock.to_csv(DATA_DIR / "daily_stock.csv", index=False)

    print(f"품목      : {len(sku_out):,}종")
    print(f"출고 실적 : {len(sales):,}행  ({start} ~ {end})")
    print(f"달력      : {len(cal):,}행")
    print(f"재고      : {len(stock):,}행")
    print(f"드리프트  : 음료 카테고리 최근 {args.drift_days}일 물량 상승 주입")
    print(f"저장 위치 : {DATA_DIR}")


if __name__ == "__main__":
    main()
