"""Golden Test service - paths, validation, file management."""
from pathlib import Path
from typing import Optional

PROJECT_ROOT = Path(__file__).parent.parent.parent.parent
LOCAL_DATA   = PROJECT_ROOT / "local_data"
GOLDEN_DIR   = LOCAL_DATA / "golden_tests"
MODEL_PATH   = LOCAL_DATA / "models" / "inswapper_128.onnx"

_DESKTOP = Path.home() / "Desktop"
_SOURCE_CANDIDATES = [
    _DESKTOP / "micara.jpg",
    _DESKTOP / "micara.png",
    _DESKTOP / "micara.jpeg",
    _DESKTOP / "micara.webp",
]


def find_default_source() -> Optional[Path]:
    for p in _SOURCE_CANDIDATES:
        if p.exists():
            return p
    return None


def source_candidates_info() -> list[dict]:
    return [{"path": str(p), "exists": p.exists()} for p in _SOURCE_CANDIDATES]


def model_exists() -> bool:
    return MODEL_PATH.exists()


def ensure_golden_dir(test_id: str) -> Path:
    d = GOLDEN_DIR / test_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def get_result_path(test_id: str) -> Optional[Path]:
    p = GOLDEN_DIR / test_id / "result.jpg"
    return p if p.exists() else None
