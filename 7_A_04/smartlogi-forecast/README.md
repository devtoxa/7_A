# 스마트물류 예측 관리 · 실습 소스코드 — 04회차까지

> AI활용 스마트물류 통합관리 플랫폼 과정
> 7번 과목 「스마트물류 운영 및 분석」 — 스마트물류 예측 관리 (40시간 · 10회차)

이 압축 파일은 **4회차 「예측 결과 저장과 React 대시보드」까지** 만든 코드만 담고 있습니다.
회차가 올라갈 때마다 파일이 하나씩 늘어나고, 10회차 압축이 전체 완성본입니다.

## 이번 회차 안내서

👉 **`sessions/04_dashboard/README.md`** — 목표 · 다루는 파일 · 실습 명령 · 체크포인트

## 처음 시작할 때 (이 압축만 받은 경우)

```bash
python -m venv .venv
.venv\Scripts\activate            # Windows   (macOS / Linux: source .venv/bin/activate)
pip install -r requirements.txt

# 아래 명령은 프로젝트 루트에서 실행합니다. (PYTHONPATH 설정은 필요 없습니다)
python -m scripts.generate_data
python -m scripts.init_db
python -m scripts.train --from 2023-04-01 --to 2026-03-04 --version v1 --activate
python -m scripts.run_batch --from 2026-03-05 --to 2026-03-30
```

앞 회차에서 이미 만든 `smartlogi.db` · `data/` · `artifacts/` 가 있다면 그 폴더를 그대로 옮겨 와도 됩니다.

## 이번 회차에 새로 들어온 파일

- `web-client/README.md`
- `web-client/index.html`
- `web-client/package.json`
- `web-client/vite.config.js`
- `web-client/src/main.jsx`
- `web-client/src/styles.css`
- `web-client/src/api`
- `web-client/src/hooks`
- `web-client/src/utils`
- `web-client/src/components`
- `web-client/src/pages/ForecastPage.jsx`

## 회차별 안내서

| 회차 | 주제 | 안내서 |
|---|---|---|
| 1 | 예측 운영의 개념과 아키텍처 | `sessions/01_architecture/` |
| 2 | FastAPI 예측 API 구현 | `sessions/02_serving/` |
| 3 | Spring Boot ↔ FastAPI 연계 | `sessions/03_spring/` |
| 4 | 예측 결과 저장과 React 대시보드 | `sessions/04_dashboard/` |

## 띄울 서버

| 서버 | 포트 | 실행 (프로젝트 루트에서) |
|---|---|---|
| FastAPI | 8000 | `uvicorn app.main:app --app-dir ai-server --reload --port 8000` |
| Spring | 8080 | Windows: `cd api-server` → `.\gradlew bootRun` · macOS/Linux: `cd api-server && ./gradlew bootRun` · IntelliJ: `LogiApplication` ▶ |
| React | 5173 | Windows: `cd web-client` → `npm install` → `npm run dev` · macOS/Linux: `cd web-client && npm install && npm run dev` |

> **Windows(PowerShell) 참고**
> - `&&` 는 PowerShell 5.1에서 지원되지 않습니다. `cd` 후 명령을 따로 실행하거나, FastAPI 는 위처럼 `--app-dir ai-server` 옵션을 쓰세요.
> - 한글이나 에러 메시지가 깨져 보이면 먼저 `chcp 65001` 을 실행하세요. (Windows Terminal · VS Code 터미널은 기본 UTF-8 이라 그럴 필요 없습니다.)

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
