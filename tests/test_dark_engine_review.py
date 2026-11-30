"""The Dark Engine review of 1.1.34 (tests/dark_engine/review_*.py is the study): icons
drawn through a mask (a rule, ::before, an element's own style, two masks, :hover,
:focus-visible, :disabled), an avatar's initials on a masked shape and a large masked
panel left as they were; a large animated backdrop kept moving (told by its bytes, no
download more), a small light texture and a still GIF made dark as before; a light PNG
photo not taken for a screenshot; a caption on a background photo with its halo; a
dark chart on a transparent canvas made light; shadow roots attached late. With the
Dark Engine off nothing changes. Real engine, local pages.
"""

import base64
import re
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

# made once with Pillow (tests/dark_engine/review_fixtures.py makes larger ones): a light
# backdrop of 300 x 120 in two frames (WebP, APNG), the same still (GIF), a light 16 px tile
# in two frames (GIF)
BIG_WEBP = base64.b64decode(
    "UklGRlABAABXRUJQVlA4WAoAAAASAAAAKwEAdwAAQU5JTQYAAAAAAAAAAABBTk1GZgAAAAAAAAAAACsBAHcAAJABAAJWUDhMTgAA"
    "AC8rwR0AD/Co0n9Z/id3/uMBbCNJanQZkDJh4zXylSWNiP4raNuGMYL9cQAAAAAA6W8iIvJmHIfC+Oe46oPcN0vvSw9nO4x/jqs+"
    "yFsrAUFOTUa2AAAAAAAADwAAKwEARgAAkAEAAFZQOEyeAAAALyuBERAXIBBIUhxyZ4FAkulW8woEkszm3m7+A/4VKGrbSPLS239J"
    "lugeAEYR/VeQtgFTBbsm2rbtTpIkCwD4rGqSAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
    "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAE63+n26sQY="
)
BIG_GIF_STILL = base64.b64decode(
    "R0lGODdhLAF4AIEAAPX2+JaluQAAAAAAACwAAAAALAF4AEAI/wABCBxIsKDBgwgTKlzIsKHDhxAjSpxIsaLFixgzatzIsaPHjyBD"
    "ihxJsqTJkyhTqlzJsqXLlzAxBphJs6bNmzhpxkSZs6fPmjtP/hyasyPRo0CDlkTKVOlSpkeNQiXqlORUqlVFXh0qdWvPrFq9fgUL"
    "UuxYsmjTql3L1qPZom0zvsUZty7FuTftXsRrU69fh3yT/pUYWOfgwwcLz0QcUXEAxpAjS55MubLly5gza97MubPnz6BDix5NWqnj"
    "z6c9p964mnPrza9lKkY9W3Vt1rdd54a9u7Tv375jZxYOnCXxy8eLp0xemblyk84nR39Ovbr169iza9/Ovbv37+DDi/8fT768+fPo"
    "06uXPD1ye8jvG8ZHPP9wfYX3/+b3uz9x7+H/YdafQQPWVWBcBw6UIFsLrtVgg2pBmNaDASJXoWUSrqfhhhx2uNeFzYHoIUIZklWi"
    "eCdmlSJ4KzrVoncvBhUjdzPGVKN2N76UI3Y7ttTjiEAGKeSQRBZp5JFIJqnkkkw26eSTUEYp5ZRUVmnllVhmqeWWXHbp5Zdghinm"
    "mGSWaaZshdGWpm1r4tambm/yFieagalZJ5t3upknnHvK2SedfNkZKJ6D6lkon4f6mSigeAnaKKGPGhopopMqWimjczmaKaSbStop"
    "pZ9aGiqmb2laKqenepoqqKuK2iqpZpmAGiuqs6paK6u3uporrGLJ2iutv54p7LDEFmvsscgmy9CPKzFLnbPLiVgktDxJSyS1Qlk7"
    "JLbQaSskt0/NuSS4VnkbJLkjoUuauiGxK5q7H8ELmrxd/TmuufThOyK9HPHbmb8aAaxrsLgSrOzBCCes8MIMN+zwwxBHLPHEFFe8"
    "WUAAOw=="
)
BIG_APNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAASwAAAB4CAIAAADHd1h3AAAACGFjVEwAAAACAAAAAPONk3AAAAAaZmNUTAAAAAAAAAEsAAAAeAAA"
    "AAAAAAAAAAIABQAAEmUdkwAAAaBJREFUeJzt1dEJg1AQAMEY7Cs1pILUZgXWkKIUP9ND4LmIMwUcx8Fy07YfD6DzrBeAuxMhxEQI"
    "MRFCTIQQEyHERAgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFCTIQQEyHERAgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFCTIQQm5f1"
    "O2765/0aN/xa3PkcV7yzTwgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFCTIQQEyHERAgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFC"
    "TIQQEyHERAgxEUJMhBATIcRECDERQmza9qPeAW7NJ4SYCCEmQoiJEGIihJgIISZCiIkQYnO9wD+W9Ttu+Of9Gjf8Wtz5HD4hxEQI"
    "MRFCTIQQEyHERAgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFCTIQQEyHERAgxEUJMhBATIcRECDERQkyEEBMhxEQIMRFCTIQQEyHE"
    "RAixaduPege4NZ8QYiKEmAghJkKIiRBiIoSYCCEmQoiJEGIihJgIISZCiIkQYiKEmAghJkKIiRBiIoTYDylHGJtgOmrQAAAAGmZj"
    "VEwAAAABAAABLAAAAEcAAAAAAAAAHgACAAUAACbYcpgAAAEeZmRBVAAAAAJ4nO3dsQ2CUBhGUTDuxQxM4GxMwAwMpbG0taR5XknO"
    "GeAL+ZObVzI/X+9pjG0/Bi1P0/RYl3Hj1+LOvzHuzrdBu8BJIoSYCCEmQoiJEGIihJgIISZCiIkQYiKEmAghJkKIiRBiIoSYCCEm"
    "QoiJEGIihJgIISZCiIkQYiKEmAghJkKIiRBiIoSYCCEmQoiJEGIihNg87tdowBleQoiJEGIihJgIISZCiIkQYiKEmAghdq8/4L9s"
    "+zFu/LEu48avxZ2/eQkhJkKIiRBiIoSYCCEmQoiJEGIihJgIISZCiIkQYiKEmAghJkKIiRBiIoSYCCEmQoiJEGIihJgIISZCiIkQ"
    "YiKEmAghJkKIiRBiIoSYCCEmQoh9AJtMFGbhuQrcAAAAAElFTkSuQmCC"
)
TILE_GIF = base64.b64decode(
    "R0lGODlhEAAQAIEAAPLy8gAAAAAAAAAAACH/C05FVFNDQVBFMi4wAwEAAAAh+QQAKAAAACwAAAAAEAAQAAAIHQABCBxIsKDBgwgT"
    "KlzIsKHDhxAjSpxIsaLFgQEBACH5BAEoAAEALAAAAAAQABAAgebm8gAAAAAAAAAAAAgdAAEIHEiwoMGDCBMqXMiwocOHECNKnEix"
    "osWBAQEAOw=="
)

ICON = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><circle cx="10" cy="10" r="7" '
        'fill="none" stroke="#000" stroke-width="3"/><path d="M15 15l7 7" stroke="#000" stroke-width="3"/></svg>')
SHAPE = '<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" rx="12"/></svg>'
ASSETS = {"/icon.svg": ("image/svg+xml", ICON.encode()), "/shape.svg": ("image/svg+xml", SHAPE.encode()),
          "/dot.svg": ("image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><circle cx="19" cy="5" r="4"/></svg>'),
          "/big.webp": ("image/webp", BIG_WEBP), "/big.png": ("image/png", BIG_APNG),
          "/still.gif": ("image/gif", BIG_GIF_STILL), "/tile.gif": ("image/gif", TILE_GIF),
          "/pic/backdrop": ("image/webp", BIG_WEBP),
          "/sprite.svg": ("image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg"><symbol id="box" viewBox="0 0 24 24">'
                          b'<path fill="#222" d="M3 3h18v18H3z"/></symbol></svg>')}

ICONS = """<!doctype html><style>
  body{background:#fff;color:#222;margin:8px;font:14px sans-serif}
  .btn{background:#fff;color:#222;border:1px solid #bbb;padding:6px 10px;display:inline-flex;align-items:center;gap:6px;margin:4px}
  .ico{display:inline-block;width:20px;height:20px;background-color:#222;mask-image:url(/icon.svg);mask-size:contain}
  .pb::before{content:'';display:inline-block;width:20px;height:20px;background-color:#222;mask:url(/icon.svg) center/contain no-repeat}
  .pb:hover::before{background-color:#000}
  .pb:focus-visible::before{background-color:#0050b3}
  .pb:disabled::before{background-color:#9a9a9a}
  .two{display:inline-block;width:20px;height:20px;background-color:#222;mask-image:url(/icon.svg),url(/dot.svg)}
  .avatar{display:inline-block;width:40px;height:40px;background-color:#e0e0e0;mask:url(/shape.svg) center/100% 100%}
  .panel{width:600px;height:90px;background-color:#ececec;mask-image:url(/shape.svg);mask-size:100% 100%}
  .cur{display:inline-block;width:20px;height:20px;background-color:currentColor;mask:url(/icon.svg) center/contain}
  /* a size as a formula, the colour from a button's rule (an encyclopedia) */
  .wicon{display:inline-block;width:calc(var(--fs,1rem) + 4px);height:calc(var(--fs,1rem) + 4px);
    mask-image:url(/icon.svg);mask-size:contain;background-color:var(--base,#202122)}
  .btn .wcolour{background-color:#333}
  /* a search field: the mask in one rule, the size in another */
  .smask{mask-image:url(/icon.svg);mask-size:contain}
  .ssize{display:inline-block;width:var(--fs,1rem);height:var(--fs,1rem);background-color:#444}
</style>
<button id="focus" class="btn pb">Focus</button><button id="hover" class="btn pb">Hover</button>
<button id="off" class="btn pb" disabled>Disabled</button>
<button id="b-rule" class="btn"><span id="rule" class="ico"></span>Rule</button>
<button id="b-inline" class="btn"><span id="inline" style="display:inline-block;width:20px;height:20px;
  background-color:#222;mask-image:url(/icon.svg);mask-size:contain"></span>Inline</button>
<button id="b-two" class="btn"><span id="two" class="two"></span>Two masks</button>
<button id="b-cur" class="btn"><span id="cur" class="cur"></span>currentColor</button>
<button id="b-wiki" class="btn"><span id="wiki" class="wicon wcolour"></span>Menu</button>
<button id="b-search" class="btn"><span id="search" class="smask ssize"></span>Search</button>
<button id="b-avatar" class="btn"><span id="avatar" class="avatar">AB</span>Avatar</button>
<div id="panel" class="panel"></div>"""

ANIM = """<!doctype html><style>body{background:#fff;color:#222;margin:8px}
  .p{width:300px;height:120px;display:inline-block;margin:3px;color:#222}
  #tile{background-image:url(/tile.gif)} #webp{background-image:url(/big.webp)} #apng{background-image:url(/big.png)}
  #still{background-image:url(/still.gif)} #noext{background-image:url(/pic/backdrop)}</style>
  <div class="p" id="tile">Tile</div><div class="p" id="webp">WebP</div><div class="p" id="apng">APNG</div>
  <div class="p" id="still">Still GIF</div><div class="p" id="noext">No extension</div>"""

# a light screenshot and a light photo with grain, drawn here as PNG; a photo of mid tones as the
# background picture of a banner with a dark caption; charts on canvases
PICTURES = r"""<!doctype html><style>body{background:#fff;color:#222;margin:8px}img{width:380px;height:220px}
  .hero{width:760px;height:160px;position:relative;margin-top:6px;background-size:cover}
  .hero h2{position:absolute;left:20px;top:16px;margin:0;color:#222;font:bold 28px sans-serif}
  canvas{display:block;margin:4px}</style>
  <img id="shot"><img id="photo"><div class="hero" id="hero"><h2 id="caption">A caption on a photo</h2></div>
  <canvas id="chart" width="400" height="160"></canvas><canvas id="solid" width="400" height="160"></canvas>
  <script>
  function png(draw, type) { var c = document.createElement('canvas'); c.width = 600; c.height = 360; draw(c.getContext('2d'), c);
    return c; }
  var shot = png(function (g) { g.fillStyle = '#fff'; g.fillRect(0, 0, 600, 360); g.fillStyle = '#f3f3f3'; g.fillRect(0, 0, 600, 30);
    g.fillStyle = '#222'; g.font = '12px sans-serif'; for (var y = 50; y < 350; y += 18) g.fillText('Settings and options of the window', 20, y);
    g.fillStyle = '#0066cc'; g.fillRect(480, 320, 90, 24); });
  document.getElementById('shot').src = shot.toDataURL('image/png');
  var seed = 7; function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
  var photo = png(function (g, c) { var d = g.createImageData(600, 360);
    for (var y = 0; y < 360; y++) for (var x = 0; x < 600; x++) { var i = (y * 600 + x) * 4, dx = (x - 300) / 260, dy = (y - 180) / 150,
      r = dx * dx + dy * dy, v = r < 1 ? 150 + 85 * (1 - r) : 255; v = Math.min(255, v + (rnd() - 0.5) * 12);
      d.data[i] = d.data[i + 1] = v; d.data[i + 2] = Math.min(255, v + 3); d.data[i + 3] = 255; }
    g.putImageData(d, 0, 0); });
  document.getElementById('photo').src = photo.toDataURL('image/png');
  var hero = png(function (g) { var d = g.createImageData(600, 360);
    for (var i = 0; i < d.data.length; i += 4) { var v = 140 + rnd() * 50; d.data[i] = v; d.data[i + 1] = v - 5; d.data[i + 2] = v - 15;
      d.data[i + 3] = 255; } g.putImageData(d, 0, 0); });
  hero.toBlob(function (b) { var s = document.createElement('style');
    s.textContent = '#hero{background-image:url(' + URL.createObjectURL(b) + ')}'; document.head.appendChild(s); }, 'image/jpeg', 0.9);
  function chart(id, opaque) { var c = document.getElementById(id), g = c.getContext('2d');
    if (opaque) { g.fillStyle = '#fff'; g.fillRect(0, 0, 400, 160); }
    g.strokeStyle = '#666'; g.beginPath(); g.moveTo(40, 10); g.lineTo(40, 130); g.lineTo(390, 130); g.stroke();
    var cols = ['#4e79a7', '#f28e2b', '#59a14f', '#e15759'];
    for (var i = 0; i < 6; i++) { g.fillStyle = cols[i % 4]; g.fillRect(60 + i * 55, 130 - 20 - i * 15, 28, 20 + i * 15); }
    g.fillStyle = '#333'; g.font = 'bold 15px sans-serif'; g.fillText('Monthly sales', 50, 20);
    g.font = '12px sans-serif'; for (var j = 0; j < 6; j++) g.fillText('Month ' + (j + 1), 52 + j * 55, 148); }
  chart('chart', false); chart('solid', true);
  </script>"""

SHADOW = """<!doctype html><style>body{background:#fff;color:#222;margin:8px}#late{height:300px}</style>
  <div id="early"></div><late-card id="defined"></late-card><div id="late"></div>
  <script>
  function fill(host) { var r = host.attachShadow({mode: 'open'});
    r.innerHTML = '<style>p{background:#fff;color:#222;padding:8px;margin:0}</style><p>Shadow text</p>'; }
  setTimeout(function () { fill(document.getElementById('early')); }, 300);
  setTimeout(function () { customElements.define('late-card', class extends HTMLElement {
    constructor() { super(); fill(this); } }); }, 2500);
  setTimeout(function () { fill(document.getElementById('late')); }, 5000);
  </script>"""

# a design system's colours as "h, s%, l%" used in hsla(var(--x), 1) (the page stayed white)
GEIST = """<!doctype html><style>:root{--bg-value:0, 0%, 100%;--fg-value:0, 0%, 9%}
  body{background:hsla(var(--bg-value), 1);color:hsla(var(--fg-value), 1)}</style><p id="t">Geist text</p>"""

# techniques of light pages found in the review's catalogue (tests/dark_engine/techniques.py)
TECHNIQUES = """<!doctype html><style>body{background:#fff;color:#222;margin:8px}
  #multiply{mix-blend-mode:multiply} #black{filter:brightness(0)} #content::before{content:url(/icon.svg)}
  #shadow{color:transparent;text-shadow:0 0 0 #333} #scroll{scrollbar-color:#ccc #fff;height:40px;overflow:auto}
  #border{border:10px solid;border-image:linear-gradient(#fff,#eee) 1} #current{color:#f5f5f5;background:currentColor}
  #current span{color:#222} #animated{color:#222;height:30px}
  #layers{position:relative;display:inline-block;width:20px;height:20px}
  #layers::before{content:"\\f15c";color:#f4bb2e;position:absolute;z-index:1}
  #layers::after{content:"\\f15d";color:#303030;position:absolute;z-index:2}
  .bars{width:24px;height:3px;background:#333;display:block}.dot{width:10px;height:10px;background:#ccc;display:inline-block}
  .dot.on{background:#000}.count{width:20px;height:20px;background:#e41e3f;color:#fff;display:inline-block}
  .black{background:#000;color:#fff;border:0;padding:8px 14px}.light{background:#eee;color:#111;border:0;padding:8px 14px}
  .inset{background:#f6f8fa;color:#24292f;border:0;padding:8px 14px;box-shadow:inset 0 0 0 1px rgba(31,35,40,.15)}</style>
  <button id="darkbtn" class="black">Sign in</button><button id="light" class="light">Light</button><button id="inset" class="inset">Inset</button>
  <span id="layers"></span>
  <svg id="badge" width="34" height="38" viewBox="0 0 34 38"><defs><linearGradient id="gb" x2="0" y2="1">
    <stop offset="0" stop-color="#ffd76a"/><stop offset="1" stop-color="#e09a00"/></linearGradient></defs>
    <path fill="url(#gb)" d="M17 0L34 9.5V28.5L17 38L0 28.5V9.5Z"/><text id="badgenum" x="17" y="24" text-anchor="middle"
    font-size="15" fill="#fff">38</text></svg>
  <svg width="24" height="24"><circle id="disc" cx="12" cy="12" r="12" fill="#eee"/><path id="discmark" d="M7 7h10v10H7z" fill="#333"/></svg>
  <svg width="24" height="24"><filter id="fl"><feFlood id="flood" flood-color="#333"/><feComposite in2="SourceAlpha" operator="in"/></filter>
    <path filter="url(#fl)" d="M4 4H20V20H4Z"/></svg>
  <svg width="60" height="30"><pattern id="pt" width="6" height="6" patternUnits="userSpaceOnUse"><rect id="tile" width="6" height="6"
    fill="#fff"/></pattern><rect width="60" height="30" fill="url(#pt)"/></svg>
  <i id="bar" class="bars"></i><i id="dot1" class="dot on"></i><i id="dot2" class="dot"></i><span id="count" class="count">5</span>
  <canvas id="chart" width="300" height="120"></canvas>
  <img id="multiply" src="/still.gif" width="60" height="24"><img id="black" src="/still.gif" width="60" height="24">
  <span id="content"></span><p id="shadow">Text drawn by its shadow</p><div id="scroll">a<br>b<br>c<br>d<br>e</div>
  <div id="border">Border</div><div id="current"><span>Text on a box of the text's colour</span></div>
  <svg id="sprite" width="24" height="24"><use href="/sprite.svg#box"/></svg>
  <svg id="plain" width="24" height="24"><path d="M3 3h18v18H3z"/></svg><div id="animated">Animated</div>
  <script>document.getElementById('animated').animate([{backgroundColor:'#fff'},{backgroundColor:'#fafafa'}],
    {duration:100000,iterations:Infinity});
  var g=document.getElementById('chart').getContext('2d');g.fillStyle='#fff';g.fillRect(0,0,300,120);
  g.fillStyle='#333';g.font='14px sans-serif';g.fillText('A chart drawn on white',10,20);g.fillStyle='#4e79a7';
  g.fillRect(10,40,50,70);g.fillRect(80,60,50,50);</script>"""

PAGES = {"/icons": ICONS, "/anim": ANIM, "/pictures": PICTURES, "/shadow": SHADOW, "/geist": GEIST, "/techniques": TECHNIQUES}


@pytest.fixture
def site():
    hits = Counter()

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?")[0]
            hits[path] += 1
            if path in ASSETS:
                ctype, data = ASSETS[path]
                headers = {"Content-Type": ctype, "Cache-Control": "max-age=600"}
            elif path in PAGES:
                data, headers = PAGES[path].encode(), {"Content-Type": "text/html; charset=utf-8"}
            else:
                self.send_error(404)
                return
            self.send_response(200)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1], hits
    srv.shutdown()


STEPS = JS + r'''
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
SITE = "__SITE__"

def read(view, body):
    v = yield from js(view, "JSON.stringify((function(){" + body + "})())")
    return json.loads(v)

ICONS = """function s(id, ps) { return getComputedStyle(document.getElementById(id), ps || null); }
  function b(id) { var r = document.getElementById(id).getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }
  return {focus: [s('focus', '::before').backgroundColor, s('focus').backgroundColor], hover: [s('hover', '::before').backgroundColor,
    s('hover').backgroundColor], off: [s('off', '::before').backgroundColor, s('off').backgroundColor],
    rule: [s('rule').backgroundColor, s('b-rule').backgroundColor], inline: [s('inline').backgroundColor, s('b-inline').backgroundColor],
    two: [s('two').backgroundColor, s('b-two').backgroundColor], cur: [s('cur').backgroundColor, s('b-cur').backgroundColor],
    avatar: [s('avatar').color, s('avatar').backgroundColor], panel: s('panel').backgroundColor, at: b('hover'),
    wiki: [s('wiki').backgroundColor, s('b-wiki').backgroundColor], search: [s('search').backgroundColor, s('b-search').backgroundColor],
    active: document.activeElement && document.activeElement.id, hovered: !!document.querySelector('#hover:hover')};"""

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 500
    yield from load(view, SITE + "/icons")
    yield 2500
    out["icons"] = yield from read(view, ICONS)
    target = view.focusProxy() or view
    view.setFocus()
    QTest.keyClick(target, Qt.Key.Key_Tab)
    yield 300
    out["focused"] = yield from read(view, ICONS)
    x, y = out["icons"]["at"]
    QTest.mouseMove(target, QPoint(int(x), int(y)))
    yield 300
    out["hovered"] = yield from read(view, ICONS)
    yield from load(view, SITE + "/geist")
    yield 1500
    out["geist"] = yield from read(view, "return [getComputedStyle(document.body).backgroundColor,"
                                         "getComputedStyle(document.getElementById('t')).color];")
    yield from load(view, SITE + "/techniques")
    yield 2500
    out["techniques"] = yield from read(view, """function s(id, ps) { return getComputedStyle(document.getElementById(id), ps || null); }
      return {multiply: s('multiply').mixBlendMode, black: s('black').filter, content: s('content', '::before').content.slice(0, 30),
        shadow: s('shadow').textShadow, scroll: s('scroll').scrollbarColor, border: s('border').borderImageSource,
        current: [s('current').backgroundColor, s('current').color], sprite: document.getElementById('sprite').getAttribute('class'),
        animated: s('animated').backgroundColor, chart: document.getElementById('chart').className,
        plain: getComputedStyle(document.querySelector('#plain path')).fill,
        layers: [s('layers', '::before').color, s('layers', '::after').color],
        badge: s('badgenum').fill, disc: [s('disc').fill, s('discmark').fill], flood: s('flood').floodColor,
        tile: s('tile').fill, bar: s('bar').backgroundColor, dots: [s('dot1').backgroundColor, s('dot2').backgroundColor],
        count: s('count').backgroundColor, darkbtn: document.getElementById('darkbtn').className,
        light: document.getElementById('light').className, inset: [s('inset').boxShadow, s('inset').backgroundColor]};""")
    yield from load(view, SITE + "/anim")
    yield 2500
    out["anim"] = yield from read(view, "var o = {}; ['tile','webp','apng','still','noext'].forEach(function (id) {"
                                        "o[id] = getComputedStyle(document.getElementById(id)).backgroundImage.slice(0, 40); }); return o;")
    yield from load(view, SITE + "/pictures")
    yield 3000
    out["pictures"] = yield from read(view, "function s(id) { return getComputedStyle(document.getElementById(id)); }"
                                            "return {shot: document.getElementById('shot').className, photo: document.getElementById('photo').className,"
                                            "caption: s('caption').textShadow, chart: s('chart').filter, solid: s('solid').filter};")
    yield from load(view, SITE + "/shadow")
    yield 6000
    def inside(id):
        return ("var r = document.getElementById('%s').shadowRoot, p = r && r.querySelector('p');"
                "return p ? getComputedStyle(p).backgroundColor : null;" % id)
    out["shadow"] = {}
    for k in ("early", "defined", "late"):
        out["shadow"][k] = yield from read(view, inside(k))
    # the reader presses on the widget that drew itself late
    r = yield from read(view, "var r = document.getElementById('late').getBoundingClientRect(); return [r.left + 20, r.top + 10];")
    QTest.mouseClick(view.focusProxy() or view, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(r[0]), int(r[1])))
    yield 1000
    out["pressed"] = yield from read(view, inside("late"))
'''


def rgb(css):
    m = re.search(r"rgba?\((\d+), (\d+), (\d+)", css or "")
    return tuple(int(x) for x in m.groups()) if m else None


def lum(css):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(css)
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def contrast(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def test_review_cases_with_the_dark_engine(run_ike, site):
    url, hits = site
    out = run_ike(STEPS.replace("__SITE__", url), settings={"dark_mode": "on", "dark_engine": "ike"}, timeout=240)
    i = out["icons"]
    for k in ("rule", "inline", "two", "focus", "hover", "off", "wiki", "search"):   # the icon reads on its dark button
        assert lum(i[k][1]) < 0.05 and contrast(*i[k]) >= 4.5, (k, i[k])
    assert contrast(*i["cur"]) >= 4.5, i                              # currentColor: as before
    assert lum(i["panel"]) < 0.05, i                                  # a large masked panel stays dark
    assert lum(i["avatar"][1]) < 0.05 and contrast(*i["avatar"]) >= 4.5, i   # initials on a masked shape
    f, h = out["focused"], out["hovered"]
    assert f["active"] == "focus" and contrast(*f["focus"]) >= 4.5, f        # :focus-visible's own colour
    assert h["hovered"] and contrast(*h["hover"]) >= 4.5, h                 # :hover's own colour
    g = out["geist"]                                                  # colours as "h, s%, l%"
    assert lum(g[0]) < 0.05 and contrast(*g) >= 4.5, g
    t = out["techniques"]                                             # the catalogue's techniques
    assert t["multiply"] == "normal" and "invert" in t["black"] and "data:image" in t["content"], t
    assert lum(re.search(r"rgba?\([^)]*\)", t["shadow"]).group(0)) > 0.3, t        # the shadow is the text
    assert all(lum(c) < 0.05 for c in re.findall(r"rgba?\([^)]*\)", t["scroll"])), t
    assert all(lum(c) < 0.05 for c in re.findall(r"rgba?\([^)]*\)", t["border"])), t
    assert lum(t["current"][0]) < 0.05, t
    assert "ike-de-lift" in (t["sprite"] or ""), t                    # a dark icon of a sprite file
    assert lum(t["animated"]) < 0.05, t                               # colours animated by script
    assert "ike-de-shot" in t["chart"], t                             # a chart on a white canvas
    assert lum(t["plain"]) > 0.3, t                                   # an SVG with no colour: no longer black
    assert t["layers"] == ["rgb(244, 187, 46)", "rgb(48, 48, 48)"], t  # an icon in two layers: its own colours
    assert t["badge"] == "rgb(255, 255, 255)", t                     # a number on a gold badge drawn as one SVG
    assert t["disc"] == ["rgb(238, 238, 238)", "rgb(51, 51, 51)"], t  # a dark glyph on a light disc: as drawn
    assert lum(t["flood"]) > 0.3 and lum(t["tile"]) < 0.05, t         # a filter's tint, a pattern's tile
    assert lum(t["bar"]) > 0.15, t                                    # a menu's bar: a mark, not a background
    assert lum(t["dots"][0]) > lum(t["dots"][1]) > 0.02, t            # the active dot stays the brighter one
    assert lum(t["count"]) < 0.1, t                                   # a counter with its number: a background
    assert "ike-de-edge" in t["darkbtn"] and "ike-de-edge" not in t["light"], t     # a dark button: its edge kept
    ring = re.search(r"rgba?\([^)]*\)", t["inset"][0]).group(0)
    assert contrast(ring, t["inset"][1]) > 1.5, t                     # a ring drawn by a shadow: a border
    a = out["anim"]
    assert a["tile"].startswith('url("data:image/png'), a            # a small light texture: made dark, as before
    assert a["still"].startswith('url("data:image/png'), a           # a still GIF backdrop: made dark (was kept by its name)
    for k in ("webp", "apng", "noext"):                               # a large animated backdrop: kept moving
        assert a[k].startswith('url("http'), (k, a)
    for path in ("/big.webp", "/big.png", "/pic/backdrop", "/still.gif"):
        assert hits[path] == 1, (path, hits)                           # its bytes read again from the cache
    p = out["pictures"]
    assert "ike-de-shot" in p["shot"] and "ike-de-shot" not in p["photo"], p
    assert "rgba(0, 0, 0" in p["caption"], p                          # a caption on a background photo: halo
    assert "invert(1)" in p["chart"] and "invert(0.9)" in p["solid"], p   # transparent: lifted; on white: as a screenshot
    s = out["shadow"]
    assert lum(s["early"]) < 0.05 and lum(s["defined"]) < 0.05, s      # attached after the start, defined late
    assert lum(out["pressed"]) < 0.05, out["pressed"]                  # found when the reader presses on it


def test_review_cases_without_the_dark_engine(run_ike, site):
    url, _ = site
    out = run_ike(STEPS.replace("__SITE__", url), settings={"dark_mode": "off", "dark_engine": "ike"}, timeout=240)
    i = out["icons"]
    assert rgb(i["rule"][0]) == (34, 34, 34) and rgb(i["rule"][1]) == (255, 255, 255), i
    assert rgb(i["panel"]) == (236, 236, 236), i
    assert all(v.startswith('url("http') for v in out["anim"].values()), out["anim"]
    p = out["pictures"]
    assert p["shot"] == "" and p["photo"] == "" and p["caption"] == "none" and p["chart"] == "none", p
    assert out["shadow"]["early"] == "rgb(255, 255, 255)", out["shadow"]
