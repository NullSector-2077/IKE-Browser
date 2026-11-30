"""The ways web pages put colour on the screen, one small page each, to tell which of them the
Dark Engine turns dark and readable (the owner, 2026-11-29: "the Dark Engine must know every
technique sites are built with"). Not part of the automatic tests: review_techniques.py serves
and photographs them, review_techniques_analyse.py judges them.

Each case is a light page: a box (#c) drawn with one technique, text in it (.t) and, where the
technique draws a picture or an icon, the thing that must stay visible (.v). What it should look
like with the Dark Engine:
  dark   the box dark, its text readable (the default)
  keep   a photo or a video: left as it is (compared with the page without dark mode)
  vis    the .v element stands out from the box (an icon, a logo, a chart)
"""

# (id, group, kind, css, html) - css and html of the box; /assets/ are review_fixtures' pictures
BOX = "#c{width:420px;min-height:130px;padding:12px;margin:8px;box-sizing:border-box;font:16px sans-serif}"
T = '<p class="t">The quick brown fox reads well here</p>'

CASES = [
    # --- how a colour is written ------------------------------------------------------------
    ("hex", "syntax", "dark", "#c{background:#fafafa;color:#333}", T),
    ("named", "syntax", "dark", "#c{background:whitesmoke;color:dimgray}", T),
    ("rgba", "syntax", "dark", "#c{background:rgba(255,255,255,1);color:rgba(0,0,0,.8)}", T),
    ("hsl", "syntax", "dark", "#c{background:hsl(40 30% 97%);color:hsl(0 0% 20%)}", T),
    ("hwb", "syntax", "dark", "#c{background:hwb(200 95% 0%);color:hwb(0 15% 80%)}", T),
    ("lab", "syntax", "dark", "#c{background:lab(97 0 2);color:lab(25 0 0)}", T),
    ("lch", "syntax", "dark", "#c{background:lch(97 2 90);color:lch(25 0 0)}", T),
    ("oklab", "syntax", "dark", "#c{background:oklab(.98 0 .01);color:oklab(.3 0 0)}", T),
    ("oklch", "syntax", "dark", "#c{background:oklch(.98 .01 90);color:oklch(.3 0 0)}", T),
    ("p3", "syntax", "dark", "#c{background:color(display-p3 .98 .98 .97);color:color(display-p3 .2 .2 .2)}", T),
    ("color-mix", "syntax", "dark", "#c{background:color-mix(in srgb, white 92%, #36c);color:color-mix(in srgb, black 80%, #36c)}", T),
    ("relative", "syntax", "dark", "#c{background:rgb(from #36c 245 248 252);color:rgb(from #fff 40 40 40)}", T),
    ("light-dark", "syntax", "dark", ":root{color-scheme:light dark}#c{background:light-dark(#fafafa,#1e1e1e);color:light-dark(#333,#ddd)}", T),
    ("light-dark-only-light", "syntax", "dark", ":root{color-scheme:light}#c{background:light-dark(#fafafa,#1e1e1e);color:light-dark(#333,#ddd)}", T),
    ("system", "syntax", "dark", "#c{background:Canvas;color:CanvasText}", T),
    ("currentcolor-bg", "syntax", "dark", "#c{color:#f5f5f5;background:currentColor}#c .t{color:#222}", T),
    ("important", "syntax", "dark", "#c{background:#fff!important;color:#333!important}", T),
    ("inline-style", "syntax", "dark", "", '<div id="c" style="background:#fff;color:#333">' + T + '</div>'),
    ("bgcolor", "syntax", "dark", "", '<table id="c" bgcolor="#ffffff"><tr><td><font color="#333333">' + T + '</font></td></tr></table>'),
    ("inherit", "syntax", "dark", "#w{background:#fff;color:#333}#c{background:inherit;color:inherit}", T),
    ("translucent-white", "syntax", "dark", "#c{background:rgba(255,255,255,.85);color:#333}", T),
    # --- colours held in variables -------------------------------------------------------------
    ("var", "variables", "dark", ":root{--bg:#fff;--fg:#222}#c{background:var(--bg);color:var(--fg)}", T),
    ("var-channels", "variables", "dark", ":root{--bg:255 255 255;--fg:34 34 34}#c{background:rgb(var(--bg));color:rgb(var(--fg))}", T),
    ("var-channels-comma", "variables", "dark", ":root{--bg:255,255,255;--fg:34,34,34}#c{background:rgba(var(--bg),1);color:rgba(var(--fg),1)}", T),
    ("var-hsl", "variables", "dark", ":root{--bg:0 0% 100%;--fg:222 47% 11%}#c{background:hsl(var(--bg));color:hsl(var(--fg))}", T),
    ("var-hsl-comma", "variables", "dark", ":root{--bg:0, 0%, 100%;--fg:0, 0%, 9%}#c{background:hsla(var(--bg), 1);color:hsla(var(--fg), 1)}", T),
    ("var-nested", "variables", "dark", ":root{--white:#fff;--surface:var(--white);--ink:#222;--text:var(--ink)}#c{background:var(--surface);color:var(--text)}", T),
    ("var-fallback", "variables", "dark", "#c{background:var(--nope,#fff);color:var(--nope2,#222)}", T),
    ("var-alpha", "variables", "dark", ":root{--o:1}#c{background:rgb(255 255 255 / var(--o));color:rgb(17 24 39 / var(--o))}", T),
    ("var-by-script", "variables", "dark", "#c{background:var(--js-bg);color:var(--js-fg)}",
     T + "<script>document.documentElement.style.setProperty('--js-bg','#fff');"
     "document.documentElement.style.setProperty('--js-fg','#222')</script>"),
    ("var-late-script", "variables", "dark", "#c{background:var(--late-bg,#eee);color:var(--late-fg,#444)}",
     T + "<script>setTimeout(function(){document.documentElement.style.setProperty('--late-bg','#fff');"
     "document.documentElement.style.setProperty('--late-fg','#222')},1500)</script>"),
    ("property", "variables", "dark", "@property --pbg{syntax:'<color>';inherits:true;initial-value:#fff}#c{background:var(--pbg);color:#222}", T),
    ("var-shorthand", "variables", "dark", ":root{--bg:#fff}#c{background:var(--bg) no-repeat;color:#222}", T),
    # --- gradients and pictures behind text -------------------------------------------------------
    ("linear", "gradients", "dark", "#c{background:linear-gradient(#fff,#f0f0f0);color:#222}", T),
    ("radial", "gradients", "dark", "#c{background:radial-gradient(circle,#fff,#eee);color:#222}", T),
    ("conic", "gradients", "dark", "#c{background:conic-gradient(#fff,#f3f3f3,#fff);color:#222}", T),
    ("repeating", "gradients", "dark", "#c{background:repeating-linear-gradient(45deg,#fff 0 10px,#f5f5f5 10px 20px);color:#222}", T),
    ("layers", "gradients", "dark", "#c{background:linear-gradient(rgba(255,255,255,.9),rgba(255,255,255,.9)),url(/assets/photo.jpg) center/cover;color:#222}", T),
    ("texture", "pictures", "dark", "#c{background:url(/assets/static.png);color:#222}", T),
    ("image-set", "pictures", "dark", "#c{background-image:image-set(url(/assets/static.png) 1x, url(/assets/static.png) 2x);color:#222}", T),
    ("svg-bg", "pictures", "dark", "#c{background:url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='40' height='40'%3E%3Crect width='40' height='40' fill='%23fafafa'/%3E%3Ccircle cx='20' cy='20' r='3' fill='%23eee'/%3E%3C/svg%3E\");color:#222}", T),
    ("backdrop", "pictures", "dark", "#c{background:url(/assets/big-static.webp) center/cover;color:#222}", T),
    ("border-image", "pictures", "dark", "#c{border:12px solid;border-image:linear-gradient(#fff,#eee) 1;background:#fff;color:#222}", T),
    # --- pictures that must stay visible ---------------------------------------------------------
    ("img-dark-logo", "images", "vis", "#c{background:#fff;color:#222}", '<img class="v" src="/assets/logo-dark.png" width="120" height="40">' + T),
    ("img-svg-icon", "images", "vis", "#c{background:#fff;color:#222}", '<img class="v" src="/assets/icon.svg" width="32" height="32">' + T),
    ("svg-fill", "images", "vis", "#c{background:#fff;color:#222}", '<svg class="v" width="32" height="32"><path fill="#222" d="M4 4h24v24H4z"/></svg>' + T),
    ("svg-default-fill", "images", "vis", "#c{background:#fff;color:#222}", '<svg class="v" width="32" height="32"><path d="M4 4h24v24H4z"/></svg>' + T),
    ("svg-currentcolor", "images", "vis", "#c{background:#fff;color:#222}", '<svg class="v" width="32" height="32"><path fill="currentColor" d="M4 4h24v24H4z"/></svg>' + T),
    ("svg-sprite", "images", "vis", "#c{background:#fff;color:#222}", '<svg width="0" height="0" style="position:absolute"><symbol id="s" viewBox="0 0 32 32"><path fill="#222" d="M4 4h24v24H4z"/></symbol></svg><svg class="v" width="32" height="32"><use href="#s"/></svg>' + T),
    ("svg-style", "images", "vis", "#c{background:#fff;color:#222}", '<svg class="v" width="32" height="32"><style>.p{fill:#222}</style><path class="p" d="M4 4h24v24H4z"/></svg>' + T),
    ("bg-icon", "images", "vis", "#c{background:#fff;color:#222}.v{display:inline-block;width:32px;height:32px;background:url(/assets/icon.svg) center/contain no-repeat}", '<span class="v"></span>' + T),
    ("mask-icon", "images", "vis", "#c{background:#fff;color:#222}.v{display:inline-block;width:24px;height:24px;background:#222;mask:url(/assets/icon.svg) center/contain no-repeat}", '<span class="v"></span>' + T),
    ("content-url", "images", "vis", "#c{background:#fff;color:#222}.v::before{content:url(/assets/icon.svg)}", '<span class="v"></span>' + T),
    ("list-image", "images", "vis", "#c{background:#fff;color:#222}ul{list-style-image:url(/assets/dot-dark.svg)}", '<ul class="v"><li class="t">An item of a list</li></ul>'),
    ("icon-font", "images", "vis", "#c{background:#fff;color:#222}.v{font:32px serif;color:#222}", '<span class="v">&#9733;&#9998;</span>' + T),
    ("filter-black", "images", "vis", "#c{background:#fff;color:#222}.v{filter:brightness(0)}", '<img class="v" src="/assets/logo-light.png" width="120" height="40">' + T),
    ("drop-shadow-tint", "images", "vis", "#c{background:#fff;color:#222}.v{filter:drop-shadow(0 0 0 #222)}", '<img class="v" src="/assets/icon.svg" width="32" height="32">' + T),
    ("photo", "images", "keep", "#c{background:#fff;color:#222}", '<img class="v" src="/assets/photo.jpg" width="200" height="110">'),
    ("video-poster", "images", "keep", "#c{background:#fff;color:#222}", '<video class="v" poster="/assets/photo.jpg" width="176" height="110"></video>'),
    ("picture-scheme", "images", "vis", "#c{background:#fff;color:#222}", '<picture class="v"><source srcset="/assets/logo-light.png" media="(prefers-color-scheme: dark)"><img src="/assets/logo-dark.png" width="120" height="40"></picture>' + T),
    # --- effects -----------------------------------------------------------------------------
    ("multiply", "effects", "vis", "#c{background:#f4f4f4;color:#222}.v{mix-blend-mode:multiply}", '<img class="v" src="/assets/product-white.jpg" width="160" height="100">' + T),
    ("bg-blend", "effects", "dark", "#c{background:url(/assets/static.png),#fff;background-blend-mode:multiply;color:#222}", T),
    ("opacity", "effects", "dark", "#c{background:#fff;color:#222;opacity:.95}", T),
    ("backdrop-filter", "effects", "dark", "#c{background:rgba(255,255,255,.7);backdrop-filter:blur(8px);color:#222}", T),
    ("text-shadow-colour", "effects", "dark", "#c{background:#fff}.t{color:transparent;text-shadow:0 0 0 #333}", T),
    ("white-glow", "effects", "dark", "#c{background:#fff;color:#222;box-shadow:0 0 30px 20px #fff}", T),
    ("page-invert", "effects", "dark", "#c{background:#000;color:#ddd;filter:invert(1)}", T),
    # --- the browser's own parts -------------------------------------------------------------------
    ("form", "controls", "dark", "#c{background:#fff;color:#222}", '<input class="t" value="A field"> <select><option>Option</option></select> <button>Button</button> <textarea>Text</textarea>'),
    ("form-light-scheme", "controls", "dark", "#c{background:#fff;color:#222;color-scheme:light}", '<input class="t" value="A field"> <select><option>Option</option></select>'),
    ("accent", "controls", "vis", "#c{background:#fff;color:#222}input{accent-color:#36c}", '<input class="v" type="checkbox" checked> <input type="range"> <progress value="60" max="100"></progress>' + T),
    ("mark-code", "controls", "dark", "#c{background:#fff;color:#222}", '<p class="t">Some <mark>marked</mark> and <code>code</code> and <kbd>Ctrl</kbd> text</p>'),
    ("placeholder", "controls", "dark", "#c{background:#fff;color:#222}input::placeholder{color:#999}", '<input class="t" placeholder="Search the site">'),
    ("scrollbar", "controls", "dark", "#c{background:#fff;color:#222;height:130px;overflow:auto;scrollbar-color:#ccc #fff}", T + "<p>More</p>" * 8),
    ("dialog", "controls", "dark", "dialog{background:#fff;color:#222;border:0}", '<dialog id="c" open>' + T + '</dialog>'),
    # --- what scripts build -------------------------------------------------------------------------
    ("insert-rule", "scripts", "dark", "", T + "<style id='x'></style><script>document.getElementById('x').sheet.insertRule('#c{background:#fff;color:#222}',0)</script>"),
    ("adopted", "scripts", "dark", "", T + "<script>var s=new CSSStyleSheet();s.replaceSync('#c{background:#fff;color:#222}');document.adoptedStyleSheets=[s]</script>"),
    ("shadow-open", "scripts", "dark", "", "<div id='h'></div><script>var r=document.getElementById('h').attachShadow({mode:'open'});"
     "r.innerHTML='<style>#c{width:420px;min-height:130px;padding:12px;margin:8px;background:#fff;color:#222;font:16px sans-serif}</style><div id=\"c\">" + T.replace('"', '\\"') + "</div>'</script>"),
    ("shadow-closed", "scripts", "dark", "", "<div id='h'></div><script>var r=document.getElementById('h').attachShadow({mode:'closed'});"
     "r.innerHTML='<style>#c{width:420px;min-height:130px;padding:12px;margin:8px;background:#fff;color:#222;font:16px sans-serif}</style><div id=\"c\">" + T.replace('"', '\\"') + "</div>'</script>"),
    ("web-animation", "scripts", "dark", "#c{color:#222}", T + "<script>document.getElementById('c').animate([{backgroundColor:'#fff'},{backgroundColor:'#fafafa'}],{duration:100000,iterations:Infinity})</script>"),
    ("inline-by-script", "scripts", "dark", "", T + "<script>setTimeout(function(){var c=document.getElementById('c');c.style.background='#fff';c.style.color='#222'},1200)</script>"),
    ("hover-state", "scripts", "dark", "#c{background:#fff;color:#222}#c:hover{background:#f0f0f0}", T),
    ("iframe-srcdoc", "scripts", "dark", "iframe{width:400px;height:110px;border:0}", '<iframe id="c" srcdoc="<body style=\'margin:0;background:#fff;color:#222;font:16px sans-serif\'><p>The quick brown fox reads well here</p></body>"></iframe>'),
    ("canvas-white", "scripts", "vis", "#c{background:#fff;color:#222}", '<canvas class="v" width="380" height="100"></canvas><script>var g=document.querySelector("canvas").getContext("2d");g.fillStyle="#fff";g.fillRect(0,0,380,100);g.fillStyle="#333";g.font="16px sans-serif";g.fillText("A chart drawn on white",10,30);g.fillStyle="#4e79a7";g.fillRect(10,50,60,40);g.fillRect(90,40,60,50)</script>'),
    # --- CSS structure ------------------------------------------------------------------------------
    ("layer", "structure", "dark", "@layer base{#c{background:#fff;color:#222}}", T),
    ("nesting", "structure", "dark", "#w{& #c{background:#fff;color:#222}}", T),
    ("has", "structure", "dark", "#c:has(.t){background:#fff;color:#222}", T),
    ("container", "structure", "dark", "#w{container-type:inline-size}@container (min-width:100px){#c{background:#fff;color:#222}}", T),
    ("scope", "structure", "dark", "@scope (#w){#c{background:#fff;color:#222}}", T),
    ("media-light", "structure", "dark", "@media (prefers-color-scheme: light){#c{background:#fff;color:#222}}#c{background:#fff;color:#222}", T),
    ("import", "structure", "dark", "@import url(/assets/case-import.css);", T),
    ("cross-origin-css", "structure", "dark", "", T + '<link rel="stylesheet" href="__OTHER__/assets/case-cross.css?nocors=1">'),
    ("keyframes", "structure", "dark", "@keyframes k{from{background:#fff}to{background:#fafafa}}#c{animation:k 100s infinite alternate;color:#222}", T),
    ("transition", "structure", "dark", "#c{background:#fff;color:#222;transition:background 60s}", T),
    # --- more of what pages commonly do ---------------------------------------------------------------
    ("zebra", "common", "dark", "#c{background:#fff;color:#222}table{border-collapse:collapse;width:100%}"
     "tr:nth-child(even){background:#f6f8fa}td{border-bottom:1px solid #e1e4e8;padding:4px}",
     '<table><tr><td class="t">Row one</td></tr><tr><td class="t">Row two</td></tr><tr><td>Row three</td></tr></table>'),
    ("hr-fieldset", "common", "dark", "#c{background:#fff;color:#222}fieldset{border:1px solid #ddd;background:#fafafa}",
     '<fieldset><legend>Legend</legend><p class="t">Inside a fieldset</p></fieldset><hr>'),
    ("inset-shadow-bg", "common", "dark", "#c{background:#fff;color:#222}input{box-shadow:0 0 0 1000px #fff inset;color:#222;border:1px solid #ccc}",
     '<input class="t" value="Filled by the browser">'),
    ("skeleton", "common", "dark", "@keyframes sh{from{background-position:-200px 0}to{background-position:200px 0}}"
     "#c{background:#fff;color:#222}.sk{height:16px;margin:6px 0;background:linear-gradient(90deg,#eee 25%,#f5f5f5 50%,#eee 75%);"
     "background-size:400px 100%;animation:sh 1.5s infinite}", T + '<div class="sk"></div><div class="sk"></div><div class="sk"></div>'),
    ("svg-sprite-external", "common", "vis", "#c{background:#fff;color:#222}",
     '<svg class="v" width="32" height="32"><use href="/assets/sprite.svg#box"/></svg>' + T),
    ("svg-illustration", "common", "vis", "#c{background:#fff;color:#222}",
     '<img class="v" src="/assets/illustration.svg" width="380" height="130">'),
    ("embed-svg", "common", "vis", "#c{background:#fff;color:#222}", '<embed class="v" src="/assets/illustration.svg" width="380" height="130">'),
    ("iframe-cross", "common", "dark", "iframe{width:400px;height:110px;border:0}", '<iframe id="c" src="__OTHER__/assets/framed.html"></iframe>'),
    ("sticky-header", "common", "dark", "#c{background:#fff;color:#222}header{position:sticky;top:0;background:rgba(255,255,255,.95);"
     "border-bottom:1px solid #eee;padding:6px}", '<header class="t">A header that stays on top</header>' + T),
    ("fade-overlay", "common", "dark", "#c{background:#fff;color:#222;position:relative}#c::after{content:'';position:absolute;"
     "left:0;right:0;bottom:0;height:70px;background:linear-gradient(rgba(255,255,255,0),#fff)}", T + T),
    ("marker", "common", "dark", "#c{background:#fff;color:#222}li::marker{color:#333}", '<ul><li class="t">A list item</li><li>Another</li></ul>'),
    # --- the page itself ----------------------------------------------------------------------------
    ("html-bg", "page", "dark", "html{background:#fff}body{background:transparent;color:#222}", T),
    ("scheme-light", "page", "dark", ":root{color-scheme:light}#c{background:#fff;color:#222}", T),
    ("caption-overlay", "page", "dark", "#c{background:linear-gradient(rgba(255,255,255,.75),rgba(255,255,255,.75)),url(/assets/hero-mid.jpg) center/cover;color:#222}", T),
]


# the second part: marks drawn on shapes of their own (icons, badges, counters)
from techniques_buttons import CASES as _BUTTONS  # noqa: E402
from techniques_layers import CASES as _LAYERS  # noqa: E402

CASES = CASES + _LAYERS + _BUTTONS


def page(case, other):
    cid, group, kind, css, html = case
    body = html if 'id="c"' in html or "id='c'" in html or "id=\\\"c\\\"" in html else '<div id="c">%s</div>' % html
    body = body.replace("__OTHER__", other)
    return ("<!doctype html><html><head><meta charset=utf-8><title>%s</title><style>body{background:#fff;color:#222;"
            "margin:0}%s%s</style></head><body><div id='w'>%s</div></body></html>" % (cid, BOX, css, body))


EXTRA_CSS = {
    "/assets/case-import.css": "#c{background:#fff;color:#222}",
    "/assets/case-cross.css": "#c{background:#fff;color:#222}",
}
DOT = '<svg xmlns="http://www.w3.org/2000/svg" width="8" height="8"><circle cx="4" cy="4" r="4" fill="#222"/></svg>'


def extra_assets():
    """pictures of the techniques not in review_fixtures: a dark logo and a light one on
    transparency, a product photographed on white (for multiply), a dark list bullet"""
    import io

    from PIL import Image, ImageDraw
    from review_fixtures import _noise
    out = {}
    for name, ink in (("logo-dark.png", (30, 30, 30, 255)), ("logo-light.png", (245, 245, 245, 255))):
        im = Image.new("RGBA", (240, 80), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.polygon([(8, 72), (40, 8), (72, 72)], fill=ink)
        for x in range(90, 230, 28):
            d.rectangle([x, 16, x + 20, 64], fill=ink)
        buf = io.BytesIO()
        im.save(buf, "PNG")
        out["/assets/" + name] = ("image/png", buf.getvalue())
    im = Image.new("RGB", (320, 200), (255, 255, 255))
    d = ImageDraw.Draw(im)
    d.ellipse([90, 30, 230, 170], fill=(200, 60, 50))
    d.rectangle([140, 10, 180, 40], fill=(90, 90, 90))
    im = _noise(im, 2.0, 7)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    out["/assets/product-white.jpg"] = ("image/jpeg", buf.getvalue())
    out["/assets/dot-dark.svg"] = ("image/svg+xml", DOT.encode())
    out["/assets/sprite.svg"] = ("image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg"><symbol id="box" '
                                 b'viewBox="0 0 32 32"><path fill="#222" d="M4 4h24v24H4z"/></symbol></svg>')
    out["/assets/illustration.svg"] = ("image/svg+xml", b'<svg xmlns="http://www.w3.org/2000/svg" width="380" height="130">'
                                       b'<rect width="380" height="130" fill="#fff"/><path d="M10 70 L90 20 L170 60 L250 15 L370 50" '
                                       b'stroke="#333" stroke-width="3" fill="none"/><circle cx="90" cy="20" r="6" fill="#36c"/></svg>')
    out["/assets/framed.html"] = ("text/html", b'<!doctype html><body style="margin:0;background:#fff;color:#222;font:16px sans-serif">'
                                  b'<p>The quick brown fox reads well here</p></body>')
    for k, v in EXTRA_CSS.items():
        out[k] = ("text/css", v.encode())
    return out
