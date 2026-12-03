"""Real-time GPU and system telemetry utilities."""

from __future__ import annotations

import subprocess
import sys
from typing import Any

import psutil


def _run_nvidia_smi() -> dict[str, Any] | None:
    """Query nvidia-smi without flashing a console window on Windows."""
    try:
        kwargs: dict[str, Any] = {
            "capture_output": True,
            "text": True,
            "timeout": 2,
        }
        if sys.platform == "win32":
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        res = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,utilization.gpu,memory.used,memory.total,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            **kwargs,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return None
        line = res.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 5:
            return None
        return {
            "name": parts[0],
            "gpu_util": int(float(parts[1])),
            "vram_used_mb": int(float(parts[2])),
            "vram_total_mb": int(float(parts[3])),
            "temp_c": int(float(parts[4])),
        }
    except Exception:
        return None


def get_system_stats() -> dict[str, Any]:
    """Return current GPU, VRAM, CPU, and RAM metrics."""
    smi = _run_nvidia_smi()
    cuda_available = smi is not None
    bf16_supported = cuda_available
    vram_allocated_mb = 0

    if "torch" in sys.modules:
        try:
            torch = sys.modules["torch"]
            if hasattr(torch, "cuda"):
                cuda_available = torch.cuda.is_available()
                bf16_supported = bool(cuda_available and torch.cuda.is_bf16_supported())
                if cuda_available:
                    vram_allocated_mb = int(torch.cuda.memory_allocated(0) / (1024 * 1024))
        except Exception:
            vram_allocated_mb = 0

    vm = psutil.virtual_memory()
    stats: dict[str, Any] = {
        "cuda_available": cuda_available,
        "bf16_supported": bf16_supported,
        "gpu_name": smi["name"] if smi else "CPU Mode",
        "gpu_util": smi["gpu_util"] if smi else 0,
        "vram_used_mb": smi["vram_used_mb"] if smi else vram_allocated_mb,
        "vram_total_mb": smi["vram_total_mb"] if smi else 0,
        "vram_torch_mb": vram_allocated_mb,
        "temp_c": smi["temp_c"] if smi else None,
        "cpu_percent": int(psutil.cpu_percent(interval=None)),
        "ram_used_gb": round(vm.used / (1024**3), 1),
        "ram_total_gb": round(vm.total / (1024**3), 1),
    }
    return stats
