# 2회차 · FastAPI 예측 API 구현

## 이 회차의 목표

모델을 서버 시작 시점에 한 번만 올리고, 단건 예측과 배치 예측을 만듭니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `ai-server/app/model_def.py` | 모델 정의 (PyTorch LSTM / scikit-learn 두 백엔드) |
| `ai-server/app/predictor.py` | 아티팩트를 메모리에 올려 두는 예측기 |
| `ai-server/app/loader.py` | 실적 조회 |
| `ai-server/app/schemas.py` | 요청 · 응답 형식 (Pydantic) |
| `ai-server/app/errors.py` | 실패 유형별 예외 |
| `scripts/train.py` | 학습 → 아티팩트 저장 → DB 등록 |
| `scripts/run_batch.py` | 배치 예측 생성 |

## 실습 순서

```bash
# 프로젝트 루트에서 실행합니다. (PYTHONPATH 설정은 필요 없습니다)

# 1) 모델 학습 (v1). 드리프트가 시작되기 전까지만 학습합니다.
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate

# 2) 서버 재시작 → 모델이 메모리에 올라옵니다
#    (PowerShell 에서는 `cd ai-server && ...` 가 안 되므로 `--app-dir` 을 쓰거나 cd 후 실행)
uvicorn app.main:app --app-dir ai-server --reload --port 8000
```

Swagger 에서 확인:

```json
POST /predict
{ "sku_code": "A-100", "base_date": "2026-03-04", "horizon": 7 }
```

```bash
# 3) 배치 예측 (5회차에서 쓸 데이터를 만들어 둡니다)
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30
```

## 체크포인트

- `GET /health` 의 `model_version` 이 `demand_..._v1` 로 채워진다
- 터미널에 `model loaded: ...` 가 **한 번만** 찍힌다
- `POST /predict` 가 7일치를 돌려준다
- 없는 SKU(`Z-999`) → 404, `horizon: 100` → 422
- 같은 배치를 두 번 돌려도 건수가 늘지 않는다 (UPSERT · 멱등성)

## 참고

`MODEL_BACKEND` 환경변수로 백엔드를 고를 수 있습니다.

```bash
MODEL_BACKEND=sklearn python -m scripts.train ...   # torch 없이도 전 회차 실습 가능
MODEL_BACKEND=torch   python -m scripts.train ...   # GPU / Colab
```
