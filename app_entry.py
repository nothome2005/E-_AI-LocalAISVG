"""PyInstaller entry point wrapper for both GUI (UnlimitedSVG-Studio) and CLI (UnlimitedSVG-CLI)."""

import os
import sys
from pathlib import Path

# PyInstaller --windowed sets stdout/stderr to None; uvicorn/transformers expect streams.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

# Always bundle src.cli for UnlimitedSVG-CLI.exe
import src.cli  # noqa: E402

if Path(sys.executable).stem.lower().startswith("unlimitedsvg-cli"):
    raise SystemExit(src.cli.main(sys.argv[1:]))
if len(sys.argv) > 1 and sys.argv[1] == "cli":
    raise SystemExit(src.cli.main(sys.argv[2:]))

from src.main import main  # noqa: E402

if __name__ == "__main__":
    main()
