exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    T = out.setdefault("tl", [])
    t0 = float(os.environ.get("IKE_T0", time.time()))
    def rec(tag):
        r = rollup(); m = mi()
        T.append([tag, round(time.time() - t0, 1), r["pss_MB"], m["inuse_MB"], m["free_MB"], heapsize()])
    for i in range(6):
        rec("start+%ds" % (i * 2)); yield 2000
    for i in range(4):
        rec("t"); yield 5000
    trim(); rec("after_trim_1")
    yield 3000
    w = ike.windows[0]; v = w.current_view()
    for u in ["https://en.wikipedia.org/wiki/Linux", "https://www.bbc.com/news", "https://www.ansa.it/", "https://www.amazon.it/", "https://www.repubblica.it/"]:
        v.load(QUrl(u)); yield 9000; rec("after " + u.split("/")[2])
    trim(); rec("after_trim_2")
_orig = steps
def steps(ike, qapp, out):
    import glob
    g = _orig(ike, qapp, out)
    n = 0
    for w in g:
        n += 1
        if n == 3:
            c = census(); out["pages"] = c["pages"]; out["profiles"] = c["profiles"]
            sys.path.insert(0, "/opt/audit/bin"); import procmem
            out["renderers"] = []
            for p in procmem.tree(os.getpid()):
                if procmem.kind(p) == "renderer":
                    cmd = open("/proc/%d/cmdline" % p, "rb").read().replace(b"\0", b" ").decode()
                    import re
                    out["renderers"].append([p, " ".join(x for x in cmd.split() if x.startswith(("--renderer-client-id", "--extension", "--lang", "--first-renderer", "--webengine-schemes")))[:200]])
        yield w
