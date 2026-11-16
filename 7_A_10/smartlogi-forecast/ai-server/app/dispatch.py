"""9회차: 예측 물량을 차량 대수로 바꾸는 배차 계산."""
from dataclasses import dataclass

from app.db import fetch_all


@dataclass(frozen=True)
class TruckType:
    name: str
    max_kg: float
    max_cbm: float
    max_pallets: int
    base_fare: int          # 원


TRUCKS = [
    TruckType("11톤", 11000, 42.0, 55, 480_000),
    TruckType("5톤", 5000, 20.0, 18, 240_000),
    TruckType("2.5톤", 2500, 11.0, 10, 160_000),
    TruckType("1톤", 1000, 4.5, 4, 90_000),
]


def outbound_volume(db, predictions: dict) -> dict:
    """품목별 예측 박스 수 → 중량 · 부피 · 팔레트 합계"""
    master = {r["sku_code"]: r for r in fetch_all(db, "SELECT * FROM sku")}
    kg = cbm = 0.0
    pallets = 0.0
    boxes = 0.0
    for sku, qty in predictions.items():
        m = master.get(sku)
        if not m:
            continue
        q = float(qty)
        boxes += q
        kg += q * float(m["box_weight_kg"])
        cbm += q * float(m["box_volume_cbm"])
        pallets += q / max(int(m["box_per_pallet"]), 1)
    return {"boxes": round(boxes), "kg": round(kg, 1), "cbm": round(cbm, 2),
            "pallets": round(pallets, 1)}


def fits(t: TruckType, kg: float, cbm: float, pallets: float) -> bool:
    return kg > 0 or cbm > 0 or pallets > 0


def plan_dispatch(volume: dict) -> dict:
    """큰 차부터 채우는 단순 휴리스틱. 최적해는 아니지만 현장에서는 충분합니다."""
    kg, cbm, pallets = volume["kg"], volume["cbm"], volume["pallets"]
    trucks = []

    for t in TRUCKS:
        while kg >= t.max_kg or cbm >= t.max_cbm or pallets >= t.max_pallets:
            trucks.append(t)
            kg -= t.max_kg
            cbm -= t.max_cbm
            pallets -= t.max_pallets
        if t is TRUCKS[-1]:
            break

    if kg > 0 or cbm > 0 or pallets > 0:            # 남은 물량에 가장 작은 차를 붙인다
        chosen = TRUCKS[-1]
        for t in reversed(TRUCKS):
            if kg <= t.max_kg and cbm <= t.max_cbm and pallets <= t.max_pallets:
                chosen = t
                break
        trucks.append(chosen)

    cap_kg = sum(t.max_kg for t in trucks) or 1
    fare = sum(t.base_fare for t in trucks)
    load_rate = round(volume["kg"] / cap_kg * 100, 1)

    from collections import Counter
    mix = Counter(t.name for t in trucks)
    return {
        "trucks": [{"type": n, "count": c} for n, c in mix.items()],
        "total_trucks": len(trucks),
        "capacity_kg": cap_kg,
        "load_rate": load_rate,
        "fare": fare,
        "fare_per_box": round(fare / max(volume["boxes"], 1), 1),
    }
