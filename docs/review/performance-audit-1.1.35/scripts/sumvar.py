"""Median/min/max per variant from results/var/TAG_variant_run.json"""
import json, glob, sys, statistics as st, re, collections
tag = sys.argv[1] if len(sys.argv) > 1 else "light"
rows = collections.defaultdict(list)
for f in sorted(glob.glob("/opt/audit/results/var/%s_*_*.json" % tag)):
    m = re.match(r".*/%s_(.+)_(\d+)\.json$" % tag, f)
    if not m or f.endswith(".hook.json"):
        continue
    try:
        d = json.load(open(f))
    except Exception:
        continue
    t = d["summary"]["total"]; k = d["summary"]["by_kind"]
    g = d.get("gdbprobe", {})
    rows[m.group(1)].append({
        "pss": t.get("pss", 0) / 1024, "uss": t.get("uss", 0) / 1024, "rss": t.get("rss", 0) / 1024,
        "main": k.get("main", {}).get("pss", 0) / 1024, "rend": k.get("renderer", {}).get("pss", 0) / 1024,
        "nrend": k.get("renderer", {}).get("n", 0), "threads": t.get("threads", 0),
        "start_cpu": t.get("cpu_s", 0), "idle_cpu": d.get("idle", {}).get("cpu_pct", 0), "wake": d.get("idle", {}).get("wakeups_per_s", 0),
        "trim": g.get("trim_saved_pss_MB", 0), "inuse": g.get("malloc_total_inuse_MB", 0), "sys": g.get("malloc_total_system_MB", 0),
        "main_after_trim": (g.get("post", {}).get("pss", 0)) / 1024})
cols = ["pss", "uss", "rss", "main", "main_after_trim", "rend", "nrend", "threads", "start_cpu", "idle_cpu", "wake", "trim", "inuse", "sys"]
print("%-14s %2s " % ("variant", "n") + " ".join("%9s" % c[:9] for c in cols))
out = {}
for v, rs in sorted(rows.items()):
    med = {c: st.median([r[c] for r in rs]) for c in cols}
    rng = {c: (min(r[c] for r in rs), max(r[c] for r in rs)) for c in cols}
    out[v] = {"n": len(rs), "median": med, "range": rng}
    print("%-14s %2d " % (v, len(rs)) + " ".join("%9.1f" % med[c] for c in cols))
    print("%-14s    " % "  range" + " ".join("%9s" % ("%.0f-%.0f" % rng[c]) for c in cols))
json.dump(out, open("/opt/audit/results/var/summary_%s.json" % tag, "w"), indent=1)
