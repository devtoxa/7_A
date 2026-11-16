# 1회차 · 예측 운영의 개념과 시스템 아키텍처

## 이 회차의 목표

설계도를 먼저 그리고, DB 스키마를 만들고, FastAPI 서버를 띄워 `GET /health` 가 200 을 돌려주게 합니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `db/schema.sql` | 전체 테이블 설계. 오늘은 앞의 4개(sales_actual · prediction_result · model_version · prediction_metric)만 봅니다 |
| `ai-server/app/config.py` | 공통 설정 (window 28, horizon 7) |
| `ai-server/app/db.py` | DB 연결과 UPSERT 헬퍼 |
| `ai-server/app/main.py` | `GET /health` |
| `scripts/generate_data.py` | 실습용 합성 데이터 생성기 |
| `scripts/init_db.py` | 스키마 생성 + CSV 적재 |

## 실습 순서

```bash
# 0) 가상환경
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate        # macOS / Linux
pip install -r requirements.txt

# 1) 데이터 생성 (BSP 스마트물류센터 3년치)
export PYTHONPATH=ai-server       # Windows: set PYTHONPATH=ai-server
python -m scripts.generate_data

# 2) DB 생성과 적재 (기본은 SQLite 파일 하나)
python -m scripts.init_db

# 3) 서버 실행
cd ai-server
uvicorn app.main:app --reload --port 8000
```

## 체크포인트

- `http://127.0.0.1:8000/docs` 에 Swagger 가 뜬다
- `GET /health` 가 `{"status": "model_not_loaded", "model_version": null, ...}` 를 돌려준다
  (모델은 아직 없습니다. 2회차에서 채웁니다)

## 생각해 볼 것

- `prediction_result` 에 `predicted_at` 과 `target_date` 를 왜 나눠 두었을까요? (5회차에서 답이 나옵니다)
- `model_version` 의 `status` 컬럼은 왜 필요할까요? (7회차에서 답이 나옵니다)
