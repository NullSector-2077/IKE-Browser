exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    def phase(name, ms):
        t = time.time(); yield ms; P.append([name, t, time.time()])
    yield 15000
    w = ike.windows[0]
    D = int(os.environ.get("PHASE_MS", "30000"))
    yield from phase("newtab_visible", D)
    v2 = w.add_tab(QUrl("http://127.0.0.1:8000/light.html")); yield 6000
    vis = {}
    w.all_views()[0].page().runJavaScript("document.visibilityState", 7, lambda r: vis.__setitem__("bg", r)); yield 300
    out["newtab_visibility_in_background_tab"] = vis.get("bg")
    yield from phase("light_front_newtab_in_bg", D)
    v3 = w.add_tab(QUrl("http://127.0.0.1:8000/dynamic.html")); yield 6000
    yield from phase("dynamic_front", D)
    w.set_current(v2); yield 3000
    yield from phase("light_front_dynamic_in_bg", D)
    w2 = ike.new_window(); yield 6000
    yield from phase("second_window_newtab", D)
    w2.close(); yield 3000
    yield from phase("after_second_window_closed", D)
    w.showMinimized(); yield 3000
    w.current_view().page().runJavaScript("document.visibilityState", 7, lambda r: vis.__setitem__("min", r)); yield 300
    out["light_visibility_minimized"] = vis.get("min")
    yield from phase("minimized_light_dynamic_bg", D)
