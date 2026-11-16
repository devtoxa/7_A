# [강사용] 3회차 심화 과제 완성본 — DB 폴백

AI 서버(FastAPI)를 꺼도 화면이 살아 있게 만드는 완성본입니다.
`SavedForecastRepository` 를 JdbcTemplate 으로 채워, 배치가 미리 저장한
`prediction_result` · `sales_actual` 을 Spring 이 **직접** 읽습니다.

> 수업에서는 학생이 먼저 직접 채워 보게 하고, 막히면 이 폴더를 보여 주세요.

## 들어 있는 파일

| 파일 | 덮어쓸 위치 | 바뀐 점 |
|---|---|---|
| `SavedForecastRepository.java` | `api-server/src/main/java/com/bsp/logi/forecast/` | JdbcTemplate 으로 4개 메서드 구현 |
| `build.gradle` | `api-server/` | `spring-boot-starter-jdbc` · `sqlite-jdbc` · `postgresql` 추가 |
| `application.yml` | `api-server/src/main/resources/` | `spring.datasource` 추가 (기본 `../smartlogi.db`) |

## 적용 방법

```powershell
# smartlogi-forecast 폴더에서 (Windows PowerShell)
copy solutions\03_fallback\SavedForecastRepository.java api-server\src\main\java\com\bsp\logi\forecast\
copy solutions\03_fallback\build.gradle               api-server\
copy solutions\03_fallback\application.yml            api-server\src\main\resources\
```

```bash
# macOS / Linux
cp solutions/03_fallback/SavedForecastRepository.java api-server/src/main/java/com/bsp/logi/forecast/
cp solutions/03_fallback/build.gradle                 api-server/
cp solutions/03_fallback/application.yml              api-server/src/main/resources/
```

IntelliJ 에서는 파일을 덮어쓴 뒤 오른쪽 위 **Gradle 새로고침(🐘↻)** 을 한 번 누르고 다시 실행합니다.

## 전제 조건

- `smartlogi.db` 가 `smartlogi-forecast/` 바로 아래에 있고, **5회차 배치(`batch`)** 까지 돌아
  `prediction_result` 에 값이 있어야 합니다. (`run_7A04.bat` 은 처음 실행 때 자동으로 만듭니다)
- Spring 을 `api-server` 폴더에서 실행해야 `../smartlogi.db` 가 맞게 잡힙니다.
  (`gradlew bootRun` · IntelliJ 기본 설정 모두 해당)

## 확인 순서 (실측)

1. 세 서버를 모두 띄우고 화면을 엽니다 → 차트 위 배너 없음, `source: "LIVE"`
2. FastAPI 창에서 `Ctrl+C`
3. 화면에서 품목을 다시 누르거나 아래 curl 실행

```bash
curl "http://localhost:8080/api/forecast?sku=A-100&days=7"
```

```json
{"skuCode":"A-100","source":"CACHED","modelVersion":"demand_ridge_window_v1",
 "basedOn":"2026-03-30T03:00:00", "predictions":[{"target_date":"2026-03-31","predicted_qty":476.72}, …],
 "actuals":[{"date":"2026-03-17","qty":479.0}, …]}
```

- HTTP 200, 화면에 노란 배너 「AI 서버 연결이 원활하지 않아 2026-03-30T03:00:00 기준 저장된 예측을 표시합니다」
- 실적 선도 DB 에서 읽어 그대로 그려집니다
- Spring 로그: `retry 1/2` → `retry 2/2` → `AI 서버 호출 실패, DB 값으로 대체합니다`

> LIVE 값(476.7)과 CACHED 값(476.72)이 소수 자리만 다른 것은 정상입니다.
> FastAPI 는 응답에서 소수 첫째 자리로 반올림하고, DB 에는 둘째 자리까지 저장돼 있기 때문입니다.

## PostgreSQL 을 쓸 때

환경변수로 주소만 바꾸면 됩니다. 코드는 그대로입니다.

```powershell
$env:DB_JDBC_URL="jdbc:postgresql://localhost:5432/smartlogi"
$env:DB_DRIVER="org.postgresql.Driver"
$env:DB_USER="logi"; $env:DB_PASSWORD="logi1234"
.\gradlew bootRun
```

## 핵심 쿼리

```sql
-- 기준일 이후를 예측한 '가장 최근 배치' 의 결과만
SELECT target_date, predicted_qty
  FROM prediction_result
 WHERE sku_code = ? AND target_date > ?
   AND predicted_at = (SELECT MAX(predicted_at) FROM prediction_result
                        WHERE sku_code = ? AND target_date > ?)
 ORDER BY target_date
 LIMIT ?;
```

SQLite 는 날짜를 `'YYYY-MM-DD'` 문자열로 저장하므로, 저장소가 DB 종류를 보고
날짜 파라미터를 문자열(SQLite) 또는 `LocalDate`(PostgreSQL) 로 넘깁니다.
