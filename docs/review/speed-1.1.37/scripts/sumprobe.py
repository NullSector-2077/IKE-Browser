"""Summary of the backdrop experiment: per variant, median over rounds of each local page (finished, fcp)."""
import glob
import json
import os
import statistics
import sys

D = sys.argv[1]
vals = {}
for f in glob.glob(D + "/*.json.hook.json"):
    n = os.path.basename(f).split("_r")[0]
    try:
        d = json.load(open(f))
    except Exception:
        continue
    for l in d.get("loads", []):
        if l["round"] == 0 or l["timed_out"]:
            continue                       # the first load of each page warms the cache
        p = l["url"].rsplit("/", 1)[-1]
        e = vals.setdefault(n, {}).setdefault(p, {"fin": [], "fcp": []})
        e["fin"].append(l["finished_ms"]); e["fcp"].append((l.get("info") or {}).get("fcp") or 0)
pages = sorted({p for v in vals.values() for p in v})
order = [n for n in ("136", "137", "noprobe", "fix", "fixnoprobe") if n in vals]
print("%-16s" % "page" + "".join("%20s" % n for n in order))
tot = {n: [0, 0] for n in order}
for p in pages:
    row = "%-16s" % p
    for n in order:
        e = vals[n].get(p)
        if not e:
            row += "%20s" % "-"; continue
        a, b = statistics.median(e["fin"]), statistics.median(e["fcp"])
        tot[n][0] += a; tot[n][1] += b
        row += "%20s" % ("%d / %d" % (a, b))
    print(row)
print("%-16s" % "TOTAL fin/fcp" + "".join("%20s" % ("%d / %d" % tuple(tot[n])) for n in order))
print("(median of %s loads per page and variant; ms: loadFinished / first contentful paint)" %
      {n: len(next(iter(vals[n].values()))["fin"]) for n in order})
