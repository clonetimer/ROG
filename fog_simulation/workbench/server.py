"""Run the FOG workbench on the local computer."""

import argparse
from dataclasses import fields
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from fog_simulation.config.config import FOGConfig
from fog_simulation.workbench.service import WorkbenchRunRequest, run_workbench_simulation


STATIC = Path(__file__).with_name("static")
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/workbench.css": ("workbench.css", "text/css; charset=utf-8"),
    "/workbench.js": ("workbench.js", "text/javascript; charset=utf-8"),
}
INPUTS = {field.name for field in fields(WorkbenchRunRequest)} - {"max_sample_count"}


class Handler(BaseHTTPRequestHandler):
    def send_body(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        asset = ASSETS.get(self.path)
        if asset is None:
            self.send_error(404)
            return
        name, content_type = asset
        self.send_body((STATIC / name).read_bytes(), content_type)

    def do_POST(self):
        if self.path != "/api/run":
            self.send_error(404)
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                raise ValueError("配置数据大小无效")
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict) or payload.keys() - INPUTS:
                raise ValueError("配置字段无效")
            result = run_workbench_simulation(WorkbenchRunRequest(**payload), FOGConfig())
            body = json.dumps(result, allow_nan=False).encode()
        except (ValueError, ArithmeticError, TypeError) as exc:
            body = json.dumps({"error": str(exc)}, ensure_ascii=False).encode()
            self.send_body(body, "application/json; charset=utf-8", 400)
            return
        self.send_body(body, "application/json; charset=utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"ROG 工作台 http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
