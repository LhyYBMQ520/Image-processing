"""FastAPI 应用：页面路由 + 图像处理 API。"""
from __future__ import annotations

import logging
import math
import threading
import warnings
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image
from pydantic import BaseModel, Field

from .config import config
from .storage import Storage
from .tools import get_tool, all_categories, all_tools
from .schema import Tool

ROOT = Path(__file__).resolve().parent.parent

storage = Storage(
    root=ROOT / config.storage["dir"],
    ttl_seconds=int(config.storage["file_ttl_seconds"]),
    cleanup_interval=int(config.storage["cleanup_interval_seconds"]),
)

_max_concurrent = int(config.processing["max_concurrent"])
if _max_concurrent <= 0:
    _max_concurrent = max(1, (__import__("os").cpu_count() or 4))
process_sem = threading.Semaphore(_max_concurrent)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Image.MAX_IMAGE_PIXELS = int(config.processing["max_image_pixels"])
    storage.start()
    yield
    storage._stop.set()


app = FastAPI(
    title="Pillow 图像处理工具箱",
    lifespan=lifespan,
    docs_url=None,    # 关闭自带 Swagger UI，让 /docs 指向自定义文档页
    redoc_url=None,   # 关闭 ReDoc
)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")
templates = Jinja2Templates(directory=ROOT / "templates")


# ---------------- 请求模型 ----------------
class ProcessRequest(BaseModel):
    files: list[str] = Field(default_factory=list)
    params: dict = Field(default_factory=dict)


class ZipRequest(BaseModel):
    files: list[str] = Field(default_factory=list)


# ---------------- 页面 ----------------
@app.get("/")
def page_index(request: Request):
    return templates.TemplateResponse(request, "index.html")


@app.get("/tools")
def page_tools(request: Request):
    return templates.TemplateResponse(request, "tools.html")


@app.get("/tool/{tool_id}")
def page_tool(request: Request, tool_id: str):
    return templates.TemplateResponse(request, "tool.html", {"tool_id": tool_id})


@app.get("/docs")
def page_docs(request: Request):
    return templates.TemplateResponse(request, "docs.html")


@app.get("/about")
def page_about(request: Request):
    return templates.TemplateResponse(request, "about.html")


# ---------------- API ----------------
@app.get("/api/categories")
def api_categories():
    return {"categories": all_categories()}


@app.get("/api/tools")
def api_tools():
    return {"categories": all_categories(), "tools": all_tools()}


@app.post("/api/upload")
async def api_upload(files: list[UploadFile] = File(...)):
    max_bytes = int(config.storage["max_upload_size_mb"]) * 1024 * 1024
    max_files = int(config.storage["max_upload_files"])
    max_total_bytes = int(config.storage["max_total_upload_size_mb"]) * 1024 * 1024
    allowed = set(config.upload["allowed_formats"])
    if len(files) > max_files:
        raise HTTPException(413, f"单次最多上传 {max_files} 个文件")

    total_bytes = 0
    validated: list[tuple[str, bytes, int, int, str | None]] = []
    for f in files:
        name = f.filename or "upload.png"
        data = await f.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise HTTPException(413, f"「{name}」超过 {config.storage['max_upload_size_mb']}MB 大小限制")
        total_bytes += len(data)
        if total_bytes > max_total_bytes:
            raise HTTPException(413, f"单次上传总大小不能超过 {config.storage['max_total_upload_size_mb']}MB")
        ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
        if ext not in allowed:
            raise HTTPException(415, f"不支持的文件格式 .{ext or '(无扩展名)'}")
        try:
            # Verify before persisting so malformed uploads never leave orphaned files.
            with warnings.catch_warnings():
                warnings.simplefilter("error", Image.DecompressionBombWarning)
                with Image.open(BytesIO(data)) as probe:
                    probe.verify()
                with Image.open(BytesIO(data)) as im:
                    w, h = im.size
                    fmt = im.format
        except (Image.DecompressionBombError, Image.DecompressionBombWarning):
            raise HTTPException(413, f"「{name}」像素过大，超出安全限制")
        except Exception:  # noqa: BLE001
            raise HTTPException(400, f"「{name}」不是有效图片或文件已损坏")
        validated.append((name, data, w, h, fmt))

    result = []
    for name, data, w, h, fmt in validated:
        fid = storage.save_upload(data, name)
        result.append({
            "id": fid, "name": name, "width": w, "height": h,
            "format": fmt, "url": f"/files/{fid}", "size": len(data),
        })
    return {"files": result}


def _coerce(tool: Tool, params: dict) -> dict:
    if not isinstance(params, dict):
        raise HTTPException(422, "参数必须是对象")
    out: dict = {}
    for p in tool.params:
        v = params.get(p.key, p.default)
        if p.type in ("slider", "number"):
            try:
                value = float(v)
            except (TypeError, ValueError):
                raise HTTPException(422, f"参数「{p.label}」必须是数字")
            if not math.isfinite(value):
                raise HTTPException(422, f"参数「{p.label}」必须是有限数字")
            if p.min is not None and value < p.min:
                raise HTTPException(422, f"参数「{p.label}」不能小于 {p.min}")
            if p.max is not None and value > p.max:
                raise HTTPException(422, f"参数「{p.label}」不能大于 {p.max}")
            out[p.key] = value
        elif p.type == "bool":
            if isinstance(v, bool):
                out[p.key] = v
            else:
                out[p.key] = str(v).lower() in ("true", "1", "on", "yes")
        elif p.type == "text":
            value = "" if v is None else str(v)
            if len(value) > int(config.processing["max_text_length"]):
                raise HTTPException(422, f"参数「{p.label}」长度不能超过 {config.processing['max_text_length']}")
            out[p.key] = value
        elif p.type == "select":
            allowed = {
                str(option["value"] if isinstance(option, dict) else option)
                for option in (p.options or [])
            }
            if allowed and str(v) not in allowed:
                raise HTTPException(422, f"参数「{p.label}」取值无效")
            out[p.key] = v
        else:
            out[p.key] = v
    return out


def _open_image(path: Path) -> Image.Image:
    im = Image.open(path)
    # 大图预览优化：JPEG / JPEG2000 用 Draft 分块加载，降低解码分辨率
    threshold = int(config.processing["draft_threshold_pixels"])
    preview = int(config.processing["preview_max_dimension"])
    if preview > 0 and im.width * im.height > threshold and im.format in ("JPEG", "JPEG2000"):
        try:
            im.draft("RGB", (preview, preview))
        except Exception:  # noqa: BLE001
            pass
    im.load()
    return im


@app.post("/api/process/{tool_id}")
def api_process(tool_id: str, req: ProcessRequest):
    tool = get_tool(tool_id)
    if tool is None:
        raise HTTPException(404, "工具不存在")
    params = _coerce(tool, req.params)

    need = 2 if tool.multi_input else 1
    if len(req.files) < need:
        msg = "此工具需要上传两张图片" if tool.multi_input else "请先上传图片"
        raise HTTPException(400, msg)

    paths = []
    for fid in req.files[:need]:
        p = storage.resolve(fid)
        if p is None:
            raise HTTPException(400, "文件不存在或已过期，请重新上传")
        paths.append(p)

    process_sem.acquire()
    try:
        try:
            if tool.multi_input:
                im1 = _open_image(paths[0])
                im2 = _open_image(paths[1])
                result = tool.apply(im1, im2, params)
            else:
                im = _open_image(paths[0])
                result = tool.apply(im, params)
        except Image.DecompressionBombError:
            raise HTTPException(413, "图片像素过大，超出安全限制")
        except Image.UnidentifiedImageError:
            raise HTTPException(415, "无法识别的图片格式")
        except ValueError as e:
            raise HTTPException(400, str(e))
        except (OSError, SyntaxError) as e:
            raise HTTPException(400, f"图片处理失败：{e}")
        except Exception as e:  # noqa: BLE001 - 兜底，避免裸 500
            logging.getLogger("uvicorn.error").exception("处理工具 %s 时出错", tool_id)
            raise HTTPException(500, f"处理出错：{e}")
    finally:
        process_sem.release()

    if tool.output_type == "info":
        return {"output_type": "info", "data": result}

    ext = "png"
    save_kwargs: dict = {}
    if isinstance(result, tuple):
        result, meta = result
        ext = meta.pop("ext", ext)
        save_kwargs = meta

    if not isinstance(result, Image.Image):
        logging.getLogger("uvicorn.error").error("工具 %s 返回了非图像结果", tool_id)
        raise HTTPException(500, "处理工具返回了无效结果")
    max_output_pixels = int(config.processing["max_output_pixels"])
    if result.width * result.height > max_output_pixels:
        raise HTTPException(413, f"处理结果超过 {max_output_pixels} 像素限制")

    fid = storage.save_result(result, ext=ext, **save_kwargs)
    return {
        "output_type": "image",
        "id": fid,
        "ext": ext,
        "preview_url": f"/files/{fid}",
        "download_url": f"/files/{fid}?download=1",
        "width": result.width,
        "height": result.height,
    }


@app.post("/api/zip")
def api_zip(req: ZipRequest):
    if not req.files:
        raise HTTPException(400, "没有可打包的文件")
    fid = storage.make_zip(req.files)
    if fid is None:
        raise HTTPException(400, "没有有效的处理结果可打包")
    return {"url": f"/files/{fid}", "download_url": f"/files/{fid}?download=1&name=results.zip"}


@app.get("/files/{fid}")
def serve_file(fid: str, download: int = 0, name: str = ""):
    path = storage.resolve(fid)
    if path is None:
        raise HTTPException(404, "文件不存在或已过期")
    media = storage.mime(fid)
    if download:
        safe_name = (name or fid).replace("\\", "_").replace("/", "_")
        return FileResponse(path, media_type=media, filename=safe_name)
    return FileResponse(path, media_type=media)
