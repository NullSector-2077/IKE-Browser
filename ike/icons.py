"""Icons: the chosen icon theme first, I.K.E.'s own glyphs when it has none.

Three kinds of choice (setting "icon_theme"):
  system          the desktop's icon theme (on Plasma nothing changes);
  theme:<name>    another icon theme installed on this computer;
  set:<name>      one of the sets shipped with I.K.E. (resources/icons/sets),
                  drawn in the text colour of the palette.
"""

from PyQt6.QtCore import QByteArray, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QIcon, QIconEngine, QPainter, QPalette, QPixmap

from .config import RES_DIR


class PaintedEngine(QIconEngine):
    """An icon drawn by its own paint(): its picture is that drawing on a clear ground, at
    whatever size is asked. The base of the toolbar's moving icons (the download ring, an
    icon turning into another, the dot of something unseen)."""

    def pixmap(self, size, mode, state):
        pm = QPixmap(size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        self.paint(p, QRect(0, 0, size.width(), size.height()), mode, state)
        p.end()
        return pm

    def actualSize(self, size, mode, state):
        return QSize(size)


_DIR = RES_DIR / "icons" / "fallback"
_SETS_DIR = RES_DIR / "icons" / "sets"
SETS = (("ike", "I.K.E."), ("cyber", "I.K.E. Cyber Icons"), ("lucide", "Lucide"), ("phosphor", "Phosphor"),
        ("phosphor-bold", "Phosphor Bold"),
        ("breeze", "Breeze (KDE)"))       # 1.1.24: KDE's own, built by tools/build-breeze-icons.py
# "cyber" (Cyber QML's set, I.K.E.'s own drawing, docs/cyber-qml/ICONS.md): 45-degree cuts and the octagon,
# one stroke, the interface's colours; for the classic interface and Cyber QML alike
_cache = {}
_system_theme = None
_set = None                 # name of the shipped set in use, if any


def installed_themes():
    """[(folder, shown name)] of the icon themes found on this computer."""
    from pathlib import Path
    found = {}
    for base in QIcon.themeSearchPaths():
        if base.startswith(":"):
            continue
        try:
            folders = sorted(Path(base).iterdir())
        except OSError:
            continue
        for d in folders:
            index = d / "index.theme"
            if d.name in found or d.name in ("hicolor", "default", "locolor") or not index.is_file():
                continue
            try:
                text = index.read_text("utf-8", "replace")[:20000]
            except OSError:
                continue
            if "Directories=" not in text or "\nHidden=true" in text:
                continue             # a cursor theme, or one not meant to be chosen
            name = d.name
            for line in text.splitlines():
                if line.startswith("Name="):
                    name = line[5:].strip() or d.name
                    break
            found[d.name] = name
    return sorted(found.items(), key=lambda kv: kv[1].lower())


def setup(config):
    """Apply the icon choice. Call once the application object exists."""
    global _system_theme, _set
    if _system_theme is None:
        _system_theme = QIcon.themeName()
    choice = str(config["icon_theme"] or "system")
    _set = None
    theme = _system_theme
    if choice.startswith("set:") and choice[4:] in dict(SETS):
        _set = choice[4:]
    elif choice.startswith("theme:") and choice[6:] in dict(installed_themes()):
        theme = choice[6:]
    if QIcon.themeName() != theme:
        QIcon.setThemeName(theme)
    _cache.clear()


def apply_scheme(config, first=False):
    """Light or dark interface, or whatever the system says (a colour theme
    counts as light or dark according to its background, see themes).

    first: at the start, when I.K.E. has asked Qt for nothing yet. Following
    the system is then what Qt already does: asking for it again made Qt read
    the desktop's theme and style every widget a second time (9 ms of every
    start, 1.1.44)."""
    from .themes import colour_scheme
    wanted = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}.get(
        colour_scheme(config), Qt.ColorScheme.Unknown)
    try:
        hints = QGuiApplication.styleHints()
        if wanted == Qt.ColorScheme.Unknown:
            if not first:
                hints.setColorScheme(wanted)
        elif hints.colorScheme() != wanted:
            hints.setColorScheme(wanted)
    except AttributeError:               # Qt older than 6.8
        pass
    _cache.clear()


def _file(name, set_name):
    if set_name and set_name != "ike":
        path = _SETS_DIR / set_name / (name + ".svg")
        if path.is_file():
            return path
    return _DIR / (name + ".svg")


_lines = None       # the theme's colour of the icons' lines (themes.lines), None: the palette's


def set_lines(colour):
    """The one-colour icons draw their lines in colour from now on (None: in the palette's text colour)."""
    global _lines
    _lines = QColor(colour) if colour else None


def lines_colour():
    """The theme's colour of the icons' lines, None when they are drawn in the text colour."""
    return QColor(_lines) if _lines is not None else None


def _line_colour(mode):
    """The colour a one-colour icon is painted in, in mode."""
    # Normal only: Active is also a menu's highlighted row, over the accent, which a cyan line would melt into.
    # Only a set shipped with I.K.E.: the desktop's icon theme draws its own icons in the text colour, and
    # its few one-colour ones in the theme's lines made a toolbar half azure, half white (the owner, 2026-12-21)
    if _lines is not None and _set is not None and mode == QIcon.Mode.Normal:
        return QColor(_lines)
    group, role = _GlyphEngine.ROLES.get(mode, _GlyphEngine.ROLES[QIcon.Mode.Normal])
    return QGuiApplication.palette().color(group, role)


class _GlyphEngine(QIconEngine):
    """A shipped glyph drawn in the palette's colours at the moment it is
    painted, so it follows a change of interface colours without a restart."""

    ROLES = {
        QIcon.Mode.Normal: (QPalette.ColorGroup.Active, QPalette.ColorRole.ButtonText),
        QIcon.Mode.Active: (QPalette.ColorGroup.Active, QPalette.ColorRole.ButtonText),
        QIcon.Mode.Disabled: (QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText),
        QIcon.Mode.Selected: (QPalette.ColorGroup.Active, QPalette.ColorRole.HighlightedText),
    }

    def __init__(self, text):
        super().__init__()
        self.text = text
        self.pixmaps = {}

    def clone(self):
        return _GlyphEngine(self.text)

    def pixmap(self, size, mode, state):
        from PyQt6.QtSvg import QSvgRenderer
        colour = _line_colour(mode).name()
        key = (size.width(), size.height(), mode, colour)
        pm = self.pixmaps.get(key)
        if pm is None:
            if len(self.pixmaps) > 64:
                self.pixmaps.clear()
            pm = QPixmap(size)
            pm.fill(Qt.GlobalColor.transparent)
            renderer = QSvgRenderer(QByteArray(self.text.replace("currentColor", colour).encode()))
            if renderer.isValid():
                p = QPainter(pm)
                if mode == QIcon.Mode.Disabled:
                    p.setOpacity(0.45)
                renderer.render(p, QRectF(0, 0, size.width(), size.height()))
                p.end()
            self.pixmaps[key] = pm
        return pm

    def paint(self, painter, rect, mode, state):
        ratio = painter.device().devicePixelRatioF() if painter.device() else 1.0
        pm = self.pixmap(QSize(round(rect.width() * ratio), round(rect.height() * ratio)), mode, state)
        painter.drawPixmap(rect, pm)

    def availableSizes(self, mode=QIcon.Mode.Normal, state=QIcon.State.Off):
        return [QSize(s, s) for s in (16, 22, 32, 48)]


def bundled(name, set_name=None):
    """A shipped glyph for a theme icon name (null icon if there is none)."""
    key = (name, set_name)
    if key in _cache:
        return _cache[key]
    path = _file(name, set_name)
    try:
        from PyQt6.QtSvg import QSvgRenderer
        text = path.read_text("utf-8")
        valid = QSvgRenderer(QByteArray(text.encode())).isValid()
    except (ImportError, OSError):
        valid = False
    icon = QIcon(_GlyphEngine(text)) if valid else QIcon()
    _cache[key] = icon
    return icon


# where each icon asked for came from: names -> ("set" | "theme" | "own" |
# "shorter" | "qt" | "none", the name used). Following the system, every icon
# must come from the desktop's icon theme (1.1.22, the owner's rule):
# tests/test_icons.py reads this after opening every window and menu, in
# KDE Plasma, GNOME, Xfce, MATE, Cinnamon, LXQt and with Papirus.
seen = {}


class _SymbolicEngine(QIconEngine):
    """A theme's symbolic icon (a name ending in "-symbolic": one colour, made
    to be painted in the text colour, as GTK does) drawn in the palette's
    colours. Qt draws it as it is: Adwaita's dark grey on GNOME's dark
    windows, or MATE's light grey on light ones, could not be seen."""

    def __init__(self, icon):
        super().__init__()
        self.icon = icon
        self.pixmaps = {}

    def clone(self):
        return _SymbolicEngine(self.icon)

    def pixmap(self, size, mode, state):
        colour = _line_colour(mode)
        key = (size.width(), size.height(), mode, state, colour.rgba())
        pm = self.pixmaps.get(key)
        if pm is None:
            if len(self.pixmaps) > 64:
                self.pixmaps.clear()
            # exactly `size` device pixels (1.1.34): QIcon.pixmap(size) alone gives a 2x screen's pixmap
            # of twice the pixels, which was then drawn at its own ratio into a quarter of the icon
            base = self.icon.pixmap(size, 1.0, QIcon.Mode.Normal, state)
            pm = QPixmap(base.size())
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            if mode == QIcon.Mode.Disabled:
                p.setOpacity(0.45)
            p.drawPixmap(0, 0, base)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            p.fillRect(pm.rect(), colour)
            p.end()
            self.pixmaps[key] = pm
        return pm

    def paint(self, painter, rect, mode, state):
        ratio = painter.device().devicePixelRatioF() if painter.device() else 1.0
        pm = self.pixmap(QSize(round(rect.width() * ratio), round(rect.height() * ratio)), mode, state)
        painter.drawPixmap(rect, pm)

    def actualSize(self, size, mode, state):
        return self.icon.actualSize(size, mode, state)

    def availableSizes(self, mode=QIcon.Mode.Normal, state=QIcon.State.Off):
        return self.icon.availableSizes(mode, state)

    def iconName(self):
        return self.icon.name()


def _from_theme(name):
    """The theme's icon for exactly this name (or its variant: -rtl,
    -symbolic), not the shorter name Qt falls back to when the theme lacks it
    (Adwaita's "folder" for "folder-locked"); a null icon otherwise."""
    ic = QIcon.fromTheme(name)
    if ic.isNull():
        return ic
    found = ic.name()
    if found and found != name and not found.startswith(name + "-"):
        return QIcon()
    if name.endswith("-symbolic"):
        return QIcon(_SymbolicEngine(ic))
    return ic


def _plain_svg(path):
    """The text of an SVG file to be put in a page of I.K.E., its colour style
    dropped; "" when it cannot be read or holds anything but a drawing."""
    import re
    try:
        if not path.is_file() or path.stat().st_size > 64 * 1024:
            return ""
        text = path.read_text("utf-8")
    except (OSError, UnicodeDecodeError):
        return ""
    low = text.lower()
    if "<svg" not in low or re.search(r"<script|<foreignobject|\son\w+\s*=|javascript:|<!entity"
                                        r"|xlink:href\s*=\s*[\"'](?!#)|\shref\s*=\s*[\"'](?!#)", low):
        return ""             # only a plain drawing goes into the page
    text = re.sub(r"<\?xml[^>]*\?>", "", text)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.S | re.I)
    return text.strip()


def theme_svg(name, sizes=("22", "24", "symbolic", "32", "16")):
    """The text of the SVG for name that follows the icon choice, to be put in
    a page of I.K.E. (1.1.24, the owner's choice: KDE's Settings icon on the
    new tab page). A set shipped with I.K.E. chosen: its own drawing (Breeze
    (KDE) included). Otherwise the icon theme chosen in the Settings first,
    then KDE's Breeze: the installed theme (breeze, breeze-dark), then the
    Breeze icon shipped with I.K.E. (there even without breeze-icons), then
    the desktop's icon theme in use; so the default choice and Plasma show
    Breeze's. Its colour style is dropped, so the icon takes the page's text
    colour; "" when there is none, or when the file holds anything but a
    drawing."""
    from pathlib import Path
    if _set:                  # a set shipped with I.K.E. was chosen: its own drawing
        return _plain_svg(_file(name, _set))

    def installed(theme):
        for base in QIcon.themeSearchPaths():
            if base.startswith(":"):
                continue
            for size in sizes:
                text = _plain_svg(Path(base) / theme / "actions" / size / (name + ".svg"))
                if text:
                    return text
        return ""
    # another icon theme chosen in the Settings: that theme first; then KDE's Breeze (the owner's choice)
    chosen = QIcon.themeName() if _system_theme is not None and QIcon.themeName() != _system_theme else ""
    for theme in dict.fromkeys(t for t in (chosen, "breeze", "breeze-dark") if t):
        text = installed(theme)
        if text:
            return text
    text = _plain_svg(_SETS_DIR / "breeze" / (name + ".svg"))   # KDE's, shipped with I.K.E.
    if text:
        return text
    theme = QIcon.themeName()
    return installed(theme) if theme and theme not in (chosen, "breeze", "breeze-dark") else ""


# 1.1.34 (the owner): where KDE's Breeze has a drawing in colour that means the same thing as the
# one-colour icon I.K.E. asks for, it was shown in the menus, the settings and the panels.
# 1.1.38 (the owner): only the Settings' list of pages and the options' ⓘ keep them (with
# icons.coloured(), as KDE's System Settings and Falkon's preferences); every other icon, menus,
# panels and toolbar, is Breeze's one-colour drawing, with KDE's own names where Falkon uses them.
# Only with KDE's Breeze theme (another theme's drawings are not checked) and only where no shipped
# set was chosen. name asked for: (Breeze's name, True where Breeze draws it in
# colour only at its larger sizes, 32 px and up: drawn from those, made smaller)
COLOURED = {
    "configure": ("preferences-system", False),
    "configure-shortcuts": ("preferences-desktop-keyboard-shortcut", False),
    "dialog-scripts": ("application-x-javascript", False),
    "dialog-messages": ("preferences-web-browser-cookies", False),
    "firewall-applet-shields_up-symbolic": ("preferences-security", False),
    "draw-brush": ("preferences-desktop-theme-global", False),
    "package": ("preferences-plugin", False),
    "translate": ("preferences-desktop-locale", False),
    "viewimage": ("preferences-desktop-wallpaper", False),
    "tools": ("applications-utilities", False),
    "password-copy": ("preferences-desktop-user-password", False),
    "user-identity": ("preferences-desktop-user", False),
    "document-print": ("preferences-devices-printer", False),
    "start-here-kde-plasma-symbolic": ("preferences-desktop-plasma", False),
    "globe": ("globe", True),
    "help-about": ("help-about", True),
    "computer": ("computer", True),
    "camera-photo": ("camera-photo", True),
    "view-statistics": ("utilities-system-monitor", True),
    "system-software-update": ("system-software-update", True),
    "view-app-grid-symbolic": ("plasmadiscover", True),
    "weather-few-clouds-symbolic": ("weather-few-clouds", True),
}
_plain = 0           # > 0: inside plain(), the toolbar's one-colour icons
_colour = 0          # > 0: inside coloured(), the Settings' list of pages (1.1.38)


class coloured:
    """with icons.coloured(): the icons asked for inside may be Breeze's coloured ones (COLOURED):
    the Settings' list of pages only (1.1.38, the owner); everywhere else the one-colour ones."""

    def __enter__(self):
        global _colour
        _colour += 1

    def __exit__(self, *exc):
        global _colour
        _colour -= 1


class plain:
    """with icons.plain(): the icons asked for inside are the one-colour ones (the toolbar)."""

    def __enter__(self):
        global _plain
        _plain += 1

    def __exit__(self, *exc):
        global _plain
        _plain -= 1


def _from_large(ic):
    """The icon drawn from the theme's largest drawing of it (Breeze's coloured one), made
    smaller for each size: Qt would otherwise take the one-colour small drawing."""
    src = ic.pixmap(QSize(64, 64), 1.0)
    if src.isNull():
        return ic
    out = QIcon()
    for side in (16, 22, 24, 32, 44, 48, 64):
        pm = src.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
        pm.setDevicePixelRatio(1.0)
        out.addPixmap(pm)
    return out


def _coloured(name):
    """Breeze's coloured icon for name (COLOURED), or None."""
    entry = COLOURED.get(name)
    if (entry is None or not _colour or _plain or _set is not None
            or not QIcon.themeName().lower().startswith("breeze")):
        return None
    kde, large = entry
    ic = _from_theme(kde)
    if ic.isNull():
        return None
    return _from_large(ic) if large else ic


_found = {}          # (names, standard, set, theme): (icon, where it came from) (1.1.23)


def themed(names, standard=None):
    """The icon for the first usable name: shipped set (if chosen), theme,
    own glyph, the theme's shorter name, Qt.

    The answer is kept for the same names, icon set and desktop theme
    (1.1.23: the window asked 130 times at its start, many for the same
    names, each time looking through the theme)."""
    if isinstance(names, str):
        names = (names,)
    names = tuple(names)
    key = (names, standard, _set, QIcon.themeName(), QIcon.fallbackThemeName(), bool(_plain), bool(_colour))
    got = _found.get(key)
    if got is not None:
        seen[names] = got[1]
        return got[0]
    ic = _themed(names, standard)
    if standard is None or seen.get(names, ("",))[0] != "qt":
        # Qt's own icons follow the widget style, which can change: not kept
        _found[key] = (ic, seen[names])
    return ic


# the names Breeze draws in one colour at 16 and 22 px but in colour at 24, 32 px and up (measured on
# breeze-icons 6.32): a scaled screen's menus and the toolbar asked for those sizes
ONE_COLOUR = frozenset(("globe", "go-home", "camera-photo", "folder-locked", "window-duplicate"))


def _one_colour(name):
    """Breeze's "-symbolic" form of name (1.1.38, the owner: Breeze's one-colour icons everywhere but
    the Settings' list of pages), for the names of ONE_COLOUR only: at 16 and 22 px it is the same
    drawing (a link to it), at the larger sizes it stays one colour. Not for every name: some of
    Breeze's "-symbolic" forms are other drawings (system-shutdown's is light grey). Only with
    KDE's Breeze theme, outside coloured(), where no shipped set was chosen."""
    if (name not in ONE_COLOUR or _colour or _set is not None
            or not QIcon.themeName().lower().startswith("breeze")):
        return None
    ic = QIcon.fromTheme(name + "-symbolic")
    if ic.isNull() or ic.name() != name + "-symbolic":
        return None
    return ic


def _themed(names, standard):
    if _set is not None:
        for name in names:
            ic = bundled(name, _set)
            if not ic.isNull():
                seen[names] = ("set", name)
                return ic
    for name in names:
        one = _one_colour(name)
        if one is not None:
            seen[names] = ("theme", name)
            return one
        ic = _from_theme(name)
        if not ic.isNull():
            coloured = _coloured(name)
            if coloured is not None:
                seen[names] = ("theme", COLOURED[name][0])
                return coloured
            seen[names] = ("theme", name)
            return ic
    for last in (None, "lucide"):        # own glyphs, then the complete shipped set
        for name in names:
            ic = bundled(name, last)
            if not ic.isNull():
                seen[names] = ("own", name)
                return ic
    for name in names:                   # a more general icon of the theme (before 1.1.22 the first choice)
        ic = QIcon.fromTheme(name)
        if not ic.isNull():
            seen[names] = ("shorter", ic.name() or name)
            return ic
    if standard is not None:
        from PyQt6.QtWidgets import QApplication
        seen[names] = ("qt", str(standard))
        return QApplication.style().standardIcon(standard)
    seen[names] = ("none", "")
    return QIcon()
