"""The baseline: bare PyQt6 + Qt WebEngine (no I.K.E.), driven by the same page-load hook."""
import json
import os
import sys
import types

from PyQt6.QtCore import QTimer
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication, QMainWindow

app = QApplication(sys.argv[:1])
app.setApplicationName("minimal-qtwe")
profile = QWebEngineProfile("default", app)
win = QMainWindow(); v = QWebEngineView(); v.setPage(QWebEnginePage(profile, v)); win.setCentralWidget(v)
win.resize(2560, 1440); win.showMaximized()
w = types.SimpleNamespace(current_view=lambda: v)
ike = types.SimpleNamespace(windows=[w], config={"shield_level": "none", "dark_mode": "off"},
                            shields=types.SimpleNamespace(site_stats=lambda h: {}))
scope = {}
exec(open(os.environ["IKE_TEST_SCRIPT"]).read(), scope)
out = {}
gen = scope["steps"](ike, app, out)
def step():
    try:
        QTimer.singleShot(next(gen), step)
    except StopIteration:
        json.dump(out, open(os.environ["IKE_TEST_OUT"], "w")); app.quit()
QTimer.singleShot(0, step)
app.exec()
