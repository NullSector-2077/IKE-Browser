"""Referrer trimming (1.1.18, independent review), and the request interceptor's other rules.

At Balanced and above a cross-site request's Referer is cut to the origin of
the page. Until 1.1.18 the shield added a Referer even where the page's
referrer policy sends none (no-referrer, same-origin): the engine then
cancelled the request, so pictures and scripts of other sites failed on those
pages with the shield on and loaded with it off. Now only a Referer the
request carries is cut, to its own origin.

The other rules are judged on requests made up in the browser (FAKE_REQUEST):
what the interceptor does with each answer of the filter lists, the sensitive
services and payments it leaves alone, a request that belongs to no page.
"""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000"
                    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
POLICIES = ("", "no-referrer", "same-origin", "unsafe-url")

STEPS = r'''
from PyQt6.QtCore import QUrl

def steps(ike, qapp, out):
    v = ike.windows[0].current_view()
    yield 500
    for pol in POLICIES:
        done = {}
        v.page().loadFinished.connect(lambda ok, done=done: done.setdefault("ok", ok))
        v.load(QUrl(BASE + "/page/full/path?" + pol))
        while "ok" not in done:
            yield 20
        yield 800
    out["done"] = True
'''


def test_cross_site_requests_keep_the_pages_referrer_policy(run_ike):
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.startswith("/page"):
                pol = self.path.split("?", 1)[1] if "?" in self.path else ""
                meta = '<meta name="referrer" content="%s">' % pol if pol else ""
                body = ('<!doctype html>%s<img src="http://localhost:%d/img.png?%s">'
                        % (meta, self.server.server_address[1], pol)).encode()
                kind = "text/html"
            else:
                seen[self.path.split("?", 1)[1]] = self.headers.get("Referer")
                body, kind = PNG, "image/png"
            self.send_response(200)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    try:
        out = run_ike("BASE = %r\nPOLICIES = %r\n" % (base, POLICIES) + STEPS,
                      settings={"shield_level": "balanced", "trim_referrer": True})
    finally:
        srv.shutdown()
    assert out.get("done"), out
    origin = base + "/"
    # every picture arrived (none cancelled), with no more than the page's own policy allows
    assert set(seen) == set(POLICIES), seen
    assert seen[""] == origin, seen                      # the engine's default: the origin
    assert seen["no-referrer"] is None and seen["same-origin"] is None, seen
    assert seen["unsafe-url"] == origin, seen            # the full address cut to the origin


# --- two more request rules of the independent review (1.1.18) --------------------
FAKE_REQUEST = r'''
from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInfo as I

class Fake:
    """What the request interceptor reads of a request, without a network."""
    def __init__(self, url, rtype, first="", initiator="", method=b"GET", sent=None):
        self.url, self.rtype = QUrl(url), rtype
        self.first, self.init = QUrl(first), QUrl(initiator)
        self.method, self.sent = method, sent or {}
        self.redirected = self.blocked = None
        self.headers = {}
    def requestUrl(self): return self.url
    def resourceType(self): return self.rtype
    def firstPartyUrl(self): return self.first
    def initiator(self): return self.init
    def requestMethod(self): return self.method
    def httpHeaders(self): return self.sent
    def redirect(self, u): self.redirected = u.toString()
    def block(self, b): self.blocked = b
    def setHttpHeader(self, k, v): self.headers[bytes(k)] = bytes(v)
'''
FAKE = FAKE_REQUEST + r'''
def steps(ike, qapp, out):
    yield 300
    ike.config["custom_filters"] = "||tracker.example^"
    ike.blocker.load()
    yield 300
    while ike.blocker.building:
        yield 50
    icp = ike.shields.interceptor
    # an http address of a sensitive service is still made secure
    f = Fake("http://myaccount.google.com/", I.ResourceType.ResourceTypeMainFrame)
    icp.interceptRequest(f)
    out["upgrade"] = f.redirected
    # a tracker's own request from a page of the tracker's site goes the free way...
    g = Fake("https://www.tracker.example/pixel.gif", I.ResourceType.ResourceTypeImage,
             first="https://tracker.example/frame")
    icp.interceptRequest(g)
    out["page"] = g.blocked
    # ...but not one of its service worker, which has no page (no first party)
    h = Fake("https://www.tracker.example/pixel.gif", I.ResourceType.ResourceTypeImage,
             initiator="https://tracker.example")
    icp.interceptRequest(h)
    out["worker"] = h.blocked
'''


def test_sensitive_services_upgraded_and_no_free_way_without_a_page(run_ike):
    out = run_ike(FAKE, settings={"shield_level": "balanced", "https_only": True})
    assert out["upgrade"] == "https://myaccount.google.com/", out
    assert out["page"] is None, out                  # Balanced: a site's own request, the free way
    assert out["worker"] is True, out                # no page known: checked against the lists


# --- the interceptor's other rules, step by step (1.2.0: its tests before it was split) ----
ANSWERS = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    sh, icp = ike.shields, ike.shields.interceptor
    answers = {}
    # what the filter lists answer for each address, as the engine would (blocker.request_action)
    ike.blocker.request_action = lambda url, source, rtype, method="GET": answers.get(url, ("allow", None))

    def ask(name, url, rtype, answer, first="https://news.example/", initiator="", method=b"GET"):
        answers[url] = answer
        f = Fake(url, rtype, first=first, initiator=initiator, method=method)
        icp.interceptRequest(f)
        out[name] = [f.blocked, f.redirected, sorted(k.decode() for k in f.headers)]

    # a redirect of the lists is obeyed only to a data: address (the engine's own resources)
    ask("data", "https://ads.example/a.js", RT.ResourceTypeScript, ("redirect", "data:text/javascript,"))
    ask("elsewhere", "https://ads.example/b.png", RT.ResourceTypeImage, ("redirect", "https://evil.example/x.png"))
    # a whole page the lists block: the window is told why (securebar.py)
    ask("page", "https://bad.example/", RT.ResourceTypeMainFrame, ("block", None), first="")
    out["page_kept"] = "https://bad.example/" in sh.blocked_pages
    # a rewrite only takes tracking parameters away: same scheme, host and path, and only a GET
    ask("rewrite", "https://shop.example/p?track=1&id=2", RT.ResourceTypeImage,
        ("rewrite", "https://shop.example/p?id=2"))
    ask("rewrite_host", "https://shop.example/q?track=1", RT.ResourceTypeImage, ("rewrite", "https://evil.example/q"))
    ask("rewrite_path", "https://shop.example/r?track=1", RT.ResourceTypeImage, ("rewrite", "https://shop.example/x"))
    ask("rewrite_scheme", "https://shop.example/t?track=1", RT.ResourceTypeImage,
        ("rewrite", "http://shop.example/t"))
    ask("rewrite_post", "https://shop.example/s?track=1", RT.ResourceTypeXhr, ("rewrite", "https://shop.example/s"),
        method=b"POST")
    # a request of no page and no initiator is its own page, and not known: no free way
    ask("no_page", "https://www.own.example/pixel.gif", RT.ResourceTypeImage, ("block", None), first="")
    ask("own_page", "https://cdn.own.example/pixel.gif", RT.ResourceTypeImage, ("block", None),
        first="https://www.own.example/")
    out["stats"] = {h: {k: v for k, v in sh.stats.get(h, {}).items() if v}
                    for h in ("news.example", "bad.example", "www.own.example")}
'''


def test_the_filter_lists_answers_are_checked_before_they_are_obeyed(run_ike):
    out = run_ike(ANSWERS, settings={"shield_level": "balanced", "send_gpc": True})
    assert out["data"] == [None, "data:text/javascript,", []], out
    assert out["elsewhere"] == [True, None, []], out                # blocked, never sent elsewhere
    assert out["page"] == [True, None, []] and out["page_kept"] is True, out
    assert out["rewrite"] == [None, "https://shop.example/p?id=2", []], out
    for name in ("rewrite_host", "rewrite_path", "rewrite_scheme", "rewrite_post"):
        assert out[name] == [None, None, ["Sec-GPC"]], (name, out)   # left as it was, and goes on
    assert out["no_page"] == [True, None, []], out
    assert out["own_page"] == [None, None, ["Sec-GPC"]], out          # Balanced: the site's own, free way
    assert out["stats"] == {"news.example": {"scripts": 1, "ads": 1, "params": 1},
                            "bad.example": {"ads": 1}, "www.own.example": {"ads": 1}}, out


HANDS_OFF = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    sh, icp = ike.shields, ike.shields.interceptor
    # every address is one the filter lists block: only what the shield leaves alone goes through
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("block", None)

    def ask(name, url, rtype, first="https://www.paypal.com/signin"):
        f = Fake(url, rtype, first=first)
        icp.interceptRequest(f)
        out[name] = [f.blocked, f.redirected, sorted(k.decode() for k in f.headers)]

    # PayPal's sign-in is opened over https, and nothing else is done to it
    ask("http", "http://www.paypal.com/signin", RT.ResourceTypeMainFrame, first="")
    out["upgraded"] = "www.paypal.com" in sh.upgraded
    # the upgraded address that follows is the same page: its counts are kept
    ask("continued", "https://www.paypal.com/signin", RT.ResourceTypeMainFrame, first="")
    out["kept"] = [sh.stats.get("www.paypal.com", {}).get("https"),
                   "https://www.paypal.com/signin" in sh.redirected]
    ask("page", "https://www.paypal.com/home", RT.ResourceTypeMainFrame, first="")
    out["reset"] = sh.stats.get("www.paypal.com")                    # a new page: its counts start again
    # its own parts and Google's are left alone; another company's tracker on it is not
    ask("own", "https://www.paypalobjects.com/x.js", RT.ResourceTypeScript)
    ask("tracker", "https://tracker.example/t.gif", RT.ResourceTypeImage)
    # PayPal's and Stripe's parts of any shop are never blocked or changed
    ask("shop_payment", "https://js.stripe.com/v3/", RT.ResourceTypeScript, first="https://shop.example/")
    ask("shop_tracker", "https://tracker.example/t.gif", RT.ResourceTypeImage, first="https://shop.example/")
'''


def test_sensitive_services_and_payments_are_left_alone(run_ike):
    out = run_ike(HANDS_OFF, settings={"shield_level": "balanced", "https_only": True, "send_gpc": True})
    assert out["http"] == [None, "https://www.paypal.com/signin", []] and out["upgraded"] is True, out
    assert out["continued"] == [None, None, []] and out["kept"] == [1, False], out
    assert out["page"] == [None, None, []] and out["reset"] is None, out
    assert out["own"] == [None, None, []], out
    assert out["tracker"] == [True, None, []], out
    assert out["shop_payment"] == [None, None, []], out
    assert out["shop_tracker"] == [True, None, []], out


LEVEL_HEADERS = FAKE_REQUEST + r'''
RT = I.ResourceType
SENT = {b"rtt": b"150", b"Sec-CH-UA-Full-Version-List": b'"Chromium";v="140.0.7339.1"', b"Device-Memory": b"4",
        b"Referer": b"https://www.page.example:8443/article?id=1"}

def steps(ike, qapp, out):
    yield 300
    icp = ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("allow", None)
    for site in ("balanced.example", "strict.example", "maximum.example", "nofp.example", "compat.example"):
        f = Fake("https://cdn.other.example/x.png", RT.ResourceTypeImage,
                 first="https://www.%s/article" % site, sent=dict(SENT))
        icp.interceptRequest(f)
        out[site] = {bytes(k).decode(): bytes(v).decode() for k, v in f.headers.items()}
'''


def test_a_sites_own_level_sets_the_headers_of_its_requests(run_ike):
    """The level of the page a request belongs to decides what its headers say: the network
    of the client hints (Balanced and above), the browser's short version and the memory
    (Kontrol and above), the one language (Kontrol) or English (Maximum) where the profile's
    own differs, and the Referer cut to its origin, its port kept (Balanced and above)."""
    out = run_ike(LEVEL_HEADERS, settings={
        "shield_level": "balanced", "send_gpc": True, "trim_referrer": True, "accept_language": "de-DE,de,en-US,en",
        "site_levels": {"strict.example": "strict", "maximum.example": "maximum", "nofp.example": "strict",
                        "compat.example": "compatibility"},
        "site_opts": {"nofp.example": {"fp": False}}})
    referer = {"Referer": "https://www.page.example:8443/"}
    assert out["balanced.example"] == {"Sec-GPC": "1", "rtt": "50", **referer}, out
    strict = {"Sec-GPC": "1", "rtt": "50", "Sec-CH-UA-Full-Version-List": '"Chromium";v="140.0.0.0"',
              "Device-Memory": "8", **referer}
    assert out["strict.example"] == {**strict, "Accept-Language": "de-DE,de;q=0.9"}, out
    assert out["maximum.example"] == {**strict, "Accept-Language": "en-US,en;q=0.9"}, out
    assert out["nofp.example"] == {"Sec-GPC": "1", **referer}, out      # the protection off on the site
    assert out["compat.example"] == {"Sec-GPC": "1"}, out


PAGES = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    sh, icp = ike.shields, ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("block", None)
    quiet = type(icp)(sh, quiet=True)

    def ask(name, url, rtype, first="", initiator="", by=icp):
        f = Fake(url, rtype, first=first, initiator=initiator)
        by.interceptRequest(f)
        out[name] = [f.blocked, f.redirected, sorted(k.decode() for k in f.headers)]
    sh.requests.clear()
    # a request of no page (a service worker's) is judged by the site that started it
    ask("worker_off", "https://tracker.example/t.js", RT.ResourceTypeScript, initiator="https://news.example")
    ask("worker_on", "https://tracker.example/t.js", RT.ResourceTypeScript, initiator="https://shop.example")
    # a public page's request to the home network is stopped, and nothing more is done or counted
    ask("home", "http://192.168.1.1/admin?utm_source=x", RT.ResourceTypeImage,
        first="https://shop.example/", initiator="https://shop.example")
    # the requests of I.K.E.'s own pages (quiet) are judged the same, and never counted
    ask("quiet", "https://tracker.example/q.js", RT.ResourceTypeScript, first="https://shop.example/", by=quiet)
    out["requests"] = dict(sh.requests)
    out["page_sites"] = {k: sorted(v) for k, v in sh.page_sites.items()}      # the other sites a page loaded
    out["stats"] = {h: {k: v for k, v in sh.stats.get(h, {}).items() if v}
                    for h in ("news.example", "shop.example", "tracker.example")}
'''


def test_a_request_is_judged_by_its_page_and_counted_for_it(run_ike):
    out = run_ike(PAGES, settings={"shield_level": "balanced", "site_levels": {"news.example": "off"}})
    assert out["worker_off"] == [None, None, []], out                 # its site's level: Off
    assert out["worker_on"] == [True, None, []], out
    assert out["home"] == [True, None, []], out
    assert out["quiet"] == [True, None, []], out
    assert out["requests"] == {"news.example": 1, "shop.example": 1}, out
    assert out["page_sites"] == {"shop.example": ["tracker.example"]}, out
    assert out["stats"] == {"news.example": {}, "shop.example": {"scripts": 1}, "tracker.example": {}}, out


NEW_PAGE = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    sh, icp = ike.shields, ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("allow", None)

    def ask(name, url):
        f = Fake(url, RT.ResourceTypeMainFrame)
        icp.interceptRequest(f)
        out[name] = [f.redirected, {k: v for k, v in sh.stats.get("news.example", {}).items() if v},
                     url in sh.redirected]
    # the tracking parameters taken away: the page is sent to its clean address...
    ask("tracked", "https://news.example/a?utm_source=x")
    # ...which is the same page: its counts are kept, and the redirect is forgotten
    ask("clean", "https://news.example/a")
    # the same address opened again is a new page: its counts start again
    ask("again", "https://news.example/a")
'''


def test_a_new_page_starts_its_counts_again(run_ike):
    out = run_ike(NEW_PAGE, settings={"shield_level": "balanced", "strip_tracking_params": True})
    assert out["tracked"] == ["https://news.example/a", {"params": 1}, False], out
    assert out["clean"] == [None, {"params": 1}, False], out
    assert out["again"] == [None, {}, False], out


OWN_BLOCKED = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    sh, icp = ike.shields, ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("block", None)
    notes = out["notes"] = []

    class Diagnosis:
        def note(self, scope, host, kind):
            notes.append([host, kind])

        def page_started(self, scope, host):
            pass
    sh.diagnosis = Diagnosis()

    def ask(name, url, rtype):
        f = Fake(url, rtype, first="https://www.own.example/")
        icp.interceptRequest(f)
        out[name] = f.blocked
    ask("own_script", "https://cdn.own.example/a.js", RT.ResourceTypeScript)
    ask("other_script", "https://ads.example/b.js", RT.ResourceTypeScript)
    ask("own_image", "https://cdn.own.example/i.png", RT.ResourceTypeImage)
    out["stats"] = {k: v for k, v in sh.stats.get("www.own.example", {}).items() if v}
'''


def test_the_sites_own_parts_the_lists_block_are_evidence_for_the_diagnosis(run_ike):
    """At Kontrol the lists judge a site's own requests too: a script, a sound or a fetch of
    its own that they block is noted for the diagnosis of a broken site (incompat.py)."""
    out = run_ike(OWN_BLOCKED, settings={"shield_level": "balanced", "site_levels": {"own.example": "strict"}})
    assert [out["own_script"], out["other_script"], out["own_image"]] == [True, True, True], out
    assert out["notes"] == [["www.own.example", "own:script"]], out
    assert out["stats"] == {"scripts": 2, "ads": 1}, out


HEADERS_KEPT = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    icp = ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("allow", None)
    # a site's own request, and another site's whose Referer is already the page's origin
    for name, url, referer in (("own", "https://cdn.page.example/x.png", b"https://www.page.example/article?id=1"),
                               ("origin", "https://cdn.other.example/y.png", b"https://www.page.example/")):
        f = Fake(url, RT.ResourceTypeImage, first="https://www.page.example/article", sent={b"Referer": referer})
        icp.interceptRequest(f)
        out[name] = sorted(bytes(k).decode() for k in f.headers)
'''


def test_what_the_request_already_says_right_is_not_written_again(run_ike):
    """A site's own request keeps its full Referer, a Referer already cut to the origin is
    left as it is, and a profile that already asks for English sends its own Accept-Language
    at Maximum: a header written by the shield moves to the end of the request's headers, an
    order no Chromium has."""
    out = run_ike(HEADERS_KEPT, settings={"shield_level": "maximum", "trim_referrer": True,
                                          "accept_language": "en-US,en"})
    for name in ("own", "origin"):
        assert "Referer" not in out[name] and "Accept-Language" not in out[name], out


CONSENT = FAKE_REQUEST + r'''
RT = I.ResourceType

def steps(ike, qapp, out):
    yield 300
    icp = ike.shields.interceptor
    ike.blocker.request_action = lambda url, source, rtype, method="GET": ("block", None)
    f = Fake("https://consent.example/banner.js", RT.ResourceTypeScript, first="https://news.example/")
    icp.interceptRequest(f)
    out["blocked"] = f.blocked
'''


def test_the_cookie_notice_lists_alone_are_obeyed(run_ike):
    """With the ad lists off and the cookie notice lists on, the lists still judge each request."""
    out = run_ike(CONSENT, settings={"shield_level": "balanced", "comp_adblock": False, "comp_consent": True})
    assert out["blocked"] is True, out
