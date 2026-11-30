import sys, time, subprocess, os
sys.path.insert(0, "/opt/audit/bin"); import procmem
def memfd(pid):
    out = {}; cur = None
    for line in open("/proc/%d/smaps" % pid):
        p = line.split()
        if "-" in p[0] and not p[0].endswith(":"):
            cur = p[5] if len(p) > 5 and p[5].startswith("/memfd") else None
            if cur:
                a, b = p[0].split("-"); out.setdefault(cur, []).append((int(b, 16) - int(a, 16)) // 1024)
    return {k: (len(v), sum(v) // 1024) for k, v in out.items()}
for line in sys.stdin:
    pid = int(line)
    print(pid, open("/proc/%d/cmdline" % pid).read().replace("\0", " ")[:60], memfd(pid))
