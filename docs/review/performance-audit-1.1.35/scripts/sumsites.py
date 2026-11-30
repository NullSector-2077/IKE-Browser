"""Per-site table from site tour results (bench timeline + hook sites/phases).
usage: sumsites.py LABEL=RESULT.json ..."""
import json, sys, statistics as st
sys.path.insert(0, "/opt/audit/bin")
from phases import analyse
runs = {}
for arg in sys.argv[1:]:
    label, path = arg.split("=", 1)
    ph, h = analyse(path)
    pm = dict(ph)
    rows = {}
    for s in h["sites"]:
        info = json.loads(s["info"]) if isinstance(s.get("info"), str) else (s.get("info") or {})
        sc = json.loads(s["scroll"]) if isinstance(s.get("scroll"), str) else (s.get("scroll") or {})
        p = pm.get(s["url"]) or {}
        bl = s.get("blocked") or {}
        rows[s["url"]] = {"cat": s["cat"], "load_ms": info.get("load"), "dcl_ms": info.get("dcl"), "res": info.get("res"),
                          "dom": info.get("dom"), "fps": (sc or {}).get("fps"), "p95": (sc or {}).get("p95"), "janky": (sc or {}).get("janky"),
                          "cpu_pct": p.get("cpu_pct"), "cpu_main": (p.get("cpu_by_kind") or {}).get("main"),
                          "cpu_rend": (p.get("cpu_by_kind") or {}).get("renderer"), "pss_end": p.get("pss_MB_end"),
                          "blocked": (bl.get("ads", 0) + bl.get("scripts", 0)) if bl else None, "title": info.get("title")}
    runs[label] = rows
json.dump(runs, open("/opt/audit/results/sites_summary.json", "w"), indent=1)
labels = list(runs)
urls = list(runs[labels[0]])
def fmt(v, w=6):
    return ("%" + str(w) + ".0f") % v if isinstance(v, (int, float)) else ("%" + str(w) + "s") % "-"
print("%-45s " % "site" + " | ".join("%s: load res cpu%% pss fps blk" % l for l in labels))
for u in urls:
    line = "%-45s " % u[8:52]
    for l in labels:
        r = runs[l].get(u, {})
        line += " |" + fmt(r.get("load_ms")) + fmt(r.get("res"), 4) + fmt(r.get("cpu_pct"), 4) + fmt(r.get("pss_end")) + fmt(r.get("fps"), 4) + fmt(r.get("blocked"), 4)
    print(line)
for l in labels:
    rs = [r for r in runs[l].values()]
    def med(k):
        v = [r[k] for r in rs if isinstance(r.get(k), (int, float)) and r.get(k)]
        return round(st.median(v), 1) if v else None
    print(l, {k: med(k) for k in ("load_ms", "res", "cpu_pct", "cpu_main", "cpu_rend", "pss_end", "fps", "p95", "dom")})
