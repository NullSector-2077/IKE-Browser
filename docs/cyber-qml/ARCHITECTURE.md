# Architecture

## One tab logic

The window keeps its classic tab list: `win.tabbar` (`QTabBar`) and `win.vtabs` (`QListWidget`)
still hold every tab, its title, icon, tooltip, group fold and order, and every feature that
reads or changes them works unchanged. With Cyber QML they are hidden and a `QQuickWidget`
(`ike/quickstrip.py`, `TabStrip`) shows the same list. `ike/qmltabs.py` holds what needs no Qt Quick
(the rows, the look, the bridge, `available()`, `install()`); `ike/quickstrip.py` what does (the
engine, the pictures, the widget), imported only when Cyber QML runs:

- `TabRows` (`QIdentityProxyModel` over `win.vtabs.model()`): the rows QML reads, with the roles
  title, tip, audio, picture, sleeping, current, folded, worked out of the list's own items.
- `StripBridge`: what QML may ask, and nothing else. Each slot checks its row and calls the
  window's existing method: choose, close, mute, new tab, step (wheel and arrow keys, stopping at
the ends, folded tabs skipped), the tab menu (after QML's handler has returned), move
  (`win.tabbar.moveTab`, so `_tabbar_moved` keeps every list in step), tear off into a new window,
  take a tab dropped from another window, the preview card, the tooltip, and moving a window
  without its desktop's frame from the strip's empty room.
- `Look`: the colours and choices it is drawn with, from the strip's own palette (the window's
  theme or the desktop's), the chosen shape, `polish.moving` for motion and folds.
- Two image providers: `image://ike-tab/...` (each tab's icon from the list) and
  `image://ike-icon/...` (I.K.E.'s icons in the chosen set and colour).

QML files: `ike/qml/TabStrip.qml` (the strip, drag, fold, keyboard, accessibility),
`TabShape.qml` (the three geometries), `CloseMark.qml`.

The strip's texts come from I.K.E.'s own language packs (`strip.words`, `T()`), not from Qt's
`qsTr`, so every language I.K.E. has works without new files.

## How it sits in the window

`QQuickWidget` with one `QQmlEngine` shared by all windows (`quickstrip.engine()`), placed where the
classic bar was (`place(vertical)`: in the tab row, or in the side panel). Alternatives considered:

| Way | Why not |
|---|---|
| Whole window in QML (`QQuickWebEngineView`) | the protections work on `QWebEnginePage` and Qt Widgets; a second engine path |
| `createWindowContainer` (native child window) | stacking, transparency and resize artefacts over the page |
| `QQuickRenderControl` to an image | a copy of every frame; no input of its own |

`WA_AlwaysStackOnTop` with a transparent clear colour lets the theme's art show behind the tabs.
Rendering is on demand: nothing animates while idle (no timers; hover, drag and fold animations
run only while they happen, and not at all with reduced motion or effects off). The strip follows
the interface's font size (its rows and its height across), right-to-left languages (mirrored, the
arrow keys swapped, a drag and "+" measured from the right), and the keyboard: Tab reaches it, the
current tab shows the focus, the arrows step. A click on a tab leaves the keyboard on the page, as with
the classic bar.

More tabs across than fit at their narrowest: "+" stays at the strip's end with two arrows before it
that scroll the tabs, as the classic bar's; the current tab is brought into sight when it changes and
when the window narrows. Down the side the list scrolls by the wheel, "New tab" stays pinned at its
top, and a drag of a tab is the tab's own, not the list's. A drag ends when a tab comes or goes under
it (its row would no longer be the same). A window that closes lets its QML go first
(`TabStrip.release()`), so nothing of it calls back into a window being taken apart.

The least Qt is 6.9 (`qmltabs.QT_LEAST`: `QQuickWidget.setInitialProperties`; Qt Quick Shapes'
curve renderer needs 6.6). Below it, or with any error importing Qt Quick, `available()` says no.

## Choosing it, and the way back

`config.interface` ("classic" | "cyber-qml", default "classic") is read at start
(`app.interface_of_run`). Choosing Cyber QML leaves a trial mark (`cyber-qml-trial`, the same
pattern as the graphics card switch); a normal exit removes it. Found at the next start, the run
before did not close normally: the classic interface comes back, `interface_fell_back` makes
I.K.E. say so once. If Qt Quick cannot be imported (any error), the classic interface is used and
the choice kept; if the strip cannot be made in a window (`install()`), it is removed and that
window keeps its classic tabs. The mark is written before Qt Quick is imported, so an import that
ends the process (half a Qt upgrade) is a bad end too. All three are tested
(`tests/test_cyber_qml.py`): Qt Quick's modules really refused at import, an import that ends the
process, and a window given a `TabStrip.qml` that does not load (that window classic, the others and a
private window with the strip).
The classic interface imports nothing of Qt Quick (tested): the two interfaces are never in
memory together.

The mark is held for the whole run, not only its start: a crash later is as much a reason to come
back. With "Use the graphics card for everything possible" on as well, one crash turns both off,
since I.K.E. cannot tell which of the two caused it (`app._trials_done` takes both marks away
at a normal exit). Each can then be chosen again.

## Effects and folds

Cyber Effects keep their GPU sheet; with Cyber QML their anchor is the strip and the rectangle the
QML tab's (`TabStrip.tab_rect`, empty for a folded tab). A group's fold is drawn by QML itself (the tab narrows to nothing
in `polish.FOLD_MS`, with the same switch as the classic bars' `FoldStrip`).

## Security

The QML files are I.K.E.'s own, loaded from the package's folder, and the icons are local SVGs.
The engine loads nothing but local files and its own pictures: a URL interceptor
(`quickstrip._LocalOnly`) turns every other address into an empty one, which loads nothing, and the
engine's own network access (`_LocalNetwork`, the managers `_LocalFiles`) sends no request but for
local files, so a picture or an `XMLHttpRequest` of a remote address reaches nothing (tested with a
listening socket that gets no connection). Every text a page or a user writes (a tab's title, its
tooltip) is shown as plain text (`Text.PlainText`; the tooltip, which is the window's `QToolTip`, is
escaped), never read as markup (tested with a title holding `<b>` and an `<img>` of a remote address). Pages never reach QML or Python through it: the bridge
and the models are given to the QML engine only (no `QWebChannel`, no page object), and every
slot checks its arguments (rows in range, keys of tabs short strings). WebEngine, protection levels,
AdBlock, anti-fingerprinting, the Dark Engine, the sandbox, passwords and site isolation are not
touched.

For whoever changes `quickstrip.py`: Python must hold the managers the factory makes (handing them to
Qt with `sip.transferto` loses their `createRequest`, and the requests go out); and QML whose loading
runs through these Python objects is loaded asynchronously when it is made from Python (a synchronous
`QQmlComponent.create()` waits for Qt Quick's loader thread, which waits for Python's lock).

A theme's colour of icon lines paints the icons in their normal state only: the active state is also a
menu's highlighted row, over the accent colour, where a coloured line would not be seen.

Qt Quick keeps the compiled form of I.K.E.'s three QML files in `~/.cache/ike-browser/qmlcache/`
(`.qmlc` files, made from the package's own code; no page, title or user data goes there, private
windows included).

## Menus, drop-down lists and buttons

What stays Qt Widgets takes the tabs' look in a Cyber QML run (`ike/cyberstyle.py`, turned on once by
`IkeApp` before the first window): every menu, the panels that open as menus (the shield, the site
information) and the address bar's suggestions are drawn by I.K.E. in every widget style, Breeze too,
on a panel whose corners are cut at 45 degrees and edged in the accent (`polish.paint_popup_panel`,
`polish._rounded_mask`), the row under the pointer an accent outline with cut corners; a drop-down list
opens beside its box on the same panel, its rows as tall as a menu's (up to `LIST_ROWS` before it
scrolls); push buttons and drop-down boxes are plates with cut corners whose edge takes the accent
under the pointer, with the keyboard on them, or for a dialog's default button; text fields with a
frame (not the address bar) are such plates too, edged in the accent while the keyboard is on them;
Settings' chosen page is outlined as a menu's row, its text and icon drawn as the others. `uistyle.IkeStyle`
asks `cyberstyle.on()` at each of these places, so the classic interface draws exactly as before. Only
the drawing changes: no entry, row or option is moved, added or removed.

Only a Cyber theme shows this look (I.K.E. Cyber and Cyber graphite, `"cyber": True` in `themes.BUILTIN`;
the owner, 2026-12-21: "solo con tema Cyber"): with "Follow the system" or any other theme a Cyber QML run
draws its menus, lists and buttons as the classic interface does. `themes.apply` tells
`uistyle.cyber_theme` at each change of theme; when that turns the look on or off, the menus already made
are polished again, the widgets dressed and the drop-down lists already dressed take their look or give it
back (`cyberstyle.restyle_lists`), so the change shows at once, with no restart.

## Not converted (yet)

Main menu, Settings, the protection panel, downloads, bookmarks and history stay Qt Widgets in this
step (drawn as above): they are dialogs and menus whose options, search, shortcuts and accessibility
already work; converting them to QML is proposed one by one with prototypes and measures, never all
at once (see REVIEW.md).
