"""Review test server: logs request headers, optional response headers via query (?h=Name:Value;;Name2:Value2)."""
import http.server, sys, os, urllib.parse, json
D = os.path.dirname(os.path.abspath(__file__)); P = "/work/npl/probe"
LOG = os.environ.get("RLOG", "/work/review/req.log")
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def _log(self):
        with open(LOG, "a") as f:
            f.write(json.dumps({"port": self.server.server_port, "m": self.command, "p": self.path, "al": self.headers.get("Accept-Language"),
                                "dest": self.headers.get("Sec-Fetch-Dest"), "up": self.headers.get("Upgrade"),
                                "fvl": self.headers.get("Sec-CH-UA-Full-Version-List"), "ua": (self.headers.get("User-Agent") or "")[-40:]}) + "\n")
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", self.headers.get("Origin") or "*")
        self.send_header("Access-Control-Allow-Headers", "x-test, content-type")
        self.send_header("Access-Control-Allow-Credentials", "true")
    def do_OPTIONS(self):
        self._log(); self.send_response(204); self._cors(); self.send_header("Content-Length", "0"); self.end_headers()
    def do_POST(self):
        self._log(); n = int(self.headers.get("Content-Length") or 0); self.rfile.read(n)
        self.send_response(200); self._cors(); self.send_header("Content-Length", "2"); self.end_headers(); self.wfile.write(b"ok")
    def do_GET(self):
        self._log()
        u = urllib.parse.urlsplit(self.path); q = urllib.parse.parse_qs(u.query); p = u.path.lstrip("/") or "index.html"
        if self.headers.get("Upgrade"):
            self.send_response(400); self.send_header("Content-Length", "0"); self.end_headers(); return
        if p == "echo":
            body = json.dumps({"al": self.headers.get("Accept-Language")}).encode(); t = "application/json"
        else:
            f = None
            for d in (D + "/www", P):
                if "/" not in p and os.path.isfile(os.path.join(d, p)): f = os.path.join(d, p); break
            if p == "collect-mod.mjs": body = open(P + "/collect.js", "rb").read() + b"\nself.nplCollect = nplCollect;\n"
            elif not f:
                self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
            else: body = open(f, "rb").read()
            t = "text/html; charset=utf-8" if p.endswith(".html") else "text/javascript"
        self.send_response(200); self.send_header("Content-Type", t); self.send_header("Cache-Control", "no-store"); self._cors()
        for hv in (q.get("h") or []):
            for one in hv.split(";;"):
                k, _, v = one.partition(":"); self.send_header(k, v)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
