"""Right-click menu of web pages, built by I.K.E. itself."""

from PyQt6.QtCore import QTimer, QUrl
from PyQt6.QtGui import QAction, QGuiApplication, QIcon
from PyQt6.QtWebEngineCore import QWebEngineContextMenuRequest as Req
from PyQt6.QtWebEngineCore import QWebEnginePage
from PyQt6.QtWidgets import QMenu

from . import handoff
from .i18n import T

WA = QWebEnginePage.WebAction


def _ic(name):
    from .icons import themed
    return themed(name)


def clean_link(url):
    """The address without its tracking parameters (shields.strip_tracking);
    the same address when it has none."""
    from .shields import strip_tracking
    return strip_tracking(url) or url


def build(view, req):
    """Return the menu for a context-menu request (never None)."""
    m = _PageMenu(view, req)
    m.link_entries()
    m.media_entries()
    m.pdf_entry()
    m.spelling_entries()
    m.text_entries()
    m.page_entries()
    m.watch_entries()
    m.add(T("Inspect element"), lambda: m.win.open_devtools(view),
          ("tools-report-bug", "bug-symbolic", "utilities-terminal-symbolic"))
    return m.menu


class _PageMenu:
    """The right-click menu being built: what was clicked (a link, a picture or a video, the
    selected text, a field), and one method for each part of the menu, in its order."""

    def __init__(self, view, req):
        self.view, self.req = view, req
        self.win = view.window_ref
        self.app = self.win.app
        self.page = view.page()
        self.menu = QMenu(view)
        self.menu.setToolTipsVisible(True)
        self.link_url = req.linkUrl() if req else QUrl()
        self.has_link = self.link_url.isValid() and not self.link_url.isEmpty()
        self.media_url = req.mediaUrl() if req else QUrl()
        self.mtype = req.mediaType() if req else Req.MediaType.MediaTypeNone
        self.sel = (req.selectedText() if req else "") or ""
        self.editable = bool(req and req.isContentEditable())
        self.eflags = req.editFlags() if req else Req.EditFlag(0)
        self.mflags = req.mediaFlags() if req else Req.MediaFlag(0)
        self.container = getattr(view, "container", None)
        self.has_media = self.media_url.isValid() and not self.media_url.isEmpty()

    def add(self, text, slot, icon=None, enabled=True, tip=None):
        a = QAction(_ic(icon) if icon else QIcon(), text, self.menu)
        a.setEnabled(enabled)
        if tip:
            a.setToolTip(tip)
        a.triggered.connect(lambda _c=False: slot())
        self.menu.addAction(a)
        return a

    def engine(self, action):
        page = self.page
        return lambda: page.triggerAction(action)

    def copy_text(self, text, action=None):
        page, view = self.page, self.view

        def run():
            if action is not None:
                page.triggerAction(action)
            cb = QGuiApplication.clipboard()
            QTimer.singleShot(120, lambda: view._ensure_copied(text=text) if action is not None
                              else cb.setText(text))
            if action is None:
                cb.setText(text)
        return run

    def new_tab(self, url):
        """Open url in a background tab after this one, in this tab's container."""
        return lambda: self.win.add_tab(url, background=True, after=self.view, container=self.container)

    def link_entries(self):
        """A link: open it (tab, window, private window, container, split view), copy it, save it,
        add it to the calendar or the bookmarks, send it."""
        if not self.has_link:
            return
        add, win, app, link, view, menu = self.add, self.win, self.app, self.link_url, self.view, self.menu
        add(T("Open link in new tab"), self.new_tab(link), "tab-new")
        add(T("Open link in new window"),
            lambda: app.new_window(private=win.private, urls=[link]), "window-new")
        add(T("Open link in private window"),
            lambda: app.new_window(private=True, urls=[link]), ("view-private", "preferences-system-privacy-symbolic"))
        if not win.private and win.ext_on("containers"):
            from .features import CONTAINER_ICON, colour_dot
            sub = menu.addMenu(_ic(CONTAINER_ICON), T("Open link in container"))
            for c in app.config["containers"]:
                # 1.1.25: each with its colour, as in the tab menu's "Reopen in container"
                a = sub.addAction(colour_dot(c.get("color")), c["name"])
                a.triggered.connect(lambda _c=False, n=c["name"]: win.add_tab(
                    link, background=True, after=view, container=n))
        if win.ext_on("split"):
            add(T("Open link in split view"),
                lambda: win.split_with(win.add_tab(link, background=True, after=view,
                                                   container=self.container)),
                ("view-split-left-right", "view-dual-symbolic"))
        menu.addSeparator()
        add(T("Copy link address"), self.copy_text(link.toString()), "edit-copy")
        if link.scheme() in ("http", "https"):
            # without utm_, fbclid, gclid... (shields.TRACKING_PARAMS, the same list
            # that cleans links when they are opened), as in the address bar (1.1.24)
            add(T("Copy clean link"), self.copy_text(clean_link(link.toString())), "edit-copy",
                tip=T("Copy the address without tracking parameters"))
        add(T("Save link as…"), self.engine(WA.DownloadLinkToDisk), "document-save")
        if link.scheme() in ("http", "https", "file") and link.path().lower().endswith(".ics"):
            # an event or a calendar: to the desktop's calendar app, when there is one (1.1.24)
            if handoff.app_for(handoff.CALENDAR) is not None:
                add(T("Add to calendar"), lambda: app.hand_off(link, "calendar", self.page),
                    ("view-calendar", "x-office-calendar", "office-calendar"))
        if not win.private:
            app.desktop.add_send_menu(menu, link.toString())
        add(T("Bookmark this link"),
            lambda: (app.storage.add_bookmark(link.toString(), (self.req.linkText() or link.toString())),
                     app.refresh_windows()), "bookmark-new")
        menu.addSeparator()

    def media_entries(self):
        """A picture (open, show in the desktop's viewer, save, copy), a video or a sound
        (play, mute, loop, controls, the floating window, save, copy its address)."""
        add, engine, media, MT = self.add, self.engine, self.media_url, Req.MediaType
        if self.mtype == MT.MediaTypeImage:
            if self.has_media:
                add(T("Open image in new tab"), self.new_tab(media), "tab-new")
            if self.has_media and media.scheme() in ("http", "https", "file"):
                # the desktop's image viewer (Gwenview on KDE), when there is one (1.1.24)
                viewer = handoff.app_for(handoff.image_type(media.fileName()))
                if viewer is not None:
                    add(T("Open image in %s") % viewer.name, lambda: self.app.hand_off(media, "image", self.page),
                        ("image-x-generic", "view-preview"))
            add(T("Save image as…"), engine(WA.DownloadImageToDisk), "document-save")
            add(T("Copy image"), engine(WA.CopyImageToClipboard), "edit-copy")
            if self.has_media:
                add(T("Copy image address"), self.copy_text(media.toString()), "edit-copy")
            self.menu.addSeparator()
        elif self.mtype in (MT.MediaTypeVideo, MT.MediaTypeAudio):
            MF, mflags = Req.MediaFlag, self.mflags
            add(T("Play") if mflags & MF.MediaPaused else T("Pause"), engine(WA.ToggleMediaPlayPause),
                "media-playback-start" if mflags & MF.MediaPaused else "media-playback-pause")
            add(T("Unmute") if mflags & MF.MediaMuted else T("Mute"), engine(WA.ToggleMediaMute),
                "audio-volume-muted")
            loop = add(T("Loop"), engine(WA.ToggleMediaLoop))
            loop.setCheckable(True)
            loop.setChecked(bool(mflags & MF.MediaLoop))
            ctl = add(T("Show controls"), engine(WA.ToggleMediaControls))
            ctl.setCheckable(True)
            ctl.setChecked(bool(mflags & MF.MediaControls))
            if self.mtype == MT.MediaTypeVideo and self.win.ext_on("pip"):
                add(T("Video in floating window"), self.win.float_video,
                    ("picture-in-picture", "window-duplicate", "focus-windows-symbolic"))
            if self.has_media:
                add(T("Save media as…"), engine(WA.DownloadMediaToDisk), "document-save",
                    bool(mflags & MF.MediaCanSave) or True)
                add(T("Copy media address"), self.copy_text(media.toString()), "edit-copy")
            self.menu.addSeparator()

    def pdf_entry(self):
        """A PDF in the engine's viewer: to the desktop's PDF app (Okular on KDE), 1.1.24."""
        view = self.view
        pdf = (self.media_url if self.mtype == Req.MediaType.MediaTypePlugin and self.has_media
               else view.url() if view.url().path().lower().endswith(".pdf") else None)
        if (pdf is not None and not self.has_link and not self.sel and not self.editable
                and pdf.scheme() in ("http", "https", "file")):
            reader = handoff.app_for("application/pdf")
            if reader is not None:
                self.add(T("Open with %s") % reader.name, lambda: self.app.hand_off(pdf, "pdf", self.page),
                         ("document-export", "application-pdf", "x-office-document"))
                self.menu.addSeparator()

    def spelling_entries(self):
        """A misspelled word in a field: the dictionary's suggestions."""
        req = self.req
        if req and self.editable and req.misspelledWord():
            page = self.page
            for word in list(req.spellCheckerSuggestions())[:6]:
                self.add(word, lambda w=word: page.replaceMisspelledWord(w))
            self.menu.addSeparator()

    def text_entries(self):
        """A field (undo, cut, paste, the passwords) and the selected text (copy, translate,
        search for it, open it as an address)."""
        add, engine, sel, editable, win, view = self.add, self.engine, self.sel, self.editable, self.win, self.view
        EF, eflags = Req.EditFlag, self.eflags
        if editable:
            add(T("Undo"), engine(WA.Undo), "edit-undo", bool(eflags & EF.CanUndo))
            add(T("Redo"), engine(WA.Redo), "edit-redo", bool(eflags & EF.CanRedo))
            self.menu.addSeparator()
            add(T("Cut"), self.copy_text(sel, WA.Cut), "edit-cut", bool(sel))
        if sel and not editable and win.ext_on("translate") and view.url().scheme() in ("http", "https"):
            position = self.req.position()
            add(T("Translate the selection"), lambda: win.translate_local_selection(view, sel, position), "translate")
        if sel or editable:
            add(T("Copy"), self.copy_text(sel, WA.Copy), "edit-copy", bool(sel))
        if editable:
            add(T("Paste"), engine(WA.Paste), "edit-paste")
            add(T("Paste as plain text"), engine(WA.PasteAndMatchStyle), "edit-paste")
            add(T("Select all"), engine(WA.SelectAll), "edit-select-all")
            self.menu.addSeparator()
            if win.ext_on("passwords"):
                add(T("Fill login on this page"), win.fill_login,
                    ("password-show-on", "dialog-password-symbolic", "object-locked"))
                add(T("Insert a generated password"), lambda: _insert_password(view),
                    ("password-generate", "dialog-password", "object-locked"))
        if sel:
            short = sel.strip().replace("\n", " ")
            short = short if len(short) < 28 else short[:27] + "…"
            add(T("Search %s for “%s”") % (self.app.config.engine()["name"], short),
                lambda: win.add_tab(QUrl(self.app.shields.search_url(sel.strip())), after=view,
                                    container=self.container), "edit-find")
            if not self.has_link and "." in sel and " " not in sel.strip() and len(sel) < 300:
                add(T("Open “%s”") % short, lambda: win.add_tab(QUrl.fromUserInput(sel.strip()),
                                                               after=view, container=self.container),
                    ("go-jump-locationbar", "go-jump", "globe"))
        if sel or editable:
            self.menu.addSeparator()

    def page_entries(self):
        """The page itself, where nothing in particular was clicked."""
        if self.has_link or self.sel or self.editable or self.mtype != Req.MediaType.MediaTypeNone:
            return
        add, engine, win, app, view = self.add, self.engine, self.win, self.app, self.view
        from .webview import is_newtab
        if is_newtab(view.url()):
            # 1.1.34: the new tab page's own entries, as KDE's desktop menu has "Enter Edit Mode"
            from . import newtabmenu
            add(T("Enter Edit Mode"), lambda: newtabmenu.enter_edit(win), ("document-edit", "document-edit-symbolic", "preferences-desktop-theme"))
            add(T("Background photo"), lambda: _photo_menu(win), ("viewimage", "image-x-generic", "preferences-desktop-wallpaper"))
            add(T("New tab page settings…"), lambda: win.open_settings("newtab"), ("configure", "emblem-system-symbolic"))
            self.menu.addSeparator()
        h = view.history()
        add(T("Back"), engine(WA.Back), "go-previous", h.canGoBack())
        add(T("Forward"), engine(WA.Forward), "go-next", h.canGoForward())
        add(T("Reload"), engine(WA.Reload), "view-refresh")
        self.menu.addSeparator()
        add(T("Bookmark this page"), win.toggle_bookmark, "bookmark-new")
        from .cybereffects import selected
        page_url = view.url()
        if selected(app.config, "G") and page_url.scheme() in ("http", "https") and not page_url.userInfo():
            from .trialqr import show
            add(f"QR · {T('Address')}…", lambda: show(win, page_url))
        if not win.private:
            app.desktop.add_send_menu(self.menu, view.url().toString())
        add(T("Save page as…"), engine(WA.SavePage), "document-save")
        add(T("Save as PDF…"), win.save_pdf, ("document-export", "document-save", "application-pdf"))
        add(T("Print…"), win.print_page, "document-print")
        self.menu.addSeparator()
        add(T("Reader mode"), win.toggle_reader,
            ("view-readermode", "view-reader-symbolic", "x-office-document-symbolic"))
        if win.ext_on("translate") and view.url().scheme() in ("http", "https"):
            if win.translate_local_active(view):
                add(T("Show the original"), win.show_original, "go-previous")
            else:
                add(T("Translate page…"), win.show_translate_panel,
                    ("translate", "preferences-desktop-locale-symbolic", "preferences-desktop-locale"))
        self.menu.addAction(win.act_shot)         # its submenu: visible part, whole page, an area (1.1.24)
        self.menu.addSeparator()
        add(T("Select all"), engine(WA.SelectAll), "edit-select-all")
        add(T("Page source"), win.view_source, ("text-html", "view-source"))
        if view.url().scheme() in ("http", "https", "file"):
            editor = handoff.app_for("text/plain")       # Kate on KDE (1.1.24)
            if editor is not None:
                add(T("Open the page source in %s") % editor.name, lambda: win.source_to_app(view),
                    ("accessories-text-editor", "text-x-generic"))

    def watch_entries(self):
        """The page watcher: tell when a part of the page, or the page, changes."""
        win, view, req = self.win, self.view, self.req
        if (not win.private and view.url().scheme() in ("http", "https")
                and self.app.config["page_watch_on"] and not self.editable):
            from .watcher import pick_and_watch
            pos = req.position() if req else None
            self.menu.addSeparator()
            if pos is not None:
                self.add(T("Notify me when this part changes…"), lambda: pick_and_watch(view, pos, True),
                         ("view-visible", "view-reveal-symbolic", "document-open-recent-symbolic", "view-history"),
                         tip=T("For example a price: checked in the background"))
            self.add(T("Notify me when this page changes…"), lambda: pick_and_watch(view, pos, False),
                     ("view-visible", "view-reveal-symbolic", "document-open-recent-symbolic", "view-history"))


def _photo_menu(win):
    """The Background photo's own menu (newtabmenu.py), where the pointer is."""
    from PyQt6.QtGui import QCursor

    from . import newtabmenu
    m = newtabmenu.build(win, "photo", True)
    if m is not None:
        win._newtab_menu = m
        m.popup(QCursor.pos())


def _insert_password(view):
    import json

    from .passwords import copy_secret, generate_password
    pw = generate_password()
    copy_secret(pw)            # kept out of clipboard history, taken off after a while (review L9)
    view.page().runJavaScript(
        "(function(v){var e=document.activeElement;if(!e||!('value' in e))return;"
        "var d=Object.getOwnPropertyDescriptor(Object.getPrototypeOf(e),'value');"
        "if(d&&d.set)d.set.call(e,v);else e.value=v;"
        "e.dispatchEvent(new Event('input',{bubbles:true}));"
        "e.dispatchEvent(new Event('change',{bubbles:true}));})(%s);" % json.dumps(pw), 0)
    view.window_ref.app._notify(T("Password generated and copied to the clipboard."))
