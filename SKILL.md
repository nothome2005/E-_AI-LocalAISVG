---
name: unlimited-svg-studio
description: Convert raster images (PNG, JPG, WebP, logos, UI screenshots, diagrams, photos) into clean, editable SVG vector graphics locally on GPU using baidu/Unlimited-SVG via CLI or REST API.
---

# Unlimited-SVG Studio Skill

Use this tool whenever you need to vectorize a raster image (or a batch folder of images) into structured, editable `<svg>` XML locally on the user's GPU.

## Entrypoints

- **Dev CLI**: `.\ulsvg.bat` (in workspace `e:\_AI\LocalAISVG`)
- **Standalone CLI**: `.\dist\UnlimitedSVG-Studio\UnlimitedSVG-CLI.exe`
- **Local REST API** (when `serve` or GUI is running): `http://127.0.0.1:8765` (or the active server port)

Always prefer `--json` when invoking the CLI from an AI agent so output is structured and easy to parse.

## 1. Check Status & GPU Availability

```powershell
.\ulsvg.bat status --json
```

Returns:
```json
{
  "model": {
    "status": "unloaded",
    "downloaded": true,
    "model_dir": "...\\models\\Unlimited-SVG"
  },
  "telemetry": {
    "cuda_available": true,
    "bf16_supported": true,
    "gpu_name": "NVIDIA GeForce RTX 5060 Ti",
    "vram_used_mb": 2550,
    "vram_total_mb": 16311
  }
}
```

If `model.downloaded` is `false`, download weights first:
```powershell
.\ulsvg.bat download --json
```

## 2. Convert Images via CLI

### Single image -> file + JSON summary
```powershell
.\ulsvg.bat convert "path/to/input.png" -o "path/to/output.svg" --json
```

### Single image -> raw SVG on stdout
```powershell
.\ulsvg.bat convert "path/to/input.png" --stdout
```

### Batch folder (recursive)
```powershell
.\ulsvg.bat convert "path/to/folder" -r -o "path/to/out_dir" --json
```

### Temperature & Resolution Guidelines
- **Logos, icons, CAD, diagrams, charts, UI screenshots**: `--temp 0.0` (deterministic, exact geometry).
- **Natural photos & complex illustrations**: `--temp 0.6` (avoids repetitive stroke loops).
- **Resolution**: `--size 2048` (default, max detail) or `--size 1024` (faster prefill).

## 3. Persistent Server Mode (Recommended for Multiple Calls)

Loading the 6.7 GB model takes ~15s per CLI invocation. If you need to vectorize multiple images across separate steps, start the server once with `--preload`:

```powershell
.\ulsvg.bat serve --port 8765 --preload
```

Then call the synchronous endpoint `POST /api/v1/vectorize`:

```bash
curl -X POST "http://127.0.0.1:8765/api/v1/vectorize" \
  -H "Content-Type: application/json" \
  -d '{"path": "E:/path/to/image.png", "temperature": 0.0, "base_size": 2048}'
```

Response:
```json
{
  "ok": true,
  "svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" ...>...</svg>",
  "elapsed_s": 14.2,
  "stats": {
    "paths": 42,
    "shapes": 3,
    "texts": 0,
    "groups": 6,
    "bytes": 8412
  }
}
```

Pass `?raw=true` to receive `image/svg+xml` directly instead of JSON, or upload a file via `multipart/form-data` (`-F file=@image.png`).
