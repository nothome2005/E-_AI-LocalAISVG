#!/usr/bin/env bash
set -euo pipefail

# Run baidu/Unlimited-SVG with vLLM inside WSL2 (Ubuntu) for maximum CUDA Graph speed.
# Uses the already-downloaded local weights on E:\_AI\LocalAISVG\models\Unlimited-SVG
# so you don't need to re-download the 6.7 GB model.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
MODEL_DIR="${MODEL_DIR:-$PROJECT_ROOT/models/Unlimited-SVG}"
VENV_DIR="${VENV_DIR:-$PROJECT_ROOT/.venv-wsl-vllm}"
PORT="${PORT:-10000}"

if ! command -v uv >/dev/null 2>&1; then
  echo "Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "Creating vLLM environment at $VENV_DIR..."
  uv venv "$VENV_DIR" --python 3.12
  uv pip install --python "$VENV_DIR/bin/python" \
    vllm==0.33.0 torch==2.14.0 nvidia-cudnn-cu13==9.24.0.43 \
    openai==3.60.0 pillow==13.0.0

  # Patch vLLM deepseek_ocr processor to 2048x2048 without tiling
  "$VENV_DIR/bin/python" - <<'PY'
import re, sysconfig
from pathlib import Path

path = Path(sysconfig.get_path("purelib")) / "vllm/transformers_utils/processors/deepseek_ocr.py"
source = path.read_text()
for name, value in {"BASE_SIZE": 2048, "IMAGE_SIZE": 2048, "CROP_MODE": False}.items():
    source, count = re.subn(rf"^{name} = .+$", f"{name} = {value}", source, flags=re.M)
    if count != 1:
        raise RuntimeError(f"Cannot configure {name}")
tmp = path.with_suffix(".py.tmp")
tmp.write_text(source)
tmp.replace(path)
PY
fi

VLLM_CUDNN_LIB="$VENV_DIR/lib/python3.12/site-packages/nvidia/cudnn/lib"
export LD_LIBRARY_PATH="$VLLM_CUDNN_LIB${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"
export VLLM_USE_V2_MODEL_RUNNER=0
export TRITON_ALLOW_NON_CONSTEXPR_GLOBALS=1

echo "Starting vLLM Unlimited-SVG server on http://127.0.0.1:$PORT ..."
echo "Model path: $MODEL_DIR"

exec "$VENV_DIR/bin/vllm" serve "$MODEL_DIR" \
  --served-model-name Unlimited-SVG \
  --trust-remote-code \
  --no-enable-prefix-caching \
  --mm-processor-cache-gb 0 \
  --limit-mm-per-prompt '{"image":1}' \
  --max-model-len 32768 \
  --max-num-seqs 1 \
  --gpu-memory-utilization 0.8 \
  --compilation-config '{"cudagraph_mode":"FULL_DECODE_ONLY","cudagraph_capture_sizes":[1,2,4,8]}' \
  --host 0.0.0.0 \
  --port "$PORT"
