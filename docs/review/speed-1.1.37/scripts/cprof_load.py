# Python profile of the interface thread while pages load (speed study of 1.1.37)
import cProfile
import io
import os
import pstats

from PyQt6.QtCore import QElapsedTimer, QTimer, QUrl


def steps(ike, qapp, out):
    yield 6000
    urls = [l.split()[-1] for l in open(os.environ["URLS_FILE"]) if l.strip() and not l.startswith("#")]
    v = ike.windows[0].current_view()
    stalls = []
    clock = QElapsedTimer(); clock.start(); last = [None]
    def tick():
        now = clock.elapsed()
        if last[0] is not None and now - last[0] > 60:
            stalls.append([cur[0], now - last[0] - 10])
        last[0] = now
    cur = [""]
    t = QTimer(); t.setInterval(10); t.timeout.connect(tick); t.start()
    pr = cProfile.Profile()
    pr.enable()
    for u in urls:
        cur[0] = u
        v.load(QUrl(u))
        yield 7000
    pr.disable()
    s = io.StringIO()
    st = pstats.Stats(pr, stream=s)
    st.sort_stats("tottime").print_stats(30)
    st.sort_stats("cumulative").print_stats(45)
    out["profile"] = s.getvalue()
    out["stalls"] = stalls
