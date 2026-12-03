# Architecture & Performance

## Overview

Unlimited-SVG Studio is structured as a local client-server desktop application:

1. **Backend (`src/server.py`, `src/engine.py`, `src/queue_manager.py`)**
   - FastAPI + Uvicorn running on `127.0.0.1` (ephemeral port in desktop mode, configurable in `serve` mode).
   - Lazy-imports `torch` and `transformers` so the UI launches in < 1 second, while the model preloads in a background thread.
   - Strictly scopes `HF_HOME`, `HF_HUB_CACHE`, `TRANSFORMERS_CACHE`, and `TORCH_HOME` inside the application root (`src/config.py`).

2. **Desktop Frontend (`src/main.py`, `ui/`)**
   - Native Windows **Edge WebView2** container via `pywebview` (zero bundled browser bloat, full hardware-accelerated SVG rendering).
   - Native OS drag-and-drop hook (`window.dom.document.events.drop`) captures full local file and folder paths without duplicating files.
   - Real-time SVG streaming: `src/svg_utils.py` closes unclosed `<g>`/`<svg>` tags (`build_live_preview_svg`) and crops `viewBox` to the original aspect ratio (`apply_content_viewbox`) so live previews match the source image 1:1.

3. **GPU Optimizations (`src/engine.py`)**
   - **Zero-RAM-overhead weight loading**: Uses `accelerate.init_empty_weights()` + `safetensors.torch.load_file(..., device="cuda")` + `load_state_dict(..., assign=True)` to avoid doubling CPU RAM usage on 16 GB systems.
   - **Vectorized MoE Fast Path (`_apply_moe_fast_path`)**: Stacks all 64 experts per `DeepseekV2MoE` layer into contiguous tensors (`_w_gu`, `_w_dn`) and executes decode steps via batched `torch.bmm`, eliminating per-token `cpu().numpy()` GPU-to-CPU syncs and Python expert loops.
