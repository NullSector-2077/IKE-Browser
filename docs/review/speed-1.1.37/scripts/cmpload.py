"""Per-page comparison: python3 cmpload.py DIR cfgA cfgB ... (finished_ms, mean of the two rounds; fcp)"""
import json
import os
import sys

D = sys.argv[1]; cfgs = sys.argv[2:]
data = {}
for c in cfgs:
    try:
        d = json.load(open(os.path.join(D, c + ".json.hook.json")))
    except Exception:
        continue
    for l in d["loads"]:
        k = l["url"].split("//", 1)[1][:40]
        e = data.setdefault(k, {}).setdefault(c, [])
        e.append((l["finished_ms"] if not l["timed_out"] else None, (l.get("info") or {}).get("fcp"), l["ui_max_stall_ms"], l["main_cpu_ms"]))
print("%-40s" % "page" + "".join("%22s" % c[:21] for c in cfgs))
tot = {c: 0 for c in cfgs}
for k, v in data.items():
    row = "%-40s" % k
    for c in cfgs:
        xs = v.get(c, [])
        f = [x[0] for x in xs if x[0]]
        fc = [x[1] for x in xs if x[1]]
        st = max([x[2] for x in xs] or [0])
        mf = round(sum(f) / len(f)) if f else 0
        tot[c] += mf
        row += "%22s" % ("%d/%d/%d" % (mf, round(sum(fc) / len(fc)) if fc else 0, st))
    print(row)
print("%-40s" % "TOTAL fin" + "".join("%22d" % tot[c] for c in cfgs))
