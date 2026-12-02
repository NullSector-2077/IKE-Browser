"""Font masks study: I.K.E. started at Kontrol, the 30-frame page of tests/measure_perf.py.
python3 frames.py OUT.json   (IKE_TEST_APP = the tree, FONTX_VARIANT = "" | A | B | C)"""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.environ["IKE_TEST_APP"] + "/tests")
import measure_perf as mp

STEPS = r'''
BASE = %r
def steps(ike, qapp, out):
    from ike import fontcheck
    me = os.getpid()
    win = ike.windows[0]
    view = win.current_view()
    for _ in range(600):
        if fontcheck.findable() is not None:
            break
        yield 100
    out["masks"] = len(fontcheck.findable() or [])
    yield 3000
    out["pss_start"] = pss(tree(me))
    rows = []
    for i in range(8):
        c0 = cpu(tree(me))
        ms = yield from load(view, BASE + "/frames?k%%d" %% i)
        yield 1500
        rows.append([ms, cpu(tree(me)) - c0, pss(tree(me))])
    out["rows"] = rows
    from PyQt6.QtGui import QFontDatabase
    out["qt_families"] = len(QFontDatabase.families())
'''

def main():
    srv = mp.serve()
    base = "http://127.0.0.1:%d" % srv.server_address[1]
    home = Path(tempfile.mkdtemp(prefix="ike-font-"))
    mp.make_home(home, {}, {"shield_level": "strict"})
    res = []
    for r in range(int(os.environ.get("STARTS", "2"))):       # the same profile: the font cache made at the first
        res.append(mp.run(mp.COMMON + STEPS % base, home))
    json.dump(res, open(sys.argv[1], "w"))
    for x in res:
        rows = x["rows"][1:]
        ms = sorted(r[0] for r in rows); cp = sorted(r[1] for r in rows)
        print("masks", x["masks"], "qt", x["qt_families"], "load ms med", round(ms[len(ms)//2]), "cpu s med", round(cp[len(cp)//2], 2),
              "pss start", x["pss_start"], "pss end", rows[-1][2])
main()
