"""scripts 패키지 부트스트랩.

`python -m scripts.<모듈>` 로 실행할 때 이 파일이 먼저 로드됩니다.

1) `app` 패키지는 `ai-server/` 아래에 있으므로, PYTHONPATH 를 따로
   설정하지 않아도 import 되도록 경로를 추가합니다.
2) Windows 콘솔(cp949)에서 한글이 깨지지 않도록 표준출력을 UTF-8 로 맞춥니다.
"""
import sys
from pathlib import Path

AI_SERVER_DIR = Path(__file__).resolve().parent.parent / "ai-server"

if AI_SERVER_DIR.is_dir() and str(AI_SERVER_DIR) not in sys.path:
    sys.path.insert(0, str(AI_SERVER_DIR))


def _force_utf8(stream) -> None:
    """파이프 · 리다이렉트 환경에서도 한글이 UTF-8 로 나가게 합니다."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is None:
        return
    if (getattr(stream, "encoding", "") or "").lower().replace("-", "") == "utf8":
        return
    try:
        reconfigure(encoding="utf-8", errors="replace")
    except (ValueError, OSError):
        pass


for _stream in (sys.stdout, sys.stderr):
    _force_utf8(_stream)
