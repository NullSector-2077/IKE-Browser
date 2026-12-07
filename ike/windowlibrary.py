"""The browser window's library: the bookmark of the page, the history, bookmarks and recently closed
tabs in their menus, and the bookmarks bar's contents (a part of BrowserWindow, window.py)."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QStyle

from . import polish
from .i18n import T
from .windowparts import _now, history_day, history_day_name, plain_icon, site_name


class WindowLibrary:
    """Bookmarks, history and closed tabs of BrowserWindow."""

    CLOSED_SHOWN = 10        # the closed tabs listed under History → Recently closed tabs

    # ------------------------------------------------------------------
    # bookmarks / history menus
    # ------------------------------------------------------------------
    def toggle_bookmark(self):
        v = self.current_view()
        if not v or v.url().scheme() == "ike":
            return
        url = v.url().toString()
        st = self.app.storage
        added = not st.is_bookmarked(url)
        if added:
            st.add_bookmark(url, v.title())
        else:
            st.remove_bookmark(url)
        self.app.refresh_windows()
        self.sync_urlbar()
        if added:          # the star fills with a small pop (1.1.9); CE-L: a circuit closes round it
            polish.pop_in(self, "star", self.act_tb_bookmark.icon(), self.app.config, self.act_tb_bookmark.setIcon)
            from .cybereffects import play
            play(self.nav.widgetForAction(self.act_tb_bookmark), self.app.config, "L")
            self.osd(T("Bookmark added"), "bookmark-new")

    def site_icon(self, url, fetch=False):
        """Stored icon of the site, or the generic globe."""
        fav = self.app.favicons
        ic = fav.icon(url)
        if ic.isNull():
            if fetch and not self.private:
                fav.fetch(url)
            return plain_icon(("globe", "web-browser-symbolic"), QStyle.StandardPixmap.SP_FileIcon)
        return ic

    HISTORY_SHOWN = 15       # the pages listed under History

    TITLE_ROOM = 290         # px: a page's title in History, shortened in its middle beyond it (1.1.25)

    def _open_action(self, menu, url, title, site=False):
        """An entry that opens url. site (History, 1.1.25): the title shortened
        in its middle to TITLE_ROOM px and the site on the right, dimmed (in the
        column of the shortcuts, so every desktop style puts it there)."""
        if site:
            label = menu.fontMetrics().elidedText(title or url, Qt.TextElideMode.ElideMiddle, self.TITLE_ROOM)
            label = label.replace("&", "&&")
            host = site_name(url)
            if host:
                label += "\t" + host
        else:
            label = (title or url).replace("&", "&&")
            label = label if len(label) < 60 else label[:59] + "…"
        a = menu.addAction(self.site_icon(url), label)
        a.setToolTip(url)
        a.setStatusTip(url)
        a.triggered.connect(lambda _c=False, u=url: self.navigate(u))
        return a

    def _fill_history(self, m=None):
        """History (the menu bar's and the ☰ menu's): going back and forward,
        the closed tabs, then the last pages under the day they were seen
        (Today, Yesterday, This week, Earlier: 1.1.25), then all the history
        and "Clear recent history…"."""
        m = m or self.m_history
        m.clear()
        m.addAction(self.act_back)
        m.addAction(self.act_fwd)
        m.addAction(self.act_home)
        m.addAction(self.act_reopen)
        m.addMenu(self.m_closed)
        self.m_closed.menuAction().setEnabled(bool(self.closed_tabs))
        now = _now()
        day = None
        for url, title, last in self.app.storage.history(limit=self.HISTORY_SHOWN):
            d = history_day(last, now)
            if d != day:
                m.addSection(history_day_name(d))
                day = d
            self._open_action(m, url, title, site=True)
        m.addSeparator()
        m.addAction(self.act_history)
        m.addAction(self.act_clear_recent)

    def _fill_bookmarks(self, m=None):
        m = m or self.m_bookmarks
        m.clear()
        m.addAction(self.act_bookmark)
        m.addAction(self.act_bookmarks)
        m.addAction(self.act_bookbar)
        m.addSeparator()
        for url, title, _folder in self.app.storage.bookmarks()[:40]:
            self._open_action(m, url, title)

    # ☰ → Bookmarks and history (1.1.30): as many pages and closed tabs as the
    # menu bar's History (the ☰ menu's History of before), and the first bookmarks
    # (all of them: the menu bar's Bookmarks, the bookmarks bar, Manage bookmarks)
    LIBRARY_PAGES = HISTORY_SHOWN

    LIBRARY_MARKS = 20

    LIBRARY_CLOSED = CLOSED_SHOWN

    def _fill_library(self, m):
        """☰ → Bookmarks and history (1.1.30, the owner's categories): what
        History and Bookmarks of the menu bar hold, in one menu with no menu
        inside it: the commands, then the pages visited last, the tabs
        closed last and the first bookmarks, each under its name."""
        for a in (self.act_back, self.act_fwd, self.act_home):
            m.addAction(a)
        m.addSeparator()
        for a in (self.act_bookmark, self.act_bookmarks, self.act_bookbar):
            m.addAction(a)
        m.addSeparator()
        for a in (self.act_history, self.act_clear_recent):        # (Reopen: ☰ → Tabs and windows)
            m.addAction(a)
        pages = self.app.storage.history(limit=self.LIBRARY_PAGES)
        if pages:
            m.addSection(T("Recently visited"))
            for url, title, _last in pages:
                self._open_action(m, url, title, site=True)
        n = len(self.closed_tabs)
        if n:
            m.addSection(T("Recently closed tabs"))
            for i in range(n - 1, max(-1, n - 1 - self.LIBRARY_CLOSED), -1):
                url, title = self.closed_tabs[i]
                a = self._open_action(m, url, title, site=True)
                a.triggered.disconnect()
                a.triggered.connect(lambda _c=False, u=url: self._reopen_url(u))
        marks = self.app.storage.bookmarks()[:self.LIBRARY_MARKS]
        if marks:
            m.addSection(T("Bookmarks"))
            for url, title, _folder in marks:
                self._open_action(m, url, title)

    def _fill_bookbar(self):
        if self.app.config["bookmarks_bar"] == "never":
            self.bookbar.set_marks([], self.navigate)
            return
        marks = self.app.storage.bookmarks()
        self.bookbar.set_marks(
            [(self.site_icon(url, fetch=True), title or url, url) for url, title, _folder in marks[:200]],
            self.navigate, T("Bookmarks you add with Ctrl+D appear here"))
