"""Bare Qt WebEngine probe runner (study material). Usage: run.py CONFIG.json OUT.json"""
import json, os, sys, time
cfg = json.load(open(sys.argv[1]))
for k, v in cfg.get("env", {}).items():
    os.environ[k] = v
if cfg.get("flags"):
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = cfg["flags"]
from PyQt6.QtCore import QUrl, QTimer
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView
app = QApplication(sys.argv[:1])
prof = QWebEngineProfile() if cfg.get("otr") else QWebEngineProfile("npl-" + str(os.getpid()))
if cfg.get("ua"): prof.setHttpUserAgent(cfg["ua"])
if cfg.get("accept_lang"): prof.setHttpAcceptLanguage(cfg["accept_lang"])
ch = cfg.get("ch")
if ch is not None:
    c = prof.clientHints()
    for k, v in ch.items():
        getattr(c, k)(v)
if cfg.get("hdr_lang"):
    from PyQt6.QtWebEngineCore import QWebEngineUrlRequestInterceptor
    class I(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            info.setHttpHeader(b"Accept-Language", cfg["hdr_lang"].encode())
    _ic = I(); prof.setUrlRequestInterceptor(_ic)
if cfg.get("ch_all"):
    prof.clientHints().setAllClientHintsEnabled(True)
page = QWebEnginePage(prof)
if "canvas_read" in cfg:
    page.settings().setAttribute(QWebEngineSettings.WebAttribute.ReadingFromCanvasEnabled, cfg["canvas_read"])
view = QWebEngineView(); view.setPage(page); view.resize(1280, 800); view.show()
out = {"loads": []}; state = {"n": 0}
def poll(t0):
    page.runJavaScript(cfg.get("poll", "window.__res || ''"), 0, lambda r: got(r, t0))
def got(r, t0):
    if r:
        out["loads"].append(json.loads(r)); state["n"] += 1
        if state["n"] < cfg.get("loads", 1): load()
        else: finish()
    elif time.time() - t0 > cfg.get("tmax", 120): out["loads"].append("TIMEOUT"); finish()
    else: QTimer.singleShot(200, lambda: poll(t0))
def started(ok):
    t0 = time.time()
    if cfg.get("poll"): QTimer.singleShot(300, lambda: poll(t0)); return
    page.runJavaScript("window.__res='';window.__run().then(r=>{window.__res=JSON.stringify(r)},e=>{window.__res=JSON.stringify('ERR '+e)});1", 0, lambda r: None)
    QTimer.singleShot(300, lambda: poll(t0))
page.loadFinished.connect(lambda ok: QTimer.singleShot(200, lambda: started(ok)))
def load(): page.load(QUrl(cfg.get("url", "http://127.0.0.1:8765/probe.html")))
def finish():
    try:
        import subprocess
        res = []
        for pid in os.listdir("/proc"):
            try:
                cl = open("/proc/%s/cmdline" % pid, "rb").read().split(b"\0")
                if cl and cl[0].endswith(b"QtWebEngineProcess"):
                    st = open("/proc/%s/status" % pid).read()
                    res.append(([a for a in cl if a.startswith(b"--type")] or [b"?"])[0].decode() + " " + " ".join(l.replace("\t", "") for l in st.splitlines() if l.startswith(("Seccomp:", "NoNewPrivs:"))) + " ns=" + os.readlink("/proc/%s/ns/pid" % pid))
            except Exception: pass
        out["sandbox"] = sorted(set(res))
    except Exception as e: out["sandbox"] = str(e)
    json.dump(out, open(sys.argv[2], "w"), indent=1); app.quit()
load(); app.exec()
