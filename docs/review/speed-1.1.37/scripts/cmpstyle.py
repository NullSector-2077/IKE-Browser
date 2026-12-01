"""Computed colours of every element of pages (main world) and the Dark Engine's counters, after load.
usage: cmpstyle.py PORT OUT.json URL..."""
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

pg = cdp.Page(int(sys.argv[1]), timeout=90)
pg.call("Page.enable")
JS = r"""JSON.stringify((function(){var all=document.querySelectorAll('*'),out=[];
var P=['color','background-color','border-top-color','border-bottom-color','fill','stroke','outline-color','box-shadow','text-shadow','background-image','caret-color','text-decoration-color'];
for(var i=0;i<all.length;i++){var cs=getComputedStyle(all[i]),row=[all[i].localName];for(var k=0;k<P.length;k++)row.push(cs.getPropertyValue(P[k]).slice(0,160));out.push(row.join('|'));}
var p={};performance.getEntriesByType('paint').forEach(function(e){p[e.name]=Math.round(e.startTime)});
return {n:all.length,rows:out,fcp:p['first-contentful-paint']};})())"""
res = {}
out = sys.argv[2]
for url in sys.argv[3:]:
    pg.call("Page.navigate", url="about:blank"); time.sleep(1)
    pg.call("Runtime.enable")
    ctxs = []
    pg.call("Page.navigate", url=url)
    t0 = time.time(); pg.ws.settimeout(1)
    while time.time() - t0 < 14:
        try:
            m = json.loads(pg.ws.recv())
        except Exception:
            continue
        if m.get("method") == "Runtime.executionContextCreated":
            c = m["params"]["context"]
            if (c.get("auxData") or {}).get("isDefault") is False:
                ctxs.append(c["id"])
    pg.ws.settimeout(120); pg.call("Runtime.disable")
    st = None
    for cid in ctxs:
        r = pg.call("Runtime.evaluate", expression="window.__ikeDEStats ? JSON.stringify(window.__ikeDEStats) : ''", contextId=cid, returnByValue=True)
        v = (r or {}).get("result", {}).get("value")
        if v:
            st = json.loads(v); break
    d = json.loads(pg.eval(JS))
    d["stats"] = st
    res[url] = d
    print(url, "elements", d["n"], "fcp", d["fcp"], "DE ms", round((st or {}).get("ms", 0)), "bulk", (st or {}).get("bulk"))
json.dump(res, open(out, "w"))
