"""Print preview: Print… (Ctrl+P, the menus, the page's menu) shows the pages as
they will be printed before anything is printed.

Since the owner's choice of the previews ("variante B"): I.K.E.'s own print
window (printpreview.py) shows the engine's PDF of the page with QtPdf, the
choices beside it; the PDF stays in memory, "Save as PDF" writes the file the
user chose and nothing else. Without QtPdf (python-pyqt6-pdf, not yet installed) Qt's
QPrintPreviewDialog, as before.
"""

import json

import pytest
from panelparts import PARTS as PANEL_PARTS

COMMON = r'''
from PyQt6.QtCore import QUrl

def load(win):
    v = win.current_view()
    done = {}
    v.page().loadFinished.connect(lambda ok: done.setdefault("ok", ok))
    v.load(QUrl.fromLocalFile(PAGE))
    while "ok" not in done:
        yield 20
    yield 300
    return v
'''

STEPS = COMMON + r'''
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWidgets import QFileDialog

def steps(ike, qapp, out):
    from ike import printpreview
    yield 300
    win = ike.windows[0]
    v = yield from load(win)
    bg = QWebEngineSettings.WebAttribute.PrintElementBackgrounds
    out["bg_before"] = v.page().settings().testAttribute(bg)
    win.act_print.trigger()
    dlg = None
    for _ in range(150):
        yield 100
        dlg = getattr(win, "_print_preview", None)
        if dlg is not None and dlg.doc.pageCount() > 0:
            break
    out["dialog"] = isinstance(dlg, printpreview.PrintPreview) and dlg.isVisible()
    out["pages"] = dlg.doc.pageCount()
    out["title"] = dlg.windowTitle()
    out["pdf_in_memory"] = dlg.pdf[:5] == b"%PDF-"
    out["ui_answers"] = True                  # the steps go on: the preview does not block I.K.E.
    # landscape: other sheets, made again by the engine
    before = dlg.pdf
    dlg.orientation.group.button(1).click()
    for _ in range(100):
        yield 100
        if dlg.pdf != before and not dlg._busy:
            break
    out["landscape_new_pdf"] = dlg.pdf != before
    size = dlg.doc.pagePointSize(0)
    out["landscape"] = size.width() > size.height()
    # the backgrounds switch changes the page's own setting while the window is open
    dlg.backgrounds.setChecked(not out["bg_before"])
    yield 50
    out["bg_during"] = v.page().settings().testAttribute(bg)
    # a wrong list of pages: Print is off; "1" with 3 copies: 3 sheets
    dlg.page_list.setText("9999")
    yield 50
    out["wrong_list_go"] = dlg.go.isEnabled()
    dlg.page_list.setText("1")
    dlg.dest.setCurrentIndex(0)
    if dlg.dest.currentData() != "":
        dlg.copies.setValue(3)
    yield 50
    out["sheets_text"] = dlg.sheets_count.text()
    out["to_printer"] = dlg.dest.currentData() != ""
    # Save as PDF of page 1 only: the file the user chose, one page
    dlg.dest.setCurrentIndex(dlg.dest.count() - 1)
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (TARGET, "PDF (*.pdf)"))
    dlg.go.click()
    for _ in range(150):
        yield 100
        if getattr(win, "_print_preview", None) is None:
            break
    from PyQt6.QtPdf import QPdfDocument
    d = QPdfDocument(None)
    d.load(TARGET)
    out["saved_pages"] = d.pageCount()
    out["closed_after_save"] = getattr(win, "_print_preview", None) is None
    out["bg_after"] = v.page().settings().testAttribute(bg)
    # a second Print… replaces the first window
    win.print_page()
    yield 500
    first = win._print_preview
    win.print_page()
    yield 800
    out["second"] = getattr(win, "_print_preview", None) is not first
    win._print_preview.close()
    yield 300
    out["closed"] = getattr(win, "_print_preview", None) is None
'''

FALLBACK = COMMON + r'''
from PyQt6.QtPrintSupport import QPrintPreviewDialog, QPrintPreviewWidget

def steps(ike, qapp, out):
    from ike import printpreview
    printpreview.available = lambda: False          # as without python-pyqt6-pdf
    yield 300
    win = ike.windows[0]
    yield from load(win)
    win.act_print.trigger()
    dlg = prev = None
    for _ in range(100):
        yield 100
        dlg = getattr(win, "_print_preview", None)
        prev = dlg.findChild(QPrintPreviewWidget) if dlg is not None else None
        if prev is not None and prev.pageCount() > 0:
            break
    out["dialog"] = isinstance(dlg, QPrintPreviewDialog) and dlg.isVisible()
    out["pages"] = prev.pageCount() if prev is not None else 0
    win._print_preview.close()
    yield 300
    out["closed"] = getattr(win, "_print_preview", None) is None
'''

PAGE = ("<!doctype html><meta charset=utf-8><title>Long page</title>"
        "<body style='background:#ffd'>"
        + "".join("<p>Paragraph %d of a page long enough for three sheets of paper.</p>" % i
                  for i in range(150)))


# the words tools/test-categories.py knows as verified by arch.yml
NO_QTPDF = "python-pyqt6-pdf is not installed here (an Arch package: arch.yml installs it and runs this case)"


def test_print_shows_ikes_preview_first(run_ike, tmp_path):
    pytest.importorskip("PyQt6.QtPdf", reason=NO_QTPDF)
    page = tmp_path / "long.html"
    page.write_text(PAGE, "utf-8")
    target = tmp_path / "saved.pdf"
    out = run_ike("PAGE = %r\nTARGET = %r\n" % (str(page), str(target)) + STEPS, timeout=180)
    assert out["dialog"] is True
    assert out["pages"] >= 2, out
    assert "Long page" in out["title"]
    assert out["pdf_in_memory"] and out["ui_answers"]
    assert out["landscape_new_pdf"] and out["landscape"], out
    assert out["bg_during"] is (not out["bg_before"]), out
    assert out["bg_after"] is out["bg_before"], out          # the page's own setting is back
    assert out["wrong_list_go"] is False, out
    assert out["sheets_text"].endswith("3" if out["to_printer"] else "1"), out
    assert out["saved_pages"] == 1 and out["closed_after_save"], out
    assert target.read_bytes()[:5] == b"%PDF-"
    assert out["second"] and out["closed"]


def test_without_qtpdf_qts_preview_as_before(run_ike, tmp_path):
    page = tmp_path / "long.html"
    page.write_text(PAGE, "utf-8")
    out = run_ike("PAGE = %r\n" % str(page) + FALLBACK, timeout=120)
    assert out["dialog"] is True and out["pages"] >= 2, out
    assert out["closed"]


def test_the_list_of_pages():
    pytest.importorskip("PyQt6.QtGui")
    from ike.printpreview import page_ranges, parse_pages
    assert parse_pages("1-3, 5", 9) == [1, 2, 3, 5]
    assert parse_pages(" 2 ;4–5", 9) == [2, 4, 5]
    assert parse_pages("3-1", 9) is None and parse_pages("0", 9) is None and parse_pages("10", 9) is None
    assert parse_pages("a", 9) is None and parse_pages("", 9) is None
    r = page_ranges([1, 2, 3, 5]).toRangeList()
    assert [(x.from_, x.to) for x in r] == [(1, 3), (5, 5)]


# QtPdf's two classes as the print window uses them, for where python-pyqt6-pdf is not installed: the
# engine still makes the real PDF; its sheets are counted from it and shown nowhere
STAND_INS = COMMON + PANEL_PARTS + r'''
import re
from types import SimpleNamespace
from PyQt6.QtCore import QMargins, QObject, QPointF, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEngineSettings
from PyQt6.QtWidgets import QAbstractScrollArea, QFileDialog, QLabel


class Doc(QObject):
    def __init__(self, parent):
        super().__init__(parent)
        self.pages = 0

    def load(self, buf):
        self.pages = len(re.findall(rb"/Type\s*/Page[^s]", bytes(buf.data())))

    def close(self):
        self.pages = 0

    def pageCount(self):
        return self.pages


class Navigator(QObject):
    currentPageChanged = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.page = 0

    def currentPage(self):
        return self.page

    def currentLocation(self):
        return QPointF()

    def jump(self, page, _where):
        self.page = page
        self.currentPageChanged.emit(page)


class View(QAbstractScrollArea):
    PageMode = SimpleNamespace(MultiPage="multi")
    ZoomMode = SimpleNamespace(FitInView="page", FitToWidth="width", Custom="custom")

    def __init__(self, parent):
        super().__init__(parent)
        self.nav, self.zoom, self.factor, self.margins = Navigator(), None, 1.0, QMargins()

    def setDocument(self, doc): pass
    def setPageMode(self, mode): pass
    def setPageSpacing(self, n): pass
    def setZoomMode(self, mode): self.zoom = mode
    def zoomFactor(self): return self.factor
    def setZoomFactor(self, f): self.factor = f
    def documentMargins(self): return self.margins
    def setDocumentMargins(self, m): self.margins = m
    def pageNavigator(self): return self.nav


def tab_order(dlg):
    out, w = [], dlg.nextInFocusChain()
    while w is not None and w is not dlg and len(out) < 100:
        if dlg.isAncestorOf(w) and w.focusPolicy() != w.focusPolicy().NoFocus and w.isVisibleTo(dlg):
            out.append(type(w).__name__ + ":" + (getattr(w, "text", lambda: "")() or w.accessibleName()))
        w = w.nextInFocusChain()
    return out


def steps(ike, qapp, out):
    from PyQt6.QtPrintSupport import QPrinterInfo
    from ike import printpreview
    printpreview.QPdfDocument, printpreview.QPdfView = Doc, View
    QPrinterInfo.availablePrinters = staticmethod(lambda: [])     # the same whatever printers are here
    yield 300
    win = ike.windows[0]
    v = yield from load(win)
    win.act_print.trigger()
    dlg = None
    for _ in range(150):
        yield 100
        dlg = getattr(win, "_print_preview", None)
        if dlg is not None and dlg.doc.pageCount() > 0:
            break
    side = dlg.layout().itemAt(2).widget()
    out["choices"] = parts(side.layout())
    out["tab"] = tab_order(dlg)
    out["sheets"] = [dlg.where.text(), dlg.prev.isEnabled(), dlg.next.isEnabled(), dlg.sheets_count.text(),
                     dlg.sheets.zoom]
    dlg.next.click()
    dlg.fit_width.click()
    out["next"] = [dlg.where.text(), dlg.prev.isEnabled(), dlg.sheets.zoom]
    dlg.zoom_in.click()
    out["zoom"] = [dlg.sheets.zoom, round(dlg.sheets.factor, 2)]
    dlg.fit_page.click()
    dlg.prev.click()
    out["prev"] = [dlg.where.text(), dlg.sheets.zoom]
    out["copies"] = [dlg.copies.minimum(), dlg.copies.maximum(), dlg.page_list.placeholderText()]
    asked = []
    v.page().printToPdf = lambda done, layout, *ranges: asked.append(
        [layout.orientation().name, layout.pageSize().id().name, layout.margins().left()]) or done(dlg.pdf)
    dlg.orientation.group.button(1).click()
    yield 400
    dlg.margins.group.button(1).click()
    yield 400
    dlg.paper.setCurrentIndex(dlg.paper.findData(dlg.paper.itemData(1)))
    yield 400
    dlg.orientation.group.button(0).click()
    yield 50
    dlg.margins.group.button(2).click()
    yield 400                                     # choices made quickly: one new PDF
    out["asked"] = list(asked)
    dlg.sheets.pageNavigator().jump(2, None)      # the sheets scrolled in the view itself
    out["scrolled"] = dlg.where.text()
    copies = [w for w in side.findChildren(QLabel) if w.text() == "Copies"][0]
    dlg.dest.addItem("A printer", "a printer")    # as with a printer: Print, copies, the system's window
    dlg.dest.setCurrentIndex(dlg.dest.count() - 1)
    dlg.copies.setValue(2)
    out["printer_dest"] = [dlg.go.text(), dlg.copies.isEnabled(), copies.isEnabled(), dlg.more.isHidden(),
                           dlg.sheets_count.text()]
    dlg.dest.setCurrentIndex(0)
    out["copies_heading"] = copies.isEnabled()
    dlg.page_list.setText("2")
    out["pdf_dest"] = [dlg.go.text(), dlg.copies.isEnabled(), dlg.more.isHidden(), dlg.some_pages.isChecked(),
                       dlg.sheets_count.text()]
    dlg.page_list.setText("2-1")
    out["wrong"] = dlg.go.isEnabled()
    dlg.page_list.setText("")                     # a list still written there is chosen again with new sheets
    dlg.all_pages.setChecked(True)
    out["all"] = [dlg.go.isEnabled(), dlg.sheets_count.text()]
    bg = QWebEngineSettings.WebAttribute.PrintElementBackgrounds
    before = v.page().settings().testAttribute(bg)
    dlg.backgrounds.click()
    out["backgrounds"] = v.page().settings().testAttribute(bg) is not before
    QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (TARGET, "PDF (*.pdf)"))
    dlg.go.click()                                # once the new preview of the backgrounds is made
    for _ in range(50):
        yield 100
        if getattr(win, "_print_preview", None) is None:
            break
    out["saved"] = [getattr(win, "_print_preview", None) is None, open(TARGET, "rb").read() == dlg.pdf,
                    v.page().settings().testAttribute(bg) is before]
    win.print_page()                              # the tab closed: its print window goes with it
    yield 500
    gone = []
    win._print_preview.finished.connect(lambda r: gone.append(r))
    win.add_tab("about:blank")
    yield 300
    win.close_tab(v)
    yield 500
    out["tab_closed"] = [gone, getattr(win, "_print_preview", None) is None]
'''


def test_the_print_windows_choices_with_stand_ins_for_qtpdf(run_ike, tmp_path):
    """The print window's choices in their order and the order of the keyboard's Tab, the sheets' own
    buttons, the layout asked of the engine, the destination, the pages and Save, with QtPdf's view and
    document stood in for (the Arch job runs the real ones above). 1.2.0: written before the window's
    constructor was split."""
    page = tmp_path / "long.html"
    page.write_text(PAGE, "utf-8")
    target = tmp_path / "saved.pdf"
    out = run_ike("PAGE = %r\nTARGET = %r\n" % (str(page), str(target)) + STAND_INS, timeout=180)
    sheets = "Sheets of paper: %d"
    pages = int(out["sheets"][0].rpartition(" ")[2])
    assert pages >= 2, out
    assert out["choices"] == [
        ["label", "Print", False], ["label", sheets % pages, False],
        ["label", "Destination", False], ["choice", "", ["Save as PDF"]],
        ["label", "Pages", False], ["QRadioButton", "All pages", "", ""],
        [["QRadioButton", "Only pages:", "", ""], "QLineEdit"],
        ["label", "Copies", False], "QSpinBox",
        ["label", "Orientation", False], ["card", [["QToolButton", "Portrait", "", ""],
                                                   ["QToolButton", "Landscape", "", ""]]],
        ["label", "Paper size", False], ["choice", "", ["A4", "A3", "A5"]],
        ["label", "Margins", False], ["card", [["QToolButton", "Normal", "", ""], ["QToolButton", "Narrow", "", ""],
                                               ["QToolButton", "None", "", ""]]],
        ["Switch", "Background colours and pictures", "", ""],
        ["QPushButton", "More printer settings…", "", "", "hidden"],
        [["QPushButton", "Cancel", "", ""], ["QPushButton", "Save", "", "", "default"]],
    ], json.dumps(out["choices"])
    assert out["tab"] == [
        "View:", "QToolButton:", "QToolButton:", "QToolButton:Fit width", "QToolButton:Whole page", "QToolButton:−",
        "QToolButton:+", "QComboBox:", "QRadioButton:All pages", "QRadioButton:Only pages:", "QLineEdit:",
        "QSpinBox:1", "QLineEdit:1", "QToolButton:Portrait", "QToolButton:Landscape", "QComboBox:",
        "QToolButton:Normal", "QToolButton:Narrow", "QToolButton:None", "Switch:Background colours and pictures",
        "QPushButton:Cancel", "QPushButton:Save"], out["tab"]
    where = "Page %d of " + str(pages)
    assert out["sheets"] == [where % 1, False, True, sheets % pages, "page"]
    assert out["next"] == [where % 2, True, "width"]
    assert out["zoom"] == ["custom", 1.2] and out["prev"] == [where % 1, "page"]
    assert out["copies"] == [1, 999, "for example 1-3, 5"]
    assert out["asked"] == [["Landscape", "A4", 10.0], ["Landscape", "A4", 5.0], ["Landscape", "A3", 5.0],
                            ["Portrait", "A3", 0.0]]          # the last two made quickly: one new PDF
    assert out["scrolled"] == where % 3
    assert out["printer_dest"] == ["Print", True, True, False, sheets % (2 * pages)]
    assert out["copies_heading"] is False                    # one copy of a file
    assert out["pdf_dest"] == ["Save", False, True, True, sheets % 1]
    assert out["wrong"] is False and out["all"] == [True, sheets % pages]
    assert out["backgrounds"] is True and out["saved"] == [True, True, True]    # the page's own setting is back
    assert out["tab_closed"] == [[0], True]
