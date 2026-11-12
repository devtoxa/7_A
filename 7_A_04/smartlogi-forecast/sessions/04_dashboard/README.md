# 4회차 · 예측 결과 저장과 React 대시보드

## 이 회차의 목표

브라우저에서 예측을 눈으로 볼 수 있게 만듭니다. 화면의 세 가지 상태(로딩 · 성공 · 실패)를 모두 그립니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `web-client/vite.config.js` | CORS 를 피하는 개발 서버 프록시 |
| `web-client/src/api/forecast.js` | 서버 호출을 한 곳에 |
| `web-client/src/hooks/useAsync.js` | 세 상태 + 레이스 컨디션 방지 |
| `web-client/src/utils/toRows.js` | 선이 끊기지 않게 하는 경계 처리 |
| `web-client/src/components/*` | Skeleton · ErrorBox · CachedBanner · SkuPicker · KpiCards · ForecastChart |
| `web-client/src/pages/ForecastPage.jsx` | 조립 — `toRows(data, data.actuals)` 로 실적 + 예측 |
| `ai-server/app/main.py` 의 `GET /actuals` | 차트의 실적 선 (기준일까지 최근 14일 출고량) |

## 실습 순서

```bash
cd web-client
npm install
npm run dev            # http://localhost:5173
```

세 서버가 모두 떠 있어야 합니다 — FastAPI(8000) · Spring(8080) · React(5173).

## 체크포인트

- 왼쪽에서 품목을 바꾸면 오른쪽 차트가 다시 그려진다
- 차트에 **실적(실선, 03/17~03/30)** 과 **예측(점선, 03/31~04/06)** 이 이어져 그려진다
  (Spring 응답의 `actuals` 가 비어 있으면 예측 점선만 보입니다)
- KPI 카드 세 개가 `-` 로 보이는 것은 정상 — 실습 소스에서는 10회차까지 연결하지 않습니다 (5회차 심화 과제에서 MAPE 를 직접 연결)
- FastAPI 를 끄면 노란 배너(`CACHED`)가 뜨고 차트는 유지된다
  — **3회차 과제(`SavedForecastRepository`)를 채운 뒤에만** 해당합니다.
  과제 전이라면 빨간 오류 박스 「예측 정보를 제공할 수 없습니다」(503) 가 정상입니다.
  강사용 완성본: `solutions/03_fallback/`
- 없는 품목을 고르면 오류 박스에 **서버가 준 문구**가 그대로 나온다
- 빠르게 여러 번 클릭해도 화면이 어긋나지 않는다 (`useAsync` 의 `alive`)

## 흔한 실수

- 목록에 `key` 누락 → 엉뚱한 항목이 선택돼 보임
- `useEffect` 의존성 배열을 `[]` 로 둠 → 품목을 바꿔도 다시 안 부름
- 숫자를 문자열 그대로 넣음 → 선이 안 그려짐 (`Number()` 필수)
