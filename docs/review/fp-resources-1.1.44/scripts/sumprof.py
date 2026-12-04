"""sumprof.py OUT.json...: the mean time of each part of fingerprint.js in a document, from
hooks/prof.py (the page and its frames apart; the first load of each page is left out)."""
import json
import statistics as st
import sys


def parts_of(docs):
    """The whole time of each document, and each part's times (from one mark to the next)."""
    whole, parts = [], {}
    for doc in docs:
        if doc == "x" or doc.get("t0") is None:
            continue
        whole.append(doc["t1"] - doc["t0"])
        marks = doc.get("fp") or []
        for (a, at), (b, bt) in zip(marks, marks[1:]):
            parts.setdefault(a + ">" + b, []).append(bt - at)
    return whole, parts


for path in sys.argv[1:]:
    d = json.load(open(path))
    if "error" in d:
        print(path, d["error"])
        continue
    print("==", path.split("/")[-1], "masks", d.get("masks"), "source bytes", d.get("src_bytes"))
    for page, runs in d["res"].items():
        for who in ("page", "frame"):
            docs = [doc for r in runs[1:] or runs for doc in (r["docs"][:1] if who == "page" else r["docs"][1:])]
            whole, parts = parts_of(docs)
            if not whole:
                continue
            mean = sorted(((k, sum(v) / len(whole)) for k, v in parts.items()), key=lambda kv: -kv[1])[:9]
            print("  %-14s %-5s documents %3d  median %.2f mean %.2f ms | loads %s" % (
                page, who, len(whole), st.median(whole), st.mean(whole), [r["load_ms"] for r in runs]))
            print("      " + "  ".join("%s %.2f" % kv for kv in mean))
