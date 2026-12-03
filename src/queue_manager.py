"""Thread-safe batch queue manager for Unlimited-SVG generation."""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .config import OUTPUTS_DIR
from .engine import UnlimitedSVGEngine
from .settings_store import load_settings
from .svg_utils import count_svg_elements, is_supported_image


@dataclass
class QueueItem:
    id: str
    filename: str
    source_path: str
    status: str = "queued"  # queued | running | done | error | cancelled
    output_svg_path: str | None = None
    error: str | None = None
    elapsed_s: float = 0.0
    stats: dict[str, int] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))
    svg_text: str | None = None

    def to_public_dict(self, include_svg: bool = False) -> dict[str, Any]:
        d = asdict(self)
        if not include_svg:
            d.pop("svg_text", None)
        return d


class QueueManager:
    """Manages an ordered queue of images and runs Unlimited-SVG inference."""

    def __init__(
        self,
        engine: UnlimitedSVGEngine,
        broadcaster: Callable[[str, dict[str, Any]], None],
    ) -> None:
        self.engine = engine
        self._broadcast = broadcaster
        self._lock = threading.RLock()
        self._items: list[QueueItem] = []
        self._wake_event = threading.Event()
        self._cancel_current_event = threading.Event()
        self.is_paused: bool = not bool(load_settings().get("auto_start_queue", False))
        self.active_item_id: str | None = None
        self.logs: list[dict[str, str]] = []
        self._stop_worker = False
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()

    def log(self, message: str, level: str = "info") -> None:
        entry = {
            "ts": datetime.now().strftime("%H:%M:%S"),
            "level": level,
            "message": message,
        }
        with self._lock:
            self.logs.append(entry)
            if len(self.logs) > 300:
                self.logs = self.logs[-300:]
        self._broadcast("log", entry)

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "paused": self.is_paused,
                "active_item_id": self.active_item_id,
                "items": [item.to_public_dict(include_svg=False) for item in self._items],
                "counts": {
                    "total": len(self._items),
                    "queued": sum(1 for i in self._items if i.status == "queued"),
                    "running": sum(1 for i in self._items if i.status == "running"),
                    "done": sum(1 for i in self._items if i.status == "done"),
                    "error": sum(1 for i in self._items if i.status == "error"),
                },
            }

    def get_item(self, item_id: str) -> QueueItem | None:
        with self._lock:
            for item in self._items:
                if item.id == item_id:
                    return item
            return None

    def add_paths(self, paths: list[str], auto_start: bool | None = None) -> list[dict[str, Any]]:
        """Add image files or directories (batch packs) to the queue."""
        discovered: list[Path] = []
        for raw in paths:
            p = Path(raw)
            if p.is_dir():
                for child in sorted(p.rglob("*")):
                    if is_supported_image(child):
                        discovered.append(child)
            elif is_supported_image(p):
                discovered.append(p)

        added: list[QueueItem] = []
        with self._lock:
            for img_path in discovered:
                item = QueueItem(
                    id=uuid.uuid4().hex[:10],
                    filename=img_path.name,
                    source_path=str(img_path),
                )
                self._items.append(item)
                added.append(item)

        if added:
            self.log(f"Added {len(added)} image(s) to queue.")
            settings = load_settings()
            should_start = settings["auto_start_queue"] if auto_start is None else auto_start
            if should_start:
                with self._lock:
                    self.is_paused = False
                self._wake_event.set()
            self._broadcast("queue_update", self.get_snapshot())

        return [i.to_public_dict() for i in added]

    def start(self) -> None:
        with self._lock:
            self.is_paused = False
        self._wake_event.set()
        self._broadcast("queue_update", self.get_snapshot())

    def pause(self) -> None:
        with self._lock:
            self.is_paused = True
        self._broadcast("queue_update", self.get_snapshot())

    def cancel_current(self) -> None:
        self._cancel_current_event.set()
        self.log("Cancelling active generation...", level="warn")

    def remove_item(self, item_id: str) -> bool:
        with self._lock:
            for idx, item in enumerate(self._items):
                if item.id == item_id:
                    if item.status == "running":
                        self._cancel_current_event.set()
                        return True
                    self._items.pop(idx)
                    self._broadcast("queue_update", self.get_snapshot())
                    return True
        return False

    def retry_item(self, item_id: str) -> bool:
        with self._lock:
            for item in self._items:
                if item.id == item_id and item.status in ("error", "cancelled", "done"):
                    item.status = "queued"
                    item.error = None
                    item.elapsed_s = 0.0
                    self._broadcast("queue_update", self.get_snapshot())
                    if not self.is_paused:
                        self._wake_event.set()
                    return True
        return False

    def move_item(self, item_id: str, direction: int) -> bool:
        with self._lock:
            idx = next((i for i, it in enumerate(self._items) if it.id == item_id), -1)
            if idx == -1:
                return False
            new_idx = idx + direction
            if new_idx < 0 or new_idx >= len(self._items):
                return False
            if self._items[idx].status == "running" or self._items[new_idx].status == "running":
                return False
            self._items[idx], self._items[new_idx] = self._items[new_idx], self._items[idx]
            self._broadcast("queue_update", self.get_snapshot())
            return True

    def clear_completed(self) -> None:
        with self._lock:
            self._items = [i for i in self._items if i.status in ("queued", "running")]
        self._broadcast("queue_update", self.get_snapshot())

    def clear_all(self) -> None:
        self._cancel_current_event.set()
        with self._lock:
            self._items = [i for i in self._items if i.status == "running"]
        self._broadcast("queue_update", self.get_snapshot())

    def _next_queued(self) -> QueueItem | None:
        with self._lock:
            if self.is_paused:
                return None
            for item in self._items:
                if item.status == "queued":
                    return item
            return None

    def _resolve_output_path(self, item: QueueItem, settings: dict[str, Any]) -> Path:
        stem = Path(item.filename).stem
        if settings.get("save_alongside_source"):
            base_dir = Path(item.source_path).parent
        else:
            base_dir = Path(settings.get("output_dir") or OUTPUTS_DIR)
        base_dir.mkdir(parents=True, exist_ok=True)
        candidate = base_dir / f"{stem}.svg"
        if candidate.exists():
            candidate = base_dir / f"{stem}_{item.id[:4]}.svg"
        return candidate

    def _worker_loop(self) -> None:
        while not self._stop_worker:
            item = self._next_queued()
            if item is None:
                # Re-arm manual start gate once queue drains when auto_start_queue is off
                if not self.is_paused and not load_settings().get("auto_start_queue", False):
                    with self._lock:
                        if not any(i.status == "queued" for i in self._items):
                            self.is_paused = True
                    self._broadcast("queue_update", self.get_snapshot())
                self._wake_event.wait(timeout=0.5)
                self._wake_event.clear()
                continue

            settings = load_settings()
            backend = settings.get("backend", "transformers")

            # Auto-load local model only when using transformers backend
            if backend != "vllm" and self.engine.status != "ready":
                try:
                    self._broadcast("model_status", self.engine.get_status())
                    self.engine.load_model(
                        device_pref=settings.get("device", "auto"),
                        log_cb=self.log,
                    )
                    self._broadcast("model_status", self.engine.get_status())
                except Exception as exc:
                    self.log(f"Model load failed: {exc}", level="error")
                    with self._lock:
                        self.is_paused = True
                    self._broadcast("model_status", self.engine.get_status())
                    self._broadcast("queue_update", self.get_snapshot())
                    continue

            self._cancel_current_event.clear()
            with self._lock:
                item.status = "running"
                item.error = None
                self.active_item_id = item.id
            self._broadcast("queue_update", self.get_snapshot())
            self.log(f"Vectorizing {item.filename} ({backend})...")

            def _on_chunk(chunk_data: dict[str, Any]) -> None:
                self._broadcast(
                    "stream_chunk",
                    {"item_id": item.id, "filename": item.filename, **chunk_data},
                )

            try:
                if backend == "vllm":
                    result = self.engine.generate_svg_vllm(
                        Path(item.source_path),
                        vllm_url=settings.get("vllm_url", "http://127.0.0.1:10000/v1"),
                        vllm_model=settings.get("vllm_model", "Unlimited-SVG"),
                        temperature=float(settings.get("temperature", 0.0)),
                        max_new_tokens=int(settings.get("max_new_tokens", 30000)),
                        repetition_penalty=float(settings.get("repetition_penalty", 1.0)),
                        base_size=int(settings.get("base_size", 2048)),
                        cancel_event=self._cancel_current_event,
                        on_chunk=_on_chunk,
                    )
                else:
                    result = self.engine.generate_svg_streaming(
                        Path(item.source_path),
                        temperature=float(settings.get("temperature", 0.0)),
                        max_new_tokens=int(settings.get("max_new_tokens", 30000)),
                        repetition_penalty=float(settings.get("repetition_penalty", 1.0)),
                        base_size=int(settings.get("base_size", 2048)),
                        cancel_event=self._cancel_current_event,
                        on_chunk=_on_chunk,
                    )

                svg_text = result["svg"]
                out_path = self._resolve_output_path(item, settings)
                out_path.write_text(svg_text, encoding="utf-8")

                if settings.get("save_raw_txt"):
                    out_path.with_suffix(".txt").write_text(result["raw"], encoding="utf-8")

                stats = count_svg_elements(svg_text)
                with self._lock:
                    item.status = "done"
                    item.output_svg_path = str(out_path)
                    item.elapsed_s = result["elapsed_s"]
                    item.stats = stats
                    item.svg_text = svg_text
                    self.active_item_id = None

                self.log(
                    f"Completed {item.filename} in {result['elapsed_s']}s "
                    f"({stats['paths']} paths, {stats['bytes'] // 1024} KB) -> {out_path.name}",
                    level="success",
                )
                self._broadcast(
                    "item_done",
                    {
                        "item": item.to_public_dict(include_svg=False),
                        "svg": svg_text,
                    },
                )
                self._broadcast("queue_update", self.get_snapshot())

            except InterruptedError:
                with self._lock:
                    item.status = "cancelled"
                    item.error = "Cancelled by user"
                    self.active_item_id = None
                self.log(f"Cancelled {item.filename}.", level="warn")
                self._broadcast("queue_update", self.get_snapshot())

            except Exception as exc:
                with self._lock:
                    item.status = "error"
                    item.error = str(exc)
                    self.active_item_id = None
                self.log(f"Error processing {item.filename}: {exc}", level="error")
                self._broadcast("item_error", {"item_id": item.id, "error": str(exc)})
                self._broadcast("queue_update", self.get_snapshot())

            time.sleep(0.05)
