"""Memory and processor of a page of frames (PAGE, iframes.html) against the light page, REPS
times. MASKS=n keeps only n font masks and PAD=n adds n bytes of comment to fingerprint.js,
both in memory only: to see what the masks and the script's own text cost."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    from ike import fontcheck
    view = ike.windows[0].current_view()
    yield 4000
    yield from c.wait_fonts(ike)
    if os.environ.get("MASKS") and fontcheck.findable() is not None:
        fontcheck._found = fontcheck._found[:int(os.environ["MASKS"])]
        ike.shields.apply_settings()
        yield 1000
    if os.environ.get("PAD"):
        ike.shields._fp_src += "\n//" + "x" * int(os.environ["PAD"]) + "\n"
        ike.shields.apply_settings()
        yield 1000
    out["masks"] = None if fontcheck.findable() is None else len(fontcheck.findable())
    page = os.environ.get("PAGE", "iframes.html")
    out["runs"] = []
    for k in range(int(os.environ.get("REPS", "4"))):
        yield from c.load(view, "%slight.html?r=%d" % (c.SITE, k), 5000)
        light, cpu0 = c.procs(), c.cpu()
        ms = yield from c.load(view, "%s%s?r=%d" % (c.SITE, page, k), 7000)
        full, cpu1 = c.procs(), c.cpu()
        out["runs"].append({"load_ms": ms, "base": light, "full": full,
                            "cpu": {a: round(cpu1[a] - cpu0[a], 2) for a in cpu0}})
