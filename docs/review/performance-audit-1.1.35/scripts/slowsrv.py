import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query); time.sleep(float(q.get("d", ["5"])[0]))
        body = b"#bn{display:block!important}"
        self.send_response(200); self.send_header("Content-Type", "text/css"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
ThreadingHTTPServer(("127.0.0.1", 8001), H).serve_forever()
