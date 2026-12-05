"""A photo of the user's as the background of the new tab page.

The photo chosen in Settings is copied once into I.K.E.'s data folder, scaled
down if it is larger than a 4K screen, and shown only by the new tab page
(address "ike:background", which only I.K.E.'s own pages may load). It is
never sent anywhere. The page's colours stay those of the interface theme: a
veil in the page's own background colour, as strong as the user chooses, keeps
the text readable.

Unless the user chooses otherwise, I.K.E.'s own picture is shown (DEFAULT, kept
with the program, nothing copied).

Settings: "newtab_bg" (name of the copy in the data folder, DEFAULT = I.K.E.'s
own picture, "" = none),
"newtab_bg_fit" (fill / fit / centre), "newtab_bg_veil" (0-90, per cent).
"""

import hashlib
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

from . import config as _config
from .config import DATA_DIR, RES_DIR

MAX_SIDE = 3840                  # longest side of the stored copy, in pixels
MAX_FILE = 200 * 1024 * 1024     # larger files are refused without being opened
NAME = "newtab-background"
DEFAULT = "default"              # I.K.E.'s own picture, kept with the program
DEFAULT_FILE = RES_DIR / "newtab-background.webp"
DEFAULT_SIZE = (3840, 2160)
DEFAULT_PREVIEW = RES_DIR / "newtab-preview.png"
VEIL_MAX = 90
_CSS_SIZE = {"fill": "cover", "fit": "contain", "centre": "auto"}     # the three placements
_MIME = {".jpg": b"image/jpeg", ".png": b"image/png"}

# reasons a file is refused (translated where they are shown)
NOT_FOUND = "The file was not found."
NOT_A_PICTURE = "This file is not a picture I.K.E. can open."
TOO_LARGE = "This picture is too large."
NOT_SAVED = "The picture could not be saved."


def filters():
    """File name patterns of the picture formats Qt can read here."""
    from PyQt6.QtGui import QImageReader
    kinds = sorted({bytes(f).decode("ascii", "ignore").lower() for f in QImageReader.supportedImageFormats()})
    return " ".join("*." + k for k in kinds if k and k not in ("svg", "svgz", "pdf", "ico", "cur"))


def _reader(path):
    from PyQt6.QtGui import QImageReader
    reader = QImageReader(str(path))
    reader.setDecideFormatFromContent(True)      # by what the file is, not by its name
    reader.setAutoTransform(True)                # photos taken with the camera turned
    return reader


def _preview_source(path):
    """Qt WebEngine has WebP support even on systems missing Qt's image plugin."""
    if Path(path) != DEFAULT_FILE:
        return path
    from PyQt6.QtGui import QImageReader
    return path if b"webp" in QImageReader.supportedImageFormats() else DEFAULT_PREVIEW


def probe(path):
    """(width, height) of the picture in a file, or the reason it cannot be used."""
    try:
        p = Path(path)
        if not p.is_file():
            return None, NOT_FOUND
        if p.stat().st_size > MAX_FILE:
            return None, TOO_LARGE
    except (OSError, ValueError, TypeError):
        return None, NOT_FOUND
    preview = _preview_source(p)
    reader = _reader(preview)
    if not reader.canRead() or bytes(reader.format()).lower() in (b"svg", b"svgz", b"pdf"):
        return None, NOT_A_PICTURE
    size = reader.size()
    if not size.isValid() or size.width() < 1 or size.height() < 1:
        return None, NOT_A_PICTURE
    return (DEFAULT_SIZE if preview != p else (size.width(), size.height())), ""


def load_scaled(path, longest):
    """The picture, decoded no larger than needed (longest side), or None."""
    from PyQt6.QtCore import QSize, Qt
    preview = _preview_source(path)
    size, problem = probe(preview)
    if problem:
        return None, problem
    reader = _reader(preview)
    w, h = size
    if max(w, h) > longest:
        scale = longest / float(max(w, h))
        # asked of the decoder itself: a JPEG is then never unpacked at full size
        reader.setScaledSize(QSize(max(1, round(w * scale)), max(1, round(h * scale))))
    image = reader.read()
    if image.isNull():
        # Qt refuses pictures that would need more memory than its limit
        return None, TOO_LARGE if w * h > 64_000_000 else NOT_A_PICTURE
    if max(image.width(), image.height()) > longest:     # a format that cannot scale while decoding
        image = image.scaled(longest, longest, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    return image, ""


# the small picture of the Settings, by its file, the file's size and time and the side asked for
# (1.1.36, performance audit R-UI1): the photo was read and scaled down again at each opening of the
# Settings, about 50 ms for I.K.E.'s own; one picture is kept (a few kB), made again when the file
# changed. QImage is shared, not copied, and never changed by its users.
_small = {}


def load_small(path, longest):
    """load_scaled() for the Settings' small picture, kept while the file stays the same."""
    try:
        st = Path(path).stat()
        key = (str(path), st.st_mtime_ns, st.st_size, longest)
    except OSError:
        key = None
    if key is not None and key in _small:
        return _small[key], ""
    image, problem = load_scaled(path, longest)
    if key is not None and image is not None:
        _small.clear()
        _small[key] = image
    return image, problem


def set_photo(config, path, folder=None):
    """Copy the picture of path into the data folder as the new background.
    Returns "" or the reason it was not done (nothing is changed then)."""
    folder = Path(folder or DATA_DIR)
    image, problem = load_scaled(path, MAX_SIDE)
    if problem:
        return problem
    alpha = image.hasAlphaChannel()
    name = NAME + (".png" if alpha else ".jpg")
    tmp = folder / (name + ".part")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        ok = image.save(str(tmp), "PNG") if alpha else image.save(str(tmp), "JPEG", 90)
        if not ok:
            raise OSError("not written")
        os.replace(tmp, folder / name)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        return NOT_SAVED
    for other in (".jpg", ".png"):
        if NAME + other != name:
            try:
                (folder / (NAME + other)).unlink()
            except OSError:
                pass
    config["newtab_bg"] = name
    forget_kept()                    # what was worked out from the photo before this one
    return ""


def _forget_copy(folder):
    for ext in (".jpg", ".png", ".jpg.part", ".png.part"):
        try:
            (folder / (NAME + ext)).unlink()
        except OSError:
            pass
    forget_kept()                    # and what was worked out from it (the cache folder)


def remove_photo(config, folder=None):
    """No photo at all."""
    _forget_copy(Path(folder or DATA_DIR))
    config["newtab_bg"] = ""


def use_default(config, folder=None):
    """Back to I.K.E.'s own picture; the user's copy is deleted."""
    _forget_copy(Path(folder or DATA_DIR))
    config["newtab_bg"] = DEFAULT


def is_default(config):
    return config.get("newtab_bg") == DEFAULT


def current(config, folder=None):
    """The stored photo's file, or None (none chosen, or the file is gone)."""
    name = config.get("newtab_bg")
    if name == DEFAULT:
        return DEFAULT_FILE if DEFAULT_FILE.is_file() else None
    if not isinstance(name, str) or name not in (NAME + ".jpg", NAME + ".png"):
        return None                              # only our own two names, never a path
    path = Path(folder or DATA_DIR) / name
    try:
        return path if path.is_file() and path.stat().st_size > 0 else None
    except OSError:
        return None


@lru_cache(maxsize=1)
def _default_content():
    return DEFAULT_FILE.read_bytes()


def content(config, folder=None):
    """(bytes, mime type) of the stored photo, or (None, None)."""
    path = current(config, folder)
    if path is None:
        return None, None
    try:
        if is_default(config):
            return _default_content(), b"image/webp"
        return path.read_bytes(), _MIME[path.suffix]
    except OSError:
        return None, None


def style(config, folder=None):
    """The <style> element that puts the photo behind the new tab page, or ""."""
    path = current(config, folder)
    if path is None:
        return ""
    fit = config.get("newtab_bg_fit")
    size = _CSS_SIZE.get(fit if isinstance(fit, str) else "", "cover")
    try:
        veil = max(0, min(VEIL_MAX, int(config.get("newtab_bg_veil") or 0)))
        stamp = path.stat().st_mtime_ns // 1000
    except (TypeError, ValueError, OSError):
        veil, stamp = 0, 0
    # the veil is a layer of the same background (not an element of its own over
    # the page): one painted surface, about 15-20 MB less memory per page
    veil_colour = "color-mix(in srgb,var(--bg) %d%%,transparent)" % veil
    # the address changes with the photo and with the size it is given at (1.1.44, served() below):
    # a page never shows a copy made for a smaller screen that is no longer the largest
    want = copy_size(config, folder)
    address = "%d" % stamp + ("-%d" % want[0] if want else "")
    return ('<style>html{background:linear-gradient(%s,%s) fixed,'
            'var(--bg) url("ike:background?%s") center / %s no-repeat fixed}'
            'body{background:transparent}'
            '</style>' % (veil_colour, veil_colour, address, size))


# --- the arcs and the planet's grid of I.K.E.'s own photo (1.1.44, the owner) --------------------
EARTH_FILE = RES_DIR / "newtab-earth.json"
ARCS = ("off", "light", "smooth")            # the arcs: none, or drawn at half or all of their rhythm


@lru_cache(maxsize=1)
def _earth_shapes():
    return EARTH_FILE.read_text("utf-8").replace("<", "\\u003c")


def earth(config):
    """The <script> that gives the new tab page the shapes of the photo's arcs and of the grid on its
    planet, as chosen in the photo's menu (newtabmenu.py, "Photo effects"; newtab.html "earth"), or "":
    they are drawn on I.K.E.'s own photo filling the page, so another photo, none, another placement or
    both off show none."""
    arcs = config.get("newtab_arcs") if config.get("newtab_arcs") in ARCS else "light"
    grid = bool(config.get("newtab_earth_grid"))
    if (not is_default(config) or current(config) is None or config.get("newtab_bg_fit") != "fill"
            or (arcs == "off" and not grid)):
        return ""
    # the tests have no graphics card: for them one drawn by the processor counts (newtab.html, "card")
    soft = ' data-gl="soft"' if os.environ.get("IKE_TEST_SOFT_CARD") else ""
    return ('<script type="application/json" id="earth-data" data-arcs="%s" data-grid="%d"%s>%s</script>'
            % (arcs, grid, soft, _earth_shapes()))


# --- readable text over any photo (1.1.24) -------------------------------------------------
# Over a photo each group of text on the page (the wordmark, the greeting, the clock, the tile
# names, the counter, the buttons) sits on a soft pane in the page's own background colour. How
# strong the pane must be depends on the photo under that very group, so the page works it out
# itself (newtab.html, "glass"): from this grid of the photo, one byte per cell, the brightest
# channel of the cell for light text and the darkest for dark text (a bound of what the text can
# be laid on), it finds, for each group where it really is, the weakest pane with which every
# text of the group reads at 4.5:1 (small text) or 3:1 (large figures), WCAG's level AA. A group
# over a part of the photo that is dark enough for a dark theme gets no pane at all.
_grid_cache = {}
GRID_SIDE = 64


def grid(path, light, keep=None):
    """(width, height, hex of one byte per cell) of the photo, at most GRID_SIDE cells on its long
    side, or None. Transparent parts count as white (light text) or black (dark text).
    keep: the folder where the grid stays from one start to the next (the browser's own page)."""
    try:
        st = Path(path).stat()
        key = (str(path), st.st_mtime_ns, st.st_size, bool(light))
    except OSError:
        return None
    if key in _grid_cache:
        return _grid_cache[key]
    out = _kept_grid(keep, key) if keep is not None else None
    if out is not None:
        if len(_grid_cache) > 4:
            _grid_cache.clear()
        _grid_cache[key] = out
        return out
    image, problem = load_scaled(path, GRID_SIDE)
    if not problem:
        from PyQt6.QtCore import Qt
        if max(image.width(), image.height()) > GRID_SIDE:
            image = image.scaled(GRID_SIDE, GRID_SIDE, Qt.AspectRatioMode.KeepAspectRatio,
                                 Qt.TransformationMode.SmoothTransformation)
        cells = bytearray()
        for y in range(image.height()):
            for x in range(image.width()):
                c = image.pixelColor(x, y)
                a = c.alphaF()
                rgb = [c.red(), c.green(), c.blue()]
                base = 255 if light else 0
                v = max(rgb) if light else min(rgb)
                cells.append(round(v * a + base * (1 - a)))
        out = (image.width(), image.height(), bytes(cells).hex())
        if keep is not None:
            _keep_grid(keep, key, out)
    if len(_grid_cache) > 4:
        _grid_cache.clear()
    _grid_cache[key] = out
    return out


def glass_data(config, light):
    """The JSON the page needs to put a pane behind its texts, or "" without a photo: the grid, the
    size of the stored picture, its placement and the veil."""
    path = current(config)
    if path is None:
        return ""
    cells = grid(path, light, keep_dir())
    size, problem = probe(path)
    if cells is None or problem:
        return ""
    fit = config.get("newtab_bg_fit")
    fit = {"fill": "cover", "fit": "contain", "centre": "auto"}.get(fit if isinstance(fit, str) else "", "cover")
    import json
    return json.dumps({"gw": cells[0], "gh": cells[1], "g": cells[2], "pw": size[0], "ph": size[1],
                       "fit": fit, "veil": veil_of(config), "light": bool(light)})


def veil_of(config):
    """The veil the user chose, per cent, as style() uses it."""
    try:
        return max(0, min(VEIL_MAX, int(config.get("newtab_bg_veil") or 0)))
    except (TypeError, ValueError):
        return 0


# --- kept from one start to the next, and the photo as large as the screen (1.1.44) -------------
# Measured on the new tab page with I.K.E.'s own photo (3840 x 2160, WebP): its grid was worked out
# again at every start, the whole photo decoded for 64 x 36 cells in the interface's thread while the
# first page waited (about 120 ms); and each new tab decoded all of its 8 million pixels for a
# screen that shows a quarter of them (a new tab took about 190 ms instead of 105). Both are kept in
# the cache folder now, by the photo's file, size and time: the grid, and a copy of the photo no
# larger than the largest screen needs to be filled by it, as JPEG (PNG with transparency). The copy
# is what the page is given; the stored photo is never changed. A photo shown at its own size
# ("centre"), or one not much larger than the screen, is given as it is. Removing or changing the
# photo removes both.
KEEP_DIR = None                  # another folder than the cache's own (the tests)


def keep_dir():
    """The folder of what is kept: "newtab-photo" in I.K.E.'s cache folder."""
    return Path(KEEP_DIR) if KEEP_DIR is not None else _config.CACHE_DIR / "newtab-photo"


SCREEN_SHARE = 0.8               # a copy only when it is at most this much of the photo's side
COPY_QUALITY = 92
_copy = {}                       # the copy given last: {"key": ..., "data": (bytes, mime type)}


def _photo_id(key):
    return hashlib.sha1(json.dumps([key[0], key[1], key[2]]).encode("utf-8")).hexdigest()[:16]


def _kept_grid(keep, key):
    """The grid kept for this very file and text colour, or None."""
    try:
        kept = json.loads((Path(keep) / "grid.json").read_text("utf-8"))
        if kept.get("photo") != [key[0], key[1], key[2]]:
            return None
        w, h, cells = kept["grids"]["light" if key[3] else "dark"]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if (isinstance(w, int) and isinstance(h, int) and isinstance(cells, str) and 0 < w <= GRID_SIDE
            and 0 < h <= GRID_SIDE and len(cells) == 2 * w * h and re.fullmatch(r"[0-9a-f]+", cells)):
        return (w, h, cells)
    return None


def _keep_grid(keep, key, out):
    keep = Path(keep)
    photo = [key[0], key[1], key[2]]
    try:
        kept = json.loads((keep / "grid.json").read_text("utf-8"))
        if kept.get("photo") != photo or not isinstance(kept.get("grids"), dict):
            raise ValueError
    except (OSError, ValueError, AttributeError):
        kept = {"photo": photo, "grids": {}}
    kept["grids"]["light" if key[3] else "dark"] = list(out)
    try:
        keep.mkdir(parents=True, exist_ok=True)
        tmp = keep / ("grid.%d.tmp" % os.getpid())
        tmp.write_text(json.dumps(kept), "utf-8")
        os.replace(tmp, keep / "grid.json")
    except OSError:
        pass


def forget_kept(keep=None):
    """Nothing worked out from a photo stays (it was removed or changed)."""
    _copy.clear()
    _grid_cache.clear()
    try:
        for f in Path(keep or keep_dir()).iterdir():
            if f.is_file():
                f.unlink()
    except OSError:
        pass


def screens():
    """The screens' sizes in their own pixels: [(width, height)]."""
    from PyQt6.QtGui import QGuiApplication
    out = []
    if QGuiApplication.instance() is not None:
        for s in QGuiApplication.screens():
            r = s.devicePixelRatio()
            out.append((math.ceil(s.size().width() * r), math.ceil(s.size().height() * r)))
    return out


def screen_size(size, shown=None):
    """The size at which a photo of `size` fills the largest of the screens `shown` (keeping its
    proportions, as "fill" places it), or None when the photo is needed about as it is."""
    w, h = size
    shown = screens() if shown is None else shown
    if not shown or w < 1 or h < 1:
        return None
    need = (0, 0)
    for sw, sh in shown:
        if sw < 1 or sh < 1:
            continue
        # filled: the screen's whole width or its whole height, whichever asks for more of the photo
        fill = (sw, -(-sw * h // w)) if sw * h >= sh * w else (-(-sh * w // h), sh)
        need = max(need, fill)
    if need[0] < 1 or need[0] > w * SCREEN_SHARE:
        return None
    return need


def copy_size(config, folder=None):
    """(width, height) of the copy the new tab page is given in place of the stored photo, or
    None: the stored photo itself."""
    path = current(config, folder)
    fit = config.get("newtab_bg_fit")
    if path is None or _CSS_SIZE.get(fit if isinstance(fit, str) else "", "cover") == "auto":
        return None                              # no photo, or one shown at its own size
    if _preview_source(path) != path:
        return None                              # Qt cannot read the photo here; the engine can
    size, problem = probe(path)
    return None if problem else screen_size(size)


def _screen_copy(path, want, keep):
    """(bytes, mime type) of the copy of the photo that is `want` large, made once, or None."""
    st = Path(path).stat()
    key = (str(path), st.st_mtime_ns, st.st_size, tuple(want))
    if _copy.get("key") == key:
        return _copy["data"]
    keep = Path(keep)
    name = "%s-%dx%d" % (_photo_id(key), want[0], want[1])
    data = None
    for ext in (".jpg", ".png"):
        try:
            found = (keep / (name + ext)).read_bytes()
        except OSError:
            continue
        if found:
            data = (found, _MIME[ext])
            break
    if data is None:
        image, problem = load_scaled(path, max(want))
        if problem:
            return None
        from PyQt6.QtCore import QBuffer, QIODevice
        ext = ".png" if image.hasAlphaChannel() else ".jpg"
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        if not (image.save(buf, "PNG") if ext == ".png" else image.save(buf, "JPEG", COPY_QUALITY)):
            return None
        data = (bytes(buf.data()), _MIME[ext])
        try:
            keep.mkdir(parents=True, exist_ok=True)
            for old in keep.iterdir():           # one copy at a time: an older photo's or screen's goes
                if old.suffix in (".jpg", ".png", ".part"):
                    old.unlink()
            tmp = keep / (name + ext + ".part")
            tmp.write_bytes(data[0])
            os.replace(tmp, keep / (name + ext))
        except OSError:
            pass                                 # kept for this session only
    _copy.clear()
    _copy.update(key=key, data=data)
    return data


def served(config, folder=None):
    """(bytes, mime type) the new tab page is given as its photo, or (None, None): the copy that
    fills the screen where the photo is larger than that, the stored photo otherwise."""
    want = copy_size(config, folder)
    if want is not None:
        try:
            copy = _screen_copy(current(config, folder), want, keep_dir())
        except (OSError, ValueError, RuntimeError):
            copy = None
        if copy is not None:
            return copy
    return content(config, folder)
