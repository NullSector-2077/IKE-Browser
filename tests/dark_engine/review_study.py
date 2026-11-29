"""The Dark Engine review of 1.1.34: the pages of review_fixtures.py in the real browser,
with the Dark Engine off and on, each run in its own temporary profile. Not part of the
automatic tests (run it by its path). Writes, for the copy of I.K.E. under test
(IKE_TEST_APP, default: this repository), the screenshots and what the pages hold, then the
measured figures (review_analyse.py).

    REVIEW_OUT=DIR REVIEW_NAME=base IKE_TEST_APP=/path/to/copy \\
        python3 -m pytest -q tests/dark_engine/review_study.py -k pages
    REVIEW_OUT=DIR REVIEW_NAME=base REVIEW_RUNS=7 ... -k perf          first paint and scrolling
    IKE_TEST_SANDBOX=1 (as a user other than root): the engine's sandbox on

Site Isolation is I.K.E.'s own default (--site-per-process); the runs record the renderer
processes (their sandbox state and the frame of the other site in a process of its own).
"""

import json
import os
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import review_fixtures as fx
from test_security import JS

OUT = Path(os.environ.get("REVIEW_OUT", "/tmp/ike-dark-review"))
NAME = os.environ.get("REVIEW_NAME", "run")
RUNS = int(os.environ.get("REVIEW_RUNS", "5"))
DARK = {"dark_mode": "on", "dark_engine": "ike"}
LIGHT = {"dark_mode": "off", "dark_engine": "ike"}


@pytest.fixture(scope="module")
def servers():
    assets = fx.assets()
    hits = Counter()
    lock = threading.Lock()
    other = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            u = urlsplit(self.path)
            if u.path == "/__hits":
                with lock:
                    data = json.dumps(dict(hits)).encode()
                    if "reset" in u.query:
                        hits.clear()
                self._send(200, {"Content-Type": "application/json", "Cache-Control": "no-store"}, data)
                return
            with lock:
                hits["%s:%s%s" % (self.server.server_address[1], u.path, "?" + u.query if u.query else "")] += 1
            if u.path in assets:
                ctype, data = assets[u.path]
                cache = "no-store" if "nostore" in parse_qs(u.query) else "max-age=600"
                self._send(200, {"Content-Type": ctype, "Cache-Control": cache,
                                 "Access-Control-Allow-Origin": "*"}, data)
                return
            if u.path == "/perf":
                self._send(200, {"Content-Type": "text/html; charset=utf-8"}, fx.perf_page().encode())
                return
            page = fx.pages(other["url"]).get(u.path)
            if page is None:
                self.send_error(404)
                return
            headers, body = page
            h = {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store"}
            h.update(headers)
            self._send(200, h, body.encode())

        def _send(self, code, headers, data):
            self.send_response(code)
            for k, v in headers.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srvs = []
    for host in ("127.0.0.1", "localhost"):
        s = ThreadingHTTPServer((host, 0), H)
        s.daemon_threads = True
        threading.Thread(target=s.serve_forever, daemon=True).start()
        srvs.append(s)
    site = "http://127.0.0.1:%d" % srvs[0].server_address[1]
    other["url"] = "http://localhost:%d" % srvs[1].server_address[1]
    yield site, other["url"]
    for s in srvs:
        s.shutdown()


HELPERS = JS + r'''
import json, os, time, urllib.request
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest

def run(target, code, world=0):
    box = {}
    target.runJavaScript(code, world, lambda r: box.setdefault("r", r))
    for _ in range(300):
        if "r" in box:
            break
        yield 20
    return box.get("r")

def read(target, body, world=0):
    v = yield from run(target, "JSON.stringify((function(){" + body + "})())", world)
    return json.loads(v) if v else None

def hits(reset=True):
    with urllib.request.urlopen(SITE + "/__hits" + ("?reset=1" if reset else "")) as r:
        return json.loads(r.read().decode())

def processes():
    """the engine's processes: their kind, sandbox (seccomp) and namespaces (Chromium rewrites
    its processes' titles: the command line is one string)"""
    out = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\0", b" ").decode("utf-8", "replace")
            if "QtWebEngineProcess" not in cmd.split(" ")[0]:
                continue
            kind = next((c.split("=", 1)[1] for c in cmd.split(" ") if c.startswith("--type=")), "?")
            status = dict(l.split(":", 1) for l in open("/proc/%s/status" % pid).read().splitlines() if ":" in l)
            out.append({"type": kind, "seccomp": status.get("Seccomp", "").strip(),
                        "nspid": status.get("NSpid", "").strip(), "no_sandbox": "--no-sandbox" in cmd,
                        "site_per_process": "--site-per-process" in cmd})
        except Exception:
            continue
    return out

def shot(view, name):
    view.grab().toImage().save(os.path.join(OUTDIR, name + ".png"))
'''

STATS = "return window.__ikeDEStats ? Object.assign({}, window.__ikeDEStats) : null"

ICON_READ = r'''
var I = %s, out = {};
function st(id, ps) { return getComputedStyle(document.getElementById(id), ps || null); }
function r(id) { var b = document.getElementById(id).getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; }
for (var k in I) { var a = I[k]; if (!document.getElementById(a[0])) continue;
  var s = st(a[0], a[2]);
  out[k] = {bg: s.backgroundColor, img: s.backgroundImage.slice(0, 80), mask: s.maskImage.slice(0, 60),
            btn: st(a[1]).backgroundColor, text: st(a[1]).color, rect: r(a[0]), brect: r(a[1]), pseudo: a[2]}; }
['panel', 'panel2', 'fade'].forEach(function (id) { if (document.getElementById(id)) out[id] = {bg: st(id).backgroundColor}; });
out._avatars = {}; ['av1', 'av2', 'av3'].forEach(function (id) { if (document.getElementById(id))
  out._avatars[id] = {bg: st(id).backgroundColor, color: st(id).color}; });
out._focus = document.activeElement && document.activeElement.id;
out._hover = !!document.querySelector('#bh:hover');
out._body = getComputedStyle(document.body).backgroundColor;
return out;
''' % json.dumps(fx.ICONS)

READS = {
    "icons": ICON_READ,
    "anim": r'''var A = %s, out = {};
      A.forEach(function (a) { var e = document.getElementById(a[0]), s = getComputedStyle(e), b = e.getBoundingClientRect();
        out[a[0]] = {img: s.backgroundImage.slice(0, 70), color: s.color, cls: e.className, shadow: s.textShadow.slice(0, 20), rect: [b.left, b.top, b.width, b.height]}; });
      return out;''' % json.dumps(fx.ANIM),
    "photos": r'''var out = {}; document.querySelectorAll('img').forEach(function (i) { var b = i.getBoundingClientRect();
      out[i.id] = {cls: i.className, filter: getComputedStyle(i).filter, rect: [b.left, b.top, b.width, b.height]}; });
      return out;''',
    "captions": r'''var out = {}; ['t1','p1','t2','p2','t3','p3','t4','p4','h1','h2','h3'].forEach(function (id) {
      var e = document.getElementById(id), s = getComputedStyle(e), b = e.getBoundingClientRect();
      out[id] = {color: s.color, shadow: s.textShadow, img: s.backgroundImage.slice(0, 40), cls: e.className,
                 rect: [b.left, b.top, b.width, b.height]}; }); return out;''',
    "canvas": r'''var out = {}; ['c1','c2','c3'].forEach(function (id) { var e = document.getElementById(id), b = e.getBoundingClientRect();
      out[id] = {cls: e.className, filter: getComputedStyle(e).filter, rect: [b.left, b.top, b.width, b.height]}; });
      out._body = getComputedStyle(document.body).backgroundColor; return out;''',
    "shadow": r'''var out = {}; ['s1','s2','s3'].forEach(function (id) { var h = document.getElementById(id), r = h.shadowRoot;
      var p = r && r.querySelector('p'); out[id] = p ? {bg: getComputedStyle(p).backgroundColor, color: getComputedStyle(p).color}
      : null; }); var l = document.getElementById('s1').shadowRoot; l = l && l.getElementById('later');
      out.later = l ? {bg: getComputedStyle(l).backgroundColor, color: getComputedStyle(l).color} : null; return out;''',
    "dark": ICON_READ,
    "dark-long": ICON_READ,
    "theme-light-first": ICON_READ,
    "theme-dark-first": ICON_READ,
    "frames": r'''var f = document.getElementById('same').contentDocument, out = {};
      var i = f.getElementById('ir'), g = f.getElementById('gif');
      out.same = {icon: getComputedStyle(i).backgroundColor, btn: getComputedStyle(f.getElementById('br')).backgroundColor,
                  gif: getComputedStyle(g).backgroundImage.slice(0, 60)};
      return out;''',
    "csp": r'''var out = {}, s = function (id) { return getComputedStyle(document.getElementById(id)); };
      out.icon = s('ir').backgroundColor; out.btn = s('br').backgroundColor; out.gif = s('gif').backgroundImage.slice(0, 60);
      out.gifs = s('gifs').backgroundImage.slice(0, 60); out.body = getComputedStyle(document.body).backgroundColor;
      return out;''',
}
WAIT = {"shadow": 11500, "anim": 3000, "captions": 3500, "canvas": 2500, "photos": 3000}

PAGES_STEPS = HELPERS + r'''
SITE = "__SITE__"
OUTDIR = "__OUTDIR__"
READS = __READS__
WAIT = __WAIT__
ONLY = [x for x in os.environ.get("REVIEW_PAGES", "").split(",") if x]
CROSS_READ = """var i = document.getElementById('ir'), g = document.getElementById('gif');
  return {icon: getComputedStyle(i).backgroundColor, btn: getComputedStyle(document.getElementById('br')).backgroundColor,
          gif: getComputedStyle(g).backgroundImage.slice(0, 60)};"""

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    page = view.page()
    yield 500
    hits()
    for name, code in READS.items():
        if ONLY and name not in ONLY:
            continue
        rec = out[name] = {}
        t0 = time.monotonic()
        ok = yield from load(view, SITE + "/" + name)
        rec["load_s"] = round(time.monotonic() - t0, 3)
        yield WAIT.get(name, 2000)
        rec["read"] = yield from read(page, code)
        rec["stats"] = yield from read(page, "__STATS__", 1)
        shot(view, name)
        if name == "anim":                     # the same panels a moment later: do they move? (frames of 400 ms)
            for suffix in ("_b", "_c", "_d"):
                yield 230
                shot(view, name + suffix)
        if name == "icons":
            view.setFocus()
            target = view.focusProxy() or view
            QTest.keyClick(target, Qt.Key.Key_Tab)
            yield 400
            rec["focus"] = yield from read(page, code)
            shot(view, "icons_focus")
            b = rec["read"]["hover"]["brect"]
            QTest.mouseMove(target, QPoint(int(b[0] + b[2] / 2), int(b[1] + b[3] / 2)))
            yield 400
            rec["hover"] = yield from read(page, code)
            shot(view, "icons_hover")
        if name.startswith("theme"):
            flip = ("document.documentElement.setAttribute('data-theme','dark')" if name == "theme-light-first"
                    else "document.documentElement.removeAttribute('data-theme')")
            yield from run(page, flip + ";1")
            yield 2000
            rec["flipped"] = yield from read(page, code)
            shot(view, name + "_flipped")
        if name == "frames":
            frames = page.mainFrame().children()
            rec["frame_names"] = [f.url().toString() for f in frames]
            for f in frames:
                if "localhost" in f.url().host():
                    rec["cross"] = yield from read(f, CROSS_READ)
                    rec["cross_stats"] = yield from read(f, "__STATS__", 1)
            rec["processes"] = processes()
            import sys
            rec["engine_flags"] = [a for a in (os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").split() + sys.argv)
                                   if "sandbox" in a or "site" in a]
        rec["hits"] = hits()
'''

PERF_STEPS = HELPERS + r'''
SITE = "__SITE__"
OUTDIR = "__OUTDIR__"
SCROLL = """window.__sc = {d: [], lt: [], done: false};
  try { new PerformanceObserver(function (l) { l.getEntries().forEach(function (e) { __sc.lt.push(e.duration); }); })
        .observe({type: 'longtask'}); } catch (e) {}
  var last = 0, n = 0;
  function f(t) { if (last) __sc.d.push(t - last); last = t; scrollBy(0, 40); if (++n < 160) requestAnimationFrame(f);
                  else setTimeout(function () { __sc.done = true; }, 300); }
  requestAnimationFrame(f); 1"""
PAINT = """var g = function (n) { var e = performance.getEntriesByName(n)[0]; return e ? e.startTime : null; };
  var n = performance.getEntriesByType('navigation')[0];
  return {fp: g('first-paint'), fcp: g('first-contentful-paint'), dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd};"""

def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    page = view.page()
    yield 500
    yield from load(view, SITE + "/perf")
    yield 2500
    out["paint"] = yield from read(page, PAINT)
    out["stats_load"] = yield from read(page, "__STATS__", 1)
    yield from run(page, SCROLL)
    for _ in range(200):
        done = yield from run(page, "window.__sc && window.__sc.done")
        if done:
            break
        yield 100
    out["scroll"] = yield from read(page, "return window.__sc")
    yield 1000
    out["stats_scroll"] = yield from read(page, "__STATS__", 1)
'''


def _script(template, site, outdir, **extra):
    s = template.replace("__SITE__", site).replace("__OUTDIR__", str(outdir)).replace("__STATS__", STATS)
    for k, v in extra.items():
        s = s.replace(k, v)
    return s


@pytest.mark.parametrize("mode", ["on", "off"])
def test_pages(run_ike, servers, mode):
    site, _ = servers
    outdir = OUT / NAME / ("dark-" + mode)
    outdir.mkdir(parents=True, exist_ok=True)
    script = _script(PAGES_STEPS, site, outdir, __READS__=json.dumps(READS), __WAIT__=json.dumps(WAIT))
    out = run_ike(script, settings=DARK if mode == "on" else LIGHT, timeout=420)
    out.pop("_stderr", None)
    (outdir / "pages.json").write_text(json.dumps(out, indent=1), "utf-8")


@pytest.mark.parametrize("mode", ["on", "off"])
def test_perf(run_ike, servers, mode):
    site, _ = servers
    outdir = OUT / NAME / ("perf-" + mode)
    outdir.mkdir(parents=True, exist_ok=True)
    runs = []
    for i in range(RUNS):
        out = run_ike(_script(PERF_STEPS, site, outdir), settings=DARK if mode == "on" else LIGHT, timeout=240)
        out.pop("_stderr", None)
        runs.append(out)
        time.sleep(0.5)
    (outdir / "perf.json").write_text(json.dumps(runs, indent=1), "utf-8")
