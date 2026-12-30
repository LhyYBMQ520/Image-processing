"""临时文件存储 + 后台自动清理过期文件。"""
from __future__ import annotations

import re
import threading
import time
import uuid
import zipfile
from io import BytesIO
from pathlib import Path

from PIL import Image

_ID_RE = re.compile(r"^[a-f0-9]{32}\.[a-z0-9]{1,8}$")

MIME = {
    "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
    "gif": "image/gif", "webp": "image/webp", "bmp": "image/bmp",
    "tif": "image/tiff", "tiff": "image/tiff", "ico": "image/x-icon",
    "cur": "image/x-icon", "avif": "image/avif", "jp2": "image/jp2",
    "j2k": "image/jp2", "pdf": "application/pdf", "psd": "image/vnd.adobe.photoshop",
    "zip": "application/zip",
}


class Storage:
    def __init__(self, root: Path, ttl_seconds: int, cleanup_interval: int) -> None:
        self.root = Path(root)
        self.uploads = self.root / "uploads"
        self.results = self.root / "results"
        for d in (self.uploads, self.results):
            d.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl_seconds
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._loop, args=(cleanup_interval,), daemon=True
        )

    def start(self) -> None:
        self._thread.start()

    def _loop(self, interval: int) -> None:
        while not self._stop.wait(interval):
            try:
                self.cleanup()
            except Exception:  # noqa: BLE001
                pass

    def cleanup(self) -> int:
        """删除超过 TTL 的文件，返回删除数量。"""
        now = time.time()
        removed = 0
        for d in (self.uploads, self.results):
            for f in d.iterdir():
                try:
                    if f.is_file() and now - f.stat().st_mtime > self.ttl:
                        f.unlink()
                        removed += 1
                except OSError:
                    pass
        return removed

    # ---- 保存 ----
    @staticmethod
    def _write_bytes_atomic(directory: Path, fid: str, data: bytes) -> None:
        target = directory / fid
        temporary = directory / f".{uuid.uuid4().hex}.tmp"
        try:
            temporary.write_bytes(data)
            temporary.replace(target)
        finally:
            if temporary.exists():
                temporary.unlink(missing_ok=True)

    def save_upload(self, data: bytes, original_name: str) -> str:
        ext = Path(original_name).suffix.lstrip(".").lower() or "img"
        ext = "jpeg" if ext == "jpg" else ext
        fid = f"{uuid.uuid4().hex}.{ext}"
        self._write_bytes_atomic(self.uploads, fid, data)
        return fid

    def save_result(self, im: Image.Image, ext: str = "png", **save_kwargs) -> str:
        ext = ext.lstrip(".").lower() or "png"
        ext = "jpeg" if ext == "jpg" else ext
        fid = f"{uuid.uuid4().hex}.{ext}"
        temporary = self.results / f".{uuid.uuid4().hex}.{ext}"
        try:
            im.save(temporary, **save_kwargs)
            temporary.replace(self.results / fid)
        finally:
            if temporary.exists():
                temporary.unlink(missing_ok=True)
        return fid

    def save_result_bytes(self, data: bytes, ext: str) -> str:
        fid = f"{uuid.uuid4().hex}.{ext}"
        self._write_bytes_atomic(self.results, fid, data)
        return fid

    # ---- 解析 ----
    def resolve(self, fid: str) -> Path | None:
        if not _ID_RE.match(fid or ""):
            return None
        for d in (self.results, self.uploads):
            p = d / fid
            if p.exists():
                return p
        return None

    def mime(self, fid: str) -> str:
        ext = fid.rsplit(".", 1)[-1].lower()
        return MIME.get(ext, "application/octet-stream")

    def resolve_result(self, fid: str) -> Path | None:
        if not _ID_RE.match(fid or ""):
            return None
        path = self.results / fid
        return path if path.is_file() else None

    def make_zip(self, ids: list[str]) -> str | None:
        """把多个结果文件打包为 zip，返回 zip 的文件 id。"""
        buf = BytesIO()
        included = set()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for fid in ids:
                p = self.resolve_result(fid)
                if not p:
                    return None
                if fid not in included:
                    try:
                        z.write(p, arcname=p.name)
                    except FileNotFoundError:
                        return None
                    included.add(fid)
        return self.save_result_bytes(buf.getvalue(), "zip") if included else None
