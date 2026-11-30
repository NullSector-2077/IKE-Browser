# helpers shared by the audit hooks (exec'd into each hook)
import ctypes, gc, os, sys, json, time
class _MI2(ctypes.Structure):
    _fields_ = [(n, ctypes.c_size_t) for n in "arena ordblks smblks hblks hblkhd usmblks fsmblks uordblks fordblks keepcost".split()]
_libc = ctypes.CDLL("libc.so.6")
_libc.mallinfo2.restype = _MI2
def mi():
    m = _libc.mallinfo2()
    return {"arena_MB": round(m.arena / 2**20, 1), "inuse_MB": round(m.uordblks / 2**20, 1),
            "free_MB": round(m.fordblks / 2**20, 1), "mmap_MB": round(m.hblkhd / 2**20, 1)}
def trim():
    _libc.malloc_trim(0)
def rollup(pid=None):
    d = {}
    for line in open("/proc/%s/smaps_rollup" % (pid or "self")):
        p = line.split()
        if len(p) >= 2 and p[0].endswith(":") and p[1].isdigit():
            d[p[0][:-1]] = int(p[1])
    return {"pss_MB": round(d.get("Pss", 0) / 1024, 1), "anon_MB": round(d.get("Pss_Anon", 0) / 1024, 1),
            "uss_MB": round((d.get("Private_Clean", 0) + d.get("Private_Dirty", 0)) / 1024, 1),
            "rss_MB": round(d.get("Rss", 0) / 1024, 1)}
def heapsize():
    for line in open("/proc/self/smaps"):
        pass
    tot = 0; cur = False
    for line in open("/proc/self/smaps"):
        p = line.split()
        if "-" in p[0] and not p[0].endswith(":"):
            cur = line.rstrip().endswith("[heap]")
        elif cur and p[0] == "Pss:":
            tot += int(p[1])
    return round(tot / 1024, 1)
def state():
    gc.collect()
    return {"rollup": rollup(), "mallinfo": mi(), "heap_MB": heapsize()}
def tree_pss():
    sys.path.insert(0, "/opt/audit/bin")
    import procmem
    s = procmem.summarize(procmem.snapshot(os.getpid()))
    return {k: round(v.get("pss", 0) / 1024, 1) for k, v in s["by_kind"].items()} | {"total": round(s["total"].get("pss", 0) / 1024, 1)}
def census():
    from PyQt6.QtCore import QTimer, QObject, QAbstractAnimation
    from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
    from PyQt6.QtWidgets import QApplication
    out = {"pages": [], "profiles": 0, "py_timers_active": [], "animations_running": [], "widgets": len(QApplication.allWidgets())}
    for o in gc.get_objects():
        try:
            if isinstance(o, QWebEnginePage):
                out["pages"].append([o.url().toString()[:70], o.renderProcessPid(), type(o).__name__, o.profile().storageName() or ("OTR" if o.profile().isOffTheRecord() else "")])
            elif isinstance(o, QWebEngineProfile):
                out["profiles"] += 1
            elif isinstance(o, QTimer) and o.isActive():
                p = o.parent()
                out["py_timers_active"].append([o.interval(), o.isSingleShot(), type(p).__name__ if p else None, o.objectName()])
            elif isinstance(o, QAbstractAnimation) and o.state() == QAbstractAnimation.State.Running:
                out["animations_running"].append([type(o).__name__, type(o.parent()).__name__ if o.parent() else None])
        except RuntimeError:
            pass
    from collections import Counter
    out["py_types_top"] = Counter(type(o).__name__ for o in gc.get_objects()).most_common(25)
    out["py_objects"] = len(gc.get_objects())
    out["modules"] = len(sys.modules)
    return out
def first_view(ike):
    w = ike.windows[0]
    return w.current_view()
def wait_load(view, max_ms=60000):
    t = 0
    while t < max_ms:
        yield 250; t += 250
        if not getattr(view, "loading", False) and t > 750:
            return
