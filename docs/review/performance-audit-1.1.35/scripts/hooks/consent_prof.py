exec(open("/opt/audit/hooks/common.py").read())
import json
from PyQt6.QtCore import QUrl
PROBE = "JSON.stringify(window.__ikeC || null)"
def steps(ike, qapp, out):
    v = ike.windows[0].current_view()
    yield 10000
    pages = os.environ["PAGES"].split()
    res = {}
    for k in range(int(os.environ.get("REPS", "2"))):
        for pg in pages:
            done = {}
            v.page().loadFinished.connect(lambda ok, d=done: d.setdefault("ok", ok))
            t0 = time.time()
            v.setUrl(QUrl(pg if "://" in pg else "http://127.0.0.1:8000/" + pg))
            while "ok" not in done and time.time() - t0 < 25: yield 100
            yield int(os.environ.get("WAIT", "21000"))
            box = {}
            v.page().runJavaScript(PROBE, 1, lambda r, b=box: b.setdefault("r", r))
            while "r" not in box: yield 50
            res.setdefault(pg, []).append([json.loads(box["r"]) if box["r"] else None, v.title()])
    out["res"] = res
