"""工具注册表：所有在线工具的定义（参数、分类、处理函数、示例代码）。"""
from __future__ import annotations

from .schema import Tool, Param
from .processors.base import QUANTIZE_MAP, DITHER_MAP
from .processors import (
    convert, geometry, filter as _filter, enhance, adjust, draw,
    composite, channels, info,
)

# 分类（顺序即展示顺序）
CATEGORIES = [
    {"id": "convert", "name": "格式转换", "icon": "fa-solid fa-right-left"},
    {"id": "geometry", "name": "几何变换", "icon": "fa-solid fa-up-right-and-down-left-from-center"},
    {"id": "filter", "name": "滤镜", "icon": "fa-solid fa-wand-magic-sparkles"},
    {"id": "enhance", "name": "图像增强", "icon": "fa-solid fa-sun"},
    {"id": "adjust", "name": "调色调整", "icon": "fa-solid fa-sliders"},
    {"id": "draw", "name": "绘制水印", "icon": "fa-solid fa-pen-nib"},
    {"id": "composite", "name": "合成混合", "icon": "fa-solid fa-layer-group"},
    {"id": "channels", "name": "通道与像素", "icon": "fa-solid fa-swatchbook"},
    {"id": "info", "name": "信息统计", "icon": "fa-solid fa-chart-simple"},
]

# 常用下拉选项
RESAMPLE_OPTS = ["LANCZOS", "BILINEAR", "BICUBIC", "NEAREST", "BOX", "HAMMING"]
POS_OPTS = [
    {"value": "tl", "label": "左上"}, {"value": "tc", "label": "上中"}, {"value": "tr", "label": "右上"},
    {"value": "cl", "label": "左中"}, {"value": "cc", "label": "居中"}, {"value": "cr", "label": "右中"},
    {"value": "bl", "label": "左下"}, {"value": "bc", "label": "下中"}, {"value": "br", "label": "右下"},
]
FONT_OPTS = draw.list_fonts()

TOOLS: list[Tool] = [
    # ============ 格式转换 ============
    Tool(
        "convert", "格式转换", "convert", "支持 9 种输出格式。PDF 仅供导出下载。动图转 JPEG、BMP、ICO、PDF 时仅导出首帧，TIFF 保存为多页。ICO 最长边为 256 像素。",
        "fa-solid fa-right-left",
        params=[
            Param("format", "目标格式", "select", "PNG", options=["JPEG", "PNG", "WebP", "GIF", "BMP", "TIFF", "ICO", "AVIF", "PDF"]),
            Param("quality", "质量", "slider", 85, min=1, max=100, step=1, help="JPEG / WebP 有效"),
            Param("compress_level", "PNG 压缩级别", "slider", 6, min=0, max=9, step=1, help="仅 PNG 有效，越大体积越小"),
            Param("optimize", "优化文件体积", "bool", False, help="JPEG 重新编码优化"),
            Param("background", "透明背景色", "color", "#ffffff", help="JPEG、BMP、PDF 不支持透明，用此颜色填充"),
        ],
        code='from PIL import Image\nim = Image.open("in.png")\nim = im.convert("RGB")\nim.save("out.jpg", quality=85, optimize=True)',
        apply=convert.apply,
    ),
    Tool(
        "gif_frames", "动图提取帧", "convert", "提取 GIF / WebP 动图的全部帧并拼接成预览图。",
        "fa-solid fa-film", params=[
            Param("columns", "每行帧数", "slider", 4, min=1, max=10, step=1),
        ],
        code='from PIL import Image\nim = Image.open("anim.gif")\nfor i in range(im.n_frames):\n    im.seek(i)\n    frame = im.convert("RGB")',
        apply=convert.apply_gif_frames,
    ),

    # ============ 几何变换 ============
    Tool(
        "resize", "调整尺寸", "geometry", "按像素调整宽高，可保持宽高比，支持多种重采样算法。",
        "fa-solid fa-up-right-and-down-left-from-center",
        params=[
            Param("width", "宽度", "number", 800, min=0, max=20000, step=1, unit="px", help="0 表示自动"),
            Param("height", "高度", "number", 0, min=0, max=20000, step=1, unit="px", help="0 表示自动"),
            Param("keep_ratio", "保持宽高比", "bool", True),
            Param("resample", "重采样算法", "select", "LANCZOS", options=RESAMPLE_OPTS),
        ],
        code='from PIL import Image\nim = Image.open("in.jpg")\nim = im.resize((800, 600), Image.LANCZOS)',
        apply=geometry.apply_resize,
    ),
    Tool(
        "thumbnail", "生成缩略图", "geometry", "等比缩放到最长边指定尺寸（不会放大）。",
        "fa-solid fa-image", params=[
            Param("max_size", "最长边", "slider", 512, min=16, max=4096, step=8, unit="px"),
            Param("resample", "重采样算法", "select", "LANCZOS", options=RESAMPLE_OPTS),
        ],
        code='from PIL import Image\nim = Image.open("in.jpg")\nim.thumbnail((512, 512), Image.LANCZOS)',
        apply=geometry.apply_thumbnail,
    ),
    Tool(
        "crop", "裁剪", "geometry", "按坐标与宽高裁剪图片区域。",
        "fa-solid fa-crop-simple", params=[
            Param("x", "起点 X", "number", 0, min=0, max=20000, step=1, unit="px"),
            Param("y", "起点 Y", "number", 0, min=0, max=20000, step=1, unit="px"),
            Param("width", "宽度", "number", 400, min=1, max=20000, step=1, unit="px"),
            Param("height", "高度", "number", 400, min=1, max=20000, step=1, unit="px"),
        ],
        code='from PIL import Image\nim = Image.open("in.jpg")\nim = im.crop((x, y, x + w, y + h))',
        apply=geometry.apply_crop,
    ),
    Tool(
        "rotate", "旋转", "geometry", "任意角度旋转，可扩展画布避免裁切，自定义背景色。",
        "fa-solid fa-rotate", params=[
            Param("angle", "角度", "slider", 90, min=-360, max=360, step=1, unit="°"),
            Param("expand", "扩展画布", "bool", True, help="旋转后自动扩大画布以完整容纳图像"),
            Param("fillcolor", "空白填充色", "color", "#ffffff"),
        ],
        code='from PIL import Image\nim = Image.open("in.jpg")\nim = im.rotate(90, expand=True, fillcolor="#fff")',
        apply=geometry.apply_rotate,
    ),
    Tool(
        "flip", "翻转", "geometry", "水平 / 垂直 / 双向翻转。",
        "fa-solid fa-arrows-rotate", params=[
            Param("mode", "方向", "select", "horizontal",
                  options=[{"value": "horizontal", "label": "水平翻转"}, {"value": "vertical", "label": "垂直翻转"}, {"value": "both", "label": "双向翻转（旋转180°）"}]),
        ],
        code='from PIL import ImageOps\nim = ImageOps.mirror(im)   # 水平\nim = ImageOps.flip(im)     # 垂直',
        apply=geometry.apply_flip,
    ),
    Tool(
        "resize_fit", "尺寸适配", "geometry", "contain / cover / fit / pad 四种模式把图片适配到目标尺寸。",
        "fa-solid fa-object-group",
        params=[
            Param("mode", "适配模式", "select", "cover",
                  options=[{"value": "contain", "label": "contain 完整缩放（不补边）"}, {"value": "cover", "label": "cover 等比填满（不裁剪）"}, {"value": "fit", "label": "fit 精确裁剪"}, {"value": "pad", "label": "pad 缩放留边"}]),
            Param("width", "宽度", "number", 400, min=1, max=8000, step=1, unit="px"),
            Param("height", "高度", "number", 400, min=1, max=8000, step=1, unit="px"),
            Param("method", "重采样算法", "select", "LANCZOS", options=RESAMPLE_OPTS),
            Param("background", "背景色", "color", "#000000", help="pad 模式填充色"),
        ],
        code='from PIL import ImageOps\nim = ImageOps.cover(im, (400, 400))',
        apply=geometry.apply_fit,
    ),

    # ============ 滤镜 ============
    Tool(
        "filter_basic", "基础滤镜", "filter", "内置 10 种经典滤镜：模糊、轮廓、细节、边缘、浮雕等。",
        "fa-solid fa-wand-magic-sparkles",
        params=[
            Param("filter", "滤镜", "select", "BLUR",
                  options=["BLUR", "CONTOUR", "DETAIL", "EDGE_ENHANCE", "EDGE_ENHANCE_MORE", "EMBOSS", "FIND_EDGES", "SMOOTH", "SMOOTH_MORE", "SHARPEN"]),
        ],
        code='from PIL import ImageFilter\nim = im.filter(ImageFilter.BLUR)',
        apply=_filter.apply_filter_basic,
    ),
    Tool(
        "gaussian_blur", "高斯模糊", "filter", "可调半径的高斯模糊，柔化效果自然。",
        "fa-solid fa-droplet", params=[
            Param("radius", "模糊半径", "slider", 2, min=0, max=20, step=0.5),
        ],
        code='from PIL import ImageFilter\nim = im.filter(ImageFilter.GaussianBlur(2))',
        apply=_filter.apply_gaussian,
    ),
    Tool(
        "box_blur", "方框模糊", "filter", "均值方框模糊，快速均匀柔化。",
        "fa-solid fa-square-full", params=[
            Param("radius", "模糊半径", "slider", 2, min=1, max=20, step=1),
        ],
        code='from PIL import ImageFilter\nim = im.filter(ImageFilter.BoxBlur(2))',
        apply=_filter.apply_box,
    ),
    Tool(
        "median_filter", "中值滤波", "filter", "中值滤波去噪，对椒盐噪声效果显著。",
        "fa-solid fa-filter", params=[
            Param("size", "窗口大小", "select", 3, options=[3, 5, 7, 9]),
        ],
        code='from PIL import ImageFilter\nim = im.filter(ImageFilter.MedianFilter(3))',
        apply=_filter.apply_median,
    ),
    Tool(
        "unsharp_mask", "反锐化掩模", "filter", "增强边缘细节的专业锐化算法。",
        "fa-solid fa-bolt", params=[
            Param("radius", "半径", "slider", 2, min=0, max=20, step=0.5),
            Param("percent", "强度", "slider", 150, min=0, max=500, step=10, unit="%"),
            Param("threshold", "阈值", "slider", 3, min=0, max=20, step=1),
        ],
        code='from PIL import ImageFilter\nim = im.filter(ImageFilter.UnsharpMask(2, 150, 3))',
        apply=_filter.apply_unsharp,
    ),
    Tool(
        "kernel", "自定义卷积核", "filter", "自定义 3×3 卷积核，可做锐化、边缘检测、浮雕等任意效果。",
        "fa-solid fa-table-cells", params=[
            *[Param(f"k{i}", f"核 {i//3 + 1},{i%3 + 1}", "number", 0, min=-9, max=9, step=1) for i in range(9)],
            Param("scale", "缩放 scale", "number", 1, min=-100, max=100, step=1),
            Param("offset", "偏移 offset", "number", 0, min=-255, max=255, step=1),
        ],
        code='from PIL import ImageFilter\nk = [0, -1, 0, -1, 5, -1, 0, -1, 0]\nim = im.filter(ImageFilter.Kernel((3, 3), k))',
        apply=_filter.apply_kernel,
    ),

    # ============ 图像增强 ============
    Tool(
        "enhance", "亮度/对比度/饱和度/锐度", "enhance", "四合一增强器，拖拽因子实时调节。1.0 为原图。",
        "fa-solid fa-sun", params=[
            Param("mode", "增强类型", "select", "brightness",
                  options=[{"value": "brightness", "label": "亮度 Brightness"}, {"value": "contrast", "label": "对比度 Contrast"}, {"value": "color", "label": "饱和度 Color"}, {"value": "sharpness", "label": "锐度 Sharpness"}]),
            Param("factor", "强度因子", "slider", 1.0, min=0, max=3, step=0.05),
        ],
        code='from PIL import ImageEnhance\nim = ImageEnhance.Brightness(im).enhance(1.5)',
        apply=enhance.apply_enhance,
    ),

    # ============ 调色调整 ============
    Tool(
        "autocontrast", "自动对比度", "adjust", "自动拉伸直方图提升对比度，可忽略边缘像素百分比。",
        "fa-solid fa-gauge", params=[
            Param("cutoff", "忽略边缘比例", "slider", 0, min=0, max=50, step=1, unit="%"),
        ],
        code='from PIL import ImageOps\nim = ImageOps.autocontrast(im, cutoff=0)',
        apply=adjust.apply_autocontrast,
    ),
    Tool("invert", "反色", "adjust", "颜色取反，得到负片效果。", "fa-solid fa-circle-half-stroke",
         code='from PIL import ImageOps\nim = ImageOps.invert(im)', apply=adjust.apply_invert),
    Tool("grayscale", "灰度化", "adjust", "彩色转灰度，保留明暗细节。", "fa-solid fa-rainbow",
         code='from PIL import ImageOps\nim = ImageOps.grayscale(im)', apply=adjust.apply_grayscale),
    Tool("equalize", "直方图均衡化", "adjust", "重新分配亮度分布，改善曝光不均。", "fa-solid fa-chart-column",
         code='from PIL import ImageOps\nim = ImageOps.equalize(im)', apply=adjust.apply_equalize),
    Tool(
        "posterize", "海报化", "adjust", "减少颜色层级，得到海报/波普艺术效果。",
        "fa-solid fa-shapes", params=[
            Param("bits", "颜色位数", "slider", 4, min=1, max=8, step=1),
        ],
        code='from PIL import ImageOps\nim = ImageOps.posterize(im, 4)',
        apply=adjust.apply_posterize,
    ),
    Tool(
        "solarize", "反相（萨巴蒂效应）", "adjust", "高于阈值的像素反色，制造特殊色调。",
        "fa-solid fa-sun", params=[
            Param("threshold", "阈值", "slider", 128, min=0, max=255, step=1),
        ],
        code='from PIL import ImageOps\nim = ImageOps.solarize(im, 128)',
        apply=adjust.apply_solarize,
    ),
    Tool(
        "colorize", "双色调着色", "adjust", "把灰度映射到黑/白/中间色，一键复古或风格化。",
        "fa-solid fa-palette", params=[
            Param("black", "暗部颜色", "color", "#000000"),
            Param("white", "亮部颜色", "color", "#ffffff"),
            Param("mid", "中间色", "color", "#808080"),
        ],
        code='from PIL import ImageOps\nim = ImageOps.colorize(im.convert("L"), black="#000", white="#fff", mid="#808080")',
        apply=adjust.apply_colorize,
    ),
    Tool(
        "quantize", "减少颜色", "adjust", "把真彩色压缩为有限调色板，常用于 GIF 优化。",
        "fa-solid fa-cubes", params=[
            Param("colors", "颜色数", "slider", 64, min=2, max=256, step=1),
            Param("method", "量化算法", "select", "MEDIANCUT", options=list(QUANTIZE_MAP)),
            Param("dither", "抖动算法", "select", "NONE", options=list(DITHER_MAP)),
        ],
        code='from PIL import Image\nim = im.quantize(colors=64, method=Image.MEDIANCUT)',
        apply=adjust.apply_quantize,
    ),
    Tool(
        "gamma", "伽马校正", "adjust", "调整图像整体明暗曲线（gamma > 1 变亮）。",
        "fa-solid fa-wave-square", params=[
            Param("gamma", "伽马值", "slider", 1.0, min=0.1, max=3, step=0.05),
        ],
        code='lut = [int(255 * (i/255)**(1/gamma)) for i in range(256)]\nim = im.point([v for b in im.getbands() for v in (range(256) if b == "A" else lut)])',
        apply=adjust.apply_gamma,
    ),

    # ============ 绘制水印 ============
    Tool(
        "text_watermark", "文字水印", "draw", "添加文字水印，支持位置、透明度、旋转、平铺。",
        "fa-solid fa-font", params=[
            Param("text", "水印文字", "text", "© 我的水印"),
            Param("font", "字体", "select", "微软雅黑", options=FONT_OPTS),
            Param("font_size", "字号", "slider", 48, min=8, max=300, step=1, unit="px"),
            Param("color", "文字颜色", "color", "#ffffff"),
            Param("opacity", "不透明度", "slider", 80, min=0, max=100, step=1, unit="%"),
            Param("position", "位置", "position", "br"),
            Param("margin", "边距", "slider", 20, min=0, max=200, step=1, unit="px"),
            Param("rotation", "旋转角度", "slider", 0, min=0, max=360, step=1, unit="°"),
            Param("tiled", "平铺水印", "bool", False),
        ],
        code='from PIL import ImageDraw, ImageFont\nd = ImageDraw.Draw(im)\nf = ImageFont.truetype("msyh.ttc", 48)\nd.text((20, 20), "© 水印", font=f, fill=(255,255,255))',
        apply=draw.apply_text_watermark,
    ),
    Tool(
        "image_watermark", "图片水印", "draw", "叠加图片水印（如 Logo），需上传第二张图。支持缩放、透明度、平铺。",
        "fa-solid fa-stamp", multi_input=True,
        params=[
            Param("scale", "水印大小", "slider", 30, min=5, max=100, step=1, unit="%", help="相对原图宽度"),
            Param("opacity", "不透明度", "slider", 80, min=0, max=100, step=1, unit="%"),
            Param("position", "位置", "position", "br"),
            Param("margin", "边距", "slider", 20, min=0, max=200, step=1, unit="px"),
            Param("tiled", "平铺水印", "bool", False),
        ],
        code='from PIL import Image\nbase = base.convert("RGBA")\nbase.alpha_composite(logo.convert("RGBA"), (x, y))',
        apply=draw.apply_image_watermark,
    ),
    Tool(
        "border", "添加边框", "draw", "为图片添加纯色或圆角边框。",
        "fa-solid fa-border-all", params=[
            Param("width", "边框宽度", "slider", 10, min=0, max=200, step=1, unit="px"),
            Param("color", "边框颜色", "color", "#000000"),
            Param("radius", "圆角半径", "slider", 0, min=0, max=100, step=1, unit="px", help="0 为直角"),
        ],
        code='from PIL import ImageOps\nim = ImageOps.expand(im, border=10, fill=(0,0,0))',
        apply=draw.apply_border,
    ),

    # ============ 合成混合 ============
    Tool(
        "blend", "两图混合", "composite", "两张图按透明度线性混合（需上传两张图）。",
        "fa-solid fa-blender", multi_input=True, params=[
            Param("alpha", "混合比例", "slider", 0.5, min=0, max=1, step=0.01, help="0 为图1，1 为图2"),
        ],
        code='from PIL import Image\nout = Image.blend(im1, im2, 0.5)',
        apply=composite.apply_blend,
    ),
    Tool(
        "difference", "差异对比", "composite", "计算两张图逐像素差异，用于找不同/比对。",
        "fa-solid fa-not-equal", multi_input=True,
        code='from PIL import ImageChops\nout = ImageChops.difference(im1, im2)',
        apply=composite.apply_difference,
    ),
    Tool(
        "blend_mode", "混合模式", "composite", "Photoshop 式图层混合：正片叠底、滤色、叠加等 9 种模式。",
        "fa-solid fa-circle-half-stroke", multi_input=True, params=[
            Param("mode", "混合模式", "select", "screen",
                  options=[{"value": "add", "label": "相加 add"}, {"value": "subtract", "label": "相减 subtract"}, {"value": "multiply", "label": "正片叠底 multiply"}, {"value": "screen", "label": "滤色 screen"}, {"value": "overlay", "label": "叠加 overlay"}, {"value": "hard_light", "label": "强光 hard_light"}, {"value": "soft_light", "label": "柔光 soft_light"}, {"value": "lighten", "label": "变亮 lighten"}, {"value": "darken", "label": "变暗 darken"}]),
        ],
        code='from PIL import ImageChops\nout = ImageChops.screen(im1, im2)',
        apply=composite.apply_blend_mode,
    ),

    # ============ 通道与像素 ============
    Tool(
        "extract_channel", "提取通道", "channels", "提取 R/G/B/A 或亮度通道为灰度图。",
        "fa-solid fa-swatchbook", params=[
            Param("channel", "通道", "select", "R",
                  options=[{"value": "R", "label": "R 红"}, {"value": "G", "label": "G 绿"}, {"value": "B", "label": "B 蓝"}, {"value": "A", "label": "A 透明度"}, {"value": "L", "label": "亮度 L"}]),
        ],
        code='from PIL import Image\nr = im.getchannel("R")',
        apply=channels.apply_extract,
    ),
    Tool(
        "split_channels", "通道分离", "channels", "把各通道拆开并排拼接，直观查看每个通道。",
        "fa-solid fa-arrow-right-arrow-left",
        code='from PIL import Image\nr, g, b = im.split()',
        apply=channels.apply_split,
    ),

    # ============ 信息统计 ============
    Tool(
        "info", "图片信息", "info", "查看格式、模式、尺寸、通道、EXIF、动画帧数等元数据。",
        "fa-solid fa-circle-info", output_type="info",
        code='from PIL import Image\nprint(im.format, im.size, im.mode)\nprint(im.getexif())',
        apply=info.apply_info,
    ),
    Tool(
        "stats", "通道统计", "info", "统计每个通道的均值、中位数、标准差、方差、最值。",
        "fa-solid fa-chart-simple", output_type="info",
        code='from PIL import ImageStat\nst = ImageStat.Stat(im)\nprint(st.mean, st.stddev)',
        apply=info.apply_stats,
    ),
    Tool(
        "histogram", "直方图", "info", "统计每个通道 0-255 亮度分布，用于分析曝光。",
        "fa-solid fa-chart-column", output_type="info",
        code='from PIL import Image\nhist = im.histogram()  # 每通道 256 个值',
        apply=info.apply_histogram,
    ),
]

_BY_ID = {t.id: t for t in TOOLS}
_BY_CAT: dict[str, list[Tool]] = {}
for _t in TOOLS:
    _BY_CAT.setdefault(_t.category, []).append(_t)


def get_tool(tool_id: str) -> Tool | None:
    return _BY_ID.get(tool_id)


def all_categories() -> list[dict]:
    result = []
    for c in CATEGORIES:
        tools = _BY_CAT.get(c["id"], [])
        result.append({**c, "tools": [t.to_dict() for t in tools]})
    return result


def all_tools() -> list[dict]:
    return [t.to_dict() for t in TOOLS]
