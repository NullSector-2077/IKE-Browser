exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineCore import QWebEngineScript
def steps(ike, qapp, out):
    yield 3000
    if os.environ.get("DARK"):
        ike.set_dark_mode("on", engine=os.environ["DARK"])
        yield 1500
    v = first_view(ike)
    t0 = time.time()
    v.load(QUrl("http://127.0.0.1:8000/speedometer/index.html?startAutomatically=true" + os.environ.get("SPEEDO_ARGS", "")))
    box = {}
    while time.time() - t0 < float(os.environ.get("SPEEDO_MAX", "1500")):
        yield 5000
        v.page().runJavaScript("(function(){var e=document.querySelector('#result-number');return e&&e.textContent?e.textContent:''})()", 0, lambda r: box.__setitem__("r", r))
        yield 200
        if box.get("r"):
            break
    out["score"] = box.get("r")
    out["seconds"] = round(time.time() - t0, 1)
    v.page().runJavaScript("(function(){var r=document.querySelector('#results-with-statistics')||document.querySelector('#detailed-results');return r?r.innerText.slice(0,4000):''})()", 0, lambda r: box.__setitem__("d", r))
    v.page().runJavaScript("JSON.stringify(window.__ikeDEAgg||null)", QWebEngineScript.ScriptWorldId.ApplicationWorld, lambda r: box.__setitem__("prof", r))
    yield 1500
    out["detail"] = box.get("d")
    out["de_prof"] = box.get("prof")
