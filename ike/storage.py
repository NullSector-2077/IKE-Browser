"""History, bookmarks and the list of downloads (SQLite)."""

import sqlite3
import time

from .config import DATA_DIR

COMMIT_DELAY_MS = 2000


def connect(path):
    """A database of I.K.E.'s (history and bookmarks, site icons) in WAL mode
    with synchronous=NORMAL (1.1.23, comparison with Falkon): a commit appends
    to the -wal file and does not wait for the disk; the file is never damaged
    by a crash or a power cut, which can at most lose the last commits (as
    the two seconds of Deferred already could). Readers never wait for the
    writer. A file that cannot use WAL keeps its own mode."""
    db = sqlite3.connect(str(path))
    try:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA synchronous=NORMAL")
    except sqlite3.Error:
        pass
    return db


def checkpoint(db):
    """Everything of the -wal file into the database file itself, and the
    -wal file emptied: before the file is copied (a backup) and after data is
    deleted (nothing of it left in the -wal file)."""
    try:
        db.commit()
        db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except sqlite3.Error:
        pass


class Deferred:
    """Writes that happen at every page load (a visit, an icon) are committed
    together a moment later, not each on its own: a commit waits for the disk,
    in the interface thread, at the end of every page load (performance
    review of 1.1.20, M2: tens of ms on a hard disk). The same connection
    reads its own writes at once; at most the last two seconds can be lost
    if the computer stops, never the file."""
    _pending = False

    def commit_soon(self):
        if self._pending:
            return
        try:
            from PyQt6.QtCore import QCoreApplication, QTimer
            if QCoreApplication.instance() is None:
                raise RuntimeError("no event loop")
        except (ImportError, RuntimeError):      # no Qt, or no application: nothing to wait on
            self.flush()
            return
        self._pending = True
        QTimer.singleShot(COMMIT_DELAY_MS, self.flush)

    def flush(self):
        self._pending = False
        try:
            self.db.commit()
        except sqlite3.Error:
            pass


class Storage(Deferred):
    def __init__(self, path=None):
        self.db = connect(path or DATA_DIR / "ike.sqlite")
        self.db.executescript(
            """
            CREATE TABLE IF NOT EXISTS history(
                url TEXT PRIMARY KEY, title TEXT, last INTEGER, visits INTEGER);
            CREATE TABLE IF NOT EXISTS bookmarks(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE, title TEXT, folder TEXT DEFAULT '', added INTEGER);
            -- the history menu, the new tab page (performance review of 1.1.20, L1)
            CREATE INDEX IF NOT EXISTS history_last ON history(last);
            CREATE INDEX IF NOT EXISTS history_visits ON history(visits DESC, last DESC);
            -- 1.1.25: the downloads panel's list, the last ones of normal windows (downloadlist.py)
            CREATE TABLE IF NOT EXISTS downloads(
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, path TEXT, url TEXT,
                size INTEGER, state TEXT, time INTEGER, host TEXT, note TEXT);
            """
        )
        self.db.commit()

    # --- history -----------------------------------------------------
    def add_visit(self, url, title):
        if not url or url.startswith(("ike:", "about:", "data:", "view-source:")):
            return
        self.db.execute(
            "INSERT INTO history(url,title,last,visits) VALUES(?,?,?,1) "
            "ON CONFLICT(url) DO UPDATE SET title=excluded.title, "
            "last=excluded.last, visits=visits+1",
            (url, title or url, int(time.time())),
        )
        self.commit_soon()

    @staticmethod
    def _site_name(site):
        return (site or "").lower().strip(".")

    @staticmethod
    def _site_like(site):
        """The LIKE pattern (ESCAPE '\\') of the addresses that hold the site's name."""
        return "%" + site.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"

    @staticmethod
    def _host(url):
        from urllib.parse import urlsplit
        try:
            return (urlsplit(url).hostname or "").lower()
        except ValueError:
            return None

    def visited_before(self, site, page_url=""):
        """True when the history holds a visit of `site` (any of its hosts)
        other than a single visit of `page_url` itself: the user knew the site
        before that page (safer downloads, 1.1.24). Read only when a program
        is downloaded."""
        site = self._site_name(site)
        if not site:
            return False
        rows = self.db.execute("SELECT url, visits FROM history WHERE url LIKE ? ESCAPE '\\'",
                               (self._site_like(site),))
        for url, visits in rows:
            host = self._host(url)
            if host is None or (host != site and not host.endswith("." + site)):
                continue
            if url == page_url and (visits or 0) < 2:
                continue
            return True
        return False

    def visited_among(self, sites, group=40):
        """The sites of `sites` the history holds a visit of, as
        visited_before(site) tells one by one, with the history read once for
        `group` of them (1.1.44: the broom's panel read it once for each other
        site of the page, 3 ms each with 30,000 pages)."""
        names = sorted({self._site_name(site) for site in sites} - {""})
        found = set()
        for at in range(0, len(names), group):
            left = set(names[at:at + group])
            rows = self.db.execute(
                "SELECT url FROM history WHERE " + " OR ".join(["url LIKE ? ESCAPE '\\'"] * len(left)),
                [self._site_like(site) for site in sorted(left)])
            for (url,) in rows:
                low = url.lower()
                if not any(site in low for site in left):
                    continue                    # a page of a site found already
                host = self._host(url)
                if host is None:
                    continue
                here = {site for site in left if host == site or host.endswith("." + site)}
                found |= here
                left -= here
                if not left:
                    break
        return {site for site in sites if self._site_name(site) in found}

    def most_visited(self, limit=200):
        """[(url, title)] of the pages opened most often, the most visited first."""
        return self.db.execute(
            "SELECT url,title FROM history ORDER BY visits DESC, last DESC LIMIT ?", (int(limit),)).fetchall()

    def history(self, query="", limit=500):
        like = "%" + query.replace("%", "") + "%"
        return self.db.execute(
            "SELECT url,title,last FROM history WHERE url LIKE ? OR title LIKE ? "
            "ORDER BY last DESC LIMIT ?", (like, like, limit)).fetchall()

    def suggest(self, text, limit=6):
        """The address bar's suggestions: the bookmarks, then the pages opened
        most often (among those opened as often, the last seen first). The
        history gives only its first `limit` (1.1.44): every page that matched
        was grouped and sorted before, 58 ms with 100,000 pages for a few
        letters typed, on the interface's thread; 14 ms at most now."""
        like = "%" + text.replace("%", "") + "%"
        return self.db.execute(
            "SELECT url,title FROM ("
            " SELECT url,title,1000000 AS w FROM bookmarks WHERE url LIKE ? OR title LIKE ?"
            " UNION ALL"
            " SELECT url,title,w FROM ("
            "  SELECT url,title,visits AS w FROM history WHERE url LIKE ? OR title LIKE ?"
            # "+visits": the table read once, in its own order (the index of
            # the visits takes four times longer when few pages match)
            "  ORDER BY +visits DESC, last DESC LIMIT ?)"
            ") GROUP BY url ORDER BY MAX(w) DESC LIMIT ?",
            (like, like, like, like, limit, limit)).fetchall()

    def import_history(self, rows):
        """rows: (url, title, unix_time, visits). Existing entries are kept."""
        n = 0
        for url, title, last, visits in rows:
            cur = self.db.execute(
                "INSERT OR IGNORE INTO history(url,title,last,visits) VALUES(?,?,?,?)",
                (url, title or url, int(last), int(visits or 1)))
            n += cur.rowcount
        self.db.commit()
        return n

    def delete_history(self, url):
        self.db.execute("DELETE FROM history WHERE url=?", (url,))
        checkpoint(self.db)              # nothing of it left in the -wal file

    def clear_history(self, since=None):
        """Delete the history: all of it, or (since, seconds) the pages seen
        since then, whose addresses are returned (1.1.25: History → Clear
        recent history…). The downloads list is history too (1.1.25): all of
        it, or the downloads of that time."""
        if since is None:
            self.db.execute("DELETE FROM history")
            self.db.execute("DELETE FROM downloads")
            checkpoint(self.db)
            return None
        since = int(since)
        urls = [u for (u,) in self.db.execute("SELECT url FROM history WHERE last >= ?", (since,))]
        self.db.execute("DELETE FROM history WHERE last >= ?", (since,))
        self.db.execute("DELETE FROM downloads WHERE time >= ?", (since,))
        checkpoint(self.db)
        return urls

    def expire_history(self, before):
        """Delete the pages last seen before `before` (seconds) and the
        downloads of that time: the history kept for a chosen time only
        (Settings -> Privacy, "Keep the history"). Returns their addresses."""
        before = int(before)
        urls = [u for (u,) in self.db.execute("SELECT url FROM history WHERE last < ?", (before,))]
        n = self.db.execute("SELECT COUNT(*) FROM downloads WHERE time < ?", (before,)).fetchone()[0]
        if urls or n:
            self.db.execute("DELETE FROM history WHERE last < ?", (before,))
            self.db.execute("DELETE FROM downloads WHERE time < ?", (before,))
            checkpoint(self.db)              # nothing of them left in the -wal file
        return urls

    # --- the downloads list (1.1.25, downloadlist.py) ---------------------
    def downloads(self, limit=50):
        """[(name, path, url, size, state, time, host, note)], the newest first."""
        return self.db.execute(
            "SELECT name,path,url,size,state,time,host,note FROM downloads ORDER BY id DESC LIMIT ?",
            (int(limit),)).fetchall()

    def set_downloads(self, rows):
        """The list as it is now (rows: the newest first), in place of the one written before."""
        self.db.execute("DELETE FROM downloads")
        self.db.executemany(
            "INSERT INTO downloads(name,path,url,size,state,time,host,note) VALUES(?,?,?,?,?,?,?,?)",
            [tuple(r) for r in reversed(list(rows))])
        self.commit_soon()

    def clear_downloads(self):
        self.db.execute("DELETE FROM downloads")
        checkpoint(self.db)                            # nothing of it left in the -wal file

    # --- bookmarks ---------------------------------------------------
    def add_bookmark(self, url, title, folder=""):
        self.db.execute(
            "INSERT INTO bookmarks(url,title,folder,added) VALUES(?,?,?,?) "
            "ON CONFLICT(url) DO UPDATE SET title=excluded.title, folder=excluded.folder",
            (url, title or url, folder, int(time.time())))
        self.db.commit()

    def remove_bookmark(self, url):
        self.db.execute("DELETE FROM bookmarks WHERE url=?", (url,))
        self.db.commit()

    def is_bookmarked(self, url):
        return self.db.execute(
            "SELECT 1 FROM bookmarks WHERE url=?", (url,)).fetchone() is not None

    def bookmarks(self):
        return self.db.execute(
            "SELECT url,title,folder FROM bookmarks ORDER BY folder, id").fetchall()

    # --- the encrypted sync (sync.py, 1.2.0) ---------------------------
    def sync_values(self):
        """{"bookmarks": {url: [title, folder]}, "history": {url: [title, last, visits]}}."""
        return {"bookmarks": {u: [t or u, f or ""] for u, t, f in self.bookmarks()},
                "history": {u: [t or u, int(last or 0), int(n or 1)] for u, t, last, n in
                            self.db.execute("SELECT url,title,last,visits FROM history")}}

    def apply_sync(self, bookmarks=None, history=None):
        """The changes of the other computers: each a pair ({url: value} to write, [urls] to delete)."""
        if bookmarks:
            put, gone = bookmarks
            self.db.executemany(
                "INSERT INTO bookmarks(url,title,folder,added) VALUES(?,?,?,?) "
                "ON CONFLICT(url) DO UPDATE SET title=excluded.title, folder=excluded.folder",
                [(u, v[0], v[1], int(time.time())) for u, v in put.items()])
            self.db.executemany("DELETE FROM bookmarks WHERE url=?", [(u,) for u in gone])
        if history:
            put, gone = history
            self.db.executemany("INSERT OR REPLACE INTO history(url,title,last,visits) VALUES(?,?,?,?)",
                                [(u, v[0], int(v[1]), int(v[2])) for u, v in put.items()])
            self.db.executemany("DELETE FROM history WHERE url=?", [(u,) for u in gone])
        checkpoint(self.db)              # nothing of what was deleted left in the -wal file

    def export_bookmarks_html(self):
        out = ["<!DOCTYPE NETSCAPE-Bookmark-file-1>",
               '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
               "<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1><DL><p>"]
        for url, title, _folder in self.bookmarks():
            t = (title or url).replace("&", "&amp;").replace("<", "&lt;")
            out.append('<DT><A HREF="%s">%s</A>' % (url.replace('"', "%22"), t))
        out.append("</DL><p>")
        return "\n".join(out)

    def import_bookmarks_html(self, text):
        import re
        n = 0
        for m in re.finditer(r'<A[^>]*HREF="([^"]+)"[^>]*>(.*?)</A>', text, re.I | re.S):
            self.add_bookmark(m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip())
            n += 1
        return n
