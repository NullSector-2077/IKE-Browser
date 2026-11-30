"""No white flash while a page arrives (the owner, 2026-11-30: "whatever the site and the mode,
never a white flash before it loads; at most a dark grey one"). A dark site whose style comes
late, left for from a page of another site (a new renderer), was white for 20-30 ms in light
mode before it painted: the colour behind a page that is not made dark is now dark grey while
it arrives (webview.py), and a page with no background of its own (the browser's white) gets
its white back at its first frame (shields.py, BACKDROP_JS).

The window is photographed every few milliseconds from the click until the page has drawn
itself; a photograph more than a third near white is a white one."""

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

STYLE = b"html,body{background:#111;color:#ddd;margin:0}"
BODY = b"<body><h1>A dark site</h1>" + b"<p>Dark text page.</p>" * 30 + b"</body></html>"
PAGES = {
    "/start": b"<!doctype html><style>body{background:#202020;color:#ccc}</style><p>Start</p>",
    "/dark-css": b"<!doctype html><html><head><link rel=stylesheet href=/slow.css></head>" + BODY,
    "/plain": b"<!doctype html><html><head><title>plain</title></head><body><h1>A light page</h1>"
              + b"<p>Black on the browser's white.</p>" * 30 + b"</body></html>",
}


@pytest.fixture
def sites():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/dark-stream":                 # its <head> first, its style 0.6 s later
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"<!doctype html><html><head><title>dark</title>" + b" " * 2048)
                self.wfile.flush()
                time.sleep(0.6)
                self.wfile.write(b"<style>" + STYLE + b"</style></head>" + BODY)
                return
            if self.path == "/slow.css":
                time.sleep(0.6)
                data, ctype = STYLE, "text/css"
            elif self.path in PAGES:
                data, ctype = PAGES[self.path], "text/html; charset=utf-8"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srvs = []
    for host in ("127.0.0.1", "localhost"):
        s = ThreadingHTTPServer((host, 0), H)
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        srvs.append(s)
    yield ["http://%s:%d" % (h, s.server_address[1]) for h, s in zip(("127.0.0.1", "localhost"), srvs)]
    for s in srvs:
        s.shutdown()


STEPS = r'''
import time
from PyQt6.QtCore import QUrl
START = "__START__"
TARGETS = __TARGETS__

def white(img):
    n = hit = 0
    for y in range(8, img.height(), max(1, img.height() // 16)):
        for x in range(8, img.width(), max(1, img.width() // 16)):
            c = img.pixelColor(x, y)
            n += 1
            hit += c.red() > 200 and c.green() > 200 and c.blue() > 200
    return hit / max(1, n)

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    for name, url in TARGETS:
        done = {}
        f = lambda ok: done.setdefault("ok", ok)
        view.page().loadFinished.connect(f)
        view.load(QUrl(START))
        for _ in range(200):
            if "ok" in done:
                break
            yield 20
        view.page().loadFinished.disconnect(f)
        yield 500
        t0 = time.monotonic()
        view.load(QUrl(url))
        shots = []
        while time.monotonic() - t0 < 2.0:
            shots.append(round(white(view.grab().toImage()), 2))
            yield 8
        out[name] = {"shots": shots, "backdrop": view.page().backgroundColor().name()}
'''


@pytest.mark.parametrize("mode", ["light", "dark-site-left-light"])
def test_no_white_flash_while_a_page_arrives(run_ike, sites, mode):
    start, here = sites[0] + "/start", sites[1]
    targets = [("stream", here + "/dark-stream"), ("css", here + "/dark-css"), ("plain", here + "/plain")]
    settings = {"dark_mode": "off" if mode == "light" else "on", "dark_engine": "ike"}
    if mode != "light":
        settings["dark_exclude"] = ["localhost"]
    out = run_ike(STEPS.replace("__START__", start).replace("__TARGETS__", json.dumps(targets)),
                  settings=settings, timeout=240)
    for name in ("stream", "css"):                            # a dark site: never a white frame
        assert max(out[name]["shots"]) < 0.34, (name, out[name])
    plain = out["plain"]                                      # a page counting on the browser's white
    assert plain["shots"][-1] > 0.6 and plain["backdrop"] == "#ffffff", plain
