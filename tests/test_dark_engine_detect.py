"""The I.K.E. Dark Engine leaves alone a page that says it is dark already (its
class or theme attribute; color-scheme and Dark Reader's lists are tested
elsewhere); since the review of 1.1.34 (the owner, 2026-11-29) a dark page that
says nothing is made dark as any page, and stays dark and readable. A light page
that only has dark parts is darkened. A page left alone still gets the dark
scheme for what the engine draws there (its scrollbars and controls). Real
engine, local pages."""

import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

TEXT = "<p id='t'>" + "Some text of the page. " * 30 + "</p>"
DARK_CSS = ("body{background:#121212;color:#ddd;margin:0;min-height:100vh}main{padding:20px}"
            ".card{background:#1e1e1e;color:#eee;padding:12px;margin:8px 0}a{color:#8ab4f8}")
PAGES = {
    # dark by its own style sheet, nothing declared
    # dark by its own style sheet, and it says so (the class "dark" of Tailwind and many others)
    "/dark-class": ("<!doctype html><html class='dark'><title>dark</title><style>%s</style><main><div class='card'>"
                    "Card</div>%s<a href='#'>link</a></main>" % (DARK_CSS, TEXT), "text/html"),
    "/dark-plain": ("<!doctype html><title>dark</title><style>%s</style><main><div class='card'>Card</div>%s"
                    "<a href='#'>link</a></main>" % (DARK_CSS, TEXT), "text/html"),
    # the same, its style sheet arriving late (the page is judged once it is there)
    "/dark-late": ("<!doctype html><title>dark late</title><link rel='stylesheet' href='/slow-dark.css'>"
                   "<main><div class='card'>Card</div>%s</main>" % TEXT, "text/html"),
    "/slow-dark.css": (DARK_CSS, "text/css"),
    "/arriving": ("", "text/html"),               # sent slowly by the handler below
    "/shop.css": ("body{background:#fff;color:#111;margin:0}.top{background:#fff;height:60px}", "text/css"),
    # a light page with a dark header: darkened
    "/light-header": ("<!doctype html><title>light</title><style>body{background:#fff;color:#222;margin:0}"
                      "header{background:#222;color:#fff;height:90px}</style><header>Site</header><main>%s</main>"
                      % TEXT, "text/html"),
    # a dark page frame with large white content cards: darkened (the reader sees white)
    "/dark-light-cards": ("<!doctype html><title>cards</title><style>body{background:#111;color:#eee;margin:0}"
                          ".sheet{background:#fff;color:#222;margin:30px;min-height:90vh}</style>"
                          "<div class='sheet'>%s</div>" % TEXT, "text/html"),
    # pictures on a light page made dark: a light screen's picture (an app's window: white ground,
    # grey text and lines, a few coloured marks), a photo-like picture with colour everywhere, a
    # product on white, a small light icon; drawn in the page, given as PNG pictures
    "/pictures": ("<!doctype html><title>pictures</title><style>body{background:#fff;color:#222}"
                  "img{display:block;margin:8px}</style><p id='t'>Pictures</p><script>"
                  "function pic(w, h, draw, show) { var c = document.createElement('canvas'); c.width = w;"
                  " c.height = h; draw(c.getContext('2d'), w, h); var i = new Image(); i.id = show[0];"
                  " i.width = show[1]; i.height = show[2]; i.src = c.toDataURL('image/png');"
                  " document.body.appendChild(i); }"
                  "pic(800, 440, function (g, w, h) { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);"
                  " g.fillStyle = '#f3f4f6'; g.fillRect(0, 0, w, 40); g.fillStyle = '#22c55e'; g.fillRect(20, 10, 70, 20);"
                  " g.fillStyle = '#374151'; for (var y = 70; y < h - 20; y += 26) { g.fillRect(30, y, 260, 6);"
                  " g.fillRect(420, y, 120, 6); } g.strokeStyle = '#e5e7eb'; for (var x = 0; x < w; x += 200)"
                  " { g.strokeRect(x + 10, 60, 180, h - 80); } }, ['screen', 600, 330]);"
                  "pic(600, 330, function (g, w, h) { var gr = g.createLinearGradient(0, 0, w, h);"
                  " gr.addColorStop(0, '#87ceeb'); gr.addColorStop(0.5, '#f4e4bc'); gr.addColorStop(1, '#2e8b57');"
                  " g.fillStyle = gr; g.fillRect(0, 0, w, h); }, ['photo', 600, 330]);"
                  "pic(600, 330, function (g, w, h) { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);"
                  " var gr = g.createRadialGradient(300, 165, 10, 300, 165, 150); gr.addColorStop(0, '#ff6b6b');"
                  " gr.addColorStop(1, '#8b0000'); g.fillStyle = gr; g.beginPath(); g.arc(300, 165, 150, 0, 7);"
                  " g.fill(); }, ['product', 600, 330]);"
                  "pic(64, 64, function (g, w, h) { g.fillStyle = '#fff'; g.fillRect(0, 0, w, h);"
                  " g.fillStyle = '#555'; g.fillRect(20, 20, 24, 24); }, ['icon', 48, 48]);"
                  "</script>", "text/html"),
    # dark text on a dark background is not a dark theme (a broken page is not left as it is)
    "/plain-light": ("<!doctype html><title>plain</title><style>body{background:#fafafa;color:#333}</style>%s"
                     % TEXT, "text/html"),
}


@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            body, ctype = PAGES.get(path, (None, None))
            if body is None:
                self.send_error(404)
                return
            if path == "/slow-dark.css":
                time.sleep(0.6)
            if path == "/arriving":
                # a page that arrives slowly, as a big shop's: its header must be dark while
                # the rest is still coming (the page reads it itself before DOMContentLoaded)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()          # HTTP/1.0: the end of the connection ends the page

                def chunk(text):
                    self.wfile.write(text.encode())
                    self.wfile.flush()
                chunk("<!doctype html><title>shop</title><link rel=stylesheet href='/shop.css'>"
                      "<header id=top class=top>Header</header><script>setTimeout(function(){"
                      "window.__early = [document.readyState, getComputedStyle(document.getElementById('top'))"
                      ".backgroundColor]}, 400)</script>" + " " * 2048)
                time.sleep(1.2)
                chunk("<p id='t'>Text arrived late.</p>")
                return
            data = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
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
READ = """JSON.stringify({
  body: getComputedStyle(document.body).backgroundColor,
  text: getComputedStyle(document.getElementById('t')).color,
  scheme: getComputedStyle(document.documentElement).colorScheme,
  mapped: !!document.querySelector('style.ike-de') || document.adoptedStyleSheets.some(function (s) {
    // the dark scheme alone (scrollbars and controls of a page left alone) is not a mapping
    return s.cssRules.length !== 1 || !/^:root \{ color-scheme: dark; \}$/.test(s.cssRules[0].cssText); })})"""

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    yield from load(view, SITE + "/arriving")
    yield 1500
    out["arriving"] = json.loads((yield from js(view, "JSON.stringify(window.__early || null)")))
    for name in ("dark-class", "dark-plain", "dark-late", "light-header", "dark-light-cards", "plain-light"):
        yield from load(view, SITE + "/" + name)
        yield 2500
        out[name] = json.loads((yield from js(view, READ)))
    yield from load(view, SITE + "/pictures")
    yield 3000
    out["pictures"] = json.loads((yield from js(view, """JSON.stringify([].map.call(document.images,
      function (i) { return [i.id, i.className, getComputedStyle(i).filter]; }))""")))
'''


def lightness(css):
    r, g, b = (int(x) for x in re.findall(r"\d+", css)[:3])
    return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255


def test_a_page_dark_already_is_left_alone(run_ike, site):
    out = run_ike(STEPS.replace("__SITE__", site), settings={
        "dark_mode": "on", "dark_engine": "reader", "dark_engine_experiment": True}, timeout=150)
    p = out["dark-class"]                       # it says it is dark: left as it is
    assert p["body"] == "rgb(18, 18, 18)" and p["text"] == "rgb(221, 221, 221)", p
    assert p["mapped"] is False, p
    # the engine's own scrollbars and controls dark there too (the owner: light scrollbars
    # on dark sites that do not say color-scheme: dark)
    assert p["scheme"] == "dark", p
    # dark but saying nothing (and on no list): made dark as any page, still dark and readable
    # (the owner, 2026-11-29: the lists know the sites dark already, the Dark Engine can be
    # turned off for a site; looking at the page cost two more passes over it)
    for name in ("dark-plain", "dark-late"):
        p = out[name]
        assert p["mapped"] is True, (name, p)
        assert lightness(p["body"]) < 0.1 and lightness(p["text"]) > 0.7, (name, p)
    for name in ("light-header", "dark-light-cards", "plain-light"):
        p = out[name]
        assert p["mapped"] is True, (name, p)
    # a page arriving slowly is dark while it arrives (no white flash)
    assert out["arriving"][0] == "loading" and out["arriving"][1] != "rgb(255, 255, 255)", out["arriving"]
    # the light parts were made dark, their text light
    assert out["light-header"]["body"] != "rgb(255, 255, 255)", out["light-header"]
    assert out["plain-light"]["body"] != "rgb(250, 250, 250)", out["plain-light"]
    # a light screen's picture is made dark with the page (the owner: a white screenshot glared
    # in the middle of a page made dark); a photo, a product on white and a small icon are not
    pics = {i[0]: i for i in out["pictures"]}
    assert "ike-de-shot" in pics["screen"][1] and "invert" in pics["screen"][2], pics
    for name in ("photo", "product", "icon"):
        assert "ike-de-shot" not in pics[name][1] and "invert" not in pics[name][2], (name, pics)
