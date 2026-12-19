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

### The long functions of AUTOMAT's tools, one at a time (2026-12-06)

The owner's order of 2026-12-06: tidy them in small steps, each proposed to AUTOMAT's conversation, which
reads it and brings it in. Each step is one function, and is bound by the same rules:

- It changes no behaviour. The function becomes a few named steps, each under 100 lines, in the same order.
- It is shown to be the same before and after: the old and the new tool are run on the same inputs and give
  the same result (records, findings, verdicts, in the same order). That covers the real repository and a
  copy with faults put in, on top of the tests that already hold the tool.
- Its entry leaves `LONG_KNOWN` in `tests/test_code_order.py`, so it cannot grow back.

The steps, the least risky first. A guard that judges the AIs comes last, after its tests have grown.

1. **`inventory.discover`** (293 lines): done. It is now eight named steps: the PKGBUILD, the Python
   imports (vendored, translation runtime, Arch modules, PyQt's modules), the programs ike/ starts, the
   crates, the workflows, and what I.K.E. carries from others. Their shared state is one small class,
   `_Found` (`add`, `finding`, `covered`). The same 221 records on the repository, and the same 225
   records and 6 findings on a copy with an undeclared module, an unknown build tool and an unknown
   program.
2. **`maintenance-ledger.update`** (237 lines): done. It is now ten named steps, in the order of its old
   numbered sections (main moved, new dependencies, updates, sources unreachable, retries, the candidate,
   each component's branch, Arch on main, finished, housekeeping). Their shared state is one small class,
   `_Day`. The old and new tools were compared on the real inputs of a daily check (run 47617002569: its
   ledger of 97 entries, inventory, status, report and AI work) and on twelve variants: days later, the
   first run, no status, half the components gone, many updates (vulnerable, refused, a new dependency),
   main moved with Arch failed, every source unreachable, long retries with their notes, and failing
   checks. Every ledger and every notice came out identical.
3. **`autofix-reserve.main`** (236) and **`one_model`** (167): done. `one_model` asks one model in named
   steps: within the provider's budget, after a request that stopped (reasoning off, busy, a limit per
   minute, too large), and the answer applied and checked; its counters are one small class, `_Asking`.
   `main` is the command line, the failure's files, the quota's budget, one provider asked (fitted to its
   limit), the chain after each outcome and the final status; the chain's state is one small class,
   `_Chain`. The old and new tools were compared with every provider, quota and answer scripted the same:
   `one_model` on 30,000 random runs (every outcome: a fix, refused, cannot be fixed, a loop, refit, each
   stop), `main` on 6,000 chains (each provider and outcome, OpenRouter's new free models, quotas or none,
   the watchdog, earlier patches, files missing or a link): the same results, logs, requests and files,
   all identical. A first version of `main` gave OpenRouter's new models the request's size before it was
   fitted; the comparison caught it, as it catches that change put back on purpose.
4. **`autofix-plan.decide`** (215) and **`main`** (151): done. `decide` keeps its first checks and then
   three named steps: a failure the plan handles by itself (rerun, wait, skip), the branch a fix goes to,
   and the fix's plan. `main` is the run read with what `decide` needs, the plan, the text the fixing
   AI is given, and the two side entries (a refused fix, a builder's work); the plan's outputs are
   written in one place (they were written three times) and the AdBlock engine's branch test is one
   function (it was written twice). The old and new tools were compared on 129 real failed runs (Tests,
   Arch Linux, Arch testing, Security, the daily candidate and check, with their jobs) and their
   variants (branch, attempt, event, actor, tip, Tests' result, an open fix, the commit's message, open
   reports): `decide` gave the same plan in 594,432 cases out of 594,432; `main`, with GitHub answering
   the same for both (logs missing, an engine that did not compile, GitHub unreachable, earlier attempts,
   Arch versions, a builder's and the engine's branch), wrote the same plan, outputs and failure text in
   1,807 cases out of 1,807.
5. **`no-regression.observations`** (220), **`compare`** (114), **`_judge_part`** (113) and
   **`run_browser`** (108). `observations` is done: what each level recorded is now four named steps
   (the requests, the pages' elements, the probe page, the engine's settings and headers) and the
   switches one more. The old and new tools were compared on the raw records of a real run (main and
   candidate, 4,776 observations each) and on variants: every section alone and every one left out,
   each level set, a probe page with no result, no measure at all and a hook of an older copy. All 416
   came out identical. `compare` is done too: the errors that make a comparison unreadable, one
   observation judged, every observation judged into rows, the pending rows settled (necessity, a
   person, worse) and the report. The old and new tools were compared on the same real snapshots, each
   against the other and against itself, and on 48 copies with 5 to 1,000 observations removed, emptied
   or changed, with and without evidence, with a person's allowlist and with the shared data missing:
   all 416 came out identical (verdicts pass and fail, rows worse and accepted). `_judge_part`, the
   judge of one part of a disguised value, is done: a part not read, the real value seen more often than
   chance, a text, a list of names or a number closer to the real one, and how the disguise is drawn.
   Every call `compare` made on those snapshots (548 distinct parts) and 16 variants of each (sessions
   redrawn, the real value in every session, fewer sessions, Off not read or changing, a part that failed,
   a part hidden on main) gave the same verdict in 9,316 cases out of 9,316. `run_browser` is done
   too: the profile, the hook's plan, the run's certificate authority, I.K.E.'s environment, the other
   machine's, the users' configurations and the run itself; an argument always left empty is gone. With
   the browser and certutil answering the same for both, the old and new tools made the same calls, wrote
   the same files and returned the same result in 1,296 cases out of 1,296 (each mode, settings or none,
   a certificate authority or none, results, none, a time-out, certutil missing, no compiler for the
   other machine's library, the other machine and the users' configurations); the real check, started
   twice on the browser, passes.
6. **`ai-work.merge`** (159), **`automerge.decide`** (126) and **`main`** (161), and
   **`automat-drill.gather`** (137). `ai-work.merge` is done: its four numbered sections are named steps
   (the autofix runs' outcomes, today's filter-list findings, the work in flight, a new lists analysis).
   The old and new tools were compared on the real ledger and AI work of a daily check (run 47617002569)
   and on variants: days later, lists missing or every list failed, no run, retry caps, random outcomes of
   real and unknown work, an empty ledger, retries due, work stuck or testing too long, and one or two
   lists analyses allowed at once: all 5,832 ledgers identical (2,635 of them starting work again, 1,511
   telling the owner). `automerge.decide` is done: the pull request's own checks, its commits' messages,
   its files (tests, workflows, protected), the automatic fix of main or a candidate's branch, and the
   checks of its last commit. Compared on 90 real pull requests of the automation with their commits,
   files and checks (19,866 variants) and on the 181 calls the tests make, with 14 variants each (2,715:
   351 merge, 386 wait, 1,978 person): all identical. `automerge.main` is done: the pull request's
   contents, the refresh of one in conflict, the verdict read again while a check runs, the refresh of one
   behind main and what follows a merge; the allowed-branch filter and the one merge call stay in `main`
   itself, where its structural test reads them. With GitHub, git and the judge scripted the same, 4,000
   runs of 4,000 made the same calls, prints and outputs (a version that kept one round's evidence for the
   next was caught on purpose). `automat-drill.gather` is done: the newest drill pull requests, one drill's
   row, its AI commits and reviews, the bot's comments, each break's state with the tests of a commit read
   once, and AUTOMAT's attempts and quota. Every GitHub answer of a real report (114 calls, three drills)
   was recorded once and replayed: the recorded report came back, and with answers failing one at a time
   or in random groups, with and without memory and quota, 446 reports of 446 were identical. (The drill and its
   tool were deleted on 2026-12-19: AUTOMAT works on real maintenance only.)
7. **`fix-guard.page_tree_problems`** (802 lines; its inner `visit` alone was 282): done. The checker of
   I.K.E.'s page scripts is now a class, `_PageJudge`: the state every rule shares, the questions about
   names and targets, rule (f) on definitions, what new code may call, a new statement's place and the
   configurations' limits, and the walk, whose rules are eight named groups run in the same order as
   before (none over 70 lines; `page_tree_problems` itself is 20). A closure never called (`constant`), an
   argument never read and a second reading of the change's literals are gone. Five commits, one a group.
   The corpus (kept outside the repository): every pair of versions of the ten page scripts in git (3,225),
   the commits of every pull request off main that changed one (10), every patch of a page script the AIs
   wrote in the replayed cases of the last two weeks (71 from 1,254 artifacts), the 277 calls the tests make, 8,000
   additions put at random in the scripts' blocks (their statements, AI-like wraps and a list of risky
   lines), 2,463 additions aimed at the lines still unreached, and 204 copies of old wraps with names
   renamed (judged with an engine-renames.json naming them). The old checker reached 543 of the 554
   statements of page_tree_problems on it; old and new gave the same list of problems, text and order
   included, in 14,250 cases out of 14,250 (7,714 + 2,440 refused by a rule, 818 accepted, 3,245 with an
   old statement changed, 33 that do not parse), and so did each of the four commits before the last. A
   first version of the last commit made `covered` call itself; the comparison caught it. (On 2026-12-07
   `page_tree_problems`, `_PageJudge` and the rest of the old chain's rules were removed: one rule set
   remains, `tools/automat-rules.py` with `fix-guard.danger_problems`. The same day the copies of that
   list went too: the merge's `FORBIDDEN_FILES`, its own Rust and wrapper checks and the second
   no-regression check, fix-guard's map of tier B and the context's list of hidden files; each now reads
   `automat-rules.allowed_path` or `danger_problems`.)
8. **The five copied pairs** (`gh_api` three times, a JSON reader, a junit file name): one copy each,
   taken in the step that next touches them.

## I.K.E.'s long functions, one at a time (2026-12-06, for 1.2.0)

The same rules as AUTOMAT's tools above: one function a step, the same behaviour, its tests first, and
the old and the new compared on the same inputs, real ones and variants, with a change put in on purpose
to show that the comparison sees it. The comparisons run outside the repository.

1. **`Interceptor._intercept`** (220 lines), the request interceptor, the heart of the protection. First
   its tests: the old code was traced while the tests ran, and 54 of its 272 lines were reached by none
   (the filter lists' redirects and rewrites, a blocked page kept for the window, the sensitive services'
   own pages, Accept-Language, a request with no page and no initiator). Three tests were added for them
   (`tests/test_referrer.py`), all passing on the old code. Then 52 faults were put in the old code on
   purpose, one at a time, each run against every test that reaches its line: 26 were caught, 22 went
   unseen and 4 were reached by no test (a refused home-network request counted all the same, a new page
   keeping its counts, a Referer already right written again, the cookie notice lists alone ignored...).
   Five more tests were written for those, eight in all, and every one of the 52 is now caught.
   Then the split: the request as the steps read it is one small class, `_Request` (the address, the page
   it belongs to, its level, the host and method read once the level is not Off), and `_intercept` is the
   order of the steps, each a method that says what it decides: the home network refused, the level Off,
   hands off (sensitive services, payments), the workers refused, signing in as Firefox, a new page
   starting, the page's own address changed (a tracker skipped, https, tracking parameters), the free
   way, the filter lists, and the headers of the protection. Every comment was kept, in the step it
   explains. While the tests that drive the interceptor ran, every real request (5,356, 4,845 of them
   different) was judged by the old code and the new, each on a recording copy of the request and of the
   shield's state, and each different one again in 48 random variants (each level, the switches, a site's
   own level and options, the resource type, the method, no initiator, other addresses and headers, a
   state already holding the address, I.K.E.'s own and private pages): 232,560 variants. Every action
   (blocked, redirected, each header, each count and note, an error) and the state left behind were
   identical; a fault put in the new code on purpose (one header left out for one address) was seen at
   once. Its cost: about 1 µs more for a request of a web page (12 to 35 µs before), the steps
   being calls of their own, which is 0.4 ms over a page of 400 requests.
2. **`IkeSchemeHandler.requestStarted`** (116 lines), what answers the `ike:` addresses. The new tab
   page's own actions (open, engine, tile, greet, panel choice, menu, layout, icon) are each a method,
   found in one table, and the session's key is checked in one place before any of them; what I.K.E.'s
   pages show is one more step, `_serve`. Its five copies of the same four lines that answer with bytes
   are one, `_reply`. The old and the new handler answered 16,410 addresses alike (every path with every
   key, query and initiator, and the 179 the tests asked for, with their own key and with the
   session's): the same refusal, redirect, reply with its type and bytes, and every call into the
   shields; a fault put in on purpose (one action that no longer checks the key) was seen at once.
3. **`Config.load`** (132 lines), what a profile of before becomes when today's I.K.E. reads it. Its
   tests first: a new file, `tests/test_settings_upgrade.py`, holds each step (old defaults, the toolbar,
   renamed and removed choices, levels, values out of their choices, the welcome, the filter lists of
   each version, a withdrawn list's copy). Of 45 faults put in the old `load` on purpose, 42 are caught;
   the other 3 cannot change a result (a later step of the same upgrade does the same). Then the split:
   `load` reads the file and runs the steps in their old order; the defaults that changed once, the
   toolbar's moved buttons and the choices of before are three functions of the module, the filter
   lists of each version one method (`_lists_upgrade`). The old and the new read 40,086 settings files
   alike, the same data in the same order and the same list copies deleted (2,450 of them): every file
   the tests wrote, damaged and odd ones, and 20,000 random profiles of every age, in the profile's own
   place and elsewhere; a fault put in on purpose (one toolbar list left out) was seen at once.
4. **`contextmenu.build`** (231 lines), a page's right-click menu. Its test first: a new file,
   `tests/test_page_menu.py`, builds the menu for every kind of click (a link, a mail address, pictures,
   a video and a sound with their state, selected texts, a field with a misspelled word, the page, a
   private window, the new tab page) and checks each entry in its order, off or ticked; of 30 faults put
   in the old `build` on purpose, all are caught. Then the split: the menu being built is one small
   class, `_PageMenu` (what the click was on, and how an entry is added, copies or opens a tab), and
   `build` adds its parts in their old order: the link's entries, the picture's or the media's, a PDF's
   app, the spelling suggestions, the text's, the page's, the watcher's and "Inspect element". The old
   and the new built 5,000 random menus alike (every kind of click and its flags, private or not, each
   window extension on or off, the new tab page, the desktop's apps or none), every entry with its
   text, state, tip and icon, and each of the 63,501 entries chosen did the same calls; a fault put in on
   purpose (one spelling suggestion fewer) was seen at once.
5. **`SettingsDialog.apply`** (164 lines), the Settings' OK and Apply. Its tests first: the lines of the
   old `apply` the tests reached were traced inside the browser, 145 of 153; one test was added for the
   other 8 (`tests/test_settings.py`: the hidden tiles shown again, dark mode, the Dark Engine's look, the
   search engines' colours, a photo that cannot be used). Then the split: `apply` takes the pages in
   their old order, each a method (general, appearance, extensions, window, dark mode, search,
   protection, tabs and system, new tab page, background photo), and then saves and tells the windows.
   Inside the real browser, the same random choices on every page of Settings (switches, lists, sliders,
   texts, the filter lists, a city, a photo) were applied by the old code and by the new, 300 times: the
   same settings, the same calls in the same order and the same state of the dialog afterwards; a fault
   put in on purpose (a change of the weather's unit no longer noticed) was seen at once.
6. **`IkeStyle._own_menu_item`** (117 lines), one row of a menu where I.K.E. draws the menus. Its
   tests are the pictures of the open menus (`tests/test_menus_125.py`: every icon and capital in the
   middle of its row, the texts and the shortcuts each on one edge). The row is now one small class,
   `_MenuRow`, and its parts each a method in the old order: a separator or a section's name, the
   highlight, the switch or round mark, the icon, the text with its shortcut, a submenu's arrow. The old
   and the new drew 4,000 random rows (each kind, checked or not, on or off, under the pointer or not,
   left to right and right to left, with or without icon and shortcut, too long, three palettes, two
   fonts in three sizes) into pictures that are the same to the last pixel, with the painter left as it
   was; a fault put in on purpose (the highlight 1 % more opaque) was seen at once.
7. **`WelcomeDialog.__init__`** (108 lines), the welcome of the first start. Its test first: a new file,
   `tests/test_welcome.py`, walks the four steps (each count, question and choice, Back and Next) and
   checks what Skip and Done keep (only what changed, the protection applied again only for a new level,
   the default browser asked only when ticked); of 18 faults put in the old dialog on purpose, all are
   caught. Then the split: the constructor lays out the dialog in its old order, the heading, each step's
   page (one method builds a page from its widgets; the language, the levels and the search engine are
   each a method) and the buttons. The old and the new dialog, shown on the same settings (each level,
   known or not, each engine in use), were compared after 1,768 random actions in 400 dialogs (Next,
   Back, Skip, Done, a step, a level, an engine, the switch, a language), every widget of it each time
   (its kind, order, text, font, place and size, state, buddy) with the settings written and the calls
   made: all identical; a fault put in on purpose (a level's line 1 pixel closer to the next) was seen at
   once.
8. **`EnginePanel.__init__`** (119 lines), the Dark Engine's panel under the toolbar's button. Its test
   first (`tests/test_dark_engine_panel.py`): the panel's rows in their order, each control with its name
   for a screen reader, and what this site's switch, the one for sites dark already, a slider moved with
   the keys, Reset, the Settings link and the switch for every site do; of 14 faults put in the old
   constructor on purpose, all are caught. Then the split: the constructor lays out its six numbered
   parts, each now a method (the head, this site, the styles, the sliders, sites dark already with Reset,
   the Settings link), then its timers and what each control does. Put back in place, the methods give
   the old constructor statement for statement, but for `Switch`, imported once at the top as the other
   panels do. The old and the new panel, on the same settings (dark mode on, off or automatic, each
   method, looks in and out of range, a site or none, a web page or not, four languages), were compared
   after 4,408 random actions in 300 panels: every widget and timer, the settings and every call into
   the window and the application, all identical; a fault put in on purpose (the sliders' rows 1 pixel
   further apart) was seen at once.
9. **`TranslatePanel.__init__`** (125 lines), the translate panel under the toolbar's button. Its test
   first (`tests/test_local_translate_panel.py`): the panel's rows in their order, each control with its
   name for a screen reader, the engine's state read again each second, the kind of models, the page's
   language, the three switches of the site and the language, a private window's note. Of 28 faults
   put in the old constructor on purpose, 25 are caught; the other 3 cannot change what is seen (the
   panel's opening hides or shows the download card, tints the title and reads the engine's state again
   anyway). How a panel's parts are read is shared with the Dark Engine panel's test
   (`tests/panelparts.py`). Then the split: the head, the languages' card, Translate, the engine's
   progress, the download's card, the switches with the Settings link, the footer, and what each control
   does, each a method. Put back in place, the methods give the old constructor statement for statement,
   but for `Switch`, now imported once at the top (the panel's switch rows no longer take it as an
   argument). The old and the new panel, on the same settings and pages (private or not, the page's
   language, loading, translated or busy, models installed or missing, the engine supported or not),
   were compared after 4,509 random actions in 300 panels (the three choices, the switches, Translate,
   a recording download started, cancelled and finished each way, the Settings link, the timer, the
   page's language and the engine's activity changing): every widget and timer, the settings and every
   call into the window, all identical; a fault put in on purpose (the progress bar 1 pixel taller) was
   seen at once.
10. **`ShieldPanel.__init__`** (153 lines), the shield's panel. Its test first
   (`tests/test_window_parts.py`): the panel's rows in their order, the order of the keyboard's Tab
   through them, and what the advanced controls, the time zone and English, both levels, the master
   switch, Repair, This site works fine, the workers' button, the permissions, Undo the repair and the
   settings' button do; of 36 faults put in the old constructor on purpose, all are caught. Then the
   split: the panel's widgets are made by five methods in their old order (the head, the levels, the
   advanced controls, the diagnosis and its buttons, the time zone and English), because that order is
   also the order of the keyboard's Tab; then one method lays out the rows and one says what each
   control does. Put back in place, the methods give the old constructor statement for statement. The
   old and the new panel, on the same settings and pages (each level for the site and for all, a site's
   options and repairs, a host or none, counts with workers or not, permissions, the octagon's state and
   the diagnosis's finding, a confirmed page, private or not, four languages), were compared after 4,447
   random actions in 300 panels: every widget, the Tab order, the settings and every call into the
   window and the application, all identical; two faults put in on purpose (two parts made in the other
   order; the HTTPS option kept as 0 rather than off) were seen.
11. **`PrintPreview.__init__`** (205 lines), the print window. QtPdf's Python module is installed by
   the Arch job alone, so its test of the print window ran nowhere else; a new test
   (`tests/test_print_preview.py`) stands in for QtPdf's view and document (the engine still makes the
   real PDF) and checks the choices in their order and the keyboard's Tab order, the sheets' own buttons,
   the layout asked of the engine, the destination, the pages and copies, Save, the page's own backgrounds
   setting given back and a closed tab; of 32 faults put in the old constructor on purpose, all are
   caught. Then the split: the window's state and timers, the sheets with their bar, and the choices
   (the destination, the pages and copies, the paper, the backgrounds and the buttons, each a method,
   each under a heading made by one small method that was a function inside the constructor), then what
   each control does. Put back in place, the methods give the old constructor statement for statement,
   but for the lazy imports, each now in the step that uses it. The old and the new window, with the same
   stand-ins and a recording page (PDFs delivered made, empty or late, printing finishing well or not,
   printers or none, four languages), were compared after 2,899 random actions in 300 windows (every
   choice, Print and Save with a file or none, the system's printer window, the timers, a closed tab,
   Cancel): every widget, the calls into the page, the file written and the window's state, all
   identical; two faults put in on purpose (a heading 1 pixel closer; a change of copies no longer
   counted) were seen.
12. **`BrowserWindow._build_central`** (133 lines), the window under its toolbar. Its test first
   (`tests/test_window_parts.py`): the tabs across and down the side, the side panel and the page's area,
   each part's settings and order, what each button, signal and menu of the tabs asks of the window, and
   what the window does itself (the current tab, a tab moved in either list, the panel's width kept, its
   hiding); of 24 faults put in the old method on purpose, 22 are caught and 2 change nothing a user can
   meet (the panel's narrowest width and its edge line are set again by the code that lays out the tabs).
   Then the split: the tabs across, their row, the tabs down the side, their panel, the page's area and
   the splitter between the panel and the page, each a method, called in the old order so that every
   widget is made when it was before. Put back in place, the methods give the old method statement for
   statement. The whole window of the real browser, old and new, was compared in six set-ups (tabs across,
   down the side, with only their icons, hiding, the bookmarks bar always shown, the toolbar's buttons
   moved): the first window, after the tabs are moved across or down, with the find bar open, a private
   window and a second one, about 670 widgets and objects each (kind, name, parent, order, geometry,
   font, colours, texts, layouts, timers) and the keyboard's Tab order: all 60 identical. Two runs of the
   same code first showed what Qt settles on its own time (hidden scroll bars' sizes, the bookmark
   folders' menus filled later, a single-shot timer's running flag), left out of the comparison; two bars
   swapped on purpose were seen.
13. **`BrowserWindow._build_menus`** (235 lines), the actions of the menu bar, the ☰ menu and the
   toolbar's buttons. Its test first (`tests/test_window_actions.py`): in a window whose every target is
   a stand-in that records what it was asked, each entry is triggered (twice where it can be ticked) and
   its keys, tick, data, icon and tips are read, with the menus that carry entries, the menus filled when
   they open and a private window's own; of 42 faults put in the old method on purpose, 41 are caught and
   one changes nothing (Escape's switch, set again whenever the window is laid out). Then the split: the
   function inside the method that made a menu became the window's own method, `_new_menu`, and the
   actions are made by group (shared, named, View, History and Bookmarks, Privacy, Extensions, Tools and
   Help), then the menu bar and the ☰ menu, the toolbar buttons' menus and the shortcuts with no entry,
   in the old order. Put back in place, the steps give the old method statement for statement, but for
   the two short names of the window's action maker and of the page's actions, now taken again in each
   step that uses them. Every action and menu of the window in the real browser, old and new, was
   compared (the first window, a private one and a second one; in English and Italian, with the menu
   bar and the tabs down the side, with extensions on and another level): 122 actions of the window
   itself, the menu bar and the ☰ menu with their submenus, all 84 parts identical, twice the same with
   the same code; a key added on purpose to one entry was seen.
14. **`BrowserWindow._build_toolbar_buttons`** (258 lines), the navigation bar. Its test first (in
   `tests/test_window_actions.py`, sharing the menus' stand-ins): each button triggered, with its keys,
   tick, icon, tips, menu and the movement it makes when clicked; the address bar's lock, search engine
   and shield, each with what it asks; the bar's order, the shield's panel and scrolling, the ☰ menu's and
   "more" buttons, the arranged buttons by their names, the bookmarks bar under it and a private window's
   purple; of 50 faults put in the old method on purpose, 44 are caught and 6 change nothing (each value
   is set again by the code that lays out the window: the shield's icon size, the engine's tip, the store
   button and "more" hidden, the private window's button, the bookmarks bar's own row). Then the split:
   the bar, the fixed buttons, the address bar, the site information, the search engine, the shield, the
   store button, the buttons the user arranges, the ☰ menu's and "more" buttons, the arranged buttons by
   name, the bookmarks bar, in the old order. Put back in place, the steps give the old method statement
   for statement, but for the short name of the style's pixmaps, taken again in each step that uses it.
   The whole window (the six set-ups of step 12) and every action and menu (step 13), old and new, were
   compared: all identical (one more thing Qt settles on its own time was seen between two runs of the
   same code and left out: an animation alive only while it plays, and the thin line under the bars
   raised over its neighbours a moment later); a search engine button 2 pixels larger, put in on
   purpose, was seen.
15. **`Shields.apply_settings`** (120 lines), the engine settings and I.K.E.'s own page scripts of each
   profile. Its test first (`tests/test_page_scripts.py`): each choice that adds, drops or shapes one of
   the scripts is changed in turn and the profile's scripts are read in their order, with their world,
   injection point and frames, the protection's settings (the level, each site's own, the signal not to
   be tracked, Firefox's identity for signing in, the sites without the noise, the workers kept out), the
   cookie notices' sites, the languages asked of sites, WebRTC, the steps asked and a private window's
   profile; of 35 faults put in the old method on purpose, all are caught. Then the split, as agreed with
   AUTOMAT (each block of a script moved as it is, with its own lines): `apply_settings` keeps its name and
   arguments and gives each profile to `_apply_to`, which calls the steps in the old order (the engine
   settings, I.K.E.'s scripts taken out, then the media controls', automatic scrolling, the passwords',
   the backdrop, the user's scripts, the protection's with its settings and sites, the cookie notices').
   The protection tables stay where they were, at the module's level. Put back in place, the steps give
   the old loop statement for statement, but for the short name of the settings and the import of the
   extensions, taken again in each step that uses them, and the cookie notices' step ending with a return
   where the loop went on to the next profile. Old and new were run on the same shields and profiles (a
   window's and a private one's) in 2,000 random settings (each level, each switch, sites' own levels and
   options among the sign-in sites, the sensitive services and others, the media sites, the languages):
   all 25,917 scripts (name, world, injection point, frames, source) and the engine settings identical; a
   site of a strong level put by mistake among the cookie notices' exceptions was seen.
16. **`IkeApp.__init__`** (111 lines), the application object made at the start. Its test first
   (`tests/test_app.py`, started through a copy of the start that watches it): each part made in
   its order with what it is given, the steps it calls (the protection prepared, the font check and the
   battery saver started, the program's icon, the encrypted DNS, the profile, the extensions guarded),
   the attributes in the order they are set, the protection's links (the diagnosis, the user's scripts,
   the passwords' script), each part's owner, the icon of every size there is, the cookies refused on
   I.K.E.'s own network access, each timer's interval and state, and each signal of a part reaching the
   step that answers it (the new tab page's at the next turn of the event loop); of 44 faults put in the
   old method on purpose, all are caught. Then the split: the protection, the user's own data and the
   updater, the services (site icons, the store, the network, the weather), the icon, the profile, the
   timers and the parts idle until used, in the old order. Put back in place, the steps give the old
   method statement for statement, but for the three imports of the protection's step, now next to the
   import of the effects, as the import order asks (the effects and the protection are already loaded by
   then); the same test, old and new, gives the same parts, order and links.
17. **`main`** (161 lines), the start of the program and what it does after the end. Its tests first
   (`tests/test_app.py`, three starts through a copy of the start that notes each step): the command
   line read (an unknown option said, never handed to Qt), the folders, the site data cleared, the
   engine's switches, card, fonts and scheme set before Qt, Qt's names, the language, its direction, the
   style, icons and theme, Qt's own texts, the application made in the protected time zone with Python's
   search for cycles held until then, the first window or the welcome, the notice of the engine's
   protections, and after the end the filter engine closed, the graphics trial kept, the downloads let go,
   the site data cleared only when chosen and not on a restart, and I.K.E. started again with its
   profile; of 45 faults put in the old function on purpose, all are caught (five only once the tests
   looked closer: the card for everything, the direction before Qt's own texts set it, the texts
   installed, a private first window, the choice to clear). Starting as root and handing addresses to a
   running I.K.E. keep their tests in `test_engine_switches.py` and `test_security.py`. Then the split:
   `main` keeps the order and its returns, and the steps are the command line, the refusal as root, the
   engine before Qt, Qt's names, the hand-over, the interface, listening for later starts, the engine's
   notice, the end and the start again; Qt's application, the application object made in the protected
   time zone with Python's search for cycles, and the first window stay in `main` itself, where
   `test_speed_144.py` reads their order (a first try moved them into steps and that test said so). Put back in
   place, the steps give the old function statement for statement, but for the modules a step imports
   again (the fonts, Python's collector, the languages, the site data) and the two steps whose answer
   decides main's return (said as `return _refuse_as_root()` and `if ... _handed_over(...): return 0`),
   compared by hand: the same lines.

### Errors caught by name, and the stricter lint (step 4)

Where a module was touched anyway, each `except Exception` was read with the code it guards. When
the step can fail in one known way, the clause names it, a test makes that failure happen, and a fault
(the clause narrowed further, or the failure's handling changed) is caught by the test; when it guards
a call into the engine, the desktop, the network or a native library, or a thread whose signal must
always come back, it stays and a comment says why. Comments alone leave each file's parse tree
identical, checked file by file.

- **Named, with tests**: the downloads list and bounce tracking (`sqlite3.Error`, and a bookmark that is
  not text), the welcome's default browser (`OSError`, `ValueError`), the store's commit
  (`ImportError`, `RuntimeError`: no Qt or no application), the system language (`ValueError`,
  `locale.Error`), the greeting's country (`ImportError`, `AttributeError`); 22 faults, all caught.
  Then 19 more: the spell checker and the hand-over's images (`ImportError`), a tab whose page is gone
  (`RuntimeError`, in the resources per site, the memory of tabs and the desktop's search), the command
  bar and the desktop's bookmarks (`sqlite3.Error`), a language pack or file of the wrong shape and an
  extension's texts (the errors of reading and parsing, named once and shared); two calls in default
  arguments taken out (`resources`, `plasma`); 51 faults, all caught, with the tests added to each
  module's own test file (`test_dialogs.py` and `test_extensions.py` new, those modules had none).
- **Kept, with a comment saying why**: the filter engine's adapter (17), the user's scripts (5), the
  passwords' library (1), encrypted DNS (2), the page view (2), the redirect check, the revocation lists'
  download, the engine's version check and the desktop's notice (1 each), the window (3), the
  protection (7, one more already explained), the application (7), and others in Settings' styles,
  translation, downloads, the look-alike bar and the site permissions, the desktop's message bus (6),
  importing another browser's data (2), an extension's package and a note of the hand-over. YouTube's ad blocking is not
  touched, not even by a comment; the updater is the update channel and stays as it is.
- **Lint** (`ruff`'s bug rules, B and C4): the findings in `ike/` are fixed where the code was: a call
  in a default argument (a download's private flag, read once before the connection), an unused loop
  index, a port read only for its check, a list copied with `list()`, a set built in one expression.

## Left for the owner

These are not small, targeted changes: each is a restructuring of code that
works and is covered by tests, so none was done.

1. **The window is one class of 185 methods** (`BrowserWindow`, 3,568 lines
   in `ike/window.py`, with 102 more in `WindowFeatures`): done for 1.2.1
   (the owner's order). Its parts are modules of their own, as `features.py`
   already was, each a plain class `BrowserWindow` inherits: `windowbuild.py`
   (how the window is built), `windowmenus.py`, `windowlayout.py`,
   `windowtabs.py`, `windownav.py` (navigation and page state),
   `windowpanels.py`, `windowlibrary.py` (bookmarks and history menus),
   `windowabout.py` (files, settings, updates, About), `windowclean.py`
   (a site's data cleaned) and `windowparts.py` (the find bar, the navigation
   and bookmarks bars, icons, the history's day names). `window.py` keeps the
   class, its constructor and Qt's events (245 lines).
2. **Settings is one class of 84 methods** (`SettingsDialog`, 1,905 lines):
   done for 1.2.1. The dialog is `settingsdialog.py` (its constructor,
   closing and the search box's keys); its frame (`settingsframe.py`: the
   list, the tabs, the search, `apply`) and its pages (`settingsgeneral.py`,
   `settingslanguage.py`, `settingsappearance.py`, `settingsnewtab.py`,
   `settingssearch.py`, `settingssites.py`, `settingsprotection.py`,
   `settingsextensions.py`) are plain classes it inherits; each page builds
   and saves its own settings. `dialogs.py` keeps the other windows and the
   helpers they share.

   Both were pure moves: every method kept its text. The proof: every
   member of both classes, as Python resolves it, compared before and after
   (its instructions, constants, names and what each global name it reads
   is bound to): 356 members of `BrowserWindow` and 17 names of its module,
   123 of `SettingsDialog` and 32 of `dialogs.py`, all the same. Tests
   changed only where they import a moved name or patch a moved module's
   global.
3. **The 18 long functions**: done for 1.2.0 (above, "I.K.E.'s long
   functions, one at a time"): each split into named steps with its tests
   first; none is left in `ike/`, and `Settings.apply` too is now a list of
   steps (the one object per page of point 2 is still the owner's to choose).
4. **`except Exception` 109 times**: done a module at a time for 1.2.0. Where
   the step can fail in one known way the clause names it, with a test of it;
   where it guards a call into the desktop, the engine, the network or a
   native library, or a thread whose signal must come back, it is kept and a
   comment says why.
5. **Stricter lint** (`ruff` B and C4): 14 findings in `ike/`, 153 with the
   tests and tools, all of style; not turned on.

## Speed

The clean-up was not expected to make I.K.E. faster and it does not: what is
removed did not run, and the shared functions do the same work. The speed of
1.1.44 is in `tests-and-performance.md`.
