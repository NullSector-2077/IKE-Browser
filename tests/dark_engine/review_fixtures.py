"""The pages and pictures of the Dark Engine review of 1.1.34 (icons drawn with a mask,
animated background pictures, light PNG photos, captions over background pictures,
transparent canvas charts, late shadow roots), with the controls (a page dark already,
photos and screenshots, a theme switched by the page, frames of the same and of another
site, a strict CSP). Not part of the automatic tests: tests/dark_engine/review_study.py
serves them. Pictures are made here (Pillow), nothing comes from the internet.

    python3 tests/dark_engine/review_fixtures.py OUT_DIR      writes every asset to look at
"""

import io
import random
import sys
from pathlib import Path

ICON = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
        '<circle cx="10" cy="10" r="7" fill="none" stroke="#000" stroke-width="3"/>'
        '<path d="M15 15l7 7" stroke="#000" stroke-width="3"/></svg>')
DOT = '<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><circle cx="19" cy="5" r="4"/></svg>'
WAVE = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="200" viewBox="0 0 600 200" '
        'preserveAspectRatio="none"><path d="M0 40 Q150 0 300 40 T600 40 V200 H0Z"/></svg>')
SQUIRCLE = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40"><rect width="40" height="40" rx="12"/></svg>')
MULTI = ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><rect width="12" height="12" fill="#d33"/>'
         '<rect x="12" width="12" height="12" fill="#3a3"/><rect y="12" width="12" height="12" fill="#33d"/>'
         '<rect x="12" y="12" width="12" height="12" fill="#fc0"/></svg>')


def _tile(colour, mark):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (64, 64), colour)
    d = ImageDraw.Draw(im)
    d.rectangle([mark, mark, mark + 10, mark + 10], fill=(200, 200, 215))
    return im


def _backdrop(shift):
    """a large light backdrop (a banner's picture: light, with shapes of some contrast, so not a
    plain panel), a frame moved by shift"""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (480, 300), (245, 246, 248))
    d = ImageDraw.Draw(im)
    for i in range(7):
        x = (30 + i * 70 + shift) % 520 - 20
        d.ellipse([x, 40 + (i % 3) * 60, x + 60, 100 + (i % 3) * 60], fill=(150, 165, 185))
    return im.filter(ImageFilter.GaussianBlur(2))


def _frames():
    return [_tile((242, 242, 242), 8), _tile((230, 230, 242), 40)]


def _save(frames, fmt, animated, **kw):
    buf = io.BytesIO()
    if animated:
        frames[0].save(buf, fmt, save_all=True, append_images=frames[1:], duration=400, loop=0, **kw)
    else:
        frames[0].save(buf, fmt, **kw)
    return buf.getvalue()


def _noise(im, sigma, seed):
    import numpy as np
    from PIL import Image
    a = np.asarray(im, dtype=np.float32)
    a = a + np.random.default_rng(seed).normal(0, sigma, a.shape)
    return Image.fromarray(np.clip(a, 0, 255).astype("uint8"))


def _screenshot():
    """A light application window: white ground, a light grey side bar, lines of text, a button."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (800, 500), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 800, 36], fill=(243, 243, 243))
    d.rectangle([0, 36, 180, 500], fill=(248, 248, 248))
    d.line([180, 36, 180, 500], fill=(220, 220, 220))
    rng = random.Random(3)
    for y in range(60, 480, 22):
        x = 200
        while x < 760:
            w = rng.randint(20, 70)
            d.text((x, y), "lorem ipsum"[: max(2, w // 7)], fill=(30, 30, 30))
            x += w + 8
    for y in range(60, 400, 26):
        d.text((16, y), "Item %d" % (y // 26), fill=(60, 60, 60))
    d.rounded_rectangle([640, 440, 760, 470], 4, fill=(0, 102, 204))
    d.text((668, 450), "Save", fill=(255, 255, 255))
    return im


def _product():
    """A studio photo of a silver object on white: smooth shading, sensor noise."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (800, 500), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for r in range(150, 0, -2):
        v = int(150 + 85 * (1 - r / 150))
        d.ellipse([400 - r * 1.6, 250 - r, 400 + r * 1.6, 250 + r], fill=(v, v, v + 3))
    d.ellipse([300, 380, 500, 410], fill=(225, 225, 225))           # its shadow
    im = im.filter(ImageFilter.GaussianBlur(2))
    return _noise(im, 3.0, 11)


def _pure(im):
    """the same photo with its white backdrop blown to pure white, as shops publish it"""
    import numpy as np
    from PIL import Image
    a = np.asarray(im)
    return Image.fromarray(np.where(a.min(axis=2, keepdims=True) >= 245, 255, a).astype("uint8"))


def _snow():
    """A light winter landscape: pale sky, snow, a few dark trees, noise."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (800, 500), (255, 255, 255))
    d = ImageDraw.Draw(im)
    for y in range(500):
        if y < 220:
            v = 222 + int(25 * y / 220)
            d.line([0, y, 800, y], fill=(v - 6, v - 2, v + 4))
        else:
            v = 246 - int(14 * (y - 220) / 280)
            d.line([0, y, 800, y], fill=(v, v, v + 2))
    rng = random.Random(5)
    for _ in range(9):
        x, h = rng.randint(20, 780), rng.randint(40, 90)
        d.polygon([(x, 220 - h), (x - 14, 226), (x + 14, 226)], fill=(70, 80, 72))
    im = im.filter(ImageFilter.GaussianBlur(1.5))
    return _noise(im, 4.0, 13)


def _hero(level, seed):
    """A photo-like backdrop of a given mean lightness (0..255) for a caption."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new("RGB", (900, 320), (level, level, level))
    d = ImageDraw.Draw(im)
    rng = random.Random(seed)
    for _ in range(40):
        x, y, r = rng.randint(0, 900), rng.randint(0, 320), rng.randint(20, 90)
        c = level + rng.randint(-40, 40)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(c, c + rng.randint(-10, 10), c - rng.randint(0, 20)))
    im = im.filter(ImageFilter.GaussianBlur(6))
    return _noise(im, 5.0, seed)


def _jpeg(im):
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return buf.getvalue()


def _png(im):
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def assets():
    """path -> (content type, bytes)"""
    f = _frames()
    out = {
        "/icon.svg": ("image/svg+xml", ICON.encode()),
        "/dot.svg": ("image/svg+xml", DOT.encode()),
        "/wave.svg": ("image/svg+xml", WAVE.encode()),
        "/multi.svg": ("image/svg+xml", MULTI.encode()),
        "/squircle.svg": ("image/svg+xml", SQUIRCLE.encode()),
        "/anim.gif": ("image/gif", _save(f, "GIF", True)),
        "/static.gif": ("image/gif", _save(f, "GIF", False)),
        "/anim.png": ("image/png", _save(f, "PNG", True)),          # APNG named .png
        "/anim.apng": ("image/apng", _save(f, "PNG", True)),
        "/static.png": ("image/png", _save(f, "PNG", False)),
        "/anim.webp": ("image/webp", _save(f, "WEBP", True, lossless=True)),
        "/static.webp": ("image/webp", _save(f, "WEBP", False, lossless=True)),
        "/anim.avif": ("image/avif", _save(f, "AVIF", True, quality=90)),
        "/static.avif": ("image/avif", _save(f, "AVIF", False, quality=90)),
        "/shot.png": ("image/png", _png(_screenshot())),
        "/product.png": ("image/png", _png(_product())),
        "/snow.png": ("image/png", _png(_snow())),
        "/photo.jpg": ("image/jpeg", _jpeg(_product())),
        "/shot-scaled.png": ("image/png", _png(_screenshot().resize((480, 300), 1))),     # resampled (LANCZOS)
        "/product-pure.png": ("image/png", _png(_pure(_product()))),
        "/hero-mid.jpg": ("image/jpeg", _jpeg(_hero(165, 21))),
        "/hero-light.jpg": ("image/jpeg", _jpeg(_hero(205, 22))),
    }
    big = [_backdrop(0), _backdrop(40)]
    out["/big-anim.gif"] = ("image/gif", _save(big, "GIF", True))
    out["/big-static.gif"] = ("image/gif", _save(big, "GIF", False))
    out["/big-anim.png"] = ("image/png", _save(big, "PNG", True))
    out["/big-anim.webp"] = ("image/webp", _save(big, "WEBP", True, quality=85))
    out["/big-anim.avif"] = ("image/avif", _save(big, "AVIF", True, quality=80))
    out["/big-static.webp"] = ("image/webp", _save(big, "WEBP", False, quality=85))
    out["/big/anim"] = ("image/webp", out["/big-anim.webp"][1])
    # no extension: the server's Content-Type says what it is, or nothing useful
    out["/tile/anim"] = ("image/gif", out["/anim.gif"][1])
    out["/tile/static"] = ("image/gif", out["/static.gif"][1])
    out["/tile/anim-webp"] = ("image/webp", out["/anim.webp"][1])
    out["/tile/anim-octet"] = ("application/octet-stream", out["/anim.gif"][1])
    return out


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    for path, (ctype, data) in assets().items():
        p = dest / path.strip("/").replace("/", "__")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        print(p, ctype, len(data))


# --- the pages -------------------------------------------------------------------------
ICON_CSS = """
body{background:#fff;color:#222;margin:8px;font:14px sans-serif}
.btn{background:#fff;color:#222;border:1px solid #bbb;padding:6px 10px;display:inline-flex;align-items:center;
  gap:6px;margin:4px;font:14px sans-serif}
.ico{display:inline-block;width:20px;height:20px;background-color:#222;-webkit-mask-image:url(/icon.svg);
  mask-image:url(/icon.svg);mask-size:contain;mask-repeat:no-repeat}
.pb::before{content:'';display:inline-block;width:20px;height:20px;background-color:#222;
  mask:url(/icon.svg) center/contain no-repeat}
.pb:hover::before{background-color:#000}
.pb:focus-visible::before{background-color:#0050b3}
.pb:disabled::before{background-color:#9a9a9a}
.pb:disabled{color:#767676}
.cur{display:inline-block;width:20px;height:20px;background-color:currentColor;mask:url(/icon.svg) center/contain no-repeat}
.grad{display:inline-block;width:20px;height:20px;background-image:linear-gradient(#444,#000);
  mask:url(/icon.svg) center/contain no-repeat}
.multi{display:inline-block;width:20px;height:20px;background-color:#222;mask-image:url(/icon.svg),url(/dot.svg);
  mask-size:contain}
.maskmulti{display:inline-block;width:24px;height:24px;background-color:#333;mask-image:url(/multi.svg)}
.bgmulti{display:inline-block;width:24px;height:24px;background-image:url(/multi.svg)}
.big-ico{display:inline-block;width:96px;height:96px;background-color:#222;mask:url(/icon.svg) center/contain no-repeat}
.panel{width:600px;height:90px;background-color:#ececec;mask-image:url(/wave.svg);mask-size:100% 100%}
.sized{width:600px;height:90px}
.panel2{background-color:#ececec;mask-image:url(/wave.svg);mask-size:100% 100%}
.avatar{display:inline-flex;width:40px;height:40px;align-items:center;justify-content:center;background-color:#e0e0e0;
  mask:url(/squircle.svg) center/100% 100%;font:bold 14px sans-serif}
.avatar2{color:#555}
.av3{display:inline-block;width:40px;height:40px;background-color:#e0e0e0;mask:url(/squircle.svg) center/100% 100%}
.fade{width:600px;height:50px;background-color:#f6f6f6;mask-image:linear-gradient(#000,transparent);color:#222}
"""
ICON_BODY = """
<button id="bf" class="btn pb">Focus</button><button id="bh" class="btn pb">Hover</button>
<button id="bd" class="btn pb" disabled>Disabled</button><button id="bp" class="btn pb">Before</button>
<button id="br" class="btn"><span id="ir" class="ico"></span>Rule</button>
<button id="bi" class="btn"><span id="ii" style="display:inline-block;width:20px;height:20px;background-color:#222;
  mask-image:url(/icon.svg);mask-size:contain"></span>Inline</button>
<button id="bc" class="btn"><span id="ic" class="cur"></span>currentColor</button>
<button id="bg" class="btn"><span id="ig" class="grad"></span>Gradient</button>
<button id="bm" class="btn"><span id="im" class="multi"></span>Two masks</button>
<button id="bmm" class="btn"><span id="imm" class="maskmulti"></span>Multicolour mask</button>
<button id="bbm" class="btn"><span id="ibm" class="bgmulti"></span>Multicolour picture</button>
<button id="bb" class="btn"><span id="ib" class="big-ico"></span>96 px</button>
<button id="bav1" class="btn"><span id="av1" class="avatar">AB</span>Avatar</button>
<button id="bav2" class="btn"><span id="av2" class="avatar avatar2">CD</span>Avatar 2</button>
<button id="bav3" class="btn"><span id="av3" class="av3">EF</span>Avatar 3</button>
<div id="panel" class="panel"></div><div id="panel2" class="panel2 sized"></div>
<div id="fade" class="fade">Fading panel text</div>
"""
# (icon element, its button, pseudo-element or '')
ICONS = {"focus": ("bf", "bf", "::before"), "hover": ("bh", "bh", "::before"), "disabled": ("bd", "bd", "::before"),
         "before": ("bp", "bp", "::before"), "rule": ("ir", "br", ""), "inline": ("ii", "bi", ""),
         "currentColor": ("ic", "bc", ""), "gradient": ("ig", "bg", ""), "two-masks": ("im", "bm", ""),
         "multicolour-mask": ("imm", "bmm", ""), "multicolour-picture": ("ibm", "bbm", ""),
         "96px": ("ib", "bb", "")}

ANIM = [("gif", "/anim.gif"), ("gif-static", "/static.gif"), ("apng-as-png", "/anim.png"), ("apng", "/anim.apng"),
        ("png-static", "/static.png"), ("webp", "/anim.webp"), ("webp-static", "/static.webp"),
        ("avif", "/anim.avif"), ("avif-static", "/static.avif"), ("noext-gif", "/tile/anim"),
        ("noext-static", "/tile/static"), ("noext-webp", "/tile/anim-webp"), ("noext-octet", "/tile/anim-octet"),
        ("gif-nostore", "/anim.gif?nostore=1"),
        ("big-gif", "/big-anim.gif"), ("big-gif-static", "/big-static.gif"), ("big-apng-as-png", "/big-anim.png"),
        ("big-webp", "/big-anim.webp"), ("big-avif", "/big-anim.avif"), ("big-webp-static", "/big-static.webp"),
        ("big-noext", "/big/anim")]


def _page(title, css, body, script=""):
    return ("<!doctype html><html><head><meta charset=utf-8><title>%s</title><style>%s</style></head><body>%s%s"
            "</body></html>" % (title, css, body, ("<script>%s</script>" % script) if script else ""))


CANVAS_JS = """
function chart(id, opaque){var c=document.getElementById(id),g=c.getContext('2d');
 if(opaque){g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);}
 g.strokeStyle='rgba(0,0,0,.12)';for(var y=40;y<=180;y+=35){g.beginPath();g.moveTo(50,y);g.lineTo(480,y);g.stroke();}
 g.strokeStyle='#666';g.beginPath();g.moveTo(50,20);g.lineTo(50,180);g.lineTo(480,180);g.stroke();
 var cols=['#4e79a7','#f28e2b','#59a14f','#e15759'];
 for(var i=0;i<8;i++){g.fillStyle=cols[i%4];var h=30+((i*37)%120);g.fillRect(70+i*50,180-h,30,h);}
 g.fillStyle='#333';g.font='bold 16px sans-serif';g.fillText('Monthly sales',60,16);
 g.font='13px sans-serif';for(var j=0;j<8;j++)g.fillText('M'+(j+1),74+j*50,198);}
chart('c1',false);chart('c2',true);
(function(){var c=document.getElementById('c3'),g=c.getContext('2d');var cols=['#ffd54f','#ff8a80','#80d8ff','#ccff90','#fff'];
 for(var i=0;i<160;i++){g.fillStyle=cols[i%5];g.beginPath();g.arc((i*97)%500,(i*53)%210,4+(i%5),0,7);g.fill();}})();
"""

SHADOW_JS = """
function fill(host){var r=host.attachShadow({mode:'open'});
 r.innerHTML='<style>p{background:#fff;color:#222;padding:8px;margin:4px;border:1px solid #ddd}</style><p>Shadow text</p>';}
setTimeout(function(){fill(document.getElementById('s1'))},300);
setTimeout(function(){fill(document.getElementById('s2'))},6000);
setTimeout(function(){customElements.define('late-card',class extends HTMLElement{constructor(){super();fill(this);}})},6500);
setTimeout(function(){var p=document.createElement('p');p.id='later';p.textContent='Added later';
 document.getElementById('s1').shadowRoot.appendChild(p);},7000);
"""

THEME_CSS = ICON_CSS + """
html[data-theme=dark] body{background:#121212;color:#ddd}
html[data-theme=dark] .btn{background:#1e1e1e;color:#ddd;border-color:#444}
html[data-theme=dark] .ico{background-color:#ddd}
"""


def pages(other):
    """path -> (extra headers, html); other: the address of the other site (frames)."""
    anim_css = ("body{background:#fff;color:#222;margin:8px;font:15px sans-serif}"
                ".p{width:184px;height:56px;margin:3px;display:inline-block;color:#222;vertical-align:top}"
                ".p[id^=big]{height:96px;background-size:cover}" +
                "".join("#%s{background-image:url(%s)}" % (k, u) for k, u in ANIM))
    anim_body = "".join('<div class="p" id="%s">Caption %s</div>' % (k, k) for k, _ in ANIM)
    mini_css = ICON_CSS + ".p{width:250px;height:64px;color:#222;background-image:url(/anim.gif)}"
    mini = _page("mini", mini_css, '<button id="br" class="btn"><span id="ir" class="ico"></span>Rule</button>'
                 '<div class="p" id="gif">Caption</div>')
    dark_css = ("body{background:#121212;color:#ddd;margin:8px;font:14px sans-serif}"
                ".btn{background:#1e1e1e;color:#ddd;border:1px solid #444;padding:6px 10px;display:inline-flex;gap:6px}"
                ".ico{display:inline-block;width:20px;height:20px;background-color:#ddd;mask:url(/icon.svg) center/contain no-repeat}"
                "p{max-width:700px}")
    out = {
        "/icons": ({}, _page("icons", ICON_CSS, ICON_BODY)),
        "/anim": ({}, _page("anim", anim_css, anim_body)),
        "/photos": ({}, _page("photos", "body{background:#fff;color:#222;margin:8px}img{width:380px;margin:4px}",
                              '<img id="shot" src="/shot.png"><img id="product" src="/product.png">'
                              '<img id="snow" src="/snow.png"><img id="jpeg" src="/photo.jpg">'
                              '<img id="scaled" src="/shot-scaled.png"><img id="pure" src="/product-pure.png">')),
        "/captions": ({}, _page("captions",
                                "body{background:#fff;color:#222;margin:8px;font:16px sans-serif}"
                                ".hero{width:760px;height:150px;background-size:cover;position:relative;margin:6px}"
                                ".hero h2{position:absolute;left:24px;top:16px;margin:0;color:#222;font:bold 28px sans-serif}"
                                ".hero p{position:absolute;left:24px;top:64px;margin:0;color:#333}"
                                "#h1{background-image:url(/hero-mid.jpg)}#h2{background-image:url(/hero-light.jpg)}"
                                ".hero img{position:absolute;inset:0;width:760px;height:150px}",
                                '<div class="hero" id="h1"><h2 id="t1">Mid photo, rule</h2><p id="p1">Dark caption</p></div>'
                                '<div class="hero" id="h2"><h2 id="t2">Light photo, rule</h2><p id="p2">Dark caption</p></div>'
                                '<div class="hero" id="h3" style="background-image:url(/hero-mid.jpg)"><h2 id="t3">'
                                'Mid photo, inline</h2><p id="p3">Dark caption</p></div>'
                                '<div class="hero" id="h4"><img src="/hero-mid.jpg"><h2 id="t4">Mid photo, img</h2>'
                                '<p id="p4">Dark caption</p></div>')),
        "/canvas": ({}, _page("canvas", "body{background:#fff;color:#222;margin:8px}canvas{display:block;margin:6px}",
                              '<canvas id="c1" width="500" height="210"></canvas>'
                              '<canvas id="c2" width="500" height="210"></canvas><canvas id="c3" width="500" height="210"></canvas>',
                              CANVAS_JS)),
        "/shadow": ({}, _page("shadow", "body{background:#fff;color:#222;margin:8px}",
                              '<div id="s1"></div><div id="s2"></div><late-card id="s3"></late-card>', SHADOW_JS)),
        "/dark": ({}, _page("dark", dark_css, '<button class="btn" id="br"><span id="ir" class="ico"></span>Search</button>'
                            + "<p>" + "A page that is dark by its own design. " * 30 + "</p>")),
        "/dark-long": ({}, _page("dark", dark_css, '<button class="btn" id="br"><span id="ir" class="ico"></span>Search</button>'
                                 + "<p>" + "A page that is dark by its own design. " * 400 + "</p>")),
        "/theme-light-first": ({}, _page("theme", THEME_CSS, ICON_BODY)),
        "/theme-dark-first": ({}, _page("theme", THEME_CSS, ICON_BODY).replace("<html>", '<html data-theme="dark">')),
        "/frames": ({}, _page("frames", "body{background:#fff;color:#222;margin:8px}iframe{width:380px;height:140px;border:1px solid #ccc}",
                              '<iframe id="same" src="/mini"></iframe><iframe id="cross" src="%s/mini"></iframe>' % other)),
        "/mini": ({}, mini),
        "/csp": ({"Content-Security-Policy": "default-src 'self'; style-src 'self'; img-src 'self'; connect-src 'none'"},
                 '<!doctype html><html><head><title>csp</title><link rel="stylesheet" href="/csp.css"></head><body>'
                 '<button id="br" class="btn"><span id="ir" class="ico"></span>Rule</button>'
                 '<div class="p" id="gif">Caption gif</div><div class="p" id="gifs">Caption static</div></body></html>'),
        "/csp.css": ({"Content-Type": "text/css"}, ICON_CSS + ".p{width:250px;height:64px;color:#222}"
                     "#gif{background-image:url(/anim.gif)}#gifs{background-image:url(/static.gif)}"),
    }
    return out


def perf_page(icons=300, panels=40, paras=200):
    """A heavy page for the timings: many mask icons (30 icon rules with their hover rules), light
    tiles (static and animated), long text."""
    css = [ICON_CSS, ".p{width:240px;height:64px;display:inline-block;margin:3px;color:#222}"]
    for i in range(30):
        css.append(".i%d{display:inline-block;width:18px;height:18px;background-color:#2%d2;"
                   "mask:url(/icon.svg?i=%d) center/contain no-repeat}.btn:hover .i%d{background-color:#000}" % (i, i % 10, i, i))
    for i in range(panels):
        u = "/anim.gif?i=%d" % (i % 10) if i % 2 else "/static.png?i=%d" % (i % 10)
        css.append("#t%d{background-image:url(%s)}" % (i, u))
    body = ['<button class="btn"><span class="i%d"></span>Button %d</button>' % (i % 30, i) for i in range(icons)]
    body += ['<div class="p" id="t%d">Panel %d</div>' % (i, i) for i in range(panels)]
    body += ["<p>" + ("Paragraph %d of the page, plain text to scroll. " % i) * 6 + "</p>" for i in range(paras)]
    return _page("perf", "".join(css), "".join(body))
