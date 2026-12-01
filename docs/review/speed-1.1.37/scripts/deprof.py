"""CPU profile of page loads in a running I.K.E. (remote debugging on PORT): where the time goes.
usage: deprof.py PORT OUT.json URL...   (prints the top functions by self time, per page)"""
import collections
import json
import sys
import time

sys.path.insert(0, "/opt/audit/bin")
import cdp

port, out = int(sys.argv[1]), sys.argv[2]
pg = cdp.Page(port, timeout=90)
pg.call("Page.enable")
pg.call("Profiler.enable")
pg.call("Profiler.setSamplingInterval", interval=200)
res = {}
for url in sys.argv[3:]:
    pg.call("Page.navigate", url="about:blank")
    time.sleep(1.0)
    pg.call("Profiler.start")
    t0 = time.time()
    pg.call("Page.navigate", url=url)
    time.sleep(9)
    prof = pg.call("Profiler.stop")["profile"]
    nodes = {n["id"]: n for n in prof["nodes"]}
    dt = collections.Counter()
    deltas = prof.get("timeDeltas", [])
    for sid, d in zip(prof.get("samples", []), deltas[1:] + [0]):
        dt[sid] += d
    self_ms = collections.Counter()
    for nid, us in dt.items():
        cf = nodes[nid]["callFrame"]
        u = cf.get("url", "") or "(no url: I.K.E. script or native)"
        key = "%s  [%s:%d]" % (cf.get("functionName") or "(anon)", u[-50:], cf.get("lineNumber", 0) + 1)
        self_ms[key] += us / 1000
    # total time per script (by url), I.K.E.'s isolated scripts have no url
    by_url = collections.Counter()
    for nid, us in dt.items():
        by_url[(nodes[nid]["callFrame"].get("url", "") or "(no url)")[-60:]] += us / 1000
    info = pg.eval("JSON.stringify((function(){var p={};performance.getEntriesByType('paint').forEach(function(e){p[e.name]=Math.round(e.startTime)});"
                   "var n=performance.getEntriesByType('navigation')[0]||{};return {fcp:p['first-contentful-paint'],load:Math.round(n.loadEventEnd||0)}})())")
    res[url] = {"info": info, "top_self": self_ms.most_common(40), "by_script": by_url.most_common(15)}
    print("==", url, info)
    for k, v in self_ms.most_common(18):
        print("   %8.1f ms  %s" % (v, k))
    print("   -- by script:")
    for k, v in by_url.most_common(6):
        print("   %8.1f ms  %s" % (v, k))
json.dump(res, open(out, "w"), indent=1)
