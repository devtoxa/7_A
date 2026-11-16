"""
지표 백필 (5 · 6 · 10회차)
--------------------------
과거 기간의 정확도 · 드리프트 · KPI 를 한 번에 채웁니다.

예시:
  python -m scripts.backfill_metrics --from 2026-03-06 --to 2026-03-30
"""
import argparse
from datetime import date, timedelta

try:
    from app import drift as D          # 뒤 회차에서 추가되는 모듈
except ImportError:
    D = None
try:
    from app import kpi as K          # 뒤 회차에서 추가되는 모듈
except ImportError:
    K = None
from app import metrics as M
from app.alerts import check_alert, save_alert
from app.db import session_scope

SCOPES = ("ALL", "생활용품", "식품", "음료", "기획상품", "기타")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="date_from", required=True)
    ap.add_argument("--to", dest="date_to", required=True)
    ap.add_argument("--skip-drift", action="store_true")
    ap.add_argument("--skip-kpi", action="store_true")
    args = ap.parse_args()

    d = date.fromisoformat(args.date_from)
    end = date.fromisoformat(args.date_to)

    with session_scope() as db:
        while d <= end:
            rows = M.compute_daily(db, d, scopes=SCOPES)
            M.save_metrics(db, rows)

            alert = check_alert(db, d)
            if alert:
                save_alert(db, alert)

            drift_n = 0
            if not args.skip_drift and D is not None:      # 6회차부터
                dr = []
                for scope in SCOPES:
                    dr += D.compute_drift(db, d, recent_days=14, scope=scope)
                D.save_drift(db, dr)
                drift_n = len(dr)

            kpi_n = 0
            if not args.skip_kpi and K is not None:        # 10회차부터
                kr = K.compute_kpis(db, d)
                K.save_kpis(db, kr)
                kpi_n = len(kr)

            print(f"  {d}  지표 {len(rows):>3}건  드리프트 {drift_n:>2}건  "
                  f"KPI {kpi_n:>2}건  {'경보 ' + alert.level if alert else ''}")
            d += timedelta(days=1)
    print("완료")


if __name__ == "__main__":
    main()
