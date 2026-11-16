"""
모델 교체 판정 (7회차)
---------------------
섀도 기간 동안 쌓인 prediction_metric 으로 챔피언(active) 과 챌린저(standby) 를
같은 날짜 · 같은 horizon 끼리만 비교하고, README 의 교체 기준을 PASS / FAIL 로 판정합니다.

예시:
  python -m scripts.compare_models --from 2026-03-13 --to 2026-03-30
  python -m scripts.compare_models --champion demand_ridge_window_v1 --challenger demand_ridge_window_v2
"""
import argparse

from app.db import fetch_all, fetch_one, session_scope

CATEGORIES = ("생활용품", "식품", "음료", "기획상품", "기타")

# README '교체 판단 기준' 을 숫자로 옮긴 것 — 시작 전에 정해 두고 바꾸지 않습니다
MIN_DAYS = 14             # 병행 기간 (1일 앞 기준, 일)
MIN_GAIN = 0.5            # 전체 1일 앞 MAPE 개선 폭 (%p)
MIN_WIN_RATE = 0.5        # 이긴 날의 비율
MAX_CATEGORY_LOSS = 1.0   # 품목군별 악화 허용 폭 (%p)


def paired(db, champ, chall, h, scope, f, t):
    """두 모델이 모두 지표를 가진 날짜만 짝지어 가져옵니다."""
    return fetch_all(db, """
        SELECT a.metric_date, a.mape AS m1, b.mape AS m2, a.bias AS b1, b.bias AS b2
        FROM prediction_metric a
        JOIN prediction_metric b
          ON b.metric_date = a.metric_date AND b.horizon_days = a.horizon_days AND b.scope = a.scope
        WHERE a.model_version = :c1 AND b.model_version = :c2
          AND a.horizon_days = :h AND a.scope = :sc
          AND a.metric_date BETWEEN :f AND :t
        ORDER BY a.metric_date""", c1=champ, c2=chall, h=h, sc=scope, f=f, t=t)


def avg(rows, key):
    return sum(float(r[key]) for r in rows) / len(rows) if rows else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="date_from", default="2026-03-13")
    ap.add_argument("--to", dest="date_to", default="2026-03-30")
    ap.add_argument("--champion")
    ap.add_argument("--challenger")
    args = ap.parse_args()

    with session_scope() as db:
        champ = args.champion or (fetch_one(db, "SELECT version FROM model_version WHERE status='active' LIMIT 1") or {}).get("version")
        chall = args.challenger or (fetch_one(db, "SELECT version FROM model_version WHERE status='standby' LIMIT 1") or {}).get("version")
        if not champ or not chall:
            print("active 와 standby 모델이 모두 있어야 비교할 수 있습니다.")
            return
        f, t = args.date_from, args.date_to
        print(f"챔피언 {champ}  vs  챌린저 {chall}   ({f} ~ {t}, 같은 날짜끼리 비교)\n")

        print(" horizon | 일수 | 챔피언 MAPE | 챌린저 MAPE |  차이  | 챌린저 승")
        hz = {}
        for h in (1, 3, 7):
            rows = paired(db, champ, chall, h, "ALL", f, t)
            hz[h] = rows
            m1, m2 = avg(rows, "m1"), avg(rows, "m2")
            wins = sum(float(r["m2"]) < float(r["m1"]) for r in rows)
            print(f"   {h}일   | {len(rows):>3}  |   {m1:6.2f}%   |   {m2:6.2f}%   | {m2 - m1:+5.2f} | {wins:>2}/{len(rows)}")

        print("\n 품목군   | 챔피언 | 챌린저 |  차이   (1일 앞)")
        cat_loss = {}
        for sc in CATEGORIES:
            rows = paired(db, champ, chall, 1, sc, f, t)
            if not rows:
                continue
            m1, m2 = avg(rows, "m1"), avg(rows, "m2")
            cat_loss[sc] = m2 - m1
            print(f" {sc:<6}  | {m1:6.2f} | {m2:6.2f} | {m2 - m1:+5.2f}")

        h1 = hz[1]
        gain = avg(h1, "m1") - avg(h1, "m2")
        win_rate = (sum(float(r["m2"]) < float(r["m1"]) for r in h1) / len(h1)) if h1 else 0
        worst_sc, worst = max(cat_loss.items(), key=lambda kv: kv[1]) if cat_loss else ("-", 0.0)
        bias1, bias2 = avg(h1, "b1"), avg(h1, "b2")
        worse_h = [h for h, rows in hz.items() if rows and avg(rows, "m2") > avg(rows, "m1")]

        checks = [
            ("병행 기간", len(h1) >= MIN_DAYS, f"{len(h1)}일 (기준 {MIN_DAYS}일 이상)"),
            ("전체 정확도", gain >= MIN_GAIN, f"{gain:+.2f}%p 개선 (기준 {MIN_GAIN}%p 이상)"),
            ("승률", win_rate >= MIN_WIN_RATE, f"{win_rate:.0%} (기준 {MIN_WIN_RATE:.0%} 이상)"),
            ("악화 품목군", worst <= MAX_CATEGORY_LOSS, f"가장 나빠진 군 {worst_sc} {worst:+.2f}%p (기준 +{MAX_CATEGORY_LOSS}%p 이하)"),
            ("horizon 별", not worse_h, "1 · 3 · 7 모두 같거나 나음" if not worse_h else f"{', '.join(f'{h}일' for h in worse_h)} 앞이 나빠짐"),
            ("편향", abs(bias2) <= abs(bias1), f"bias {bias1:+.1f} → {bias2:+.1f} (절댓값이 커지지 않을 것)"),
        ]
        print("\n 판정")
        for name, ok, note in checks:
            print(f"  [{'PASS' if ok else 'FAIL'}] {name:<8} {note}")

        passed = all(ok for _, ok, _ in checks)
        print("\n 결론:", "교체 — POST /model/activate 로 챌린저를 운영에 올립니다." if passed
              else "교체 보류 — 챔피언을 유지하고, 원인(피처 · 데이터)을 더 봅니다.")


if __name__ == "__main__":
    main()
