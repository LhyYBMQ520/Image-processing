"""FastAPI 应用：页面路由 + 图像处理 API。"""
from __future__ import annotations

import logging
import math
import threading
import warnings
from contextlib import ExitStack, asynccontextmanager
from datetime import date
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from PIL import Image, ImageOps

from .processors.base import working_image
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
templates.env.globals["today"] = date.today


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
        if ext == "pdf":
            raise HTTPException(415, "PDF 仅支持导出下载，请上传图片")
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
                    if im.getexif().get(274) in (5, 6, 7, 8):
                        w, h = h, w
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
            "format": fmt, "url": _preview_url(fid, w, h), "size": len(data),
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


def _preview_url(fid: str, width: int, height: int) -> str:
    ext = fid.rsplit(".", 1)[-1]
    large_jpeg = (ext in ("jpeg", "jpg") and int(config.processing["preview_max_dimension"]) > 0
                  and width * height > int(config.processing["draft_threshold_pixels"]))
    if large_jpeg or ext in ("tiff", "tif", "jp2", "j2k", "psd", "cur"):
        return f"/preview/{fid}"
    return f"/files/{fid}"


@app.get("/preview/{fid}")
def preview_file(fid: str):
    path = storage.resolve(fid)
    if not path:
        raise HTTPException(404, "文件不存在或已过期")
    limit = int(config.processing["preview_max_dimension"])
    with process_sem, Image.open(path) as im:
        if limit > 0:
            im.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        result = working_image(ImageOps.exif_transpose(im))
        buf = BytesIO()
        result.save(buf, "PNG")
        return Response(buf.getvalue(), media_type="image/png")


def _prepare(im: Image.Image, tool: Tool) -> Image.Image:
    im.load()
    if tool.output_type == "info" or tool.id == "gif_frames":
        return im
    if tool.id == "convert" and getattr(im, "n_frames", 1) > 1:
        return im
    if im.getexif().get(274, 1) != 1:
        im = ImageOps.exif_transpose(im)
    if im.mode == "CMYK" or tool.category in ("filter", "enhance", "draw", "channels"):
        return working_image(im)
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

    try:
        with process_sem, ExitStack() as stack:
            images = [_prepare(stack.enter_context(Image.open(path)), tool) for path in paths]
            result = tool.apply(*images, params)
            return _save_output(tool, result)
    except HTTPException:
        raise
    except Image.DecompressionBombError:
        raise HTTPException(413, "图片像素过大，超出安全限制")
    except Image.UnidentifiedImageError:
        raise HTTPException(415, "无法识别的图片格式")
    except (ValueError, NotImplementedError) as e:
        raise HTTPException(400, str(e))
    except (OSError, SyntaxError) as e:
        raise HTTPException(400, f"图片处理失败：{e}")
    except Exception as e:
        logging.getLogger("uvicorn.error").exception("处理工具 %s 时出错", tool_id)
        raise HTTPException(500, f"处理出错：{e}")


def _save_output(tool: Tool, result):
    if tool.output_type == "info":
        return {"output_type": "info", "data": result}

    ext = "png"
    save_kwargs: dict = {}
    if isinstance(result, tuple):
        result, meta = result
        ext = meta.pop("ext", ext)
        save_kwargs = meta

    if not isinstance(result, Image.Image):
        logging.getLogger("uvicorn.error").error("工具 %s 返回了非图像结果", tool.id)
        raise HTTPException(500, "处理工具返回了无效结果")
    max_output_pixels = int(config.processing["max_output_pixels"])
    if result.width * result.height > max_output_pixels:
        raise HTTPException(413, f"处理结果超过 {max_output_pixels} 像素限制")

    if ext == "png" and result.mode in ("CMYK", "F", "I", "PA"):
        result = working_image(result)
    fid = storage.save_result(result, ext=ext, **save_kwargs)
    return {
        "output_type": "image",
        "id": fid,
        "ext": ext,
        "preview_url": None if ext == "pdf" else _preview_url(fid, *result.size),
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
        raise HTTPException(400, "部分处理结果不存在或已过期，请重新批量处理")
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
