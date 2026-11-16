"""
FastAPI 엔트리포인트
--------------------
이 파일은 5회차까지의 엔드포인트만 담고 있습니다. (회차를 주석과 tags 로 표시)
실행:  uvicorn app.main:app --reload --port 8000
문서:  http://127.0.0.1:8000/docs
"""
import logging
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse

from app import metrics as metrics_mod
from app.alerts import check_alert, save_alert
from app.config import ARTIFACT_DIR, HORIZON
from app.db import fetch_all, fetch_one, get_session, upsert
from app.errors import ForecastError, ModelNotLoaded
from app.loader import load_history, load_history_bulk
from app.predictor import Predictor
from app.schemas import BatchResult, PredictPoint, PredictRequest, PredictResponse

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
              description="7번 과목 실습용 예측 서버 — 5회차까지", version="1.0.0",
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
             scope: str = "ALL", db=Depends(get_session)):
    sql = """SELECT * FROM prediction_metric
             WHERE metric_date BETWEEN :f AND :t AND scope = :sc"""
    if horizon:
        sql += " AND horizon_days = :h"
    sql += " ORDER BY metric_date, horizon_days"
    return fetch_all(db, sql, f=str(date_from), t=str(date_to), h=horizon, sc=scope)


@app.get("/alerts", tags=["5회차"])
def alerts(date_from: date, date_to: date, db=Depends(get_session)):
    return fetch_all(db, """SELECT * FROM alert WHERE alert_date BETWEEN :f AND :t
                            ORDER BY alert_date DESC""", f=str(date_from), t=str(date_to))
