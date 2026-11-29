"""The address bar of 1.1.33 (the owner, 2026-11-28): the octagon never moves
as its number grows (the number before it, in three cells of the same width),
no clear button, and Translate out of the bar, fixed after the bookmark button,
with its panel (translatepanel.py; the addresses: translate.py)."""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from test_security import JS

from ike import translate

ARTICLE = ('<!doctype html><html lang="de"><title>Artikel</title><body><p id="t">Guten Morgen, '
           'liebe Freunde.</p></body></html>')


# --- the addresses (no browser) -----------------------------------------------
def test_page_addresses_of_each_service():
    page = "https://www.example.org/a?b=1"
    assert translate.page_url({}, page, "it") == (
        "https://translate.google.com/translate?sl=auto&tl=it&u=https%3A%2F%2Fwww.example.org%2Fa%3Fb%3D1")
    assert translate.page_url({"translate_service": "google"}, page, "zh_TW", "de").startswith(
        "https://translate.google.com/translate?sl=de&tl=zh-TW&u=")
    assert translate.page_url({"translate_service": "yandex"}, page, "it") == (
        "https://translate.yandex.com/translate?url=https%3A%2F%2Fwww.example.org%2Fa%3Fb%3D1&lang=it")
    assert translate.page_url({"translate_service": "yandex"}, page, "it", "en").endswith("&lang=en-it")
    # an address of one's own written before 1.1.33 stays the service ("custom")
    own = {"translate_url": "https://tr.example/?u={url}&l={lang}"}
    assert translate.service(own) == "custom"
    assert translate.page_url(own, page, "pt_BR") == "https://tr.example/?u=https%3A%2F%2Fwww.example.org%2Fa%3Fb%3D1&l=pt"
    assert translate.service({}) == "google" and translate.service({"translate_service": "nonsense"}) == "google"
    # only web pages
    assert translate.page_url({}, "file:///home/x.html", "it") is None
    assert translate.page_url({}, "ike:settings", "it") is None


def test_text_addresses():
    assert translate.text_url("lingva", "Hello  world", "de") == "https://lingva.ml/auto/de/Hello%20world"
    assert translate.text_url("google", "a&b", "it") == (
        "https://translate.google.com/?sl=auto&tl=it&text=a%26b&op=translate")
    # DeepL reads its fragment: a "/" is escaped
    assert translate.text_url("deepl", "and/or", "it") == "https://www.deepl.com/translator#auto/it/and%5C%2For"
    assert translate.text_url("deepl", "   ", "it") is None and translate.text_url("other", "x", "it") is None
    long = translate.text_url("lingva", "x" * 10000, "it")
    assert long.endswith("x" * translate.TEXT_MAX) and "x" * (translate.TEXT_MAX + 1) not in long


def test_the_original_of_a_translation():
    o = translate.original
    assert o("https://www-example-org.translate.goog/a/b?x=1&_x_tr_sl=auto&_x_tr_tl=it") == "https://www.example.org/a/b?x=1"
    assert o("https://my--site-example.translate.goog/?_x_tr_tl=it") == "https://my-site.example/"
    assert o("https://translate.google.com/translate?sl=auto&tl=it&u=https%3A%2F%2Fa.example%2F") == "https://a.example/"
    assert o("https://translated.turbopages.org/proxy_u/it.en.5591/https/www.example.org/doc/") == (
        "https://www.example.org/doc/")
    assert o("https://translate.yandex.com/translate?url=https%3A%2F%2Fa.example%2Fp&lang=it") == "https://a.example/p"
    for not_one in ("https://www.example.org/", "https://translate.goog/", "javascript:alert(1)",
                    "https://translate.google.com/translate?u=javascript%3Aalert(1)"):
        assert o(not_one) is None, not_one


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
            data = (ARTICLE if not self.path.startswith("/translated") else
                    "<!doctype html><title>translated</title><p>übersetzt</p>").encode()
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
                      round(lines[0][0].y(), 1) < b.height() / 2 < round(lines[1][0].y(), 1)])
    out["rails"] = rails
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
                    panel.go.isEnabled(), panel.original.isVisible(), panel.always.isEnabled(),
                    [k for k, c in panel.cards.items() if c.radio.isChecked()], panel.settings.isVisible()]
    # the service chosen with a click on its card is kept
    QTest.mouseClick(panel.cards["yandex"], Qt.MouseButton.LeftButton)
    yield 100
    out["service"] = ike.config["translate_service"]
    QTest.mouseClick(panel.cards["custom"], Qt.MouseButton.LeftButton)
    yield 100
    out["custom"] = [ike.config["translate_service"], panel.settings.isVisible()]
    # the selected text: a new tab of the text service, after this one
    opened = []
    win.add_tab = lambda url, **kw: opened.append([bytes(url.toEncoded()).decode(), kw.get("after") is view])
    yield from js(view, "var r = document.createRange(); r.selectNodeContents(document.getElementById('t'));"
                        "getSelection().removeAllRanges(); getSelection().addRange(r); 1")
    QTest.mouseClick(panel.text_buttons["lingva"], Qt.MouseButton.LeftButton)
    yield 600
    yield from js(view, "getSelection().removeAllRanges(); 1")
    win.translate_text("deepl")
    yield 600
    out["opened"] = opened
    # the page through the service (here the address of one's own)
    win.show_translate_panel()
    yield 400
    QTest.mouseClick(panel.go, Qt.MouseButton.LeftButton)
    yield 1500
    out["translated"] = view.url().toString()
'''


def test_the_octagon_stays_and_translate_is_fixed_beside_the_star(run_ike, site):
    out = run_ike(BAR.replace("__SITE__", site), settings={
        "translate_confirmed": True, "translate_url": site + "/translated?u={url}&l={lang}",
        "language": "it"}, timeout=120)
    assert "error" not in out, out.get("error")
    assert out["clear_button"] is False
    # the button keeps its width; the octagon and Qt's icons before it keep their place
    widths, octagons, zooms, shown = zip(*out["places"])
    assert len(set(widths)) == 1 and len(set(octagons)) == 1 and len(set(zooms)) == 1, out["places"]
    assert list(shown) == ["", "7", "42", "128", "999", "1k", "99k"], shown
    assert out["octagon_end"][0] == out["octagon_end"][1]
    (end7, start7, num7, around7), (end128, start128, num128, around128), (end1k, _s, num1k, _a) = out["rails"]
    assert start7 == start128 and around7 and around128, out["rails"]       # from the octagon, above and below
    assert end128 < end7 and end1k > end128 and end7 < num7 and end128 < num128 and end128 >= 0, out["rails"]
    margin, width, end_margin, gap = out["margin"]
    assert gap == 8 and margin >= width + end_margin + gap - 1, out["margin"]
    assert 2.5 <= out["rail_start"][0] <= 4, out["rail_start"]           # three pixels from the rim (1.1.34)
    seven, onek, cell = out["cells"]
    assert seven == cell and onek == 2 * cell
    # Translate right after the bookmark button, both after the bar
    assert out["order"] == 1 and out["beside"][2] <= out["beside"][0] < out["beside"][1], out["beside"]
    assert out["enabled"] is True
    visible, found, target, go, go_on, original, always, chosen, settings = out["panel"]
    assert visible and found.endswith("Deutsch") and target == "it" and go.endswith("Italiano"), out["panel"]
    assert go_on and not original and always and chosen == ["custom"] and settings
    assert out["service"] == "yandex" and out["custom"] == ["custom", True]
    assert out["opened"] == [["https://lingva.ml/auto/it/Guten%20Morgen%2C%20liebe%20Freunde.", True]], out["opened"]
    assert out["translated"] == site + "/translated?u=" + translate.quote(site + "/article", safe="") + "&l=it"


ALWAYS = JS + r'''
def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()
    yield from load(view, "__SITE__/article")
    yield 1500
    out["normal"] = view.url().toString()
    priv = ike.new_window(private=True)
    yield 800
    pv = priv.current_view()
    yield from load(pv, "__SITE__/article")
    yield 1500
    out["private"] = pv.url().toString()
'''


def test_a_site_always_translated_but_not_in_a_private_window(run_ike, site):
    out = run_ike(ALWAYS.replace("__SITE__", site), settings={
        "translate_confirmed": True, "translate_url": site + "/translated?u={url}&l={lang}",
        "translate_sites": ["127.0.0.1"]}, timeout=120)
    assert "error" not in out, out.get("error")
    assert out["normal"].startswith(site + "/translated?u="), out
    assert out["private"] == site + "/article", out
