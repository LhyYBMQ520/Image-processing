"""几何变换：缩放、裁剪、旋转、翻转、尺寸适配。"""
from __future__ import annotations

import math

from PIL import Image, ImageOps

from .base import resample, parse_color
from ..config import config


def _check_output_size(width: int, height: int) -> None:
    if width < 1 or height < 1:
        raise ValueError("输出尺寸必须大于 0")
    if width * height > int(config.processing["max_output_pixels"]):
        raise ValueError("输出图片像素过大，请减小宽高")


def apply_resize(im: Image.Image, params: dict) -> Image.Image:
    w = int(float(params.get("width", 0) or 0))
    h = int(float(params.get("height", 0) or 0))
    keep = bool(params.get("keep_ratio", True))
    rs = resample(params.get("resample", "LANCZOS"))
    ow, oh = im.size
    if keep:
        if w > 0 and h > 0:
            ratio = min(w / ow, h / oh)
            nw, nh = int(ow * ratio), int(oh * ratio)
        elif w > 0:
            ratio = w / ow
            nw, nh = w, int(oh * ratio)
        elif h > 0:
            ratio = h / oh
            nw, nh = int(ow * ratio), h
        else:
            return im
    else:
        nw = w if w > 0 else ow
        nh = h if h > 0 else oh
    nw, nh = max(1, nw), max(1, nh)
    _check_output_size(nw, nh)
    return im.resize((nw, nh), rs)


def apply_thumbnail(im: Image.Image, params: dict) -> Image.Image:
    size = int(float(params.get("max_size", 512)))
    out = im.copy()
    out.thumbnail((size, size), resample(params.get("resample", "LANCZOS")))
    return out


def apply_crop(im: Image.Image, params: dict) -> Image.Image:
    x = int(float(params.get("x", 0)))
    y = int(float(params.get("y", 0)))
    w = int(float(params.get("width", im.width)))
    h = int(float(params.get("height", im.height)))
    box = (max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h))
    if box[2] <= box[0] or box[3] <= box[1]:
        raise ValueError("裁剪区域无效，请检查坐标与宽高")
    return im.crop(box)


def apply_rotate(im: Image.Image, params: dict) -> Image.Image:
    angle = float(params.get("angle", 0))
    expand = bool(params.get("expand", True))
    if expand:
        radians = math.radians(angle % 360)
        width = math.ceil(abs(im.width * math.cos(radians)) + abs(im.height * math.sin(radians)))
        height = math.ceil(abs(im.width * math.sin(radians)) + abs(im.height * math.cos(radians)))
        _check_output_size(width, height)
    fillcolor = params.get("fillcolor", "")
    fill = parse_color(fillcolor) if fillcolor else None
    if fill is None:
        im = im.convert("RGBA")
    else:
        if im.mode not in ("RGB", "RGBA", "L", "LA"):
            im = im.convert("RGBA" if fill is None else "RGB")
    return im.rotate(
        angle, resample=Image.Resampling.BICUBIC, expand=expand, fillcolor=fill
    )


def apply_flip(im: Image.Image, params: dict) -> Image.Image:
    mode = params.get("mode", "horizontal")
    if mode == "horizontal":
        return ImageOps.mirror(im)
    if mode == "vertical":
        return ImageOps.flip(im)
    return im.transpose(Image.Transpose.ROTATE_180)


def apply_fit(im: Image.Image, params: dict) -> Image.Image:
    mode = params.get("mode", "cover")
    w = int(float(params.get("width", 300)))
    h = int(float(params.get("height", 300)))
    _check_output_size(w, h)
    method = resample(params.get("method", "LANCZOS"))
    bg = params.get("background", "#000000")
    if mode == "contain":
        return ImageOps.contain(im, (w, h), method)
    if mode == "cover":
        return ImageOps.cover(im, (w, h), method)
    if mode == "fit":
        return ImageOps.fit(im, (w, h), method)
    return ImageOps.pad(im, (w, h), method, color=bg)
