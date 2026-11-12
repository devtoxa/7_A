"""
FastAPI 엔트리포인트 — 1회차
----------------------------
오늘은 서버를 띄우고 GET /health 가 200 을 돌려주게 합니다.
모델은 아직 없습니다 (2회차에서 채웁니다).
실행:  uvicorn app.main:app --reload --port 8000
문서:  http://127.0.0.1:8000/docs
"""
import logging
from datetime import datetime

from fastapi import FastAPI

logging.basicConfig(level=logging.INFO, format="%(levelname)-5s %(name)s - %(message)s")
log = logging.getLogger("forecast")

ml: dict = {}       # 전역 보관소 — 2회차에서 모델(predictor)을 여기에 올립니다

app = FastAPI(title="스마트물류 수요예측 API",
              description="7번 과목 실습용 예측 서버 — 1회차까지", version="1.0.0")


# ======================================================================
# 1회차 — 헬스체크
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
