exec(open("/opt/audit/hooks/common.py").read())
import json
from PyQt6.QtCore import QUrl
PROBE = """(function(){var r=[];function g(w){try{r.push(w.__ikeFP||null)}catch(e){r.push('x')}}
g(window);for(var i=0;i<frames.length;i++)g(frames[i]);return JSON.stringify(r)})()"""
def steps(ike, qapp, out):
    w = ike.windows[0]
    v = w.current_view()
    yield 8000
    res = {}
    for level in os.environ.get("LEVELS", "balanced strict").split():
        ike.config["shield_level"] = level
        ike.shields.apply_settings()
        yield 1500
        runs = []
        for k in range(int(os.environ.get("REPS", "5"))):
            done = {}
            v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
            v.setUrl(QUrl(os.environ.get("PAGE", "http://127.0.0.1:8000/iframes.html") + "?r=%d%s" % (k, level)))
            while "ok" not in done:
                yield 20
            yield 1500
            box = {}
            v.page().runJavaScript(PROBE, 0, lambda r, b=box: b.setdefault("r", r))
            while "r" not in box:
                yield 20
            runs.append(json.loads(box["r"]))
        res[level] = runs
    out["res"] = res
