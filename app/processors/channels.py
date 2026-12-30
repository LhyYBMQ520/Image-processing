"""通道与像素：提取单通道、通道分离拼接。"""
from __future__ import annotations

from PIL import Image

from ..config import config
from .base import working_image


def apply_extract(im: Image.Image, params: dict) -> Image.Image:
    im = working_image(im)
    ch = params.get("channel", "R")
    bands = im.getbands()
    if ch == "A":
        if "A" in bands:
            return im.getchannel("A")
        return Image.new("L", im.size, 255)
    if ch == "L" or ch == "luminance":
        return im.convert("L")
    if ch in bands:
        return im.getchannel(ch)
    return im.convert("L")


def apply_split(im: Image.Image, params: dict) -> Image.Image:
    """把各通道并排拼成一张对比图。"""
    channels = im.split()
    names = list(im.getbands())
    gap = 4
    parts = []
    for ch in channels:
        parts.append(ch.convert("RGB"))
    w = sum(p.width for p in parts) + gap * (len(parts) + 1)
    h = max(p.height for p in parts) + gap * 2
    if w * h > int(config.processing["max_output_pixels"]):
        raise ValueError("通道分离拼接结果过大，请使用更小的图片")
    sheet = Image.new("RGB", (w, h), (255, 255, 255))
    x = gap
    for p in parts:
        sheet.paste(p, (x, gap))
        x += p.width + gap
    return sheet
