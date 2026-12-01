#!/usr/bin/env python3
"""HSTS as a cross-site identifier, local study. Port 80 (http) and 443 (https)
for every *.test name. https://a.test/write?bits=1011 makes the page load
https://bN.t.test/set for each 1 bit; that answer carries
Strict-Transport-Security. http://b.test/read then loads http://bN.t.test/probe
for every N: a probe that arrives over https (upgraded by the browser's
remembered HSTS) reads 1. Log: one JSON line per request (scheme, host, path).
usage (as root): hsts_server.py CERTDIR LOG"""
import http.server
import json
import ssl
import sys
import threading
import urllib.parse

CERTDIR, LOG = sys.argv[1], sys.argv[2]
N = 8
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")


def make(scheme):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            host = (self.headers.get("Host") or "").split(":")[0]
            with open(LOG, "a") as f:
                f.write(json.dumps({"scheme": scheme, "host": host, "path": u.path, "q": u.query}) + "\n")
            extra = []
            if u.path == "/write":
                bits = dict(urllib.parse.parse_qsl(u.query)).get("bits", "")
                body = "<!doctype html><title>write</title>" + "".join(
                    "<img src='https://b%d.t.test/set'>" % i for i, b in enumerate(bits) if b == "1")
                kind = "text/html"
            elif u.path == "/read":
                body = "<!doctype html><title>read</title>" + "".join(
                    "<img src='http://b%d.t.test/probe'>" % i for i in range(N))
                kind = "text/html"
            else:
                body, kind = PNG, "image/png"
                if u.path == "/set" and scheme == "https":
                    extra.append(("Strict-Transport-Security", "max-age=3600"))
            data = body.encode() if isinstance(body, str) else body
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    return H


plain = http.server.ThreadingHTTPServer(("127.0.0.1", 80), make("http"))
secure = http.server.ThreadingHTTPServer(("127.0.0.1", 443), make("https"))
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain(CERTDIR + "/server.crt", CERTDIR + "/server.key")
secure.socket = ctx.wrap_socket(secure.socket, server_side=True)
threading.Thread(target=plain.serve_forever, daemon=True).start()
secure.serve_forever()
