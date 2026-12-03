"""Standalone Windows builder for Unlimited-SVG Studio (GUI + Console CLI)."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
APP_NAME = "UnlimitedSVG-Studio"
CLI_NAME = "UnlimitedSVG-CLI"
PYINSTALLER = ROOT / ".venv" / "Scripts" / "pyinstaller.exe"
MAKESPEC = ROOT / ".venv" / "Scripts" / "pyi-makespec.exe"
SPEC_FILE = ROOT / f"{APP_NAME}.spec"


def main() -> None:
    if not PYINSTALLER.exists():
        raise SystemExit(f"PyInstaller not found at {PYINSTALLER}. Run setup first.")

    for folder in (DIST_DIR / APP_NAME, BUILD_DIR):
        if folder.exists():
            shutil.rmtree(folder, ignore_errors=True)

    # 1. Generate base spec using pyi-makespec
    makespec_cmd = [
        str(MAKESPEC),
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

    res = subprocess.run(makespec_cmd, cwd=str(ROOT))
    if res.returncode != 0:
        raise SystemExit(res.returncode)

    # 2. Add console CLI executable sharing the same _internal bundle
    spec_text = SPEC_FILE.read_text(encoding="utf-8")
    cli_exe_block = f"""
exe_cli = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='{CLI_NAME}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
"""
    spec_text = spec_text.replace("coll = COLLECT(\n    exe,", cli_exe_block + "\ncoll = COLLECT(\n    exe,\n    exe_cli,")
    SPEC_FILE.write_text(spec_text, encoding="utf-8")

    # 3. Build both executables from spec
    build_cmd = [str(PYINSTALLER), "--noconfirm", "--clean", str(SPEC_FILE)]
    print("Running PyInstaller:")
    print(" ".join(build_cmd))
    res = subprocess.run(build_cmd, cwd=str(ROOT))
    if res.returncode != 0:
        raise SystemExit(res.returncode)

    out_dir = DIST_DIR / APP_NAME
    print(f"\nStandalone build created at: {out_dir}")
    print(f"GUI Executable : {out_dir / (APP_NAME + '.exe')}")
    print(f"CLI Executable : {out_dir / (CLI_NAME + '.exe')}")


if __name__ == "__main__":
    main()
