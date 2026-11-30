exec(open("/opt/audit/hooks/common.py").read())
import json
def steps(ike, qapp, out):
    from ike import dialogs
    from PyQt6.QtWidgets import QWidget
    yield 6000
    D = dialogs.SettingsDialog
    names = ["_general", "_language", "_appearance", "_sites", "_newtab_page", "_search", "_protection", "_blocker",
             "_privacy", "_permissions", "_extensions", "_downloads", "_updates", "_system"]
    per = {}
    for n in names:
        orig = getattr(D, n)
        def timed(self, _o=orig, _n=n):
            t = time.perf_counter(); r = _o(self); per.setdefault(_n, []).append((time.perf_counter() - t) * 1000); return r
        setattr(D, n, timed)
    rows = []
    for k in range(int(os.environ.get("REPS", "6"))):
        t0 = time.perf_counter()
        dlg = ike.open_settings() if hasattr(ike, "open_settings") else ike.show_settings()
        t1 = time.perf_counter()
        qapp.processEvents(); qapp.processEvents()
        t2 = time.perf_counter()
        nw = len(dlg.findChildren(QWidget))
        yield 1500
        dlg.close()
        yield 1500
        rows.append({"construct_show_ms": round((t1 - t0) * 1000), "events_ms": round((t2 - t1) * 1000), "widgets": nw})
    out["rows"] = rows
    out["per_page_ms"] = {k: [round(x, 1) for x in v] for k, v in per.items()}
