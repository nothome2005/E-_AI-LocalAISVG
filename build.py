"""Standalone Windows executable builder for Unlimited-SVG Studio."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "UnlimitedSVG-Studio"
PYINSTALLER = ROOT / ".venv" / "Scripts" / "pyinstaller.exe"


def main() -> None:
    if not PYINSTALLER.exists():
        raise SystemExit(f"PyInstaller not found at {PYINSTALLER}. Run setup first.")

    # Clean previous build artifacts
    for folder in (DIST_DIR / APP_NAME, BUILD_DIR):
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)

    cmd = [
        str(PYINSTALLER),
        "--noconfirm",
        "--clean",
        "--onedir",
        "--windowed",
        "--name",
        APP_NAME,
        "--paths",
        str(ROOT),
        "--add-data",
        f"{ROOT / 'ui'};ui",
        "--collect-all",
        "webview",
        "--collect-all",
        "pythonnet",
        "--collect-all",
        "clr_loader",
        "--collect-all",
        "transformers",
        "--collect-all",
        "tokenizers",
        "--collect-all",
        "safetensors",
        "--collect-all",
        "accelerate",
        "--collect-all",
        "einops",
        "--collect-all",
        "addict",
        "--collect-all",
        "easydict",
        "--hidden-import",
        "uvicorn.logging",
        "--hidden-import",
        "uvicorn.loops.auto",
        "--hidden-import",
        "uvicorn.protocols.http.auto",
        "--hidden-import",
        "uvicorn.protocols.websockets.auto",
        "--hidden-import",
        "uvicorn.lifespan.on",
        "--hidden-import",
        "PIL._tkinter_finder",
        str(ROOT / "app_entry.py"),
    ]

    print("Running PyInstaller:")
    print(" ".join(cmd))
    res = subprocess.run(cmd, cwd=str(ROOT))
    if res.returncode != 0:
        raise SystemExit(res.returncode)

    out_dir = DIST_DIR / APP_NAME
    print(f"\nStandalone build created at: {out_dir}")
    print(f"Executable: {out_dir / (APP_NAME + '.exe')}")


if __name__ == "__main__":
    main()
