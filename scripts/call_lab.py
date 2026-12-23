"""Local call page: talk to the agent yourself, or let a scripted caller run a test.

python scripts/call_lab.py   then open http://localhost:8765
The Bolna key stays in this process; the browser only gets a one-call session.
"""
import hashlib, json, subprocess, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import bolna

CACHE = bolna.ROOT / ".tts"
CACHE.mkdir(exist_ok=True)


def speech(text):
    out = CACHE / (hashlib.sha1(text.encode()).hexdigest() + ".wav")
    if not out.exists():
        src = out.with_suffix(".txt")
        src.write_text(text, encoding="utf-8")
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(bolna.ROOT / "scripts/tts.ps1"),
                        "-TextFile", str(src), "-Out", str(out)], check=True, timeout=60)
    return out.read_bytes()


class Handler(BaseHTTPRequestHandler):
    def send(self, body, kind, code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/":
            self.send((bolna.ROOT / "web/lab.html").read_bytes(), "text/html; charset=utf-8")
        elif u.path == "/scenarios.json":
            self.send((bolna.ROOT / "tests/scenarios.json").read_bytes(), "application/json")
        elif u.path == "/accounts.json":
            self.send((bolna.ROOT / "page_accounts.json").read_bytes(), "application/json")
        elif u.path == "/tts":
            self.send(speech(urllib.parse.parse_qs(u.query)["text"][0][:500]), "audio/wav")
        else:
            self.send(b"not found", "text/plain", 404)

    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        if u.path != "/api/bolna-session" or self.headers.get("Origin") != "http://localhost:8765":
            return self.send(b"{}", "application/json", 403)
        agent = bolna.agent_file("broken" in u.query).read_text().strip()
        try:
            self.send(json.dumps(bolna.call("POST", "/web-call/session", {"agent_id": agent, "user_data": {"timezone": "Asia/Kolkata"}})).encode(), "application/json")
        except SystemExit as e:
            self.send(json.dumps({"error": str(e)}).encode(), "application/json", 502)

    def log_message(self, *a):
        pass


print("open http://localhost:8765", flush=True)
ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
