exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl, QTimer, QObject, QSize
from PyQt6.QtWidgets import QApplication, QWidget
import traceback

class Lag:
    """Event-loop responsiveness: a 5 ms timer; gaps above 50 ms count as stalls."""
    def __init__(self):
        self.t = QTimer(); self.t.setInterval(5); self.t.timeout.connect(self.tick)
        self.reset(); self.t.start()
    def reset(self):
        self.last = time.perf_counter(); self.max = 0; self.n50 = 0; self.n100 = 0; self.total = 0; self.ticks = 0
    def tick(self):
        now = time.perf_counter(); g = (now - self.last) * 1000; self.last = now; self.ticks += 1
        self.max = max(self.max, g)
        if g > 50: self.n50 += 1; self.total += g
        if g > 100: self.n100 += 1
    def read(self):
        return {"max_ms": round(self.max, 1), "stalls_50": self.n50, "stalls_100": self.n100, "stall_ms": round(self.total)}

def qobjects():
    n = 0
    seen = set()
    for w in QApplication.topLevelWidgets():
        n += 1 + len(w.findChildren(QObject))
    return n

def snapshot_obj(ike):
    gc.collect()
    c = {"qobjects_under_toplevels": qobjects(), "toplevels": len(QApplication.topLevelWidgets()),
         "widgets": len(QApplication.allWidgets()), "py_objects": len(gc.get_objects())}
    try:
        c["bookbar_actions"] = [len(w.bookbar.actions()) for w in ike.windows]
    except Exception:
        pass
    return c

def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    R = out.setdefault("rounds", {})
    lag = Lag()
    yield 15000
    w = ike.windows[0]
    if os.environ.get("FRONT_LIGHT"):
        w.add_tab(QUrl("http://127.0.0.1:8000/light.html")); yield 5000
    def mark(name):
        trim()
        R[name] = {"obj": snapshot_obj(ike), "mem": state(), "lag": lag.read()}
    N = int(os.environ.get("N", "100"))
    mark("start")
    def run(name, body):
        t = time.time(); lag.reset()
        try:
            yield from body()
        except Exception:
            out.setdefault("errors", {})[name] = traceback.format_exc()[-1500:]
        P.append([name, t, time.time()])
        yield 2000
        mark(name)
    def shield():
        for i in range(N):
            w.show_shield_menu(); yield 60; w.shield_menu.hide(); yield 40
    def darkpanel():
        for i in range(N):
            w.show_dark_panel(); yield 60; w.dark_menu.hide(); yield 40
    def burger():
        for i in range(N):
            w.burger.popup(w.menu_btn.mapToGlobal(w.menu_btn.rect().bottomLeft())); yield 60; w.burger.hide(); yield 40
    def levels():
        lv = ["off", "compatibility", "balanced", "strict", "maximum"]
        for i in range(N // 2):
            w._set_global_level(lv[i % 5]); yield 300
        w._set_global_level("balanced"); yield 1000
    def dark():
        for i in range(N // 4):
            ike.set_dark_mode("on" if i % 2 == 0 else "off"); yield 400
        ike.set_dark_mode("off"); yield 500
    def refresh():
        for i in range(N * 3):
            ike.refresh_windows(); yield 10
    def newtabs():
        for i in range(N):
            v = w.add_tab(); yield 250
            w.close_tab(v); yield 100
    def pages():
        urls = ["light.html", "images.html", "heavy-dom.html", "dynamic.html", "iframes.html"]
        for i in range(N * 2):
            v = w.add_tab(QUrl("http://127.0.0.1:8000/" + urls[i % 5])); yield 700
            v.load(QUrl("http://127.0.0.1:8000/" + urls[(i + 2) % 5])); yield 500
            w.close_tab(v); yield 150
    def resize():
        w.showNormal(); yield 500
        for i in range(N * 2):
            w.resize(1200 + (i % 2) * 900, 800 + (i % 2) * 500); yield 40
        w.showMaximized(); yield 500
    def settings():
        for i in range(N // 5):
            d = w.open_settings(); yield 500
            for tl in QApplication.topLevelWidgets():
                if tl.isVisible() and tl is not w and tl.isWindow() and tl not in ike.windows and tl.inherits("QDialog"):
                    tl.close()
            yield 300
    def private():
        for i in range(N // 5):
            pw = ike.new_window(private=True); yield 1500
            pw.close(); yield 800
    order = os.environ.get("PHASES", "shield,darkpanel,burger,refresh,newtabs,pages,resize,levels,dark,settings,private").split(",")
    fns = dict(shield=shield, darkpanel=darkpanel, burger=burger, levels=levels, dark=dark, refresh=refresh,
               newtabs=newtabs, pages=pages, resize=resize, settings=settings, private=private)
    for name in order:
        yield from run(name, fns[name])
    t = time.time(); yield 20000; P.append(["final_idle", t, time.time()])
    mark("end")
