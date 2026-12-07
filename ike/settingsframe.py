"""The frame of I.K.E.'s Settings: the list of entries in areas, the tabs of an entry made of several pages, the
stack of pages, the search for an option, the shared builders of a page and its boxes, and apply (OK and
Apply) that runs every page's step (a part of SettingsDialog, settingsdialog.py)."""

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QFontMetrics
from PyQt6.QtWidgets import QComboBox, QFormLayout, QFrame, QGroupBox, QLabel, QListWidgetItem, QVBoxLayout, QWidget

from .dialogs import Note, _align_forms, _Marks, _NavDelegate, _search_targets, fold
from .i18n import T


class SettingsFrame:
    """The frame of SettingsDialog: its list, tabs, page stack, option search and apply."""

    WIDE_COMBO = 300      # px: a combo box with an entry wider than this is narrowed (_narrow)

    # 1.1.48 (the owner's scheme, after a study of how the most widespread browsers order theirs):
    # twelve entries in four areas, each area with its name in the list (area_names). The names of
    # the entries and pages are what open_settings(page) takes. (key, its entries)
    AREAS = (("basics", ("general", "language")),
             ("browsing", ("appearance", "newtab", "search", "sites", "tabs")),
             ("privacy", ("protection",)),
             ("system", ("downloads", "updates", "system", "extensions")))

    ENTRIES = [e for _k, entries in AREAS for e in entries]

    # an entry made of several pages, shown as tabs of its page: {entry: its pages, in order}
    SECTIONS = {"protection": ("level", "blocker", "privacy", "passwords", "permissions")}

    # every page, in the order of the list (an entry's own page, or its tabs); SECTIONS.get as
    # map's function: a class's names cannot be read inside a comprehension of its body
    PAGES = [p for pages in map(SECTIONS.get, ENTRIES, [(e,) for e in ENTRIES]) for p in pages]

    # the names of earlier versions, and other words for a page, still open it; an extension's name
    # opens the page that holds its switch
    ALIASES = {"components": "extensions", "userscripts": "extensions", "translation": "language",
               "toolbar": "appearance", "dark": "extensions", "media": "sites", "adblock": "blocker",
               "filters": "blocker", "cookies": "privacy", "desktop": "system", "performance": "system",
               "consent": "extensions", "videoads": "blocker", "containers": "privacy", "weather": "newtab",
               "translate": "language", "plasma": "system", "split": "tabs", "pip": "sites",
               "watcher": "sites", "resources": "sites", "commandbar": "general", "autoscroll": "general",
               "middleclick": "general"}

    @staticmethod
    def page_names():
        """{entry or page: its name in the list or on its tab} (also used by the command bar)."""
        return {"general": T("General"), "language": T("Language and translation"),
                "appearance": T("Appearance"), "newtab": T("New tab page"), "search": T("Search"),
                "sites": T("Web pages"), "tabs": T("Tabs and windows"),
                "protection": T("Protection"), "level": T("Level"), "blocker": T("Ads and trackers"),
                "privacy": T("Privacy and data"), "passwords": T("Passwords"),
                "permissions": T("Site permissions"),
                "downloads": T("Downloads"), "updates": T("Updates"), "system": T("System"),
                "extensions": T("Extensions")}

    @classmethod
    def area_names(cls):
        """{area: its name} (1.1.30)."""
        names = {"basics": T("Basics"), "browsing": T("Appearance and browsing"),
                 "privacy": T("Privacy and security"), "system": T("System and extensions")}
        return {key: names[key] for key, _p in cls.AREAS}

    @classmethod
    def area_of(cls, entry):
        return next(key for key, entries in cls.AREAS if entry in entries)

    @classmethod
    def pages_of(cls, entry):
        """The pages of an entry of the list: its tabs, or its own page."""
        return cls.SECTIONS.get(entry, (entry,))

    @classmethod
    def entry_of(cls, page):
        """The entry of the list that shows a page."""
        return next(e for e in cls.ENTRIES if page in cls.pages_of(e))

    def _build_pages(self, column):
        """The list's entries, the tabs of an entry made of several pages, and every page, each in
        its own scrolling area of the stack (in the order of PAGES), in column."""
        from PyQt6.QtWidgets import QScrollArea

        from .icons import coloured, themed
        names = self.page_names()
        sections = self._sections()
        areas = self.area_names()
        widest = 0
        for key in self.ENTRIES:
            _build, icons, about = sections[key]
            with coloured():              # the one list that keeps Breeze's coloured icons (1.1.38)
                item = QListWidgetItem(themed(icons), names[key])
            item.setToolTip(about)
            item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, areas[self.area_of(key)] + ": " + about)
            self.nav.addItem(item)
            widest = max(widest, self.nav.fontMetrics().horizontalAdvance(names[key]))
        self._bars = {entry: self._section_bar(pages, names, sections) for entry, pages in self.SECTIONS.items()}
        for bar in self._bars.values():
            column.addWidget(bar)
        column.addWidget(self.stack, 1)
        for key in self.PAGES:
            build, _icons, about = sections[key]
            area = QScrollArea(self)          # a long page scrolls instead of stretching the window
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.Shape.NoFrame)
            page_widget = self._page(names[key], about, build())
            _align_forms(page_widget)
            area.setWidget(page_widget)
            self.stack.addWidget(area)
        head = QFontMetrics(_NavDelegate.head_font(self.nav.font()))
        widest_area = max(head.horizontalAdvance(n) for n in areas.values())
        self.nav.setFixedWidth(max(widest + 28 + 46, widest_area + 30))
        self._mark_areas()

    def _section_bar(self, pages, names, sections):
        """The tabs of an entry made of several pages (1.1.48, Protection's five), above its pages;
        shown while the entry is."""
        from PyQt6.QtWidgets import QTabBar

        from .icons import coloured, themed
        bar = QTabBar(self)
        bar.setObjectName("ike_settings_sections")
        bar.setDocumentMode(True)
        bar.setExpanding(False)
        for key in pages:
            with coloured():
                i = bar.addTab(themed(sections[key][1]), names[key])
            bar.setTabData(i, key)
            bar.setTabToolTip(i, sections[key][2])
        bar.currentChanged.connect(lambda i, b=bar: self._section_chosen(b, i))
        bar.hide()
        return bar

    def _sections(self):
        """{entry or page: (its builder, icon names, what it holds in one sentence)}."""
        from .ikeextensions import BY_ID
        return {
            "general": (self._general, ("configure", "preferences-system"),
                        T("What I.K.E. opens when it starts, your home page, how links of other programs "
                          "open, mouse gestures, the command bar and automatic scrolling.")),
            "language": (self._language, ("preferences-desktop-locale", "globe"),
                         T("The language of I.K.E., the languages websites are asked for, and the "
                           "translation of pages.")),
            "appearance": (self._appearance, ("preferences-desktop-theme", "preferences-desktop"),
                           T("Colours and icons of I.K.E., the window's bars and the toolbar's buttons.")),
            "newtab": (self._newtab_page, ("tab-new", "document-new"),
                       T("What the page of a new tab shows: tiles, clock, weather and a photo.")),
            "search": (self._search, ("edit-find", "system-search"),
                       T("The search engines of the address bar and of the new tab page.")),
            "sites": (self._sites, ("internet-web-browser", "applications-internet", "text-html", "view-readermode"),
                      T("How pages are shown: their size, sound and videos, the pages you watch for "
                        "changes and what each site uses.")),
            "tabs": (self._tabs, ("tab-duplicate", "window-duplicate", "tab-new"),
                     T("Where the tabs are, split view, and how windows open.")),
            "protection": (None, ("security-high", "preferences-security"),
                           T("How much I.K.E. protects you: the level, what it blocks, your data, your "
                             "passwords and what sites may use.")),
            "level": (self._level, ("security-high", "preferences-security"),
                      T("How much I.K.E. protects you: the level, the connections and the warnings.")),
            "blocker": (self._blocker, ("preferences-web-browser-adblock", "edit-delete-shred", "process-stop",
                                     "security-medium"),
                        T("The ad and tracker blocker, its filter lists, your own rules and the ads "
                          "inside videos.")),
            "privacy": (self._privacy, ("preferences-web-browser-cookies", "view-private", "preferences-system-privacy"),
                        T("Encrypted DNS, containers and the data kept on this computer.")),
            # the icon theme's own picture of a password (the owner: "non uscire dal tema")
            "passwords": (self._passwords, ("dialog-password", "password-copy", "object-locked"),
                          T(BY_ID["passwords"].description)),
            # a camera, the first thing a site asks for (1.1.45, the owner: not the padlock of Passwords)
            "permissions": (self._permissions, ("camera-web", "camera-photo"),
                            T("What sites may use: camera, microphone, location, notifications and more.")),
            "downloads": (self._downloads, ("download", "folder-download"),
                          T("Where downloaded files are saved.")),
            "updates": (self._updates, ("system-software-update", "view-refresh"),
                        T("Checked once a day. Every update is verified with a digital signature before "
                          "it is installed.")),
            "system": (self._system, ("computer", "preferences-system", "window-new"),
                       T("How I.K.E. works with your computer: the desktop, speed and memory.")),
            "extensions": (self._extensions, ("preferences-plugin", "application-x-addon"),
                           T("Dark mode for pages, cookie banners, your user scripts and extensions in "
                             "Chrome format.")),
        }

    def show_page(self, page):
        """Go to an entry or a page by its name (an earlier version's name too, another word for it,
        an extension's name); an entry made of several pages opens on the first; unknown: the first."""
        page = self.pages_of(self.ALIASES.get(page, page))[0]
        page = page if page in self.PAGES else self.PAGES[0]
        entry = self.entry_of(page)
        bar = self._bars.get(entry)
        if bar is not None:
            bar.setCurrentIndex(self.pages_of(entry).index(page))
        row = self.ENTRIES.index(entry)
        if self.nav.currentRow() != row:
            self.nav.setCurrentRow(row)
        else:
            self._entry_chosen(row)

    def _entry_chosen(self, row):
        """An entry of the list chosen: its page, or the page of the tab chosen in it."""
        entry = self.ENTRIES[row]
        for key, bar in self._bars.items():
            bar.setVisible(key == entry)
        bar = self._bars.get(entry)
        self._show_page(self.PAGES.index(bar.tabData(bar.currentIndex()) if bar is not None else entry))

    def _section_chosen(self, bar, index):
        """A tab of an entry made of several pages chosen (a click, or the search hiding the tab in
        view): its page, while that entry is the one in view."""
        if index >= 0 and self._bars.get(self.ENTRIES[self.nav.currentRow()]) is bar:
            self._show_page(self.PAGES.index(bar.tabData(index)))

    @staticmethod
    def _page(title, about, content):
        """A page: its name, one sentence saying what it holds, then its options."""
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(12, 6, 12, 6)
        head = QLabel(title)
        head.setObjectName("ike_page_title")
        f = head.font()
        f.setBold(True)
        if f.pointSizeF() > 0:
            f.setPointSizeF(f.pointSizeF() * 1.3)
        head.setFont(f)
        lay.addWidget(head)
        if content.layout() is not None:
            content.layout().setContentsMargins(0, 4, 0, 0)
        sub = Note(about)
        sub.setObjectName("ike_page_about")
        lay.addWidget(sub)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        lay.addWidget(line)
        lay.addWidget(content, 1)
        return w

    @staticmethod
    def _group(title):
        """A titled box of options inside a page, and its form."""
        box = QGroupBox(title)
        form = QFormLayout(box)
        return box, form

    def _show_page(self, row):
        """Another page of the Settings: it comes in with a short fade (polish.py)."""
        from . import effects, polish
        if (row != self.stack.currentIndex() and self.isVisible()
                and polish.part("settings_fade")):
            effects.cross_fade([self.stack], self.cfg, ms=150)
        self.stack.setCurrentIndex(row)
        marks = self._marks.get(row)
        if marks is not None and marks.targets:
            QTimer.singleShot(0, lambda m=marks, r=row: self._reveal(r, m))

    def find_options(self, text=None):
        """Keep the entries and tabs whose pages have the words typed (in their names, options,
        explanations or choices) and mark those options; nothing typed: all.
        Returns {page: number of options found}."""
        query = fold(self.search.text() if text is None else text)
        names, areas = self.page_names(), self.area_names()
        found = {}
        for row, key in enumerate(self.PAGES):
            page = self.stack.widget(row).widget()
            targets = _search_targets(page, query) if query else []
            entry = self.entry_of(key)
            in_name = bool(query) and any(query in fold(n) for n in (names[key], names[entry],
                                                                     areas[self.area_of(entry)]))
            marks = self._marks.get(row)
            if marks is None and targets:
                marks = self._marks[row] = _Marks(page)
            if marks is not None:
                marks.show_targets(targets)
            if targets or in_name:
                found[key] = len(targets)
        nothing = bool(query) and not found
        shown = set(found) if query and not nothing else set(self.PAGES)
        for row, entry in enumerate(self.ENTRIES):
            self.nav.item(row).setHidden(not shown.intersection(self.pages_of(entry)))
        for bar in self._bars.values():
            for i in range(bar.count()):
                bar.setTabVisible(i, bar.tabData(i) in shown)
        self._mark_areas()
        self.search_none.setVisible(nothing)
        if found and self.PAGES[self.stack.currentIndex()] not in found:
            self.show_page(next(p for p in self.PAGES if p in found))
        elif found:
            self._show_page(self.stack.currentIndex())
        return found

    def _mark_areas(self):
        """Each area's name over the first of its entries the list shows."""
        names = self.area_names()
        seen = set()
        for row, key in enumerate(self.ENTRIES):
            item = self.nav.item(row)
            area = self.area_of(key)
            first = not item.isHidden() and area not in seen
            if first:
                seen.add(area)
            want = names[area] if first else None
            if item.data(_NavDelegate.AREA) != want:
                item.setData(_NavDelegate.AREA, want)
        self.nav.doItemsLayout()

    def _reveal(self, row, marks):
        """Scroll the page to its first option found."""
        if not marks.targets or self.stack.currentIndex() != row:
            return
        area = self.stack.widget(row)
        r = marks.rects()
        if r:
            top = min(x.top() for x in r)
            bar = area.verticalScrollBar()
            if top < bar.value() or top > bar.value() + area.viewport().height() - 40:
                bar.setValue(max(0, top - 20))

    @staticmethod
    def _whole_list(combo):
        """The open list of a narrowed combo box as wide as its longest entry
        (some styles open it only as wide as the box)."""
        view = combo.view()
        bar = view.verticalScrollBar().sizeHint().width()
        view.setMinimumWidth(min(view.sizeHintForColumn(0) + bar + 8, 900))

    @staticmethod
    def _narrow(combo):
        """A combo box with long entries must not make the page wider than the window."""
        combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(16)
        # Qt keeps a minimum size it worked out before (from the longest
        # entry) after the policy changes: the narrow one is set as the minimum
        combo.setMinimumWidth(combo.sizeHint().width())
        combo.setProperty("ike_elides", True)      # its entry may be cut short; its list shows it whole

    # --- apply -------------------------------------------------------
    def apply(self):
        """OK and Apply: every page's choices into the settings, in the order of the pages; the
        settings saved; then what changed is shown (themes, the new tab pages, the extensions)."""
        cfg = self.cfg
        self._apply_general()
        look, page_look = self._looks(), self._newtab_look()
        self._apply_appearance(look)
        switched = self._apply_extensions()
        self._apply_window()
        self._apply_dark()
        theme_was = self._apply_search()
        self._apply_protection()
        self._apply_tabs_and_system()
        self._apply_newtab()
        cfg["download_dir"] = self.dl_dir.text().strip()
        cfg["ask_download_location"] = self.dl_ask.isChecked()
        bg_look = self._apply_background()
        from . import ikeextensions, newtabbg
        cfg.save()
        self.app.settings_changed()
        if theme_was != cfg["search_theme"]:
            self.app.search_theme_changed()
        if switched:
            ikeextensions.changed(self.app, switched, settings_applied=True)
        if bg_look != newtabbg.style(cfg) or page_look != self._newtab_look():
            self.app.reload_newtabs()
