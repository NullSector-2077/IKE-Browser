# Architecture

## One tab logic

The window keeps its classic tab list: `win.tabbar` (`QTabBar`) and `win.vtabs` (`QListWidget`)
still hold every tab, its title, icon, tooltip, group fold and order, and every feature that
reads or changes them works unchanged. With Cyber QML they are hidden and a `QQuickWidget`
(`ike/qmltabs.py`, `TabStrip`) shows the same list:

- `TabRows` (`QIdentityProxyModel` over `win.vtabs.model()`): the rows QML reads, with the roles
  title, tip, audio, picture, sleeping, current, folded, worked out of the list's own items.
- `StripBridge`: what QML may ask, and nothing else. Each slot checks its row and calls the
  window's existing method: choose, close, mute, new tab, cycle, the tab menu, move
  (`win.tabbar.moveTab`, so `_tabbar_moved` keeps every list in step), tear off into a new window,
  take a tab dropped from another window, the preview card, the tooltip.
- `Look`: the colours and choices it is drawn with, from the strip's own palette (the window's
  theme or the desktop's), the chosen shape, `polish.moving` for motion and folds.
- Two image providers: `image://ike-tab/...` (each tab's icon from the list) and
  `image://ike-icon/...` (I.K.E.'s icons in the chosen set and colour).

QML files: `ike/qml/TabStrip.qml` (the strip, drag, fold, keyboard, accessibility),
`TabShape.qml` (the three geometries), `CloseMark.qml`.

The strip's texts come from I.K.E.'s own language packs (`strip.words`, `T()`), not from Qt's
`qsTr`, so every language I.K.E. has works without new files.

## How it sits in the window

`QQuickWidget` with one `QQmlEngine` shared by all windows (`qmltabs.engine()`), placed where the
classic bar was (`place(vertical)`: in the tab row, or in the side panel). Alternatives considered:

| Way | Why not |
|---|---|
| Whole window in QML (`QQuickWebEngineView`) | the protections work on `QWebEnginePage` and Qt Widgets; a second engine path |
| `createWindowContainer` (native child window) | stacking, transparency and resize artefacts over the page |
| `QQuickRenderControl` to an image | a copy of every frame; no input of its own |

`WA_AlwaysStackOnTop` with a transparent clear colour lets the theme's art show behind the tabs.
Rendering is on demand: nothing animates while idle (no timers; hover, drag and fold animations
run only while they happen, and not at all with reduced motion or effects off).

## Choosing it, and the way back

`config.interface` ("classic" | "cyber-qml", default "classic") is read at start
(`app.interface_of_run`). Choosing Cyber QML leaves a trial mark (`cyber-qml-trial`, the same
pattern as the graphics card switch); a normal exit removes it. Found at the next start, the run
before did not close normally: the classic interface comes back, `interface_fell_back` makes
I.K.E. say so once. If Qt Quick cannot be imported, the classic interface is used and the choice
kept. The classic interface imports nothing of Qt Quick (tested): the two interfaces are never in
memory together.

## Effects and folds

Cyber Effects keep their GPU sheet; with Cyber QML their anchor is the strip and the rectangle the
QML tab's (`TabStrip.tab_rect`). A group's fold is drawn by QML itself (the tab narrows to nothing
in `polish.FOLD_MS`, with the same switch as the classic bars' `FoldStrip`).

## Security

The QML files are I.K.E.'s own, loaded from the package's folder; the engine imports nothing from
the network, and the icons are local SVGs. Pages never reach QML or Python through it: the bridge
and the models are given to the QML engine only (no `QWebChannel`, no page object), and every
slot checks its arguments (rows in range, keys of tabs short strings). WebEngine, protection levels,
AdBlock, anti-fingerprinting, the Dark Engine, the sandbox, passwords and site isolation are not
touched.

## Not converted (yet)

Main menu, Settings, the protection panel, downloads, bookmarks and history stay classic in this
step: they are Qt Widgets dialogs and menus whose options, search, shortcuts and accessibility
already work; converting them is proposed one by one with prototypes and measures, never all at
once (see REVIEW.md).
