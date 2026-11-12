# api-server (Spring Boot)

3회차에서 만드는 업무 서버입니다. React 와 FastAPI 사이에 서서
**업무 규칙**과 **장애 대응**을 담당합니다.

## IntelliJ 에서 열고 실행하기

1. IntelliJ → **File › Open** → `api-server` 폴더를 선택합니다
   (상위 `smartlogi-forecast` 폴더가 아니라 `build.gradle` 이 있는 이 폴더입니다)
2. 오른쪽 아래 **Load Gradle Project** 가 뜨면 누릅니다. 의존성 내려받기에 처음 한 번 1~3분 걸립니다
3. JDK 17 이 없어도 됩니다 — Gradle 이 자동으로 내려받습니다
   (`settings.gradle` 의 foojay 플러그인). File › Project Structure › SDK 는 17 이상이면 됩니다
4. `src/main/java/com/bsp/logi/LogiApplication.java` 를 열고 `main` 옆 ▶ 를 누릅니다
5. 콘솔에 `Tomcat started on port 8080` 이 찍히면 성공입니다

## 명령줄에서 실행하기

```bash
cd api-server
./gradlew bootRun          # macOS / Linux
.\gradlew bootRun          # Windows (PowerShell)
```

- 포트: 8080
- FastAPI(8000)가 먼저 떠 있어야 정상 동작합니다.

## 확인

```bash
curl "http://localhost:8080/api/forecast?sku=A-100&days=7"
```

`"source":"LIVE"` 와 7일치 `predictions`, 14일치 `actuals`(실적) 가 오면 정상입니다.
`actuals` 는 FastAPI 의 `GET /actuals` 에서 받아 그대로 실어 보냅니다. 화면의 실적 선(실선)이 이 값입니다.

## 예측 기준일

`application.yml` 의 `forecast.base-date` (기본 `2026-03-30`) 를 기준으로 예측합니다.
실습 데이터가 2026-03-31 까지만 있어서, 오늘 날짜로 부르면
`NOT_ENOUGH_HISTORY` (최근 28일 실적 없음) 가 납니다. 값을 비우면 오늘 기준으로 바뀝니다.

## 회차별 파일

| 회차 | 파일 |
|---|---|
| 3 | `config/WebClientConfig.java` — 타임아웃 설정 |
| 3 | `forecast/ForecastClient.java` — 호출 · 재시도 · 오류 번역 |
| 3 | `forecast/ForecastService.java` — 폴백 |
| 3 | `forecast/exception/*` — 예외 매핑 |
| 4 | `config/CorsConfig.java` — 개발용 CORS |
| 4 | `forecast/ForecastController.java` — 화면용 API |
| 4 | `forecast/ForecastClient.java` 의 `actuals()` · `ForecastService.actualsOf()` — 차트의 실적 선 |

## 과제

`SavedForecastRepository` 는 자리만 만들어 두었습니다.
JdbcTemplate 이나 JPA 로 `prediction_result` 를 직접 읽도록 바꾸면
AI 서버가 완전히 죽어도 폴백이 동작합니다. (3회차 심화)
과제를 채우기 전에는 AI 서버를 끄면 `503 FORECAST_UNAVAILABLE` 이 나오는 것이 정상입니다.

강사용 완성본은 `../solutions/03_fallback/` 에 있습니다. 파일 3개를 덮어쓰면
AI 서버를 꺼도 `"source":"CACHED"` 로 200 이 오고, 화면에 노란 배너가 뜹니다.
