# Review dossier

For the review in the AUTOMAT conversation (Fable) before anything reaches `main`. The branch,
the exact commit and the pull request are named in the pull request itself.

## What changes

| Part | Files | Why |
|---|---|---|
| QML tab strip | `ike/qmltabs.py`, `ike/qml/*.qml` | the tabs drawn by Qt Quick over the window's own list (ARCHITECTURE.md) |
| Window hooks | `ike/windowbuild.py`, `ike/features.py`, `ike/windowtabs.py`, `ike/cybereffects.py` | install the strip when chosen; place it, restyle it, refresh it; the preview card and Cyber Effects for a QML tab |
| Choice and way back | `ike/app.py`, `ike/config.py`, `ike/settingsappearance.py` | Settings → Appearance → Interface and Tab shape; the trial mark |
| Icons | `ike/icons.py`, `ike/resources/icons/sets/cyber/` | I.K.E. Cyber Icons (ICONS.md); a theme's colour of lines |
| Theme | `ike/themes.py`, `ike/dialogs.py` | Cyber graphite; "Icon lines" in the theme editor |
| Texts | `ike/resources/lang/*.json` | the new texts in every language |
| Tests | `tests/test_cyber_qml.py`, `tests/test_code_order.py`, `tests/settings-keys.json` | see AUTOMAT-NOTES.md |

New dependency: Arch's `qt6-declarative`, already brought by `qt6-webengine`, declared explicitly
(AUTOMAT-NOTES.md). No new host, no network use, no pip package.

Off by default: `interface` is "classic"; the classic interface imports no Qt Quick module (tested).

## Tests run

Where: a cloud container, X-less (`QT_QPA_PLATFORM=offscreen`). There Qt Quick has no OpenGL and
uses its software renderer: the GPU path was **not** tested here.

- `tests/test_cyber_qml.py`: all pass.
- Also run on the branch: `test_code_order`, `test_languages`, `test_settings`, `test_gpu_all`,
  `test_icons`, `test_themes`, `test_themes_art`, `test_text_fit`, `test_switches`,
  `test_breeze_icons`, `test_interface`: pass, except
  `test_font_hidden_names.py::test_a_request_by_name_is_refused_to_a_page_only`, which fails the same
  way on `main` in that container (its fonts), not because of this branch.
- The whole suite and every check run on GitHub's machines on the pull request.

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

- Converted so far: the tabs only. Menus, Settings, the protection panel, downloads, bookmarks and
  history stay classic (ARCHITECTURE.md, "Not converted (yet)").
- The drag picture of a tab torn off to a new window is the classic one.
- A long title is cut with an ellipsis (the classic bars fade it).

## Risks

- Stability: a Qt Quick failure at start falls back to the classic tabs at once; a crash later
  brings the classic interface back at the next start (trial mark).
- Security: QML is local and trusted; pages cannot reach it (no WebChannel, no page object).
- Performance: one more scene graph per window; idle costs nothing measurable here.
