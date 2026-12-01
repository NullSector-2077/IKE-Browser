# Speedometer 3.1 inside I.K.E.: the page reports its score itself (ike-reporter.js)
import os

from PyQt6.QtCore import QUrl


def steps(ike, qapp, out):
    yield 3000
    if os.environ.get("DARK"):
        ike.set_dark_mode("on", engine=os.environ["DARK"])
        yield 1500
    v = ike.windows[0].current_view()
    v.load(QUrl(os.environ["SPEEDO_URL"]))
    while not os.path.exists(os.environ["DONE_FILE"]):
        yield 2000
    yield 15000          # bench.py takes its memory snapshot meanwhile
