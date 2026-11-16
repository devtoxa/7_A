# web-client (React + Vite)

4회차에서 만드는 대시보드입니다. 5 · 8 · 9 · 10회차 화면도 탭으로 들어 있습니다.

## 실행

```bash
cd web-client
npm install
npm run dev          # http://localhost:5173
```

세 서버가 모두 떠 있어야 화면이 채워집니다.

| 서버 | 포트 | 실행 |
|---|---|---|
| FastAPI | 8000 | `cd ai-server && uvicorn app.main:app --reload --port 8000` |
| Spring | 8080 | `cd api-server && ./gradlew bootRun` |
| React | 5173 | `cd web-client && npm run dev` |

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
