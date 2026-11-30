exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    v = ike.windows[0].current_view()
    yield 8000
    ike.config["shield_level"] = os.environ.get("LEVEL", "strict"); ike.shields.apply_settings()
    yield 2000
    t = time.time()
    loads = []
    for k in range(int(os.environ.get("REPS", "8"))):
        done = {}
        t0 = time.time()
        v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", time.time()))
        v.setUrl(QUrl(os.environ.get("PAGE", "http://127.0.0.1:8000/iframes.html") + "?r=%d" % k))
        while "ok" not in done:
            yield 10
        loads.append(round((done["ok"] - t0) * 1000))
        yield 2500
    P.append(["loads", t, time.time()])
    out["load_ms"] = loads
    yield 3000
