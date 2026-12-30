"""信息统计（返回 JSON，不返回图像）。"""
from __future__ import annotations

from PIL import Image, ImageStat


def _exif_brief(im: Image.Image) -> dict:
    try:
        exif = im.getexif()
    except Exception:  # noqa: BLE001
        return {}
    brief = {}
    try:
        sub = exif.get_ifd(34665)
    except (OSError, ValueError, TypeError, KeyError, SyntaxError):
        sub = {}
    mapping = {306: "修改时间", 36867: "拍摄时间", 271: "设备厂商",
               272: "设备型号", 40962: "像素宽", 40963: "像素高"}
    for tag, label in mapping.items():
        v = sub.get(tag, exif.get(tag))
        if v is not None:
            brief[label] = str(v)
    return brief


def _fmt_dpi(dpi) -> str:
    """把 Pillow 的 dpi（JPEG/TIFF 下是 IFDRational 元组）安全格式化为字符串。"""
    if not dpi:
        return "未知"
    try:
        v = dpi[0]
        if hasattr(v, "numerator") and hasattr(v, "denominator"):
            v = v.numerator / v.denominator
        return f"{float(v):.0f} dpi"
    except (TypeError, ValueError, ZeroDivisionError):
        return "未知"


def apply_info(im: Image.Image, params: dict) -> dict:
    dpi = im.info.get("dpi")
    return {
        "格式": im.format or "未知",
        "模式": im.mode,
        "尺寸": f"{im.width} × {im.height}",
        "宽度": im.width,
        "高度": im.height,
        "通道": list(im.getbands()),
        "分辨率": _fmt_dpi(dpi),
        "动画帧数": getattr(im, "n_frames", 1),
        "调色板模式": im.mode == "P",
        "EXIF": _exif_brief(im),
    }


def apply_stats(im: Image.Image, params: dict) -> dict:
    st = ImageStat.Stat(im)
    bands = list(im.getbands())
    def _round(vals):
        return [round(float(v), 2) for v in vals]

    return {
        "通道": bands,
        "均值 mean": _round(st.mean),
        "中位数 median": _round(st.median),
        "标准差 stddev": _round(st.stddev),
        "方差 var": _round(st.var),
        "均方根 rms": _round(st.rms),
        "最值 extrema": [list(v) for v in st.extrema],
    }


def apply_histogram(im: Image.Image, params: dict) -> dict:
    h = im.histogram()
    n = len(im.getbands())
    step = 256
    return {
        "通道": list(im.getbands()),
        "直方图": [h[i * step:(i + 1) * step] for i in range(n)],
    }
