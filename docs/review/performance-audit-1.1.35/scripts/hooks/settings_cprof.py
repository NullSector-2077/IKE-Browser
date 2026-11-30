exec(open("/opt/audit/hooks/common.py").read())
import cProfile, pstats, io
def steps(ike, qapp, out):
    yield 6000
    dlg = ike.show_settings(); yield 1500; dlg.close(); yield 1500     # warm
    pr = cProfile.Profile()
    pr.enable()
    for k in range(3):
        dlg = ike.show_settings()
        qapp.processEvents()
        dlg.close()
        qapp.processEvents()
    pr.disable()
    s = io.StringIO()
    st = pstats.Stats(pr, stream=s).sort_stats("cumulative")
    st.print_stats(45)
    s2 = io.StringIO()
    pstats.Stats(pr, stream=s2).sort_stats("tottime").print_stats(30)
    out["cum"] = s.getvalue()[-9000:]
    out["tot"] = s2.getvalue()[-6000:]
