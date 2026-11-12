"""DB 연결과 UPSERT 헬퍼. SQLite / PostgreSQL 모두 동작합니다."""
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.config import DB_URL

connect_args = {"check_same_thread": False} if DB_URL.startswith("sqlite") else {}
engine = create_engine(DB_URL, future=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, future=True)


def get_session():
    """FastAPI 의존성 주입용. 요청이 끝나면 반드시 닫습니다."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope():
    """스크립트에서 쓰는 with 구문용."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def upsert(db, table: str, rows: list, keys: list) -> int:
    """2회차에서 배운 UPSERT. 몇 번을 실행해도 결과가 같습니다(멱등)."""
    if not rows:
        return 0
    cols = list(rows[0].keys())
    updates = [c for c in cols if c not in keys]

    col_sql = ", ".join(cols)
    val_sql = ", ".join(f":{c}" for c in cols)
    key_sql = ", ".join(keys)

    if updates:
        set_sql = ", ".join(f"{c}=excluded.{c}" for c in updates)
        conflict = f"ON CONFLICT ({key_sql}) DO UPDATE SET {set_sql}"
    else:
        conflict = f"ON CONFLICT ({key_sql}) DO NOTHING"

    db.execute(text(f"INSERT INTO {table} ({col_sql}) VALUES ({val_sql}) {conflict}"), rows)
    db.commit()
    return len(rows)


def fetch_all(db, sql: str, **params) -> list:
    return [dict(r) for r in db.execute(text(sql), params).mappings().all()]


def fetch_one(db, sql: str, **params):
    row = db.execute(text(sql), params).mappings().first()
    return dict(row) if row else None


def execute(db, sql: str, **params):
    db.execute(text(sql), params)
    db.commit()
