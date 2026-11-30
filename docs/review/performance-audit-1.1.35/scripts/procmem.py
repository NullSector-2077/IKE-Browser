"""Process-tree memory/CPU snapshot for browser audits (PSS/USS/RSS, CPU ticks, threads, ctx switches)."""
import os, json, time, sys

TICK = os.sysconf("SC_CLK_TCK")

def children(pid):
    out = []
    try:
        for t in os.listdir("/proc/%d/task" % pid):
            try:
                out += [int(c) for c in open("/proc/%d/task/%s/children" % (pid, t)).read().split()]
            except OSError:
                pass
    except OSError:
        pass
    return out

def tree(pid):
    res, stack = [], [pid]
    while stack:
        p = stack.pop()
        res.append(p)
        stack += children(p)
    return res

def kind(pid):
    try:
        cmd = open("/proc/%d/cmdline" % pid, "rb").read().split(b"\0")
    except OSError:
        return "gone"
    s = b" ".join(cmd).decode("utf-8", "replace")
    if "--type=renderer" in s:
        return "renderer-ext" if "--extension-process" in s else "renderer"
    if "--type=gpu-process" in s:
        return "gpu"
    if "--type=utility" in s:
        import re
        m = re.search(r"--utility-sub-type=([\w.]+)", s)
        return "utility:" + (m.group(1).split(".")[-1] if m else "?")
    if "--type=zygote" in s:
        return "zygote"
    if "chrome-sandbox" in s:
        return "sandbox-helper"
    if "--type=" in s:
        return "other"
    return "main"

def smaps(pid):
    d = {}
    try:
        for line in open("/proc/%d/smaps_rollup" % pid):
            parts = line.split()
            if len(parts) >= 2 and parts[0].endswith(":") and parts[1].isdigit():
                d[parts[0][:-1]] = int(parts[1])
    except OSError:
        return None
    return {"rss": d.get("Rss", 0), "pss": d.get("Pss", 0), "pss_anon": d.get("Pss_Anon", 0),
            "pss_file": d.get("Pss_File", 0), "pss_shmem": d.get("Pss_Shmem", 0),
            "uss": d.get("Private_Clean", 0) + d.get("Private_Dirty", 0), "swap": d.get("Swap", 0)}

def cpu_ctx(pid):
    try:
        st = open("/proc/%d/stat" % pid).read()
        f = st[st.rfind(")") + 2:].split()
        cpu = (int(f[11]) + int(f[12])) / TICK
        thr = int(f[17])
    except (OSError, IndexError):
        return None
    vol = invol = 0
    tids = {}
    try:
        for t in os.listdir("/proc/%d/task" % pid):
            try:
                v = i = 0
                for line in open("/proc/%d/task/%s/status" % (pid, t)):
                    if line.startswith("voluntary_ctxt_switches"):
                        v = int(line.split()[1])
                    elif line.startswith("nonvoluntary_ctxt_switches"):
                        i = int(line.split()[1])
                try:
                    comm = open("/proc/%d/task/%s/comm" % (pid, t)).read().strip()
                    tst = open("/proc/%d/task/%s/stat" % (pid, t)).read()
                    tf = tst[tst.rfind(")") + 2:].split()
                    tcpu = (int(tf[11]) + int(tf[12])) / TICK
                except (OSError, IndexError):
                    comm, tcpu = "?", 0
                tids[t] = (v + i, comm, tcpu)
                vol += v; invol += i
            except OSError:
                pass
    except OSError:
        pass
    hwm = 0
    try:
        for line in open("/proc/%d/status" % pid):
            if line.startswith("VmHWM"):
                hwm = int(line.split()[1])
    except OSError:
        pass
    return {"cpu_s": cpu, "threads": thr, "ctx_vol": vol, "ctx_invol": invol, "hwm": hwm, "tids": tids}

def snapshot(root, with_mem=True):
    procs = []
    for p in tree(root):
        k = kind(p)
        if k == "gone":
            continue
        rec = {"pid": p, "kind": k}
        c = cpu_ctx(p)
        if c is None:
            continue
        rec.update(c)
        if with_mem:
            m = smaps(p)
            if m:
                rec.update(m)
        procs.append(rec)
    return {"t": time.time(), "procs": procs}

def summarize(snap):
    tot = {}
    by = {}
    for r in snap["procs"]:
        if r["kind"] == "sandbox-helper":
            pass
        for key in ("pss", "uss", "rss", "pss_anon", "pss_file", "pss_shmem", "cpu_s", "threads", "ctx_vol", "ctx_invol"):
            if key in r:
                tot[key] = tot.get(key, 0) + r[key]
                b = by.setdefault(r["kind"].split(":")[0], {})
                b[key] = b.get(key, 0) + r[key]
                b["n"] = b.get("n", 0) + (1 if key == "pss" else 0)
    tot["nproc"] = len(snap["procs"])
    return {"total": tot, "by_kind": by}

def delta(a, b):
    """CPU seconds and ctx switches between two snapshots, per kind (by pid)."""
    pa = {r["pid"]: r for r in a["procs"]}
    out = {}
    threads = {}
    dt = b["t"] - a["t"]
    for r in b["procs"]:
        o = pa.get(r["pid"], {"cpu_s": 0, "ctx_vol": 0, "ctx_invol": 0})
        k = r["kind"].split(":")[0]
        d = out.setdefault(k, {"cpu_s": 0, "ctx": 0})
        d["cpu_s"] += r["cpu_s"] - o["cpu_s"]
        ot = o.get("tids", {})
        for tid, (n, comm, tc) in r.get("tids", {}).items():
            prev = ot.get(tid, (0, comm, 0))
            dn = n - prev[0]
            d["ctx"] += dn
            th = threads.setdefault((k, comm), [0, 0.0])
            th[0] += dn
            th[1] += tc - prev[2]
    tot = {"cpu_s": sum(v["cpu_s"] for v in out.values()), "ctx": sum(v["ctx"] for v in out.values())}
    return {"dt": dt, "total": tot, "by_kind": out,
            "cpu_pct": 100 * tot["cpu_s"] / dt if dt else 0, "wakeups_per_s": tot["ctx"] / dt if dt else 0,
            "top_threads": sorted([[k[0], k[1], v[0], round(v[1], 2)] for k, v in threads.items() if v[0] > 0 or v[1] > 0], key=lambda x: -x[2])[:25]}

if __name__ == "__main__":
    s = snapshot(int(sys.argv[1]))
    print(json.dumps(summarize(s), indent=1))

def smaps_groups(pid, top=40):
    """Pss (kB) of one process grouped by mapping name; anonymous by size class."""
    groups = {}
    name = None
    size = 0
    try:
        f = open("/proc/%d/smaps" % pid)
    except OSError:
        return {}
    for line in f:
        parts = line.split()
        if not parts:
            continue
        if not parts[0].endswith(":") or "-" in parts[0]:
            rng = parts[0].split("-")
            try:
                size = (int(rng[1], 16) - int(rng[0], 16)) // 1024
            except (ValueError, IndexError):
                size = 0
            name = parts[5] if len(parts) > 5 else ""
            if not name:
                name = "[anon >=64M]" if size >= 65536 else "[anon 8-64M]" if size >= 8192 else "[anon 1-8M]" if size >= 1024 else "[anon <1M]"
            elif name.startswith("/memfd:") or name.startswith("/dev/shm"):
                name = name.split(" ")[0][:40]
        elif parts[0] == "Pss:":
            groups[name] = groups.get(name, 0) + int(parts[1])
    return dict(sorted(groups.items(), key=lambda kv: -kv[1])[:top])
