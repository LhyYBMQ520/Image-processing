"""处理器公共辅助函数。"""
from __future__ import annotations

from PIL import Image, ImageColor, features

RESAMPLE_MAP = {
    "NEAREST": Image.Resampling.NEAREST,
    "LANCZOS": Image.Resampling.LANCZOS,
    "BILINEAR": Image.Resampling.BILINEAR,
    "BICUBIC": Image.Resampling.BICUBIC,
    "BOX": Image.Resampling.BOX,
    "HAMMING": Image.Resampling.HAMMING,
}

QUANTIZE_MAP = {
    "MEDIANCUT": Image.Quantize.MEDIANCUT,
    "MAXCOVERAGE": Image.Quantize.MAXCOVERAGE,
    "FASTOCTREE": Image.Quantize.FASTOCTREE,
    "LIBIMAGEQUANT": Image.Quantize.LIBIMAGEQUANT,
}

if not features.check_feature("libimagequant"):
    QUANTIZE_MAP.pop("LIBIMAGEQUANT")

DITHER_MAP = {
    "NONE": Image.Dither.NONE,
    "FLOYDSTEINBERG": Image.Dither.FLOYDSTEINBERG,
}


def resample(name: str) -> Image.Resampling:
    return RESAMPLE_MAP.get(name, Image.Resampling.LANCZOS)


def parse_color(value: str, default: tuple = (255, 255, 255)) -> tuple:
    try:
        return ImageColor.getrgb(value)
    except Exception:  # noqa: BLE001
        return default


def working_image(im: Image.Image) -> Image.Image:
    """Expand palette / color keys before arithmetic, retaining transparency."""
    if im.mode == "CMYK":
        if im.info.get("icc_profile"):
            from io import BytesIO
            from PIL import ImageCms
            try:
                return ImageCms.profileToProfile(
                    im, BytesIO(im.info["icc_profile"]), ImageCms.createProfile("sRGB"),
                    outputMode="RGB",
                )
            except (ImageCms.PyCMSError, OSError, ValueError):
                pass
        return im.convert("RGB")
    if im.mode in ("P", "PA") or "transparency" in im.info:
        return im.convert("RGBA" if im.has_transparency_data else "RGB")
    if im.mode.startswith("I;16"):
        return im.convert("I").point(lambda x: x / 257).convert("L")
    if im.mode in ("1", "I", "F"):
        return im.convert("L")
    return im


def to_rgb(im: Image.Image, background: str = "white") -> Image.Image:
    im = working_image(im)
    if "A" in im.getbands():
        bg = Image.new("RGBA", im.size, parse_color(background)[:3] + (255,))
        bg.alpha_composite(im.convert("RGBA"))
        return bg.convert("RGB")
    return im.convert("RGB")


def ensure_same_size(im1: Image.Image, im2: Image.Image) -> Image.Image:
    """把 im2 缩放到 im1 同尺寸（合成/通道运算前调用）。"""
    if im1.size != im2.size:
        im2 = im2.resize(im1.size, Image.Resampling.LANCZOS)
    return im2


def out(im: Image.Image, **save_kwargs):
    """返回 (图像, 保存参数)，供需要自定义输出格式的工具使用。"""
    return im, save_kwargs
