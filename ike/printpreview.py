"""The print preview (the owner's choice of the previews: "variante B").

Print… (Ctrl+P, the menus, the page's menu) opens this window: on the left the
sheets exactly as they will come out, on the right the choices, as I.K.E.'s
panels draw them. The sheets are the engine's own PDF of the page
(QWebEnginePage.printToPdf with the chosen paper, orientation and margins),
shown by QtPdf (QPdfView): what the preview shows is what "Save as PDF"
writes, sharp at every zoom, and the sheet stays white whatever the Dark
Engine or the desktop's colours do to the page.

Everything stays in memory: the PDF of the preview is held in a buffer, never
in a file, so a private window leaves nothing behind; only "Save as PDF"
writes, the file the user chose. Printing goes to the engine's own printing
(QWebEngineView.print) with the same layout, the pages and the copies chosen;
"More printer settings…" opens the system's print window for what only the
printer knows (both sides, colour, trays).

QtPdf's Python module comes with Arch's python-pyqt6-pdf, a dependency of
the package (the owner's decision); I.K.E.'s own updates install no
package, so a copy updated that way before the package is installed again
keeps Qt's QPrintPreviewDialog until then (available(), window.print_page).
"""

import re

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF, Qt, QTimer
from PyQt6.QtGui import QColor, QPageLayout, QPageRanges, QPageSize, QPalette
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import panelkit
from .i18n import T
from .uistyle import Switch

try:                                    # Arch's python-pyqt6-pdf (PKGBUILD depends)
    from PyQt6.QtPdf import QPdfDocument
    from PyQt6.QtPdfWidgets import QPdfView
except ImportError:
    QPdfDocument = QPdfView = None

# the papers offered (the printer's own and the locale's default are added when missing)
PAPERS = (QPageSize.PageSizeId.A4, QPageSize.PageSizeId.A3, QPageSize.PageSizeId.A5,
          QPageSize.PageSizeId.Letter, QPageSize.PageSizeId.Legal)
# margins in millimetres: Chromium's own default is about 1 cm
MARGINS = (("Normal", 10.0), ("Narrow", 5.0), ("None", 0.0))
RENDER_DELAY_MS = 150
MAX_PAGES = 10000                # a list of pages read before the sheets are counted            # choices changed quickly make one new PDF, not one each


def available():
    """True where QtPdf's Python module is installed (python-pyqt6-pdf)."""
    return QPdfView is not None


def parse_pages(text, count):
    """The pages a user wrote ("1-3, 5"), as a sorted list of page numbers, or
    None when the text is not a list of pages between 1 and count."""
    pages = set()
    parts = [p.strip() for p in re.split(r"[,;]", text or "")]
    if not any(parts):
        return None
    for part in parts:
        if not part:
            continue
        m = re.fullmatch(r"(\d+)\s*(?:[-–]\s*(\d+))?", part)
        if not m:
            return None
        a = int(m.group(1))
        b = int(m.group(2)) if m.group(2) else a
        if a < 1 or b < a or b > (count or MAX_PAGES):
            return None
        pages.update(range(a, b + 1))
    return sorted(pages)


def page_ranges(pages):
    """QPageRanges of a sorted list of page numbers (empty: every page)."""
    r = QPageRanges()
    start = prev = None
    for p in pages or ():
        if start is None:
            start = prev = p
        elif p == prev + 1:
            prev = p
        else:
            r.addRange(start, prev)
            start = prev = p
    if start is not None:
        r.addRange(start, prev)
    return r


class Segments(QWidget):
    """A row of buttons where one is chosen (portrait / landscape, the margins)."""

    def __init__(self, parent, names, current=0):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.group = QButtonGroup(self)
        for i, n in enumerate(names):
            b = QToolButton(self)
            b.setText(n)
            b.setCheckable(True)
            b.setChecked(i == current)
            b.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            b.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self.group.addButton(b, i)
            lay.addWidget(b)

    def current(self):
        return max(0, self.group.checkedId())


class PrintPreview(QDialog):
    """The print window of a tab's page (window.print_page)."""

    def __init__(self, view, window):
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.view, self.win = view, window
        self.setWindowTitle(T("Print preview") + " — " + (view.title() or view.url().toString()))
        self._print_state(view)
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        left = self._sheets_side()
        root.addWidget(left, 1)
        line = QFrame(self)
        line.setFrameShape(QFrame.Shape.VLine)
        line.setFrameShadow(QFrame.Shadow.Plain)
        root.addWidget(line)
        side = self._choices_side()
        root.addWidget(side)
        self._connect(view)
        self._dest_changed()
        self.resize(1180, 820)
        QTimer.singleShot(0, self._render)

    def _print_state(self, view):
        """The printer, the preview's PDF, what the window is doing, the page's own backgrounds setting, and the two timers."""
        from PyQt6.QtPrintSupport import QPrinter
        from PyQt6.QtWebEngineCore import QWebEngineSettings
        self.printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        self.pdf = b""
        self._buf = None
        self._busy = self._again = False
        self._printing = False          # a file or a printer is being given the pages
        self._pending = False           # Print or Save pressed, waiting for the preview's PDF
        settings = view.page().settings()
        self._bg_attr = QWebEngineSettings.WebAttribute.PrintElementBackgrounds
        self._bg_before = settings.testAttribute(self._bg_attr)
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(RENDER_DELAY_MS)
        self._render_timer.timeout.connect(self._render)
        self._wait = QTimer(self)
        self._wait.setSingleShot(True)
        self._wait.setInterval(100)
        self._wait.timeout.connect(lambda: None)

    def _sheets_side(self):
        """The sheets, on a surface a little darker than the window, with their own bar under them."""
        left = QWidget(self)
        left.setAutoFillBackground(True)
        pal = left.palette()
        base = pal.color(QPalette.ColorRole.Window)
        surface = QColor(base).darker(118 if base.lightnessF() >= 0.5 else 135)
        pal.setColor(QPalette.ColorRole.Window, surface)
        pal.setColor(QPalette.ColorRole.Base, surface)
        pal.setColor(QPalette.ColorRole.Dark, surface)
        left.setPalette(pal)
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        lv.setSpacing(0)
        self.doc = QPdfDocument(self)
        self.sheets = QPdfView(left)
        self.sheets.setPalette(pal)
        self.sheets.setFrameShape(QFrame.Shape.NoFrame)
        self.sheets.setDocument(self.doc)
        self.sheets.setPageMode(QPdfView.PageMode.MultiPage)
        self.sheets.setZoomMode(QPdfView.ZoomMode.FitInView)
        self.sheets.setPageSpacing(18)
        m = self.sheets.documentMargins()
        m.setLeft(24)
        m.setTop(24)
        m.setRight(24)
        m.setBottom(24)
        self.sheets.setDocumentMargins(m)
        self.sheets.pageNavigator().currentPageChanged.connect(lambda _p: self._show_counts())
        lv.addWidget(self.sheets, 1)
        self._sheets_bar(left, lv)
        return left

    def _sheets_bar(self, left, lv):
        """The page shown and its neighbours, the state of the preview, and the zoom."""
        bar = QHBoxLayout()
        bar.setContentsMargins(12, 6, 12, 8)
        bar.setSpacing(4)
        self.prev = QToolButton(left)
        self.prev.setArrowType(Qt.ArrowType.LeftArrow)
        self.next = QToolButton(left)
        self.next.setArrowType(Qt.ArrowType.RightArrow)
        self.where = QLabel(left)
        self.state = panelkit.dim(QLabel(left))
        self.fit_width = QToolButton(left)
        self.fit_width.setText(T("Fit width"))
        self.fit_page = QToolButton(left)
        self.fit_page.setText(T("Whole page"))
        self.zoom_out = QToolButton(left)
        self.zoom_out.setText("−")
        self.zoom_out.setToolTip(T("Zoom out"))
        self.zoom_in = QToolButton(left)
        self.zoom_in.setText("+")
        self.zoom_in.setToolTip(T("Zoom in"))
        for w in (self.prev, self.where, self.next):
            bar.addWidget(w)
        bar.addSpacing(12)
        bar.addWidget(self.state)
        bar.addStretch(1)
        for w in (self.fit_width, self.fit_page, self.zoom_out, self.zoom_in):
            bar.addWidget(w)
        lv.addLayout(bar)
        self.prev.clicked.connect(lambda: self._go(-1))
        self.next.clicked.connect(lambda: self._go(1))
        self.fit_width.clicked.connect(lambda: self.sheets.setZoomMode(QPdfView.ZoomMode.FitToWidth))
        self.fit_page.clicked.connect(lambda: self.sheets.setZoomMode(QPdfView.ZoomMode.FitInView))
        self.zoom_in.clicked.connect(lambda: self._zoom(1.2))
        self.zoom_out.clicked.connect(lambda: self._zoom(1 / 1.2))

    def _choices_side(self):
        """The choices beside the sheets, each under its heading, and the buttons."""
        side = QWidget(self)
        side.setMinimumWidth(300)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(18, 16, 18, 16)
        sv.setSpacing(6)
        title = QLabel(T("Print"), side)
        f = title.font()
        f.setPointSizeF(f.pointSizeF() * 1.35)
        f.setWeight(f.Weight.DemiBold)
        title.setFont(f)
        sv.addWidget(title)
        self.sheets_count = panelkit.dim(QLabel(side))
        sv.addWidget(self.sheets_count)
        sv.addSpacing(8)

        self._destination(side, sv)
        self._pages_and_copies(side, sv)
        self._paper_choices(side, sv)
        self._backgrounds_and_buttons(side, sv)
        return side

    @staticmethod
    def _heading(side, sv, text):
        """A choice's heading, a little bolder and a little apart from the choice above."""
        lab = QLabel(text, side)
        g = lab.font()
        g.setWeight(g.Weight.DemiBold)
        lab.setFont(g)
        sv.addSpacing(6)
        sv.addWidget(lab)
        return lab

    def _destination(self, side, sv):
        """The printers and Save as PDF; the system's default printer chosen, or the PDF without one."""
        from PyQt6.QtPrintSupport import QPrinterInfo
        self._heading(side, sv, T("Destination"))
        self.dest = QComboBox(side)
        printers = QPrinterInfo.availablePrinters()
        default = QPrinterInfo.defaultPrinter().printerName()
        for p in printers:
            self.dest.addItem(p.printerName(), p.printerName())
        self.dest.addItem(T("Save as PDF"), "")
        if default and self.dest.findData(default) >= 0:
            self.dest.setCurrentIndex(self.dest.findData(default))
        elif not printers:
            self.dest.setCurrentIndex(self.dest.count() - 1)
        sv.addWidget(self.dest)

    def _pages_and_copies(self, side, sv):
        """Every page or only those listed, and the copies."""
        self._heading(side, sv, T("Pages"))
        self.all_pages = QRadioButton(T("All pages"), side)
        self.all_pages.setChecked(True)
        some = QHBoxLayout()
        self.some_pages = QRadioButton(T("Only pages:"), side)
        self.page_list = QLineEdit(side)
        self.page_list.setPlaceholderText(T("for example 1-3, 5"))
        some.addWidget(self.some_pages)
        some.addWidget(self.page_list, 1)
        sv.addWidget(self.all_pages)
        sv.addLayout(some)

        self.copies_label = self._heading(side, sv, T("Copies"))
        self.copies = QSpinBox(side)
        self.copies.setRange(1, 999)
        sv.addWidget(self.copies)

    def _paper_choices(self, side, sv):
        """The orientation, the paper (the printer's own added) and the margins."""
        self._heading(side, sv, T("Orientation"))
        self.orientation = Segments(side, [T("Portrait"), T("Landscape")])
        sv.addWidget(self.orientation)

        self._heading(side, sv, T("Paper size"))
        self.paper = QComboBox(side)
        own = self.printer.pageLayout().pageSize().id()
        ids = list(PAPERS) + ([own] if own not in PAPERS and own != QPageSize.PageSizeId.Custom else [])
        for pid in ids:
            self.paper.addItem(QPageSize(pid).name(), pid)
        self.paper.setCurrentIndex(max(0, self.paper.findData(own)))
        sv.addWidget(self.paper)

        self._heading(side, sv, T("Margins"))
        self.margins = Segments(side, [T(n) for n, _mm in MARGINS])
        sv.addWidget(self.margins)
        sv.addSpacing(8)

    def _backgrounds_and_buttons(self, side, sv):
        """The page's backgrounds, the system's printer window, Cancel and Print."""
        self.backgrounds = Switch(T("Background colours and pictures"), side)
        self.backgrounds.setChecked(self._bg_before)
        sv.addWidget(self.backgrounds)
        sv.addSpacing(4)
        self.more = panelkit.link_button(side, _print_icon(), T("More printer settings…"))
        sv.addWidget(self.more, 0, Qt.AlignmentFlag.AlignLeft)
        sv.addStretch(1)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.cancel = QPushButton(T("Cancel"), side)
        self.go = QPushButton(T("Print"), side)
        self.go.setDefault(True)
        buttons.addWidget(self.cancel)
        buttons.addWidget(self.go)
        sv.addLayout(buttons)

    def _connect(self, view):
        """What the choices and the buttons do; the page's setting given back at the end."""
        self.cancel.clicked.connect(self.reject)
        self.go.clicked.connect(self._go_clicked)
        self.more.clicked.connect(self._more)
        self.orientation.group.idClicked.connect(lambda _i: self._layout_changed())
        self.margins.group.idClicked.connect(lambda _i: self._layout_changed())
        self.paper.currentIndexChanged.connect(lambda _i: self._layout_changed())
        self.backgrounds.toggled.connect(self._backgrounds_changed)
        self.dest.currentIndexChanged.connect(lambda _i: self._dest_changed())
        self.copies.valueChanged.connect(lambda _n: self._show_counts())
        self.all_pages.toggled.connect(lambda _on: self._show_counts())
        self.page_list.textChanged.connect(self._page_list_changed)
        self.finished.connect(self._restore)
        view.destroyed.connect(self._tab_gone)

    # --- the sheets ------------------------------------------------------------------------
    def page_layout(self):
        size = QPageSize(self.paper.currentData())
        orient = (QPageLayout.Orientation.Landscape if self.orientation.current() == 1
                  else QPageLayout.Orientation.Portrait)
        mm = MARGINS[self.margins.current()][1]
        return QPageLayout(size, orient, QMarginsF(mm, mm, mm, mm), QPageLayout.Unit.Millimeter)

    def _layout_changed(self):
        self._render_timer.start()

    def _backgrounds_changed(self, on):
        try:
            self.view.page().settings().setAttribute(self._bg_attr, on)
        except (RuntimeError, AttributeError):
            return
        self._render_timer.start()

    def _render(self):
        """A new PDF of the page with the choices; one at a time (the engine prints one
        thing at a time), the last choice made again when it is done."""
        if self._printing:
            return
        if self._busy:
            self._again = True
            return
        self._busy, self._again = True, False
        self.state.setText(T("Preparing the pages…"))
        try:
            self.view.page().printToPdf(self._rendered, self.page_layout())
        except (RuntimeError, AttributeError):
            self._busy = False

    def _rendered(self, data):
        try:
            self.isVisible()
        except RuntimeError:
            return                                  # the window closed meanwhile
        self._busy = False
        if self._again:
            self._render()
            return
        data = bytes(data or b"")
        if not data:
            self.state.setText(T("The pages could not be prepared."))
            self._show_counts()
            return
        self.state.setText("")
        keep = self.sheets.pageNavigator().currentPage()
        self.pdf = data
        old = self._buf
        self.doc.close()
        self._buf = QBuffer(self)
        self._buf.setData(QByteArray(data))
        self._buf.open(QIODevice.OpenModeFlag.ReadOnly)
        self.doc.load(self._buf)
        if old is not None:
            old.close()
            old.deleteLater()
        n = self.doc.pageCount()
        if 0 < keep < n:
            nav = self.sheets.pageNavigator()
            QTimer.singleShot(0, lambda: nav.jump(keep, nav.currentLocation()))
        self._page_list_changed()

    # --- what is shown under the sheets and under the title --------------------------------
    def pages(self):
        """The pages chosen (a list), [] for every page, or None for a list that is wrong."""
        if self.all_pages.isChecked():
            return []
        return parse_pages(self.page_list.text(), self.doc.pageCount())

    def _page_list_changed(self, *_a):
        if self.page_list.text().strip() and not self.some_pages.isChecked():
            self.some_pages.setChecked(True)
        wrong = self.some_pages.isChecked() and self.pages() is None and bool(self.page_list.text().strip())
        pal = self.page_list.palette()
        pal.setColor(QPalette.ColorRole.Text, panelkit.negative() if wrong else
                     self.palette().color(QPalette.ColorRole.Text))
        self.page_list.setPalette(pal)
        self._show_counts()

    def _show_counts(self):
        n = self.doc.pageCount()
        cur = self.sheets.pageNavigator().currentPage() + 1
        self.where.setText(T("Page %d of %d") % (cur, n) if n else "")
        self.prev.setEnabled(cur > 1)
        self.next.setEnabled(cur < n)
        pages = self.pages()
        chosen = n if pages == [] else len(pages or [])
        copies = 1 if self._to_pdf() else self.copies.value()
        self.sheets_count.setText(T("Sheets of paper: %d") % (chosen * copies) if n else "")
        self.go.setEnabled(bool(n) and pages is not None and not self._printing and not self._pending)

    def _go(self, step):
        nav = self.sheets.pageNavigator()
        n = self.doc.pageCount()
        if n:
            nav.jump(max(0, min(n - 1, nav.currentPage() + step)), nav.currentLocation())
        self._show_counts()

    def _zoom(self, k):
        z = self.sheets.zoomFactor()
        self.sheets.setZoomMode(QPdfView.ZoomMode.Custom)
        self.sheets.setZoomFactor(max(0.1, min(8.0, z * k)))

    # --- the destination ---------------------------------------------------------------------
    def _to_pdf(self):
        return self.dest.currentData() == ""

    def _dest_changed(self):
        pdf = self._to_pdf()
        self.go.setText(T("Save") if pdf else T("Print"))
        self.copies.setEnabled(not pdf)
        self.copies_label.setEnabled(not pdf)
        self.more.setVisible(not pdf)               # the system printer window: printers only
        self._show_counts()

    def _go_clicked(self):
        if self._pending or self._printing or self.pages() is None or not self.doc.pageCount():
            return
        if self._to_pdf():
            self._save()
        else:
            self._setup_printer()
            self._commit(self._print)

    def _alive(self):
        try:
            self.isVisible()
            return True
        except RuntimeError:
            return False

    def _commit(self, then):
        """then() once the preview of the last choice is made (the engine makes one PDF,
        or prints one thing, at a time): the file or the paper is what the preview
        shows. The wait is a timer of this window: it ends with it."""
        self._pending = True
        self.more.setEnabled(False)
        self._show_counts()
        if self._busy or self._render_timer.isActive():
            self._wait.timeout.disconnect()
            self._wait.timeout.connect(lambda: self._commit(then))
            self._wait.start()
            return
        self._pending = False
        then()

    def _save(self):
        name = re.sub(r"[^\w .-]", "_", self.view.title() or "page")[:80] + ".pdf"
        path, _f = QFileDialog.getSaveFileName(self, T("Save as PDF"), str(self.win.app.download_dir() / name),
                                               "PDF (*.pdf)")
        if path and self._alive():
            self._commit(lambda: self._save_to(path))

    def _save_to(self, path):
        pages = self.pages()                        # read again: the sheets may have changed
        if pages is None:
            self.more.setEnabled(True)
            self._show_counts()
            return
        self._printing = True                       # no new preview meanwhile
        self._show_counts()
        if not pages and self.pdf:
            self._write(path, self.pdf)             # the very PDF the preview shows
            return
        self.state.setText(T("Preparing the pages…"))
        try:
            self.view.page().printToPdf(lambda data, p=path: self._write(p, bytes(data or b"")),
                                        self.page_layout(), page_ranges(pages))
        except (RuntimeError, AttributeError):
            self._failed()

    def _write(self, path, data):
        if not self._alive():
            return
        if not data:
            self._failed()
            return
        try:
            with open(path, "wb") as f:
                f.write(data)
        except OSError as e:
            self._failed(e.strerror)
            return
        self._printing = False
        self.accept()

    def _failed(self, why=""):
        self._printing = self._pending = False
        self.state.setText(T("The pages could not be prepared.") + (" " + why if why else ""))
        self.more.setEnabled(True)
        self._render_timer.start()                  # the preview of the choices as they are now
        self._show_counts()

    def _setup_printer(self):
        self.printer.setPrinterName(self.dest.currentData())
        self.printer.setPageLayout(self.page_layout())
        self.printer.setCopyCount(self.copies.value())
        self.printer.setPageRanges(page_ranges(self.pages() or []))

    def _print(self, from_system=False):
        if not from_system:
            if self.pages() is None:                # read again: the sheets may have changed
                self.more.setEnabled(True)
                self._show_counts()
                return
            self._setup_printer()
        self._printing = True
        self._show_counts()
        self.state.setText(T("Printing…"))
        self.win._printer = self.printer
        try:
            self.view.printFinished.connect(self._printed)
            self.view.print(self.printer)
        except (RuntimeError, AttributeError):
            self._failed()

    def _printed(self, ok):
        try:
            self.view.printFinished.disconnect(self._printed)
        except (RuntimeError, TypeError):
            pass
        if not self._alive():
            return
        if not ok:
            self._failed()
            return
        self._printing = False
        self.accept()

    def _more(self):
        """The system's print window, for what only the printer knows; it prints from there."""
        from PyQt6.QtPrintSupport import QPrintDialog
        if self._pending or self._printing or self.pages() is None:
            return
        self._setup_printer()
        dlg = QPrintDialog(self.printer, self)
        if dlg.exec() and self._alive():
            self._commit(lambda: self._print(True))

    # --- the end -----------------------------------------------------------------------------
    def _restore(self, *_a):
        """The page's own printing of its backgrounds, as it was: back to the profile's
        own setting when it was the same (no setting of the page's left behind)."""
        self._render_timer.stop()
        self._wait.stop()
        self._pending = False
        try:
            page = self.view.page()
            profile_value = page.profile().settings().testAttribute(self._bg_attr)
            if profile_value == self._bg_before:
                page.settings().resetAttribute(self._bg_attr)
            else:
                page.settings().setAttribute(self._bg_attr, self._bg_before)
        except (RuntimeError, AttributeError):
            pass

    def _tab_gone(self, *_a):
        try:
            self.reject()
        except RuntimeError:
            pass


def _print_icon():
    from .icons import themed
    return themed(("document-print",))
