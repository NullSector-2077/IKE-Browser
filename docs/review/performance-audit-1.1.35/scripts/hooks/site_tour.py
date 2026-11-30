exec(open("/opt/audit/hooks/common.py").read())
sys.path.insert(0, "/opt/audit/bin")
import pagejs
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    S = out.setdefault("sites", [])
    yield 12000
    if os.environ.get("DARK"):
        ike.set_dark_mode("on", engine=os.environ["DARK"]); yield 1500
    w = ike.windows[0]
    v = w.current_view()
    sites = [l.split() for l in open(os.environ.get("SITES", "/opt/audit/sites.txt")) if l.strip() and not l.startswith("#")]
    lim = int(os.environ.get("SITES_N", "999"))
    W = 7
    for cat, url in sites[:lim]:
        box = {}
        t = time.time()
        v.load(QUrl(url))
        done = {"ok": None}
        def fin(ok, d=done): d["ok"] = ok
        v.loadFinished.connect(fin)
        waited = 0
        while done["ok"] is None and waited < 25000:
            yield 250; waited += 250
        try: v.loadFinished.disconnect(fin)
        except Exception: pass
        tl = time.time()
        yield 6000
        P.append([url, t, time.time()])
        v.page().runJavaScript(pagejs.INFO, W, lambda r: box.__setitem__("info", r))
        yield 300
        v.page().runJavaScript(pagejs.SCROLL_START, W, lambda r: None)
        yield 3800
        v.page().runJavaScript(pagejs.SCROLL_READ, W, lambda r: box.__setitem__("scroll", r))
        yield 300
        if os.environ.get("TRIM_EVERY_SITE"):
            t1 = time.perf_counter(); trim(); out.setdefault("trim_ms", []).append(round((time.perf_counter() - t1) * 1000, 1))
        host = v.url().host()
        st = dict(ike.shields.site_stats(host)) if hasattr(ike.shields, "site_stats") else {}
        S.append({"cat": cat, "url": url, "ok": done["ok"], "load_wait_s": round(tl - t, 2), "info": box.get("info"),
                  "scroll": box.get("scroll"), "blocked": st})
    out["stats_hosts"] = len(ike.shields.stats)
    if os.environ.get("DONE_FILE"):
        import json as _j
        _j.dump(out, open(os.environ["IKE_TEST_OUT"], "w"), default=str)
        open(os.environ["DONE_FILE"], "w").write("1")
        yield 600000
