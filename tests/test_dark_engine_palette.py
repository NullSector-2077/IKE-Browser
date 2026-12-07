"""The I.K.E. Dark Engine on a site's whole palette of colour variables, repeated in many
of its rules (the speed study of 1.1.37: The Guardian, about 560 colours in each of 60
rules; the engine wrote every one with its own setProperty, three times over, and the
cost grew with the square: 10 s before the page painted).

- Such a rule is made again once, at its place (one parse): the colours are mapped
  exactly as before (background, text and border uses), a later rule of the page that
  sets the same variable still wins, a variable that is not a colour is left alone.
- Printing (the engine stopped, everything given back) shows the page's own colours,
  and after it the page is dark again.
- 40 rules of 400 colours each: the engine's work stays well under the time the single
  writes took (measured: 1.1.37 several times slower than the bound, this version a
  fraction of it).
Real engine, local pages.
"""

import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS


def palette(n, sel):
    out = []
    for i in range(n):
        v = 255 - (i * 37) % 120 if i % 3 else (i * 53) % 90       # light and dark colours, mixed
        v = {0: 255, 1: 17}.get(i, v)                                # --c0 white (a background), --c1 dark (text)
        out.append("--c%d:rgb(%d,%d,%d)" % (i, v, v, v if i < 2 else min(255, v + 6)))
    return sel + "{--gap:4px;--scale:1 1 1;" + ";".join(out) + "}"


SMALL = palette(200, ".theme")
PAGES = {
    "palette": """<!doctype html><style>body{margin:0;background:#fff;color:#111}
      %s
      .theme.override{--c3:rgb(230,40,40)}
      .box{background-color:var(--c0);color:var(--c1);border:3px solid var(--c1);height:60px;margin-bottom:4px}
      .red{background-color:var(--c3);height:30px}
      .gap{margin-top:var(--gap)}
    </style><div class="theme override"><div id="box" class="box">Palette text</div>
    <div id="red" class="red"></div><div id="gap" class="gap">gap</div></div>""" % SMALL,
    "many": "<!doctype html><style>body{margin:0;background:#fff;color:#111}" +
            "".join(palette(400, ".t%d" % k) for k in range(40)) +
            ".box{background-color:var(--c0);color:var(--c1);height:40px}</style>" +
            "".join('<div class="t%d"><div id="b%d" class="box">Rule %d</div></div>' % (k, k, k) for k in range(40)),
}


@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = PAGES.get(self.path.strip("/").split("?")[0])
            if body is None:
                self.send_error(404)
                return
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


STEPS = JS + r'''
SITE = "__SITE__"

def stats(view):
    from PyQt6.QtWebEngineCore import QWebEngineScript
    box = {}
    view.page().runJavaScript("JSON.stringify(window.__ikeDEStats || null)",
                              QWebEngineScript.ScriptWorldId.ApplicationWorld, lambda r: box.setdefault("r", r))
    for _ in range(200):
        if "r" in box:
            break
        yield 20
    return json.loads(box.get("r") or "null")

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    yield from load(view, SITE + "/palette")
    yield 2500
    read = ("JSON.stringify((function(){function s(i){return getComputedStyle(document.getElementById(i));}"
            "return {bg:s('box').backgroundColor,color:s('box').color,border:s('box').borderTopColor,"
            "red:s('red').backgroundColor,gap:s('gap').marginTop}})())")
    out["dark"] = json.loads((yield from js(view, read)))
    out["dark_stats"] = yield from stats(view)
    out["printed"] = json.loads((yield from js(view, "dispatchEvent(new Event('beforeprint'));" + read)))
    yield 300
    out["after"] = json.loads((yield from js(view, "dispatchEvent(new Event('afterprint'));" + read)))
    yield from load(view, SITE + "/many")
    yield 3000
    out["many"] = json.loads((yield from js(view, "JSON.stringify((function(){var o=[];for(var k=0;k<40;k++){"
                                                  "var s=getComputedStyle(document.getElementById('b'+k));"
                                                  "o.push([s.backgroundColor,s.color]);}return o;})())")))
    out["many_stats"] = yield from stats(view)
'''


def rgb(css):
    m = re.search(r"rgba?\((\d+), (\d+), (\d+)", css or "")
    return tuple(int(x) for x in m.groups()) if m else None


def light(css):
    c = rgb(css)
    return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255


def test_palette_of_variables(run_ike, site, slower):
    out = run_ike(STEPS.replace("__SITE__", site),
                  settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=240)
    p = out["dark"]
    # --c0 is light (a background: made dark), --c1 dark (text: made light; a border: mid-grey and lighter)
    assert light(p["bg"]) < 0.3 and light(p["color"]) > 0.6 and light(p["border"]) > 0.35, p
    red = rgb(p["red"])
    assert red[0] > red[1] + 40, p                 # the page's later rule still wins: a red, darkened
    assert p["gap"] == "4px", p                    # not a colour: untouched
    assert (out["dark_stats"] or {}).get("bulk", 0) >= 1, out["dark_stats"]
    p = out["printed"]                             # everything given back
    assert rgb(p["bg"]) == (255, 255, 255) and light(p["color"]) < 0.2, p
    assert rgb(p["red"]) == (230, 40, 40), p
    p = out["after"]
    assert light(p["bg"]) < 0.3 and light(p["color"]) > 0.6, p
    for bg, fg in out["many"]:
        assert light(bg) < 0.3 and light(fg) > 0.6, out["many"]
    st = out["many_stats"]
    assert st["bulk"] >= 40, st
    # 40 rules of 400 colours (1,200 declarations each once mapped): the single writes took
    # seconds, the rules made again a small part of it
    slower("40 rules of 400 colours, ms", st["ms"], 1500)
