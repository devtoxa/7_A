"""
7회차: 새벽 배치를 스케줄러로 엮습니다.
실행:  python -m app.scheduler            (Ctrl+C 로 종료)
      python -m app.scheduler --now      (즉시 한 번만 실행)
"""
import argparse
import logging
import time
from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

from app import drift as D
from app import kpi as K
from app import metrics as M
from app.alerts import check_alert, save_alert
from app.db import session_scope

log = logging.getLogger("scheduler")
logging.basicConfig(level=logging.INFO, format="%(asctime)s  %(message)s")

sched = BackgroundScheduler(timezone="Asia/Seoul")


def run_step(name: str, fn, retries: int = 2):
    """한 단계가 실패해도 다음 단계는 계속 진행합니다 (2회차 부분 실패 허용의 확장)."""
    for attempt in range(retries + 1):
        try:
            result = fn()
            log.info("[%s] ok %s", name, result)
            return result
        except Exception as e:                               # noqa: BLE001
            log.error("[%s] 실패 (%d/%d): %s", name, attempt + 1, retries + 1, e)
            time.sleep(1)
    log.error("[%s] 최종 실패 — 담당자에게 알림", name)
    return None


def daily_job(target: date | None = None):
    d = target or (date.today() - timedelta(days=1))
    with session_scope() as db:
        run_step("정확도 계산", lambda: {"saved": M.save_metrics(db, M.compute_daily(db, d))})
        run_step("드리프트 점검", lambda: {"saved": D.save_drift(db, D.compute_drift(db, d))})
        run_step("예측 생성", lambda: _predict(db, d + timedelta(days=1)))
        run_step("경보 판단", lambda: _alert(db, d))
        run_step("KPI 집계", lambda: {"saved": K.save_kpis(db, K.compute_kpis(db, d))})


def _predict(db, base_date):
    from scripts.run_batch import run
    return {"rows": run(base_date, base_date)}


def _alert(db, d):
    a = check_alert(db, d)
    if a:
        save_alert(db, a)
        log.warning("[%s] %s → %s", a.level, a.message, a.action)
    return a.level if a else None


@sched.scheduled_job("cron", hour=3, minute=0, id="daily")
def scheduled_daily():
    daily_job()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", action="store_true", help="스케줄을 기다리지 않고 즉시 실행")
    ap.add_argument("--date", default=None, help="대상 날짜 (기본: 어제)")
    args = ap.parse_args()

    if args.now:
        daily_job(date.fromisoformat(args.date) if args.date else None)
        return

    sched.start()
    log.info("스케줄러 시작 — 매일 03:00 에 배치가 돕니다. Ctrl+C 로 종료")
    try:
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        sched.shutdown()


if __name__ == "__main__":
    main()
