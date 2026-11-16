"""
배치 예측 생성 (2회차 실습 · 5회차 데이터 준비)
----------------------------------------------
지정한 기간의 각 날짜에 대해 "그날 새벽에 예측했다면" 을 재현합니다.
predicted_at 을 base_date 로 넣기 때문에 horizon 1 · 3 · 7 이 정확히 계산됩니다.

예시:
  python -m scripts.run_batch --from 2026-03-05 --to 2026-03-31
"""
import argparse
from datetime import date, timedelta

from app.db import fetch_all, session_scope, upsert
from app.loader import load_history_bulk
from app.predictor import Predictor


def run(date_from: date, date_to: date, versions: list[str] | None = None) -> int:
    with session_scope() as db:
        if versions is None:
            versions = [r["version"] for r in fetch_all(
                db, "SELECT version FROM model_version WHERE status IN ('active','standby')")]
        if not versions:
            raise SystemExit("등록된 모델이 없습니다. scripts.train 을 먼저 실행하세요.")

        predictors = {}
        for v in versions:
            try:
                predictors[v] = Predictor(v)
            except FileNotFoundError:
                print(f"  건너뜀 (아티팩트 없음): {v}")

        total = 0
        d = date_from
        while d <= date_to:
            histories = load_history_bulk(db, d)
            rows = []
            for version, p in predictors.items():
                for sku, qty in p.predict_many(histories).items():
                    for i, v in enumerate(qty):
                        rows.append(dict(
                            predicted_at=f"{d}T03:00:00",
                            target_date=str(d + timedelta(days=i + 1)),
                            sku_code=sku, predicted_qty=round(float(v), 2),
                            model_version=version))
            upsert(db, "prediction_result", rows,
                   ["predicted_at", "target_date", "sku_code", "model_version"])
            total += len(rows)
            print(f"  {d}  {len(rows):>6,}행")
            d += timedelta(days=1)
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="date_from", required=True)
    ap.add_argument("--to", dest="date_to", required=True)
    ap.add_argument("--version", action="append", default=None)
    args = ap.parse_args()
    n = run(date.fromisoformat(args.date_from), date.fromisoformat(args.date_to), args.version)
    print(f"총 {n:,}행 저장")


if __name__ == "__main__":
    main()
