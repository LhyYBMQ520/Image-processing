"""合成与混合（需要两张输入图）。"""
from __future__ import annotations

from PIL import Image, ImageChops

from .base import to_rgb, ensure_same_size

CHOPS = {
    "add": ImageChops.add,
    "subtract": ImageChops.subtract,
    "multiply": ImageChops.multiply,
    "screen": ImageChops.screen,
    "overlay": ImageChops.overlay,
    "hard_light": ImageChops.hard_light,
    "soft_light": ImageChops.soft_light,
    "lighten": ImageChops.lighter,
    "darken": ImageChops.darker,
}


def apply_blend(im1: Image.Image, im2: Image.Image, params: dict) -> Image.Image:
    alpha = float(params.get("alpha", 0.5))
    a = to_rgb(im1)
    b = ensure_same_size(a, to_rgb(im2))
    return Image.blend(a, b, alpha)


def apply_difference(im1: Image.Image, im2: Image.Image, params: dict) -> Image.Image:
    a = to_rgb(im1)
    b = ensure_same_size(a, to_rgb(im2))
    return ImageChops.difference(a, b)


def apply_blend_mode(im1: Image.Image, im2: Image.Image, params: dict) -> Image.Image:
    mode = params.get("mode", "screen")
    a = to_rgb(im1)
    b = ensure_same_size(a, to_rgb(im2))
    return CHOPS.get(mode, ImageChops.screen)(a, b)
