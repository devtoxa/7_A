"""
전체 점검 스크립트
------------------
서버를 띄우지 않고 FastAPI TestClient 로 주요 엔드포인트를 한 번씩 호출합니다.
실습 환경이 제대로 준비됐는지 확인할 때 사용하세요.

  python -m scripts.smoke_test
"""
from datetime import date

from fastapi.testclient import TestClient

from app.db import fetch_one, session_scope
from app.main import app

OK, FAIL = "  OK  ", " FAIL "


def check(name, cond, extra=""):
    print(f"[{OK if cond else FAIL}] {name} {extra}")
    return bool(cond)


def main():
    with session_scope() as db:
        last = fetch_one(db, "SELECT MAX(sale_date) AS d FROM sales_actual")["d"]
    base = date.fromisoformat(str(last)) if last else date.today()
    passed = 0
    total = 0

    with TestClient(app) as c:
        def step(name, resp, cond=None, extra=""):
            nonlocal passed, total
            total += 1
            ok = resp.status_code < 400 if cond is None else cond
            passed += check(name, ok, extra or f"({resp.status_code})")
            return resp

        r = step("GET  /health", c.get("/health"))
        print(f"        모델: {r.json().get('model_version')}")

        step("GET  /model/info", c.get("/model/info"))
        step("GET  /model/list", c.get("/model/list"))

        r = c.post("/predict", json={"sku_code": "A-100",
                                     "base_date": str(base), "horizon": 7})
        step("POST /predict", r, extra=f"({r.status_code}) "
             f"{r.json().get('predictions', [{}])[0] if r.status_code == 200 else r.text[:60]}")

        r = c.post("/predict", json={"sku_code": "Z-999",
                                     "base_date": str(base), "horizon": 7})
        step("POST /predict (없는 SKU → 404)", r, r.status_code == 404)

        r = c.post("/predict", json={"sku_code": "A-100",
                                     "base_date": str(base), "horizon": 100})
        step("POST /predict (범위 초과 → 422)", r, r.status_code == 422)

        step("POST /metrics/compute", c.post(f"/metrics/compute?metric_date={base}"))
        step("GET  /metrics/accuracy",
             c.get(f"/metrics/accuracy?date_from={base}&date_to={base}&horizon=1"))
        step("POST /drift/compute", c.post(f"/drift/compute?report_date={base}"))

        r = c.get("/drift/report?scope=음료")
        step("GET  /drift/report (음료)", r,
             extra=f"({r.status_code}) {r.json().get('summary', '')[:40]}")

        r = c.get(f"/inventory/suggest?base_date={base}")
        n = r.json().get("summary", {}).get("needOrder", 0) if r.status_code == 200 else 0
        step("GET  /inventory/suggest", r, extra=f"({r.status_code}) 발주 필요 {n}건")

        if n:
            sku = r.json()["suggestions"][0]
            a = c.post("/orders/approve", json={"base_date": str(base),
                                                "sku_code": sku["sku_code"],
                                                "final_qty": sku["suggest_qty"]})
            step("POST /orders/approve", a, extra=f"({a.status_code}) {a.json().get('poNo', '')}")

        r = c.get(f"/dispatch/plan?base_date={base}")
        step("GET  /dispatch/plan", r,
             extra=f"({r.status_code}) {r.json().get('plan', {}).get('total_trucks', '?')}대")

        r = c.post("/simulate", json={"sku_code": "A-100", "days": 180})
        step("POST /simulate", r)

        step("POST /kpi/compute", c.post(f"/kpi/compute?kpi_date={base}"))
        step("GET  /kpi/daily", c.get("/kpi/daily"))

        r = c.get(f"/report/weekly?week_end={base}")
        step("GET  /report/weekly", r,
             extra=f"({r.status_code}) {r.json().get('headline', '')[:40]}")
        step("GET  /report/weekly.html", c.get(f"/report/weekly.html?week_end={base}"))

    print(f"\n결과: {passed}/{total} 통과")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
