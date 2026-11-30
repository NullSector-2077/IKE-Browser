exec(open("/opt/audit/hooks/common.py").read())
import json
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    v = ike.windows[0].current_view()
    yield 6000
    ike.config["shield_level"] = os.environ.get("LEVEL", "off"); ike.shields.apply_settings()
    yield 1000
    runs = []
    for k in range(int(os.environ.get("REPS", "5"))):
        done = {}
        v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
        v.setUrl(QUrl(os.environ["PAGE"] + "?r=%d" % k))
        while "ok" not in done:
            yield 20
        yield int(os.environ.get("WAIT", "800"))
        box = {}
        v.page().runJavaScript("JSON.stringify(window.__res||null)", 0, lambda r, b=box: b.setdefault("r", r))
        while "r" not in box:
            yield 20
        runs.append(json.loads(box["r"]))
    out["runs"] = runs
