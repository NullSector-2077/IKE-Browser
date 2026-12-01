"""The Dark Engine's own counters (window.__ikeDEStats in its isolated world) after a page load.
usage: destats.py PORT URL..."""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
for url in sys.argv[2:]:
    pg.call("Page.navigate", url="about:blank"); time.sleep(1)
    pg.call("Runtime.enable")
    ctxs = []
    pg.call("Page.navigate", url=url)
    t0 = time.time()
    pg.ws.settimeout(1)
    while time.time() - t0 < 12:
        try:
            m = json.loads(pg.ws.recv())
        except Exception:
            continue
        if m.get("method") == "Runtime.executionContextCreated":
            c = m["params"]["context"]
            if (c.get("auxData") or {}).get("isDefault") is False:
                ctxs.append(c["id"])
    pg.ws.settimeout(120)
    pg.call("Runtime.disable")
    for cid in ctxs:
        r = pg.call("Runtime.evaluate", expression="window.__ikeDEStats ? JSON.stringify(window.__ikeDEStats) : ''",
                    contextId=cid, returnByValue=True)
        v = (r or {}).get("result", {}).get("value")
        if v:
            print(url, v)
            break
