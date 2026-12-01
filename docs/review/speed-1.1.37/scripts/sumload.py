"""Summary of the page-load campaign: python3 sumload.py DIR [REF_PREFIX]
For each configuration (file DIR/<ver>_<level>_<dark>.json.hook.json): per round (0 cold cache,
1 warm), the median over the pages of loadFinished, first contentful paint, largest contentful
paint and the load event, the sum of the load times, the interface's worst stall, timeouts; and
per page the geometric mean of the ratio to the reference version at the same configuration."""
import glob
import json
import math
import os
import statistics
import sys

D = sys.argv[1]
REF = sys.argv[2] if len(sys.argv) > 2 else "136"


def load(f):
    try:
        return json.load(open(f))
    except (OSError, ValueError):
        return None


def by_url(d, rnd, key):
    out = {}
    for l in d.get("loads", []):
        if l["round"] != rnd:
            continue
        if key == "finished_ms":
            v = None if l["timed_out"] else l["finished_ms"]
        elif key.startswith("ui_"):
            v = l[key]
        else:
            v = (l.get("info") or {}).get(key) or None
        out[l["url"]] = v
    return out


def med(xs):
    xs = [x for x in xs if x]
    return round(statistics.median(xs)) if xs else None


def gmean_ratio(a, b):
    r = [a[u] / b[u] for u in a if a.get(u) and b.get(u)]
    return round(math.exp(sum(math.log(x) for x in r) / len(r)), 3) if r else None


rows = []
files = sorted(glob.glob(os.path.join(D, "*.json.hook.json")))
data = {os.path.basename(f)[:-len(".json.hook.json")]: load(f) for f in files}
print("%-26s %5s %6s %6s %6s %6s %7s %6s %5s %5s %7s %7s" % (
    "config", "round", "fin", "fcp", "lcp", "load", "sumfin", "stall", ">50", "tmo", "fin/ref", "fcp/ref"))
for name, d in sorted(data.items()):
    if not d or "loads" not in d:
        print(name, "NO DATA", (d or {}).get("error", "")[:200])
        continue
    ver, _, cfg = name.partition("_")
    ref = data.get(REF + "_" + cfg) if ver != REF else None
    for rnd in (0, 1):
        fin = by_url(d, rnd, "finished_ms")
        fcp = by_url(d, rnd, "fcp")
        lcp = by_url(d, rnd, "lcp")
        ld = by_url(d, rnd, "load")
        stall = by_url(d, rnd, "ui_max_stall_ms")
        s50 = sum(l["ui_stalls_50"] for l in d["loads"] if l["round"] == rnd)
        tmo = sum(1 for l in d["loads"] if l["round"] == rnd and l["timed_out"])
        rf = rfc = None
        if ref and "loads" in ref:
            rf = gmean_ratio(fin, by_url(ref, rnd, "finished_ms"))
            rfc = gmean_ratio(fcp, by_url(ref, rnd, "fcp"))
        print("%-26s %5s %6s %6s %6s %6s %7s %6s %5s %5s %7s %7s" % (
            name, "cold" if rnd == 0 else "warm", med(fin.values()), med(fcp.values()), med(lcp.values()),
            med(ld.values()), sum(v for v in fin.values() if v), max(v for v in stall.values() if v is not None),
            s50, tmo, rf or "", rfc or ""))
