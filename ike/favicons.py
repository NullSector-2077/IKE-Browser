"""Site icons, stored per host so bookmarks can show them."""

import hashlib
import time
from urllib.parse import urlsplit

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QObject, QUrl, pyqtSignal
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtNetwork import QNetworkReply, QNetworkRequest

from .config import DATA_DIR
from .storage import Deferred, checkpoint, connect


def host_of(url):
    try:
        return (urlsplit(url).hostname or "").lower()
    except ValueError:
        return ""



def icon_format(data):
    """PNG or ICO, told by their first bytes, or None. Any other format is not
    decoded: this runs in the browser itself, outside the engine's sandbox,
    where Qt would try every image plugin installed (SVG, and on Plasma many
    more) on bytes from a site never visited (review of 1.1.19, L7)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data[:4] == b"\x00\x00\x01\x00":
        return "ICO"
    return None

TILE_PX = 128               # the tiles' icons, kept this size (sharp at twice the page's scale)
TILE_MIN = 64               # a "large" icon is at least this wide
TILE_DAYS = 30              # asked for again after this many days
TILE_PAGE_MAX = 512 * 1024  # the start of a home page read for its icons
TILE_PICTURE_MAX = 1024 * 1024


def tile_links(html, base):
    """The large icons a page names in its <link>s, largest first: apple-touch-icon (180 when it says
    no size) and icons of TILE_MIN or more; addresses made whole from base (a QUrl), http(s) only."""
    import re
    found = []
    for tag in re.findall(r"<link\b[^>]*>", html[:TILE_PAGE_MAX], re.I):
        attrs = {k.lower(): a or b or c for k, a, b, c in
                 re.findall(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'>]+))""", tag)}
        rel, href = attrs.get("rel", "").lower(), attrs.get("href", "")
        if not href or "mask-icon" in rel or href.lower().endswith(".svg"):
            continue
        # the owner: no strange black parts. A site's icon for a dark theme (media="(prefers-color-scheme:
        # dark)": often a white drawing, or one on black) is never taken: the tile shows the site's own colours
        if "dark" in attrs.get("media", "").lower():
            continue
        sizes = [int(n) for n in re.findall(r"(\d+)x\d+", attrs.get("sizes", "").lower())]
        size = max(sizes) if sizes else 0
        if "apple-touch-icon" in rel:
            size = size or 180
        elif "icon" not in rel:
            continue
        if size < TILE_MIN:
            continue
        url = base.resolved(QUrl(href.replace("&amp;", "&")))
        if url.scheme() in ("http", "https"):
            found.append((min(size, 512), url.toString()))
    found.sort(key=lambda x: -x[0])
    return [u for _s, u in found]


def _dark_drawing(img):
    """True when the drawn part of a picture with empty room (alpha) is mostly dark: on a dark page it
    would not be seen (the owner: no black parts)."""
    n = total = 0
    step = max(1, img.width() // 32)
    for y in range(0, img.height(), step):
        for x in range(0, img.width(), step):
            c = img.pixelColor(x, y)
            if c.alpha() > 128:
                n += 1
                total += 0.2126 * c.redF() + 0.7152 * c.greenF() + 0.0722 * c.blueF()
    return n > 0 and total / n < 0.28


def _clear_light_ground(img):
    """A plain light ground all round the drawing (every edge pixel opaque, light and alike) made clear,
    from the edges inwards as far as it reaches, the drawing's soft edge kept soft. -> True when done."""
    w, h = img.width(), img.height()
    edge = [(x, 0) for x in range(w)] + [(x, h - 1) for x in range(w)] + [(0, y) for y in range(h)] + \
           [(w - 1, y) for y in range(h)]
    cols = [img.pixel(x, y) for x, y in edge]
    if any((c >> 24) & 255 < 250 for c in cols):
        return False
    rs, gs, bs = sorted((c >> 16) & 255 for c in cols), sorted((c >> 8) & 255 for c in cols), sorted(c & 255 for c in cols)
    mid = len(cols) // 2
    ground = (rs[mid], gs[mid], bs[mid])
    if min(ground) < 225:
        return False

    def far(c):
        return max(abs(((c >> 16) & 255) - ground[0]), abs(((c >> 8) & 255) - ground[1]), abs((c & 255) - ground[2]))
    if sum(1 for c in cols if far(c) > 14) > len(cols) * 0.02:
        return False
    seen = bytearray(w * h)
    todo = list(edge)
    cleared = 0
    while todo:
        x, y = todo.pop()
        i = y * w + x
        if seen[i]:
            continue
        seen[i] = 1
        c = img.pixel(x, y)
        d = far(c)
        if d > 60:
            continue
        if d <= 14:
            img.setPixel(x, y, 0)
            cleared += 1
            for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx]:
                    todo.append((nx, ny))
        else:                               # the drawing's soft edge: clear in part, as much as it is ground
            a = int(((c >> 24) & 255) * (d - 14) / 46)
            img.setPixel(x, y, (a << 24) | (c & 0xFFFFFF))
    return cleared > w * h * 0.15


def _one_colour(img):
    """True when the drawn part has (nearly) no colour: black, greys."""
    n = sat = 0
    step = max(1, img.width() // 32)
    for y in range(0, img.height(), step):
        for x in range(0, img.width(), step):
            c = img.pixelColor(x, y)
            if c.alpha() > 128:
                n += 1
                sat += c.hsvSaturationF() if c.hsvSaturationF() >= 0 else 0
    return n > 0 and sat / n < 0.15


def _lighten(img):
    """A one-colour dark drawing made light (its shape and its soft edges kept), as a site's own icon for a
    dark theme."""
    for y in range(img.height()):
        for x in range(img.width()):
            c = img.pixel(x, y)
            a = (c >> 24) & 255
            if a:
                lum = (((c >> 16) & 255) * 2126 + ((c >> 8) & 255) * 7152 + (c & 255) * 722) // 10000
                v = 255 - lum * 3 // 10
                img.setPixel(x, y, (a << 24) | (v << 16) | (v << 8) | min(255, v + 4))


class Favicons(QObject, Deferred):
    changed = pyqtSignal()          # a new icon is available

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.db = connect(DATA_DIR / "favicons.sqlite")
        self.db.execute("CREATE TABLE IF NOT EXISTS icons("
                        "host TEXT PRIMARY KEY, png BLOB, ts INTEGER)")
        self.db.commit()
        # 1.1.34 (the owner: the tiles' icons perfect, and not changing all the time): each tile's own
        # icon, the large one the site gives for a phone's home screen, kept apart from the icons of
        # the tabs (those follow every visit, a badge, a dark variant...) and asked for again after
        # TILE_DAYS only; a site with none keeps its small icon there, frozen
        self.db.execute("CREATE TABLE IF NOT EXISTS tiles("
                        "host TEXT PRIMARY KEY, png BLOB, ts INTEGER, hd INTEGER, opaque INTEGER)")
        self.db.commit()
        self._tile_tried = set()
        self._cache = {}
        self._tried = set()
        self._stored = {}               # host -> hash of the PNG written last (review of 1.1.20, L6)

    def icon(self, url):
        """QIcon for the site of url, or a null icon when none is known."""
        host = host_of(url)
        if not host:
            return QIcon()
        if host not in self._cache:
            row = self.db.execute("SELECT png FROM icons WHERE host=?", (host,)).fetchone()
            pm = QPixmap()
            if row and row[0]:
                pm.loadFromData(row[0], "PNG")
            self._cache[host] = QIcon(pm) if not pm.isNull() else QIcon()
        return self._cache[host]

    def store(self, url, icon):
        host = host_of(url)
        if not host or icon.isNull():
            return
        pm = icon.pixmap(32, 32)
        if pm.isNull():
            return
        data = QByteArray()
        buf = QBuffer(data)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        pm.save(buf, "PNG")
        buf.close()
        png = bytes(data)
        mark = hashlib.blake2b(png, digest_size=16).digest()    # not the picture: memory (review 4, N12)
        if self._stored.get(host) == mark:
            return                        # the same picture again (a site redrawing its icon)
        self._stored[host] = mark
        self.db.execute("INSERT INTO icons(host,png,ts) VALUES(?,?,?) ON CONFLICT(host) "
                        "DO UPDATE SET png=excluded.png, ts=excluded.ts",
                        (host, png, int(time.time())))
        self.commit_soon()
        known = host in self._cache and not self._cache[host].isNull()
        self._cache[host] = QIcon(pm)
        if not known:
            self.changed.emit()

    def fetch(self, url):
        """Ask the site for /favicon.ico once per session (bookmarks not visited yet)."""
        host = host_of(url)
        if not host or host in self._tried or not self.icon(url).isNull():
            return
        self._tried.add(host)
        scheme = urlsplit(url).scheme if urlsplit(url).scheme in ("http", "https") else "https"
        req = QNetworkRequest(QUrl("%s://%s/favicon.ico" % (scheme, urlsplit(url).netloc)))
        req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                         QNetworkRequest.RedirectPolicy.NoLessSafeRedirectPolicy)
        req.setRawHeader(b"User-Agent", self.app.shields.user_agent().encode())
        from . import doh
        if doh.active():                          # a redirect would be looked up in clear by Qt
            req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                             QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)
        doh.get(self.app.network, req, lambda reply: self._got(url, reply))

    def _got(self, url, reply):
        if reply is None:
            return                                # no address from encrypted DNS

        def done():
            ok = reply.error() == QNetworkReply.NetworkError.NoError
            data = bytes(reply.readAll()) if ok else b""
            reply.deleteLater()
            pm = QPixmap()
            kind = icon_format(data)
            if kind and len(data) < 512 * 1024 and pm.loadFromData(data, kind):
                self.store(url, QIcon(pm))
        reply.finished.connect(done)

    # --- the new tab page's tiles (1.1.34) ------------------------------------------------
    def tile(self, host):
        """(png, kind) of the tile's icon kept for host, or None. kind: 1 the icon fills its square (an
        app's icon), 0 a drawing on nothing (on the page's glass), 2 a dark drawing on nothing (on a light
        plate)."""
        host = (host or "").lower()
        row = self.db.execute("SELECT png, opaque, hd FROM tiles WHERE host=?", (host,)).fetchone() if host else None
        if not row or not row[0]:
            return None
        return bytes(row[0]), (int(row[1] or 0) if row[2] else 3)

    def fetch_tile(self, url):
        """The tile's large icon of the site of url, once per session and only when none is kept, the
        one kept is older than TILE_DAYS, or only the small icon could be had (then again after a day).
        The site's home page tells where it is (<link rel="apple-touch-icon"> or a large icon), else
        /apple-touch-icon.png; PNG and ICO only, as the tabs' icons (icon_format)."""
        host = host_of(url)
        if not host or host in self._tile_tried:
            return
        row = self.db.execute("SELECT ts, hd FROM tiles WHERE host=?", (host,)).fetchone()
        now = int(time.time())
        if row and now - row[0] < (TILE_DAYS * 86400 if row[1] else 86400):
            return
        self._tile_tried.add(host)
        scheme = urlsplit(url).scheme if urlsplit(url).scheme in ("http", "https") else "https"
        self._tile_get("%s://%s/" % (scheme, urlsplit(url).netloc), host, self._tile_page, 3)

    def _tile_get(self, address, host, then, hops):
        req = QNetworkRequest(QUrl(address))
        req.setAttribute(QNetworkRequest.Attribute.RedirectPolicyAttribute,
                         QNetworkRequest.RedirectPolicy.ManualRedirectPolicy)    # followed below, a few times
        req.setRawHeader(b"User-Agent", self.app.shields.user_agent().encode())
        from . import doh

        def got(reply):
            if reply is None:
                return then(host, None, b"")

            def done():
                status = reply.attribute(QNetworkRequest.Attribute.HttpStatusCodeAttribute) or 0
                where = reply.url()
                if status in (301, 302, 303, 307, 308) and hops > 0:
                    to = where.resolved(QUrl(bytes(reply.rawHeader(b"Location")).decode("latin-1")))
                    reply.deleteLater()
                    if to.scheme() in ("http", "https"):
                        return self._tile_get(to.toString(), host, then, hops - 1)
                    return then(host, None, b"")
                ok = reply.error() == QNetworkReply.NetworkError.NoError
                data = bytes(reply.readAll()) if ok else b""
                reply.deleteLater()
                then(host, where, data[:TILE_PAGE_MAX])
            reply.finished.connect(done)
        doh.get(self.app.network, req, got)

    def _tile_page(self, host, where, data):
        """The home page came: its large icons, the largest first; none: /apple-touch-icon.png."""
        found = tile_links(data.decode("utf-8", "replace"), where) if where is not None and data else []
        if where is not None:
            found.append(where.resolved(QUrl("/apple-touch-icon.png")).toString())
        self._tile_next(host, [u for i, u in enumerate(found) if u not in found[:i]][:4])

    def _tile_next(self, host, left):
        if not left:
            return self._tile_small(host)
        address, rest = left[0], left[1:]

        def picture(host, where, data):
            if not self._store_tile(host, data, True):
                self._tile_next(host, rest)
        self._tile_get(address, host, picture, 2)

    def _store_tile(self, host, data, hd):
        """The picture kept as the tile's icon, TILE_PX square (a smaller one centred), if it is a PNG or
        an ICO at least TILE_MIN wide. -> True when kept."""
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QImage, QPainter
        kind = icon_format(data)
        img = QImage()
        if not kind or len(data) > TILE_PICTURE_MAX or not img.loadFromData(data, kind):
            return False
        if hd and min(img.width(), img.height()) < TILE_MIN:
            return False
        img = img.convertToFormat(QImage.Format.Format_ARGB32)
        side = TILE_PX if hd else max(16, min(64, max(img.width(), img.height())))   # a small icon: its own size
        if max(img.width(), img.height()) > side or (hd and max(img.width(), img.height()) != side):
            img = img.scaled(side, side, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        out = QImage(side, side, QImage.Format.Format_ARGB32)
        out.fill(0)
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage((side - img.width()) // 2, (side - img.height()) // 2, img)
        p.end()
        # the owner: no white behind the icons. A drawing on a plain light ground (a flat white all round
        # it, as many sites draw their home-screen icon) loses the ground and sits on the page's glass, as
        # the site's own dark-theme icon would; a one-colour dark drawing turns light, as those icons do
        cleared = hd and _clear_light_ground(out)
        if _dark_drawing(out) and _one_colour(out):
            _lighten(out)
        # filled to its corners (an app's square icon) or a drawing on nothing (put on the page's glass)
        corners = [out.pixelColor(x, y).alpha() for x, y in ((3, 3), (side - 4, 3), (3, side - 4), (side - 4, side - 4))]
        opaque = (hd and not cleared and img.width() >= side - 2 and img.height() >= side - 2
                  and min(corners) > 200)
        if not opaque and _dark_drawing(out):
            opaque = 2                    # a dark drawing in colours on nothing: on a light plate, never dark on dark
        data_out = QByteArray()
        buf = QBuffer(data_out)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        out.save(buf, "PNG")
        buf.close()
        self.db.execute("INSERT INTO tiles(host,png,ts,hd,opaque) VALUES(?,?,?,?,?) ON CONFLICT(host) DO UPDATE SET "
                        "png=excluded.png, ts=excluded.ts, hd=excluded.hd, opaque=excluded.opaque",
                        (host, bytes(data_out), int(time.time()), int(bool(hd)), int(opaque or 0)))
        self.commit_soon()
        return True

    def _tile_small(self, host):
        """No large icon: the small one the tabs know, kept for the tile as it is now (it no longer
        follows every visit), asked for again in a day."""
        row = self.db.execute("SELECT png FROM icons WHERE host=?", (host,)).fetchone()
        if row and row[0]:
            self._store_tile(host, bytes(row[0]), False)

    def clear(self):
        self.db.execute("DELETE FROM tiles")
        self.db.execute("DELETE FROM icons")
        checkpoint(self.db)
        self._cache.clear()
