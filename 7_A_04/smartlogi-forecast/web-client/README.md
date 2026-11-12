# web-client (React + Vite)

4회차에서 만드는 대시보드입니다. 5 · 8 · 9 · 10회차 화면도 탭으로 들어 있습니다.

## 실행

```bash
cd web-client
npm install
npm run dev          # http://localhost:5173
```

세 서버가 모두 떠 있어야 화면이 채워집니다.

| 서버 | 포트 | 실행 (프로젝트 루트에서) |
|---|---|---|
| FastAPI | 8000 | `uvicorn app.main:app --app-dir ai-server --reload --port 8000` |
| Spring | 8080 | Windows: `cd api-server` → `.\gradlew bootRun` · macOS/Linux: `cd api-server && ./gradlew bootRun` |
| React | 5173 | Windows: `cd web-client` → `npm run dev` · macOS/Linux: `cd web-client && npm run dev` |

> **Windows(PowerShell) 참고**: `&&` 는 PowerShell 5.1에서 동작하지 않습니다. `cd` 후 명령을 따로 실행하거나, FastAPI 는 `--app-dir ai-server` 옵션을 쓰세요. 한글이 깨져 보이면 `chcp 65001` 을 한 번 실행하세요.

Spring 을 띄우지 않았다면 `수요 예측` 탭만 오류가 납니다.
나머지 탭은 `/ai` 프록시로 FastAPI 를 직접 부르므로 정상 동작합니다.

## 회차별 파일

| 회차 | 파일 |
|---|---|
| 4 | `vite.config.js` (프록시), `api/forecast.js`, `hooks/useAsync.js` |
| 4 | `components/*` — Skeleton · ErrorBox · CachedBanner · SkuPicker · KpiCards · ForecastChart |
| 4 | `utils/toRows.js` — 선이 끊기지 않게 하는 경계 처리 |
| 5 | `pages/MonitoringPage.jsx` — 정확도 추이와 임계선 |
| 8·9 | `pages/OrdersPage.jsx` — 발주 제안 목록 |
| 10 | `pages/KpiPage.jsx` — KPI 대시보드 |
