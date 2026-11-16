# 6회차 · 데이터 · 컨셉 드리프트 진단

## 이 회차의 목표

정확도가 왜 떨어졌는지 원인을 찾습니다. **합성 데이터에 실제로 드리프트가 들어 있습니다.**

> `scripts/generate_data.py` 는 마지막 30일(2026-03-02 ~ 03-31) 동안
> **음료 카테고리**에 두 가지 변화를 주입합니다.
>
> | 변화 | 내용 | 성격 |
> |---|---|---|
> | ① 레벨 상승 | 물량이 완만히 +35% 까지 상승 | 데이터 드리프트 |
> | ② 요일 패턴 변화 | 주말 ×2.1 · 평일 ×0.82 로 형태가 바뀜 | 컨셉 드리프트에 가까움 |
>
> ①만 있으면 모델이 최근 28일 창을 보며 어느 정도 따라갑니다.
> ②가 함께 있어야 "따라가지 못하는" 진짜 드리프트가 됩니다.
> 2회차에서 학습한 v1 모델은 이 변화를 보지 못했습니다.

## 다루는 파일

| 파일 | 설명 |
|---|---|
| `ai-server/app/drift.py` | PSI 계산 · 수준 판정 · 요약 문장 |
| `ai-server/app/residual.py` | 잔차를 요일 · 품목군 · 물량 구간으로 쪼개기 |

## 실습 순서

```bash
export PYTHONPATH=ai-server

# 1) 데이터 점검 (진단 순서 1단계)
python - <<'PY'
from app.db import session_scope, fetch_all
with session_scope() as db:
    for r in fetch_all(db, """
        SELECT sale_date, COUNT(*) rows, COUNT(DISTINCT sku_code) skus,
               ROUND(AVG(qty),1) avg_qty, MAX(qty) max_qty
        FROM sales_actual GROUP BY sale_date ORDER BY sale_date DESC LIMIT 7"""):
        print(r)
PY

# 2) 분포 비교 (PSI)
python - <<'PY'
from datetime import date
from app.db import session_scope
from app import drift as D
with session_scope() as db:
    for scope in ("ALL", "음료", "생활용품", "기획상품"):
        rows = D.compute_drift(db, date(2026,3,30), recent_days=14, scope=scope)
        print(scope, [(r["feature"], r["psi"], r["level"]) for r in rows])
PY

# 3) 잔차 분석
python - <<'PY'
from datetime import date
from app.db import session_scope
from app import residual as R
with session_scope() as db:
    df = R.residual_frame(db, date(2026,3,10), date(2026,3,30), horizon=1)
    print("요일별\n", R.by_dow(df)); print()
    print("품목군별\n", R.by_category(df)); print()
    print("물량 구간별\n", R.by_band(df))
PY
```

## 체크포인트 (실측 기준)

- `ALL` 의 qty PSI 는 0.08(안정)인데 `음료` 는 2.61(경고) — 전체만 보면 아무 일도 없어 보입니다
- 품목군별 잔차에서 음료의 오차가 가장 크고(APE 28.9%), residual 이 꾸준히 **+** (+150, 계속 과소예측)
- 요일별 잔차가 토 +235 · 일 +149 로 튑니다 — 5회차에서 본 "주말 MAPE 급등" 의 원인입니다
- `GET /drift/report` 의 요약 문장이 scope 마다 다르게 나옵니다

| scope | qty PSI | 요약 문장 |
|---|---|---|
| ALL | 0.0827 안정 | 입력 분포는 안정적이나 정확도가 나빠졌습니다. 컨셉 드리프트를 의심합니다. |
| 음료 | 2.6082 경고 | qty 분포가 크게 이동했고(PSI 2.6082) 정확도도 나빠졌습니다. 재학습을 검토하세요. |
| 생활용품 | 0.2191 주의 | qty 분포가 이동했으나(PSI 0.2191) 정확도는 유지되고 있습니다. 관찰하세요. |
| 기획상품 · 식품 | 0.12 · 0.15 주의 | … 정확도도 나빠졌습니다. 재학습을 검토하세요. |
| 기타 | 0.1608 주의 | … 정확도는 유지되고 있습니다. 관찰하세요. |

> 요약 문장은 **같은 scope 의 1일 앞 정확도**(최근 14일)로 판단합니다.
> 하루끼리 비교하면 요일 차이에 휘둘리므로, 앞 7일 평균과 뒤 7일 평균을 비교해
> 5% 넘게 나빠졌을 때만 "정확도가 나빠졌다" 고 봅니다 (`drift.summarize`).

## 실제로 나오는 숫자 (참고)

```
[정확도] h=1 · 2026-03-13 이후
   생활용품   6.1%      ← 평소 수준
   음료      30.9%      ← 두 배 이상 나빠짐
   전체      13.5%      ← 평균이 문제를 절반쯤 감춘다

[드리프트] qty PSI
   음료      2.61  경고
   생활용품  0.22  주의
   전체      0.08  안정      ← 전체만 보면 아무 일도 없어 보인다
```

**전체 PSI 는 안정인데 음료만 경고입니다.** 5회차에서 말한
"평균은 문제를 감춘다" 가 드리프트에서도 그대로 반복됩니다.

## 진단 결론

> 음료 품목군의 드리프트 — 물량 수준이 오르고 **요일 패턴까지 바뀌었다**
> → 조치: 최근 데이터를 강하게 반영해 재학습 (7회차)
> → 그래도 완전히 회복되지 않으면 피처 보강이 필요 (9회차)
