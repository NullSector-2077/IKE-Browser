exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    yield 12000
    if os.environ.get("DARK"):
        ike.set_dark_mode("on", engine=os.environ["DARK"]); yield 1500
    w = ike.windows[0]; v = w.current_view()
    for rnd in range(int(os.environ.get("ROUNDS", "2"))):
        for page in ["iframes.html", "requests.html", "heavy-dom.html", "bigcss.html", "images.html", "dynamic.html"]:
            v.load(QUrl("about:blank")); yield 2500
            t = time.time()
            v.load(QUrl("http://127.0.0.1:8000/%s?r=%d" % (page, rnd)))
            yield 10000
            P.append(["%s#%d" % (page, rnd), t, time.time()])
