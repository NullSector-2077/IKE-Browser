"""The search theme in the real browser (1.1.40, searchtheme.py): the default
engines' pages in KDE Breeze's colours, one switch in Settings > Search.

SIMULATION: the engines' host names are mapped to a local server
(--host-resolver-rules), over https with a certificate of the test's own (the
theme is for https pages only); the pages are small copies of the engines'
structure, nothing comes from the network.

Checked: off by default and then nothing in any profile or page; on, the light
and the dark palette (the Dark Engine and the engine's own dark mode), nothing
of the page changed but its colours (the same elements, texts, order, style
sheets and layout), no theme on any other site, in a frame or outside the
engines' search pages, the switch taking effect at once both ways, YouTube's
results only (a page changed in place is followed), a strict
Content-Security-Policy, Maximum's protection the same with the theme on."""

import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_google_identity import NO_PROXY_ENV
from test_security import JS

HOSTS = ("www.startpage.com", "duckduckgo.com", "www.youtube.com", "www.example.test")

RESULTS = """<!doctype html><html><head><title>%s</title>
<style>body { background: #ffffff; color: #112233; margin: 0; font: 14px sans-serif }
header { background: #ffffff; border-bottom: 1px solid #dddddd; height: 40px }
.result-title { color: #0000ee } .description { color: #333333 }</style></head>
<body><header id="h"><div class="home-btn-logo"><button id="logo" role="link" title="Startpage home page"><svg width="90" height="20"></svg></button></div>
<div class="search-form-container" id="field" style="border-radius: 20px"><input id="q" name="q" value="kde"></div>
<div class="go-ad-free-button-wrapper" id="promo"><button>Go Ad-Free</button></div>
<button id="pill" style="border-radius: 20px">More</button><button id="sw" role="switch" style="border-radius: 20px">on</button></header>
<div class="w-gl"><div class="result"><a class="result-title" href="/a"><h2>One</h2></a>
<p class="description">first result</p></div>
<div class="result"><a class="result-title" href="/b"><h2>Two</h2></a>
<p class="description">second result</p></div></div>
%s</body></html>"""

PAGES = {
    "/do/search?q=kde": RESULTS % ("s", "<iframe id='f' src='/do/search?q=frame'></iframe>"),
    "/do/search?q=frame": RESULTS % ("frame", ""),
    "/other": RESULTS % ("other path", ""),
    "/results?search_query=kde": """<!doctype html><html><head><title>y</title>
<style>body { background: #ffffff } ytd-search { display: block; background: #ffffff; height: 50px }
#masthead { background: #ffffff; height: 30px }</style></head>
<body><div id="masthead">YouTube</div><ytd-search><div id="r">results</div></ytd-search></body></html>""",
    "/?q=kde": RESULTS % ("csp", ""),
}
CSP = {"/?q=kde": "default-src 'none'; style-src 'self'; script-src 'none'"}


def _certificate(folder):
    import datetime

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, HOSTS[0])])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=2))
            .add_extension(x509.SubjectAlternativeName([x509.DNSName(h) for h in HOSTS]), critical=False)
            .sign(key, hashes.SHA256()))
    cert_file, key_file = folder / "cert.pem", folder / "key.pem"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    return cert_file, key_file


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            body = PAGES.get(self.path, "ok").encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            if self.path in CSP:
                self.send_header("Content-Security-Policy", CSP[self.path])
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(*(str(f) for f in _certificate(tmp_path_factory.mktemp("cert"))))
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1]
    srv.shutdown()


STEPS = JS + r'''
from PyQt6.QtCore import QUrl

PAGE = """JSON.stringify({
  html: getComputedStyle(document.documentElement).backgroundColor,
  body: getComputedStyle(document.body).backgroundColor,
  text: getComputedStyle(document.body).color,
  header: getComputedStyle(document.getElementById('h') || document.body).backgroundColor,
  link: (document.querySelector('.result-title h2') ? getComputedStyle(document.querySelector('.result-title h2')).color : ''),
  titles: Array.from(document.querySelectorAll('h2')).map(function (e) { return e.textContent; }),
  nodes: document.getElementsByTagName('*').length,
  styles: document.styleSheets.length,
  order: Array.from(document.querySelectorAll('h2, p, header, input')).map(function (e) {
    return e.tagName + (e.textContent || e.value || '').trim().slice(0, 12); }).join(';'),
  input: (function () { var q = document.getElementById('q'); if (!q) return null; var r = q.getBoundingClientRect();
    return r.width > 20 && r.height > 5 && getComputedStyle(q).visibility === 'visible'; })(),
  logo: (function () { var l = document.getElementById('logo'); return l ? getComputedStyle(l, '::after').content : ''; })(),
  logo_svg: (function () { var l = document.querySelector('#logo svg'); return l ? getComputedStyle(l).display : ''; })(),
  promo: (function () { var p = document.getElementById('promo'); return p ? getComputedStyle(p).display : ''; })(),
  frame: (function () { try { var d = document.getElementById('f').contentDocument;
    return getComputedStyle(d.body).backgroundColor; } catch (e) { return 'none'; } })(),
  scheme: getComputedStyle(document.documentElement).colorScheme,
  shapes: ['field', 'pill', 'sw'].map(function (i) { var e = document.getElementById(i);
    return e ? getComputedStyle(e).borderTopLeftRadius : ''; })
})"""

def app_js(view, code):
    box = {}
    view.page().runJavaScript(code, 1, lambda r: box.setdefault("r", r))
    for _ in range(200):
        if "r" in box:
            break
        yield 20
    return box.get("r")

def look(view, url):
    yield from load(view, url)
    yield 300
    return json.loads((yield from js(view, PAGE)) or "{}")

def steps(ike, qapp, out):
    from ike import searchtheme
    view = ike.windows[0].current_view()
    base = "https://www.startpage.com/do/search?q=kde"
    out["off"] = yield from look(view, base)
    out["off_scripts"] = [s.name() for s in view.page().profile().scripts().toList()
                          if s.name().startswith("ike-search-theme")]
    others_off = sorted(s.name() for s in view.page().profile().scripts().toList()
                        if not s.name().startswith("ike-search-theme"))
    # the theme's scripts say when they run (only for this test): on the engines' hosts only
    searchtheme._JS = "window.__ikeRan = (window.__ikeRan || 0) + 1;\n" + searchtheme._JS
    searchtheme._memo.clear()
    ike.config["search_theme"] = True
    ike.search_theme_changed()
    yield 200
    out["now"] = json.loads((yield from js(view, PAGE)) or "{}")     # the open page, at once
    out["on"] = yield from look(view, base)
    out["ran"] = yield from app_js(view, "window.__ikeRan || 0")
    out["on_scripts"] = sorted(s.name() for s in view.page().profile().scripts().toList()
                               if s.name().startswith("ike-search-theme"))
    out["others_on"] = sorted(s.name() for s in view.page().profile().scripts().toList()
                              if not s.name().startswith("ike-search-theme")) == others_off
    out["main_world"] = yield from js(view, "typeof window.__ikeSearchTheme")
    out["other_site"] = yield from look(view, "https://www.example.test/do/search?q=kde")
    out["other_ran"] = yield from app_js(view, "window.__ikeRan || 0")
    out["other_path"] = yield from look(view, "https://www.startpage.com/other")
    out["csp"] = yield from look(view, "https://duckduckgo.com/?q=kde")
    # YouTube: its results only, and a page changed in place
    yield from load(view, "https://www.youtube.com/results?search_query=kde")
    yt = "JSON.stringify([getComputedStyle(document.querySelector('ytd-search')).backgroundColor, getComputedStyle(document.getElementById('masthead')).backgroundColor, getComputedStyle(document.body).backgroundColor])"
    out["yt"] = json.loads((yield from js(view, yt)) or "[]")
    yield from js(view, "history.pushState({}, '', '/watch?v=abc'); 1")
    yield 400
    out["yt_watch"] = json.loads((yield from js(view, yt)) or "[]")
    yield from js(view, "history.pushState({}, '', '/results?search_query=kde2'); 1")
    yield 400
    out["yt_back"] = json.loads((yield from js(view, yt)) or "[]")
    # off again: at once, then nothing
    yield from load(view, base)
    ike.config["search_theme"] = False
    ike.search_theme_changed()
    yield 300
    out["off_now"] = json.loads((yield from js(view, PAGE)) or "{}")
    out["off_scripts_again"] = [s.name() for s in view.page().profile().scripts().toList()
                                if s.name().startswith("ike-search-theme")]
'''


def run(run_ike, site, settings, steps=STEPS):
    rules = ", ".join("MAP %s 127.0.0.1:%d" % (h, site) for h in HOSTS)
    env = dict(NO_PROXY_ENV, QTWEBENGINE_CHROMIUM_FLAGS='--no-sandbox "--host-resolver-rules=%s" '
               '--ignore-certificate-errors' % rules)
    out = run_ike(steps, settings=settings, env=env, timeout=150)
    assert "error" not in out, out.get("error")
    return out


LIGHT_BG = "rgb(239, 240, 241)"
WHITE = "rgb(255, 255, 255)"


def same_page(a, b):
    """Nothing of the page's content changes: its elements, texts, order and style sheets; the search
    field there and usable (the results' cards take some room, the logo gives way to the name)."""
    for key in ("titles", "nodes", "styles", "order"):
        assert a[key] == b[key], (key, a[key], b[key])
    assert b["input"] is True, b


def test_off_by_default_then_light(run_ike, site):
    out = run(run_ike, site, {})
    off, on = out["off"], out["on"]
    # off (the default): the site as it is, no script in the profile
    assert off["body"] == WHITE and off["html"] in ("rgba(0, 0, 0, 0)", WHITE), off
    assert out["off_scripts"] == [], out["off_scripts"]
    # on: Breeze Light at once on the open page and on the next load
    for got in (out["now"], on):
        assert got["html"] == LIGHT_BG and got["body"] == LIGHT_BG, got
        assert got["header"] == "rgb(252, 252, 252)", got
        assert got["link"] == "rgb(23, 96, 143)", got
        assert got["text"] == "rgb(27, 30, 32)", got
        assert got["scheme"] == "light", got
        assert got["shapes"] == ["6px", "5px", "20px"], got          # KDE's corners; a switch stays round
        assert got["logo"] == '"Startpage"' and got["logo_svg"] == "none", got     # the name, not the logo
        assert got["promo"] == "none", got                                        # no self-promotion
        same_page(off, got)
    assert on["frame"] == WHITE, on                       # a frame keeps its own colours
    assert out["ran"] == 1, out                             # the profile's script ran once, in this page
    assert out["main_world"] == "undefined", out            # the page cannot reach the theme
    assert out["others_on"] is True                         # every other script of the profile as before
    assert len(out["on_scripts"]) == 10, out["on_scripts"]  # one per engine (all light)
    # nothing anywhere else: another site with the same page, another path of the engine's site
    assert out["other_site"]["body"] == WHITE and out["other_ran"] == 0, out["other_site"]
    assert out["other_path"]["body"] == WHITE, out["other_path"]
    # a strict policy: the page works as before (the theme's sheet is not an inline style)
    assert out["csp"]["titles"] == ["One", "Two"], out["csp"]
    # YouTube: its results' part only, never its masthead or a video's page
    assert out["yt"] == [LIGHT_BG, WHITE, WHITE], out["yt"]
    assert out["yt_watch"] == [WHITE, WHITE, WHITE], out["yt_watch"]
    assert out["yt_back"] == [LIGHT_BG, WHITE, WHITE], out["yt_back"]
    # off again: at once, and the profile's scripts gone
    assert off["shapes"] == ["20px", "20px", "20px"], off
    assert off["logo"] in ("none", "normal") and off["logo_svg"] != "none" and off["promo"] == "block", off
    assert out["off_now"]["body"] == WHITE and out["off_now"]["html"] == off["html"], out["off_now"]
    assert out["off_now"]["shapes"] == ["20px", "20px", "20px"], out["off_now"]
    same_page(off, out["off_now"])
    assert out["off_scripts_again"] == []


@pytest.mark.parametrize("engine", ["ike", "engine"])
def test_dark(run_ike, site, engine):
    """Pages dark (the Dark Engine or the engine's own dark mode): the dark mode's own colours; the
    theme gives KDE's shapes, the results' cards, their titles and the engine's name (the owner, 2026-12-02)."""
    out = run(run_ike, site, {"dark_mode": "on", "dark_engine": engine})
    off, on = out["off"], out["on"]
    for key in ("html", "body", "text", "header"):
        assert on[key] == off[key], (key, off[key], on[key])      # the dark mode's own colours
    assert on["link"] == "rgb(61, 174, 233)", on                   # KDE's blue on the results' titles only
    assert on["shapes"] == ["6px", "5px", "20px"], on
    assert on["logo"] == '"Startpage"' and on["promo"] == "none", on
    same_page(off, on)
    assert len(out["on_scripts"]) == 10, out["on_scripts"]
    assert all(n.endswith(":dark") for n in out["on_scripts"]), out["on_scripts"]
    assert out["yt"] == out["yt_watch"], out


def test_maximum_and_a_site_set_light(run_ike, site):
    """Maximum: the protection's scripts are the same with the theme on; a site the
    user keeps light while pages are dark has the light palette."""
    out = run(run_ike, site, {"shield_level": "maximum", "dark_mode": "on",
                              "dark_exclude": ["www.startpage.com"]})
    assert out["others_on"] is True
    assert out["on"]["body"] == LIGHT_BG, out["on"]                # light: Breeze's colours
    assert "ike-search-theme:Startpage:light" in out["on_scripts"], out["on_scripts"]
    assert "ike-search-theme:DuckDuckGo:dark" in out["on_scripts"], out["on_scripts"]
