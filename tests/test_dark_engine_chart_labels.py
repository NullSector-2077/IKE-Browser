"""The I.K.E. Dark Engine on a chart's labels drawn in SVG (2026-12-01): a tooltip that a
chart library draws when the mouse moves over the chart, a box (a path with a fill
attribute) drawn just before its <text>, both in the chart's own large SVG. The box was
mapped as a mark's colour (as an icon's is): a dark tooltip turned light under its text
made light, a white one stayed white under its text made light; unreadable both ways.
The box is now mapped as a background. What must stay as it was: a legend's symbol next
to its text (a mark), a badge's shape in a small SVG (plates()), a chart's lines.
Real engine, local pages.
"""

import json
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

BOX = "M 3.5 0.5 L 118.5 0.5 C 121.5 0.5 121.5 0.5 121.5 3.5 L 121.5 66.5 C 121.5 69.5 121.5 69.5 118.5 69.5 " \
      "L 3.5 69.5 C 0.5 69.5 0.5 69.5 0.5 66.5 L 0.5 3.5 C 0.5 0.5 0.5 0.5 3.5 0.5"


def page(bg, fg, box, text, dot):
    return """<!doctype html><style>body{background:%s;color:%s;margin:20px}</style>
    <svg id="chart" width="780" height="300" viewBox="0 0 780 300">
      <path id="line" fill="none" stroke="#6366f1" stroke-width="2" d="M0 200 L200 120 L400 160 L780 60"/>
      <g id="legend" transform="translate(600,10)"><path id="sym" fill="#6366f1" d="M0 0h12v12H0z"/>
        <text id="legtext" x="18" y="11" style="fill:%s">All</text></g>
    </svg>
    <svg id="badge" width="34" height="38" viewBox="0 0 34 38"><path id="hex" fill="#f4bb2e" d="M17 0L34 9.5V28.5L17 38L0 28.5V9.5Z"/>
      <text id="num" x="17" y="24" text-anchor="middle" font-size="15" font-weight="700" fill="#fff">20</text></svg>
    <script>
    // drawn as the mouse comes: a group, its box, then its text (as chart libraries do)
    setTimeout(function () {
      var NS = 'http://www.w3.org/2000/svg', g = document.createElementNS(NS, 'g');
      g.setAttribute('transform', 'translate(220,55)');
      var t = document.createElementNS(NS, 'text');
      t.setAttribute('x', '8'); t.setAttribute('y', '20');
      t.setAttribute('style', 'color:%s;font-size:11px;fill:%s');
      t.id = 'tiptext';
      t.innerHTML = '<tspan x="8" dy="0">Tuesday, Nov 24</tspan><tspan x="8" dy="15" id="dot" style="fill:%s">●</tspan>' +
        '<tspan dx="3" style="font-weight:bold">All: $1 674 724</tspan>';
      g.appendChild(t);
      document.getElementById('chart').appendChild(g);
      var b = document.createElementNS(NS, 'path');
      b.id = 'tipbox'; b.setAttribute('fill', '%s'); b.setAttribute('stroke', '#334155'); b.setAttribute('d', '%s');
      g.insertBefore(b, t);
    }, 900);
    </script>""" % (bg, fg, fg, text, text, dot, box, BOX)


PAGES = {
    "dark": page("#0f172a", "#e2e8f0", "#1e293b", "rgb(248, 250, 252)", "#6366f1"),   # a dark page's dark tooltip
    "light": page("#ffffff", "#222222", "#ffffff", "#333333", "#6366f1"),             # a light page's white tooltip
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


READ = """function s(id){var e=document.getElementById(id);return e?getComputedStyle(e):null;}
  return {box:s('tipbox')&&s('tipbox').fill, text:s('tiptext')&&s('tiptext').fill, sym:s('sym').fill,
          legtext:s('legtext').fill, hex:s('hex').fill, num:s('num').fill, line:s('line').stroke,
          body:getComputedStyle(document.body).backgroundColor};"""

STEPS = JS + r'''
SITE = "__SITE__"
READ = __READ__

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    for name in ("dark", "light"):
        yield from load(view, SITE + "/" + name)
        yield 3000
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


def test_chart_labels(run_ike, site):
    out = run_ike(STEPS.replace("__SITE__", site).replace("__READ__", json.dumps(READ)),
                  settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=240)
    for name in ("dark", "light"):
        p = out[name]
        box, text = rgb(p["box"]), rgb(p["text"])
        assert box and text, (name, p)
        assert lum(box) < 0.1, (name, p)                          # the tooltip's box is a dark background
        assert lum(text) > 0.5 and contrast(text, box) >= 7, (name, p)   # its text reads on it
        assert rgb(p["sym"])[2] > rgb(p["sym"])[0] and lum(rgb(p["sym"])) > 0.08, (name, p)  # the legend's symbol: still the series' colour
        assert lum(rgb(p["legtext"])) > 0.5, (name, p)
        assert lum(rgb(p["hex"])) > 0.3, (name, p)                 # a badge's shape is not made a dark background
        assert contrast(rgb(p["num"]), rgb(p["hex"])) >= 1.6, (name, p)  # as before: white on gold, as the page drew it
