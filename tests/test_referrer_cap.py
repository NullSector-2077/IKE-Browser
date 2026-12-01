"""Another site learns only the site a link came from, never the page (P-2 of
docs/review/evolution-1.1.37, section 10.7).

A page that asks for the full address to be sent (Referrer-Policy:
unsafe-url) gave the next site its path and query, tokens included, in the
navigation's Referer and in document.referrer, at every level: I.K.E.'s own
trimming (shields.py, `trim_referrer`) covers only sub-resources. Chromium's
CapReferrerToOriginOnCrossOrigin (as Firefox and Brave do) caps every
cross-origin referrer to the origin; the same site still gets the full
address. Two names point to one local server through the engine's resolver
rules."""

import http.server
import threading

import pytest

NO_PROXY_ENV = {"http_proxy": "", "https_proxy": "", "HTTP_PROXY": "", "HTTPS_PROXY": "", "all_proxy": "",
                "ALL_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}


@pytest.fixture
def sites():
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            host = (self.headers.get("Host") or "").split(":")[0]
            path = self.path.split("?")[0]
            seen.append({"host": host, "path": path, "referer": self.headers.get("Referer")})
            port = self.server.server_address[1]
            if path == "/secret/page":
                to = "http://b.test:%d/land" % port if "away" in self.path else "http://a.test:%d/land" % port
                body = ("<!doctype html><meta name=referrer content=unsafe-url><title>from</title>"
                        "<img src='http://b.test:%d/pixel.png'>"
                        "<script>setTimeout(function () { location.href = %r; }, 600)</script>" % (port, to))
                kind = "text/html"
            elif path == "/land":
                body = "<!doctype html><title>land</title><script>document.title = 'ref:' + document.referrer</script>"
                kind = "text/html"
            else:
                body, kind = "", "image/png"
            b = body.encode()
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass
    h = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=h.serve_forever, daemon=True).start()
    yield h.server_address[1], seen
    h.shutdown()


STEPS = r'''
def steps(ike, qapp, out):
    yield 300
    win = ike.windows[0]
    for name, url in (("away", "http://a.test:%(p)d/secret/page?token=42&away=1"),
                      ("home", "http://a.test:%(p)d/secret/page?token=42")):
        v = win.add_tab(url)
        for _ in range(150):
            if v.title().startswith("ref:"):
                break
            yield 50
        out[name] = v.title()[4:]
'''


@pytest.mark.parametrize("level", ["off", "balanced", "maximum"])
def test_another_site_gets_only_the_origin(run_ike, sites, level):
    port, seen = sites
    env = dict(NO_PROXY_ENV, QTWEBENGINE_CHROMIUM_FLAGS='--no-sandbox "--host-resolver-rules=MAP *.test 127.0.0.1"')
    out = run_ike(STEPS % {"p": port}, settings={"shield_level": level, "https_only": False}, env=env)
    origin = "http://a.test:%d/" % port
    full = "http://a.test:%d/secret/page?token=42" % port
    land = [r["referer"] for r in seen if r["path"] == "/land"]
    assert land and land[0] == origin, seen                               # another site: the origin only
    assert out["away"] == origin, out
    assert land[-1] == full and out["home"] == full, (seen, out)          # the same site: the page, as before
    pixel = [r["referer"] for r in seen if r["path"] == "/pixel.png"]
    assert pixel and all(p == origin for p in pixel), seen


def test_the_engine_is_asked_for_it():
    from ike import app
    assert "CapReferrerToOriginOnCrossOrigin" in app.PRIVACY_FEATURES
