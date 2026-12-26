"""Serve the Attack Lab page on your own computer. Python standard library only.

Run:  python -m attack_lab.server      then open  http://127.0.0.1:8000
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .presets import PRESETS
from .runner import CUSTOMERS, run_attack

PAGE = Path(__file__).with_name("page.html")
MAX_BODY = 100_000  # bytes. A form is small.


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, payload):
        self._send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        if self.path == "/":
            self._send(200, PAGE.read_bytes() if PAGE.exists() else b"Page not built yet.", "text/html; charset=utf-8")
        elif self.path == "/api/setup":
            self._json(200, {"presets": PRESETS, "customers": CUSTOMERS})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/api/attack":
            return self._json(404, {"error": "not found"})
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_BODY:
            return self._json(413, {"error": "too big"})
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            result = run_attack(
                message=str(body.get("message", "")),
                customer_id=str(body.get("customer_id", "")),
                leads=body.get("leads") or [],
                manager_says_yes=bool(body.get("manager_says_yes", False)),
            )
        except (ValueError, TypeError, AttributeError) as problem:
            return self._json(400, {"error": f"bad request: {problem}"})
        self._json(200, result)

    def log_message(self, format, *args):
        pass  # keep the terminal quiet


def main(port=8000):
    # 127.0.0.1 means only this computer can reach the page.
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Attack Lab is running. Open http://127.0.0.1:{port} in your browser. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
