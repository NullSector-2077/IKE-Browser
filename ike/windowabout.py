"""What the browser window makes of the page and of the program itself: printing, PDF and screenshots;
Settings, the update check, the shortcuts and About (a part of BrowserWindow, window.py)."""

import re
import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import QFileDialog, QMessageBox

from . import APP_LONG_NAME, __version__
from .i18n import T


class WindowAbout:
    """Printing, screenshots and the program's own windows for BrowserWindow."""

    # ------------------------------------------------------------------
    # file actions
    # ------------------------------------------------------------------
    def save_pdf(self):
        v = self.current_view()
        if not v:
            return
        name = re.sub(r"[^\w .-]", "_", v.title() or "page")[:80] + ".pdf"
        path, _f = QFileDialog.getSaveFileName(
            self, T("Save as PDF"), str(self.app.download_dir() / name), "PDF (*.pdf)")
        if path:
            v.page().printToPdf(path)

    def print_page(self):
        v = self.current_view()
        if not v:
            return
        try:
            from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
        except ImportError:
            self.save_pdf()
            return
        try:
            from PyQt6.QtPrintSupport import QPrintPreviewDialog
        except ImportError:
            QPrintPreviewDialog = None
        old = getattr(self, "_print_preview", None)
        if old is not None:
            try:
                old.close()
            except RuntimeError:
                pass
        from . import printpreview
        if printpreview.available():
            # the engine's own PDF of the page, in I.K.E.'s print window (printpreview.py)
            dlg = printpreview.PrintPreview(v, self)
            dlg.finished.connect(lambda _r, d=dlg: self._print_preview_closed(d))
            self._print_preview = dlg
            dlg.open()
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        if QPrintPreviewDialog is None:
            dlg = QPrintDialog(printer, self)
            if dlg.exec():
                self._printer = printer
                v.print(printer)
            return
        # without QtPdf (python-pyqt6-pdf, optional): Qt's own preview first, then
        # the system's print window from its Print button (Qt's own example)
        dlg = QPrintPreviewDialog(printer, self)
        dlg.setWindowTitle(T("Print preview") + " — " + (v.title() or v.url().toString()))
        dlg.resize(980, 760)
        dlg.paintRequested.connect(lambda pr, view=v: self._paint_for_print(view, pr))
        dlg.finished.connect(lambda _r: setattr(self, "_print_preview", None))
        self._printer = printer
        self._print_preview = dlg
        dlg.open()

    def _print_preview_closed(self, dlg):
        if getattr(self, "_print_preview", None) is dlg:
            self._print_preview = None

    def _paint_for_print(self, view, printer):
        """The page drawn into the preview's or the printer's pages. The engine
        draws them in the background: the preview waits for it, as in Qt's own
        example; a tab closed meanwhile ends the wait."""
        from PyQt6.QtCore import QEventLoop
        loop = QEventLoop()
        try:
            view.printFinished.connect(loop.quit)
            view.destroyed.connect(loop.quit)
            QTimer.singleShot(60000, loop.quit)        # never stuck: at most a minute
            view.print(printer)
        except RuntimeError:
            return
        loop.exec()
        try:
            view.printFinished.disconnect(loop.quit)
        except (RuntimeError, TypeError):
            pass

    def screenshot(self, mode="visible"):
        """Screenshot… : "visible" (the toolbar's button and Ctrl+Shift+S), "page"
        (the whole page) or "area" (a part chosen with the mouse), 1.1.24."""
        v = self.current_view()
        if not v:
            return
        from . import screenshot
        cfg = self.app.config

        def taken(pm, v=v):
            # I.K.E. Capture (the effects study, F): the corners come once the picture is made, never in it
            if pm is not None and not pm.isNull():
                screenshot.mark_capture(self, v, None, cfg)
            self._save_screenshot(pm)
        if mode == "page":
            screenshot.whole_page(v, taken)
        elif mode == "area":
            screenshot.AreaPicker(v, self, self._save_screenshot)     # it marks the area itself
        else:
            taken(screenshot.visible(v))

    def _save_screenshot(self, pm):
        if pm is None or pm.isNull():
            return
        path, _f = QFileDialog.getSaveFileName(
            self, T("Save screenshot"), str(self.app.download_dir() / "screenshot.png"),
            "PNG (*.png)")
        if path and pm.save(path if path.lower().endswith(".png") else path + ".png", "PNG"):
            self.osd(T("Screenshot saved"), ("camera-photo-symbolic", "camera-photo", "spectacle"))

    def open_settings(self, page=None):
        return self.app.show_settings(self, page)

    def check_for_updates(self):
        """Help → Check for I.K.E. updates: the same check as the daily one,
        at once, with its answer shown whatever it is (app.check_app_update)."""
        self.app.check_app_update(manual=True)

    def show_shortcuts(self):
        rows = []
        seen = set()
        for a in self.actions():
            keys = ", ".join(k.toString(QKeySequence.SequenceFormat.NativeText)
                             for k in a.shortcuts())
            text = a.text().replace("&", "").rstrip("…")
            if keys and text not in seen and " " in text + " " and not re.match(r"^[a-z0-9-]+$", text):
                seen.add(text)
                rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>%s</b></td></tr>" % (text, keys))
        rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>Ctrl+L</b></td></tr>" % T("Focus the address bar"))
        rows.append("<tr><td>%s&nbsp;&nbsp;</td><td><b>Ctrl+Tab</b></td></tr>" % T("Next tab"))
        box = QMessageBox(self)
        box.setWindowTitle(T("Keyboard shortcuts"))
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText("<table>%s</table>" % "".join(rows))
        box.exec()

    def _engine_age(self):
        from . import chromever
        # measured by the security fixes, not by the Chromium base (140 with
        # the fixes of 157 is not "17 versions behind": docs review of 1.1.18)
        behind = chromever.latest(self.app.config) - chromever.security_major()
        if behind <= 0:
            text = T("Engine age: as recent as the current Chrome")
        else:
            text = T("Engine age: %d Chrome versions behind the current one") % behind
        ref = chromever.latest(self.app.config)
        text += "<br>" + T("Current stable Chrome: %d (%s)") % (ref, T(
            "checked with Google's version list") if chromever.latest_checked(self.app.config) else T(
            "estimated from the calendar: Google's version list could not be reached"))
        late = chromever.security_behind(self.app.config)
        if late >= chromever.OUTDATED_AFTER:
            text += "<br><b>" + T("Security fixes: %d Chrome versions behind. Update the system "
                                  "(sudo pacman -Syu).") % late + "</b>"
        return text

    @staticmethod
    def _media_about(media):
        """media: {format: bool} from ike.mediacheck, None while it is asked,
        {} when the engine did not answer."""
        from . import mediacheck
        if media is None:
            return T("Video and audio formats: checking…")
        if not media:
            return T("Video and audio formats: the engine did not answer")
        yes, no = mediacheck.split(media)
        text = T("Plays: %s") % (", ".join(yes) or "—")
        if no:
            text += "<br>" + T("Does not play: %s — this depends on the engine installed on this system; "
                               "videos offered only in these formats will not play") % ", ".join(no)
        return text

    def about_text(self, media=None):
        """Help → About: versions, and the state of what protects the user.
        media: the formats the engine plays (see _media_about); by default
        what this session already knows."""
        if media is None:
            from . import mediacheck
            media = mediacheck.known()
        from PyQt6.QtCore import QT_VERSION_STR
        from PyQt6.QtWebEngineCore import qWebEngineChromiumVersion

        from .app import INTERNAL_ERRORS, engine_safety_lines, sandbox_off, site_isolated
        chromium = qWebEngineChromiumVersion()
        try:
            from PyQt6.QtWebEngineCore import qWebEngineChromiumSecurityPatchVersion
            patched = qWebEngineChromiumSecurityPatchVersion()
            if patched and patched != chromium:
                chromium += ", " + T("security fixes up to %s") % patched
        except ImportError:                      # Qt older than 6.3
            pass
        lines = ["%s: Qt WebEngine %s (Chromium %s)" % (T("Engine"), QT_VERSION_STR, chromium),
                 self._engine_age(),
                 T("Engine sandbox: OFF (switched off by the environment, or I.K.E. was started as administrator)")
                 if sandbox_off() else T("Engine sandbox: on"),
                 T("Site isolation: every site in its own process") if site_isolated()
                 else T("Site isolation: OFF (switched off on request)"),
                 *engine_safety_lines(T),
                 self._media_about(media),
                 "%s: %s" % (T("Content blocker"), self._engine_about(self.app.blocker)),
                 T("Chrome extensions: not usable with this engine version (enabling one crashes it)"),
                 self._drm_about()]
        if INTERNAL_ERRORS:
            from .config import CACHE_DIR
            lines.append(T("Internal errors this session: %d (details in %s)")
                         % (len(INTERNAL_ERRORS), CACHE_DIR / "errors.log"))
        return "<h2>%s</h2><p>%s %s</p><p>%s</p><p>%s</p>%s%s" % (
            APP_LONG_NAME, T("Version"), __version__, "<br>".join(lines),
            T("An independent, privacy-first browser. No telemetry, no accounts, no sponsored content."),
            self._versions(), self._credits())

    @staticmethod
    def _head_of(name, keys):
        """Values of the first keys of one of I.K.E.'s JSON resources, without reading it all."""
        from .config import RES_DIR
        try:
            with open(RES_DIR / name, encoding="utf-8") as f:
                head = f.read(400)
        except OSError:
            return {}
        out = {}
        for key in keys:
            m = re.search(r'"%s"\s*:\s*"([^"]{1,80})"' % key, head)
            if m:
                out[key] = m.group(1)
        return out

    def _versions(self):
        """Help → About (1.1.20): each component with the version in use."""
        import platform
        from html import escape

        from PyQt6.QtCore import PYQT_VERSION_STR, qVersion
        from PyQt6.QtWebEngineCore import qWebEngineChromiumVersion
        rows = [("I.K.E.", __version__), ("Python", platform.python_version()),
                ("PyQt6", PYQT_VERSION_STR), ("Qt", qVersion()),
                ("Qt WebEngine", "%s (Chromium %s)" % (qVersion(), qWebEngineChromiumVersion()))]
        try:
            import adblock
            rows.append(("I.K.E. AdBlock", adblock.BACKEND))
        except Exception:  # a native module: whatever its import raises, About must still open
            rows.append(("I.K.E. AdBlock", T("not loaded")))
        # 1.1.31 (the owner): only Dark Reader's lists are in I.K.E. (since 1.1.30 its dark mode is the
        # I.K.E. Dark Engine): their date, the one the browser fetched when newer than its own copy
        dr = self._head_of("darkreader-data.json", ("lists_date",))
        from . import darklists
        fetched = darklists.load_fetched()
        date = (fetched or {}).get("lists_date") if darklists.newer_than(fetched, dr) else dr.get("lists_date")
        if date:
            rows.append(("Dark Reader's lists", "%s %s" % (T("site lists of"), date)))
        ubo = self._head_of("ubo-scriptlets.json", ("date", "commit"))
        if ubo.get("date"):
            rows.append(("uBlock Origin scriptlets", "%s (%s)" % (ubo["date"], ubo.get("commit", "")[:7])))
        breeze = self._head_of("icons/sets/breeze/breeze-icons.json", ("version",))
        if breeze.get("version"):
            rows.append(("Breeze icons (KDE)", breeze["version"]))
        last = self.app.config["last_lists_update"]
        rows.append((T("Filter lists"), T("Last update: %s") % (
            time.strftime("%d/%m/%Y %H:%M", time.localtime(last)) if last else T("never"))))
        return "<p><b>%s</b><br><small>%s</small></p>" % (
            T("Components and versions"),
            "<br>".join("%s — %s" % (escape(n), escape(v)) for n, v in rows))

    # Who I.K.E. stands on (1.1.14): names and licences, shown in Help -> About.
    # The full list, with the Rust libraries, is docs/THIRD-PARTY.md; the texts
    # are installed in /usr/share/licenses/ike-browser (1.1.18).
    CREDITS = (
        ("adblock-rust (Brave Software)", "MPL-2.0"),
        ("Rust libraries of the AdBlock engine (licences in /usr/share/licenses/ike-browser)",
         "MIT / Apache-2.0 / MPL-2.0 / Unicode-3.0 / Unlicense"),
        ("uBlock Origin scriptlets and filters (Raymond Hill and contributors)", "GPL-3.0"),
        ("EasyList, EasyPrivacy, EasyList Italy (The EasyList authors)", "GPL-3.0 / CC BY-SA 3.0"),
        ("EasyList Cookie List (The EasyList authors)", "CC BY 3.0"),
        ("Malicious URL Blocklist (curben, from abuse.ch URLhaus)", "CC0 1.0 / MIT"),
        ("Phishing URL Blocklist (curben, from OpenPhish, IPThreat and PhishTank)", "CC BY-SA 4.0"),
        ("Dark Reader's lists (Dark Reader Ltd)", "MIT"),
        ("Brave's debounce list (Brave Software)", "MPL-2.0"),
        ("Qt, Qt WebEngine (The Qt Company), Chromium (The Chromium Authors)", "LGPL-3.0 / BSD"),
        ("PyQt6 (Riverbank Computing)", "GPL-3.0"),
        ("Lucide icons", "ISC"),
        ("Phosphor Icons", "MIT"),
        ("Breeze icons (KDE)", "LGPL-3.0"),
        ("Orbitron typeface (The Orbitron Project Authors)", "SIL OFL 1.1"),
    )

    def _credits(self):
        from html import escape
        rows = "<br>".join("%s%s" % (escape(name), (" — " + escape(lic)) if lic else "")
                           for name, lic in self.CREDITS)
        return "<p><b>%s</b><br><small>%s<br>%s</small></p>" % (
            T("Components and licences"), rows,
            T("I.K.E. is free software (GPL-3.0). Every component keeps its own licence."))

    def about_dialog(self):
        """The About window (1.1.21: its text scrolls inside a window that fits the screen)."""
        from .dialogs import AboutDialog
        return AboutDialog(self.app.icon, self.about_text(), self)

    def show_about(self):
        from . import mediacheck
        box = self.about_dialog()
        self._about_box = box

        def answered(result):
            if self._about_box is box:
                box.setText(self.about_text(result))
        if mediacheck.known() is None:
            mediacheck.ask(self, answered)
        box.exec()
        self._about_box = None
