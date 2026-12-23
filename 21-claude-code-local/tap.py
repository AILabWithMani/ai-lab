"""Record what Claude Code sends the model: a pass-through proxy that saves every request body.

    python3 tap.py 8093 http://127.0.0.1:8092 requests/    # then point ANTHROPIC_BASE_URL at :8093
Used for one capture run only, never for the scored runs.
"""
import http.client, http.server, json, pathlib, sys, time, urllib.parse

PORT, UP, OUT = int(sys.argv[1]), urllib.parse.urlparse(sys.argv[2]), pathlib.Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
n = 0


class Tap(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        global n
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        n += 1
        t0 = time.time()
        up = http.client.HTTPConnection(UP.hostname, UP.port, timeout=3600)
        hdr = {k: v for k, v in self.headers.items() if k.lower() not in ("host", "content-length")}
        up.request("POST", self.path, body, hdr)
        r = up.getresponse()
        self.send_response(r.status)
        for k, v in r.getheaders():
            if k.lower() not in ("transfer-encoding", "connection", "content-length"):
                self.send_header(k, v)
        self.send_header("Connection", "close")
        self.end_headers()
        first = None
        while chunk := r.read1(65536):
            first = first or time.time() - t0
            self.wfile.write(chunk); self.wfile.flush()
        (OUT / f"{n:03d}.json").write_text(json.dumps({"path": self.path, "first_byte_s": first,
                                                       "total_s": time.time() - t0, "body": json.loads(body or b"{}")}))

    def log_message(self, *a): pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Tap).serve_forever()
