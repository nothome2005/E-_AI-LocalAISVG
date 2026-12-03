"""Application paths and configuration, strictly scoped to the local folder."""

import os
import sys
from pathlib import Path


def get_app_root() -> Path:
    """Return the root directory of the application (works in dev and PyInstaller)."""
    if getattr(sys, "frozen", False):
        # PyInstaller --onedir places exe in dist/UnlimitedSVG-Studio/
        exe_dir = Path(sys.executable).resolve().parent
        # If running from dist/UnlimitedSVG-Studio, check if models/ exists next to exe
        # or two levels up in repo root during local testing.
        if (exe_dir / "models").exists():
            return exe_dir
        repo_candidate = exe_dir.parent.parent
        if (repo_candidate / "models").exists():
            return repo_candidate
        return exe_dir
    return Path(__file__).resolve().parent.parent


def get_bundle_dir() -> Path:
    """Return directory containing bundled assets (ui/, etc.)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


APP_ROOT = get_app_root()
BUNDLE_DIR = get_bundle_dir()
UI_DIR = BUNDLE_DIR / "ui"
MODELS_DIR = APP_ROOT / "models"
MODEL_LOCAL_DIR = MODELS_DIR / "Unlimited-SVG"
HF_CACHE_DIR = APP_ROOT / ".hf_cache"
OUTPUTS_DIR = APP_ROOT / "outputs"
UPLOADS_DIR = APP_ROOT / "outputs" / "_inputs"
SETTINGS_FILE = APP_ROOT / "settings.json"

MODEL_REPO_ID = "baidu/Unlimited-SVG"

# Force all Hugging Face / Torch caches to stay strictly inside APP_ROOT
os.environ["HF_HOME"] = str(HF_CACHE_DIR)
os.environ["HF_HUB_CACHE"] = str(HF_CACHE_DIR / "hub")
os.environ["TRANSFORMERS_CACHE"] = str(HF_CACHE_DIR / "transformers")
os.environ["TORCH_HOME"] = str(APP_ROOT / ".torch_cache")
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


def ensure_directories() -> None:
    """Create required local directories if they do not exist."""
    for d in (MODELS_DIR, HF_CACHE_DIR, OUTPUTS_DIR, UPLOADS_DIR):
        d.mkdir(parents=True, exist_ok=True)
