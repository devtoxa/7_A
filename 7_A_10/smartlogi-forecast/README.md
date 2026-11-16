# 스마트물류 예측 관리 · 실습 소스코드

> AI활용 스마트물류 통합관리 플랫폼 과정
> 7번 과목 「스마트물류 운영 및 분석」 — 스마트물류 예측 관리 (40시간 · 10회차)

교안 1~10회차에서 만드는 코드를 **실제로 돌아가는 형태**로 담았습니다.
가상의 물류센터(BSP 스마트물류센터) 하나를 무대로, 10회차가 하나의 시스템으로 이어집니다.

---

## 1. 5분 만에 돌려 보기

```bash
# 1) 가상환경과 패키지
python -m venv .venv
.venv\Scripts\activate           # Windows
source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt

# 2) 파이썬 경로 지정 (매 터미널마다)
set PYTHONPATH=ai-server          # Windows
export PYTHONPATH=ai-server       # macOS / Linux

# 3) 데이터 → DB → 학습 → 예측 → 지표
python -m scripts.generate_data
python -m scripts.init_db
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30
python -m scripts.backfill_metrics --from 2026-03-06 --to 2026-03-30

# 4) 전체 점검 (18개 항목)
python -m scripts.smoke_test

# 5) 서버 실행
cd ai-server
uvicorn app.main:app --reload --port 8000     # http://127.0.0.1:8000/docs
```

DB 는 **SQLite 파일 하나**(`smartlogi.db`)로 동작합니다. 설치할 것이 없습니다.
PostgreSQL 을 쓰려면 `.env.example` 을 참고해 `DB_URL` 만 바꾸면 됩니다.

---

## 2. 폴더 구조

```
smartlogi-forecast/
├─ README.md                ← 지금 보고 있는 파일
├─ requirements.txt
├─ sessions/                ← 회차별 실습 안내서 (여기부터 읽으세요)
│  ├─ 01_architecture/README.md
│  ├─ 02_serving/README.md
│  │  … 10_kpi/README.md
├─ ai-server/               ← FastAPI (2 · 5 · 6 · 7 · 8 · 9 · 10회차)
│  ├─ app/
│  │  ├─ config.py          공통 설정
│  │  ├─ db.py              연결 · UPSERT
│  │  ├─ errors.py          실패 유형별 예외        (2회차)
│  │  ├─ model_def.py       LSTM / Ridge 두 백엔드  (2 · 7회차)
│  │  ├─ features.py        피처 생성 · 윈도우      (2 · 7회차)
│  │  ├─ loader.py          실적 조회               (2회차)
│  │  ├─ predictor.py       모델 상주 · 추론        (2회차)
│  │  ├─ schemas.py         요청 · 응답 형식        (2회차)
│  │  ├─ metrics.py         정확도 계산             (5회차)
│  │  ├─ alerts.py          경보                    (5회차)
│  │  ├─ drift.py           PSI                     (6회차)
│  │  ├─ residual.py        잔차 분석               (6회차)
│  │  ├─ inventory.py       안전재고 · ROP · EOQ    (8회차)
│  │  ├─ suggest.py         발주 제안 · 승인        (8 · 9회차)
│  │  ├─ dispatch.py        배차 계산               (9회차)
│  │  ├─ simulator.py       시나리오 시뮬레이션     (9회차)
│  │  ├─ kpi.py             KPI 6종                 (10회차)
│  │  ├─ report.py          주간 리포트             (10회차)
│  │  ├─ scheduler.py       새벽 배치               (7회차)
│  │  └─ main.py            엔드포인트 모음
│  ├─ templates/weekly.html 리포트 템플릿           (10회차)
│  └─ artifacts/            학습 결과 (자동 생성)
├─ api-server/              ← Spring Boot (3 · 4회차)
├─ web-client/              ← React + Vite (4 · 5 · 8 · 9 · 10회차)
├─ solutions/03_fallback/  강사용 완성본 — 3회차 DB 폴백 (덮어쓰면 CACHED 동작)
├─ db/schema.sql            전체 스키마 (회차별 주석)
├─ scripts/                 실행 스크립트
└─ data/                    합성 데이터 (자동 생성)
```

---

## 3. 회차별 안내

각 회차 폴더의 `README.md` 에 **목표 · 다루는 파일 · 실습 명령 · 체크포인트**가 있습니다.

| 회차 | 주제 | 안내서 |
|---|---|---|
| 1 | 예측 운영의 개념과 아키텍처 | `sessions/01_architecture/` |
| 2 | FastAPI 예측 API 구현 | `sessions/02_serving/` |
| 3 | Spring Boot ↔ FastAPI 연계 | `sessions/03_spring/` |
| 4 | 예측 결과 저장과 React 대시보드 | `sessions/04_dashboard/` |
| 5 | 예측 정확도 모니터링과 경보 | `sessions/05_monitoring/` |
| 6 | 데이터 · 컨셉 드리프트 진단 | `sessions/06_drift/` |
| 7 | 재학습 파이프라인과 버저닝 | `sessions/07_retrain/` |
| 8 | 안전재고 · 재주문점 · EOQ | `sessions/08_inventory/` |
| 9 | 발주 · 배차 연계와 시뮬레이션 | `sessions/09_order_dispatch/` |
| 10 | 물류 KPI 관리와 운영 리포트 | `sessions/10_kpi/` |

---

## 4. 실습 데이터에 대해

`scripts/generate_data.py` 가 만드는 가상 데이터입니다.

- 120개 품목 · 5개 카테고리 · 3년치(2023-04-01 ~ 2026-03-31) 일별 출고
- 요일 효과 · 연간 계절성 · 완만한 성장 추세 · 프로모션 효과
- **마지막 30일(2026-03-02 ~ 03-31) 동안 음료 카테고리에 드리프트를 주입**
  - ① 물량 수준이 +35% 까지 상승 (데이터 드리프트)
  - ② 요일 패턴이 바뀜 — 주말 ×2.1 · 평일 ×0.82 (컨셉 드리프트에 가까움)

마지막 항목이 핵심입니다. 2회차에서 **2026-03-04 까지만** 학습하기 때문에
아래 흐름이 **실제 숫자로** 재현됩니다.

| 회차 | 무슨 일이 일어나는가 | 숫자 |
|---|---|---|
| 5 | 정확도가 떨어지고 경보가 울린다 | 음료 MAPE 30.9% (생활용품 6.1%) |
| 6 | PSI 로 음료군을 특정한다 | 음료 PSI 2.61(경고) · 전체 0.08(안정) |
| 7 | 재학습하면 나아진다 | 음료 30.9% → 26.4% |
| 7 | 그런데 완전히는 회복되지 않는다 | 요일 패턴 변화는 피처 보강이 필요 |

마지막 줄이 중요합니다. **재학습이 만능이 아니라는 것**을
말이 아니라 숫자로 경험하게 만든 장치입니다.

---

## 5. PyTorch 없이도 돌아갑니다

`app/model_def.py` 는 두 가지 백엔드를 제공합니다.

| 백엔드 | 조건 | 용도 |
|---|---|---|
| `TorchLSTM` | `torch` 설치 + GPU/Colab | 강의 기본 |
| `RidgeWindow` | scikit-learn 만 있으면 됨 | 설치가 어려운 환경 |

```bash
MODEL_BACKEND=auto      # 기본값 — torch 가 있으면 torch, 없으면 sklearn
MODEL_BACKEND=torch
MODEL_BACKEND=sklearn
```

어느 쪽을 쓰든 저장 형식(`artifacts/<version>/`)과 API 는 같습니다.
**2회차에서 배운 "아티팩트는 한 묶음" 규칙을 두 백엔드가 똑같이 따릅니다.**

---

## 6. 세 서버를 모두 띄우는 법

| 서버 | 포트 | 실행 | 필요한 회차 |
|---|---|---|---|
| FastAPI | 8000 | `cd ai-server && uvicorn app.main:app --reload --port 8000` | 2회차부터 |
| Spring | 8080 | `cd api-server && ./gradlew bootRun` (Windows: `.\gradlew bootRun`, IntelliJ: `LogiApplication` ▶) | 3회차부터 |
| React | 5173 | `cd web-client && npm install && npm run dev` | 4회차부터 |

터미널 3개를 열어 두고 진행합니다.

---

## 7. 문제가 생기면

| 증상 | 확인할 것 |
|---|---|
| `ModuleNotFoundError: No module named 'app'` | `PYTHONPATH=ai-server` 를 설정했는지 |
| `아티팩트를 찾을 수 없습니다` | `scripts.train` 을 먼저 실행했는지 |
| `학습 데이터가 부족합니다` | `generate_data` → `init_db` 순서로 실행했는지 |
| 화면이 비어 있음 | 세 서버가 모두 떠 있는지, 브라우저 콘솔에 CORS 오류가 없는지 |
| 지표가 0건 | `run_batch` 로 예측을 먼저 만들었는지 |

가장 확실한 점검은 `python -m scripts.smoke_test` 입니다.

---

부산IT교육센터 · 라이스리치AI
