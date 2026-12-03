# Building Standalone Windows Executables

`build.py` / `build.ps1` uses PyInstaller (`UnlimitedSVG-Studio.spec`) to package both the GUI and console CLI into a single portable directory:

```powershell
.\build.ps1
```

## Output Structure

`dist\UnlimitedSVG-Studio\`
- `UnlimitedSVG-Studio.exe` — Windowed GUI application (Edge WebView2).
- `UnlimitedSVG-CLI.exe` — Console CLI application (`--console` subsystem for clean `stdout`/`stderr` piping).
- `_internal\` — Shared bundled Python 3.12, PyTorch CUDA, Transformers, FastAPI, and `ui/` assets.

## Model Weights in Standalone Builds
- When `UnlimitedSVG-Studio.exe` is run from `dist\UnlimitedSVG-Studio\`, it automatically checks for `models\` next to the `.exe` first, and falls back to `models\` in the repository root if present.
- To move the standalone build to another Windows machine, copy `dist\UnlimitedSVG-Studio\` (and optionally copy `models\` into `dist\UnlimitedSVG-Studio\models\`, or let it download on first run).
