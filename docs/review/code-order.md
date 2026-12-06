# The order of the code (2026-12-04, for 1.1.44)

The owner asked how I.K.E. is written: whether the code is in order and easy
to update, to tidy it where needed, and for that order to be a strict rule
for every change from now on. This is what was found, what was done, and what
is left for the owner to decide.

## What was read

The browser's own Python, `ike/` (the pages' scripts in `ike/resources/` and
the tools and tests are not part of this review), parsed, not run:

| | |
|---|---|
| Modules | 105, 50,824 lines |
| Functions and methods | 3,045 |
| Longer than 100 lines | 18 |
| Longer than 60 lines | 45 |
| Modules without a docstring | 1 (`ike/__main__.py`) |
| `except:` with no exception named | 0 |
| `except Exception` | 109 |
| Definitions nothing uses | 6 |
| Functions written twice | 3 groups (one of them four times) |

## What is in order

- Every module but one said at its top what it is for; of the 1,261
  functions of ten lines or more, 713 (57 %) have a docstring, and the reason
  of a choice is usually written where the choice is made, with the version
  it dates from.
- One thing usually has one place: the toolbar's arrangement is one small
  model (`ike/toolbar.py`), the settings one table of defaults
  (`ike/config.py`).
- No module imports another in a circle at its top (checked on the whole
  of `ike/`).
- Unused imports and unsorted imports are already refused by the lint
  (`ruff`, rules F and I), and no `except:` is without the exception it
  expects.

## What was tidied

- **Six definitions nothing used, removed**: two colours of the close button
  (`closebutton.lit_red`, `pressed_red`), `effects._desktop_reduced`, a
  constant of the weather (`INHG_PER_HPA`), `window.fit_dark_menu`, and in
  `ike/webview.py` a way to add a script to one page (`_add_script`) with the
  step that removed such scripts at each navigation (`_reset_scripts`), which
  had nothing left to remove.
- **One function instead of four**: the four icons that are drawn by their
  own `paint()` (the download ring, an icon turning into another, the icon
  that pops in, the dot of a tab not seen yet) each carried the same
  `pixmap()` and `actualSize()`; they now share them
  (`icons.PaintedEngine`).
- **The gliding mark painted in one place**: the tab bar, the vertical tabs
  and the list of Settings each opened a painter to draw the mark over
  themselves; the mark does it (`polish.MarkGlide.paint_on`).
- `ike/__main__.py` says what it is.

In all, 113 lines less and 44 more, with nothing that is seen or measured
changed.

## The rule, and what keeps it

The rule is in CLAUDE.md ("Clean code") and AGENTS.md, for people and for
every AI agent. `tests/test_code_order.py` refuses, on every pull request:

- a module without a docstring;
- a function, class, method or constant of `ike/` whose name is written
  nowhere else in the code, the tests, the tools or the pages;
- two functions with the same body (four statements or more);
- a new function longer than 100 lines, and one of the 18 long ones of today
  growing by more than 10 lines: it must be split instead, and leaves the
  list when it is.

Two pairs of equal functions stay, each with its reason written in the test:
the two warning bars (four lines, in two modules that each decide a
warning), and a check of redirects that `ike/passwords.py` shares with the
userscripts (that file is on the signing notice's red list and is not
touched for a clean-up).

### AUTOMAT's tools too (2026-12-06)

At the owner's request the same test reads AUTOMAT's tools (`tools/*.py`, 61 modules, about 38,600
lines; names may also be used by the workflows). When the rule reached them, every module said what it
is; what it found:

- **11 definitions nothing used**, removed. Seven constants: `MODEL_TIMEOUT`, `CLASS_IT`, `RETRY`,
  `DAILY`, `COVERED_HOLDERS`, `STRICT_RESERVED`, `CI_COMMIT`. Four functions: `owner_of`,
  `_py_root`, `parse_discovered`, and `translate-update.py`'s copy of `digest`. Nothing ran them, so
  nothing changes. Two of them sat in the checkers that guard the AIs' fixes: `COVERED_HOLDERS` in
  `fix-guard.py` and `STRICT_RESERVED` in `js-parse.py`. They are worth a look, in case a check
  meant to use them was left out.
- **Copied functions:**
  - Some copies have a reason, written in the test. Each tool runs alone (`python3 -I`, which
    imports nothing from `tools/`), so a tool that uses another needs a loader of its own. And
    `tools/publish.py` signs on the owner's computer and loads no other tool.
  - Five pairs were copied before the rule reached the tools: `gh_api` three times, a JSON reader
    and a junit file name. They are listed too, to be shared when one of them next changes.
- **23 functions longer than 100 lines.** The longest is `fix-guard.py`'s `page_tree_problems`, 802
  lines: about forty inner functions sharing one state, the checker of I.K.E.'s page scripts. They
  are listed with their length of that day, like those of `ike/`: none may grow by more than 10
  lines, and none may be added. Each is split when it is next changed, with its tests first. None
  was rewritten in one go, because they guard what the AIs write.

## Left for the owner

These are not small, targeted changes: each is a restructuring of code that
works and is covered by tests, so none was done.

1. **The window is one class of 185 methods** (`BrowserWindow`, 3,568 lines
   in `ike/window.py`, with 102 more in `WindowFeatures`). Its natural
   parts (the tabs, the panels of the toolbar's buttons, the title bar and
   window buttons, the session) could each be a module of their own, as
   `features.py` already is. Gain: a change to the tabs no longer scrolls
   through the panels. Risk: every test of the interface touches it.
2. **Settings is one class of 84 methods** (`SettingsDialog`, 1,905 lines),
   its `apply()` 164 lines: one object for each page, each knowing how to
   show and how to save its own settings.
3. **The 18 long functions**: ten build an interface line by line
   (`_build_toolbar_buttons` 258 lines, `_build_menus` 235,
   `PrintPreview.__init__` 205) and read well as they are; the request
   interceptor (`Interceptor._intercept`, 220 lines) is the one where named
   steps would help most, and it is the heart of the protection: to be split
   only with its tests extended first.
4. **`except Exception` 109 times**: most guard a call into the desktop or
   the engine that may fail in ways nobody listed; each could name what it
   expects. Worth doing a module at a time, when the module is touched.
5. **Stricter lint** (`ruff` B and C4): 14 findings in `ike/`, 153 with the
   tests and tools, all of style; not turned on.

## Speed

The clean-up was not expected to make I.K.E. faster and it does not: what is
removed did not run, and the shared functions do the same work. The speed of
1.1.44 is in `tests-and-performance.md`.
