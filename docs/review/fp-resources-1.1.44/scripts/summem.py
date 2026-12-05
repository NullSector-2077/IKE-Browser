"""summem.py OUT.json...: the medians of hooks/mem.py's runs (the first run of each is left out)."""
import json
import statistics as st
import sys


def total(procs):
    return sum(procs.values())


for path in sys.argv[1:]:
    d = json.load(open(path))
    if "error" in d:
        print(path, d["error"][-300:])
        continue
    runs = d["runs"][1:]
    print("%-28s masks %-5s load %5.0f ms  cpu all %.2f s renderers %.2f s | renderers +%5.1f MB | all %6.1f MB (+%5.1f)" % (
        path.split("/")[-1][:-5], d["masks"], st.median(r["load_ms"] for r in runs),
        st.median(r["cpu"]["all"] for r in runs), st.median(r["cpu"]["renderers"] for r in runs),
        st.median(r["full"].get("renderer", 0) - r["base"].get("renderer", 0) for r in runs),
        st.median(total(r["full"]) for r in runs), st.median(total(r["full"]) - total(r["base"]) for r in runs)))
