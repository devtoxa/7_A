# 스마트물류 예측 관리 · 4회차 시리즈

> 7번 과목 「스마트물류 운영 및 분석」 — 스마트물류 예측 관리 실습 프로젝트 소개 사이트

과거 출고 실적을 학습해 향후 7일의 수요를 예측하고, 그 결과를 DB에 저장한 뒤
Spring Boot 업무 서버와 React 대시보드까지 연결한 실습 프로젝트입니다.

이 사이트는 소스 코드를 그대로 나열하는 대신, **1회차부터 4회차까지의 설계와 구현을
회차별 정적 페이지로 소개**하는 데 목적이 있습니다. 모든 페이지는 외부 CDN 없이
HTML · CSS · JavaScript만으로 동작합니다.

---

## 1. 사이트 구성

| 경로 | 페이지 | 내용 |
|---|---|---|
| `index.html` | 시리즈 홈 | 4회차 소개, 전체 아키텍처, 데이터·모델 요약, 기술 스택, 5~10회차 예정 로드맵, 개인정보 안내 |
| `7_A_01/index.html` | 1회차 | 예측 운영의 개념, MLOps 4축, 4계층 아키텍처, DB 스키마, 합성 데이터, `GET /health` |
| `7_A_02/index.html` | 2회차 | `lifespan` 모델 로딩, 단건·배치 예측 API, UPSERT 멱등성, 모델 아티팩트, 오류 처리 |
| `7_A_03/index.html` | 3회차 | Spring Boot ↔ FastAPI 연계, 타임아웃·재시도, DB 폴백, `LIVE`/`CACHED` |
| `7_A_04/index.html` | 4회차 | React + Recharts 대시보드, 실적·예측 차트, 3가지 UI 상태, race condition 처리 |
| `assets/site.css` | 공통 스타일 | 색상 변수, 레이아웃, 카드, 표, 코드 블록, 반응형 |
| `assets/site.js` | 공통 스크립트 | 모바일 메뉴, 스크롤 등장 효과 |
| `post.txt` | 블로그 글 | 4회차 시리즈를 하나의 사이트로 묶은 이야기 |

각 회차 페이지는 상단의 `01 / 02 / 03 / 04` 내비게이션과 하단의 이전·다음 링크로
서로 연결됩니다. 시리즈 홈은 `index.html` 하나로 동작합니다.

---

## 2. 회차별 핵심 내용

### 1회차 — 예측 운영의 개념과 아키텍처

- 모델 개발과 예측 운영의 차이
- 데이터 드리프트와 컨셉 드리프트
- MLOps 4축: 서빙 · 모니터링 · 재학습 · 업무 연계
- React → Spring Boot → FastAPI → Database 4계층 구조
- 배치 예측을 기본으로 하는 네 가지 이유
- DB 4개 테이블
  - `sales_actual` — 실제 출고 실적
  - `prediction_result` — 예측 결과
  - `model_version` — 모델 이력
  - `prediction_metric` — 성능 지표
- `predicted_at`과 `target_date`를 분리하는 이유
- 모델 아티팩트 4종과 트레이닝-서빙 스큐
- 합성 데이터 생성, 스키마 적재, FastAPI 헬스체크

### 2회차 — FastAPI 예측 API 구현

- 서버 시작 시 `lifespan`으로 active 모델을 한 번만 로딩
- 단건 예측 `POST /predict`
- 전체 SKU 배치 예측 `POST /predict/batch`
- 같은 배치를 다시 실행해도 중복이 생기지 않는 UPSERT
- 28일 입력 → 7일 예측
- scikit-learn · PyTorch 두 백엔드 선택
- 검증 MAPE 11.354% (실습 데이터 기준)
- 404 · 422 · 503 오류 구분

### 3회차 — Spring Boot ↔ FastAPI 연계

- WebClient 기반 AI 서버 호출
- 연결 2초 · 응답 5초 타임아웃
- backoff를 포함한 재시도
- AI 서버 장애 시 DB 저장값으로 폴백
- 응답의 `source` 값으로 `LIVE` / `CACHED` 구분
- 없는 SKU는 404로 응답하고 폴백하지 않음
- SQLite 기본 구성, PostgreSQL 선택 구성

### 4회차 — 예측 결과 저장과 React 대시보드

- React 18 + Vite 개발 서버
- Recharts로 실적 실선 · 예측 점선 표시
- 최근 14일 실적과 다음 7일 예측의 경계 연결
- 로딩 · 성공 · 실패 3가지 화면 상태
- 스켈레톤 UI와 오류 박스
- `CACHED` 상태를 알리는 배너
- `useAsync`의 `alive` 플래그로 race condition 방지
- `toRows`에서 숫자 변환과 경계 처리

---

## 3. 전체 아키텍처

```text
[React 대시보드 :5173]
        │  업무 API만 호출
        ▼
[Spring Boot 업무 서버 :8080]
        │  WebClient · 타임아웃 · 재시도
        ▼
[FastAPI 예측 서버 :8000]
        │  모델 추론
        ▼
[Database + 모델 아티팩트]
```

| 계층 | 역할 |
|---|---|
| React | 품목 선택, 실적·예측 차트, 로딩·성공·실패 상태 표시 |
| Spring Boot | 업무 API, AI 서버 호출, 타임아웃·재시도, 저장값 폴백 |
| FastAPI | 모델 로딩, 단건·배치 예측, 헬스체크 |
| Database | 실적, 예측 결과, 모델 버전, 성능 지표 저장 |

핵심 원칙은 **역할의 경계**입니다. FastAPI는 안전재고·발주 같은 업무 규칙을 모르고,
React는 예측을 계산하지 않으며, Spring Boot가 장애와 업무 흐름을 흡수합니다.

---

## 4. 데이터와 모델

| 항목 | 값 |
|---|---|
| 예측 대상 | 120개 SKU |
| 학습 데이터 | 2023-04-01 ~ 2026-03-31 (약 3년) |
| 모델 입력 | 최근 28일 일별 출고량 |
| 예측 지평 | 향후 7일 |
| 모델 버전 | `demand_ridge_window_v1` |
| 검증 MAPE | 11.354% (실습 데이터 기준) |
| 모델 백엔드 | scikit-learn Ridge Window / PyTorch LSTM |

데이터는 실제 기업 데이터가 아닌 **실습용 합성 데이터**입니다.
SKU, 출고 실적, 달력, 재고 데이터 모두 생성된 값이며 개인정보를 포함하지 않습니다.

### 예측 결과를 저장하는 방식

`prediction_result`에는 예측을 수행한 시점(`predicted_at`)과 예측 대상 날짜(`target_date`)를
함께 저장합니다. 같은 날짜를 7일 전에도, 1일 전에도 예측할 수 있고 값은 모두 다르기 때문입니다.
이 구조 덕분에 나중에 1일 전·3일 전·7일 전 예측의 정확도를 각각 검증할 수 있습니다.

---

## 5. 기술 스택

| 구분 | 기술 |
|---|---|
| Frontend | React 18, Vite 5, Recharts, CSS |
| Backend | Spring Boot 3.3, Java 17, WebClient, JdbcTemplate |
| AI & Data | FastAPI, Pydantic, scikit-learn, PyTorch, Pandas, NumPy |
| Database | SQLite (실습 기본), PostgreSQL (선택) |
| 배포 형태 | 정적 HTML · CSS · JavaScript |

---

## 6. 로컬에서 보기

별도 빌드 도구 없이 정적 서버만 있으면 됩니다.

```bash
# 7_A 폴더에서
python -m http.server 5500
```

브라우저에서 아래 주소를 엽니다.

```text
http://localhost:5500/
```

회차별 페이지는 다음 주소로 접근할 수 있습니다.

```text
http://localhost:5500/7_A_01/
http://localhost:5500/7_A_02/
http://localhost:5500/7_A_03/
http://localhost:5500/7_A_04/
```

> 파일 탐색기에서 `index.html`을 직접 열어도 되지만, 상대 경로와 스크립트 동작을
> 정확히 확인하려면 로컬 HTTP 서버 사용을 권장합니다.

---

## 7. GitHub Pages로 공개할 때

이 저장소의 `index.html`이 사이트 루트가 되도록 구성되어 있습니다.
GitHub Pages에서 **루트(`/`)를 배포 대상**으로 선택하면 됩니다.

```text
Settings → Pages → Build and deployment
Source: Deploy from a branch
Branch: main / (root)
```

배포 전 확인 사항:

- `index.html`과 `7_A_01`~`7_A_04` 폴더가 같은 기준 경로에 있어야 합니다.
- `assets/site.css`, `assets/site.js`의 상대 경로가 유지되어야 합니다.
- 소스 코드, `.env`, `.venv`, `.git`, DB 파일, PPTX, ZIP은 공개 페이지에 포함하지 않습니다.
- 공개 저장소에 민감한 파일이 남아 있지 않은지 한 번 더 확인합니다.

> 이 저장소는 현재 **로컬 페이지 제작**을 기준으로 구성되어 있습니다.
> 실제 배포 시에는 사이트 파일만 별도 저장소나 배포 디렉터리로 분리하는 것을 권장합니다.

---

## 8. 개인정보 · 보안 처리 원칙

이 사이트는 프로젝트 소개만을 위한 정적 페이지입니다. 다음 원칙을 지켰습니다.

1. **실명 · 이메일 · 전화번호 · 소속 · 계정명을 넣지 않습니다.**
2. **실제 기업 데이터나 실제 개인 정보를 사용하지 않습니다.**
3. **DB 접속 정보는 플레이스홀더만 사용합니다.**
   - 예: `postgresql+psycopg://<user>:<password>@localhost:5432/smartlogi`
4. **로컬 PC의 절대 경로를 노출하지 않습니다.**
5. **`.env`, `.venv`, `.git`, `smartlogi.db`, PPTX, ZIP, 소스 코드를 페이지에 링크하지 않습니다.**
6. 모든 페이지 하단에 실습용 합성 데이터 사용과 개인정보 미포함을 고지합니다.

---

## 9. 폴더 구조

```text
7_A/
├─ index.html                 # 시리즈 홈
├─ assets/
│  ├─ site.css                # 공통 디자인 시스템
│  └─ site.js                 # 모바일 메뉴 · 등장 효과
├─ 7_A_01/
│  └─ index.html              # 1회차 페이지
├─ 7_A_02/
│  └─ index.html              # 2회차 페이지
├─ 7_A_03/
│  └─ index.html              # 3회차 페이지
├─ 7_A_04/
│  └─ index.html              # 4회차 페이지
├─ readme.md                  # 이 문서
└─ post.txt                   # 블로그형 종합 소개
```

각 회차 폴더에는 원본 실습 소스가 함께 있을 수 있습니다.
페이지는 해당 폴더의 `index.html`만 사용하며, 소스 파일은 페이지에서 링크하지 않습니다.

---

## 10. 참고

- 검증 MAPE 11.354%는 실습용 합성 데이터 기준값이며 실제 운영 성과를 보장하지 않습니다.
- 5회차 이후의 모니터링 · 드리프트 · 재학습 · 안전재고 · 발주 · KPI 내용은
  시리즈 홈의 로드맵에 **예정**으로만 표시했습니다.
- 화면의 수치와 품목은 모두 예시이며 실제 데이터가 아닙니다.

---

실습용 합성 데이터로 제작된 교육 프로젝트 소개 페이지입니다.
