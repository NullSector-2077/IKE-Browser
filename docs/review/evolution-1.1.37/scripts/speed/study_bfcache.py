"""Study: back/forward cache in I.K.E. (QWebEngineSettings.BackForwardCacheEnabled)."""
import http.server
import os
import sys
import threading

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), *[".."] * 5, "tests"))
from conftest import *  # noqa

HITS = []
PAGE = (b"<!doctype html><title>%s</title><style>body{font:16px sans-serif}</style><h1>%s</h1>"
        + b"".join(b"<p>paragraph %d lorem ipsum dolor sit amet</p><img src='/img%d.png?%s' width=20 height=20>" % (i, i, b"%s") for i in range(40))
        + b"<script>for(let i=0;i<200000;i++){Math.sqrt(i)}</script>")

@pytest.fixture
def server():
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            HITS.append(self.path)
            if self.path.startswith("/img"):
                body, kind = b"\x89PNG\r\n\x1a\n", "image/png"
            else:
                n = self.path.strip("/").split("?")[0].encode() or b"a"
                body, kind = PAGE.replace(b"%s", n), "text/html"
            self.send_response(200); self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store" if os.environ.get("NOSTORE") else "max-age=0")
            self.end_headers(); self.wfile.write(body)
        def log_message(self, *a): pass
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=h.serve_forever, daemon=True).start()
    yield h.server_address[1]
    h.shutdown()

@pytest.mark.parametrize("bf", [False, True])
def test_back(run_ike, server, bf):
    HITS.clear()
    out = run_ike("""
        import time
        from PyQt6.QtWebEngineCore import QWebEngineSettings as S
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            v = win.add_tab("http://127.0.0.1:%(p)d/a")
            v.page().profile().settings().setAttribute(S.WebAttribute.BackForwardCacheEnabled, %(bf)s)
            yield 2500
            v.page().runJavaScript("window.MARK=42")
            yield 300
            res = []
            for k in range(5):
                v.load(__import__('PyQt6.QtCore', fromlist=['QUrl']).QUrl("http://127.0.0.1:%(p)d/b%%d" %% k))
                yield 1500
                t = time.perf_counter(); done = {}
                v.loadFinished.connect(lambda ok, d=done: d.setdefault("t", time.perf_counter()))
                v.back()
                for _ in range(400):
                    if "t" in done: break
                    yield 5
                yield 300
                r = {}
                v.page().runJavaScript("window.MARK||0", 0, lambda x: r.setdefault("m", x))
                for _ in range(100):
                    if "m" in r: break
                    yield 10
                res.append([round((done.get("t", 0) - t) * 1000, 1), r.get("m")])
                yield 300
            out["res"] = res
            out["blocked"] = dict(getattr(ike.shields, "counts", {}) or {}) if hasattr(ike, "shields") else None
    """ % {"p": server, "bf": bf})
    print("BF", bf, out["res"], "page hits:", len([h for h in HITS if not h.startswith("/img")]), "all hits:", len(HITS))


@pytest.mark.parametrize("bf", [False, True])
def test_memory(run_ike, server, bf):
    env = {"QTWEBENGINE_CHROMIUM_FLAGS": "--no-sandbox \"--host-resolver-rules=MAP *.test 127.0.0.1\" " + os.environ.get("BFX", ""),
           "http_proxy": "", "HTTP_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}
    out = run_ike("""
        import os, time
        from PyQt6.QtCore import QUrl
        from PyQt6.QtWebEngineCore import QWebEngineSettings as S
        def pss():
            me = os.getpid(); kids = {me}; changed = True
            stats = {}
            for d in os.listdir('/proc'):
                if d.isdigit():
                    try: stats[int(d)] = int(open('/proc/%%s/stat' %% d).read().rsplit(')',1)[1].split()[1])
                    except Exception: pass
            while changed:
                changed = False
                for p, pp in stats.items():
                    if pp in kids and p not in kids: kids.add(p); changed = True
            tot = 0
            for p in kids:
                try:
                    for l in open('/proc/%%d/smaps_rollup' %% p):
                        if l.startswith('Pss:'): tot += int(l.split()[1])
                except Exception: pass
            return tot // 1024, len(kids)
        def steps(ike, qapp, out):
            yield 300
            win = ike.windows[0]
            v = win.add_tab("http://s0.test:%(p)d/a")
            v.page().profile().settings().setAttribute(S.WebAttribute.BackForwardCacheEnabled, %(bf)s)
            yield 3000
            out["start"] = pss()
            for k in range(1, 9):
                v.load(QUrl("http://s%%d.test:%(p)d/p%%d" %% (k, k)))
                yield 2500
            yield 3000
            out["after8"] = pss()
            t = time.perf_counter()
            for k in range(3):
                v.back(); yield 800
            out["after_back"] = pss()
    """ % {"p": server, "bf": bf}, env=env, settings={"https_only": False})
    print("MEM BF", bf, out)
