"""Interface themes: colours and font of the browser's own windows.

The choice is stored in config["ui_scheme"]:
  "system"        follow the desktop (default: nothing is changed)
  "light"/"dark"  the desktop style in its light or dark variant
  "theme:<key>"   one of the ready-made themes below
  "user:<name>"   a theme saved by the user in config["ui_themes"]

A theme is a dict with five colours and an optional font:
  background, text, accent, toolbar, tabs   ("#rrggbb")
  font_family ("" = system font), font_size (0 = system size, in points)
1.1.48, optional keys for the pictures painted in the bars (themeart.py, which reads
and clamps them): art (a picture painted by code: circuit, neon, carbon, aurora, dots),
glow (0..1, the light under the toolbar), second (a second accent, used sparingly);
a user's theme made from a picture: image (I.K.E.'s own copy, by name), image_bars,
image_mode (span | tile), image_pos (0..1), veil and veil_alpha (0..0.9).
Web pages are not affected (page dark mode is a separate setting).
"""

from PyQt6.QtGui import QColor, QFont, QGuiApplication, QPalette
from PyQt6.QtWidgets import QApplication

from .i18n import T

COLOURS = ("background", "text", "accent", "toolbar", "tabs")
# a sixth colour a theme may give: the lines of the one-colour icons (the text's when it gives none)
LINES = "lines"

# names are translated when shown (see names())
BUILTIN = {
    # 1.1.48 (the owner): "I.K.E." became I.K.E. Cyber under the same key; Neon city is new;
    # Carbon, Aurora and Porcelain took the places of Night, Forest and Paper (config.py moves
    # whoever had one of those to its successor)
    "ike": {"name": "I.K.E. Cyber", "background": "#0b1626", "text": "#e6f4ff", "accent": "#2fd3ff",
            "toolbar": "#0a1a2c", "tabs": "#06101c", "second": "#ffc83d", "art": "circuit", "glow": 1.0,
            "popups": "cut"},
    "neon": {"name": "Neon city", "background": "#140a24", "text": "#f4eaff", "accent": "#ff3fd8",
             "toolbar": "#160929", "tabs": "#120720", "second": "#22e4ff", "art": "neon", "glow": 1.0},
    "carbon": {"name": "Carbon", "background": "#141414", "text": "#ececec", "accent": "#ffb020",
               "toolbar": "#171717", "tabs": "#101010", "art": "carbon", "glow": 0.45},
    "aurora": {"name": "Aurora", "background": "#0e1528", "text": "#eef4ff", "accent": "#6ee7c8",
               "toolbar": "#111a30", "tabs": "#0c1324", "second": "#a78bfa", "art": "aurora"},
    "porcelain": {"name": "Porcelain", "background": "#f4f6f9", "text": "#1d2532", "accent": "#1a6fae",
                  "toolbar": "#ffffff", "tabs": "#e8ecf1", "art": "dots"},
    # Cyber QML's look (the owner, 2026-12-19: "grigio scuro non blu, le linee azzurro cyber")
    "graphite": {"name": "Cyber graphite", "background": "#1c1d20", "text": "#e4e6ea", "accent": "#2ad4ff",
                 "toolbar": "#222428", "tabs": "#17181b", "lines": "#58dcff", "art": "carbon", "glow": 0.6,
                 "popups": "cut"},
    "contrast": {"name": "High contrast", "background": "#000000", "text": "#ffffff",
                 "accent": "#ffd400", "toolbar": "#000000", "tabs": "#000000"},
}

_original = {}          # the desktop's palette and font, kept while a theme is in use


def names():
    """[(key, label)] of the ready-made themes."""
    return [(k, T(v["name"])) for k, v in BUILTIN.items()]


def current(config):
    """The theme dict in use, or None (system / light / dark)."""
    choice = config["ui_scheme"] or "system"
    if choice.startswith("theme:"):
        return BUILTIN.get(choice[6:])
    if choice.startswith("user:"):
        theme = (config["ui_themes"] or {}).get(choice[5:])
        return theme if valid(theme) else None
    return None


def cut_popups(theme):
    """The outline's colour of a Cyber theme's menus and popups, corners cut (polish.cut_polygon): its
    colour of lines, or its accent; None for every other theme and "Follow the system"."""
    if not isinstance(theme, dict) or theme.get("popups") != "cut":
        return None
    return lines(theme) or theme["accent"]


def lines(theme):
    """The colour of the icons' lines in theme (None: the text's, as the palette gives it)."""
    colour = str((theme or {}).get(LINES) or "")
    return colour if QColor.isValidColorName(colour) and colour.lower() != str(theme["text"]).lower() else None


def valid(theme):
    return isinstance(theme, dict) and all(QColor.isValidColorName(str(theme.get(k, "")))
                                           for k in COLOURS)


def is_dark(theme):
    return QColor(theme["background"]).lightnessF() < 0.5


def mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(round(a.red() + (b.red() - a.red()) * t),
                  round(a.green() + (b.green() - a.green()) * t),
                  round(a.blue() + (b.blue() - a.blue()) * t))


def _on(colour):
    """Black or white, whichever reads better on colour."""
    c = QColor(colour)
    light = (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) / 255
    return QColor("#000000") if light > 0.55 else QColor("#ffffff")


def palette(theme, window=None, list_base=False):
    """A complete QPalette from the five colours of a theme.

    window: paint the Window/Button roles with this colour instead of the
    background (used for the toolbars and the tabs); list_base: the same colour
    for the Base role too (the vertical tab list)."""
    bg = QColor(window or theme["background"])
    text = QColor(theme["text"])
    accent = QColor(theme["accent"])
    dark = QColor(theme["background"]).lightnessF() < 0.5
    # text fields: a little lighter than the window on dark themes, near white on light ones
    base = mix(theme["background"], theme["text"], 0.09) if dark \
        else mix(theme["background"], "#ffffff", 0.6)
    if list_base:
        base = bg
    button = mix(bg, text, 0.08)
    pal = QPalette()
    R, G = QPalette.ColorRole, QPalette.ColorGroup
    for group in (G.Active, G.Inactive, G.Disabled):
        dim = group == G.Disabled
        fg = mix(text, bg, 0.5) if dim else text
        roles = {
            R.Window: bg, R.WindowText: fg, R.Base: base, R.AlternateBase: mix(base, text, 0.04),
            R.Text: fg, R.Button: button, R.ButtonText: fg, R.BrightText: _on(accent),
            R.Highlight: mix(accent, bg, 0.5) if dim else accent, R.HighlightedText: _on(accent),
            R.ToolTipBase: base, R.ToolTipText: text, R.PlaceholderText: mix(text, bg, 0.45),
            R.Link: accent, R.LinkVisited: mix(accent, text, 0.35),
            R.Light: mix(button, "#ffffff", 0.3), R.Midlight: mix(button, "#ffffff", 0.15),
            R.Mid: mix(button, text, 0.25), R.Dark: mix(button, "#000000", 0.35),
            R.Shadow: QColor("#000000"),
        }
        try:
            roles[R.Accent] = accent
        except AttributeError:            # Qt older than 6.6
            pass
        for role, colour in roles.items():
            pal.setColor(group, role, colour)
    return pal


def font(theme):
    f = QFont(_original.get("font") or QApplication.font())
    if theme.get("font_family"):
        f.setFamily(theme["font_family"])
    if int(theme.get("font_size") or 0) > 0:
        f.setPointSize(int(theme["font_size"]))
    return f


def apply(config, preview=None):
    """Apply the interface theme of config (or the preview theme) to the whole
    application. With "Follow the system" nothing is touched unless a theme
    was in use before, in which case the desktop's palette and font return."""
    from . import icons
    app = QApplication.instance()
    theme = preview if preview is not None else current(config)
    if preview is None:
        from . import effects
        for w in app.topLevelWidgets():          # the bars of each window: the new look comes in softly
            if hasattr(w, "apply_theme") and w.isVisible():
                effects.cross_fade([w.menuBar(), getattr(w, "nav", None), getattr(w, "htab_row", None),
                                    getattr(w, "vtab_panel", None), getattr(w, "bookbar", None)], config)
    if theme is not None:
        if not _original:
            _original["palette"] = QPalette(app.palette())
            _original["font"] = QFont(app.font())
        _scheme(dark=is_dark(theme))
        app.setPalette(palette(theme))
        app.setFont(font(theme))
    else:
        if _original:
            app.setPalette(_original.pop("palette"))
            app.setFont(_original.pop("font"))
        icons.apply_scheme(config)
    icons.set_lines(lines(theme))
    from . import uistyle
    uistyle.cut_menus(cut_popups(theme))
    for w in app.topLevelWidgets():
        if hasattr(w, "apply_theme"):
            w.apply_theme(theme)


def _scheme(dark):
    try:
        from PyQt6.QtCore import Qt
        QGuiApplication.styleHints().setColorScheme(
            Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
    except AttributeError:               # Qt older than 6.8
        pass


def colour_scheme(config):
    """"light" / "dark" / "system" for icons.apply_scheme."""
    theme = current(config)
    if theme is not None:
        return "dark" if is_dark(theme) else "light"
    choice = config["ui_scheme"]
    return choice if choice in ("light", "dark") else "system"


def style_window(win, theme):
    """Toolbars and tabs of a browser window in the theme's colours, and the theme's
    pictures in its bars (themeart.py)."""
    from . import themeart
    bars = [win.nav, win.menuBar(), getattr(win, "bookbar", None), getattr(win, "custom_bar", None)]
    tabs = [getattr(win, n, None) for n in ("htab_row", "tabbar", "vtab_panel", "vtabs")]
    for widgets, key in ((bars, "toolbar"), (tabs, "tabs")):
        for w in widgets:
            if w is None:
                continue
            if theme is None:
                w.setPalette(QPalette())          # back to the inherited colours
                if w is not win.vtab_panel:
                    w.setAutoFillBackground(False)
            else:
                w.setPalette(palette(theme, window=theme[key], list_base=w is win.vtabs))
                # the tab bar shows its row's ground, and with it the row's picture (1.1.48)
                w.setAutoFillBackground(w is not getattr(win, "tabbar", None))
    themeart.attach(win, theme)
