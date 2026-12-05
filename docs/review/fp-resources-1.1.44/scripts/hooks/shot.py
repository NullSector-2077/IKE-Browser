"""A picture of a local page (PAGE, of the test pages; WAIT ms after its load): its SHA-256 and the
file OUT.png. For a PDF the engine's viewer is pictured."""
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    from PyQt6.QtCore import QBuffer, QIODevice, QUrl
    win = ike.windows[0]
    win.resize(1000, 1100)
    view = win.current_view()
    yield 3000
    yield from c.wait_fonts(ike)
    view.load(QUrl(c.SITE + os.environ["PAGE"]))
    yield int(os.environ.get("WAIT", "6000"))
    picture = view.grab().toImage()
    picture.save(os.environ["IKE_TEST_OUT"] + ".png")
    data = QBuffer()
    data.open(QIODevice.OpenModeFlag.WriteOnly)
    picture.save(data, "PNG")
    out["picture"] = hashlib.sha256(bytes(data.data())).hexdigest()
