#!/usr/bin/env python3
"""Medians and spread of the runs. usage: summarize.py speedo RESULTS.jsonl | summarize.py mem DIR"""
import glob
import json
import os
import re
import statistics
import sys


def speedo(path):
    rows = {}
    for ln in open(path):
        d = json.loads(ln)
        cfg, _, rnd = d["tag"].rpartition("_")
        try:
            rows.setdefault(cfg, []).append((int(rnd), float(d["score"])))
        except ValueError:
            pass
    base = None
    print("| configuration | runs | median | min–max | per run |")
    print("|---|---|---|---|---|")
    for cfg, vals in rows.items():
        sc = [v for _r, v in sorted(vals)]
        med = statistics.median(sc)
        base = base or med
        print("| %s | %d | %.2f | %.2f–%.2f | %s |" % (cfg, len(sc), med, min(sc), max(sc), " ".join("%.2f" % x for x in sc)))


def mem(d):
    rows = {}
    for f in sorted(glob.glob(os.path.join(d, "*.json"))):
        m = re.match(r"(.+)_n(\d+)_(\d+)\.json$", os.path.basename(f))
        if not m:
            continue
        r = json.load(open(f))
        tot = [s.get("pss", 0) / 1024 for s in r.get("summaries", [])]
        t = r["summary"]["total"]
        rows.setdefault((m.group(1), int(m.group(2))), []).append(
            (statistics.median(tot) if tot else t.get("pss", 0) / 1024, t["nproc"], t.get("cpu_s", 0)))
    print("| browser | tabs | runs | PSS MB (median) | min–max | processes | CPU s to settle |")
    print("|---|---|---|---|---|---|---|")
    for (cfg, n), vals in sorted(rows.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        p = [v[0] for v in vals]
        print("| %s | %d | %d | %.0f | %.0f–%.0f | %s | %.1f |" % (
            cfg, n, len(vals), statistics.median(p), min(p), max(p),
            "/".join(str(v[1]) for v in vals), statistics.median(v[2] for v in vals)))


{"speedo": speedo, "mem": mem}[sys.argv[1]](sys.argv[2])
