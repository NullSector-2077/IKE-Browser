"""The right-click menu of a page (contextmenu.build): its entries for each kind of click.

A link, a mail address, a picture (alone, inside a link, with no address), a
video and a sound with their state, a selected text (a word, an address, a
long one, a link's), a field with a misspelled word, the page itself, a
private window's page and link, and the new tab page: each menu has its
entries in its order, with what is off and what is ticked. The desktop's own
applications are left out (each computer has its own); the menus that hand a
file to them are held by tests/test_handoff.py. 1.2.0: written before build
was split into named steps.
"""

MENUS = r'''
from PyQt6.QtCore import QPoint, QUrl
from PyQt6.QtWebEngineCore import QWebEngineContextMenuRequest as R


class Req:
    """What contextmenu.build reads of the engine's request, for one kind of right click."""
    def __init__(self, link="", media="", mtype="MediaTypeNone", sel="", editable=False, eflags=(), mflags=(),
                 missp="", sugg=()):
        self.link, self.media, self.mtype, self.sel, self.editable = link, media, mtype, sel, editable
        self.eflags, self.mflags, self.missp, self.sugg = eflags, mflags, missp, sugg
    def linkUrl(self): return QUrl(self.link)
    def linkText(self): return "a link" if self.link else ""
    def mediaUrl(self): return QUrl(self.media)
    def mediaType(self): return getattr(R.MediaType, self.mtype)
    def selectedText(self): return self.sel
    def isContentEditable(self): return self.editable
    def editFlags(self):
        f = R.EditFlag(0)
        for n in self.eflags:
            f |= getattr(R.EditFlag, n)
        return f
    def mediaFlags(self):
        f = R.MediaFlag(0)
        for n in self.mflags:
            f |= getattr(R.MediaFlag, n)
        return f
    def misspelledWord(self): return self.missp
    def spellCheckerSuggestions(self): return list(self.sugg)
    def position(self): return QPoint(5, 5)


def entries(menu):
    """Each entry: its text, [off] where disabled, [x] or [ ] where it can be ticked; a submenu with its own."""
    out = []
    for a in menu.actions():
        if a.isSeparator():
            out.append("-")
            continue
        e = a.text() + ("" if a.isEnabled() else " [off]")
        if a.isCheckable():
            e += " [x]" if a.isChecked() else " [ ]"
        out.append([e, entries(a.menu())] if a.menu() else e)
    return out


CASES = {
    "page": None,
    "link": Req(link="https://shop.example/item?id=1&utm_source=x"),
    "mail": Req(link="mailto:someone@mail.example"),
    "image": Req(media="https://example.org/pic.png", mtype="MediaTypeImage"),
    "linked_image": Req(link="https://shop.example/", media="https://example.org/pic.png", mtype="MediaTypeImage"),
    "video": Req(media="https://example.org/v.webm", mtype="MediaTypeVideo",
                 mflags=("MediaPaused", "MediaControls", "MediaCanSave")),
    "audio": Req(media="https://example.org/a.ogg", mtype="MediaTypeAudio", mflags=("MediaMuted", "MediaLoop")),
    "selection": Req(sel="hello world"),
    "address": Req(sel="www.site.example/path"),
    "field": Req(editable=True, eflags=("CanUndo", "CanPaste", "CanCopy"), missp="teh", sugg=("the", "ten")),
    "image_no_address": Req(mtype="MediaTypeImage"),
    "selected_link": Req(link="https://shop.example/", sel="www.site.example"),
    "long_selection": Req(sel="a sentence rather longer than the menu shows, with.dots"),
    "spelling": Req(editable=True, sel="tset", eflags=("CanRedo",), missp="tset",
                    sugg=("test", "set", "tsetse", "tet", "toset", "tse", "tsets")),
}


def steps(ike, qapp, out):
    from ike import contextmenu, handoff
    handoff.app_for = lambda kind: None        # the desktop's own apps differ from one computer to another
    win = ike.windows[0]
    v = win.current_view()
    v.setHtml("<p>page", QUrl("https://example.org/page"))
    yield 800
    for name, req in CASES.items():
        m = contextmenu.build(v, req)
        out[name] = entries(m)
        m.deleteLater()
    # a private window: no container, no device, nothing watched
    priv = ike.new_window(private=True)
    yield 300
    pv = priv.current_view()
    pv.setHtml("<p>page", QUrl("https://example.org/private"))
    yield 800
    for name in ("page", "link"):
        m = contextmenu.build(pv, CASES[name])
        out["private_" + name] = entries(m)
        m.deleteLater()
    # the new tab page's own entries
    v.load(QUrl("ike:newtab"))
    yield 1500
    m = contextmenu.build(v, None)
    out["newtab"] = entries(m)
    m.deleteLater()
    yield 100
'''

EXPECTED = {'page': ['Back',
                     'Forward [off]',
                     'Reload',
                     '-',
                     'Bookmark this page',
                     'Save page as…',
                     'Save as PDF…',
                     'Print…',
                     '-',
                     'Reader mode',
                     'Translate page…',
                     ['Screenshot…', ['Visible part', 'Whole page', 'Selected area']],
                     '-',
                     'Select all',
                     'Page source',
                     '-',
                     'Notify me when this page changes…',
                     'Inspect element'],
            'link': ['Open link in new tab',
                     'Open link in new window',
                     'Open link in private window',
                     ['Open link in container', ['Work']],
                     'Open link in split view',
                     '-',
                     'Copy link address',
                     'Copy clean link',
                     'Save link as…',
                     'Bookmark this link',
                     '-',
                     '-',
                     'Notify me when this part changes…',
                     'Notify me when this page changes…',
                     'Inspect element'],
            'mail': ['Open link in new tab',
                     'Open link in new window',
                     'Open link in private window',
                     ['Open link in container', ['Work']],
                     'Open link in split view',
                     '-',
                     'Copy link address',
                     'Save link as…',
                     'Bookmark this link',
                     '-',
                     '-',
                     'Notify me when this part changes…',
                     'Notify me when this page changes…',
                     'Inspect element'],
            'image': ['Open image in new tab',
                      'Save image as…',
                      'Copy image',
                      'Copy image address',
                      '-',
                      '-',
                      'Notify me when this part changes…',
                      'Notify me when this page changes…',
                      'Inspect element'],
            'linked_image': ['Open link in new tab',
                             'Open link in new window',
                             'Open link in private window',
                             ['Open link in container', ['Work']],
                             'Open link in split view',
                             '-',
                             'Copy link address',
                             'Copy clean link',
                             'Save link as…',
                             'Bookmark this link',
                             '-',
                             'Open image in new tab',
                             'Save image as…',
                             'Copy image',
                             'Copy image address',
                             '-',
                             '-',
                             'Notify me when this part changes…',
                             'Notify me when this page changes…',
                             'Inspect element'],
            'video': ['Play',
                      'Mute',
                      'Loop [ ]',
                      'Show controls [x]',
                      'Video in floating window',
                      'Save media as…',
                      'Copy media address',
                      '-',
                      '-',
                      'Notify me when this part changes…',
                      'Notify me when this page changes…',
                      'Inspect element'],
            'audio': ['Pause',
                      'Unmute',
                      'Loop [x]',
                      'Show controls [ ]',
                      'Save media as…',
                      'Copy media address',
                      '-',
                      '-',
                      'Notify me when this part changes…',
                      'Notify me when this page changes…',
                      'Inspect element'],
            'selection': ['Translate the selection',
                          'Copy',
                          'Search Startpage for “hello world”',
                          '-',
                          '-',
                          'Notify me when this part changes…',
                          'Notify me when this page changes…',
                          'Inspect element'],
            'address': ['Translate the selection',
                        'Copy',
                        'Search Startpage for “www.site.example/path”',
                        'Open “www.site.example/path”',
                        '-',
                        '-',
                        'Notify me when this part changes…',
                        'Notify me when this page changes…',
                        'Inspect element'],
            'field': ['the',
                      'ten',
                      '-',
                      'Undo',
                      'Redo [off]',
                      '-',
                      'Cut [off]',
                      'Copy [off]',
                      'Paste',
                      'Paste as plain text',
                      'Select all',
                      '-',
                      'Fill login on this page',
                      'Insert a generated password',
                      '-',
                      'Inspect element'],
            'image_no_address': ['Save image as…',
                                 'Copy image',
                                 '-',
                                 '-',
                                 'Notify me when this part changes…',
                                 'Notify me when this page changes…',
                                 'Inspect element'],
            'selected_link': ['Open link in new tab',
                              'Open link in new window',
                              'Open link in private window',
                              ['Open link in container', ['Work']],
                              'Open link in split view',
                              '-',
                              'Copy link address',
                              'Copy clean link',
                              'Save link as…',
                              'Bookmark this link',
                              '-',
                              'Translate the selection',
                              'Copy',
                              'Search Startpage for “www.site.example”',
                              '-',
                              '-',
                              'Notify me when this part changes…',
                              'Notify me when this page changes…',
                              'Inspect element'],
            'long_selection': ['Translate the selection',
                               'Copy',
                               'Search Startpage for “a sentence rather longer th…”',
                               '-',
                               '-',
                               'Notify me when this part changes…',
                               'Notify me when this page changes…',
                               'Inspect element'],
            'spelling': ['test',
                         'set',
                         'tsetse',
                         'tet',
                         'toset',
                         'tse',
                         '-',
                         'Undo [off]',
                         'Redo',
                         '-',
                         'Cut',
                         'Copy',
                         'Paste',
                         'Paste as plain text',
                         'Select all',
                         '-',
                         'Fill login on this page',
                         'Insert a generated password',
                         'Search Startpage for “tset”',
                         '-',
                         'Inspect element'],
            'private_page': ['Back',
                             'Forward [off]',
                             'Reload',
                             '-',
                             'Bookmark this page',
                             'Save page as…',
                             'Save as PDF…',
                             'Print…',
                             '-',
                             'Reader mode',
                             'Translate page…',
                             ['Screenshot…', ['Visible part', 'Whole page', 'Selected area']],
                             '-',
                             'Select all',
                             'Page source',
                             'Inspect element'],
            'private_link': ['Open link in new tab',
                             'Open link in new window',
                             'Open link in private window',
                             'Open link in split view',
                             '-',
                             'Copy link address',
                             'Copy clean link',
                             'Save link as…',
                             'Bookmark this link',
                             '-',
                             'Inspect element'],
            'newtab': ['Enter Edit Mode',
                       'Background photo',
                       'New tab page settings…',
                       '-',
                       'Back',
                       'Forward [off]',
                       'Reload',
                       '-',
                       'Bookmark this page',
                       'Save page as…',
                       'Save as PDF…',
                       'Print…',
                       '-',
                       'Reader mode',
                       ['Screenshot…', ['Visible part', 'Whole page', 'Selected area']],
                       '-',
                       'Select all',
                       'Page source',
                       'Inspect element']}


def test_each_kind_of_right_click_has_its_entries(run_ike):
    out = run_ike(MENUS, settings={"ext_containers": True, "ext_split": True,
                                   "containers": [{"name": "Work", "color": "#3daee9"}]})
    for name, entries in EXPECTED.items():
        assert out[name] == entries, (name, out[name])
