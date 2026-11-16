"""5회차: 정확도 경보."""
from dataclasses import asdict, dataclass

from app.config import ALERT_CRITICAL_MAPE, ALERT_WARN_MAPE
from app.db import upsert
from app.metrics import active_version, recent_metrics


@dataclass
class Alert:
    alert_date: str
    alert_type: str
    level: str
    horizon_days: int
    metric_value: float
    message: str
    action: str


def check_alert(db, metric_date, horizon: int = 1,
                warn: float = ALERT_WARN_MAPE,
                critical: float = ALERT_CRITICAL_MAPE) -> Alert | None:
    """하루짜리 잡음을 걸러내기 위해 2일 연속 초과일 때만 울립니다."""
    # 섀도 평가 중에는 standby 지표도 함께 쌓이므로, 운영 중인 모델의 지표만 봅니다 (7회차)
    rows = recent_metrics(db, metric_date, horizon=horizon, days=2,
                          version=active_version(db))
    if len(rows) < 2:
        return None

    yesterday, today = rows[-2], rows[-1]
    if float(today["mape"]) < warn:
        return None
    if float(yesterday["mape"]) < warn:
        return None

    level = "CRITICAL" if float(today["mape"]) >= critical else "WARN"
    return Alert(
        alert_date=str(metric_date), alert_type="ACCURACY", level=level,
        horizon_days=horizon, metric_value=float(today["mape"]),
        message=f"MAPE {today['mape']}% (h={horizon}) — 2일 연속 임계 초과",
        action="드리프트 점검 후 재학습 여부 판단",
    )


def save_alert(db, alert: Alert) -> int:
    return upsert(db, "alert", [asdict(alert)],
                  ["alert_date", "alert_type", "level", "horizon_days"])
