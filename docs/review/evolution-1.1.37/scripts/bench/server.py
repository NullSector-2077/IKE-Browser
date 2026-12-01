#!/usr/bin/env python3
"""Static server for the benchmark pages (Speedometer 3.1 and the study's own
pages) that also records the results the pages POST to /result.
usage: server.py ROOT PORT RESULTS.jsonl"""
import functools
import http.server
import json
import sys
import time

ROOT, PORT, OUT = sys.argv[1], int(sys.argv[2]), sys.argv[3]


class H(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n).decode("utf-8", "replace")
        try:
            data = json.loads(body)
        except ValueError:
            data = {"raw": body}
        data["at"] = time.time()
        with open(OUT, "a") as f:
            f.write(json.dumps(data) + "\n")
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"ok")

    def do_GET(self):
        if "/pages/" in self.path and ".html" in self.path:
            with open(OUT, "a") as f:
                f.write(json.dumps({"get": self.path, "at": time.time()}) + "\n")
        super().do_GET()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(H, directory=ROOT)).serve_forever()
