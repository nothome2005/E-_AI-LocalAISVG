"""Desktop entry point for Unlimited-SVG Studio (FastAPI + Edge WebView2)."""

from __future__ import annotations

import argparse
import os
import socket
import sys
import threading
import time
import urllib.request

# Ensure config is imported first so HF_HOME / TORCH_HOME stay local
from .config import ensure_directories
from .server import app, queue_manager, set_webview_window


def _find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _start_server(port: int) -> None:
    import uvicorn

    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    server.run()


def _wait_for_server(port: int, timeout: float = 15.0) -> None:
    deadline = time.monotonic() + timeout
    url = f"http://127.0.0.1:{port}/api/status"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.1)


def _attach_native_drop(window: object) -> None:
    """Hook pywebview DOM drop events to capture real OS paths (files & folders)."""
    try:
        from webview.dom import DOMEventHandler

        def _on_drop(e: dict) -> None:
            files = e.get("dataTransfer", {}).get("files", [])
            paths = []
            for f in files:
                full = f.get("pywebviewFullPath")
                if full:
                    paths.append(full)
            if paths:
                queue_manager.add_paths(paths)

        def _on_loaded() -> None:
            try:
                window.dom.document.events.drop += DOMEventHandler(_on_drop, False, False)
            except Exception:
                pass

        window.events.loaded += _on_loaded
    except Exception:
        pass


def main() -> None:
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    ensure_directories()

    parser = argparse.ArgumentParser(description="Unlimited-SVG Studio")
    parser.add_argument("--browser", action="store_true", help="Open in default web browser instead of WebView2")
    parser.add_argument("--port", type=int, default=0, help="Port to bind local server")
    args, _ = parser.parse_known_args()

    port = args.port or _find_free_port()
    srv_thread = threading.Thread(target=_start_server, args=(port,), daemon=True)
    srv_thread.start()
    _wait_for_server(port)

    url = f"http://127.0.0.1:{port}"

    if args.browser:
        import webbrowser

        print(f"Unlimited-SVG Studio running at {url}")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            return

    import webview

    window = webview.create_window(
        "Unlimited-SVG Studio — Local AI Vectorizer",
        url,
        width=1440,
        height=920,
        min_size=(1060, 680),
        background_color="#0b0e14",
    )
    set_webview_window(window)
    _attach_native_drop(window)
    webview.start(debug=bool(os.environ.get("ULSVG_DEBUG")))


if __name__ == "__main__":
    main()
