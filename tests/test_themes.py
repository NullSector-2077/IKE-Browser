"""Interface themes: apply, save, restart, delete, back to the system look."""


def test_builtin_themes_and_back_to_system(run_ike):
    out = run_ike("""
        from PyQt6.QtGui import QPalette

        def steps(ike, qapp, out):
            yield 600
            from ike import themes
            win = ike.windows[0]
            role = QPalette.ColorRole.Window
            out["system_window"] = qapp.palette().color(role).name()
            out["system_font"] = qapp.font().toString()
            out["applied"] = {}
            for key, _label in themes.names():
                ike.config["ui_scheme"] = "theme:" + key
                themes.apply(ike.config)
                yield 50
                out["applied"][key] = [qapp.palette().color(role).name(),
                                       win.nav.palette().color(role).name(),
                                       win.nav.autoFillBackground()]
            ike.config["ui_scheme"] = "system"
            themes.apply(ike.config)
            yield 50
            out["back_window"] = qapp.palette().color(role).name()
            out["back_font"] = qapp.font().toString()
            out["back_nav_fill"] = win.nav.autoFillBackground()
            out["builtin"] = {k: [v["background"], v["toolbar"]] for k, v in themes.BUILTIN.items()}
    """)
    for key, (window, toolbar, fill) in out["applied"].items():
        assert window == out["builtin"][key][0], key
        assert toolbar == out["builtin"][key][1], key
        assert fill, key
    assert out["back_window"] == out["system_window"]
    assert out["back_font"] == out["system_font"]
    assert out["back_nav_fill"] is False


def test_system_theme_touches_nothing(run_ike):
    out = run_ike("""
        from PyQt6.QtGui import QPalette

        def steps(ike, qapp, out):
            yield 600
            from ike import themes
            out["original"] = dict(themes._original)
            out["nav_fill"] = ike.windows[0].nav.autoFillBackground()
    """)
    assert out["original"] == {}
    assert out["nav_fill"] is False


def test_user_theme_saved_restored_and_deleted(run_ike):
    theme = {"background": "#202830", "text": "#f0f0f0", "accent": "#ff8800",
             "toolbar": "#101820", "tabs": "#303840", "font_family": "", "font_size": 13}
    first = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            from ike import themes
            ike.config["ui_themes"] = {"Mine": %r}
            ike.config["ui_scheme"] = "user:Mine"
            ike.config.save()
            themes.apply(ike.config)
            yield 50
            out["font_size"] = qapp.font().pointSize()
    """ % theme)
    assert first["font_size"] == 13
    # same profile, new start: the saved theme is applied at start-up
    second = run_ike("""
        from PyQt6.QtGui import QPalette

        def steps(ike, qapp, out):
            yield 600
            from ike import themes
            out["window"] = qapp.palette().color(QPalette.ColorRole.Window).name()
            out["font_size"] = qapp.font().pointSize()
            # delete it, as the settings page does
            ike.config["ui_themes"] = {}
            ike.config["ui_scheme"] = "system"
            ike.config.save()
            themes.apply(ike.config)
            yield 50
            out["after_delete"] = themes.current(ike.config)
            out["original_kept"] = bool(themes._original)
    """, keep_profile=True)
    assert second["window"] == "#202830"
    assert second["font_size"] == 13
    assert second["after_delete"] is None
    assert second["original_kept"] is False


def test_a_theme_s_colour_of_lines_paints_the_icons(run_ike):
    """Cyber graphite (dark grey, the lines in cyber azure): a theme may give the one-colour icons their
    own colour of lines, a user's theme too (the editor's "Icon lines"). Until one is chosen the editor keeps
    none and shows the text's; choosing the text's own colour again keeps none; a disabled icon stays dimmed.
    Only a set shipped with I.K.E. takes the lines: with the desktop's icons every icon keeps the text's colour,
    none half azure, half white (the owner, 2026-12-21)."""
    out = run_ike("""
        def steps(ike, qapp, out):
            yield 600
            from PyQt6.QtCore import QSize
            from PyQt6.QtGui import QColor, QIcon
            from PyQt6.QtWidgets import QColorDialog, QInputDialog
            from ike import dialogs, icons, themes
            def drawn(mode=QIcon.Mode.Normal):
                img = icons.bundled("go-home", "cyber").pixmap(QSize(24, 24), mode).toImage()
                return sorted({img.pixelColor(x, y).name() for x in range(24) for y in range(24)
                               if img.pixelColor(x, y).alpha() == 255})
            graphite = themes.BUILTIN["graphite"]
            out["graphite"] = graphite["lines"], graphite["text"]
            ike.config["ui_scheme"] = "theme:graphite"
            themes.apply(ike.config)
            yield 50
            out["graphite_drawn"] = drawn(), drawn(QIcon.Mode.Disabled)
            plain = {k: graphite[k] for k in themes.COLOURS}
            ike.config["ui_themes"] = {"Mine": plain}
            ike.config["ui_scheme"] = "user:Mine"
            themes.apply(ike.config)
            yield 50
            out["mine_drawn"] = drawn()
            ed = dialogs.ThemeEditor(ike, "user:Mine", ike.windows[0])
            out["opened"] = "lines" in ed.theme, ed.swatches["lines"].text()
            picked = []
            QColorDialog.getColor = staticmethod(lambda start, *_a: (picked.append(start.name()), QColor(colour))[1])
            colour = "#58dcff"
            ed._pick("lines")
            out["picked"] = ed.theme.get("lines"), drawn()
            colour = graphite["text"]
            ed._pick("lines")
            out["back_to_text"] = "lines" in ed.theme, drawn()
            colour = "#58dcff"
            ed._pick("lines")
            QInputDialog.getText = staticmethod(lambda *_a, **_k: ("Mine", True))
            ed._save()
            out["saved"] = ike.config["ui_themes"]["Mine"].get("lines")
            out["start_colours"] = picked
            out["round_trip"] = dialogs.ThemeEditor(ike, "user:Mine").theme.get("lines")
            out["checks"] = [themes.lines(t) for t in ({**plain, "lines": plain["text"].upper()},
                                                       {**plain, "lines": "not a colour"}, {**plain, "lines": 5})]
            ike.config["ui_scheme"] = "theme:graphite"
            ike.config["icon_theme"] = "system"
            icons.setup(ike.config)
            themes.apply(ike.config)
            yield 50
            out["system_drawn"] = drawn()
    """, settings={"icon_theme": "set:cyber"})
    lines, text = out["graphite"]
    assert out["graphite_drawn"][0] == [lines] and lines not in out["graphite_drawn"][1]
    assert out["mine_drawn"] == [text]
    assert out["opened"] == [False, text]
    assert out["picked"] == [lines, [lines]]
    assert out["back_to_text"] == [False, [text]]
    assert out["saved"] == lines and out["round_trip"] == lines
    assert out["start_colours"] == [text, lines, text]
    assert out["checks"] == [None, None, None]
    assert out["system_drawn"] == [text]
