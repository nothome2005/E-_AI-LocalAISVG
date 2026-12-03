"""Command-line interface for Unlimited-SVG Studio (for scripts, tools, and AI agents)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .config import MODEL_LOCAL_DIR, OUTPUTS_DIR, ensure_directories
from .engine import UnlimitedSVGEngine
from .gpu_monitor import get_system_stats
from .svg_utils import count_svg_elements, is_supported_image


def _collect_inputs(inputs: list[str], recursive: bool) -> list[Path]:
    files: list[Path] = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            it = p.rglob("*") if recursive else p.glob("*")
            for child in sorted(it):
                if is_supported_image(child):
                    files.append(child)
        elif is_supported_image(p):
            files.append(p)
        else:
            raise FileNotFoundError(f"Unsupported or missing image path: {raw}")
    return files


def _cmd_status(args: argparse.Namespace) -> int:
    eng = UnlimitedSVGEngine()
    payload = {
        "model": eng.get_status(),
        "telemetry": get_system_stats(),
    }
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        m = payload["model"]
        t = payload["telemetry"]
        print(f"Model downloaded : {m['downloaded']} ({m['model_dir']})")
        print(f"GPU              : {t['gpu_name']} (CUDA={t['cuda_available']}, BF16={t['bf16_supported']})")
        if t["vram_total_mb"]:
            print(f"VRAM             : {t['vram_used_mb']} / {t['vram_total_mb']} MB")
    return 0


def _cmd_download(args: argparse.Namespace) -> int:
    eng = UnlimitedSVGEngine()
    log_cb = None if args.json else (lambda msg: print(msg, file=sys.stderr))
    path = eng.download_model(log_cb=log_cb)
    if args.json:
        print(json.dumps({"ok": True, "model_dir": str(path)}, ensure_ascii=False))
    else:
        print(f"Model ready at: {path}")
    return 0


def _cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn
    from .server import app, engine

    if args.preload:
        print(f"Preloading model on {args.device}...", file=sys.stderr)
        engine.load_model(device_pref=args.device, log_cb=lambda m: print(m, file=sys.stderr))

    print(f"Unlimited-SVG API server listening on http://{args.host}:{args.port}", file=sys.stderr)
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")
    return 0


def _cmd_convert(args: argparse.Namespace) -> int:
    files = _collect_inputs(args.inputs, recursive=args.recursive)
    if not files:
        raise RuntimeError("No supported image files found.")

    if args.stdout and len(files) != 1:
        raise RuntimeError("--stdout can only be used with a single input image.")

    eng = UnlimitedSVGEngine()
    log_cb = None if (args.quiet or args.json or args.stdout) else (lambda m: print(m, file=sys.stderr))
    eng.load_model(device_pref=args.device, log_cb=log_cb)

    out_arg = Path(args.output) if args.output else None
    results: list[dict[str, Any]] = []

    for img_path in files:
        res = eng.generate_svg_streaming(
            img_path,
            temperature=args.temp,
            max_new_tokens=args.max_tokens,
            repetition_penalty=args.rep_penalty,
            base_size=args.size,
        )
        svg = res["svg"]
        stats = count_svg_elements(svg)

        if args.stdout:
            sys.stdout.write(svg)
            sys.stdout.flush()
            return 0

        if out_arg is not None:
            if len(files) == 1 and out_arg.suffix.lower() == ".svg":
                dest = out_arg
            else:
                out_arg.mkdir(parents=True, exist_ok=True)
                dest = out_arg / f"{img_path.stem}.svg"
        else:
            OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
            dest = OUTPUTS_DIR / f"{img_path.stem}.svg"

        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(svg, encoding="utf-8")

        entry = {
            "input": str(img_path.resolve()),
            "output": str(dest.resolve()),
            "elapsed_s": res["elapsed_s"],
            "stats": stats,
        }
        results.append(entry)
        if not args.json and not args.quiet:
            print(f"[OK] {img_path.name} -> {dest} ({res['elapsed_s']}s, {stats['paths']} paths)")

    if args.json:
        print(json.dumps({"ok": True, "count": len(results), "results": results}, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ulsvg",
        description="Unlimited-SVG Studio CLI — local GPU/CPU raster-to-SVG tool for humans and AI agents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # convert
    p_conv = sub.add_parser("convert", help="Convert image(s) or folder(s) to SVG.")
    p_conv.add_argument("inputs", nargs="+", help="Image file(s) or directory paths.")
    p_conv.add_argument("-o", "--output", help="Output .svg file (single) or output directory (batch).")
    p_conv.add_argument("-r", "--recursive", action="store_true", help="Recursively scan directories.")
    p_conv.add_argument("--temp", type=float, default=0.0, help="Sampling temperature (0.0=exact, 0.6=photo).")
    p_conv.add_argument("--size", type=int, default=2048, choices=[1024, 2048], help="Input canvas size.")
    p_conv.add_argument("--max-tokens", type=int, default=30000, help="Max generated tokens.")
    p_conv.add_argument("--rep-penalty", type=float, default=1.0, help="Repetition penalty.")
    p_conv.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"], help="Compute device.")
    p_conv.add_argument("--stdout", action="store_true", help="Print SVG XML directly to stdout (single image).")
    p_conv.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    p_conv.add_argument("-q", "--quiet", action="store_true", help="Suppress progress logs.")
    p_conv.set_defaults(func=_cmd_convert)

    # serve
    p_srv = sub.add_parser("serve", help="Run headless HTTP/WebSocket API server for tools & AI agents.")
    p_srv.add_argument("--host", default="127.0.0.1", help="Bind host.")
    p_srv.add_argument("--port", type=int, default=8765, help="Bind port.")
    p_srv.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"], help="Preload device.")
    p_srv.add_argument("--preload", action="store_true", help="Load model into GPU immediately on startup.")
    p_srv.set_defaults(func=_cmd_serve)

    # status
    p_st = sub.add_parser("status", help="Show local model and GPU/VRAM status.")
    p_st.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    p_st.set_defaults(func=_cmd_status)

    # download
    p_dl = sub.add_parser("download", help="Download baidu/Unlimited-SVG weights into local models/ folder.")
    p_dl.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    p_dl.set_defaults(func=_cmd_download)

    return parser


def main(argv: list[str] | None = None) -> int:
    ensure_directories()
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        if getattr(args, "json", False):
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
