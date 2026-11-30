exec(open("/opt/audit/hooks/common.py").read())
def steps(ike, qapp, out):
    P = out.setdefault("phases", [])
    w = ike.windows[0]
    yield 12000                      # the page is already shown: wait for start-up to settle
    v = w.current_view()
    # restart the page so both variants start their light at the same moment
    from PyQt6.QtCore import QUrl
    v.setUrl(QUrl("ike:newtab")); t0 = time.time()
    yield 1500
    shot = os.environ.get("SHOT")
    if shot:
        v.grab().save(shot + "_anim.png")
    t = time.time(); yield 26000; P.append(["anim", t, time.time()])
    while time.time() - t0 < 40: yield 200
    t = time.time(); yield 25000; P.append(["rest", t, time.time()])
    if shot:
        v.grab().save(shot + "_rest.png")
