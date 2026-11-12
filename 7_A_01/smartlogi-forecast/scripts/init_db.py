"""DB 스키마 생성 + CSV 적재 (1회차 실습)."""
import argparse
import csv
import sys
from pathlib import Path

# ★★★ 반드시 app 모듈을 import하기 전 최상단에 경로를 등록해야 합니다 ★★★
BASE_DIR = Path(__file__).resolve().parent.parent / "ai-server"
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from sqlalchemy import text

# 이제 sys.path가 확보되었으므로 정상적으로 app을 불러옵니다.
from app.config import DATA_DIR, PROJECT_DIR
from app.db import engine, session_scope, upsert

SCHEMA = PROJECT_DIR / "db" / "schema.sql"


def run_schema():
    sql = SCHEMA.read_text(encoding="utf-8")
    with engine.begin() as conn:
        for stmt in [s.strip() for s in sql.split(";") if s.strip()]:
            conn.execute(text(stmt))
    print(f"스키마 적용 완료: {SCHEMA.name}")


def load_csv(db, name: str, table: str, keys: list, cast=None):
    path = DATA_DIR / name
    if not path.exists():
        print(f"   건너뜀 (파일 없음): {name}")
        return
    rows = []
    with path.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if cast:
                r = cast(r)
            rows.append(r)
    for i in range(0, len(rows), 2000):
        upsert(db, table, rows[i:i + 2000], keys)
    print(f"   {table:18s} {len(rows):>7,}행")


def cast_sales(r):
    return {"sale_date": r["sale_date"], "sku_code": r["sku_code"],
            "qty": float(r["qty"]), "promo": int(float(r["promo"]))}


def cast_sku(r):
    ints = ("lead_days", "moq", "pack_size", "box_per_pallet", "active")
    floats = ("unit_price", "box_weight_kg", "box_volume_cbm")
    out = dict(r)
    for k in ints:
        out[k] = int(float(out[k]))
    for k in floats:
        out[k] = float(out[k])
    return out


def cast_cal(r):
    return {"cal_date": r["cal_date"], "is_holiday": int(float(r["is_holiday"])),
            "is_workday": int(float(r["is_workday"]))}


def cast_stock(r):
    return {"stock_date": r["stock_date"], "sku_code": r["sku_code"],
            "stock_qty": float(r["stock_qty"])}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--schema-only", action="store_true")
    args = ap.parse_args()

    run_schema()
    if args.schema_only:
        return

    print("CSV 적재")
    with session_scope() as db:
        load_csv(db, "sku.csv", "sku", ["sku_code"], cast_sku)
        load_csv(db, "sales_actual.csv", "sales_actual",
                 ["sale_date", "sku_code"], cast_sales)
        load_csv(db, "calendar.csv", "calendar", ["cal_date"], cast_cal)
        load_csv(db, "daily_stock.csv", "daily_stock", [
                 "stock_date", "sku_code"], cast_stock)
    print("완료")


if __name__ == "__main__":
    main()
