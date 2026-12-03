# High-Speed Mode: vLLM via WSL2

On Windows, PyTorch `transformers` runs eagerly (~15–20 tok/s) because of Python + WDDM per-kernel launch overhead.  
You can run **vLLM** inside **WSL2 (Ubuntu)** with `FULL_DECODE_ONLY` CUDA Graphs for **3×–6× faster generation**, while keeping the Unlimited-SVG Studio Windows GUI, queue, live preview, and compare slider!

## 1. Start the vLLM Server in WSL2

Open **WSL2 (Ubuntu)** and run the included helper script (it reuses your already-downloaded `models/Unlimited-SVG` folder):

```bash
cd /mnt/e/_AI/LocalAISVG
bash scripts/start_vllm_wsl.sh
```

> **Note:** Make sure to unload the local Windows GPU model first (click **Unload** in the top bar) so WSL2 vLLM has full access to your GPU VRAM.

## 2. Switch Backend in Unlimited-SVG Studio

1. Open **Settings (⚙)** in Unlimited-SVG Studio.
2. Change **Inference Backend** to **vLLM Server (WSL2 / Linux — Fast)**.
3. Verify **vLLM Endpoint URL** is `http://127.0.0.1:10000/v1` and click **Test**.
4. Click **Save Settings**.

All queued images, live SVG streaming, and `/api/v1/vectorize` calls will now stream directly from the vLLM server!
