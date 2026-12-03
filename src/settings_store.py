"""Persistent user settings stored locally in settings.json."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import OUTPUTS_DIR, SETTINGS_FILE


DEFAULT_SETTINGS: dict[str, Any] = {
    "language": "en",
    "theme": "obsidian",
    "backend": "transformers",  # "transformers" | "vllm"
    "vllm_url": "http://127.0.0.1:10000/v1",
    "vllm_model": "Unlimited-SVG",
    "temperature": 0.0,
    "max_new_tokens": 30000,
    "repetition_penalty": 1.0,
    "base_size": 2048,
    "device": "auto",  # "auto", "cuda", "cpu"
    "output_dir": str(OUTPUTS_DIR),
    "save_alongside_source": False,
    "save_raw_txt": False,
    "auto_start_queue": False,
    "auto_load_model": True,
}


def load_settings() -> dict[str, Any]:
    """Load settings from local settings.json merged with defaults."""
    data = dict(DEFAULT_SETTINGS)
    if SETTINGS_FILE.exists():
        try:
            raw = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for k, v in raw.items():
                    if k in DEFAULT_SETTINGS:
                        data[k] = v
        except Exception:
            pass
    # Ensure output_dir exists
    Path(data["output_dir"]).mkdir(parents=True, exist_ok=True)
    return data


def save_settings(updates: dict[str, Any]) -> dict[str, Any]:
    """Persist settings updates to local settings.json."""
    current = load_settings()
    for k, v in updates.items():
        if k in DEFAULT_SETTINGS:
            current[k] = v
    Path(current["output_dir"]).mkdir(parents=True, exist_ok=True)
    SETTINGS_FILE.write_text(json.dumps(current, indent=2, ensure_ascii=False), encoding="utf-8")
    return current
