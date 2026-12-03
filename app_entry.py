"""PyInstaller entry point wrapper so relative imports in src.* work cleanly."""

import os
import sys

# PyInstaller --windowed sets stdout/stderr to None; uvicorn/transformers expect streams.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from src.main import main

if __name__ == "__main__":
    main()
