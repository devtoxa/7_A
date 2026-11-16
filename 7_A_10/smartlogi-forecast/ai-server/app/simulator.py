"""9회차: 과거 실적을 다시 돌려 보는 재고 시뮬레이터."""
import numpy as np

from app.inventory import eoq, order_quantity, reorder_point, safety_stock


def simulate(actuals, *, service_level: float, lead_days: int, sigma: float,
             order_qty: int, init_stock: float, daily_demand: float) -> dict:
    ss = safety_stock(sigma, lead_days, service_level)
    rop = reorder_point(daily_demand, lead_days, ss)

    stock, on_order = float(init_stock), 0.0
    arrivals: dict = {}
    stockout_days, stock_sum, orders = 0, 0.0, 0

    for day, demand in enumerate(actuals):
        arrive = arrivals.pop(day, 0.0)
        stock += arrive
        on_order -= arrive

        shipped = min(stock, float(demand))
        if shipped < float(demand) - 1e-9:
            stockout_days += 1
        stock -= shipped
        stock_sum += stock

        if stock + on_order < rop:
            arrivals[day + lead_days] = arrivals.get(day + lead_days, 0.0) + order_qty
            on_order += order_qty
            orders += 1

    n = max(len(actuals), 1)
    return {
        "stockout_rate": round(stockout_days / n * 100, 2),
        "avg_stock": round(stock_sum / n, 1),
        "orders": orders,
        "safety_stock": round(ss, 1),
        "rop": round(rop, 1),
        "order_qty": int(order_qty),
    }


def compare_service_levels(actuals, *, lead_days, sigma, order_qty, init_stock,
                           daily_demand, levels=(0.90, 0.95, 0.98, 0.99)) -> list:
    return [dict(service_level=sl,
                 **simulate(actuals, service_level=sl, lead_days=lead_days, sigma=sigma,
                            order_qty=order_qty, init_stock=init_stock,
                            daily_demand=daily_demand))
            for sl in levels]


def compare_levers(actuals, *, base_sigma, base_lead, service_level, order_qty,
                   init_stock, daily_demand) -> list:
    """세 가지 개선 수단을 같은 조건으로 비교합니다."""
    base = simulate(actuals, service_level=service_level, lead_days=base_lead,
                    sigma=base_sigma, order_qty=order_qty, init_stock=init_stock,
                    daily_demand=daily_demand)
    rows = [dict(lever="기준 (현재)", change="-", **base)]

    better_sigma = simulate(actuals, service_level=service_level, lead_days=base_lead,
                            sigma=base_sigma * 0.7, order_qty=order_qty,
                            init_stock=init_stock, daily_demand=daily_demand)
    rows.append(dict(lever="예측 개선", change=f"σ {base_sigma:.0f} → {base_sigma*0.7:.0f}",
                     **better_sigma))

    shorter = simulate(actuals, service_level=service_level,
                       lead_days=max(1, base_lead - 2), sigma=base_sigma,
                       order_qty=order_qty, init_stock=init_stock,
                       daily_demand=daily_demand)
    rows.append(dict(lever="리드타임 단축", change=f"{base_lead}일 → {max(1, base_lead-2)}일",
                     **shorter))

    lower = simulate(actuals, service_level=0.90, lead_days=base_lead, sigma=base_sigma,
                     order_qty=order_qty, init_stock=init_stock, daily_demand=daily_demand)
    rows.append(dict(lever="서비스 수준 하향", change=f"{service_level:.0%} → 90%", **lower))
    return rows
