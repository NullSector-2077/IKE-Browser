exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl, QRect
def steps(ike, qapp, out):
    from ike import tabpreview, pagefade
    w = ike.windows[0]
    v = w.current_view()
    yield 6000
    done = {}
    v.page().loadFinished.connect(lambda ok: done.setdefault("ok", 1))
    v.setUrl(QUrl("http://127.0.0.1:8000/light.html"))
    while "ok" not in done:
        yield 20
    yield 2500
    g, c, s, cap = [], [], [], []
    for k in range(int(os.environ.get("REPS", "15"))):
        t0 = time.perf_counter(); pm = v.grab(); t1 = time.perf_counter()
        need = min(pm.height(), int(pm.width() * tabpreview.MAX_HEIGHT / tabpreview.WIDTH) + 2)
        part = pm.copy(QRect(0, 0, pm.width(), need)); t2 = time.perf_counter()
        small = tabpreview.shrink(part); t3 = time.perf_counter()
        g.append((t1 - t0) * 1000); c.append((t2 - t1) * 1000); s.append((t3 - t2) * 1000)
        t4 = time.perf_counter(); tabpreview.capture(v); cap.append((time.perf_counter() - t4) * 1000)
        yield 300
    out["size"] = [pm.width(), pm.height(), pm.devicePixelRatio()]
    out["grab"] = sorted(round(x, 1) for x in g); out["copy"] = sorted(round(x, 1) for x in c)
    out["shrink"] = sorted(round(x, 1) for x in s); out["capture"] = sorted(round(x, 1) for x in cap)
    # count grabs during navigations
    import ike.webview as wv
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    n = {"grabs": 0}
    orig = QWebEngineView.grab
    def counted(self, *a):
        n["grabs"] += 1
        return orig(self, *a)
    QWebEngineView.grab = counted
    for k in range(6):
        done = {}
        v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", 1))
        v.setUrl(QUrl("http://127.0.0.1:8000/light.html?nav=%d" % k))
        while "ok" not in done:
            yield 20
        yield 2500
    out["grabs_per_6_navigations"] = n["grabs"]
