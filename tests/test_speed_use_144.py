"""Faster while I.K.E. is used, without less of anything (1.1.44,
docs/review/tests-and-performance.md, "1.1.44, while it is used").

The history is kept for ever unless the user chooses otherwise, so what reads
all of it on the interface's thread grows with the years:

- the address bar's suggestions grouped and sorted every page that matched
  the letters typed; the history now gives only its first few, the most
  visited (the last seen first among those visited as often);
- the broom's panel read the whole history once for each other site of the
  page; it reads it once for all of them, with the same answer;
- a toolbar button's panel was refreshed twice each time it opened (the
  broom's counted the site's data twice).
"""

import sqlite3
import sys
import threading
import types
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from conftest import APP

sys.path.insert(0, str(APP))


def _storage(tmp_path):
    from ike import storage
    return storage.Storage(tmp_path / "ike.sqlite")


def _suggest_before(db, text, limit=6):
    """The suggestions as they were asked for until 1.1.43."""
    like = "%" + text.replace("%", "") + "%"
    return db.execute(
        "SELECT url,title FROM ("
        " SELECT url,title,1000000 AS w FROM bookmarks WHERE url LIKE ? OR title LIKE ?"
        " UNION ALL"
        " SELECT url,title,visits AS w FROM history WHERE url LIKE ? OR title LIKE ?"
        ") GROUP BY url ORDER BY MAX(w) DESC LIMIT ?",
        (like, like, like, like, limit)).fetchall()


def test_the_suggestions_are_the_same_pages(tmp_path):
    """Pages each visited a different number of times, some of them bookmarks: the same
    suggestions in the same order as before, whatever is typed."""
    st = _storage(tmp_path)
    rows = [("https://site%d.example/page/%d" % (i % 7, i), "Title %d of the news" % i, 1_700_000_000 + i, 1 + i)
            for i in range(300)]
    assert st.import_history(rows) == 300
    st.add_bookmark("https://site3.example/page/10", "A bookmark of mine")          # in the history too
    st.add_bookmark("https://kept.example/", "News kept")
    st.add_bookmark("https://site5.example/page/299", "The most visited, kept")
    for text in ("site", "news", "site3", "page/1", "kept", "mine", "title 29", "nothing-like-this", "e", "29"):
        assert st.suggest(text) == _suggest_before(st.db, text), text
        for limit in (1, 2, 3, 8):
            assert st.suggest(text, limit) == _suggest_before(st.db, text, limit), (text, limit)
    # the bookmarks first, with the title the user gave them
    assert sorted(st.suggest("site")[:2]) == [("https://site3.example/page/10", "A bookmark of mine"),
                                              ("https://site5.example/page/299", "The most visited, kept")]
    assert st.suggest("site")[2] == ("https://site4.example/page/298", "Title 298 of the news")
    # "%" typed is no wildcard, as before
    assert st.suggest("%%") == _suggest_before(st.db, "%%")


def test_among_pages_visited_as_often_the_last_seen_comes_first(tmp_path):
    st = _storage(tmp_path)
    st.import_history([("https://a.example/%d" % i, "Page %d" % i, 1_700_000_000 + i, 3) for i in range(40)]
                      + [("https://a.example/top", "Top", 1_600_000_000, 9)])
    assert [u for u, _t in st.suggest("a.example")] == ["https://a.example/top"] + [
        "https://a.example/%d" % i for i in (39, 38, 37, 36, 35)]


def _steps(db, fn):
    """How many steps SQLite's machine takes for fn()."""
    n = [0]

    def tick():
        n[0] += 1
        return 0
    db.set_progress_handler(tick, 100)
    try:
        fn()
    finally:
        db.set_progress_handler(None, 0)
    return n[0]


def test_a_few_letters_no_longer_sort_the_whole_history(tmp_path, slower):
    """Two letters that most addresses hold: every page that matched was grouped and
    sorted (58 ms with 100,000 pages, on the interface's thread). Counted in the steps of
    SQLite's machine, which do not depend on the computer."""
    st = _storage(tmp_path)
    st.import_history([("https://site%d.example/page/%d" % (i % 90, i), "Title %d" % i, 1_700_000_000 + i, 1 + i % 9)
                       for i in range(20_000)])
    before = _steps(st.db, lambda: _suggest_before(st.db, "ex"))
    now = _steps(st.db, lambda: st.suggest("ex"))
    slower("history search, SQLite steps against half the old way's", now, before / 2)
    # and never more work than before when nothing, or little, matches
    for text in ("zzzz", "page/1999"):
        slower("history search for %r, SQLite steps" % text, _steps(st.db, lambda t=text: st.suggest(t)),
               _steps(st.db, lambda t=text: _suggest_before(st.db, t)) * 1.1)


AWKWARD = ["https://site.example/dl", "https://dl.site.example/get", "https://a_b.example/x",
           "https://other.org/?u=https://hidden.example/", "http://[::1]/x", "https://UPPER.Example/p",
           "https://bad[host/x", "https://sub.deep.site2.example:8080/y", "https://user:pw@login.example/",
           "https://xn--bcher-kva.example/", "file:///home/x/site3.example/index.html",
           "https://b.example?next=/site4.example/", "https://100%.example/", "https://back\\slash.example/"]
SITES = ["site.example", "ite.example", "site.exampl", "e.example", "a_b.example", "a%b.example", "axb.example", "",
         "hidden.example", "other.org", "::1", "upper.example", "Site.Example.", "site2.example",
         "deep.site2.example", "x.site2.example", "example", "login.example", "pw", "xn--bcher-kva.example",
         "site3.example", "site4.example", "b.example", "100%.example", "back\\slash.example", "never.example", None]


def test_the_sites_visited_among_many_are_those_found_one_by_one(tmp_path):
    st = _storage(tmp_path)
    for url in AWKWARD:
        st.add_visit(url, "t")
    one_by_one = {s for s in SITES if st.visited_before(s)}
    assert {"site.example", "a_b.example", "other.org", "upper.example", "Site.Example.", "site2.example",
            "deep.site2.example", "example", "login.example", "b.example"} <= one_by_one
    assert not {"ite.example", "site.exampl", "e.example", "a%b.example", "axb.example", "", None, "hidden.example",
                "x.site2.example", "pw", "site3.example", "site4.example", "never.example"} & one_by_one
    for group in (1, 2, 3, 5, 40):
        assert st.visited_among(SITES, group=group) == one_by_one, group
    assert st.visited_among([]) == set() and st.visited_among(["", None]) == set()
    # a site with many pages in the history hides no other
    st.import_history([("https://site.example/p/%d" % i, "t", 1_700_000_000 + i, 1) for i in range(500)])
    st.add_visit("https://zz.late.example/", "t")
    assert st.visited_among(["site.example", "late.example", "never.example"]) == {"site.example", "late.example"}


def _reads(db, fn):
    """The statements fn() gives the database."""
    seen = []
    db.set_trace_callback(seen.append)
    try:
        fn()
    finally:
        db.set_trace_callback(None)
    return [s for s in seen if s.lstrip().upper().startswith("SELECT")]


def test_the_other_sites_of_a_page_read_the_history_once(tmp_path):
    """The broom's panel: the other sites a page loaded that the user never opened himself.
    The same list as before, with one reading of the history instead of one for each site."""
    from ike.window import BrowserWindow
    st = _storage(tmp_path)
    for url in ("https://video.example/watch", "https://www.login.example/", "https://shop.example/"):
        st.add_visit(url, "t")
    others = {"video.example", "login.example", "shop.example", "bounced.example"} | {
        "tracker%d.example" % i for i in range(12)}
    win = types.SimpleNamespace(app=types.SimpleNamespace(
        shields=types.SimpleNamespace(page_sites={"shop.example": others}),
        storage=st, config={"bounce_used": {"bounced.example": 1}}))
    found = []
    reads = _reads(st.db, lambda: found.extend(BrowserWindow.tracker_sites(win, "shop.example")))
    assert found == sorted("tracker%d.example" % i for i in range(12))
    assert len(reads) == 1, reads
    # as it was found until 1.1.43
    was = [o for o in sorted(others) if not (o == "shop.example" or st.visited_before(o) or o in win.app.config["bounce_used"])]
    assert found == was
    # a page that loaded nothing from elsewhere: the history is not read at all
    assert _reads(st.db, lambda: BrowserWindow.tracker_sites(win, "alone.example")) == []
    assert BrowserWindow.tracker_sites(win, "alone.example") == []


def test_the_history_file_is_the_same(tmp_path):
    """Nothing new is kept: no table, no index, no column."""
    _storage(tmp_path).db.close()
    db = sqlite3.connect(tmp_path / "ike.sqlite")
    names = sorted(n for (n,) in db.execute("SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"))
    assert names == ["bookmarks", "downloads", "history", "history_last", "history_visits"]


class _Shop(BaseHTTPRequestHandler):
    def do_GET(self):
        body = (b"<!doctype html><title>shop</title><p>shop</p>"
                b"<script>document.cookie='a=1';localStorage.setItem('x','1')</script>")
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


PANELS = r'''
import os
from PyQt6.QtCore import QUrl
from ike import cleanpanel

calls = {"refresh": 0, "contents": 0}
refresh = cleanpanel.CleanPanel.refresh
def counted(self):
    calls["refresh"] += 1
    return refresh(self)
cleanpanel.CleanPanel.refresh = counted

def steps(ike, qapp, out):
    win = ike.windows[0]
    view = win.current_view()
    done = {}
    view.page().loadFinished.connect(lambda ok: done.setdefault("ok", ok))
    view.load(QUrl(os.environ["IKE_T_URL"]))
    while "ok" not in done:
        yield 20
    yield 500
    contents = win.site_contents
    def site_contents(*a, **k):
        calls["contents"] += 1
        return contents(*a, **k)
    win.site_contents = site_contents
    seen = []
    for _ in range(2):
        menu = win.show_clean_panel()
        yield 1200
        _menu, panel = win.panel_of("clean")
        seen.append([calls["refresh"], calls["contents"], menu.isVisible(), panel.host.text(),
                     panel.pills["cookies"].text(), panel.pills["storage"].text(), menu.width() > 100])
        menu.hide()
        yield 400
    out["opened"] = seen
    # the menu shown any other way still shows the panel as things are now
    menu.aboutToShow.emit()
    yield 300
    out["shown_otherwise"] = [calls["refresh"], calls["contents"]]
    # and so does another panel
    zoom = win._show_panel("zoom", win._zoom_factory) if hasattr(win, "_zoom_factory") else None
    yield 300
    out["zoom"] = zoom is not None and zoom.isVisible()
    if zoom is not None:
        zoom.hide()
'''


def test_a_panel_is_refreshed_once_each_time_it_opens(run_ike):
    """In the real browser: the broom's panel opened twice counts the site's data once each
    time (twice each until 1.1.43), and shows the same."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Shop)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        out = run_ike(PANELS, env={"IKE_T_URL": "http://127.0.0.1:%d/" % server.server_address[1]}, timeout=120)
    finally:
        server.shutdown()
    first, second = out["opened"]
    assert first[:2] == [1, 1] and second[:2] == [2, 2], out["opened"]
    for row in (first, second):
        assert row[2:] == [True, "127.0.0.1", "1", "1", True], row
    assert out["shown_otherwise"] == [3, 3], out
    assert out["zoom"] is True
