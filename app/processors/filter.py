"""滤镜：内置滤镜、高斯/方框/中值模糊、反锐化掩模、自定义卷积核。"""
from __future__ import annotations

from PIL import Image, ImageFilter

BUILTIN = {
    "BLUR": ImageFilter.BLUR,
    "CONTOUR": ImageFilter.CONTOUR,
    "DETAIL": ImageFilter.DETAIL,
    "EDGE_ENHANCE": ImageFilter.EDGE_ENHANCE,
    "EDGE_ENHANCE_MORE": ImageFilter.EDGE_ENHANCE_MORE,
    "EMBOSS": ImageFilter.EMBOSS,
    "FIND_EDGES": ImageFilter.FIND_EDGES,
    "SMOOTH": ImageFilter.SMOOTH,
    "SMOOTH_MORE": ImageFilter.SMOOTH_MORE,
    "SHARPEN": ImageFilter.SHARPEN,
}


def apply_filter_basic(im: Image.Image, params: dict) -> Image.Image:
    return im.filter(BUILTIN.get(params.get("filter", "BLUR"), ImageFilter.BLUR))


def apply_gaussian(im: Image.Image, params: dict) -> Image.Image:
    radius = float(params.get("radius", 2))
    return im.filter(ImageFilter.GaussianBlur(radius))


def apply_box(im: Image.Image, params: dict) -> Image.Image:
    radius = int(float(params.get("radius", 2)))
    return im.filter(ImageFilter.BoxBlur(radius))


def apply_median(im: Image.Image, params: dict) -> Image.Image:
    size = int(float(params.get("size", 3)))
    return im.filter(ImageFilter.MedianFilter(size))


def apply_unsharp(im: Image.Image, params: dict) -> Image.Image:
    radius = float(params.get("radius", 2))
    percent = int(float(params.get("percent", 150)))
    threshold = int(float(params.get("threshold", 3)))
    return im.filter(ImageFilter.UnsharpMask(radius, percent, threshold))


def apply_kernel(im: Image.Image, params: dict) -> Image.Image:
    kernel = [float(params.get(f"k{i}", 0) or 0) for i in range(9)]
    scale = float(params.get("scale", 1) or 1)
    offset = float(params.get("offset", 0) or 0)
    return im.filter(ImageFilter.Kernel((3, 3), kernel, scale=scale, offset=offset))
