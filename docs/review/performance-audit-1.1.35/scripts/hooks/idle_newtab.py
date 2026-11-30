exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    def phase(name, ms):
        t = time.time()
        yield ms
        P.append([name, t, time.time()])
    yield 15000
    w = ike.windows[0]
    out["start_url"] = w.current_view().url().toString()
    D = int(os.environ.get("PHASE_MS", "60000"))
    yield from phase("newtab_visible", D)
    w.showMinimized()
    yield 3000
    vis = {}
    w.current_view().page().runJavaScript("document.visibilityState", 7, lambda r: vis.__setitem__("min", r))
    yield 500
    out["visibility_when_minimized"] = vis.get("min")
    out["isMinimized"] = w.isMinimized()
    yield from phase("newtab_minimized", D)
    w.showMaximized(); w.activateWindow()
    yield 3000
    yield from phase("newtab_restored", D // 2)
    # a second tab with a static page in front: the new tab page hidden
    w.add_tab(QUrl("http://127.0.0.1:8000/light.html")) if hasattr(w, "add_tab") else None
    yield 6000
    out["tabs"] = [v.url().toString() for v in w.all_views()]
    yield from phase("light_front_newtab_bg", D)
    w.showMinimized()
    yield 3000
    yield from phase("light_minimized", D // 2)
