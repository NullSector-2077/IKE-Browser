"""Minimal PyQt6 browser: one window, a QTabWidget of QWebEngineViews, a persistent profile.
Used as the baseline of 'Python + PyQt6 + Qt WebEngine' without any I.K.E. feature."""
import sys, os
from PyQt6.QtCore import QUrl
from PyQt6.QtWidgets import QApplication, QMainWindow, QTabWidget
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage
from PyQt6.QtWebEngineWidgets import QWebEngineView

app = QApplication(sys.argv[:1])
app.setApplicationName("minimal-qtwe")
profile = QWebEngineProfile("default", app)
profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
win = QMainWindow()
tabs = QTabWidget()
tabs.setTabsClosable(True)
win.setCentralWidget(tabs)
urls = sys.argv[1:] or ["about:blank"]
for u in urls:
    v = QWebEngineView()
    p = QWebEnginePage(profile, v)
    v.setPage(p)
    v.load(QUrl(u))
    tabs.addTab(v, u[:20])
win.resize(2560, 1440)
win.showMaximized()
sys.exit(app.exec())
