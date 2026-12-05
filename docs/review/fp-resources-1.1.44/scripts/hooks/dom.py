"""What the frame guard costs a script that inserts many nodes, in a page (dombench.html) and
in a frame of the same site (domframe.html): the median round of 9, three loads each."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    for page in ("dombench.html", "domframe.html"):
        out[page] = []
        for k in range(3):
            out[page].append((yield from c.rounds(view, "%s%s?r=%d" % (c.SITE, page, k))))
