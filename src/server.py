"""FastAPI + WebSocket backend for Unlimited-SVG Studio."""

from __future__ import annotations

import asyncio
import json
import os
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .config import UI_DIR, UPLOADS_DIR, ensure_directories
from .engine import UnlimitedSVGEngine
from .gpu_monitor import get_system_stats
from .queue_manager import QueueManager
from .settings_store import load_settings, save_settings
from .svg_utils import count_svg_elements, is_supported_image


ensure_directories()

app = FastAPI(title="Unlimited-SVG Studio", version="1.0.0")
engine = UnlimitedSVGEngine()

_ws_clients: set[WebSocket] = set()
_event_loop: asyncio.AbstractEventLoop | None = None
_webview_window: Any = None  # Set by main.py when running in desktop mode


def set_webview_window(window: Any) -> None:
    global _webview_window
    _webview_window = window


def broadcast_sync(event_type: str, data: dict[str, Any]) -> None:
    """Thread-safe broadcast of JSON events to all connected WebSocket clients."""
    if _event_loop is None or not _ws_clients:
        return
    payload = json.dumps({"type": event_type, "data": data}, ensure_ascii=False)

    async def _send_all() -> None:
        dead: list[WebSocket] = []
        for ws in list(_ws_clients):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            _ws_clients.discard(ws)

    asyncio.run_coroutine_threadsafe(_send_all(), _event_loop)


queue_manager = QueueManager(engine=engine, broadcaster=broadcast_sync)


@app.on_event("startup")
async def _on_startup() -> None:
    global _event_loop
    _event_loop = asyncio.get_running_loop()
    asyncio.create_task(_telemetry_loop())

    settings = load_settings()
    if (
        settings.get("backend", "transformers") == "transformers"
        and settings.get("auto_load_model", True)
        and engine.is_model_downloaded()
        and engine.status == "unloaded"
    ):
        def _bg_preload() -> None:
            try:
                broadcast_sync("model_status", {**engine.get_status(), "status": "loading"})
                engine.load_model(device_pref=settings.get("device", "auto"), log_cb=queue_manager.log)
            except Exception:
                pass
            broadcast_sync("model_status", engine.get_status())

        threading.Thread(target=_bg_preload, daemon=True).start()


async def _telemetry_loop() -> None:
    """Push GPU/VRAM/CPU metrics to UI every 1.5s."""
    while True:
        try:
            if _ws_clients:
                stats = await asyncio.to_thread(get_system_stats)
                broadcast_sync("telemetry", stats)
        except Exception:
            pass
        await asyncio.sleep(1.5)


class PathsPayload(BaseModel):
    paths: list[str]
    auto_start: bool | None = None


class MovePayload(BaseModel):
    direction: int


class VectorizePathPayload(BaseModel):
    path: str
    temperature: float = 0.0
    max_new_tokens: int = 30000
    repetition_penalty: float = 1.0
    base_size: int = 2048


@app.get("/", response_class=HTMLResponse)
async def index() -> HTMLResponse:
    index_file = UI_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="UI index.html not found")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


if UI_DIR.exists():
    app.mount("/ui", StaticFiles(directory=str(UI_DIR)), name="ui")


@app.get("/api/status")
async def api_status() -> dict[str, Any]:
    return {
        "model": engine.get_status(),
        "queue": queue_manager.get_snapshot(),
        "settings": load_settings(),
        "telemetry": await asyncio.to_thread(get_system_stats),
        "logs": queue_manager.logs[-100:],
    }


@app.post("/api/settings")
async def api_update_settings(updates: dict[str, Any]) -> dict[str, Any]:
    updated = save_settings(updates)
    broadcast_sync("settings_update", updated)
    return updated


@app.on_event("shutdown")
async def _on_shutdown() -> None:
    engine.stop_vllm_wsl()


@app.get("/api/vllm/check")
async def api_vllm_check(url: str | None = None) -> dict[str, Any]:
    target = url or load_settings().get("vllm_url", "http://127.0.0.1:10000/v1")
    return await asyncio.to_thread(engine.check_vllm_server, target)


@app.post("/api/vllm/start")
async def api_vllm_start(port: int = 10000) -> dict[str, Any]:
    res = engine.start_vllm_wsl(port=port, log_cb=queue_manager.log)
    broadcast_sync("model_status", engine.get_status())
    return res


@app.post("/api/vllm/stop")
async def api_vllm_stop() -> dict[str, Any]:
    return engine.stop_vllm_wsl(log_cb=queue_manager.log)


@app.post("/api/model/load")
async def api_model_load() -> dict[str, Any]:
    if engine.status in ("loading", "downloading"):
        return engine.get_status()
    settings = load_settings()

    def _bg() -> None:
        try:
            broadcast_sync("model_status", {**engine.get_status(), "status": "loading"})
            engine.load_model(device_pref=settings.get("device", "auto"), log_cb=queue_manager.log)
        except Exception:
            pass
        broadcast_sync("model_status", engine.get_status())

    threading.Thread(target=_bg, daemon=True).start()
    return {"ok": True, "model": engine.get_status()}


@app.post("/api/model/unload")
async def api_model_unload() -> dict[str, Any]:
    engine.unload_model(log_cb=queue_manager.log)
    status = engine.get_status()
    broadcast_sync("model_status", status)
    return {"ok": True, "model": status}


@app.post("/api/queue/add-paths")
async def api_queue_add_paths(payload: PathsPayload) -> dict[str, Any]:
    added = queue_manager.add_paths(payload.paths, auto_start=payload.auto_start)
    return {"added": added, "count": len(added)}


@app.post("/api/queue/upload")
async def api_queue_upload(files: list[UploadFile] = File(...)) -> dict[str, Any]:
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    saved_paths: list[str] = []
    for f in files:
        if not f.filename:
            continue
        safe_name = f"{uuid.uuid4().hex[:6]}_{Path(f.filename).name}"
        dest = UPLOADS_DIR / safe_name
        content = await f.read()
        dest.write_bytes(content)
        saved_paths.append(str(dest))
    added = queue_manager.add_paths(saved_paths)
    return {"added": added, "count": len(added)}


@app.post("/api/queue/start")
async def api_queue_start() -> dict[str, Any]:
    queue_manager.start()
    return {"ok": True}


@app.post("/api/queue/pause")
async def api_queue_pause() -> dict[str, Any]:
    queue_manager.pause()
    return {"ok": True}


@app.post("/api/queue/cancel")
async def api_queue_cancel() -> dict[str, Any]:
    queue_manager.cancel_current()
    return {"ok": True}


@app.post("/api/queue/clear-completed")
async def api_queue_clear_completed() -> dict[str, Any]:
    queue_manager.clear_completed()
    return {"ok": True}


@app.post("/api/queue/clear-all")
async def api_queue_clear_all() -> dict[str, Any]:
    queue_manager.clear_all()
    return {"ok": True}


@app.delete("/api/queue/{item_id}")
async def api_queue_delete(item_id: str) -> dict[str, Any]:
    ok = queue_manager.remove_item(item_id)
    return {"ok": ok}


@app.post("/api/queue/{item_id}/retry")
async def api_queue_retry(item_id: str) -> dict[str, Any]:
    ok = queue_manager.retry_item(item_id)
    return {"ok": ok}


@app.post("/api/queue/{item_id}/move")
async def api_queue_move(item_id: str, payload: MovePayload) -> dict[str, Any]:
    ok = queue_manager.move_item(item_id, payload.direction)
    return {"ok": ok}


@app.get("/api/item/{item_id}/input")
async def api_item_input(item_id: str) -> FileResponse:
    item = queue_manager.get_item(item_id)
    if not item or not Path(item.source_path).exists():
        raise HTTPException(status_code=404, detail="Input image not found")
    return FileResponse(item.source_path)


@app.get("/api/item/{item_id}/svg")
async def api_item_svg(item_id: str) -> Response:
    item = queue_manager.get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    if item.svg_text:
        return Response(content=item.svg_text, media_type="image/svg+xml")
    if item.output_svg_path and Path(item.output_svg_path).exists():
        return Response(
            content=Path(item.output_svg_path).read_text(encoding="utf-8"),
            media_type="image/svg+xml",
        )
    raise HTTPException(status_code=404, detail="SVG not ready")


@app.post("/api/dialog/pick-files")
async def api_pick_files() -> dict[str, Any]:
    if _webview_window is None:
        return {"paths": [], "unsupported": True}
    import webview

    result = _webview_window.create_file_dialog(
        webview.FileDialog.OPEN if hasattr(webview, "FileDialog") else webview.OPEN_DIALOG,
        allow_multiple=True,
        file_types=("Images (*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.tiff;*.gif)", "All files (*.*)"),
    )
    paths = list(result) if result else []
    if paths:
        queue_manager.add_paths(paths)
    return {"paths": paths}


@app.post("/api/dialog/pick-folder")
async def api_pick_folder() -> dict[str, Any]:
    if _webview_window is None:
        return {"paths": [], "unsupported": True}
    import webview

    result = _webview_window.create_file_dialog(
        webview.FileDialog.FOLDER if hasattr(webview, "FileDialog") else webview.FOLDER_DIALOG,
        allow_multiple=False,
    )
    paths = list(result) if result else []
    if paths:
        queue_manager.add_paths(paths)
    return {"paths": paths}


@app.post("/api/dialog/pick-output-folder")
async def api_pick_output_folder() -> dict[str, Any]:
    if _webview_window is None:
        return {"path": None, "unsupported": True}
    import webview

    result = _webview_window.create_file_dialog(
        webview.FileDialog.FOLDER if hasattr(webview, "FileDialog") else webview.FOLDER_DIALOG,
        allow_multiple=False,
    )
    if result and len(result) > 0:
        updated = save_settings({"output_dir": str(result[0])})
        broadcast_sync("settings_update", updated)
        return {"path": str(result[0])}
    return {"path": None}


@app.post("/api/open-output-folder")
async def api_open_output_folder() -> dict[str, Any]:
    settings = load_settings()
    folder = Path(settings.get("output_dir", "outputs"))
    folder.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        os.startfile(str(folder))  # type: ignore[attr-defined]
    return {"ok": True, "path": str(folder)}


@app.post("/api/v1/vectorize")
async def api_v1_vectorize(
    payload: VectorizePathPayload | None = None,
    file: UploadFile | None = File(default=None),
    raw: bool = False,
    temperature: float = 0.0,
    base_size: int = 2048,
    max_new_tokens: int = 30000,
) -> Any:
    """Synchronous raster-to-SVG endpoint for external tools and AI agents."""
    temp_file: Path | None = None
    try:
        if file is not None:
            UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
            temp_file = UPLOADS_DIR / f"api_{uuid.uuid4().hex[:8]}_{Path(file.filename or 'input.png').name}"
            temp_file.write_bytes(await file.read())
            src_path = temp_file
            t_val, b_size, m_tok, rep_p = temperature, base_size, max_new_tokens, 1.0
        elif payload is not None:
            src_path = Path(payload.path)
            if not is_supported_image(src_path):
                raise HTTPException(status_code=400, detail=f"Unsupported or missing image: {payload.path}")
            t_val = payload.temperature
            b_size = payload.base_size
            m_tok = payload.max_new_tokens
            rep_p = payload.repetition_penalty
        else:
            raise HTTPException(status_code=400, detail="Provide either JSON {path} or multipart 'file'.")

        settings = load_settings()
        if settings.get("backend", "transformers") == "vllm":
            result = await asyncio.to_thread(
                engine.generate_svg_vllm,
                src_path,
                vllm_url=settings.get("vllm_url", "http://127.0.0.1:10000/v1"),
                vllm_model=settings.get("vllm_model", "Unlimited-SVG"),
                temperature=t_val,
                max_new_tokens=m_tok,
                repetition_penalty=rep_p,
                base_size=b_size,
            )
        else:
            if engine.status != "ready":
                await asyncio.to_thread(engine.load_model, settings.get("device", "auto"), queue_manager.log)

            result = await asyncio.to_thread(
                engine.generate_svg_streaming,
                src_path,
                temperature=t_val,
                max_new_tokens=m_tok,
                repetition_penalty=rep_p,
                base_size=b_size,
            )
        svg = result["svg"]
        if raw:
            return Response(content=svg, media_type="image/svg+xml")
        return {
            "ok": True,
            "svg": svg,
            "elapsed_s": result["elapsed_s"],
            "stats": count_svg_elements(svg),
        }
    finally:
        if temp_file and temp_file.exists():
            temp_file.unlink(missing_ok=True)


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    await ws.accept()
    _ws_clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        _ws_clients.discard(ws)
    except Exception:
        _ws_clients.discard(ws)
