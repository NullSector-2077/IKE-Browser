"""Per-phase CPU%, wakeups/s and PSS from a bench timeline + the hook's phases.
usage: phases.py RESULT.json"""
import json, sys
def analyse(path):
    r = json.load(open(path))
    h = json.load(open(path + ".hook.json"))
    tl = r["timeline"]
    out = []
    for name, a, b in h.get("phases", []):
        pts = [x for x in tl if a <= x["abs"] <= b]
        if len(pts) < 2:
            out.append([name, None]); continue
        dt = pts[-1]["abs"] - pts[0]["abs"]
        cpu = (pts[-1]["cpu_s"] - pts[0]["cpu_s"]) / dt * 100
        ctx = (pts[-1]["ctx"] - pts[0]["ctx"]) / dt
        kinds = {}
        for k in pts[-1]["kinds"]:
            if k in pts[0]["kinds"]:
                kinds[k] = round((pts[-1]["kinds"][k][1] - pts[0]["kinds"][k][1]) / dt * 100, 2)
        pss = [x.get("pss", 0) for x in pts]
        out.append([name, {"s": round(dt, 1), "cpu_pct": round(cpu, 2), "wake_s": round(ctx, 1), "cpu_by_kind": kinds,
                           "pss_MB_end": round(pss[-1] / 1024, 1), "pss_MB_max": round(max(pss) / 1024, 1),
                           "kinds_pss_end": {k: v[0] for k, v in pts[-1]["kinds"].items()}}])
    return out, h
if __name__ == "__main__":
    out, h = analyse(sys.argv[1])
    for name, d in out:
        print("%-28s %s" % (name, json.dumps(d)))
    for k, v in h.items():
        if k not in ("phases",):
            print(k, json.dumps(v)[:600])
