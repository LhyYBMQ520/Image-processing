"""格式转换。"""
from __future__ import annotations

from PIL import Image, ImageOps

from .base import to_rgb, out, working_image
from ..config import config

# 目标格式 -> 需要的模式与扩展名
SAVE_FORMATS = {
    "JPEG": {"ext": "jpg", "mode": "RGB"},
    "PNG": {"ext": "png", "mode": None},
    "WebP": {"ext": "webp", "mode": None},
    "GIF": {"ext": "gif", "mode": None},
    "BMP": {"ext": "bmp", "mode": None},
    "TIFF": {"ext": "tiff", "mode": None},
    "ICO": {"ext": "ico", "mode": None},
    "AVIF": {"ext": "avif", "mode": None},
    "PDF": {"ext": "pdf", "mode": "RGB"},
}


def _animation(im, fmt, kwargs):
    first = int(bool(im.info.get("default_image")))
    if im.width * im.height * (im.n_frames - first) > int(config.processing["max_output_pixels"]):
        raise ValueError("动图总像素过大，请先缩小图片或减少帧数")
    frames, durations = [], []
    loop = im.info.get("loop")
    for index in range(first, im.n_frames):
        im.seek(index)
        im.load()
        durations.append(im.info.get("duration", 100))
        frame = ImageOps.exif_transpose(im).convert("RGBA")
        frame.info.clear()
        frames.append(frame)
    kwargs.update(save_all=True, append_images=frames[1:])
    if fmt != "TIFF":
        kwargs["duration"] = durations
        if loop is not None:
            kwargs["loop"] = loop
        elif fmt in ("PNG", "WebP"):
            kwargs["loop"] = 1
    if fmt == "GIF":
        kwargs["disposal"] = 2
    return out(frames[0], ext=SAVE_FORMATS[fmt]["ext"], **kwargs)


def apply(im: Image.Image, params: dict):
    fmt = params.get("format", "PNG")
    quality = int(float(params.get("quality", 85)))
    optimize = bool(params.get("optimize", False))
    compress_level = int(float(params.get("compress_level", 6)))
    background = params.get("background", "#ffffff")

    meta = SAVE_FORMATS.get(fmt, SAVE_FORMATS["PNG"])

    save_kwargs = {"format": fmt}
    if fmt in ("JPEG", "WebP"):
        save_kwargs["quality"] = quality
    if fmt == "JPEG":
        save_kwargs["optimize"] = optimize
    if fmt == "PNG":
        save_kwargs["compress_level"] = compress_level
    if fmt == "PDF":
        save_kwargs["resolution"] = 100

    if getattr(im, "n_frames", 1) > 1 and fmt in ("GIF", "WebP", "PNG", "AVIF", "TIFF"):
        return _animation(im, fmt, save_kwargs)

    if im.mode in ("RGB", "L") and "transparency" in im.info:
        im = working_image(im)
    if meta["mode"] == "RGB":
        im = to_rgb(im, background=background)
    elif fmt == "ICO":
        im = im.convert("RGBA")
        im.thumbnail((256, 256), Image.Resampling.LANCZOS)
        # Pillow's implicit size list starts at 16 and can produce an empty ICO.
        save_kwargs["sizes"] = [im.size] + [
            (n, n) for n in (16, 24, 32, 48, 64, 128) if n < min(im.size)
        ]
    elif fmt == "GIF":
        im = im.convert("RGBA")
    elif fmt == "BMP":
        im = to_rgb(im, background=background)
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
