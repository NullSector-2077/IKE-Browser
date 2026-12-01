# Page loads inside I.K.E. (speed study of 1.1.37): every address of URLS_FILE, ROUNDS times,
# each load from about:blank. Per load: the wall time to loadFinished, the page's own timings
# (read in an isolated world, so the fingerprint protection's coarsening does not touch them),
# the interface thread's longest stall while the page loaded, and the main process's CPU time.
import json
import os
import time

from PyQt6.QtCore import QElapsedTimer, QTimer, QUrl

W = 7          # an isolated world of its own: the page and I.K.E.'s scripts never see it
LCP_START = ("(function(){window.__lcp=0;window.__cls=0;try{new PerformanceObserver(function(l){l.getEntries().forEach("
             "function(e){window.__lcp=Math.max(window.__lcp,e.renderTime||e.loadTime||e.startTime)})})"
             ".observe({type:'largest-contentful-paint',buffered:true})}catch(e){}return 1})()")
INFO = r"""JSON.stringify((function(){var n=performance.getEntriesByType('navigation')[0]||{};
var p={};performance.getEntriesByType('paint').forEach(function(e){p[e.name]=Math.round(e.startTime)});
var r=performance.getEntriesByType('resource');
return {ttfb:Math.round(n.responseStart||0),dom_interactive:Math.round(n.domInteractive||0),
dcl:Math.round(n.domContentLoadedEventEnd||0),load:Math.round(n.loadEventEnd||0),fp:p['first-paint']||0,
fcp:p['first-contentful-paint']||0,lcp:Math.round(window.__lcp||0),res:r.length,
dom:document.getElementsByTagName('*').length,url:location.href.slice(0,120)}})())"""


class Lag:
    """How long the interface thread did not answer: a 10 ms timer, its late ticks."""
    def __init__(self):
        self.t = QTimer()
        self.t.setInterval(10)
        self.t.timeout.connect(self.tick)
        self.clock = QElapsedTimer()
        self.reset()
        self.clock.start()
        self.t.start()

    def reset(self):
        self.last = None
        self.max = 0
        self.over50 = 0
        self.over100 = 0
        self.stalled = 0

    def tick(self):
        now = self.clock.nsecsElapsed() / 1e6
        if self.last is not None:
            gap = now - self.last - 10
            if gap > self.max:
                self.max = gap
            if gap > 50:
                self.over50 += 1
                self.stalled += gap
            if gap > 100:
                self.over100 += 1
        self.last = now

    def read(self):
        return {"ui_max_stall_ms": round(self.max, 1), "ui_stalls_50": self.over50,
                "ui_stalls_100": self.over100, "ui_stalled_ms": round(self.stalled)}


def steps(ike, qapp, out):
    yield int(os.environ.get("START_WAIT", "6000"))
    urls = [l.split()[-1] for l in open(os.environ["URLS_FILE"]) if l.strip() and not l.startswith("#")]
    rounds = int(os.environ.get("ROUNDS", "3"))
    settle = int(os.environ.get("SETTLE", "2500"))
    timeout = int(os.environ.get("LOAD_TIMEOUT", "30000"))
    w = ike.windows[0]
    v = w.current_view()
    lag = Lag()
    loads = out.setdefault("loads", [])
    out["level"] = ike.config["shield_level"]
    out["dark"] = ike.config["dark_mode"]
    for r in range(rounds):
        for url in urls:
            v.load(QUrl("about:blank"))
            yield 400
            box = {}
            done = {}
            def fin(ok, d=done): d.setdefault("ok", ok); d.setdefault("t", time.perf_counter())
            v.loadFinished.connect(fin)
            cpu0 = time.process_time()
            t0 = time.perf_counter()
            lag.reset()
            v.load(QUrl(url))
            waited = 0
            while "ok" not in done and waited < timeout:
                yield 20
                waited += 20
            try:
                v.loadFinished.disconnect(fin)
            except Exception:
                pass
            t_fin = done.get("t", time.perf_counter())
            v.page().runJavaScript(LCP_START, W, lambda r_: None)
            yield settle
            ui = lag.read()
            cpu = time.process_time() - cpu0
            v.page().runJavaScript(INFO, W, lambda r_: box.__setitem__("info", r_))
            for _ in range(50):
                if "info" in box:
                    break
                yield 20
            try:
                info = json.loads(box.get("info") or "null")
            except ValueError:
                info = None
            host = v.url().host()
            blocked = None
            try:
                blocked = sum(ike.shields.site_stats(host).values())
            except Exception:
                pass
            loads.append({"round": r, "url": url, "ok": done.get("ok"), "finished_ms": round((t_fin - t0) * 1000),
                          "timed_out": "ok" not in done, "main_cpu_ms": round(cpu * 1000), "info": info,
                          "blocked": blocked, **ui})
    out["done"] = True
