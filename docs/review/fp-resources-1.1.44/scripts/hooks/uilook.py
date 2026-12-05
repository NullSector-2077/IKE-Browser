"""What I.K.E.'s own interface draws: the window with tabs whose titles are in many scripts,
and a label with a line in each of the scripts of pages/scripts.html, in the interface's font
and its bold (pages/scripts.html and title0-3.html go with the local server's pages). Pictures
next to the result (OUT.window.png, OUT.label.png); also the page itself (OUT.page.png) and,
printed to PDF, whether the PDF holds the key of the hidden names."""
import json
import os
import re
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.environ["IKE_TEST_SCRIPT"]))
import common as c


def steps(ike, qapp, out):
    from PyQt6.QtCore import QUrl
    from PyQt6.QtWidgets import QLabel

    from ike import fontallow
    key = getattr(fontallow, "_key", "")                 # the base has no hidden names
    target = os.environ["IKE_TEST_OUT"]
    win = ike.windows[0]
    win.resize(1500, 1100)
    yield 3000
    yield from c.wait_fonts(ike)
    view = win.current_view()
    yield from c.load(view, c.SITE + "scripts.html", 2500)
    names = json.loads((yield from c.js(view, "JSON.stringify(window.NAMES)")))
    for i in range(4):
        win.add_tab(QUrl("%stitle%d.html" % (c.SITE, i)), background=True)
    yield 3000
    win.grab().save(target + ".window.png")
    view.grab().save(target + ".page.png")
    label = QLabel("<p>" + " &nbsp;·&nbsp; ".join(names) + "</p><p><b>" + " &nbsp;·&nbsp; ".join(names) + "</b></p>")
    label.setWordWrap(True)
    label.setFont(win.font())
    label.resize(1100, 420)
    label.show()
    yield 500
    label.grab().save(target + ".label.png")
    label.close()
    done = {}
    view.page().printToPdf(lambda data: done.setdefault("pdf", bytes(data or b"")))
    for _ in range(300):
        if "pdf" in done:
            break
        yield 100
    pdf = done.get("pdf", b"")
    text = pdf
    for part in pdf.split(b"stream")[1:]:            # the streams too, unpacked
        try:
            text += zlib.decompress(part.lstrip(b"\r\n").split(b"endstream")[0])
        except zlib.error:
            pass
    out["pdf_bytes"] = len(pdf)
    out["hiding"] = bool(key)
    out["key_in_pdf"] = bool(key) and key.encode() in text
    out["font_names_in_pdf"] = sorted({m.decode("latin-1") for m in re.findall(rb"/FontName\s*/([^\s/\[\]<>()]+)", text)})[:60]
