"""The I.K.E. Dark Engine on a level's badge whose colours its box gives (a site's users'
levels next to their nicknames, 2026-12-01): an inline SVG with no colour of its own,
a hexagon filled by a gradient defined in another SVG of the page, a thin ring and the
level's number in <text>, all three with no fill: the box (a span) gives the number its
white (fill: #fff) and the level its colour (color: the hexagon's hue). The engine's own
rule for SVGs drawn with no colour (the text's colour) was given to the svg itself and
cut the white the svg inherits from its box: the number took the level's colour, red on
a red hexagon. Real engine, local pages: a light page and a page dark by itself.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

HEXAGON = ("M43.7 2.9a12.7 12.7 0 0112.6 0l15.9 9.1 15.8 9a12.7 12.7 0 016.4 11.1L94.4 50l0 18a12.7 12.7 0 01-6.4 "
           "11l-15.8 9-15.9 9.1a12.7 12.7 0 01-12.6 0l-15.9-9.1-15.8-9a12.7 12.7 0 01-6.4-11L5.6 50l0-18a12.7 12.7 0 "
           "016.4-11.1l15.8-9 15.9-9.1z")
GRADIENTS = ('<svg class="defs" width="0" height="0" style="position:absolute"><defs>' + "".join(
    '<linearGradient id="lv-%s" x1=".5" y1="0" x2=".5" y2="1"><stop offset="0%%" stop-color="%s"/>'
    '<stop offset="100%%" stop-color="%s"/></linearGradient>' % g
    for g in (("red", "#fe3939", "#850000"), ("gold", "#ffc53a", "#b86e00"), ("violet", "#d94bff", "#6a00a8"),
              ("steel", "#9fb6d1", "#3d5a7c"))) + "</defs></svg>")


LEVELS = (("red", "82"), ("gold", "47"), ("violet", "63"), ("steel", "12"))
PAGE_SHAPE = {"red": (193.5, 28.5, 28.5), "gold": (219.5, 153.5, 29.0), "violet": (161.5, 37.5, 211.5),
              "steel": (110.0, 136.0, 166.5)}                           # the mean of each gradient's two stops


def badge(i, grad, number):
    return ('<span class="lv lv-%s" id="b%d"><svg viewBox="0 0 100 100"><path class="shape" fill="url(#lv-%s)" d="%s"/>'
            '<path class="ring" d="%s"/><text id="n%d" text-anchor="middle" font-size="51" x="50%%" y="50%%" dy="20">%s'
            '</text></svg></span>' % (grad, i, grad, HEXAGON, HEXAGON, i, number))


STYLE = """.lv{display:inline-block;position:relative;width:22px;height:22px;vertical-align:middle;fill:#fff;
      font-weight:700}.lv svg{width:100%;height:100%}.lv .ring{fill-opacity:0;stroke:#fff;stroke-opacity:.15;stroke-width:4}
      .lv-red{color:#ff1a1a}.lv-gold{color:#f59a00}.lv-violet{color:#d424ff}.lv-steel{color:#6687ad}
      li{list-style:none;margin:6px 0;display:flex;gap:6px;align-items:center}
      .wrap{fill:#222222}"""
LIST = ("<ul>" + "".join("<li>%s<span class='nick'>user%d</span></li>" % (badge(i, g, n), i) for i, (g, n) in
                         enumerate(LEVELS)) + "</ul>")
# what must stay as it was: an icon with no colour anywhere (the text's colour), an icon in a
# box whose fill the page gives (that fill, made light), a fill attribute, a part of its own colour
OTHERS = """<p id="t">Text of the page <svg id="bare" width="16" height="16" viewBox="0 0 16 16"><path id="barep"
      d="M2 2h12v12H2z"/></svg></p>
      <div class="wrap"><svg width="16" height="16" viewBox="0 0 16 16"><path id="wrapp" d="M2 2h12v12H2z"/></svg></div>
      <svg width="16" height="16" viewBox="0 0 16 16" fill="#1a7f37"><path id="attrp" d="M2 2h12v12H2z"/></svg>
      <svg width="16" height="16" viewBox="0 0 16 16"><g style="color:#0b5cad"><path id="ownp" d="M2 2h12v12H2z"/></g></svg>"""
PAGES = {
    "light": "<!doctype html><style>body{background:#fff;color:#222}" + STYLE + "</style>" + GRADIENTS + LIST + OTHERS,
    "dark": "<!doctype html><meta name='color-scheme' content='dark'><style>body{background:#18191b;color:#e6e6e6}"
            + STYLE + "</style>" + GRADIENTS + LIST,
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


READ = """function f(id){var e=document.getElementById(id);return e?getComputedStyle(e).fill:null;}
  var out={badges:[]};
  for(var i=0;i<4;i++){var b=document.getElementById('b'+i);
    out.badges.push({number:f('n'+i),box:getComputedStyle(b).color,
      ring:getComputedStyle(b.querySelector('.ring')).stroke,
      stops:[].map.call(document.querySelectorAll('#lv-'+b.className.split('lv-')[1]+' stop'),
        function(s){return getComputedStyle(s).stopColor;})});}
  out.bare=f('barep');out.text=document.getElementById('t')?getComputedStyle(document.getElementById('t')).color:null;
  out.wrap=f('wrapp');out.attr=f('attrp');out.own=f('ownp');
  out.ownColor=document.getElementById('ownp')?getComputedStyle(document.getElementById('ownp')).color:null;
  return out;"""

STEPS = JS + r'''
SITE = "__SITE__"
READ = __READ__

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    for name in ("light", "dark"):
        yield from load(view, SITE + "/" + name)
        yield 2500
        out[name] = json.loads((yield from js(view, "JSON.stringify((function(){" + READ + "})())")))
'''


def rgb(css):
    m = re.search(r"rgba?\((\d+), (\d+), (\d+)", css or "")
    return tuple(int(x) for x in m.groups()) if m else None


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c[0]) + 0.7152 * ch(c[1]) + 0.0722 * ch(c[2])


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def mean(cs):
    return tuple(sum(c[i] for c in cs) / len(cs) for i in range(3))


def test_level_badges(run_ike, site):
    out = run_ike(STEPS.replace("__SITE__", site).replace("__READ__", json.dumps(READ)),
                  settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=240)
    for name in ("light", "dark"):
        for b, (grad, _n) in zip(out[name]["badges"], LEVELS):
            b["box_name"] = grad
            number, shape = rgb(b["number"]), mean([rgb(s) for s in b["stops"]])
            # the number is white (or the engine's light text), never the level's colour
            assert number and lum(number) > 0.6, (name, b)
            assert number != rgb(b["box"]), (name, b)
            # readable on its hexagon about as the page drew it (white on the gradient's own colours;
            # the engine's white is a little softer, as for all white text). Before: 1:1, the level's colour
            assert contrast(number, shape) >= 0.75 * contrast((255, 255, 255), PAGE_SHAPE[b["box_name"]]), (name, b)
            assert lum(rgb(b["ring"])) > 0.6, (name, b)
    p = out["light"]
    assert lum(rgb(p["bare"])) > 0.4 and rgb(p["bare"]) == rgb(p["text"]), p   # no colour: the text's, light
    assert lum(rgb(p["wrap"])) > 0.4, p                                      # its box's fill, made light
    assert rgb(p["attr"]) and rgb(p["attr"])[1] > rgb(p["attr"])[0], p       # still green
    assert rgb(p["own"]) == rgb(p["ownColor"]), p                            # a part's own colour
