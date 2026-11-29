"""Review runner (bare Qt). rrun.py CONFIG.json OUT.json"""
import json, os, sys, time
cfg = json.load(open(sys.argv[1]))
for k, v in cfg.get("env", {}).items(): os.environ[k] = v
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = cfg.get("flags", "--ignore-gpu-blocklist")
from PyQt6.QtCore import QUrl, QTimer, QEventLoop, QByteArray
from PyQt6.QtWidgets import QApplication
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6 import QtWebEngineCore as C
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineScript, QWebEngineUrlRequestInterceptor
app = QApplication(sys.argv[:1])
prof = QWebEngineProfile("rv-%d" % os.getpid())
if cfg.get("accept_lang"): prof.setHttpAcceptLanguage(cfg["accept_lang"])
seen = []
if cfg.get("hdr_lang") or cfg.get("log_types") or cfg.get("block_types"):
    class I(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            rt = info.resourceType().name
            seen.append([rt, info.requestUrl().toString()[-60:], bytes(info.requestMethod()).decode()])
            if cfg.get("hdr_lang"): info.setHttpHeader(b"Accept-Language", cfg["hdr_lang"].encode())
            if rt in cfg.get("block_types", []): info.block(True)
    _ic = I(); prof.setUrlRequestInterceptor(_ic)
out = {"loads": [], "has_resp_interceptor": hasattr(C, "QWebEngineUrlResponseInterceptor")}
if cfg.get("resp_hdr") and out["has_resp_interceptor"]:
    class R(C.QWebEngineUrlResponseInterceptor):
        def interceptResponseHeaders(self, info):
            try:
                h = info.responseHeaders()
                rt = info.resourceType().name
                seen.append(["RESP", rt, info.requestUrl().toString()[-40:]])
                if rt in cfg.get("resp_types", ["ResourceTypeMainFrame", "ResourceTypeSubFrame"]):
                    for k, v in cfg["resp_hdr"].items(): h[QByteArray(k.encode())] = QByteArray(v.encode())
                    info.setResponseHeaders(h)
            except Exception as e: seen.append(["RESPERR", repr(e)])
    _rc = R(); prof.setUrlResponseInterceptor(_rc)
if cfg.get("inject"):
    s = QWebEngineScript(); s.setSourceCode(open(cfg["inject"]).read())
    s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation); s.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
    s.setRunsOnSubFrames(True); prof.scripts().insert(s)
def spin(ms):
    l = QEventLoop(); QTimer.singleShot(ms, l.quit); l.exec()
def newpage(url):
    p = QWebEnginePage(prof); d = {}
    if cfg.get("view"):
        v = QWebEngineView(); v.setPage(p); v.resize(800, 600); v.show(); p._v = v
    p.loadFinished.connect(lambda ok: d.setdefault("ok", ok)); p.load(QUrl(url))
    while "ok" not in d: spin(30)
    return p
def js(p, code):
    r = {}; p.runJavaScript(code, 0, lambda v: r.setdefault("v", v))
    t0 = time.time()
    while "v" not in r and time.time() - t0 < 20: spin(10)
    return r.get("v", "JS-TIMEOUT")
def result(p, tmax=30):
    t0 = time.time()
    while time.time() - t0 < tmax:
        v = js(p, "window.__res||''")
        if v: 
            try: return json.loads(v)
            except Exception: return v
        spin(50)
    return "timeout"
pages = {}
for st in cfg["steps"]:
    op = st[0]
    if op == "open": pages[st[1]] = newpage(st[2])
    elif op == "js": out.setdefault("js", []).append([st[1], js(pages[st[1]], st[2])])
    elif op == "res": out["loads"].append([st[1], result(pages[st[1]], st[2] if len(st) > 2 else 30)])
    elif op == "close": pages[st[1]].deleteLater(); pages.pop(st[1]); spin(st[2] if len(st) > 2 else 800)
    elif op == "wait": spin(st[1])
    elif op == "procs":
        n = 0
        for pid in os.listdir("/proc"):
            try:
                cl = open("/proc/%s/cmdline" % pid, "rb").read().split(b"\0")
                if cl[0].endswith(b"QtWebEngineProcess") and b"--type=renderer" in cl and open("/proc/%s/stat" % pid).read().split()[3] == str(os.getpid()) or (cl[0].endswith(b"QtWebEngineProcess") and b"--type=renderer" in cl and b"rv-" in b" ".join(cl)): n += 1
            except Exception: pass
        import subprocess
        out.setdefault("procs", []).append(subprocess.run("pgrep -f -c 'type=renderer.*renderer-client-id' -P $(pgrep -f 'type=zygote' -P %d | tr '\n' ',' | sed 's/,$//') 2>/dev/null || true" % os.getpid(), shell=True, capture_output=True, text=True).stdout.strip())
    elif op == "jsnowait": pages[st[1]].runJavaScript(st[2], 0, lambda v: None)
out["seen"] = seen[:400]
json.dump(out, open(sys.argv[2], "w"), indent=1); print(json.dumps(out, indent=1)[:6000]); app.quit()
