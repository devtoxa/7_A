"""2회차: 모델 아티팩트를 메모리에 올려 두고 재사용하는 예측기."""
import json
from pathlib import Path

import joblib
import numpy as np

from app.config import ARTIFACT_DIR
from app.errors import NotEnoughHistory
from app.model_def import load_model


class Predictor:
    """artifacts/<version>/ 폴더 하나가 모델 하나입니다."""

    def __init__(self, version: str, artifact_root: Path | None = None):
        root = Path(artifact_root or ARTIFACT_DIR)
        art = root / version
        if not art.exists():
            raise FileNotFoundError(f"아티팩트를 찾을 수 없습니다: {art}")

        self.version = version
        self.dir = art
        self.spec = json.loads((art / "features.json").read_text(encoding="utf-8"))
        self.meta = json.loads((art / "meta.json").read_text(encoding="utf-8"))
        self.scaler = joblib.load(art / "scaler.pkl")
        self.target_mode = self.spec.get("target_mode", "window_ratio")

        self.window = int(self.spec["window"])
        self.horizon = int(self.spec["horizon"])
        self.columns = list(self.spec["columns"])
        self.algorithm = self.meta.get("algorithm", "ridge_window")

        self.model = load_model(self.algorithm, len(self.columns), self.horizon,
                                art / "model.bin")

    # ------------------------------------------------------------------
    @property
    def device(self) -> str:
        return getattr(self.model, "device", "cpu")

    def predict(self, history: np.ndarray, horizon: int | None = None) -> np.ndarray:
        """history: (window, 컬럼수) → (horizon,) 실제 수량"""
        h = horizon or self.horizon
        if len(history) < self.window:
            raise NotEnoughHistory(need=self.window, got=len(history))

        win = history[-self.window:]
        x = self.scaler.transform(win)                          # ② 스케일 변환 (fit 금지)
        x = x.reshape(1, self.window, len(self.columns)).astype("float32")

        y = self.model.predict(x).ravel()                       # ③ 추론
        base = max(float(win[:, 0].mean()), 1e-6)               # ④ 역변환
        y = y * base
        return np.clip(y, 0, None)[:h]                          # 음수 수요 제거

    def predict_many(self, histories: dict, horizon: int | None = None) -> dict:
        """여러 품목을 한 번에. 텐서를 묶어 넣으면 훨씬 빠릅니다 (2회차 성능 실습)."""
        h = horizon or self.horizon
        keys = [k for k, v in histories.items() if len(v) >= self.window]
        if not keys:
            return {}
        wins = [histories[k][-self.window:] for k in keys]
        batch = np.stack([self.scaler.transform(w) for w in wins]).astype("float32")
        bases = np.array([max(float(w[:, 0].mean()), 1e-6) for w in wins]).reshape(-1, 1)
        y = self.model.predict(batch) * bases
        return {k: np.clip(v, 0, None)[:h] for k, v in zip(keys, y)}
