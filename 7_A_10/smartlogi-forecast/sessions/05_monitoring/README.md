# 5회차 · 예측 정확도 모니터링과 경보

## 이 회차의 목표

어제 예측과 오늘 실적을 비교해 정확도를 매일 기록하고, 임계값을 넘으면 알립니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `ai-server/app/metrics.py` | MAE · MAPE · WAPE · bias 계산과 저장 |
| `ai-server/app/alerts.py` | 2일 연속 초과일 때만 울리는 경보 |
| `scripts/backfill_metrics.py` | 과거 기간 지표 백필 |
| `web-client/src/pages/MonitoringPage.jsx` | 정확도 추이 화면 |

## 실습 순서

```bash
export PYTHONPATH=ai-server

# 1) 하루치 계산 (Swagger 에서 POST /metrics/compute 로 해도 됩니다)
python - <<'PY'
from datetime import date
from app.db import session_scope
from app import metrics as M
with session_scope() as db:
    rows = M.compute_daily(db, date(2026,3,20), scopes=("ALL","음료","기획상품"))
    M.save_metrics(db, rows)
    for r in rows: print(r["scope"], r["horizon_days"], r["mape"], r["sample_count"])
PY

# 2) 2주치 백필 (3교시 차트에 필요)
python -m scripts.backfill_metrics --from 2026-03-06 --to 2026-03-30 --skip-drift --skip-kpi
```

## 체크포인트 (실측 기준)

아래 값은 실습 데이터(120품목, 2026-03-06 ~ 03-30 백필)로 직접 돌려 본 결과입니다.

- `prediction_metric` 에 402건, `alert` 에 22건(WARN 13 · CRITICAL 9)이 쌓인다
- `GET /metrics/accuracy` 가 1 · 3 · 7일 앞 모두 응답한다 (`sample_count` 는 매일 120 = 품목 수)
- **주말(토 · 일)에 MAPE 가 크게 튄다** — 평일 평균 11.1%, 주말 평균 18.9% (`bias` +130 ~ +253 → 과소예측)
- horizon 별 차이는 작다 — 같은 기간(03-12 ~ 03-30) 평균 1일 13.3% · 3일 13.1% · 7일 12.2%
  - 이론상으로는 먼 날일수록 오차가 커지지만, 이 데이터에서는 주말 패턴이 오차를 지배해서
    horizon 차이가 드러나지 않습니다. "왜 이론과 다른가" 를 토론 주제로 쓰세요
- `scope='음료'` 의 MAPE 가 `ALL` 보다 나쁘다 — 1일 앞 평균 음료 30.4% · ALL 13.6% (6회차의 복선)
- 오차 상위 품목: B-122 · B-102 · B-100 (음료, bias +160 ~ +196), C-111 · C-106 (기획상품)

## 화면에서 확인

- 위쪽 **모니터링** 탭 → 1일 · 3일 · 7일 앞 버튼으로 MAPE 추이를 바꿔 봅니다
- 차트의 붉은 점선은 `MonitoringPage.jsx` 의 `THRESHOLD = 11` (화면용 기준선) 입니다.
  실제 경보는 아래 `config.py` 의 9% · 13% 로 판단하므로 두 값이 다른 것이 정상입니다
- 수요 예측 탭의 KPI 카드(MAPE · 결품 · 발주)는 실습 소스에서 연결하지 않아 `-` 로 보입니다 (10회차까지 동일).
  `GET /metrics/accuracy` 의 최근 값을 MAPE 카드에 넣어 보는 것이 이 회차의 심화 과제입니다

## 측정 기준 (config.py)

| 항목 | 값 | 의미 |
|---|---|---|
| `MIN_ACTUAL_FOR_MAPE` | 5 | 실적 5박스 미만인 날은 MAPE 계산 제외 |
| `MIN_SAMPLE_FOR_METRIC` | 10 | 표본이 이보다 적으면 기록하지 않음 |
| `ALERT_WARN_MAPE` | 9.0 | 경고 임계값 |
| `ALERT_CRITICAL_MAPE` | 13.0 | 위험 임계값 |

이 데이터에서는 평일에도 MAPE 가 9% 를 넘는 날이 많아(25일 중 24일) 경보가 거의 매일 울립니다.
"임계값을 과거 분포로 다시 정하면 몇 % 가 적당한가" 를 직접 계산해 보세요 — 평일만 보면 중앙값 10.8%, 최댓값 13.8% 입니다.
현장에서도 반드시 과거 분포를 보고 다시 정합니다.
