"""格式转换。"""
from __future__ import annotations

from PIL import Image

from .base import to_rgb, out
from ..config import config

# 目标格式 -> 需要的模式与扩展名
SAVE_FORMATS = {
    "JPEG": {"ext": "jpg", "mode": "RGB"},
    "PNG": {"ext": "png", "mode": None},
    "WebP": {"ext": "webp", "mode": None},
    "GIF": {"ext": "gif", "mode": "P"},
    "BMP": {"ext": "bmp", "mode": None},
    "TIFF": {"ext": "tiff", "mode": None},
    "ICO": {"ext": "ico", "mode": None},
    "AVIF": {"ext": "avif", "mode": None},
    "PDF": {"ext": "pdf", "mode": "RGB"},
}


def apply(im: Image.Image, params: dict):
    fmt = params.get("format", "PNG")
    quality = int(float(params.get("quality", 85)))
    optimize = bool(params.get("optimize", False))
    compress_level = int(float(params.get("compress_level", 6)))
    background = params.get("background", "#ffffff")

    meta = SAVE_FORMATS.get(fmt, SAVE_FORMATS["PNG"])

    if meta["mode"] == "RGB":
        im = to_rgb(im, background=background)
    elif meta["mode"] == "P":
        im = to_rgb(im, background=background).quantize(
            colors=256, method=Image.Quantize.MEDIANCUT
        )

    save_kwargs = {"format": fmt}
    if fmt in ("JPEG", "WebP"):
        save_kwargs["quality"] = quality
    if fmt == "JPEG":
        save_kwargs["optimize"] = optimize
    if fmt == "PNG":
        save_kwargs["compress_level"] = compress_level
    if fmt == "PDF":
        save_kwargs["resolution"] = 100

    return out(im, ext=meta["ext"], **save_kwargs)


def apply_gif_frames(im: Image.Image, params: dict):
    """提取动图所有帧并拼接成一张预览图。"""
    n = getattr(im, "n_frames", 1)
    if n <= 1:
        return im.convert("RGB")
    cols = int(float(params.get("columns", 4)))
    frames = []
    for i in range(n):
        im.seek(i)
        frames.append(im.convert("RGB"))
    # 拼接
    fw, fh = frames[0].size
    cols = min(cols, len(frames))
    rows = (len(frames) + cols - 1) // cols
    gap = 4
    sheet_width = cols * fw + (cols + 1) * gap
    sheet_height = rows * fh + (rows + 1) * gap
    if sheet_width * sheet_height > int(config.processing["max_output_pixels"]):
        raise ValueError("动图帧拼接结果过大，请减少列数或使用更小的图片")
    sheet = Image.new(
        "RGB",
        (sheet_width, sheet_height),
        (255, 255, 255),
    )
    for idx, f in enumerate(frames):
        x = gap + (idx % cols) * (fw + gap)
        y = gap + (idx // cols) * (fh + gap)
        sheet.paste(f, (x, y))
    return sheet
