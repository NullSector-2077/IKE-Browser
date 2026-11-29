import http.server, sys, os
D = os.path.dirname(os.path.abspath(__file__))
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split("?")[0].lstrip("/") or "probe.html"
        if os.environ.get("NPL_HDRLOG"):
            with open(os.environ["NPL_HDRLOG"], "a") as hl:
                hl.write("%s\t%s\t%s\t%s\t%s\n" % (p, self.headers.get("Accept-Language"), self.headers.get("Sec-CH-UA-Full-Version-List"),
                         self.headers.get("Sec-CH-UA-Platform-Version"), self.headers.get("Sec-Fetch-Dest")))
        if p == "collect-mod.mjs":
            body = open(os.path.join(D, "collect.js"), "rb").read() + b"\nself.nplCollect = nplCollect;\n"
        elif "/" in p or not os.path.isfile(os.path.join(D, p)):
            self.send_response(404); self.send_header("Content-Length", "0"); self.end_headers(); return
        else:
            body = open(os.path.join(D, p), "rb").read()
        t = "text/html; charset=utf-8" if p.endswith(".html") else "text/javascript"
        self.send_response(200); self.send_header("Content-Type", t); self.send_header("Cache-Control", "no-store")
        if t.startswith("text/html"): self.send_header("Accept-CH", "Sec-CH-UA-Full-Version-List, Sec-CH-UA-Platform-Version")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
http.server.ThreadingHTTPServer(("0.0.0.0", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), H).serve_forever()
