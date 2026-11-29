"""Shared worker from one blob URL across separate tabs (pages) of one profile. Study material."""
import json, os, sys, time
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--ignore-gpu-blocklist"
from PyQt6.QtCore import QUrl, QTimer, QEventLoop
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
app = QApplication(sys.argv[:1])
prof = QWebEngineProfile("hub-%d" % os.getpid())
URL = "http://127.0.0.1:8765/hubtab.html"
def spin(ms):
    l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec()
def newpage():
    p = QWebEnginePage(prof); done = {}
    p.loadFinished.connect(lambda ok: done.setdefault("ok", ok)); p.load(QUrl(URL))
    while "ok" not in done: spin(50)
    return p
def js(p, code):
    r = {}; p.runJavaScript(code, 0, lambda v: r.setdefault("v", v))
    while "v" not in r: spin(20)
    return r["v"]
def go(p, mode, url=None):
    js(p, "__go(%s,%s)" % (json.dumps(mode), json.dumps(url)))
    for _ in range(150):
        v = js(p, "window.__res||''")
        if v: return json.loads(v)
        spin(50)
    return "timeout"
out = {}
a = newpage(); out["A_create"] = go(a, "create"); url = out["A_create"]["url"]
b = newpage(); out["B_join_other_tab"] = go(b, "join", url)
a.deleteLater(); a = None; spin(1500)
c = newpage(); out["C_join_after_creator_tab_closed"] = go(c, "join", url)
pids = set()
for pid in os.listdir("/proc"):
    try:
        cl = open("/proc/%s/cmdline" % pid, "rb").read().split(b"\0")
        if cl[0].endswith(b"QtWebEngineProcess"): pids.add(pid)
    except Exception: pass
out["engine_processes"] = len(pids)
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=1)); app.quit()
