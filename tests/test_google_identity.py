"""One identity everywhere, on Google's sites too (native compatibility layer,
experimental; docs/review/web-compat-deep-2026-12.md).

From 1.1.27 to 1.1.47 Google's sites were told I.K.E. was a current Firefox,
and the same request still carried the engine's client hints (the high-entropy
ones Google asks for named Chromium 140 in full), the page kept every trait of
Blink and its workers said Chrome 140: a browser that contradicts itself, the
"wildly inconsistent" result qutebrowser met with the same idea. Now:

- every request, page, frame and worker of every site presents the engine's
  own identity: the same Chrome major in the User-Agent, in Sec-CH-UA, in the
  high-entropy hints a site asks for with Accept-CH and in
  navigator.userAgentData, the same platform (Linux) everywhere, no empty
  client hint;
- FedCM is off (Qt WebEngine has no account chooser: a FedCM call never
  gives a token): window.IdentityCredential is absent, so Google's sign-in
  library takes its popup and redirect flows;
- one exception, qutebrowser's quirk "ua-google": with "Make sign-in work"
  on, the requests to accounts.google.com (Google's sign-in) carry a current
  Firefox in the User-Agent header only; their client hints, the sign-in
  page's JavaScript and its workers keep the engine's identity;
- Google's services keep the user's level: no "Compatibility" or "off" forced
  (PayPal's and Stripe's stay as they were).

SIMULATION: Google's host names are mapped to a local server
(--host-resolver-rules), over https with a certificate of the test's own (the
engine sends client hints and userAgentData to secure origins only); the
server answers like Google (Accept-CH for the high-entropy hints, measured on
accounts.google.com on 2026-12-06) and records each request's headers.
"""

import re
import ssl
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

# the proxy of the environment would see Google's names, not the local server
NO_PROXY_ENV = {"http_proxy": "", "https_proxy": "", "HTTP_PROXY": "", "HTTPS_PROXY": "", "all_proxy": "",
                "ALL_PROXY": "", "no_proxy": "*", "NO_PROXY": "*"}

HOSTS = ("www.google.com", "aistudio.google.com", "accounts.google.com", "www.gstatic.com",
         "shop.example.test", "www.example.test")

# accounts.google.com's own answer (2026-12-06): the high-entropy hints, and
# the permission for the frames it embeds
ACCEPT_CH = ("Sec-CH-UA-Arch, Sec-CH-UA-Bitness, Sec-CH-UA-Full-Version, Sec-CH-UA-Full-Version-List, "
             "Sec-CH-UA-Model, Sec-CH-UA-WoW64, Sec-CH-UA-Form-Factors, Sec-CH-UA-Platform, "
             "Sec-CH-UA-Platform-Version")

REPORT = b"""<script>
window.R = null;
var W = new Worker(URL.createObjectURL(new Blob(["postMessage([navigator.userAgent, " +
  "navigator.userAgentData ? JSON.stringify(navigator.userAgentData.brands) : '', " +
  "navigator.userAgentData ? navigator.userAgentData.platform : ''])"], {type: 'text/javascript'})));
Promise.all([
  new Promise(function (ok) { W.onmessage = function (e) { ok(e.data); }; }),
  navigator.userAgentData ? navigator.userAgentData.getHighEntropyValues(['fullVersionList'])
    .then(function (v) { return JSON.stringify(v.fullVersionList); }) : Promise.resolve(''),
  fetch('/res-same', {cache: 'no-store'}).catch(function () {})
]).then(function (v) {
  window.R = {host: location.hostname, ua: navigator.userAgent,
    brands: navigator.userAgentData ? JSON.stringify(navigator.userAgentData.brands) : '',
    platform: navigator.userAgentData ? navigator.userAgentData.platform : '',
    full: v[1], chrome: 'chrome' in window, idc: 'IdentityCredential' in window,
    worker: v[0]};
  if (window.top !== window) window.top.postMessage(JSON.stringify(window.R), '*');
});
</script>"""

PAGES = {
    "www.google.com": b"<!doctype html><title>g</title>" + REPORT,
    "aistudio.google.com": b"<!doctype html><title>a</title>" + REPORT,
    # another site with Google's sign-in embedded
    "shop.example.test": b"<!doctype html><title>s</title>" + REPORT +
                         b"<iframe src='https://accounts.google.com/gsi/button'></iframe>",
    "accounts.google.com": b"<!doctype html><title>b</title>" + REPORT,
}
FRAMES = b"""<script>window.frames_ = []; window.addEventListener('message', function (e) {
  window.frames_.push(e.data); });</script>"""


def _certificate(folder):
    """A certificate of the test's own for every host name of HOSTS."""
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


@pytest.fixture
def site(tmp_path_factory):
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            host = self.headers.get("Host", "").split(":")[0]
            seen.append({"host": host, "path": self.path,
                         "headers": {k.lower(): v for k, v in self.headers.items()}})
            body = PAGES.get(host, b"ok") if not self.path.startswith("/res") else b"ok"
            if body != b"ok" and self.path == "/":
                body = FRAMES + body
            self.send_response(200)
            self.send_header("Content-Type", "text/html" if body != b"ok" else "text/plain")
            self.send_header("Content-Length", str(len(body)))
            if body != b"ok":
                self.send_header("Accept-CH", ACCEPT_CH)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(*(str(f) for f in _certificate(tmp_path_factory.mktemp("cert"))))
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv.server_address[1], seen
    srv.shutdown()


STEPS = r'''
import json
from PyQt6.QtCore import QUrl

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    for host in ("www.google.com", "aistudio.google.com", "shop.example.test"):
        done = {}
        view.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        view.load(QUrl("https://%s/" % host))
        while "ok" not in done:
            yield 20
        res = {}
        for _ in range(300):
            view.page().runJavaScript("JSON.stringify([window.R, window.frames_ || []])", 0,
                                      lambda r, res=res: res.__setitem__("r", r))
            while "r" not in res:
                yield 20
            page, frames = json.loads(res.pop("r") or "[null, []]")
            if page and (host != "shop.example.test" or frames):
                break
            yield 100
        out[host] = {"page": page, "frames": [json.loads(f) for f in frames]}
    c = ike.config
    out["levels"] = [c.level_for(h) for h in ("aistudio.google.com", "accounts.google.com",
                                               "console.cloud.google.com", "www.paypal.com",
                                               "login.live.com")]
    out["handsoff"] = [c.sensitive_hands_off(h) for h in ("aistudio.google.com", "www.paypal.com")]
'''


def run(run_ike, site, settings):
    port, seen = site
    rules = ", ".join("MAP %s 127.0.0.1:%d" % (h, port) for h in HOSTS)
    # the test's own certificate is accepted (IKE_ALLOW_UNSAFE_ENGINE keeps the switch in tests)
    env = dict(NO_PROXY_ENV, QTWEBENGINE_CHROMIUM_FLAGS='--no-sandbox "--host-resolver-rules=%s" '
               '--ignore-certificate-errors' % rules)
    base = {"shield_level": "balanced", "login_compat": True}
    base.update(settings)
    out = run_ike(STEPS, settings=base, env=env, timeout=180)
    assert "error" not in out, out.get("error")
    return out, seen


def chrome_major(ua):
    m = re.search(r"Chrome/(\d+)\.", ua)
    assert m and "Firefox" not in ua and "X11; Linux x86_64" in ua, ua
    return m.group(1)


def brand_major(brands):
    """The Chromium version of a Sec-CH-UA header or of userAgentData's brands."""
    m = re.search(r'"Chromium";v="(\d+)', brands) or re.search(r'"brand":"Chromium","version":"(\d+)', brands)
    assert m, brands
    return m.group(1)


def test_the_firefox_of_the_calendar():
    from ike import osinfo
    assert osinfo.firefox_major(date(2026, 11, 24)) == 161
    assert osinfo.firefox_major(date(2026, 12, 21)) == 161          # never ahead of a release
    assert osinfo.firefox_major(date(2027, 11, 24)) == 161 + 365 // 28
    assert osinfo.firefox_major(date(2025, 1, 1)) == 161            # a wrong clock: never older
    assert osinfo.firefox_user_agent(170) == "Mozilla/5.0 (X11; Linux x86_64; rv:170.0) Gecko/20100101 Firefox/170.0"


def test_google_sites_by_name():
    from ike.config import google_site
    for h in ("google.com", "www.google.com", "aistudio.google.com", "accounts.google.com",
              "www.google.it", "google.co.uk", "www.google.com.br", "www.gstatic.com",
              "fonts.googleapis.com", "accounts.youtube.com"):
        assert google_site(h), h
    for h in ("notgoogle.com", "google.com.evil.example", "www.youtube.com", "youtube.com",
              "google.example.test", "www.doubleclick.net", "www.google-analytics.com",
              "googletagmanager.com", ""):
        assert not google_site(h), h


@pytest.mark.parametrize("settings", [{}, {"shield_level": "maximum"}, {"login_compat": False},
                                      {"site_opts": {"google.com": {"fp": False}}}],
                         ids=["balanced", "maximum", "no-sign-in-help", "no-fp-protection"])
def test_one_identity_everywhere(run_ike, site, settings):
    out, seen = run(run_ike, site, settings)
    pages = [out[h]["page"] for h in ("www.google.com", "aistudio.google.com", "shop.example.test")]
    signin = [f for f in out["shop.example.test"]["frames"] if f["host"] == "accounts.google.com"]
    assert all(pages) and signin, out
    major = chrome_major(pages[0]["ua"])

    # JavaScript: the page, the embedded sign-in and their workers say the same
    for r in pages + signin:
        assert r["ua"] == pages[0]["ua"] and r["chrome"], r
        assert brand_major(r["brands"]) == major and r["platform"] == "Linux", r
        assert brand_major(r["full"]) == major, r
        w_ua, w_brands, w_platform = r["worker"]
        assert w_ua == r["ua"] and brand_major(w_brands) == major and w_platform == "Linux", r
        assert not r["idc"], r                                     # FedCM off

    # headers: every request, the high-entropy hints a site asked for included;
    # the sign-in host's User-Agent: the calendar's Firefox, with the sign-in help on
    from ike import osinfo
    signin_ua = settings.get("login_compat", True) and osinfo.firefox_user_agent()
    for r in seen:
        h = r["headers"]
        if signin_ua and r["host"] == "accounts.google.com":
            assert h.get("user-agent") == signin_ua, r
        else:
            assert chrome_major(h.get("user-agent", "")) == major, r
        hints = {k: v for k, v in h.items() if k.startswith("sec-ch-ua")}
        assert all(v != "" for v in hints.values()), r              # never an emptied hint
        if "sec-ch-ua" in hints:
            assert brand_major(hints["sec-ch-ua"]) == major, r
            assert hints.get("sec-ch-ua-platform") == '"Linux"', r
    # (a frame of another site gets them only where its page delegates them)
    asked = [r["headers"] for r in seen if r["path"] == "/res-same"
             and r["host"] in ("www.google.com", "aistudio.google.com")]
    assert len(asked) == 2 and all(brand_major(h["sec-ch-ua-full-version-list"]) == major for h in asked), asked

    # the protections stay on: the user's level, no hands-off for Google (PayPal's kept)
    level = settings.get("shield_level", "balanced")
    login = "compatibility" if settings.get("login_compat", True) else level
    assert out["levels"] == [level, level, level, "compatibility", login], out
    assert out["handsoff"] == [False, True], out


def test_nothing_changes_with_the_shield_off(run_ike, site):
    out, seen = run(run_ike, site, {"shield_level": "off"})
    page = out["aistudio.google.com"]["page"]
    major = chrome_major(page["ua"])
    assert brand_major(page["brands"]) == major and page["chrome"], page
    for r in seen:
        assert chrome_major(r["headers"].get("user-agent", "")) == major, r
