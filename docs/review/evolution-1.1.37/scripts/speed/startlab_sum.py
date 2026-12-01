import collections
import json
import statistics as st
import sys

R=[json.loads(l) for l in open(sys.argv[1])]
launch={r["tag"]:r["launch"] for r in R if "launch" in r}
cfg=lambda t:t.rsplit("_",1)[0]
start=collections.defaultdict(list); pages=collections.defaultdict(lambda: collections.defaultdict(list))
for r in R:
    if r.get("page")=="start" and r["tag"] in launch:
        start[cfg(r["tag"])].append(((r["origin"]-launch[r["tag"]]*1000)/1000, (r["origin"]+r["load"])/1000-launch[r["tag"]], (r["origin"]+r["fcp"])/1000-launch[r["tag"]]))
    elif r.get("page") and r["page"]!="start":
        rnd="cold" if r["i"]<=6 else "warm"
        pages[cfg(r["tag"])][(r["page"],rnd)].append((r["load"], r["fcp"], r["responseEnd"]-r["fetchStart"]))
for c in sorted(start):
    v=start[c]; print("%-14s nav-start %.2fs  start-page FCP %.2fs  load %.2fs  (n=%d)"%(c,st.median(x[0] for x in v),st.median(x[2] for x in v),st.median(x[1] for x in v),len(v)))
keys=sorted({k for c in pages for k in pages[c]})
print("\npage load (loadEventEnd ms, median) / FCP")
print("%-20s"%"page"+"".join("%-18s"%c for c in sorted(pages)))
for k in keys:
    print("%-20s"%("%s/%s"%k)+"".join("%-18s"%("%d / %d"%(st.median(x[0] for x in pages[c][k]),st.median(x[1] for x in pages[c][k])) if pages[c][k] else "-") for c in sorted(pages)))
