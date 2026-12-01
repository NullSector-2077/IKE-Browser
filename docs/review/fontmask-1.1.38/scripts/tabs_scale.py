# ruff: noqa  (a measuring script of the study, run by its own harness: names it uses come from there)
exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    yield 10000
    w = ike.windows[0]
    pages = os.environ.get("PAGES", "light.html,images.html,heavy-dom.html,dynamic.html,iframes.html,bigcss.html").split(",")
    N = int(os.environ["NTABS"])
    first = w.current_view()
    for i in range(N):
        v = w.add_tab(QUrl("http://127.0.0.1:8000/%s?t=%d" % (pages[i % len(pages)], i)), background=True)
        yield 400
    w.close_tab(first) if N > 0 else None
    yield 3000
    out["views"] = len(w.all_views())
    out["sleeping"] = sum(1 for v in w.all_views() if getattr(v, "sleeping", False))
    out["pending"] = sum(1 for v in w.all_views() if getattr(v, "pending_url", None))
    open(os.environ["DONE_FILE"], "w").write("1")
    yield 600000
