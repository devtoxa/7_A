# 스마트물류 예측 관리 · 실습 소스코드 — 05회차까지

> AI활용 스마트물류 통합관리 플랫폼 과정
> 7번 과목 「스마트물류 운영 및 분석」 — 스마트물류 예측 관리 (40시간 · 10회차)

이 압축 파일은 **5회차 「예측 정확도 모니터링과 경보」까지** 만든 코드만 담고 있습니다.
회차가 올라갈 때마다 파일이 하나씩 늘어나고, 10회차 압축이 전체 완성본입니다.

## 이번 회차 안내서

👉 **`sessions/05_monitoring/README.md`** — 목표 · 다루는 파일 · 실습 명령 · 체크포인트

## 처음 시작할 때 (이 압축만 받은 경우)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS / Linux: source .venv/bin/activate)
pip install -r requirements.txt
set PYTHONPATH=ai-server            # Windows   (macOS / Linux: export PYTHONPATH=ai-server)

python -m scripts.generate_data
python -m scripts.init_db
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30
```

앞 회차에서 이미 만든 `smartlogi.db` · `data/` · `artifacts/` 가 있다면 그 폴더를 그대로 옮겨 와도 됩니다.

## 이번 회차에 새로 들어온 파일

- `ai-server/app/alerts.py`
- `scripts/backfill_metrics.py`
- `web-client/src/pages/MonitoringPage.jsx`

## 회차별 안내서

| 회차 | 주제 | 안내서 |
|---|---|---|
| 1 | 예측 운영의 개념과 아키텍처 | `sessions/01_architecture/` |
| 2 | FastAPI 예측 API 구현 | `sessions/02_serving/` |
| 3 | Spring Boot ↔ FastAPI 연계 | `sessions/03_spring/` |
| 4 | 예측 결과 저장과 React 대시보드 | `sessions/04_dashboard/` |
| 5 | 예측 정확도 모니터링과 경보 | `sessions/05_monitoring/` |

## 띄울 서버

| 서버 | 포트 | 실행 |
|---|---|---|
| FastAPI | 8000 | `cd ai-server && uvicorn app.main:app --reload --port 8000` |
| Spring | 8080 | `cd api-server && ./gradlew bootRun` (Windows: `.\gradlew bootRun`, IntelliJ: `LogiApplication` ▶) |
| React | 5173 | `cd web-client && npm install && npm run dev` |

## 강사용 완성본

| 폴더 | 내용 |
|---|---|
| `solutions/03_fallback/` | 3회차 심화 과제 — `SavedForecastRepository` JdbcTemplate 구현. 덮어쓰면 FastAPI 를 꺼도 `CACHED` 로 화면 유지 |

## 참고

- `db/schema.sql` 은 10회차까지의 전체 설계입니다. 표마다 몇 회차에 쓰는지 주석이 달려 있습니다.
- `config.py` 의 설정값도 전 회차 공통입니다.
- 전체 18개 항목 점검(`scripts/smoke_test.py`)은 10회차 압축에 들어 있습니다.

---

부산IT교육센터 · 라이스리치AI
