"""绘制与水印：文字水印、图片水印、边框。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageOps

from .base import parse_color
from ..config import config

# 九宫格位置 -> 归一化坐标 (x, y)
POS = {
    "tl": (0.0, 0.0), "tc": (0.5, 0.0), "tr": (1.0, 0.0),
    "cl": (0.0, 0.5), "cc": (0.5, 0.5), "cr": (1.0, 0.5),
    "bl": (0.0, 1.0), "bc": (0.5, 1.0), "br": (1.0, 1.0),
}

_FONT_CANDIDATES = {
    "default": None,
    "微软雅黑": ["msyh.ttc", "msyhbd.ttc"],
    "黑体": ["simhei.ttf"],
    "宋体": ["simsun.ttc", "simsun.ttf"],
    "楷体": ["simkai.ttf"],
    "Arial": ["arial.ttf"],
    "Times New Roman": ["times.ttf"],
    "Consolas": ["consola.ttf"],
}

_FONT_DIRS = [
    Path("C:/Windows/Fonts"),
    Path("/usr/share/fonts"),
    Path("/System/Library/Fonts"),
]


def _find_font(name: str):
    if name == "default":
        return None
    for cand in _FONT_CANDIDATES.get(name, []):
        for d in _FONT_DIRS:
            p = d / cand
            if p.exists():
                return str(p)
    return None


def list_fonts() -> list[str]:
    """返回当前系统可用的字体名（供下拉框）。"""
    return list(_FONT_CANDIDATES.keys())


def _get_font(name: str, size: int):
    path = _find_font(name)
    try:
        if path:
            return ImageFont.truetype(path, size)
        return ImageFont.load_default(size=size)
    except Exception:  # noqa: BLE001
        return ImageFont.load_default(size=size)


def _make_text_tile(text: str, font, fill, rotation: int):
    tmp = ImageDraw.Draw(Image.new("RGBA", (8, 8), (0, 0, 0, 0)))
    bbox = tmp.textbbox((0, 0), text, font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    tile = Image.new("RGBA", (max(w, 1) + 12, max(h, 1) + 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.text((-bbox[0] + 6, -bbox[1] + 6), text, font=font, fill=fill)
    if rotation:
        tile = tile.rotate(rotation, expand=True, resample=Image.Resampling.BICUBIC)
    return tile


def _positions(base_w, base_h, tw, th, margin, tiled, frac):
    if not tiled:
        x = margin + (base_w - 2 * margin - tw) * frac[0]
        y = margin + (base_h - 2 * margin - th) * frac[1]
        return [(int(x), int(y))]
    pts = []
    stepx = max(tw + margin, 1)
    stepy = max(th + margin, 1)
    y = margin
    while y < base_h - margin:
        x = margin
        while x < base_w - margin:
            pts.append((x, y))
            x += stepx
        y += stepy
    return pts


def apply_text_watermark(im: Image.Image, params: dict) -> Image.Image:
    text = params.get("text", "") or ""
    if not text:
        return im
    font_size = int(float(params.get("font_size", 48)))
    font_name = params.get("font", "default")
    color = params.get("color", "#ffffff")
    opacity = int(float(params.get("opacity", 100))) / 100
    pos = params.get("position", "br")
    margin = int(float(params.get("margin", 20)))
    rotation = int(float(params.get("rotation", 0)))
    tiled = bool(params.get("tiled", False))

    font = _get_font(font_name, font_size)
    rgb = parse_color(color, (255, 255, 255))
    fill = (*rgb, int(255 * opacity))

    base = im.convert("RGBA")
    tile = _make_text_tile(text, font, fill, rotation)
    tw, th = tile.size
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    frac = POS.get(pos, POS["br"])
    for (x, y) in _positions(base.width, base.height, tw, th, margin, tiled, frac):
        overlay.alpha_composite(tile, (x, y))

    result = Image.alpha_composite(base, overlay)
    if im.mode == "RGBA":
        return result
    if im.mode == "P":
        return result.convert("RGB")
    return result.convert(im.mode)


def apply_image_watermark(im1: Image.Image, im2: Image.Image, params: dict) -> Image.Image:
    opacity = int(float(params.get("opacity", 100))) / 100
    scale = int(float(params.get("scale", 30)))  # 相对原图宽度的百分比
    pos = params.get("position", "br")
    margin = int(float(params.get("margin", 20)))
    tiled = bool(params.get("tiled", False))

    wm = im2.convert("RGBA")
    target_w = max(1, int(im1.width * scale / 100))
    ratio = target_w / max(1, wm.width)
    wm = wm.resize((target_w, max(1, int(wm.height * ratio))), Image.Resampling.LANCZOS)

    if opacity < 1.0:
        alpha = wm.getchannel("A").point(lambda a: int(a * opacity))
        wm.putalpha(alpha)

    base = im1.convert("RGBA")
    frac = POS.get(pos, POS["br"])
    for (x, y) in _positions(base.width, base.height, wm.width, wm.height, margin, tiled, frac):
        base.alpha_composite(wm, (x, y))

    if im1.mode == "RGBA":
        return base
    if im1.mode == "P":
        return base.convert("RGB")
    return base.convert(im1.mode)


def apply_border(im: Image.Image, params: dict) -> Image.Image:
    width = int(float(params.get("width", 10)))
    color = params.get("color", "#000000")
    radius = int(float(params.get("radius", 0)))
    if width <= 0:
        return im
    output_width, output_height = im.width + width * 2, im.height + width * 2
    if output_width * output_height > int(config.processing["max_output_pixels"]):
        raise ValueError("输出图片像素过大，请减小边框宽度")
    rgb = parse_color(color, (0, 0, 0))
    rgba = im.convert("RGBA")
    if radius > 0:
        pad = width
        canvas = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)
        d.rounded_rectangle([0, 0, canvas.width - 1, canvas.height - 1], radius=radius, fill=rgb)
        canvas.paste(rgba, (pad, pad))
        return canvas
    return ImageOps.expand(rgba, border=width, fill=rgb)
