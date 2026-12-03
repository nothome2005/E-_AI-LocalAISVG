"""Image preprocessing and SVG extraction / live-preview sanitization."""

from __future__ import annotations

import re
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageOps


SUPPORTED_IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tiff",
    ".tif",
    ".gif",
}


def is_supported_image(path: Path) -> bool:
    """Return True if path has a supported raster image extension."""
    return path.is_file() and path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def flatten_alpha(image: Image.Image) -> Image.Image:
    """Composite transparent pixels onto white so they do not turn black."""
    if image.mode not in ("RGBA", "LA", "PA") and "transparency" not in image.info:
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    white = Image.new("RGB", rgba.size, (255, 255, 255))
    white.paste(rgba, mask=rgba.getchannel("A"))
    return white


def compute_content_box(orig_w: int, orig_h: int, target_size: int) -> tuple[int, int, int, int]:
    """Compute (x, y, w, h) of the image inside ImageOps.pad(target_size, target_size)."""
    if orig_w <= 0 or orig_h <= 0:
        return (0, 0, target_size, target_size)
    scale = target_size / max(orig_w, orig_h)
    new_w = max(1, round(orig_w * scale))
    new_h = max(1, round(orig_h * scale))
    pad_x = (target_size - new_w) // 2
    pad_y = (target_size - new_h) // 2
    return (pad_x, pad_y, new_w, new_h)


def apply_content_viewbox(svg_text: str, box: tuple[int, int, int, int]) -> str:
    """Update <svg> width/height/viewBox to match the actual image content box."""
    x, y, w, h = box

    def _repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        tag = re.sub(r'\s+width="[^"]*"', "", tag)
        tag = re.sub(r'\s+height="[^"]*"', "", tag)
        tag = re.sub(r'\s+viewBox="[^"]*"', "", tag)
        return tag[:-1] + f' width="{w}" height="{h}" viewBox="{x} {y} {w} {h}">'

    return re.sub(r"<svg\b[^>]*>", _repl, svg_text, count=1)


def prepare_input_image(
    source_path: Path,
    dest_path: Path,
    target_size: int = 2048,
    pad_color: tuple[int, int, int] = (127, 127, 127),
) -> tuple[int, int]:
    """Resize with aspect ratio preserved and pad to square canvas for Unlimited-SVG."""
    with Image.open(source_path) as raw_img:
        orig_w, orig_h = raw_img.size
        oriented = ImageOps.exif_transpose(raw_img)
        flattened = flatten_alpha(oriented)
        padded = ImageOps.pad(
            flattened,
            (target_size, target_size),
            method=Image.Resampling.BICUBIC,
            color=pad_color,
        )
        padded.save(dest_path, format="PNG")
    return orig_w, orig_h


def build_live_preview_svg(partial_text: str) -> str | None:
    """Convert an in-progress streamed SVG text into a renderable SVG snippet.

    Strips any incomplete trailing tag (e.g. `<path d="M10 20`) and closes
    open container tags (`<g>`, `<defs>`, `<svg>`) so the browser renders
    strokes in real time as tokens stream in.
    """
    start = partial_text.find("<svg")
    if start == -1:
        return None

    snippet = partial_text[start:]

    # If the full </svg> is already present, return the exact block.
    end_idx = snippet.find("</svg>")
    if end_idx != -1:
        return snippet[: end_idx + len("</svg>")]

    # Trim any incomplete trailing tag starting with `<` that hasn't closed with `>`
    last_open = snippet.rfind("<")
    last_close = snippet.rfind(">")
    if last_open > last_close:
        snippet = snippet[:last_open]

    if "<svg" not in snippet or ">" not in snippet:
        return None

    # Balance open container tags so HTML/SVG parser renders everything drawn so far
    open_groups = len(re.findall(r"<g\b[^>]*?(?<!/)>", snippet))
    close_groups = len(re.findall(r"</g\s*>", snippet))
    if "<defs" in snippet and "</defs>" not in snippet:
        # Avoid broken half-defined gradients/filters by stripping unclosed <defs>
        defs_idx = snippet.rfind("<defs")
        if ">" in snippet[defs_idx:]:
            snippet += "</defs>"
        else:
            snippet = snippet[:defs_idx]

    missing_g = max(0, open_groups - close_groups)
    return snippet + ("</g>" * missing_g) + "</svg>"


def extract_valid_svg(raw_text: str) -> str:
    """Extract and XML-validate the `<svg>...</svg>` block from model output."""
    match = re.search(r"<svg\b.*?</svg>", raw_text, re.DOTALL)
    if match is None:
        # Attempt recovery if model hit max_tokens right before </svg>
        repaired = build_live_preview_svg(raw_text)
        if repaired is None:
            raise ValueError("Model output did not contain a valid <svg> block.")
        ElementTree.fromstring(repaired)
        return repaired

    svg = match.group()
    ElementTree.fromstring(svg)
    return svg


def count_svg_elements(svg_text: str) -> dict[str, int]:
    """Return basic element statistics for an SVG string."""
    return {
        "paths": len(re.findall(r"<path\b", svg_text)),
        "shapes": len(re.findall(r"<(rect|circle|ellipse|polygon|polyline|line)\b", svg_text)),
        "texts": len(re.findall(r"<text\b", svg_text)),
        "groups": len(re.findall(r"<g\b", svg_text)),
        "bytes": len(svg_text.encode("utf-8")),
    }
