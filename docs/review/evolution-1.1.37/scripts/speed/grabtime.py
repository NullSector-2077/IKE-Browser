import time


def steps(ike, qapp, out):
    yield 4000
    w = ike.windows[0]
    res = {}
    for size in ((2560, 1400), (1920, 1040), (1366, 730)):
        w.showNormal(); w.resize(*size); yield 1500
        v = w.current_view()
        ts = []
        for _ in range(8):
            t = time.perf_counter(); v.grab(); ts.append((time.perf_counter() - t) * 1000); yield 200
        res["%dx%d view %dx%d" % (size[0], size[1], v.width(), v.height())] = sorted(ts)[len(ts)//2]
    out["grab_ms"] = res
    print("GRAB", res, flush=True)
