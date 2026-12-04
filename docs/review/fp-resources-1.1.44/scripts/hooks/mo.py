"""Does a MutationObserver that was stopped still cost a document's later insertions? At level
off (the engine alone): dombench.html as it is, and with an observer made and stopped first."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    for tag in ("mo=0", "mo=1") * 3:
        out.setdefault(tag, []).append((yield from c.rounds(view, "%sdombench.html?%s" % (c.SITE, tag))))
