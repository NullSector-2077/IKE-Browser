"""The Reader mode button's own menu (the owner): reader mode on or off and its look, every choice a
switch (as the new tab page's menus: no round marks); a choice on a page being read changes it at once
and is remembered. The new tab page's menus: every choice a switch too, no exclusive group."""

ARTICLE = ("<!doctype html><html><head><title>Story</title></head><body><nav>menu</nav><article><h1>Story</h1>"
           + "".join("<p>%s</p>" % ("A sentence of the article that goes on for a while. " * 6)
                     for _ in range(12)) + "</article></body></html>")

STEPS = r'''
def steps(ike, qapp, out):
    import os
    from PyQt6.QtCore import QUrl
    path = os.path.join(os.environ["HOME"], "story.html")
    open(path, "w").write(ARTICLE)
    win = ike.windows[0]
    win.resize(1200, 800)
    win.show()
    v = win.current_view()
    v.load(QUrl.fromLocalFile(path))
    yield 1500

    def items(m):
        return [[a.text(), a.isCheckable(), a.isChecked(), a.actionGroup() is not None] for a in m.actions()
                if not a.isSeparator()]
    def find(m, text):
        return [a for a in m.actions() if a.text() == text][0]
    def page(code, key):
        res = {}
        v.page().runJavaScript(code, 0, lambda r: res.__setitem__("r", r))
        return res

    win.act_tb_reader.trigger()                 # the button: its menu, not reader mode at once
    yield 400
    m = win._reader_menu
    out["visible"] = m.isVisible()
    out["first"] = items(m)
    out["reader_before"] = bool(getattr(v, "reader", False))
    find(m, "Show only the text of the article").trigger()
    m.close()
    yield 1200
    out["reader_after"] = bool(getattr(v, "reader", False))
    m = win.show_reader_menu()
    yield 300
    out["on_now"] = find(m, "Show only the text of the article").isChecked()
    find(m, "Sepia").trigger()
    m.close()
    yield 600
    r = page("document.documentElement.getAttribute('data-theme')", "theme")
    yield 300
    out["theme"] = [ike.config["reader_theme"], r.get("r")]
    m = win.show_reader_menu()
    yield 300
    find(m, "Zoom in").trigger()
    m.close()
    yield 300
    out["size"] = ike.config["reader_size"]
    # the new tab page's menus: switches only
    from ike import newtabmenu
    ike.config["newtab_weather"] = True
    out["newtab"] = {w: items(newtabmenu.build(win, w)) for w in ("clock", "stats", "tiles", "photo", "logo", "greet")}
    # the logo's menu: only the circuit, then calm off; the greeting's: a new line once a day
    m = newtabmenu.build(win, "logo")
    find(m, "Only the circuit").trigger()
    find(newtabmenu.build(win, "logo"), "Calm after a while").trigger()
    find(newtabmenu.build(win, "greet"), "Once a day").trigger()
    out["chosen"] = [ike.config["newtab_logo_fx"], ike.config["newtab_logo_calm"], ike.config["newtab_greeting_every"]]
    html = ike.shields.newtab_html()
    out["page"] = ['data-logo="circuits"' in html, 'data-calm="0"' in html, '"hold": 1440' in html]
'''


def test_the_reader_buttons_menu(run_ike):
    out = run_ike("ARTICLE = %r\n" % ARTICLE + STEPS, settings={"reader_theme": "auto", "reader_size": 19},
                  timeout=120)
    assert out["visible"] is True and out["reader_before"] is False, out
    texts = [i[0] for i in out["first"]]
    for t in ("Show only the text of the article", "Automatic", "Light", "Sepia", "Dark", "Narrow column",
              "Medium column", "Wide column", "Serif font", "Sans-serif font", "Zoom out", "Zoom in"):
        assert t in texts, (t, texts)
    switches = [i for i in out["first"] if i[1]]
    assert switches and not any(i[3] for i in switches), out["first"]          # switches, no exclusive group
    assert [i[0] for i in switches if i[2]] == ["Automatic", "Medium column", "Serif font"], out["first"]
    assert out["reader_after"] is True and out["on_now"] is True, out
    assert out["theme"] == ["sepia", "sepia"], out["theme"]                      # at once, and remembered
    assert out["size"] == 20, out["size"]
    logo = [r[0] for r in out["newtab"]["logo"]]
    assert logo[0] == "Animate the logo" and "Calm after a while" in logo, logo
    greet = [r[0] for r in out["newtab"]["greet"]]
    for t in ("Greetings only", "Also friendly messages", "At every new tab", "Every hour", "Once a day",
              "Holidays to remember"):
        assert t in greet, (t, greet)
    assert out["chosen"] == ["circuits", False, 1440], out["chosen"]
    assert out["page"] == [True, True, True], out["page"]
    for which, rows in out["newtab"].items():
        assert not any(r[3] for r in rows), (which, rows)                     # no round marks anywhere
        assert any(r[1] for r in rows), (which, rows)
