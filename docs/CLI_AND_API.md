# CLI & REST API Reference

Unlimited-SVG Studio provides both a command-line interface and a local HTTP/WebSocket API for automation, pipelines, and AI agents.

## CLI Reference

Run via `.\ulsvg.bat <command>` (dev) or `dist\UnlimitedSVG-Studio\UnlimitedSVG-CLI.exe <command>` (standalone).

### `status`
Check local model availability and GPU/VRAM telemetry.
```powershell
.\ulsvg.bat status [--json]
```

### `download`
Download `baidu/Unlimited-SVG` weights from Hugging Face into `models/Unlimited-SVG/`.
```powershell
.\ulsvg.bat download [--json]
```

### `convert`
Convert one or more images or folders into SVG files.
```powershell
.\ulsvg.bat convert <inputs...> [options]
```
Options:
- `-o, --output <path>` — Output `.svg` file (single input) or directory (batch). Defaults to `outputs/`.
- `-r, --recursive` — Recursively scan input directories.
- `--temp <float>` — Sampling temperature (`0.0` for CAD/logos/UI, `0.5–0.8` for photos). Default: `0.0`.
- `--size <1024|2048>` — Input canvas size. Default: `2048`.
- `--max-tokens <int>` — Maximum generated tokens. Default: `30000`.
- `--rep-penalty <float>` — Repetition penalty. Default: `1.0`.
- `--device <auto|cuda|cpu>` — Compute device. Default: `auto`.
- `--stdout` — Print raw `<svg>` XML to stdout (single input only).
- `--json` — Print structured JSON result.
- `-q, --quiet` — Suppress progress logs.

### `serve`
Start the headless FastAPI + WebSocket server without opening a GUI window.
```powershell
.\ulsvg.bat serve [--host 127.0.0.1] [--port 8765] [--device auto] [--preload]
```

---

## REST API Reference

### `POST /api/v1/vectorize`
Synchronous vectorization endpoint. Auto-loads the model if not already loaded.

**Option A — JSON local file path:**
```json
{
  "path": "C:/images/logo.png",
  "temperature": 0.0,
  "base_size": 2048,
  "max_new_tokens": 30000,
  "repetition_penalty": 1.0
}
```

**Option B — Multipart file upload:**
`POST /api/v1/vectorize?temperature=0.0&base_size=2048` with form field `file`.

**Query parameters:**
- `raw=true` — Return `image/svg+xml` directly instead of JSON.

### Other Endpoints
- `GET /api/status` — Model status, queue snapshot, settings, GPU telemetry, recent logs.
- `POST /api/model/load` / `POST /api/model/unload` — Load or free VRAM.
- `POST /api/queue/add-paths` — Enqueue local file/folder paths `{"paths": [...]}`.
- `POST /api/queue/start` / `POST /api/queue/pause` / `POST /api/queue/cancel` — Queue control.
- `WS /ws` — Real-time events: `telemetry`, `model_status`, `queue_update`, `stream_chunk`, `item_done`, `log`.
