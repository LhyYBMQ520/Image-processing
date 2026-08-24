"""配置加载：首次启动生成 config.toml，之后读取用户配置并合并默认值。"""
from __future__ import annotations

import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.toml"

_DEFAULTS: dict = {
    "server": {"host": "::", "port": 8000, "reload": False},
    "storage": {
        "dir": "storage",
        "max_upload_size_mb": 30,
        "max_upload_files": 20,
        "max_total_upload_size_mb": 100,
        "file_ttl_seconds": 300,
        "cleanup_interval_seconds": 60,
    },
    "processing": {
        "max_image_pixels": 89478485,
        "draft_threshold_pixels": 4000000,
        "preview_max_dimension": 2400,
        "max_concurrent": 0,
        "max_output_pixels": 89478485,
        "max_text_length": 1000,
    },
    "upload": {
        "allowed_formats": [
            "jpg", "jpeg", "png", "gif", "webp", "bmp", "tiff", "tif",
            "ico", "cur", "avif", "jp2", "j2k", "pdf", "psd",
        ],
    },
}

_DEFAULT_CONFIG_TEXT = """# ============================================================
#  Pillow 图像处理工具箱 - 配置文件
#  所有可调项集中在这里，改完重启服务生效
# ============================================================

[server]
host = "::"                # 监听地址；"::" = IPv6/IPv4 双栈，0.0.0.0 = 仅 IPv4，127.0.0.1 = 仅本机
port = 8000               # 监听端口
reload = false            # 开发时设为 true 可热重载

[storage]
dir = "storage"                     # 临时文件根目录
max_upload_size_mb = 30             # 单张上传大小上限 (MB)
max_upload_files = 20               # 单次请求最多上传文件数
max_total_upload_size_mb = 100      # 单次请求上传总大小上限 (MB)
file_ttl_seconds = 300              # 文件保留时长 (秒)，超时自动清理
cleanup_interval_seconds = 60       # 清理任务执行间隔 (秒)

[processing]
max_image_pixels = 89478485         # Pillow 解压炸弹阈值 (约 8947 万像素)
draft_threshold_pixels = 4000000    # 超过该像素数的 JPEG 预览时启用 Draft 分块加载
preview_max_dimension = 2400        # 处理前对超大型图先降采样的最长边 (0 关闭)
max_concurrent = 0                  # 同时处理的最大任务数，0 = 自动取 CPU 核数
max_output_pixels = 89478485        # 单次处理允许的最大输出像素数
max_text_length = 1000              # 文本类参数最大字符数

[upload]
# 允许上传的图片扩展名
allowed_formats = ["jpg", "jpeg", "png", "gif", "webp", "bmp", "tiff", "tif", "ico", "cur", "avif", "jp2", "j2k", "pdf", "psd"]
"""


def _ensure_config_file() -> None:
    if CONFIG_PATH.exists():
        return
    try:
        # Exclusive creation avoids overwriting a file created by another worker.
        # 使用系统默认换行：Windows 写入 CRLF，Linux/macOS 写入 LF。
        with CONFIG_PATH.open("x", encoding="utf-8") as stream:
            stream.write(_DEFAULT_CONFIG_TEXT)
    except FileExistsError:
        pass
    except OSError as exc:
        print(f"[config] 无法生成 config.toml，将使用内置默认值：{exc}")


def _deep_merge(base: dict, override: dict) -> dict:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


class _Config:
    def __init__(self) -> None:
        data = _DEFAULTS
        _ensure_config_file()
        if CONFIG_PATH.exists():
            try:
                loaded = tomllib.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                data = _deep_merge(_DEFAULTS, loaded)
            except Exception as exc:  # noqa: BLE001
                print(f"[config] 读取 config.toml 失败，已回退默认值：{exc}")
        self._data = data

    def get(self, dotted: str, default=None):
        node = self._data
        for part in dotted.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    @property
    def server(self) -> dict:
        return self._data["server"]

    @property
    def storage(self) -> dict:
        return self._data["storage"]

    @property
    def processing(self) -> dict:
        return self._data["processing"]

    @property
    def upload(self) -> dict:
        return self._data["upload"]


config = _Config()
