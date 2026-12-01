"""Speedometer 3.1 from browserbench.org in a running I.K.E. (fresh profile: a cold cache): every request,
the failed ones, the dialogs, the progress every 10 s and the score. usage: speedonline.py PORT"""
import collections
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable"); pg.call("Network.enable")
import os

if os.environ.get("SLOW"):
    lat, kbps = os.environ["SLOW"].split(",")
    print("emulate", pg.call("Network.emulateNetworkConditions", offline=False, latency=float(lat), downloadThroughput=float(kbps) * 128, uploadThroughput=float(kbps) * 32), flush=True)
pg.call("Page.navigate", url="https://browserbench.org/Speedometer3.1/?startAutomatically=true")
reqs, kinds, failed, t0, last = {}, collections.Counter(), [], time.time(), 0
pg.ws.settimeout(1)
score = None
while time.time() - t0 < 600:
    try:
        m = json.loads(pg.ws.recv())
    except Exception:
        m = {}
    meth, p = m.get("method"), m.get("params", {})
    if meth == "Network.requestWillBeSent":
        reqs[p["requestId"]] = p["request"]["url"]
        st = (p.get("initiator") or {}).get("stack") or {}
        fr = (st.get("callFrames") or [{}])
        src = fr[0].get("url", "") if fr else ""
        kinds[("engine" if "ike-dark-engine" in src else p.get("type", "?"))] += 1
    elif meth == "Network.loadingFailed":
        failed.append([round(time.time() - t0), p.get("errorText"), p.get("blockedReason"), reqs.get(p["requestId"], "?")[-90:]])
        print("FAILED", failed[-1], flush=True)
    elif meth == "Page.javascriptDialogOpening":
        print("DIALOG", round(time.time() - t0), p.get("message"), flush=True)
        pg.ws.send(json.dumps({"id": 99999, "method": "Page.handleJavaScriptDialog", "params": {"accept": True}}))
    if time.time() - last > 10:
        last = time.time()
        pg.ws.send(json.dumps({"id": 88888, "method": "Runtime.evaluate", "params": {"returnByValue": True,
            "expression": "JSON.stringify([(document.querySelector('#result-number')||{}).textContent||'', (document.querySelector('#progress-completed')||{}).style ? document.querySelector('#info-label') && document.querySelector('#info-label').textContent : '', (document.querySelector('#info-progress')||{}).textContent||''])"}}))
    if m.get("id") == 88888:
        v = json.loads(((m.get("result") or {}).get("result") or {}).get("value") or "[]")
        print("t=%d" % (time.time() - t0), v, "requests", len(reqs), flush=True)
        if v and v[0]:
            score = v[0]; break
print("SCORE", score, "seconds", round(time.time() - t0), "requests", len(reqs), dict(kinds), "failed", len(failed))
