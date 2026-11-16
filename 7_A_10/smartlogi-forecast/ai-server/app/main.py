"""
FastAPI 엔트리포인트
--------------------
이 파일은 10회차까지의 엔드포인트만 담고 있습니다. (회차를 주석과 tags 로 표시)
실행:  uvicorn app.main:app --reload --port 8000
문서:  http://127.0.0.1:8000/docs
"""
import logging
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse

from app import drift as drift_mod
from app import kpi as kpi_mod
from app import metrics as metrics_mod
from app import report as report_mod
from app.alerts import check_alert, save_alert
from app.config import ARTIFACT_DIR, HORIZON
from app.db import fetch_all, fetch_one, get_session, upsert
from app.dispatch import outbound_volume, plan_dispatch
from app.errors import ForecastError, ModelNotFound, ModelNotLoaded
from app.inventory import demand_sigma
from app.loader import daily_demand, load_history, load_history_bulk
from app.predictor import Predictor
from app.schemas import (ApproveRequest, BatchResult, PredictPoint,
                         PredictRequest, PredictResponse, SimulateRequest)
from app.simulator import compare_levers, compare_service_levels
from app.suggest import approve as approve_order
from app.suggest import save_suggestions, suggest_orders

logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(name)s - %(message)s")
log = logging.getLogger("forecast")

ml: dict = {}       # 전역 보관소 (2회차)


def active_version(db) -> str | None:
    row = fetch_one(db, "SELECT version FROM model_version WHERE status = 'active' LIMIT 1")
    return row["version"] if row else None


def load_active(db):
    v = active_version(db)
    if not v:
        return None
    try:
        ml["predictor"] = Predictor(v)
        log.info("model loaded: %s", v)
        return ml["predictor"]
    except FileNotFoundError as e:
        log.error("아티팩트 로딩 실패: %s", e)
        return None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """2회차: 서버가 뜰 때 모델을 한 번만 올립니다."""
    from app.db import SessionLocal
    db = SessionLocal()
    try:
        load_active(db)
    finally:
        db.close()
    yield
    ml.clear()


app = FastAPI(title="스마트물류 수요예측 API",
              description="7번 과목 실습용 예측 서버 — 10회차까지", version="1.0.0",
              lifespan=lifespan)


@app.exception_handler(ForecastError)
def handle_forecast_error(request: Request, exc: ForecastError):
    log.warning("%s %s -> %s", request.method, request.url.path, exc.code)
    return JSONResponse(status_code=exc.status_code,
                        content={"code": exc.code, "message": exc.message})


# ======================================================================
# 1 · 2회차 — 헬스체크와 모델 정보
# ======================================================================
@app.get("/health", tags=["1-2회차"])
def health_check():
    p = ml.get("predictor")
    return {
        "status": "ok" if p else "model_not_loaded",
        "model_version": p.version if p else None,
        "device": p.device if p else None,
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }


@app.get("/model/info", tags=["1-2회차"])
def model_info():
    p = ml.get("predictor")
    if p is None:
        raise ModelNotLoaded()
    return {"version": p.version, "algorithm": p.algorithm, **p.meta,
            "window": p.window, "horizon": p.horizon, "device": p.device}


@app.get("/skus", tags=["1-2회차"])
def skus(db=Depends(get_session)):
    """4회차: 화면의 품목 목록. 하드코딩 대신 서버에서 받습니다."""
    rows = fetch_all(db, """SELECT sku_code AS code, sku_name AS name, category, grade
                            FROM sku WHERE active = 1 ORDER BY sku_code""")
    return rows


@app.get("/actuals", tags=["4회차"])
def actuals(sku_code: str, base_date: date, days: int = 14, db=Depends(get_session)):
    """4회차: 차트의 실적 선. 기준일까지 최근 days 일의 출고 실적을 돌려줍니다."""
    start = base_date - timedelta(days=days - 1)
    rows = fetch_all(db, """SELECT sale_date AS date, qty FROM sales_actual
                            WHERE sku_code = :sku AND sale_date BETWEEN :s AND :e
                            ORDER BY sale_date""",
                     sku=sku_code, s=start.isoformat(), e=base_date.isoformat())
    return [{"date": str(r["date"])[:10], "qty": float(r["qty"])} for r in rows]


@app.get("/model/list", tags=["7회차"])
def model_list(db=Depends(get_session)):
    return fetch_all(db, "SELECT * FROM model_version ORDER BY trained_at DESC")


@app.post("/model/activate", tags=["7회차"])
def activate(version: str, db=Depends(get_session)):
    """7회차: 운영 모델 교체. 같은 API 로 롤백도 합니다."""
    target = fetch_one(db, "SELECT * FROM model_version WHERE version = :v", v=version)
    if target is None:
        raise ModelNotFound(version)

    from app.db import execute
    execute(db, "UPDATE model_version SET status = 'retired' WHERE status = 'active'")
    execute(db, "UPDATE model_version SET status = 'active' WHERE version = :v", v=version)

    ml["predictor"] = Predictor(version)
    log.warning("model activated: %s", version)
    return {"active": version}


# ======================================================================
# 2회차 — 예측
# ======================================================================
@app.post("/predict", response_model=PredictResponse, tags=["1-2회차"])
def predict(req: PredictRequest, db=Depends(get_session)):
    p = ml.get("predictor") or load_active(db)
    if p is None:
        raise ModelNotLoaded()

    history = load_history(db, req.sku_code, req.base_date, p.window)
    qty = p.predict(history, req.horizon)

    points = [PredictPoint(target_date=req.base_date + timedelta(days=i + 1),
                           predicted_qty=round(float(v), 1))
              for i, v in enumerate(qty)]
    return PredictResponse(sku_code=req.sku_code, model_version=p.version,
                           predictions=points)


@app.post("/predict/batch", response_model=BatchResult, tags=["1-2회차"])
def predict_batch(base_date: date, shadow: bool = True, db=Depends(get_session)):
    """전체 SKU 일괄 예측. shadow=True 면 standby 모델도 함께 예측합니다(7회차)."""
    versions = [r["version"] for r in fetch_all(
        db, "SELECT version FROM model_version WHERE status IN ('active','standby')")]
    if not versions:
        raise ModelNotLoaded()
    if not shadow:
        versions = [v for v in versions if v == active_version(db)]

    histories = load_history_bulk(db, base_date)
    all_sku = {r["sku_code"] for r in fetch_all(db, "SELECT sku_code FROM sku WHERE active=1")}
    skipped = len(all_sku - set(histories))

    now = datetime.now().isoformat(timespec="seconds")
    rows, used = [], []
    for version in versions:
        try:
            p = Predictor(version)
        except FileNotFoundError:
            continue
        used.append(version)
        preds = p.predict_many(histories)
        for sku, qty in preds.items():
            for i, v in enumerate(qty):
                rows.append(dict(predicted_at=now,
                                 target_date=str(base_date + timedelta(days=i + 1)),
                                 sku_code=sku, predicted_qty=round(float(v), 2),
                                 model_version=version))

    upsert(db, "prediction_result", rows,
           ["predicted_at", "target_date", "sku_code", "model_version"])
    log.info("batch saved %d rows (versions=%s, skipped=%d)", len(rows), used, skipped)
    return BatchResult(saved=len(rows), skipped_sku=skipped, versions=used)


# ======================================================================
# 5회차 — 정확도와 경보
# ======================================================================
@app.post("/metrics/compute", tags=["5회차"])
def compute_metrics_api(metric_date: date, db=Depends(get_session)):
    scopes = ("ALL", "생활용품", "식품", "음료", "기획상품", "기타")
    rows = metrics_mod.compute_daily(db, metric_date, scopes=scopes)
    metrics_mod.save_metrics(db, rows)

    alert = check_alert(db, metric_date)
    if alert:
        save_alert(db, alert)
        log.warning("[%s] %s → %s", alert.level, alert.message, alert.action)
    return {"metric_date": str(metric_date), "saved": len(rows),
            "alert": alert.level if alert else None}


@app.get("/metrics/accuracy", tags=["5회차"])
def accuracy(date_from: date, date_to: date, horizon: int | None = None,
             scope: str = "ALL", model_version: str | None = None,
             db=Depends(get_session)):
    """model_version 을 비우면 운영 중인(active) 모델, 'all' 이면 모든 버전 (7회차 섀도 비교용)."""
    if model_version is None:
        model_version = metrics_mod.active_version(db)
    sql = """SELECT * FROM prediction_metric
             WHERE metric_date BETWEEN :f AND :t AND scope = :sc"""
    if horizon:
        sql += " AND horizon_days = :h"
    if model_version and model_version != "all":
        sql += " AND model_version = :v"
    sql += " ORDER BY metric_date, horizon_days"
    return fetch_all(db, sql, f=str(date_from), t=str(date_to), h=horizon, sc=scope,
                     v=model_version)


@app.get("/alerts", tags=["5회차"])
def alerts(date_from: date, date_to: date, db=Depends(get_session)):
    return fetch_all(db, """SELECT * FROM alert WHERE alert_date BETWEEN :f AND :t
                            ORDER BY alert_date DESC""", f=str(date_from), t=str(date_to))


# ======================================================================
# 6회차 — 드리프트
# ======================================================================
@app.post("/drift/compute", tags=["6회차"])
def compute_drift_api(report_date: date, days: int = 14, db=Depends(get_session)):
    rows = []
    for scope in ("ALL", "생활용품", "식품", "음료", "기획상품", "기타"):
        rows += drift_mod.compute_drift(db, report_date, recent_days=days, scope=scope)
    drift_mod.save_drift(db, rows)
    warned = [r for r in rows if r["level"] != "안정"]
    if warned:
        log.warning("drift detected: %s", [(r["scope"], r["feature"], r["psi"]) for r in warned])
    return {"report_date": str(report_date), "features": len(rows), "warned": len(warned)}


@app.get("/drift/report", tags=["6회차"])
def drift_report_api(report_date: date | None = None, scope: str = "ALL",
                     db=Depends(get_session)):
    if report_date is None:
        row = fetch_one(db, "SELECT MAX(report_date) AS d FROM drift_report")
        report_date = row["d"] if row and row["d"] else date.today()
    rows = fetch_all(db, """SELECT * FROM drift_report WHERE report_date = :d AND scope = :s
                            ORDER BY psi DESC""", d=str(report_date), s=scope)
    metrics = metrics_mod.recent_metrics(db, report_date, horizon=1, days=14,
                                         scope=scope)      # PSI 와 같은 scope 의 정확도
    return {"report_date": str(report_date), "scope": scope, "features": rows,
            "summary": drift_mod.summarize(rows, metrics)}


# ======================================================================
# 8 · 9회차 — 발주와 배차
# ======================================================================
@app.get("/inventory/suggest", tags=["8-9회차"])
def inventory_suggest(base_date: date, save: bool = True, db=Depends(get_session)):
    rows = suggest_orders(db, base_date)
    if save:
        save_suggestions(db, rows)
    at_risk = [r for r in rows if r["available"] < r["rop"] * 0.5]
    return {"baseDate": str(base_date), "suggestions": rows,
            "summary": {"needOrder": len(rows), "atRisk": len(at_risk)}}


@app.post("/orders/approve", tags=["8-9회차"])
def orders_approve(req: ApproveRequest, db=Depends(get_session)):
    result = approve_order(db, req.base_date, req.sku_code, req.final_qty,
                           req.reason, req.user)
    # 10회차: 승인하면 제안 수용률이 바뀌므로 그날 KPI 를 다시 집계합니다
    try:
        kpi_mod.save_kpis(db, kpi_mod.compute_kpis(db, req.base_date))
    except Exception as e:                      # KPI 실패가 승인을 막지는 않습니다
        log.warning("KPI 재집계 실패 (승인은 완료): %s", e)
    return result


@app.get("/orders", tags=["8-9회차"])
def orders(db=Depends(get_session)):
    return fetch_all(db, "SELECT * FROM purchase_order ORDER BY order_date DESC, po_no DESC")


@app.get("/dispatch/plan", tags=["9회차"])
def dispatch_plan(base_date: date, db=Depends(get_session)):
    rows = fetch_all(db, """
        SELECT sku_code, AVG(predicted_qty) AS q FROM prediction_result
        WHERE target_date = :d GROUP BY sku_code
    """, d=str(base_date + timedelta(days=1)))
    if not rows:
        rows = fetch_all(db, """
            SELECT sku_code, AVG(qty) AS q FROM sales_actual
            WHERE sale_date BETWEEN :f AND :t GROUP BY sku_code
        """, f=str(base_date - timedelta(days=6)), t=str(base_date))
    preds = {r["sku_code"]: float(r["q"]) for r in rows}
    volume = outbound_volume(db, preds)
    return {"base_date": str(base_date), "volume": volume, "plan": plan_dispatch(volume)}


@app.post("/simulate", tags=["9회차"])
def simulate_api(req: SimulateRequest, db=Depends(get_session)):
    sku = fetch_one(db, "SELECT * FROM sku WHERE sku_code = :s", s=req.sku_code)
    if sku is None:
        from app.errors import SkuNotFound
        raise SkuNotFound(req.sku_code)

    rows = fetch_all(db, """
        SELECT qty FROM sales_actual WHERE sku_code = :s ORDER BY sale_date DESC LIMIT :n
    """, s=req.sku_code, n=req.days)
    actuals = [float(r["qty"]) for r in reversed(rows)]
    if len(actuals) < 30:
        from app.errors import NotEnoughHistory
        raise NotEnoughHistory(need=30, got=len(actuals))

    base_date = fetch_one(db, "SELECT MAX(sale_date) AS d FROM sales_actual")["d"]
    d = daily_demand(db, req.sku_code, base_date)
    sigma = demand_sigma(db, req.sku_code) or float(np.std(actuals, ddof=1))
    lead = req.lead_days or int(sku["lead_days"])
    order_qty = max(int(d * 7), int(sku["pack_size"]))
    init = d * lead * 1.5

    return {
        "sku_code": req.sku_code,
        "input": {"sigma": round(sigma, 1), "lead_days": lead,
                  "daily_demand": round(d, 1), "order_qty": order_qty},
        "by_service_level": compare_service_levels(
            actuals, lead_days=lead, sigma=sigma, order_qty=order_qty,
            init_stock=init, daily_demand=d),
        "by_lever": compare_levers(
            actuals, base_sigma=sigma, base_lead=lead,
            service_level=req.service_level, order_qty=order_qty,
            init_stock=init, daily_demand=d),
    }


# ======================================================================
# 10회차 — KPI 와 리포트
# ======================================================================
@app.post("/kpi/compute", tags=["10회차"])
def kpi_compute(kpi_date: date, db=Depends(get_session)):
    rows = kpi_mod.compute_kpis(db, kpi_date)
    kpi_mod.save_kpis(db, rows)
    miss = [r for r in rows
            if not kpi_mod.achieved(kpi_mod.SPEC_BY_CODE[r["kpi_code"]], r["kpi_value"])]
    for r in rows:
        spec = kpi_mod.SPEC_BY_CODE[r["kpi_code"]]
        mark = "달성" if kpi_mod.achieved(spec, r["kpi_value"]) else "미달"
        log.info("  %-16s %8.1f  (목표 %6.1f)  %s", r["kpi_code"], r["kpi_value"],
                 r["target_value"], mark)
    return {"kpi_date": str(kpi_date), "saved": len(rows), "missed": len(miss)}


@app.get("/kpi/daily", tags=["10회차"])
def kpi_daily(kpi_date: date | None = None, scope: str = "ALL", db=Depends(get_session)):
    if kpi_date is None:
        row = fetch_one(db, "SELECT MAX(kpi_date) AS d FROM kpi_daily")
        kpi_date = row["d"] if row and row["d"] else date.today()
    items = kpi_mod.load_kpis(db, kpi_date, scope)
    return {"kpi_date": str(kpi_date), "items": items,
            "missing": kpi_mod.missing_kpis(items)}


@app.get("/report/weekly", tags=["10회차"])
def report_weekly(week_end: date, db=Depends(get_session)):
    return report_mod.weekly_report(db, week_end)


@app.get("/report/weekly.html", response_class=HTMLResponse, tags=["10회차"])
def report_weekly_html(week_end: date, db=Depends(get_session)):
    return report_mod.render_html(report_mod.weekly_report(db, week_end))
