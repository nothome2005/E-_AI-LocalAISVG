"""Local GPU/CPU inference engine for baidu/Unlimited-SVG with real-time streaming."""

from __future__ import annotations

import base64
import gc
import json
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Callable, TYPE_CHECKING

from .config import MODEL_LOCAL_DIR, MODEL_REPO_ID
from .svg_utils import (
    apply_content_viewbox,
    build_live_preview_svg,
    compute_content_box,
    extract_valid_svg,
    prepare_input_image,
)

if TYPE_CHECKING:
    import torch


def _make_cancel_criteria(cancel_event: threading.Event) -> Any:
    """Create a transformers StoppingCriteria without importing transformers at module load."""
    from transformers import StoppingCriteria

    class _CancelStoppingCriteria(StoppingCriteria):
        def __init__(self, ev: threading.Event) -> None:
            self.ev = ev

        def __call__(self, input_ids: Any, scores: Any, **kwargs: Any) -> bool:
            return self.ev.is_set()

    return _CancelStoppingCriteria(cancel_event)


class UnlimitedSVGEngine:
    """Manages local model weights, GPU/CPU loading, and streaming SVG generation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.model: Any = None
        self.tokenizer: Any = None
        self._orig_generate: Any = None
        self.device_used: str = "unloaded"
        self.dtype_used: str = ""
        self.status: str = "unloaded"  # unloaded | downloading | loading | ready | error
        self.last_error: str | None = None
        self._wsl_proc: subprocess.Popen[str] | None = None
        self._cg_decoder: Any = None

    def is_model_downloaded(self) -> bool:
        """Check if model weights exist in the local models/ directory."""
        return (
            MODEL_LOCAL_DIR.exists()
            and (MODEL_LOCAL_DIR / "config.json").exists()
            and any(MODEL_LOCAL_DIR.glob("model*.safetensors"))
        )

    def get_status(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "downloaded": self.is_model_downloaded(),
            "model_dir": str(MODEL_LOCAL_DIR),
            "device": self.device_used,
            "dtype": self.dtype_used,
            "error": self.last_error,
        }

    def download_model(self, log_cb: Callable[[str], None] | None = None) -> Path:
        """Download baidu/Unlimited-SVG strictly into local models/Unlimited-SVG."""
        self.status = "downloading"
        self.last_error = None
        if log_cb:
            log_cb(f"Downloading {MODEL_REPO_ID} to {MODEL_LOCAL_DIR} ...")
        try:
            from huggingface_hub import snapshot_download

            MODEL_LOCAL_DIR.mkdir(parents=True, exist_ok=True)
            path = snapshot_download(
                repo_id=MODEL_REPO_ID,
                local_dir=str(MODEL_LOCAL_DIR),
            )
            if log_cb:
                log_cb("Model download complete.")
            if self.model is None:
                self.status = "unloaded"
            else:
                self.status = "ready"
            return Path(path)
        except Exception as exc:
            self.status = "error"
            self.last_error = str(exc)
            raise

    def _apply_moe_fast_path(self, model: Any) -> int:
        """Vectorize DeepseekV2MoE.moe_infer to eliminate per-token CPU syncs and Python loops."""
        import torch
        import torch.nn.functional as F

        patched = 0
        for mod in model.modules():
            if mod.__class__.__name__ != "DeepseekV2MoE" or not hasattr(mod, "experts"):
                continue
            with torch.no_grad():
                w_gu = torch.stack(
                    [
                        torch.cat([e.gate_proj.weight.t(), e.up_proj.weight.t()], dim=-1).contiguous()
                        for e in mod.experts
                    ],
                    dim=0,
                )
                w_dn = torch.stack([e.down_proj.weight.t().contiguous() for e in mod.experts], dim=0)
                mod._w_gu = w_gu
                mod._w_dn = w_dn
                mod._n_experts = len(mod.experts)
                for e in mod.experts:
                    e.gate_proj.weight = None
                    e.up_proj.weight = None
                    e.down_proj.weight = None

            def _make_fast_moe(m: Any) -> Any:
                def _fast_moe_infer(x: Any, topk_ids: Any, topk_weight: Any) -> Any:
                    if x.shape[0] == 1:
                        idx = topk_ids[0]
                        gu = torch.bmm(x.expand(idx.shape[0], 1, -1), m._w_gu[idx])
                        g, u = gu.chunk(2, dim=-1)
                        h = F.silu(g) * u
                        out = torch.bmm(h, m._w_dn[idx]).squeeze(1)
                        return (out * topk_weight[0].unsqueeze(-1).to(out.dtype)).sum(dim=0, keepdim=True)

                    flat_ids = topk_ids.reshape(-1)
                    idxs = flat_ids.argsort()
                    sorted_tokens = x[idxs // topk_ids.shape[1]]
                    counts = torch.bincount(flat_ids, minlength=m._n_experts).tolist()
                    outs = []
                    s = 0
                    for i, c in enumerate(counts):
                        if c == 0:
                            continue
                        tok = sorted_tokens[s : s + c]
                        gu = tok @ m._w_gu[i]
                        g, u = gu.chunk(2, dim=-1)
                        outs.append((F.silu(g) * u) @ m._w_dn[i])
                        s += c
                    cat = torch.cat(outs, dim=0) if outs else sorted_tokens.new_empty(0)
                    new_x = torch.empty_like(cat)
                    new_x[idxs] = cat
                    return (new_x.view(*topk_ids.shape, -1) * topk_weight.unsqueeze(-1).to(new_x.dtype)).sum(dim=1)

                return _fast_moe_infer

            mod.moe_infer = _make_fast_moe(mod)
            patched += 1
        return patched

    def load_model(
        self,
        device_pref: str = "auto",
        log_cb: Callable[[str], None] | None = None,
    ) -> None:
        """Load tokenizer and model onto GPU (CUDA) or CPU."""
        with self._lock:
            if self.model is not None and self.status == "ready":
                return

            if not self.is_model_downloaded():
                self.download_model(log_cb=log_cb)

            self.status = "loading"
            self.last_error = None
            t0 = time.perf_counter()

            try:
                import torch
                from accelerate import init_empty_weights
                from safetensors.torch import load_file
                from transformers import AutoConfig, AutoModel, AutoTokenizer

                use_cuda = (
                    device_pref == "cuda"
                    or (device_pref == "auto" and torch.cuda.is_available())
                )
                if use_cuda and not torch.cuda.is_available():
                    raise RuntimeError("CUDA requested but no CUDA GPU is available.")

                if use_cuda:
                    torch.backends.cuda.matmul.allow_tf32 = True
                    torch.backends.cudnn.benchmark = True
                    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
                    target_device = "cuda"
                else:
                    dtype = torch.float32
                    target_device = "cpu"

                if log_cb:
                    log_cb(f"Loading tokenizer from {MODEL_LOCAL_DIR} ...")
                self.tokenizer = AutoTokenizer.from_pretrained(
                    str(MODEL_LOCAL_DIR),
                    trust_remote_code=True,
                )

                if log_cb:
                    log_cb(f"Loading Unlimited-SVG weights ({target_device}, {dtype}) ...")

                weights = list(MODEL_LOCAL_DIR.glob("model*.safetensors"))
                if len(weights) == 1:
                    # Direct-to-device loading avoids doubling CPU RAM usage on 16GB systems.
                    cfg = AutoConfig.from_pretrained(str(MODEL_LOCAL_DIR), trust_remote_code=True)
                    with init_empty_weights():
                        model = AutoModel.from_config(
                            cfg,
                            trust_remote_code=True,
                            torch_dtype=dtype,
                            attn_implementation="eager",
                        )
                    state_dict = load_file(str(weights[0]), device=target_device)
                    model.load_state_dict(state_dict, strict=False, assign=True)
                    del state_dict
                    # Materialize any non-persistent meta buffers and move CPU buffers to target_device
                    for mod in model.modules():
                        for key, buf in list(mod._buffers.items()):
                            if buf is None:
                                continue
                            if getattr(buf, "is_meta", False):
                                if key == "position_ids":
                                    mod._buffers[key] = torch.arange(buf.shape[-1], device=target_device).reshape(buf.shape)
                                else:
                                    mod._buffers[key] = torch.zeros(buf.shape, dtype=buf.dtype, device=target_device)
                            elif buf.device.type != target_device:
                                mod._buffers[key] = buf.to(device=target_device)
                    model = model.to(device=target_device, dtype=dtype).eval()
                else:
                    model = AutoModel.from_pretrained(
                        str(MODEL_LOCAL_DIR),
                        trust_remote_code=True,
                        use_safetensors=True,
                        torch_dtype=dtype,
                        attn_implementation="eager",
                        low_cpu_mem_usage=True,
                    ).eval()
                    if use_cuda:
                        model = model.cuda()

                if use_cuda:
                    from transformers.models.llama.modeling_llama import LlamaSdpaAttention

                    for layer in model.model.layers:
                        layer.self_attn.__class__ = LlamaSdpaAttention
                    model.config._attn_implementation = "sdpa"

                    patched = self._apply_moe_fast_path(model)
                    torch.cuda.empty_cache()

                    # Capture CUDA Graph + Static KV Cache (use full 32K context when VRAM allows)
                    free_mb = torch.cuda.mem_get_info()[0] // (1024 * 1024)
                    static_len = 32768 if free_mb > 3000 else 16384
                    try:
                        from .cudagraph_decoder import CudaGraphDecoder

                        self._cg_decoder = CudaGraphDecoder(model, max_seq_len=static_len)
                        if log_cb:
                            log_cb(
                                f"Optimized {patched} MoE layers + SDPA + CUDA Graph (ctx={static_len})."
                            )
                    except Exception as cg_exc:
                        self._cg_decoder = None
                        if log_cb:
                            log_cb(f"Optimized {patched} MoE layers + SDPA (CUDA Graph skipped: {cg_exc}).")

                self.model = model
                self._orig_generate = model.generate
                self.device_used = target_device
                self.dtype_used = str(dtype).replace("torch.", "")
                self.status = "ready"

                elapsed = time.perf_counter() - t0
                if log_cb:
                    log_cb(f"Model ready on {target_device.upper()} ({self.dtype_used}) in {elapsed:.1f}s.")
            except Exception as exc:
                self.model = None
                self.tokenizer = None
                self.status = "error"
                self.last_error = str(exc)
                if log_cb:
                    log_cb(f"Failed to load model: {exc}")
                raise

    def unload_model(self, log_cb: Callable[[str], None] | None = None) -> None:
        """Release model and free GPU VRAM."""
        with self._lock:
            self.model = None
            self.tokenizer = None
            self._orig_generate = None
            self._cg_decoder = None
            self.device_used = "unloaded"
            self.dtype_used = ""
            self.status = "unloaded"
            gc.collect()
            try:
                import torch

                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass
            if log_cb:
                log_cb("Model unloaded and VRAM freed.")

    def generate_svg_streaming(
        self,
        image_path: Path,
        *,
        temperature: float = 0.0,
        max_new_tokens: int = 30000,
        repetition_penalty: float = 1.0,
        base_size: int = 2048,
        cancel_event: threading.Event | None = None,
        on_chunk: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Run SVG generation on a single image with real-time token & SVG streaming."""
        if self.model is None or self.tokenizer is None:
            raise RuntimeError("Model is not loaded.")

        import torch
        from transformers import StoppingCriteriaList, TextIteratorStreamer

        cancel = cancel_event or threading.Event()
        t_start = time.perf_counter()

        with self._lock:
            with TemporaryDirectory() as tmp_dir:
                prepared = Path(tmp_dir) / "input.png"
                orig_w, orig_h = prepare_input_image(
                    image_path,
                    prepared,
                    target_size=base_size,
                )
                content_box = compute_content_box(orig_w, orig_h, base_size)

                orig_generate = self._orig_generate
                use_cg = self._cg_decoder is not None and float(repetition_penalty) == 1.0
                if use_cg:
                    tok_queue: queue.SimpleQueue[int | None] = queue.SimpleQueue()

                    def _cg_wrapped_generate(*args: Any, **kwargs: Any) -> Any:
                        input_ids = args[0] if args else kwargs.pop("input_ids")
                        return self._cg_decoder.generate(
                            input_ids,
                            images=kwargs.get("images"),
                            images_seq_mask=kwargs.get("images_seq_mask"),
                            images_spatial_crop=kwargs.get("images_spatial_crop"),
                            eos_token_id=kwargs.get("eos_token_id", self.tokenizer.eos_token_id),
                            max_new_tokens=int(max_new_tokens),
                            temperature=float(temperature),
                            cancel_event=cancel,
                            on_token=tok_queue.put,
                        )

                    self.model.generate = _cg_wrapped_generate
                else:
                    streamer = TextIteratorStreamer(
                        self.tokenizer,
                        skip_prompt=True,
                        skip_special_tokens=True,
                    )

                    gen_kwargs_override: dict[str, Any] = {
                        "max_new_tokens": int(max_new_tokens),
                        "no_repeat_ngram_size": 0,
                        "repetition_penalty": float(repetition_penalty),
                        "streamer": streamer,
                        "stopping_criteria": StoppingCriteriaList([_make_cancel_criteria(cancel)]),
                    }
                    if float(temperature) > 0.0:
                        gen_kwargs_override["do_sample"] = True
                        gen_kwargs_override["temperature"] = float(temperature)
                    else:
                        gen_kwargs_override["do_sample"] = False

                    def _wrapped_generate(*args: Any, **kwargs: Any) -> Any:
                        kwargs.pop("temperature", None)
                        kwargs.update(gen_kwargs_override)
                        return orig_generate(*args, **kwargs)

                    self.model.generate = _wrapped_generate

                infer_result: dict[str, Any] = {"raw": None, "error": None}

                def _run_infer() -> None:
                    try:
                        with torch.inference_mode():
                            raw = self.model.infer(
                                self.tokenizer,
                                prompt="<image> SVG:",
                                image_file=str(prepared),
                                output_path=tmp_dir,
                                base_size=base_size,
                                image_size=base_size,
                                crop_mode=False,
                                eval_mode=True,
                            )
                        infer_result["raw"] = raw
                    except Exception as exc:
                        infer_result["error"] = exc
                    finally:
                        if use_cg:
                            tok_queue.put(None)
                        else:
                            try:
                                streamer.end()
                            except Exception:
                                pass

                worker = threading.Thread(target=_run_infer, daemon=True)
                worker.start()

                collected: list[str] = []
                token_chunks = 0
                last_preview_time = 0.0

                if use_cg:
                    pending_ids: list[int] = []
                    eos_id = self.tokenizer.eos_token_id
                    while True:
                        tid = tok_queue.get()
                        if tid is None:
                            break
                        if tid != eos_id:
                            pending_ids.append(tid)
                            token_chunks += 1
                        now = time.perf_counter()
                        if on_chunk and (now - last_preview_time >= 0.30 or tok_queue.empty() and token_chunks % 32 == 0):
                            if pending_ids:
                                piece = self.tokenizer.decode(pending_ids, skip_special_tokens=True)
                                pending_ids.clear()
                                if piece:
                                    collected.append(piece)
                            last_preview_time = now
                            partial_raw = "".join(collected)
                            elapsed = now - t_start
                            preview = build_live_preview_svg(partial_raw)
                            if preview:
                                preview = apply_content_viewbox(preview, content_box)
                            on_chunk(
                                {
                                    "delta": "",
                                    "raw_length": len(partial_raw),
                                    "chunks": token_chunks,
                                    "elapsed_s": round(elapsed, 2),
                                    "cps": round(len(partial_raw) / max(elapsed, 0.01), 1),
                                    "preview_svg": preview,
                                    "partial_tail": partial_raw[-1200:],
                                }
                            )
                    if pending_ids:
                        collected.append(self.tokenizer.decode(pending_ids, skip_special_tokens=True))
                else:
                    for text_piece in streamer:
                        if text_piece:
                            collected.append(text_piece)
                            token_chunks += 1
                        now = time.perf_counter()
                        if on_chunk and (now - last_preview_time >= 0.30 or "</svg>" in text_piece):
                            last_preview_time = now
                            partial_raw = "".join(collected)
                            elapsed = now - t_start
                            preview = build_live_preview_svg(partial_raw)
                            if preview:
                                preview = apply_content_viewbox(preview, content_box)
                            on_chunk(
                                {
                                    "delta": text_piece,
                                    "raw_length": len(partial_raw),
                                    "chunks": token_chunks,
                                    "elapsed_s": round(elapsed, 2),
                                    "cps": round(len(partial_raw) / max(elapsed, 0.01), 1),
                                    "preview_svg": preview,
                                    "partial_tail": partial_raw[-1200:],
                                }
                            )

                worker.join()
                self.model.generate = orig_generate

                if cancel.is_set():
                    raise InterruptedError("Generation cancelled by user.")
                if infer_result["error"] is not None:
                    raise infer_result["error"]

                raw_output = infer_result["raw"] or "".join(collected)
                svg = apply_content_viewbox(extract_valid_svg(raw_output), content_box)
                elapsed_total = round(time.perf_counter() - t_start, 2)

                return {
                    "svg": svg,
                    "raw": raw_output,
                    "elapsed_s": elapsed_total,
                    "orig_width": orig_w,
                    "orig_height": orig_h,
                }

    @staticmethod
    def check_vllm_server(vllm_url: str) -> dict[str, Any]:
        """Check if an OpenAI-compatible vLLM server is reachable."""
        import requests

        base = vllm_url.rstrip("/")
        try:
            resp = requests.get(f"{base}/models", timeout=2.5)
            resp.raise_for_status()
            data = resp.json()
            models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
            return {"ok": True, "models": models}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def start_vllm_wsl(
        self,
        port: int = 10000,
        log_cb: Callable[[str], None] | None = None,
    ) -> dict[str, Any]:
        """Launch scripts/start_vllm_wsl.sh inside WSL2 automatically in background."""
        if self._wsl_proc is not None and self._wsl_proc.poll() is None:
            return {"ok": True, "already_running": True}

        from .config import APP_ROOT

        # Unload Windows PyTorch model first (wait for any in-flight preload) so WSL2 has full GPU VRAM
        with self._lock:
            if self.model is not None:
                self.model = None
                self.tokenizer = None
                self._orig_generate = None
                self.device_used = "unloaded"
                self.dtype_used = ""
                self.status = "unloaded"
                gc.collect()
                try:
                    import torch

                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except Exception:
                    pass
                if log_cb:
                    log_cb("Model unloaded and VRAM freed for WSL2 vLLM.")

        drive = APP_ROOT.drive.rstrip(":").lower()
        rest = APP_ROOT.as_posix().split(":", 1)[-1]
        wsl_root = f"/mnt/{drive}{rest}"
        cmd = [
            "wsl.exe",
            "-e",
            "bash",
            "-lc",
            f"cd '{wsl_root}' && PORT={int(port)} bash scripts/start_vllm_wsl.sh",
        ]
        kwargs: dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        if log_cb:
            log_cb("Starting WSL2 vLLM server in background...")
        proc = subprocess.Popen(cmd, **kwargs)
        self._wsl_proc = proc

        def _pump_logs() -> None:
            if proc.stdout is None:
                return
            for line in proc.stdout:
                txt = line.strip()
                if txt and log_cb:
                    log_cb(f"[vLLM] {txt}")

        threading.Thread(target=_pump_logs, daemon=True).start()
        return {"ok": True, "pid": proc.pid}

    def stop_vllm_wsl(self, log_cb: Callable[[str], None] | None = None) -> dict[str, Any]:
        """Stop the background WSL2 vLLM process if managed by this app."""
        if self._wsl_proc is not None and self._wsl_proc.poll() is None:
            self._wsl_proc.terminate()
            try:
                self._wsl_proc.wait(timeout=5)
            except Exception:
                self._wsl_proc.kill()
        self._wsl_proc = None
        if log_cb:
            log_cb("Stopped WSL2 vLLM process.")
        return {"ok": True}

    def generate_svg_vllm(
        self,
        image_path: Path,
        *,
        vllm_url: str = "http://127.0.0.1:10000/v1",
        vllm_model: str = "Unlimited-SVG",
        temperature: float = 0.0,
        max_new_tokens: int = 30000,
        repetition_penalty: float = 1.0,
        base_size: int = 2048,
        cancel_event: threading.Event | None = None,
        on_chunk: Callable[[dict[str, Any]], None] | None = None,
    ) -> dict[str, Any]:
        """Stream SVG generation from a local/WSL2 vLLM OpenAI-compatible server."""
        import requests

        cancel = cancel_event or threading.Event()
        t_start = time.perf_counter()
        base = vllm_url.rstrip("/")

        with TemporaryDirectory() as tmp_dir:
            prepared = Path(tmp_dir) / "input.png"
            orig_w, orig_h = prepare_input_image(
                image_path,
                prepared,
                target_size=base_size,
            )
            content_box = compute_content_box(orig_w, orig_h, base_size)
            b64 = base64.b64encode(prepared.read_bytes()).decode("ascii")
            data_url = f"data:image/png;base64,{b64}"

        payload: dict[str, Any] = {
            "model": vllm_model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": "<image> SVG:"},
                    ],
                }
            ],
            "temperature": float(temperature),
            "top_p": 1,
            "max_tokens": int(max_new_tokens),
            "stream": True,
            "top_k": 0 if float(temperature) == 0.0 else -1,
            "repetition_penalty": float(repetition_penalty),
        }

        collected: list[str] = []
        token_chunks = 0
        last_preview_time = 0.0

        with requests.post(
            f"{base}/chat/completions",
            json=payload,
            stream=True,
            timeout=(5, 600),
        ) as resp:
            resp.raise_for_status()
            for raw_line in resp.iter_lines(decode_unicode=True):
                if cancel.is_set():
                    raise InterruptedError("Generation cancelled by user.")
                if not raw_line or not raw_line.startswith("data:"):
                    continue
                data_str = raw_line[5:].strip()
                if data_str == "[DONE]":
                    break
                try:
                    evt = json.loads(data_str)
                    choices = evt.get("choices") or []
                    delta_text = choices[0].get("delta", {}).get("content") or "" if choices else ""
                except Exception:
                    delta_text = ""

                if delta_text:
                    collected.append(delta_text)
                    token_chunks += 1
                    now = time.perf_counter()
                    if on_chunk and (now - last_preview_time >= 0.25 or "</svg>" in delta_text):
                        last_preview_time = now
                        partial_raw = "".join(collected)
                        elapsed = now - t_start
                        preview = build_live_preview_svg(partial_raw)
                        if preview:
                            preview = apply_content_viewbox(preview, content_box)
                        on_chunk(
                            {
                                "delta": delta_text,
                                "raw_length": len(partial_raw),
                                "chunks": token_chunks,
                                "elapsed_s": round(elapsed, 2),
                                "cps": round(len(partial_raw) / max(elapsed, 0.01), 1),
                                "preview_svg": preview,
                                "partial_tail": partial_raw[-1200:],
                            }
                        )

        raw_output = "".join(collected)
        svg = apply_content_viewbox(extract_valid_svg(raw_output), content_box)
        elapsed_total = round(time.perf_counter() - t_start, 2)
        return {
            "svg": svg,
            "raw": raw_output,
            "elapsed_s": elapsed_total,
            "orig_width": orig_w,
            "orig_height": orig_h,
        }
