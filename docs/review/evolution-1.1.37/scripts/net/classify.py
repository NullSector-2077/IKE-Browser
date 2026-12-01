#!/usr/bin/env python3
"""Hosts each browser contacted (runtrack.sh's logs), sorted by two independent
lists: Disconnect's services.json (the list Firefox's tracking protection is
built on; categories Advertising, Analytics, Social, Fingerprinting*,
Cryptomining) and EasyList + EasyPrivacy's domain rules (||domain^, the lists
I.K.E. and Brave use: biased towards them, so both are shown).
usage: classify.py DISCONNECT.json EASYLIST.txt EASYPRIVACY.txt LOGDIR"""
import glob
import json
import os
import re
import statistics
import sys

disc_path, el, ep, logdir = sys.argv[1:5]
TRACK = {"Advertising", "Analytics", "Social", "FingerprintingInvasive", "FingerprintingGeneral", "Cryptomining"}
disc = set()
for cat, entries in json.load(open(disc_path))["categories"].items():
    if cat not in TRACK:
        continue
    for entry in entries:
        for _name, sites in entry.items():
            for _site, domains in sites.items():
                if isinstance(domains, list):
                    disc.update(d.lower() for d in domains)
easy = set()
rule = re.compile(r"^\|\|([a-z0-9.-]+)\^(\$(third-party|3p|all|script|image|xmlhttprequest|subdocument|ping|,)*)?$")
for path in (el, ep):
    for line in open(path, encoding="utf-8", errors="replace"):
        m = rule.match(line.strip())
        if m:
            easy.add(m.group(1))


def listed(host, s):
    parts = host.split(".")
    return any(".".join(parts[i:]) in s for i in range(len(parts) - 1))


rows = {}
for f in sorted(glob.glob(os.path.join(logdir, "*.hosts.jsonl"))):
    name = os.path.basename(f).replace(".hosts.jsonl", "")
    cfg, _, rnd = name.rpartition("_")
    hosts = {json.loads(ln)["host"] for ln in open(f) if '"host"' in ln}
    hosts.discard("127.0.0.1")
    rows.setdefault(cfg, []).append((len(hosts), sum(listed(h, disc) for h in hosts),
                                     sum(listed(h, easy) for h in hosts)))
print("| Browser | runs | hosts contacted | trackers (Disconnect) | ads and trackers (EasyList + EasyPrivacy) |")
print("|---|---|---|---|---|")
for cfg, vals in sorted(rows.items(), key=lambda kv: statistics.median(v[1] for v in kv[1])):
    med = [statistics.median(v[i] for v in vals) for i in range(3)]
    print("| %s | %d | %d | %d | %d |" % (cfg, len(vals), *med))
