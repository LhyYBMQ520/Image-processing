"""图像增强：亮度 / 对比度 / 饱和度 / 锐度。"""
from __future__ import annotations

from PIL import Image, ImageEnhance

CLASSES = {
    "brightness": ImageEnhance.Brightness,
    "contrast": ImageEnhance.Contrast,
    "color": ImageEnhance.Color,
    "sharpness": ImageEnhance.Sharpness,
}


def apply_enhance(im: Image.Image, params: dict) -> Image.Image:
    mode = params.get("mode", "brightness")
    factor = float(params.get("factor", 1.0))
    cls = CLASSES.get(mode, ImageEnhance.Brightness)
    return cls(im).enhance(factor)
