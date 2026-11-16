"""공통 설정. 환경변수로 덮어쓸 수 있습니다."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # ai-server/
PROJECT_DIR = BASE_DIR.parent                              # smartlogi-forecast/

DB_URL = os.getenv("DB_URL", f"sqlite:///{PROJECT_DIR / 'smartlogi.db'}")
ARTIFACT_DIR = Path(os.getenv("ARTIFACT_DIR", BASE_DIR / "artifacts"))
MODEL_BACKEND = os.getenv("MODEL_BACKEND", "auto")         # auto | torch | sklearn
DATA_DIR = PROJECT_DIR / "data"

# 모델 입력 규격 (4번 과목에서 정한 값과 동일해야 합니다)
WINDOW = 28
HORIZON = 7
FEATURE_COLS = ["qty", "dow", "promo", "holiday"]

# 5회차 측정 기준
MIN_ACTUAL_FOR_MAPE = 5
MIN_SAMPLE_FOR_METRIC = 10   # 관례는 30이지만 실습 데이터(120품목)에 맞춰 낮췄습니다
HORIZONS_TO_TRACK = (1, 3, 7)

# 5회차 경보 임계값
ALERT_WARN_MAPE = 9.0
ALERT_CRITICAL_MAPE = 13.0

# 6회차 드리프트 임계값
PSI_WARN = 0.10
PSI_CRITICAL = 0.25

# 8회차 재고 기본값
SERVICE_LEVEL_BY_GRADE = {"A": 0.98, "B": 0.95, "C": 0.90}
ORDER_COST = 45_000
HOLDING_COST_RATE = 0.18
