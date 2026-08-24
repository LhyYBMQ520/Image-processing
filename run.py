"""启动脚本：python run.py

在 Windows 上，Python 的 AF_INET6 socket 默认 IPV6_V6ONLY=1，导致 uvicorn
以 host="::" 监听时只能接受 IPv6、无法接受 IPv4。这里通过继承
uvicorn.config.Config 重写 bind_socket，在 bind 之前关闭 IPV6_V6ONLY，
实现 IPv4/IPv6 双栈监听（同时保留 reload / workers 能力）。
"""
import logging
import socket

from uvicorn.config import Config as UvicornConfig
from uvicorn.server import Server
from uvicorn.supervisors import ChangeReload, Multiprocess

from app.config import config

logger = logging.getLogger("uvicorn.error")


class DualStackConfig(UvicornConfig):
    """在绑定前关闭 IPV6_V6ONLY，让 host="::" 同时接受 IPv4 与 IPv6。"""

    def bind_socket(self) -> socket.socket:
        host = self.host or ""
        ipv6 = ":" in host and not host.startswith("[")
        if ipv6:
            sock = socket.socket(socket.AF_INET6)
            try:
                sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
            except OSError:  # 平台不支持时忽略，退化为仅 IPv6
                pass
            addr = f"[{host}]:{self.port}"
        else:
            sock = socket.socket(socket.AF_INET)
            addr = f"{host or '0.0.0.0'}:{self.port}"
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, self.port))
        sock.set_inheritable(True)
        logger.info("Uvicorn running on http://%s (Press CTRL+C to quit)", addr)
        return sock


def main() -> None:
    srv = config.server
    uv_config = DualStackConfig(
        "app.main:app",
        host=srv.get("host", "::"),
        port=int(srv.get("port", 8000)),
        reload=bool(srv.get("reload", False)),
    )

    if not (uv_config.reload or uv_config.workers > 1):
        uv_config.load()

    server = Server(config=uv_config)

    try:
        if uv_config.should_reload:
            sock = uv_config.bind_socket()
            ChangeReload(uv_config, target=server.run, sockets=[sock]).run()
        elif uv_config.workers > 1:
            sock = uv_config.bind_socket()
            Multiprocess(uv_config, sockets=[sock]).run()
        else:
            # 常规路径：uvicorn 默认用 loop.create_server 自行建 socket，
            # 会绕过 bind_socket 的 V6ONLY 设置，故这里预建双栈 socket 再传入。
            sock = uv_config.bind_socket()
            server.run(sockets=[sock])
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
