"""
재학습 파이프라인 (4 · 7회차)
----------------------------
데이터 로드 → 전처리 → 학습 → 홀드아웃 검증 → 아티팩트 저장 → DB 등록(standby)

예시:
  python -m scripts.train --from 2023-04-01 --to 2026-03-31 --version v1 --activate
  python -m scripts.train --from 2023-04-01 --to 2026-03-31 --version v2
"""
import argparse
import json
import random
from datetime import datetime, timedelta

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
import sys
from pathlib import Path

# 현재 파일 기준으로 ai-server 경로를 sys.path에 추가
sys.path.append(str(Path(__file__).resolve().parent.parent / "ai-server"))
from app.config import (ARTIFACT_DIR, FEATURE_COLS, HORIZON, MODEL_BACKEND,
                        WINDOW)
from app.db import session_scope, upsert
from app.features import make_windows, recency_weight
from app.loader import load_sales
from app.metrics import compute_metrics
from app.model_def import TORCH_AVAILABLE, build_model


def set_seed(seed: int = 42):
    random.seed(seed)
    np.random.seed(seed)
    if TORCH_AVAILABLE:
        import torch
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)


def build_dataset(df: pd.DataFrame, scaler, recent_months: int = 6,
                  recent_factor: float = 2.0):
    """타깃은 '윈도우 평균 대비 비율' 로 둡니다.
    품목마다 규모가 달라(95박스 ~ 900박스) 절대값을 그대로 쓰면 큰 품목에만 맞춰집니다."""
    X_all, y_all, w_all = [], [], []
    for _, g in df.groupby("sku_code"):
        raw = g[FEATURE_COLS].to_numpy(float)
        scaled = scaler.transform(raw).astype("float32")

        X, _ = make_windows(scaled, WINDOW, HORIZON)          # 입력은 스케일된 값
        Xr, y_raw = make_windows(raw, WINDOW, HORIZON)        # 정답은 원래 수량에서
        if len(X) == 0:
            continue
        base = Xr[:, :, 0].mean(axis=1, keepdims=True)        # 윈도우 평균 수량
        base = np.clip(base, 1e-6, None)
        y = (y_raw / base).astype("float32")
        w = recency_weight(g["sale_date"].to_numpy(),
                           months=recent_months, factor=recent_factor)[WINDOW + HORIZON - 1:]
        X_all.append(X)
        y_all.append(y)
        w_all.append(w[:len(X)])
    if not X_all:
        raise SystemExit("학습 데이터가 부족합니다. generate_data / init_db 를 먼저 실행하세요.")
    return (np.concatenate(X_all), np.concatenate(y_all),
            np.concatenate(w_all).astype("float32"))


def evaluate(predictor_like, scaler, holdout: pd.DataFrame) -> float:
    """5회차와 같은 자(compute_metrics)로 잽니다."""
    preds, actuals = [], []
    for _, g in holdout.groupby("sku_code"):
        arr = g[FEATURE_COLS].to_numpy(float)
        if len(arr) < WINDOW + 1:
            continue
        win = arr[-(WINDOW + 1):-1]
        x = scaler.transform(win).reshape(1, WINDOW, len(FEATURE_COLS))
        base = max(float(win[:, 0].mean()), 1e-6)
        y = predictor_like.predict(x.astype("float32")).ravel() * base
        preds.append(max(float(y[0]), 0.0))
        actuals.append(float(arr[-1, 0]))
    if len(preds) < 5:
        return float("nan")
    a = np.array(actuals)
    p = np.array(preds)
    mask = a >= 5
    return compute_metrics(a[mask], p[mask])["mape"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="date_from", required=True)
    ap.add_argument("--to", dest="date_to", required=True)
    ap.add_argument("--version", default="v1")
    ap.add_argument("--holdout-days", type=int, default=14)
    ap.add_argument("--backend", default=MODEL_BACKEND, choices=["auto", "torch", "sklearn"])
    ap.add_argument("--recent-months", type=int, default=6,
                    help="최근 몇 개월에 가중치를 줄 것인가")
    ap.add_argument("--recent-factor", type=float, default=2.0,
                    help="그 구간에 몇 배 가중치를 줄 것인가")
    ap.add_argument("--activate", action="store_true", help="학습 후 바로 운영 모델로 지정")
    args = ap.parse_args()

    set_seed(42)
    with session_scope() as db:
        df = load_sales(db, args.date_from, args.date_to)
    if df.empty:
        raise SystemExit("데이터가 없습니다. python -m scripts.init_db 를 먼저 실행하세요.")

    cut = df["sale_date"].max() - pd.Timedelta(days=args.holdout_days)
    train_df = df[df["sale_date"] <= cut]
    holdout_df = df[df["sale_date"] > cut - pd.Timedelta(days=WINDOW)]

    print(f"train  rows={len(train_df):,}  holdout={len(holdout_df):,}  "
          f"window={WINDOW} horizon={HORIZON}")

    scaler = StandardScaler().fit(train_df[FEATURE_COLS].to_numpy(float))

    X, y, w = build_dataset(train_df, scaler,
                            recent_months=args.recent_months,
                            recent_factor=args.recent_factor)
    print(f"train  samples={len(X):,}")

    model, algorithm = build_model(args.backend, len(FEATURE_COLS), HORIZON)
    print(f"train  backend={algorithm}")
    model.fit(X, y, w)

    mape = evaluate(model, scaler, holdout_df)
    print(f"train  holdout MAPE = {mape:.2f}%")

    version = f"demand_{algorithm}_{args.version}"
    out = ARTIFACT_DIR / version
    out.mkdir(parents=True, exist_ok=True)

    model.save(out / "model.bin")
    joblib.dump(scaler, out / "scaler.pkl")
    (out / "features.json").write_text(json.dumps(
        {"window": WINDOW, "horizon": HORIZON, "columns": FEATURE_COLS,
         "target_mode": "window_ratio"},
        ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "meta.json").write_text(json.dumps({
        "version": version, "algorithm": algorithm,
        "trained_at": datetime.now().isoformat(timespec="seconds"),
        "train_period": f"{args.date_from}~{args.date_to}",
        "weighting": f"recent_{args.recent_months}m_x{args.recent_factor:g}",
        "seed": 42, "val_mape": round(float(mape), 3),
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    with session_scope() as db:
        upsert(db, "model_version", [dict(
            version=version, algorithm=algorithm,
            trained_at=datetime.now().isoformat(timespec="seconds"),
            train_period=f"{args.date_from}~{args.date_to}",
            val_mape=round(float(mape), 3),
            status="active" if args.activate else "standby",
        )], ["version"])
        if args.activate:
            from app.db import execute
            execute(db, "UPDATE model_version SET status='retired' "
                        "WHERE status='active' AND version <> :v", v=version)

    print(f"train  saved {out}  status={'active' if args.activate else 'standby'}")


if __name__ == "__main__":
    main()
