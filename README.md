# Pillow 图像处理工具箱

基于 **Python + Pillow + FastAPI** 的一站式在线图像处理工具库，把 Pillow 原生支持的常用功能全部实现在网页上便捷使用。免费且无需登录、图片临时保存自动清理。

> 🖼️ 前端：HTML + Tailwind CSS（本地 pnpm 构建，无 CDN）+ 原生 JS + Font Awesome 7.3.1（本地图标库）

---

## ✨ 功能特性

- **35 个工具、9 大分类**，覆盖 Pillow 所有常用能力：
  - 格式转换（JPEG / PNG / WebP / GIF / AVIF 等 9 种输出格式，PDF 仅支持导出下载）
  - 几何变换（缩放、裁剪、旋转、翻转、缩略图、尺寸适配）
  - 滤镜（模糊、锐化、边缘检测、浮雕、自定义卷积核等）
  - 图像增强（亮度 / 对比度 / 饱和度 / 锐度）
  - 调色调整（自动对比度、反色、灰度、均衡化、海报化、双色调、减色、伽马）
  - 绘制水印（文字水印、图片水印、边框）
  - 合成混合（两图混合、差异对比、9 种混合模式）
  - 通道与像素（提取通道、通道分离）
  - 信息统计（图片信息、通道统计、直方图）
- **现代 UI**：默认跟随系统主题，可切换为亮色或暗色、原图 vs 处理后左右分栏对比、拖拽上传
- **实时预览**：滑块 / 输入框 / 下拉 / 颜色选择器 / 九宫格位置，参数实时生效
- **批量处理**：多图批量执行同一操作，支持打包 ZIP 下载
- **适配**：移动端适配、上传大小限制提示
- **大图优化**：JPEG 大图仅在预览时降采样，处理和下载使用原始分辨率
- **安全**：解压炸弹防护、格式校验、友好错误提示、临时文件定时清理

---

### 图片处理说明

- 上传图片时按 EXIF 方向显示和处理，信息页保留文件原始尺寸和元数据。滤镜等只支持 8 位通道的工具会把 16 位灰度全范围映射到 0–255。
- 动图转 GIF、WebP 或 PNG 可保留帧和时间信息。AVIF 支持多帧和时长，循环次数取决于编码器。TIFF 导出多页。JPEG、BMP、ICO、PDF 只导出首帧。动图转换的总帧像素受 `max_output_pixels` 限制。
- PDF 仅可导出下载。ICO 最长边限制为 256 像素。减色工具仅显示当前 Pillow 构建支持的量化和抖动选项。
- 修改图片或参数后，请重新执行批量处理再下载 ZIP。若部分结果已过期，系统会提示重新处理，避免打包时漏图。

## 🛠 技术栈

| 层 | 技术 |
|----|------|
| 后端 | Python 3.12 · FastAPI · Pillow 12.x |
| 前端 | HTML · Tailwind CSS 3.4 · 原生 JavaScript |
| 图标 | Font Awesome Free 7.3.1（本地） |
| 配置 | config.toml（tomllib 标准库解析） |
| 构建 | pnpm + Tailwind CLI |

---

## 📁 项目结构

```
Image-processing/
├── run.py                    # 启动脚本：python run.py
├── config.toml               # 首次启动自动生成的本地配置
├── requirements.txt          # Python 依赖
│
├── app/                      # 后端
│   ├── main.py               # FastAPI 应用：页面路由 + 处理 API + 文件服务
│   ├── config.py             # config.toml 加载
│   ├── schema.py             # 工具 / 参数数据模型
│   ├── storage.py            # 临时文件存储 + 后台自动清理
│   ├── tools.py              # ★ 工具注册表（新增工具改这里）
│   └── processors/           # 各分类处理函数（纯 Pillow 实现）
│       ├── base.py           # 公共辅助（重采样/颜色/尺寸适配）
│       ├── convert.py        # 格式转换、动图提取
│       ├── geometry.py       # 缩放/裁剪/旋转/翻转/适配
│       ├── filter.py         # 滤镜
│       ├── enhance.py        # 增强
│       ├── adjust.py         # 调色调整
│       ├── draw.py           # 文字/图片水印、边框
│       ├── composite.py      # 合成混合（双图）
│       ├── channels.py       # 通道
│       └── info.py           # 信息统计（返回 JSON）
│
├── templates/                # Jinja2 页面模板
│   ├── base.html             # 布局（头部导航 / 主题切换 / 页脚）
│   ├── index.html            # 首页
│   ├── tools.html            # 工具箱汇总页
│   ├── tool.html             # ★ 通用工具页（数据驱动，所有工具共用）
│   ├── docs.html             # 文档说明页
│   └── about.html            # 关于页
│
├── static/                   # 静态资源
│   ├── css/app.css           # Tailwind 编译产物
│   ├── js/                   # api.js / app.js / tools.js / tool.js / docs.js
│   ├── img/                  # 占位图
│   └── fontawesome-free-7.3.1-web/   # 本地 Font Awesome 7.3.1（Solid 字体及样式）
│
└── frontend/                 # Tailwind 构建目录（pnpm）
    ├── package.json
    ├── tailwind.config.js
    └── src/input.css         # Tailwind 源样式 + 自定义组件类
```

---

## 🚀 安装与运行

### 1. 安装后端依赖（推荐在独立的 conda 环境中使用）

```bash
pip install -r requirements.txt
```

### 2. 构建前端样式（首次或修改样式后）

```bash
cd frontend
pnpm install          # 安装 Tailwind
pnpm build            # 编译 → ../static/css/app.css
# pnpm watch          # 开发时监听修改自动编译
```

> Font Awesome Free 的 Solid 字体、样式和许可证位于 `static/fontawesome-free-7.3.1-web/`，页面依次加载 `css/fontawesome.min.css` 和 `css/solid.min.css`，无需额外构建。

### 3. 启动服务

```bash
python run.py
```

服务默认监听 `[::]:8000`，在 Windows/Linux 上通过 IPv4/IPv6 双栈方式提供访问：

- IPv4：`http://127.0.0.1:8000`（局域网访问时替换为服务器 IPv4 地址）
- IPv6：`http://[::1]:8000`（局域网访问时替换为服务器 IPv6 地址）

首次启动会根据内置默认值自动生成根目录下的 `config.toml`。如需修改监听地址、端口或临时文件策略，编辑该文件后重启服务即可；该文件默认被 Git 忽略。

### 4. 运行测试

项目包含回归测试，覆盖上传校验、结果打包、参数边界和 RGBA 透明度等关键行为。执行：

```bash
python -m unittest discover -s tests -q
```

---

## ⚙️ 配置说明（config.toml）

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `server.host` / `server.port` | 监听地址与端口 | `::`（IPv4/IPv6 双栈） / `8000` |
| `server.reload` | 开发热重载 | `false` |
| `storage.dir` | 临时文件目录 | `storage` |
| `storage.max_upload_size_mb` | 单张上传上限 | `30` |
| `storage.max_upload_files` | 单次请求最多上传数 | `20` |
| `storage.max_total_upload_size_mb` | 单次请求上传总上限 | `100` |
| `storage.file_ttl_seconds` | 文件保留时长（超时清理） | `300`（5 分钟） |
| `storage.cleanup_interval_seconds` | 清理任务间隔 | `60` |
| `processing.max_image_pixels` | 解压炸弹阈值 | `89478485` |
| `processing.max_output_pixels` | 单次处理最大输出像素数 | `89478485` |
| `processing.max_text_length` | 文本参数最大字符数 | `1000` |
| `processing.draft_threshold_pixels` | 触发 Draft 分块加载的像素阈值 | `4000000` |
| `processing.preview_max_dimension` | 大图预览降采样最长边（0 关闭） | `2400` |
| `processing.max_concurrent` | 最大并发处理数（0=自动取 CPU 核数） | `0` |
| `upload.allowed_formats` | 允许上传的扩展名列表 | 常见图片格式 |

---

## 🔌 API 说明

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/tools` | 获取全部分类与工具定义（含参数、示例代码） |
| `GET` | `/api/categories` | 获取分类列表 |
| `POST` | `/api/upload` | 上传图片（multipart，字段名 `files`） |
| `POST` | `/api/process/{tool_id}` | 执行处理，body `{"files":[id], "params":{...}}` |
| `POST` | `/api/zip` | 仅打包处理结果为 ZIP，body `{"files":[id...]}` |
| `GET` | `/files/{file_id}` | 读取/下载文件（`?download=1&name=xxx` 触发下载） |

上传接口会在写入临时目录前验证图片内容。默认限制为：单文件 `30 MB`、单次最多 `20` 个文件、单次总大小 `100 MB`。处理参数会按工具定义校验数值范围，文本参数最多 `1000` 个字符；处理结果也不能超过 `89478485` 像素。

**处理响应**（图像类工具）：

```json
{
  "output_type": "image",
  "id": "xxxx.png",
  "ext": "png",
  "preview_url": "/files/xxxx.png",
  "download_url": "/files/xxxx.png?download=1",
  "width": 400,
  "height": 300
}
```

信息统计类工具返回 `{"output_type": "info", "data": {...}}`。

---

## ➕ 如何新增一个工具

只需两步，前端会自动生成参数面板和预览：

1. 在 `app/processors/` 对应模块写处理函数：

```python
def apply_my_tool(im, params):
    from PIL import ImageOps
    return ImageOps.invert(im.convert("RGB"))
```

2. 在 `app/tools.py` 的 `TOOLS` 列表注册：

```python
Tool("my_tool", "我的工具", "adjust", "工具描述", "fa-solid fa-star",
     params=[Param("strength", "强度", "slider", 50, min=0, max=100, step=1)],
     code='from PIL import ImageOps\nim = ImageOps.invert(im)',
     apply=adjust.apply_my_tool),
```

参数类型支持：`slider`（滑块）、`number`（数字）、`select`（下拉）、`color`（颜色）、`text`（文本）、`bool`（开关）、`position`（九宫格位置）。

---

## 🔒 安全与隐私

- 所有图像处理逻辑均由 **Pillow** 实现，不依赖其它图像库。
- 上传图片仅临时保存在服务器 `storage/` 目录，默认 5 分钟后自动删除；写入采用临时文件原子替换，避免产生半成品文件。
- 上传阶段会校验真实图片内容，并启用 Pillow 解压炸弹防护（`Image.MAX_IMAGE_PIXELS`）；超大图、损坏图、不支持格式和超大处理结果均返回明确错误。
- 服务默认不提供用户鉴权和公网限流，适合本地或受信任内网使用。部署到公网前，请在 Nginx、Caddy 或 API 网关增加鉴权、HTTPS 和限流。

---

## 📄 相关文档

- [Pillow 官方文档](https://pillow.readthedocs.io/en/stable/)
- [FastAPI 官方文档](https://fastapi.tiangolo.com)
