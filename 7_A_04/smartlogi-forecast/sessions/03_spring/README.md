# 3회차 · Spring Boot ↔ FastAPI 연계

## 이 회차의 목표

업무 서버(Spring)가 AI 서버(FastAPI)를 호출하게 만들고, **장애에 견디는 호출**을 구현합니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `api-server/build.gradle` | 의존성 (Web + WebFlux + Validation) |
| `api-server/src/main/resources/application.yml` | AI 서버 주소 · 타임아웃 · 재시도 설정 |
| `.../config/WebClientConfig.java` | 연결 2초 · 응답 5초 타임아웃 |
| `.../forecast/ForecastClient.java` | 호출 · 재시도(backoff) · 오류 번역 |
| `.../forecast/ForecastService.java` | 폴백 (AI 서버가 죽어도 화면은 산다) |
| `.../forecast/exception/*` | 2회차의 code 를 Java 예외로 |

## 실습 순서

```bash
# FastAPI 가 떠 있는 상태에서
cd api-server
./gradlew bootRun          # Windows: .\gradlew bootRun  ·  IntelliJ: LogiApplication ▶ (api-server/README.md 참고)

curl "http://localhost:8080/api/forecast?sku=A-100&days=7"
```

## 장애 재현 실습

1. FastAPI 터미널에서 `Ctrl+C` 로 서버를 끕니다
2. 같은 curl 을 다시 실행합니다
3. Spring 로그에 `retry 1/2`, `retry 2/2` → `AI 서버 호출 실패, DB 값으로 대체합니다` 가 찍히는지 확인합니다
4. 아래 과제(`SavedForecastRepository`)를 채운 뒤라면 `source: "CACHED"` 로 200 응답이 옵니다
   (과제 전에는 `503 FORECAST_UNAVAILABLE` — 이것도 정상입니다)

## 체크포인트

- AI 서버가 켜져 있을 때 → `source: "LIVE"`
- AI 서버를 껐을 때 → 과제를 채운 뒤에는 에러가 아니라 200 응답 (폴백). 과제 전에는 503 `FORECAST_UNAVAILABLE`
- 없는 SKU → 404 (폴백하지 않음. 사용자 잘못은 그대로 알린다)

## 과제

`SavedForecastRepository` 는 자리만 만들어 두었습니다.
JdbcTemplate 으로 `prediction_result` 를 직접 읽도록 채워 보세요.

막히면 강사용 완성본 `solutions/03_fallback/` 을 참고하세요. 파일 3개(저장소 · build.gradle · application.yml)를
덮어쓰면 SQLite `smartlogi.db` 를 직접 읽어 폴백이 동작합니다. 적용 방법은 그 폴더의 README 에 있습니다.
