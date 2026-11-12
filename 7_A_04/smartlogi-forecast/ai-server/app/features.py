"""4회차에서 만든 피처 생성 규칙. 학습과 서빙이 반드시 같은 함수를 써야 합니다."""
import numpy as np
import pandas as pd

from app.config import FEATURE_COLS, HORIZON, WINDOW


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """sale_date · sku_code · qty · promo · holiday 를 가진 DataFrame 에 dow 를 붙입니다."""
    out = df.copy()
    out["sale_date"] = pd.to_datetime(out["sale_date"])
    dt = out["sale_date"].dt
    # pandas 3.x 부터 dayofweek 이 deprecated → day_of_week (2.x 호환 fallback)
    dow_attr = "day_of_week" if hasattr(dt, "day_of_week") else "dayofweek"
    out["dow"] = getattr(dt, dow_attr).astype(float)
    for col in ("promo", "holiday"):
        if col not in out.columns:
            out[col] = 0.0
    out[FEATURE_COLS] = out[FEATURE_COLS].astype(float)
    return out.sort_values(["sku_code", "sale_date"]).reset_index(drop=True)


def make_windows(arr: np.ndarray, window: int = WINDOW, horizon: int = HORIZON):
    """(N, C) 배열을 (샘플수, window, C) 입력과 (샘플수, horizon) 정답으로 자릅니다."""
    xs, ys = [], []
    for i in range(len(arr) - window - horizon + 1):
        xs.append(arr[i:i + window])
        ys.append(arr[i + window:i + window + horizon, 0])   # 0번 컬럼이 qty
    if not xs:
        return np.empty((0, window, arr.shape[1])), np.empty((0, horizon))
    return np.asarray(xs, dtype="float32"), np.asarray(ys, dtype="float32")


def recency_weight(dates, months: int = 6, factor: float = 2.0) -> np.ndarray:
    """7회차: 최근 데이터에 가중치를 주기 위한 배열."""
    d = pd.to_datetime(pd.Series(dates))
    cut = d.max() - pd.DateOffset(months=months)
    return np.where(d > cut, factor, 1.0)
