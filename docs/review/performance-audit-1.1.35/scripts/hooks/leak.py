exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl, QObject
from PyQt6.QtWidgets import QApplication
from collections import Counter
def qobjs():
    return sum(1 + len(w.findChildren(QObject)) for w in QApplication.topLevelWidgets())
def types():
    gc.collect(); return Counter(type(o).__name__ for o in gc.get_objects())
def steps(ike, qapp, out):
    yield 12000
    w = ike.windows[0]
    w.add_tab(QUrl("http://127.0.0.1:8000/light.html")); yield 3000   # a plain page in front (no animation)
    R = out.setdefault("series", {})
    def mark(series, i, base_types):
        trim()
        t = types()
        diff = {k: v - base_types.get(k, 0) for k, v in t.items() if v - base_types.get(k, 0) > 20}
        R.setdefault(series, []).append({"i": i, "qobj": qobjs(), "widgets": len(QApplication.allWidgets()),
            "top": len(QApplication.topLevelWidgets()), "pyobj": sum(t.values()), "mem": state(),
            "closed": len(w.closed_tabs), "pixmaps": sum(1 for o in gc.get_objects() if type(o).__name__ == "QPixmap"),
            "pixmap_MB": round(sum(o.width() * o.height() * 4 for o in gc.get_objects() if type(o).__name__ == "QPixmap") / 2**20, 1),
            "anims_in_window": len(w.findChildren(__import__("PyQt6.QtCore", fromlist=["QVariantAnimation"]).QVariantAnimation)), "stats_hosts": len(ike.shields.stats), "types_growth": dict(sorted(diff.items(), key=lambda kv: -kv[1])[:12])})
    N = int(os.environ.get("N", "300")); step = N // 3
    for series in os.environ.get("SERIES", "newtab,pages,settings,private").split(","):
        base = types(); mark(series, 0, base)
        for i in range(1, N + 1 if series in ("newtab", "pages", "preview") else N // 10 + 1):
            if series == "newtab":
                v = w.add_tab(); yield 200; w.close_tab(v); yield 80
            elif series == "pages":
                v = w.add_tab(QUrl("http://127.0.0.1:8000/%s?i=%d" % (["light.html", "images.html", "heavy-dom.html", "iframes.html"][i % 4], i))); yield 600
                w.close_tab(v); yield 100
            elif series == "preview":
                v = w.add_tab(QUrl("http://127.0.0.1:8000/%s?p=%d" % (["light.html", "images.html"][i % 2], i))); yield 2500
                w.close_tab(v); yield 150
            elif series == "settings":
                w.open_settings(); yield 400
                d = ike._dialogs.get("settings")
                if d is not None: d.close()
                yield 200
            elif series == "private":
                pw = ike.new_window(private=True); yield 1200
                pw.close(); yield 600
            k = step if series in ("newtab", "pages", "preview") else max(1, N // 30)
            if i % k == 0:
                yield 1500; mark(series, i, base)
