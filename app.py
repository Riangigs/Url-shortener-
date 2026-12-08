"""URL Shortener - a tiny web service using only the Python standard library."""
import json
import secrets
import sqlite3
import string
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

ALPHABET = string.ascii_letters + string.digits

PAGE = """<!doctype html><meta charset=utf-8><title>URL Shortener</title>
<body style="font-family:sans-serif;max-width:480px;margin:3rem auto">
<h1>URL Shortener</h1>
<input id=u placeholder="https://example.com/very/long/link" style="width:100%;padding:8px">
<button onclick="go()" style="margin-top:8px;padding:8px 16px">Shorten</button>
<p id=out></p>
<script>
async function go(){
  const r=await fetch('/shorten',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({url:document.getElementById('u').value})});
  const d=await r.json();
  document.getElementById('out').innerHTML=r.ok?'<a href="'+d.short_url+'">'+d.short_url+'</a>':'Error: '+d.error;
}
</script></body>"""


class Store:
    def __init__(self, path=":memory:"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.execute(
            "CREATE TABLE IF NOT EXISTS links (code TEXT PRIMARY KEY, url TEXT NOT NULL, hits INTEGER DEFAULT 0)"
        )

    def create(self, url):
        for _ in range(10):
            code = "".join(secrets.choice(ALPHABET) for _ in range(6))
            try:
                self.conn.execute("INSERT INTO links (code, url) VALUES (?,?)", (code, url))
                self.conn.commit()
                return code
            except sqlite3.IntegrityError:
                continue
        raise RuntimeError("Could not generate unique code")

    def resolve(self, code):
        row = self.conn.execute("SELECT url FROM links WHERE code=?", (code,)).fetchone()
        if row:
            self.conn.execute("UPDATE links SET hits = hits + 1 WHERE code=?", (code,))
            self.conn.commit()
            return row[0]
        return None

    def stats(self, code):
        row = self.conn.execute("SELECT url, hits FROM links WHERE code=?", (code,)).fetchone()
        return {"url": row[0], "hits": row[1]} if row else None


def valid_url(u):
    p = urlparse(u)
    return p.scheme in ("http", "https") and bool(p.netloc)


def make_handler(store):
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, ctype="application/json", headers=None):
            data = body if isinstance(body, bytes) else body.encode()
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/":
                return self._send(200, PAGE, "text/html")
            if path.startswith("/stats/"):
                s = store.stats(path[7:])
                return self._send(200, json.dumps(s)) if s else self._send(404, '{"error":"not found"}')
            url = store.resolve(path.lstrip("/"))
            if url:
                return self._send(302, "", headers={"Location": url})
            self._send(404, '{"error":"not found"}')

        def do_POST(self):
            if self.path != "/shorten":
                return self._send(404, '{"error":"not found"}')
            try:
                length = int(self.headers.get("Content-Length", 0))
                url = json.loads(self.rfile.read(length)).get("url", "").strip()
            except (ValueError, AttributeError):
                return self._send(400, '{"error":"invalid JSON"}')
            if not valid_url(url):
                return self._send(400, '{"error":"URL must start with http:// or https://"}')
            code = store.create(url)
            host = self.headers.get("Host", "localhost")
            self._send(201, json.dumps({"code": code, "short_url": f"http://{host}/{code}"}))

        def log_message(self, *a):
            pass

    return Handler


def make_server(port=8000, db=":memory:"):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler(Store(db)))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    srv = make_server(port, "links.db")
    print(f"Running on http://127.0.0.1:{port}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
