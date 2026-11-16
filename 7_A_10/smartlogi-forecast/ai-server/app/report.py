"""10회차: 주간 운영 리포트 자동 생성."""
from datetime import timedelta

import pandas as pd
from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.config import BASE_DIR
from app.db import fetch_all, fetch_one
from app.kpi import SPEC_BY_CODE, load_kpis
from app.residual import worst_skus


def _env():
    return Environment(loader=FileSystemLoader(BASE_DIR / "templates"),
                       autoescape=select_autoescape(["html"]))


def make_headline(kpis: list, prev: dict) -> str:
    """나쁜 소식을 먼저 말하는 것이 이 규칙의 핵심입니다."""
    if not kpis:
        return "집계된 지표가 없습니다."

    miss = [k for k in kpis if not k["achieved"]]
    if miss:
        def gap(k):
            t, v = float(k["target_value"]), float(k["kpi_value"])
            return abs(v - t) / max(abs(t), 1e-9) * 100
        worst = max(miss, key=gap)
        v, t, u = float(worst["kpi_value"]), float(worst["target_value"]), worst.get("unit") or ""
        side = "낮아" if worst["higher_better"] else "높아"     # 높을수록 좋은 지표는 낮아서, 낮을수록 좋은 지표는 높아서 미달
        return (f"{worst['name']} {v:g}{u} — 목표({t:g}{u})보다 {gap(worst):.1f}% {side} "
                f"미달입니다.")

    improved = []
    for k in kpis:
        before = prev.get(k["kpi_code"])
        if before is None:
            continue
        v, b = float(k["kpi_value"]), float(before)
        better = v > b if k["higher_better"] else v < b
        if better and b:
            improved.append((k, abs(v - b) / abs(b) * 100))
    if improved and len(improved) >= len(kpis) * 0.5:
        best, change = max(improved, key=lambda x: x[1])
        return (f"모든 지표가 목표를 달성했습니다. {best['name']} 은 "
                f"전주 대비 {change:.1f}% 개선됐습니다.")
    return "모든 지표가 목표 범위 안에 있습니다."


def suggest_actions(kpis: list, worst: list, alerts: list) -> list:
    actions = []
    for k in kpis:
        if not k["achieved"]:
            actions.append({"text": f"{k['name']} 목표 미달 원인 점검",
                            "owner": "센터장", "due": "차주 금요일"})
    if worst:
        w = worst[0]
        actions.append({"text": f"{w['sku_code']} 예측 정확도 개선 검토 (MAPE {w['mape']}%)",
                        "owner": "모델 담당", "due": "차주 수요일"})
    if alerts:
        actions.append({"text": "경보 발생 건 드리프트 점검", "owner": "모델 담당", "due": "즉시"})
    if not actions:
        actions.append({"text": "특이 사항 없음 — 현행 유지", "owner": "-", "due": "-"})
    return actions


def weekly_report(db, week_end) -> dict:
    week_start = pd.Timestamp(week_end) - timedelta(days=6)
    prev_end = pd.Timestamp(week_end) - timedelta(days=7)

    kpis = load_kpis(db, week_end)
    prev_rows = load_kpis(db, prev_end.date())
    prev = {r["kpi_code"]: r["kpi_value"] for r in prev_rows}

    for k in kpis:
        before = prev.get(k["kpi_code"])
        if before is None:
            k["change_text"] = "-"
        else:
            diff = float(k["kpi_value"]) - float(before)
            arrow = "▲" if diff > 0 else ("▼" if diff < 0 else "―")
            k["change_text"] = f"{arrow}{abs(diff):.1f}"

    alerts = fetch_all(db, """
        SELECT * FROM alert WHERE alert_date BETWEEN :f AND :t ORDER BY alert_date
    """, f=str(week_start.date()), t=str(week_end))

    batch = fetch_one(db, """
        SELECT COUNT(*) AS c FROM prediction_metric
        WHERE metric_date BETWEEN :f AND :t
    """, f=str(week_start.date()), t=str(week_end))

    worst = worst_skus(db, week_end, days=7, limit=5)
    model = fetch_one(db, "SELECT version FROM model_version WHERE status = 'active' LIMIT 1")

    return {
        "period": f"{week_start.date()} ~ {week_end}",
        "headline": make_headline(kpis, prev),
        "headline_ok": all(k["achieved"] for k in kpis) if kpis else True,   # 미달이 있으면 경고 색
        "kpis": kpis,
        "watchlist": worst,
        "system": {"metric_rows": int(batch["c"]) if batch else 0,
                   "alerts": len(alerts),
                   "model_version": model["version"] if model else "-"},
        "actions": suggest_actions(kpis, worst, alerts),
    }


def render_html(data: dict) -> str:
    return _env().get_template("weekly.html").render(**data)
