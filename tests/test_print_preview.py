"""Print preview: Print… (Ctrl+P, the menus, the page's menu) shows the pages as
they will be printed before anything is printed.

Since the owner's choice of the previews ("variante B"): I.K.E.'s own print
window (printpreview.py) shows the engine's PDF of the page with QtPdf, the
choices beside it; the PDF stays in memory, "Save as PDF" writes the file the
user chose and nothing else. Without QtPdf (python-pyqt6-pdf, optional) Qt's
QPrintPreviewDialog, as before.
"""

import pytest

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
NO_QTPDF = ("optional dependency python-pyqt6-pdf is not installed here (an Arch package: arch.yml installs it "
            "and runs this case)")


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
