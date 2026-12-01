"""Requests that fail while a page loads (Network.loadingFailed), through the DevTools protocol.
usage: netfail.py PORT URL"""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable"); pg.call("Network.enable")
pg.call("Page.navigate", url=sys.argv[2])
reqs, t0 = {}, time.time()
pg.ws.settimeout(1)
while time.time() - t0 < 25:
    try:
        m = json.loads(pg.ws.recv())
    except Exception:
        continue
    meth, p = m.get("method"), m.get("params", {})
    if meth == "Network.requestWillBeSent":
        reqs[p["requestId"]] = p["request"]["url"]
    elif meth == "Network.loadingFailed":
        print("FAILED", p.get("errorText"), p.get("blockedReason"), reqs.get(p["requestId"], "?"))
    elif meth == "Page.javascriptDialogOpening":
        print("DIALOG", p.get("message"))
        pg.ws.send(json.dumps({"id": 99999, "method": "Page.handleJavaScriptDialog", "params": {"accept": True}}))
print("requests seen", len(reqs))
