# Unlimited-SVG Studio

A **100% local Windows desktop application, CLI, and REST API** for converting raster images (logos, UI screenshots, CAD diagrams, illustrations, photos) into clean, structured, editable **SVG** vector graphics powered by **[baidu/Unlimited-SVG](https://huggingface.co/baidu/Unlimited-SVG)**.

> **Upstream Model & Credits:**  
> This project is a local Windows GUI/CLI wrapper around Baidu's open-source **Unlimited-SVG** model:  
> - Hugging Face Model: [baidu/Unlimited-SVG](https://huggingface.co/baidu/Unlimited-SVG)  
> - Official GitHub: [baidu/Unlimited-SVG](https://github.com/baidu/Unlimited-SVG)  
>
> **Note on Model Weights:** Model weights (~6.7 GB) are **not** stored in this repository. They are downloaded automatically on first use (or via CLI `download`) into the local `models/Unlimited-SVG/` directory.

---

## Key Features

- **100% Local & Self-Contained** — All Python dependencies (`.venv`), Hugging Face caches (`.hf_cache`), model weights (`models/`), and outputs (`outputs/`) live strictly inside this folder.
- **GPU Accelerated (CUDA)** — Direct-to-VRAM `bfloat16` / `float16` loading (minimal system RAM overhead) + vectorized DeepSeek-V2 MoE inference (`torch.bmm` without per-token CPU syncs).
- **Real-Time SVG Observation (`● LIVE`)** — Watch the SVG render stroke-by-stroke as tokens stream in, or inspect the live XML code.
- **Native Drag & Drop + Batch Queue** — Drag individual images or entire folders directly into the window, reorder items, pause/resume, cancel mid-generation, or retry. Generation starts explicitly when you click **Start**.
- **1:1 Aspect-Matched Viewers** — Split View, interactive Before/After Compare Slider, SVG-Only canvas (with zoom & checkerboard toggle), and Code View.
- **5 Built-In Themes** — `Obsidian Dark`, `Midnight Neon`, `Studio Light`, `Nordic Frost`, `Solarized Dusk`.
- **AI-Ready CLI & REST API** — Built-in console CLI (`ulsvg.bat` / `UnlimitedSVG-CLI.exe`) with `--json` / `--stdout` flags and a synchronous `POST /api/v1/vectorize` endpoint for external tools and AI agents.
- **Standalone Windows Builder** — One-command PyInstaller build producing `UnlimitedSVG-Studio.exe` (GUI) and `UnlimitedSVG-CLI.exe` (CLI).

---

## Quick Start (Development Mode)

### Prerequisites
- Windows 10/11 (64-bit)
- NVIDIA GPU with CUDA support (12+ GB VRAM recommended for `bfloat16`, e.g., RTX 3060 / 4070 / 5060 Ti)
- Python 3.12 + [`uv`](https://docs.astral.sh/uv/) (recommended)

### 1. Clone & Create Local Environment
```powershell
git clone https://github.com/nothome2005/E-_AI-LocalAISVG.git
cd E-_AI\LocalAISVG
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

### 2. Download Model Weights Locally
The model will be downloaded into `models/Unlimited-SVG/` (never into your global user profile):
```powershell
.\ulsvg.bat download
```

### 3. Launch the GUI
```powershell
.\run.bat
```

---

## CLI & AI Agent Usage

Use `ulsvg.bat` (dev mode) or `dist\UnlimitedSVG-Studio\UnlimitedSVG-CLI.exe` (standalone build):

```powershell
# Check GPU, VRAM, and local model status
.\ulsvg.bat status --json

# Convert a single image to SVG (machine-readable JSON output)
.\ulsvg.bat convert input.png -o output.svg --json

# Pipe raw SVG directly to stdout
.\ulsvg.bat convert input.png --stdout > vector.svg

# Batch-convert an entire folder of photos (higher temperature for natural scenes)
.\ulsvg.bat convert .\photos -r -o .\svg_out --temp 0.6 --json

# Start a persistent headless API server (keeps model hot in VRAM)
.\ulsvg.bat serve --port 8765 --preload
```

See [docs/CLI_AND_API.md](docs/CLI_AND_API.md) for full API details, and [SKILL.md](SKILL.md) for an AI-agent-ready skill specification.

---

## Building Standalone Windows Executables

Build portable `UnlimitedSVG-Studio.exe` (GUI) and `UnlimitedSVG-CLI.exe` (console CLI) into `dist\UnlimitedSVG-Studio\`:

```powershell
.\build.ps1
```

Both executables share the same `_internal/` runtime directory. See [docs/BUILDING.md](docs/BUILDING.md) for details.

---

## Documentation

- [CLI & REST API Reference](docs/CLI_AND_API.md)
- [Architecture & Performance](docs/ARCHITECTURE.md)
- [Building Standalone Releases](docs/BUILDING.md)
- [AI Agent Skill (`SKILL.md`)](SKILL.md)

## License

This application wrapper is provided under the MIT License.  
The underlying model `baidu/Unlimited-SVG` is licensed under the MIT License by Baidu.
