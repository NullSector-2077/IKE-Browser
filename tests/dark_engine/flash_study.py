"""The colours shown while a page arrives (the owner, 2026-11-30: "never a white flash before a
page loads, whatever the mode; at most a dark grey one"). Not part of the automatic tests.

A page of one site is left for a page of another (a new renderer), the window photographed
every few milliseconds from the click until the new page has drawn itself; each photograph is
reduced to the share of its pixels that are near white. Pages: a dark site whose style arrives
late (its <head> streamed slowly, or its style sheet slow), a light site with no background of
its own (the browser's white), a light site with its own white background.

    REVIEW_OUT=DIR IKE_TEST_APP=. python3 -m pytest -q tests/dark_engine/flash_study.py
"""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

OUT = Path(os.environ.get("REVIEW_OUT", "/tmp/ike-flash"))

DARK_HEAD = b"<!doctype html><html><head><title>dark</title>"
DARK_REST = (b"<style>html,body{background:#111;color:#ddd;margin:0}</style></head><body><h1>A dark site</h1>"
             + b"<p>Dark text page.</p>" * 40 + b"</body></html>")
PAGES = {
    "/start": b"<!doctype html><style>body{background:#202020;color:#ccc}</style><p>Start</p>",
    "/dark-css": b"<!doctype html><html><head><link rel=stylesheet href=/slow.css></head><body><h1>A dark site</h1>"
                 + b"<p>Dark text page.</p>" * 40 + b"</body></html>",
    "/light-plain": b"<!doctype html><html><head><title>plain</title></head><body><h1>A light page</h1>"
                    + b"<p>Black on the browser's white.</p>" * 40 + b"</body></html>",
    "/light-own": b"<!doctype html><html><head><style>body{background:#fff;color:#222}</style></head><body><h1>Light</h1>"
                  + b"<p>Its own white.</p>" * 40 + b"</body></html>",
}


def _servers():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/dark-stream":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(DARK_HEAD + b" " * 2048)
                self.wfile.flush()
                time.sleep(0.8)
                self.wfile.write(DARK_REST)
                return
            if path == "/slow.css":
                time.sleep(0.8)
                data, ctype = b"html,body{background:#111;color:#ddd;margin:0}", "text/css"
            elif path in PAGES:
                data, ctype = PAGES[path], "text/html; charset=utf-8"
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
    return ["http://%s:%d" % (h, s.server_address[1]) for h, s in zip(("127.0.0.1", "localhost"), srvs)], srvs


STEPS = r'''
import json, time
from PyQt6.QtCore import QUrl
START = "__START__"
TARGETS = __TARGETS__

def white(img):
    w, h = img.width(), img.height()
    n = hit = 0
    for y in range(8, h, max(1, h // 24)):
        for x in range(8, w, max(1, w // 32)):
            c = img.pixelColor(x, y)
            n += 1
            if c.red() > 200 and c.green() > 200 and c.blue() > 200:
                hit += 1
    return round(hit / n, 3)

def grey(img):
    c = img.pixelColor(img.width() - 10, img.height() - 10)
    return [c.red(), c.green(), c.blue()]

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
        yield 600
        done = {}
        view.page().loadFinished.connect(f)
        t0 = time.monotonic()
        view.load(QUrl(url))
        shots = []
        while time.monotonic() - t0 < 3.0:
            img = view.grab().toImage()
            shots.append([round((time.monotonic() - t0) * 1000), white(img), grey(img)])
            yield 8
        view.page().loadFinished.disconnect(f)
        out[name] = shots
'''


@pytest.mark.parametrize("mode", ["light", "dark", "dark-excluded"])
def test_flash(run_ike, tmp_path, mode):
    from conftest import screen
    (other, here), srvs = _servers()
    try:
        targets = [("dark-stream", here + "/dark-stream"), ("dark-css", here + "/dark-css"),
                   ("light-plain", here + "/light-plain"), ("light-own", here + "/light-own")]
        settings = {"dark_mode": "off" if mode == "light" else "on", "dark_engine": "ike"}
        if mode == "dark-excluded":
            settings["dark_exclude"] = ["localhost"]
        script = STEPS.replace("__START__", other + "/start").replace("__TARGETS__", json.dumps(targets))
        out = run_ike(script, settings=settings, timeout=300, env=screen(tmp_path, 800, 500), internal_errors=True)
        out.pop("_stderr", None)
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / ("flash-%s-%s.json" % (os.environ.get("REVIEW_NAME", "run"), mode))).write_text(json.dumps(out), "utf-8")
    finally:
        for s in srvs:
            s.shutdown()
