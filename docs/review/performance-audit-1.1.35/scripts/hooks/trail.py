exec(open("/opt/audit/hooks/common.py").read())
from PyQt6.QtCore import QUrl
def steps(ike, qapp, out):
    from ike import polish
    P = out.setdefault("phases", [])
    def phase(name, ms):
        t = time.time(); yield ms; P.append([name, t, time.time()])
    yield 12000
    w = ike.windows[0]
    w.current_view().setUrl(QUrl("http://127.0.0.1:8000/trackers.html"))
    yield 8000
    b = w.shield_btn
    out["shown_text"] = b.text(); out["level"] = b.level
    D = int(os.environ.get("PHASE_MS", "30000"))
    f0 = getattr(b, "trail_frames", 0)
    yield from phase("trail_on", D)
    out["trail_frames_on"] = getattr(b, "trail_frames", 0) - f0
    polish.PARTS["shield_trail"] = False
    yield 2000
    f1 = getattr(b, "trail_frames", 0)
    yield from phase("trail_off", D)
    out["trail_frames_off"] = getattr(b, "trail_frames", 0) - f1
    polish.PARTS["shield_trail"] = True
    b._trail_wake()
    yield 2000
    yield from phase("trail_on_again", D)
