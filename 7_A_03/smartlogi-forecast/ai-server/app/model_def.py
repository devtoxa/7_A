"""
모델 정의 (4 · 7회차)
--------------------
같은 인터페이스를 가진 두 가지 백엔드를 제공합니다.

  TorchLSTM   : 강의 기본. GPU 가 있고 torch 가 설치돼 있으면 사용합니다.
  RidgeWindow : scikit-learn 만으로 도는 대체 모델.
                torch 설치가 어려운 환경에서도 전 회차 실습이 끊기지 않게 합니다.

두 모델 모두 fit(X, y, w) / predict(X) / save(path) / load(path) 를 가집니다.
  X : (샘플수, window, 컬럼수)      y : (샘플수, horizon)
"""
from pathlib import Path

import joblib
import numpy as np

try:  # torch 가 없어도 import 가 깨지지 않게 합니다
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except Exception:       # pragma: no cover
    TORCH_AVAILABLE = False


# ----------------------------------------------------------------------
# scikit-learn 백엔드
# ----------------------------------------------------------------------
class RidgeWindow:
    """윈도우를 1차원으로 펴서 다중출력 Ridge 회귀로 예측합니다."""

    name = "ridge_window"

    def __init__(self, input_size: int, horizon: int, alpha: float = 1.0, **_):
        from sklearn.linear_model import Ridge
        self.input_size = input_size
        self.horizon = horizon
        self.model = Ridge(alpha=alpha)

    def fit(self, X, y, w=None, **_):
        self.model.fit(X.reshape(len(X), -1), y, sample_weight=w)
        return self

    def predict(self, X):
        return self.model.predict(np.asarray(X).reshape(len(X), -1))

    def save(self, path: Path):
        joblib.dump(self.model, path)

    def load(self, path: Path):
        self.model = joblib.load(path)
        return self


# ----------------------------------------------------------------------
# PyTorch 백엔드
# ----------------------------------------------------------------------
if TORCH_AVAILABLE:

    class DemandLSTM(nn.Module):
        """4회차에서 만든 구조 그대로."""

        def __init__(self, input_size: int, hidden_size: int = 64, horizon: int = 7):
            super().__init__()
            self.lstm = nn.LSTM(input_size, hidden_size, batch_first=True)
            self.head = nn.Linear(hidden_size, horizon)

        def forward(self, x):
            out, _ = self.lstm(x)
            return self.head(out[:, -1, :])

    class TorchLSTM:
        name = "lstm"

        def __init__(self, input_size: int, horizon: int, hidden_size: int = 64,
                     epochs: int = 40, patience: int = 5, lr: float = 1e-3, seed: int = 42):
            torch.manual_seed(seed)
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            self.net = DemandLSTM(input_size, hidden_size, horizon).to(self.device)
            self.input_size, self.horizon = input_size, horizon
            self.hidden_size, self.epochs, self.patience, self.lr = hidden_size, epochs, patience, lr

        def fit(self, X, y, w=None, val_split: float = 0.1, verbose: bool = True):
            n = len(X)
            cut = max(1, int(n * (1 - val_split)))
            Xt = torch.tensor(X[:cut], device=self.device)
            yt = torch.tensor(y[:cut], device=self.device)
            Xv = torch.tensor(X[cut:], device=self.device)
            yv = torch.tensor(y[cut:], device=self.device)
            wt = torch.tensor((w[:cut] if w is not None else np.ones(cut)).astype("float32"),
                              device=self.device).unsqueeze(1)

            opt = torch.optim.Adam(self.net.parameters(), lr=self.lr)
            best, wait, best_state = float("inf"), 0, None

            for ep in range(1, self.epochs + 1):
                self.net.train()
                opt.zero_grad()
                loss = (((self.net(Xt) - yt) ** 2) * wt).mean()   # 가중 MSE
                loss.backward()
                opt.step()

                self.net.eval()
                with torch.no_grad():
                    val = float(((self.net(Xv) - yv) ** 2).mean()) if len(Xv) else float(loss)

                if verbose and ep % 5 == 0:
                    print(f"  epoch {ep:3d}/{self.epochs}  loss={float(loss):.4f}  val={val:.4f}")

                if val < best - 1e-5:
                    best, wait = val, 0
                    best_state = {k: v.clone() for k, v in self.net.state_dict().items()}
                else:
                    wait += 1
                    if wait >= self.patience:
                        if verbose:
                            print(f"  epoch {ep:3d}  조기 종료 (개선 없음 {self.patience}회)")
                        break

            if best_state:
                self.net.load_state_dict(best_state)
            return self

        def predict(self, X):
            self.net.eval()
            with torch.no_grad():
                out = self.net(torch.tensor(np.asarray(X, dtype="float32"), device=self.device))
            return out.cpu().numpy()

        def save(self, path: Path):
            torch.save(self.net.state_dict(), path)

        def load(self, path: Path):
            state = torch.load(path, map_location=self.device)     # 서빙은 CPU 일 수 있다
            self.net.load_state_dict(state)
            self.net.to(self.device).eval()
            return self


def build_model(backend: str, input_size: int, horizon: int, **kwargs):
    """MODEL_BACKEND 설정에 따라 모델을 만듭니다."""
    if backend == "torch" and not TORCH_AVAILABLE:
        raise RuntimeError("torch 가 설치돼 있지 않습니다. MODEL_BACKEND=sklearn 으로 실행하세요.")
    if backend == "auto":
        backend = "torch" if TORCH_AVAILABLE else "sklearn"
    if backend == "torch":
        return TorchLSTM(input_size=input_size, horizon=horizon, **kwargs), "lstm"
    return RidgeWindow(input_size=input_size, horizon=horizon), "ridge_window"


def load_model(algorithm: str, input_size: int, horizon: int, path: Path):
    if algorithm == "lstm":
        if not TORCH_AVAILABLE:
            raise RuntimeError("이 아티팩트는 torch 모델입니다. torch 를 설치하세요.")
        return TorchLSTM(input_size=input_size, horizon=horizon).load(path)
    return RidgeWindow(input_size=input_size, horizon=horizon).load(path)
