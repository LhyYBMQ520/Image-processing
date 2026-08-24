"""调色调整：自动对比度、反色、灰度、均衡化、海报化、反相、着色、减色、伽马。"""
from __future__ import annotations

from PIL import Image, ImageOps

from .base import to_rgb, parse_color, QUANTIZE_MAP, DITHER_MAP


def apply_autocontrast(im: Image.Image, params: dict) -> Image.Image:
    cutoff = int(float(params.get("cutoff", 0)))
    if im.mode == "RGBA":
        rgb = ImageOps.autocontrast(im.convert("RGB"), cutoff=cutoff)
        rgb.putalpha(im.getchannel("A"))
        return rgb
    if im.mode == "LA":
        luminance = ImageOps.autocontrast(im.getchannel("L"), cutoff=cutoff)
        return Image.merge("LA", (luminance, im.getchannel("A")))
    return ImageOps.autocontrast(im, cutoff=cutoff)


def apply_invert(im: Image.Image, params: dict) -> Image.Image:
    return ImageOps.invert(to_rgb(im))


def apply_grayscale(im: Image.Image, params: dict) -> Image.Image:
    return ImageOps.grayscale(im)


def apply_equalize(im: Image.Image, params: dict) -> Image.Image:
    return ImageOps.equalize(to_rgb(im))


def apply_posterize(im: Image.Image, params: dict) -> Image.Image:
    bits = int(float(params.get("bits", 4)))
    return ImageOps.posterize(to_rgb(im), bits)


def apply_solarize(im: Image.Image, params: dict) -> Image.Image:
    threshold = int(float(params.get("threshold", 128)))
    return ImageOps.solarize(to_rgb(im), threshold)


def apply_colorize(im: Image.Image, params: dict) -> Image.Image:
    black = params.get("black", "#000000")
    white = params.get("white", "#ffffff")
    mid = params.get("mid", "") or None
    mid_rgb = parse_color(mid) if mid else None
    return ImageOps.colorize(
        im.convert("L"),
        black=parse_color(black),
        white=parse_color(white),
        mid=mid_rgb,
    )


def apply_quantize(im: Image.Image, params: dict) -> Image.Image:
    colors = int(float(params.get("colors", 256)))
    method = QUANTIZE_MAP.get(params.get("method", "MEDIANCUT"), Image.Quantize.MEDIANCUT)
    dither = DITHER_MAP.get(params.get("dither", "NONE"), Image.Dither.NONE)
    return to_rgb(im).quantize(colors=colors, method=method, dither=dither).convert("RGB")


def apply_gamma(im: Image.Image, params: dict) -> Image.Image:
    gamma = float(params.get("gamma", 1.0))
    if gamma <= 0:
        gamma = 1.0
    if gamma == 1.0:
        return im
    inv = 1.0 / gamma
    lut = [int(255 * (i / 255.0) ** inv) for i in range(256)]
    bands = len(im.getbands())
    return im.point(lut * bands)
