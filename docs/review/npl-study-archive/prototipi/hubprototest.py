"""Prototype test: tabs of one site constructing the shared worker at once, closing, reopening."""
import json, os, sys
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--ignore-gpu-blocklist"
from PyQt6.QtCore import QUrl, QTimer, QEventLoop
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineScript
app = QApplication(sys.argv[:1])
prof = QWebEngineProfile("hubp-%d" % os.getpid())
s = QWebEngineScript(); s.setSourceCode(open(os.path.join(os.path.dirname(__file__), "hubproto.js")).read())
s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation); s.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
s.setRunsOnSubFrames(True); prof.scripts().insert(s)
URL = "http://127.0.0.1:8765/hubp.html"
def spin(ms):
    l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec()
def newpage():
    p = QWebEnginePage(prof); d = {}
    p.loadFinished.connect(lambda ok: d.setdefault("ok", ok)); p.load(QUrl(URL))
    while "ok" not in d: spin(30)
    return p
def js(p, code):
    r = {}; p.runJavaScript(code, 0, lambda v: r.setdefault("v", v))
    while "v" not in r: spin(10)
    return r["v"]
def result(p):
    for _ in range(200):
        v = js(p, "window.__res||''")
        if v: return json.loads(v)
        spin(25)
    return "timeout"
out = {}
tabs = [newpage() for _ in range(4)]
for t in tabs: js(t, "__go()")                  # four tabs ask at (almost) the same moment
out["simultaneous"] = [result(t) for t in tabs]
tabs[0].deleteLater(); tabs[0] = None; spin(800)
t5 = newpage(); js(t5, "__go()"); out["after_first_closed"] = result(t5)
for i in range(1, 4): tabs[i].deleteLater()
t5.deleteLater(); spin(1500)
t6 = newpage(); js(t6, "__go()"); out["all_closed_then_new"] = result(t6)
print(json.dumps(out, indent=1)); app.quit()
