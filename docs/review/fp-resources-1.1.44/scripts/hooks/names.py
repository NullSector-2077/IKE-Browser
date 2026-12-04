"""What Qt lists, what is masked and how many names are hidden under this configuration."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    from PyQt6.QtGui import QFontDatabase

    from ike import fontallow, fontcheck
    yield 3000
    yield from c.wait_fonts(ike)
    families = [str(f) for f in QFontDatabase.families()]
    hidden = getattr(fontallow, "hidden", lambda family: False)      # the base has no hidden names
    out["families"] = len(families)
    out["hidden"] = len([f for f in families if hidden(f)])
    out["masks"] = fontcheck.findable()
