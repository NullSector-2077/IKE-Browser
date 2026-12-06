"""A minimal Qt WebEngine browser, the reference of the deep web-compatibility
study (2026-12). Study material only: not part of I.K.E., of the tests or of
AUTOMAT.

Nothing of I.K.E. is imported: no request interceptor, no page scripts, no
filter lists, no fingerprinting protection, no engine switches of I.K.E.'s.
It opens the given addresses one after the other in one view and, for pages
that define window.__probe (the study's probe page), waits for it and writes
everything to a JSON file. A real site is opened only when the user gives its
address; the probe pages are served by echo_server.py.

  python3 bare_qt.py --manual URL           a window for the owner's manual
                                            tests (sign in by hand; nothing recorded)
  python3 bare_qt.py OUT.json URL [URL...]   (env: BARE_PROFILE=dir for a
  persistent profile, BARE_UA=... to replace the User-Agent, BARE_NOHINTS=1
  to call QWebEngineClientHints.setAllClientHintsEnabled(False), BARE_WAIT=s,
  BARE_ACTION=script run on each page after it is read, BARE_ACTION_WAIT=s)
"""

import json
import os
import sys

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication


class Page(QWebEnginePage):
    def __init__(self, profile, log):
        super().__init__(profile)
        self.log = log

    def javaScriptConsoleMessage(self, level, message, line, source):
        self.log.append({"level": int(level.value), "msg": message[:400], "src": source[:200], "line": line})


def make_profile():
    folder = os.environ.get("BARE_PROFILE")
    if folder:
        profile = QWebEngineProfile("bare", None)
        profile.setPersistentStoragePath(folder + "/storage")
        profile.setCachePath(folder + "/cache")
    else:
        profile = QWebEngineProfile(None)             # off the record
    if os.environ.get("BARE_UA"):
        profile.setHttpUserAgent(os.environ["BARE_UA"])
    if os.environ.get("BARE_NOHINTS"):
        profile.clientHints().setAllClientHintsEnabled(False)     # Qt 6.8+: does it remove them?
    return profile


def main(out_file, urls):
    app = QApplication(sys.argv[:1])
    profile = make_profile()
    console, results = [], []
    view = QWebEngineView()
    view.setPage(Page(profile, console))
    view.resize(1280, 900)
    view.show()
    wait_ms = int(float(os.environ.get("BARE_WAIT", "12")) * 1000)
    state = {"i": -1, "t": 0}

    def next_url():
        state["i"] += 1
        if state["i"] >= len(urls):
            json.dump({"program": "bare Qt WebEngine", "results": results, "console": console},
                      open(out_file, "w"), indent=1)
            app.quit()
            return
        state["t"] = 0
        view.load(QUrl(urls[state["i"]]))
        QTimer.singleShot(1500, poll)

    def poll():
        def got(value):
            state["t"] += 500
            if value or state["t"] >= wait_ms:
                def done(text):
                    results.append({"url": urls[state["i"]], "final": view.url().toString(),
                                    "title": view.title(), "probe": json.loads(value) if value else None,
                                    "text": text})
                    action = os.environ.get("BARE_ACTION")
                    if not action:
                        next_url()
                        return
                    # the study's one action on the page (sign-in probe: an invented address, Next)
                    view.page().runJavaScript(action, 0)

                    def after():
                        def keep(t):
                            results[-1]["after"] = {"final": view.url().toString(), "text": t}
                            next_url()
                        view.page().runJavaScript("document.body ? document.body.innerText.slice(0, 3000) : ''",
                                                  0, keep)
                    QTimer.singleShot(int(float(os.environ.get("BARE_ACTION_WAIT", "10")) * 1000), after)
                # a page without the study's probe: its visible text, for the record
                view.page().runJavaScript("document.body ? document.body.innerText.slice(0, 6000) : ''", 0, done)
            else:
                QTimer.singleShot(500, poll)
        view.page().runJavaScript("window.__probe ? JSON.stringify(window.__probe) : ''", 0, got)

    QTimer.singleShot(0, next_url)
    app.exec()


def manual(url):
    """A plain window on url, for signing in by hand: the engine as Qt ships
    it, with its own User-Agent (QtWebEngine/... included) unless BARE_UA."""
    app = QApplication(sys.argv[:1])
    profile = make_profile()
    view = QWebEngineView()
    view.setPage(QWebEnginePage(profile, view))
    view.page().newWindowRequested.connect(lambda req: view.load(req.requestedUrl()))
    view.resize(1280, 900)
    view.load(QUrl(url))
    view.show()
    app.exec()


if __name__ == "__main__":
    if sys.argv[1] == "--manual":
        manual(sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2:])
