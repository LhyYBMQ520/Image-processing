"""调色调整：自动对比度、反色、灰度、均衡化、海报化、反相、着色、减色、伽马。"""
from __future__ import annotations

from PIL import Image, ImageOps

from .base import working_image, parse_color, QUANTIZE_MAP, DITHER_MAP


def _colors(im: Image.Image, operation) -> Image.Image:
    im = working_image(im)
    result = operation(im.convert("RGB"))
    if "A" in im.getbands():
        result.putalpha(im.getchannel("A"))
    return result


def apply_autocontrast(im: Image.Image, params: dict) -> Image.Image:
    im = working_image(im)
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
    return _colors(im, ImageOps.invert)


def apply_grayscale(im: Image.Image, params: dict) -> Image.Image:
    return _colors(im, ImageOps.grayscale)


def apply_equalize(im: Image.Image, params: dict) -> Image.Image:
    return _colors(im, ImageOps.equalize)


def apply_posterize(im: Image.Image, params: dict) -> Image.Image:
    bits = int(float(params.get("bits", 4)))
    return _colors(im, lambda rgb: ImageOps.posterize(rgb, bits))


def apply_solarize(im: Image.Image, params: dict) -> Image.Image:
    threshold = int(float(params.get("threshold", 128)))
    return _colors(im, lambda rgb: ImageOps.solarize(rgb, threshold))


def apply_colorize(im: Image.Image, params: dict) -> Image.Image:
    black = params.get("black", "#000000")
    white = params.get("white", "#ffffff")
    mid = params.get("mid", "") or None
    mid_rgb = parse_color(mid) if mid else None
    return _colors(im, lambda rgb: ImageOps.colorize(
        rgb.convert("L"),
        black=parse_color(black),
        white=parse_color(white),
        mid=mid_rgb,
    ))


def apply_quantize(im: Image.Image, params: dict) -> Image.Image:
    colors = int(float(params.get("colors", 256)))
    method = QUANTIZE_MAP.get(params.get("method", "MEDIANCUT"), Image.Quantize.MEDIANCUT)
    dither = DITHER_MAP.get(params.get("dither", "NONE"), Image.Dither.NONE)

    def reduce_colors(rgb):
        palette = rgb.quantize(colors=colors, method=method)
        if dither != Image.Dither.NONE:
            palette = rgb.quantize(palette=palette, dither=dither)
        return palette.convert("RGB")

    return _colors(im, reduce_colors)


def apply_gamma(im: Image.Image, params: dict) -> Image.Image:
    gamma = float(params.get("gamma", 1.0))
    if gamma <= 0:
        gamma = 1.0
    if gamma == 1.0:
        return im
    inv = 1.0 / gamma
    lut = [int(255 * (i / 255.0) ** inv) for i in range(256)]
    im = working_image(im)
    return im.point([v for b in im.getbands() for v in (range(256) if b == "A" else lut)])
