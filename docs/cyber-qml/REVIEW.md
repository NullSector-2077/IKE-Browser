# Review dossier

> Reviewed and merged with pull request #573 on 2026-12-21, released in 1.2.3. Kept as the record
> of that review; what came later (1.2.4) is in CHANGELOG.md and ARCHITECTURE.md.

For the review in the AUTOMAT conversation before anything reaches `main`. The branch,
the exact commit and the pull request are named in the pull request itself.

## What changes

| Part | Files | Why |
|---|---|---|
| QML tab strip | `ike/qmltabs.py`, `ike/quickstrip.py`, `ike/qml/*.qml` | the tabs drawn by Qt Quick over the window's own list (ARCHITECTURE.md) |
| Window hooks | `ike/windowbuild.py`, `ike/features.py`, `ike/windowtabs.py`, `ike/cybereffects.py` | install the strip when chosen; place it, restyle it, refresh it; the preview card and Cyber Effects for a QML tab |
| Choice and way back | `ike/app.py`, `ike/config.py`, `ike/settingsappearance.py`, `ike/window.py` | Settings → Appearance, its last rows: Interface, and Tab shape (shown with Cyber QML only); the trial mark; the strip let go before its window |
| Icons | `ike/icons.py`, `ike/resources/icons/sets/cyber/` | I.K.E. Cyber Icons (ICONS.md); a theme's colour of lines |
| Theme | `ike/themes.py`, `ike/dialogs.py` | Cyber graphite; "Icon lines" in the theme editor |
| Texts | `ike/resources/lang/*.json` | the new texts in every language |
| Tests | `tests/test_cyber_qml.py`, `tests/test_themes.py`, `tests/test_icons.py`, `tests/test_breeze_icons.py`, `tests/test_code_order.py`, `tests/settings-keys.json` | see AUTOMAT-NOTES.md |

New dependency: Arch's `qt6-declarative`, already brought by `qt6-webengine`, declared explicitly
(AUTOMAT-NOTES.md). No new host, no network use, no pip package.

Off by default: `interface` is "classic"; the classic interface imports no Qt Quick module (tested).

## Tests run

Where: a cloud container, X-less (`QT_QPA_PLATFORM=offscreen`). There Qt Quick has no OpenGL and
uses its software renderer: the GPU path was **not** tested here.

- `tests/test_cyber_qml.py`: all pass. The strip is driven by real events in each of its three
  shapes and in a right-to-left language (clicks, right and middle button, the wheel by half notches,
  the arrow keys, a drag to reorder, a drag cut short by a new tab, a tab pulled out, a double click on
  the empty room, the "+" button, the preview following the mouse, a group folded, more tabs than fit
  with the arrows, down the side the wheel and a drag); the window's tab menu, tear-off and take are
  patched only to record that the strip asked for them.
- Qt Quick refused at import (a module finder in `sitecustomize`): I.K.E. starts with the classic
  tabs and keeps the choice; an import that ends the process: the next start is classic and says so
  once; Settings shows Tab shape with Cyber QML only (`test_the_classic_interface_loads_nothing_of_qt_quick`).
- A window whose QML does not load keeps the classic tabs, a private window has the strip
  (`test_a_window_whose_strip_cannot_be_made_keeps_the_classic_tabs`).
- The QML engine reaches nothing on the network: a remote picture and an `XMLHttpRequest` toward a
  listening socket, which gets no connection (`test_the_qml_engine_reaches_nothing_on_the_network`).
- A theme's lines through `themes.apply` and the theme editor, saved and read back
  (`tests/test_themes.py`); every icon of the interface from the Cyber set (`tests/test_icons.py`).
- Also run on the branch: `test_code_order`, `test_languages`, `test_settings`, `test_gpu_all`,
  `test_icons`, `test_themes`, `test_themes_art`, `test_text_fit`, `test_switches`,
  `test_breeze_icons`, `test_interface`: pass, except
  `test_font_hidden_names.py::test_a_request_by_name_is_refused_to_a_page_only`, which fails the same
  way on `main` in that container (its fonts), not because of this branch.
- Not run here: the whole suite. It runs on GitHub's machines on the pull request; its result is the
  one GitHub shows for the pull request's last commit, nothing more is claimed here.

## Measures (recorded, never a gate)

Same container, offscreen, 1400 × 860, two runs each, I.K.E.'s own process only (PSS from
`/proc/self/smaps_rollup`, the pages' processes not counted). Relative figures: an old PC and a
real graphics card give other absolute numbers.

| | Classic | Cyber QML |
|---|---|---|
| Memory after start | 229 MB | 242 MB (+13) |
| Memory, 10 / 30 / 50 blank tabs | 238 / 363 / 524 MB | 252 / 354 / 565 MB |
| Back to 10 tabs after 3 × (50 → 10) | 405 MB | 422 MB |
| CPU at rest (1 / 10 / 30 / 50 tabs, % of a core, 3-5 s) | 9.8 / 1.8 / 1.3 / 2.2 | 10.2 / 1.0 / 1.3 / 2.0 |
| Switch tab (average of 40, with processing of events) | 9-11 ms | 7-11 ms |
| Open tabs 1 → 10 / → 30 / → 50 | 159 / 319 / 348 ms | 159 / 321 / 336 ms |
| Open Settings (first, then again) | 300, ~175 ms | 300, ~185 ms |

In both runs: about 13 MB more at start (Qt Quick's modules and the engine), about the same at 10
tabs, 9 MB less at 30 and 41 MB more at 50. The figures at 30 and 50 tabs are mostly the pages' own:
the switches load blank pages into the tabs they reach (the classic run through the tab bar's
index, the Cyber QML run through `win.set_current`, as a click on each does). The strip
itself, measured apart with 50 tabs, costs about 1 MB (hiding it frees 1 MB; 290 MB with 50 tabs
never shown).

## Not tested here

Real GPU drivers (NVIDIA, AMD, Intel), VRAM, Wayland and X11 on a real desktop, fractional
scaling on real screens (100-200%), Speedometer, long use over hours. To be done on real machines
before the owner's approval; nothing above is claimed for them.

## Known limits

- Qt 6.9 at least (ARCHITECTURE.md); below it the classic tabs.
- Qt Quick's compiled QML (three `.qmlc` files of I.K.E.'s own code) is kept in
  `~/.cache/ike-browser/qmlcache/`; nothing of the pages goes there.
- With the graphics card switch on as well, one crash turns both off (ARCHITECTURE.md).
- `WA_AlwaysStackOnTop` draws the strip over widgets that overlap its row (the side panel's edge,
  Cyber Effects' sheet, notices): checked offscreen only.

- Converted so far: the tabs only. Menus, Settings, the protection panel, downloads, bookmarks and
  history stay classic (ARCHITECTURE.md, "Not converted (yet)").
- The drag picture of a tab torn off to a new window is the classic one.
- A long title is cut with an ellipsis (the classic bars fade it).

## Risks

- Stability: a Qt Quick failure at start falls back to the classic tabs at once; a crash later
  brings the classic interface back at the next start (trial mark).
- Security: QML is local and trusted; pages cannot reach it (no WebChannel, no page object); the
  engine loads no remote address (interceptor) and sends no request but for local files (its network
  access), and shows titles and tooltips as plain text.
- Performance: one more scene graph per window; idle costs nothing measurable here.
