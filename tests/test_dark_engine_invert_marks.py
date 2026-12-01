"""The I.K.E. Dark Engine and Dark Reader's invert rules (the speed study of 1.1.37).

The lists invert some sites' logos and icons, written for the site as it was drawn
then (a dark logo on a light bar). A site that draws the same element light on its
own dark bar (a shop's logo cut from a sprite: white letters on a navy bar) got it
inverted to black on the dark page. An element an invert rule reaches is now looked
at once: a light drawing on transparency keeps its own colours; a dark one, and a
light picture that fills its box, are inverted as the list says. Real engine, local
pages, a rule of the lists given for the test's own address.
"""

import json
import struct
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS


def png(w, h, pixel):
    """An RGBA PNG; pixel(x, y) -> (r, g, b, a)."""
    raw = b"".join(b"\0" + b"".join(bytes(pixel(x, y)) for x in range(w)) for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def sprite(x, y):
    """40 x 60: a white mark on transparency (rows 0-19), a black one (20-39), a light
    panel that fills its part (40-59); the marks as letters, every other column."""
    if y >= 40:
        return (244, 244, 244, 255)
    if (x // 4) % 2:
        return (0, 0, 0, 0)
    return (255, 255, 255, 255) if y < 20 else (0, 0, 0, 255)


FILES = {
    "sprite.png": ("image/png", png(40, 60, sprite)),
    "page": ("text/html", b"""<!doctype html><style>body{margin:0;background:#fff;color:#111}
      .bar{background:#132;padding:10px}
      .mk{display:inline-block;width:40px;height:20px;background-image:url(sprite.png);background-repeat:no-repeat}
      #light{background-position:0 0}#dark{background-position:0 -20px}#panel{background-position:0 -40px}
    </style><div class="bar"><span id="light" class="mk"></span><span id="dark" class="mk"></span>
    <span id="panel" class="mk"></span></div><p>Text</p>"""),
}


@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            f = FILES.get(self.path.strip("/").split("?")[0])
            if f is None:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", f[0])
            self.send_header("Content-Length", str(len(f[1])))
            self.end_headers()
            self.wfile.write(f[1])

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


STEPS = JS + r'''
SITE = "__SITE__"

def steps(ike, qapp, out):
    from ike import darkfixes
    data = dict(darkfixes.bundled())
    data["fixes"] = [{"url": ["127.0.0.1:*"], "invert": [".mk"]}] + list(data["fixes"])
    darkfixes.reset()
    darkfixes._data = data
    out["fix"] = darkfixes.fix_for(SITE + "/page").get("invert")
    view = ike.windows[0].current_view()
    yield 500
    yield from load(view, SITE + "/page")
    yield 3000
    read = ("JSON.stringify((function(){function f(i){return getComputedStyle(document.getElementById(i)).filter;}"
            "return {light:f('light'),dark:f('dark'),panel:f('panel')}})())")
    out["dark"] = json.loads((yield from js(view, read)))
    out["printed"] = json.loads((yield from js(view, "dispatchEvent(new Event('beforeprint'));" + read)))
    yield 300
    out["after"] = json.loads((yield from js(view, "dispatchEvent(new Event('afterprint'));" + read)))
    yield 3000
    out["again"] = json.loads((yield from js(view, read)))
'''


def test_invert_rules_spare_light_marks(run_ike, site):
    out = run_ike(STEPS.replace("__SITE__", site),
                  settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=180)
    assert out["fix"] and ".mk" in out["fix"], out
    p = out["dark"]
    assert p["light"] == "none", p                      # white letters on transparency: kept white
    assert "invert" in p["dark"], p                      # black letters: inverted, as the list says
    assert "invert" in p["panel"], p                     # a light panel filling its box: inverted too
    p = out["printed"]                                   # everything given back for printing
    assert p == {"light": "none", "dark": "none", "panel": "none"}, p
    p = out["again"]                                     # and the same once the page is dark again
    assert p["light"] == "none" and "invert" in p["dark"] and "invert" in p["panel"], out
