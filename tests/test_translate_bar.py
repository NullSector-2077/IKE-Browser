"""The shield keeps its place and the fixed Translate button opens the local panel."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from test_security import JS

from ike import translate

ARTICLE = ('<!doctype html><html lang="de"><title>Artikel</title><body><p id="t">Guten Morgen, '
           'liebe Freunde.</p></body></html>')


def test_no_online_translation_endpoints():
    root = Path(__file__).resolve().parents[1] / "ike"
    providers = ("translate.google", "translate.yandex", ".deepl.com", "lingva.ml",
                 "translate.goog", "turbopages")
    # The obsolete config defaults remain. These two data files ship rules for
    # visiting sites normally, independent of I.K.E.'s translation feature.
    retained = {"config.py", "resources/brave-debounce.json", "resources/darkreader-data.json"}
    for path in root.rglob("*"):
        if path.suffix not in (".py", ".js", ".json") or path.relative_to(root).as_posix() in retained:
            continue
        code = path.read_text(encoding="utf-8").lower()
        assert not any(provider in code for provider in providers), path
        assert not any(key in code for key in ("translate_url", "translate_service", "translate_confirmed")), path



def test_sites_always_translated():
    cfg = {}
    translate.set_always(cfg, "Example.ORG", True)
    assert translate.always(cfg, "example.org") and not translate.always(cfg, "other.org")
    translate.set_always(cfg, "example.org", False)
    assert cfg["translate_sites"] == []
    assert not translate.always({"translate_sites": "example.org"}, "example.org")      # not a list
    for i in range(translate.SITES_MAX + 5):
        translate.set_always(cfg, "s%d.example" % i, True)
    assert len(cfg["translate_sites"]) == translate.SITES_MAX


# --- in the browser ---------------------------------------------------------------
@pytest.fixture
def site():
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            data = ARTICLE.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield "http://127.0.0.1:%d" % srv.server_address[1]
    srv.shutdown()


BAR = JS + r'''
def steps(ike, qapp, out):
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QToolButton

    from ike import translatehw
    # a catalog without German: the panel's note for a language with no model, whatever the shipped one holds
    translatehw.load_catalog = lambda: {"version": 1, "runtime": {}, "models": []}
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "__SITE__/article")
    yield 600
    b = win.shield_btn
    out["clear_button"] = win.urlbar.isClearButtonEnabled()
    # the zoom's sign in the bar, which Qt puts before the shield
    win.zoom(1)
    yield 300
    zoom = [w for w in win.urlbar.findChildren(QToolButton) if w.defaultAction() is win.urlbar.zoom_act][0]
    places = []
    for n in (0, 7, 42, 128, 999, 1520, 99999):
        b.setText(str(n) if n else "")
        win.urlbar.place_end()
        yield 120
        places.append([b.width(), b.mapTo(win, QPoint(0, 0)).x() + b.icon_rect().x(),
                       zoom.mapTo(win, QPoint(0, 0)).x(), b.shown_text() if n else ""])
    out["places"] = places
    # the rails (the owner's choice "A"): as long as the number, from the octagon's side
    rails = []
    for n in ("7", "128", "1520"):
        b.setText(n)
        lines, _stroke = b.rails()
        rails.append([round(lines[0][2].x(), 1), round(lines[0][0].x(), 1), round(b.count_start(), 1),
                      lines[0][0].y() < b.height() / 2 < lines[1][0].y()
                      and abs(lines[0][0].y() + lines[1][0].y() - b.height()) < 1e-9])     # mirrored about the middle
    out["rails"] = rails
    # the number centred between the rails' two ends and between the rails (the owner, 1.2.x: by measure,
    # not by eye): drawn eight times finer, the edges of its figures; the rails' cut end reaches half its
    # stroke past its point, across the 45 degrees
    from math import sqrt

    from PyQt6.QtGui import QBitmap, QColor, QImage, QPainter, QRegion
    centred = []
    for n in ("7", "128", "1k"):
        b.setText(n)
        fine = QImage(b.width() * 8, b.height() * 8, QImage.Format.Format_ARGB32_Premultiplied)
        fine.setDevicePixelRatio(8)
        fine.fill(0)
        p = QPainter(fine)
        b._draw_count(p, b.shown_text(), b.count_pixels(), b.cell(), b.count_start(), QColor("white"), True, {}, 1.0)
        p.end()
        ink = QRegion(QBitmap.fromImage(fine.createAlphaMask())).boundingRect()
        (top, bottom), weight = b.rails()
        left, right = ink.left() / 8 - (top[-1].x() - weight / 2 / sqrt(2)), top[0].x() - (ink.right() + 1) / 8
        above, below = ink.top() / 8 - top[0].y(), bottom[0].y() - (ink.bottom() + 1) / 8
        centred.append([round(left - right, 2), round(above - below, 2)])
    out["centred"] = centred
    # a long address stops before the number's rails, with room to spare (the owner)
    out["margin"] = [win.urlbar.textMargins().right() if not win.urlbar.isRightToLeft()
                     else win.urlbar.textMargins().left(), b.width(), win.urlbar.END_MARGIN, win.urlbar.END_GAP]
    # the rails start a little away from the octagon's rim
    from ike.shieldpanel import TOOLBAR_SHIELD_GROW, octagon
    lines, _w = b.rails()
    poly, _side, stroke = octagon(b.icon_rect(), TOOLBAR_SHIELD_GROW)
    y = lines[0][0].y()
    a, c = poly[7], poly[0]                       # the slanted edge between the left side and the top
    t = (y - a.y()) / (c.y() - a.y()) if c.y() != a.y() else 0
    edge_x = a.x() + max(0.0, min(1.0, t)) * (c.x() - a.x())
    out["rail_start"] = [round(edge_x - stroke / 2 - lines[0][0].x(), 2)]
    out["cells"] = [b.count_width("7"), b.count_width("1k"), b.cell()]
    out["octagon_end"] = [b.icon_rect().right(), b.width()]
    # the shield paints itself opaque: its mask inside the button, or Qt leaves the lock and the search
    # engine before it unpainted
    out["mask"] = [b.rect().contains(b.mask().boundingRect()), b.mask().isEmpty()]
    win.zoom(0)
    # Translate: fixed right after the bookmark button, outside the bar
    star = [w for w in win.nav.findChildren(QToolButton) if w.defaultAction() is win.act_tb_bookmark][0]
    tbtn = [w for w in win.nav.findChildren(QToolButton) if w.defaultAction() is win.act_tb_translate][0]
    acts = win.nav.actions()
    out["order"] = acts.index(win.act_tb_translate) - acts.index(win.act_tb_bookmark)
    out["beside"] = [star.geometry().right(), tbtn.geometry().left(),
                     win.urlbar.mapTo(win.nav, QPoint(win.urlbar.width(), 0)).x()]
    out["enabled"] = win.act_tb_translate.isEnabled()
    # its panel: the page's language, the target, the button's text
    QTest.mouseClick(tbtn, Qt.MouseButton.LeftButton)
    yield 600
    menu, panel = win.panel_of("translate")
    out["panel"] = [menu.isVisible(), panel.found.text(), panel.target.currentData(), panel.go.text(),
                    panel.go.isEnabled(), panel.always.isEnabled(), panel.settings.isVisible(),
                    panel.model_note.text(), panel.engine.text()]
    panel.go.click()
    out["unchanged"] = [view.url().toString(), len(view.page().scripts().find("ike-local-translation"))]

'''


def test_the_octagon_stays_and_translate_is_fixed_beside_the_star(run_ike, site):
    out = run_ike(BAR.replace("__SITE__", site), settings={
        "translate_confirmed": True, "translate_service": "custom",
        "translate_url": site + "/retired?u={url}&l={lang}", "translate_target": "it"}, timeout=120)
    assert "error" not in out, out.get("error")
    assert out["clear_button"] is False
    # the button keeps its width; the octagon and Qt's icons before it keep their place
    widths, octagons, zooms, shown = zip(*out["places"])
    assert len(set(widths)) == 1 and len(set(octagons)) == 1 and len(set(zooms)) == 1, out["places"]
    assert list(shown) == ["", "7", "42", "128", "999", "1k", "99k"], shown
    assert out["octagon_end"][0] == out["octagon_end"][1]
    assert out["mask"] == [True, False], out["mask"]
    (end7, start7, num7, around7), (end128, start128, num128, around128), (end1k, _s, num1k, _a) = out["rails"]
    assert start7 == start128 and around7 and around128, out["rails"]       # from the octagon, above and below
    assert end128 < end7 and end1k > end128 and end7 < num7 and end128 < num128 and end128 >= 0, out["rails"]
    # left less right, above less below (the "k" of "1k" stands above the figures): an eighth of a pixel at most
    assert all(abs(across) <= .13 for across, _up in out["centred"]), out["centred"]
    assert all(abs(up) <= .13 for _across, up in out["centred"][:2]), out["centred"]
    margin, width, end_margin, gap = out["margin"]
    assert gap == 8 and margin >= width + end_margin + gap - 1, out["margin"]
    assert 3.5 <= out["rail_start"][0] <= 5, out["rail_start"]           # four pixels from the rim (1.1.34)
    seven, onek, cell = out["cells"]
    assert seven == cell and onek == 2 * cell
    # Translate right after the bookmark button, both after the bar
    assert out["order"] == 1 and out["beside"][2] <= out["beside"][0] < out["beside"][1], out["beside"]
    assert out["enabled"] is True
    visible, found, target, go, go_on, always, settings, model, engine = out["panel"]
    assert visible and found == "This page is in Deutsch" and target == "it" and go == "Translate into Italiano"
    assert not go_on and always and settings
    assert model == "This language is not available yet"
    assert engine == "Engine off · starts when needed"
    assert out["unchanged"] == [site + "/article", 0]


ALWAYS = JS + r'''
def steps(ike, qapp, out):
    import sys
    from pathlib import Path

    from ike import features, translatehw, translatepanel
    from ike.localtranslate import TranslationManager
    from ike.translate import set_preference

    model = {"id": "de-it/tiny@1", "source": "de", "target": "it", "tier": "fast"}
    translatehw.load_catalog = lambda: {"models": [model], "runtime": {}}
    translatepanel.has_local_translation = lambda *_: True
    root = Path(features.__file__).resolve().parents[1]
    worker = """
import sys
sys.path.insert(0, sys.argv[1])
from ike.translateworker import FakeBackend, main
sys.argv.pop()
class Backend(FakeBackend):
    def translate(self, model, segments, beam):
        return [{"k": segment["k"], "runs": [run.upper() for run in segment["runs"]]} for segment in segments]
main(lambda _: Backend())
"""
    command = (sys.executable, "-I", "-c", worker, str(root))
    TranslationManager.for_application(model_paths={model["id"]: root}, worker_command=command)

    def text(view, path):
        yield from load(view, "__SITE__/" + path)
        yield 900
        return (yield from js(view, "document.getElementById('t').textContent"))

    win = ike.windows[0]
    view = win.current_view()
    out["normal"] = yield from text(view, "article")
    out["normal_url"] = view.url().toString()
    out["restored"] = win.show_original()
    out["restored_text"] = yield from text(view, "after-restore")
    priv = ike.new_window(private=True)
    yield 600
    pv = priv.current_view()
    out["private"] = yield from text(pv, "article")
    out["private_url"] = pv.url().toString()
    out["private_has_script"] = bool(pv.page().scripts().find("ike-local-translation"))

    # Always translate by language also works, while an exclusion takes precedence.
    ike.config["translate_sites"] = []
    set_preference(ike.config, "translate_always_languages", "de", True)
    new = win.add_tab()
    out["by_language"] = yield from text(new, "by-language")
    set_preference(ike.config, "translate_never_languages", "de", True)
    excluded = win.add_tab()
    out["excluded"] = yield from text(excluded, "excluded")
    out["excluded_has_script"] = bool(excluded.page().scripts().find("ike-local-translation"))
'''


def test_a_site_always_translated_but_not_in_a_private_window(run_ike, site):
    out = run_ike(ALWAYS.replace("__SITE__", site), settings={
        "translate_confirmed": True, "translate_url": site + "/retired?u={url}&l={lang}",
        "translate_service": "custom", "translate_target": "it", "translate_sites": ["127.0.0.1"]}, timeout=120)
    assert "error" not in out, out.get("error")
    original = "Guten Morgen, liebe Freunde."
    assert out["normal"] != original and out["by_language"] != original
    assert out["restored"] and out["restored_text"] == original
    assert out["private"] == out["excluded"] == original
    assert out["normal_url"] == out["private_url"] == site + "/article"
    assert not out["private_has_script"] and not out["excluded_has_script"]
