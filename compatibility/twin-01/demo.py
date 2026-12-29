"""Run the pristine app and the reconstructed client on a loopback-only test server."""
import argparse
import base64
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import os
import shutil
import subprocess
import sys
import tempfile
import threading

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
sys.path.insert(0, str(PROJECT / "bootstrap"))
import catalog

MODEL = json.loads((HERE / "model.json").read_text(encoding="utf8"))
CONTROL = MODEL["control"]
ORIGINAL = PROJECT / "bootstrap" / "originals" / CONTROL["source"]


def validate():
    catalog.verify()
    item = next(x for x in catalog.APPS if x["id"] == CONTROL["application"])
    source = catalog.SOURCES[item["source"]]
    if (item["source"] != CONTROL["source"] or source["sha"] != CONTROL["revision"]
            or set(op["source"] for op in MODEL["operations"].values()) - set(source["originals"])):
        raise ValueError("Control or operation sources changed. Review the model.")


def reply_bytes(question):
    # Only replay the stored response bodies, never a recorded request or URL.
    example = {"How to search and book rentals?": "default", "/partial": "error"}.get(question)
    if example:
        har = ORIGINAL / "tests/e2e/hars" / f"{example}-chat-response-stream.har"
        stored = json.loads(har.read_bytes())["log"]["entries"][0]["response"]["content"]
        if stored.get("encoding") == "base64":
            return base64.b64decode(stored["text"])
        return stored["text"].encode()
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in events(question)).encode()


def events(question):
    if question == "/filter":
        return [{"choices": [{"finish_reason": "content_filter", "delta": {}}]}]
    if question == "/error":
        return [{"error": True, "statusCode": 503, "message": "Synthetic outage"}]
    chunks = {
        "What is the refund policy?": ["Returns ", "are accepted."],
        "Is there a deadline?": ["Within ", "one month."],
        "¿Hay ayuda?": ["Sí, ", "en español."],
    }.get(question, ["Local ", "reply."])
    return [{"choices": [{"delta": {"content": part}}]} for part in chunks]


class Local(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, mime, content):
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                         "base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        if self.headers.get("Host") != self.server.address:
            return self.send_error(400)
        path = self.path.split("?")[0]
        if path not in self.server.resources:
            return self.send_error(404)
        self.respond(*self.server.resources[path])

    def do_POST(self):
        if self.path != "/fixture/chat" or self.headers.get("Host") != self.server.address:
            return self.send_error(404)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 250000 or self.headers.get_content_type() != "application/json":
                return self.send_error(400)
            data = json.loads(self.rfile.read(length))
            question = data["messages"][-1]["content"]
            payload = reply_bytes(question)
        except (ValueError, IndexError, TypeError, KeyError):
            return self.send_error(400)
        self.respond("application/x-ndjson", payload)


def resources(dist):
    mime = {".html": "text/html", ".js": "text/javascript", ".svg": "image/svg+xml",
            ".json": "application/json", ".css": "text/css"}
    routes = {"/": HERE / "compare.html", "/original/": dist / "index.html", "/twin/": HERE / "index.html"}
    for f in ("model.json", "engine.js", "panel.js", "format.js"):
        routes["/twin/" + f] = HERE / f
    for f in (dist / "assets").iterdir():
        routes["/assets/" + f.name] = f
    return {path: (mime[file.suffix], file.read_bytes()) for path, file in routes.items()}


@contextmanager
def lab(port=0):
    validate()
    with tempfile.TemporaryDirectory(prefix="learn-control-") as folder:
        work = Path(folder) / "app"
        shutil.copytree(ORIGINAL, work)
        env = {k: v for k, v in os.environ.items()
               if k.upper() in {"PATH", "HOME", "USERPROFILE", "TMP", "TEMP", "TMPDIR",
                                "SYSTEMROOT", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY", "NODE_EXTRA_CA_CERTS"}}
        env["BACKEND_URI"] = "/fixture"
        npm = shutil.which("npm")
        if not npm:
            raise RuntimeError("Install Node.js and npm")
        for command in (["ci", "--ignore-scripts", "--no-audit", "--no-fund"],
                        ["--ignore-scripts", "run", "build"]):
            subprocess.run([npm, *command], cwd=work, env=env, check=True, timeout=300, stdout=sys.stderr)
        validate()
        with ThreadingHTTPServer(("127.0.0.1", port), Local) as server:
            server.address = f"127.0.0.1:{server.server_port}"
            server.resources = resources(work / "dist")
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                yield "http://" + server.address
            finally:
                server.shutdown()
                thread.join()
                validate()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        with lab(args.port) as url:
            print(f"Open {url}/ in your browser. Use synthetic input only. Ctrl+C stops the demo.", flush=True)
            threading.Event().wait()
    except KeyboardInterrupt:
        pass
