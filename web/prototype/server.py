"""本体与网页交互原型的本地服务器。只用 Python 标准库，不访问外网。

    python web/prototype/server.py            # 打开 http://127.0.0.1:8765
"""

from __future__ import annotations

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from service import BadRequest, DeviceService

HERE = Path(__file__).resolve().parent
STATIC = HERE / "static"
TYPES = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".js": "text/javascript; charset=utf-8"}
MAX_BODY = 64 * 1024


class Handler(BaseHTTPRequestHandler):
    server_version = "RecordCompanionPrototype"
    protocol_version = "HTTP/1.1"
    timeout = 30

    @property
    def service(self) -> DeviceService:
        return self.server.service

    def _send(self, status, body: bytes, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # 只允许本机资源：页面一旦引用外网文件就会直接失败
        self.send_header("Content-Security-Policy", "default-src 'self'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, value):
        self._send(status, json.dumps(value, ensure_ascii=False).encode(),
                   "application/json; charset=utf-8")

    def _reject(self, status, message):
        self.close_connection = True      # 请求体可能还没读完
        self._json(status, {"ok": False, "error": "BAD_REQUEST", "message": message})

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            self._json(200, self.service.state())
            return
        name = "index.html" if path == "/" else path.lstrip("/")
        files = {f.name: f for f in STATIC.iterdir() if f.suffix in TYPES}
        if name in files:
            self._send(200, files[name].read_bytes(), TYPES[files[name].suffix])
        else:
            self._reject(404, "没有这个页面")

    def do_POST(self):
        # 要求 JSON 类型，其他网站的普通表单无法跨站触发命令
        if self.headers.get_content_type() != "application/json":
            self._reject(415, "只接受 application/json")
            return
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            self._reject(413, "请求大小无效")
            return
        try:
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict):
                raise BadRequest("请求必须是 JSON 对象")
            if self.path == "/api/command":
                reply = self.service.command(body.get("command"), body.get("request_id"),
                                             body.get("args"))
            elif self.path == "/api/simulate":
                reply = self.service.simulate(body.get("event"), body.get("args"))
            else:
                self._reject(404, "没有这个接口")
                return
        except ValueError as error:       # 含 BadRequest、JSON 与编码错误
            self._reject(400, str(error))
            return
        self._json(200, reply)

    def log_message(self, *args):
        pass


def make_server(store_path, host="127.0.0.1", port=8765):
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    server.service = DeviceService(store_path)
    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1",
                        help="默认只允许本机；填 0.0.0.0 可让同一局域网的手机打开（没有登录保护）")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--store", type=Path, default=HERE / ".runtime" / "store.json")
    parser.add_argument("--reset", action="store_true", help="清空上次保存，恢复演示内容")
    args = parser.parse_args()
    args.store.parent.mkdir(parents=True, exist_ok=True)
    if args.reset:
        args.store.unlink(missing_ok=True)
    server = make_server(args.store, args.host, args.port)
    print(f"打开 http://{args.host}:{args.port}  （Ctrl+C 退出）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
