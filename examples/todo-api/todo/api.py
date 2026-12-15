"""Borda HTTP: traduz pedido em chamada de domínio e erro em status (R1, R4).

`App.handle` é puro (testável sem rede); `serve()` liga num http.server para testar à mão:
    python3 -m todo.api   # sobe em http://127.0.0.1:8000
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

from todo.domain import InvalidTask, TaskList


class App:
    def __init__(self):
        self.tasks = TaskList()

    def handle(self, method, path, raw_body):
        path = path.split("?", 1)[0].rstrip("/") or "/"
        if path != "/tasks":
            return 404, {"error": "not_found"}
        if method == "GET":
            return 200, [t.to_dict() for t in self.tasks.all()]
        if method == "POST":
            try:
                data = json.loads(raw_body or b"{}")
            except ValueError:
                return 400, {"error": "invalid_json"}
            if not isinstance(data, dict):
                return 400, {"error": "invalid_json"}
            try:
                return 201, self.tasks.add(data.get("title")).to_dict()
            except InvalidTask as e:
                return 400, {"error": e.code}
        return 405, {"error": "method_not_allowed"}


def serve(host="127.0.0.1", port=8000):
    app = App()

    class Handler(BaseHTTPRequestHandler):
        def _reply(self, method):
            size = int(self.headers.get("Content-Length") or 0)
            status, body = app.handle(method, self.path, self.rfile.read(size))
            payload = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            self._reply("GET")

        def do_POST(self):
            self._reply("POST")

    print(f"todo-api em http://{host}:{port}/tasks")
    HTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    serve()
