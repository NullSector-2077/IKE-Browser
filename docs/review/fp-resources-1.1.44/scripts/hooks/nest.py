"""Is an empty frame written in the HTML of a frame's own document protected before that
document's own script uses it? PAGES answer in their title (pages/nest-*.html)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    view = ike.windows[0].current_view()
    yield 3000
    for page in os.environ.get("PAGES", "nest-top.html nest-outer.html nest-srcdoc.html").split():
        out[page] = []
        for k in range(3):
            yield from c.load(view, "%s%s?r=%d" % (c.SITE, page, k), 1500)
            out[page].append((yield from c.js(view, "document.title")))
