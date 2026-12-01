# ruff: noqa  (a measuring script of the study, run by its own harness: names it uses come from there)
exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
# one tab: N navigations (new documents in the same renderer), then the renderer's memory
def steps(ike, qapp, out):
    yield 8000
    w = ike.windows[0]
    v = w.current_view()
    page = os.environ.get("PAGE", "light.html")
    out["before"] = tree_pss()
    for i in range(int(os.environ.get("NAV", "20"))):
        v.load(QUrl("http://127.0.0.1:8000/%s?n=%d" % (page, i)))
        yield 2500
    yield 15000
    out["after"] = tree_pss()
    open(os.environ["DONE_FILE"], "w").write("1")
    yield 600000
