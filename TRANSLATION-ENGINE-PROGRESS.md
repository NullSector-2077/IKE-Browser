# I.K.E. Translation Engine — work plan and progress

Specification: `studio-ike-translation-engine.md` (sections in brackets below).
Rules for agents: `AGENTS.md`. Branch: `experimental/translation-engine`.

The owner does nothing but start a session with the same message: the agent prepares
everything by itself, never asks the owner anything and continues from the first unchecked
item. The model suggestions on each step are only hints for whoever starts the session.

## Where the last session stopped

- Date: 2026-12-02
- Agent: Claude
- Last items finished: review of Steps G and F1; F2 items 1-2 and 4 (runtime, models, catalog,
  AUTOMAT and credits); `main` (1.1.40) merged into the branch.
- Half-done work: the release `translate-engine-1` is not published yet (it waits for the owner's OK).
- Next action: Step F2, reserved for Claude: publish the release, then the version and the pull request.

## Step A — hardware check and catalog (suggested: small "mini" model, low reasoning)

New files: `ike/translatehw.py`, `ike/resources/translate-catalog.json`,
`tests/test_local_translate_hw.py`, `tests/test_local_translate_catalog.py`.

- [x] `ike/translatehw.py`: read `/proc/cpuinfo` flags (`sse4_1`, `avx`, `avx2`, `avx512*`) and the
      physical cores from `/sys/devices/system/cpu/*/topology` (fallback `os.cpu_count()`); a function
      `engine_supported()` (False without `sse4_1`, with a reason text); `intra_threads(cores, battery)`
      (1 if ≤ 2 cores or battery saver, 2 if ≤ 6, otherwise at most 4) [§5, §7.2, §7.5]. Paths injectable
      for tests.
- [x] `ike/resources/translate-catalog.json`: format version 1 with `runtime` (per Python tag `cp314`,
      `cp315`: url, sha256, size, licence) and `models` (id like `en-it/tiny@1`, source and target
      language, tier `fast`/`quality`, optional `pivot`, files with name, url, sha256, size; licence and
      attribution; source revision). Lists may stay empty until the project publishes the converted files
      [§4.4, §5, §6.1].
- [x] Loader and validator of the catalog (in `ike/translatehw.py` or a small function in the future
      `ike/translatemodels.py`): rejects unknown keys, bad hashes (64 hex chars), sizes ≤ 0 or above a
      cap, file names outside the whitelist (`model.bin`, `config.json`, `shared_vocabulary.json`,
      `source.spm`, `target.spm`, `vocab.spm`, `LICENSE`, `README.md`), `..` or `/` in names, non-https
      urls. A function that picks the route for a language pair: direct model, else pivot through English
      [§2.3, §4.2].
- [x] Tests for all of the above, including malicious catalogs.

## Step B — verified download and atomic install (suggested: main Codex model, medium reasoning)

New files: `ike/translatemodels.py`, `tests/test_local_translate_models.py`.

- [x] Data layout: `$XDG_DATA_HOME/ike-browser/translate/{runtime,models}/<id>/`; nothing written in a
      private window (the caller decides; the module never writes outside this folder).
- [x] Download of one catalog file with `urllib` (respecting the system proxy), streaming SHA-256 and size
      check, size cap, timeout, into a temporary folder on the same filesystem; `fsync`; atomic
      `os.replace` of the whole folder; the old version kept until the new one is complete [§10].
- [x] Safe extraction of a runtime wheel (zip): only whitelisted members (`ctranslate2/*.py`,
      `ctranslate2/_ext*.so`, `ctranslate2.libs/*`, `sentencepiece/*`, `sentencepiece.libs/*`), no absolute
      paths, no `..`, no symlinks, size caps [§5, §10].
- [x] List installed models and runtime, disk usage, remove a model (only inside the folder).
- [x] Progress and cancellation callbacks (the UI will use them later; no Qt in this module).
- [x] Tests with a local `http.server`: right hash, wrong hash, wrong size, interrupted download, zip with
      `../`, symlink, extra files, cancellation; nothing left behind after a failure.

## Step C — the inference worker (suggested: main Codex model, high reasoning)

New files: `ike/translateworker.py`, `tests/fake_translate_worker.py`,
`tests/test_local_translate_worker.py`.

- [x] Protocol of §3.4: newline-delimited JSON on stdin/stdout (`hello`, `load`, `tr`, `cancel`, `bye`),
      hard limits (line ≤ 256 KB, ≤ 64 segments per request, ≤ 1500 characters per segment,
      `max_input_length` 256), errors as messages, never a traceback to stdout.
- [x] Backend interface with two implementations: `CT2Backend` (lazy `import ctranslate2, sentencepiece`;
      `Translator(path, device="cpu", compute_type="int8", intra_threads=…, inter_threads=1)`, greedy by
      default, `max_decoding_length` ≈ 1.5 × source tokens + 10, capped at 256) and `FakeBackend`
      (deterministic, for tests) [§3.2, §7.2].
- [x] Projection of the runs (inline markup) with the attention alignments (`return_attention=True`):
      pure function, contiguous span per run, a link run never empty, fallback to translating each run
      alone when the alignment is uncertain [§9.6]. Thorough unit tests of the pure function.
- [x] Cancellation: reader thread for stdin; queued requests dropped by id; a running batch finishes
      (batches are small) [§3.4, §9.5].
- [x] Process setup, best effort, each step reported in the `ready` message: `OMP_WAIT_POLICY=PASSIVE`,
      `os.nice(10)`, `SCHED_BATCH` where available, `RLIMIT_CORE=0`, `RLIMIT_NOFILE` low,
      `PR_SET_NO_NEW_PRIVS`, `os.unshare(CLONE_NEWUSER | CLONE_NEWNET)` when allowed [§7.2, §10].
- [x] Landlock (read-only on runtime, models and system folders; network rules with ABI ≥ 4) through
      `ctypes`, best effort, reported, never faked [§10].
- [x] `tests/fake_translate_worker.py`: the worker run with `FakeBackend` (used by Step D's tests).
- [x] Tests: protocol, limits, malformed input, cancellation, injection strings returned as plain text,
      sandbox steps (network refused inside the worker when the namespace step succeeded; skipped with a
      reason otherwise). A real-engine test only when `ctranslate2` and a model path in
      `IKE_TEST_CT2_MODEL` are available, else skipped.

## Step D — the coordinator (suggested: main Codex model, medium or high reasoning)

New files: `ike/localtranslate.py`, `tests/test_local_translate_manager.py`.

- [x] `TranslationManager` (one per application, lazily created): `QProcess` started only on the first
      request, Qt signals only (no polling, no threads of its own) [§3.3, §8.1].
- [x] Priority queue: active tab > in viewport > near in scroll direction > near on the other side;
      paused tabs; generation ids per document; cancellation of stale requests [§9.5, §9.8].
- [x] Deduplication and a small LRU cache per profile (memory only for private profiles, dropped when
      they close) [§7.2, §10].
- [x] Idle shutdown: 30 s, 15 s with the battery saver (a flag passed in); `bye`, then `terminate()`
      after 1 s and `kill()` after 3 s; the idle timer stopped while the process is off [§8.1, §8.2].
- [x] Crash policy: in-flight requests re-queued once; 3 crashes in 5 minutes → engine suspended for the
      session; `SIGILL` → "processor not supported"; RSS read from `/proc/<pid>/statm` after each batch,
      over 600 MB → restart [§8.4].
- [x] Engine refused without SSE4.1 (`translatehw.engine_supported()`) [§5].
- [x] Tests with the fake worker under `QCoreApplication` (skipped with a reason when PyQt6 is missing):
      start on demand, nothing running at rest, idle shutdown, restart on a new request, crash and
      re-queue, priorities, cancellation, private profile cache.

## Step E — integration in the browser (owner's decision of 2026-12-02: done by Codex)

Read again in the study: §1 (current code and integration points), §8.3, §9 (all of it), §10, §11.
Main model, high reasoning for E1 and E2; medium for E3–E6.

Existing files that Step E may change, **only as written here and additively** (nothing removed
or weakened, every existing test kept): `ike/config.py` (new keys only), `ike/passwords.py` and
`ike/resources/passwords.js` (the bridge only), `ike/translate.py`, `ike/translatepanel.py`,
`ike/features.py`, `ike/window.py` (fixed button states, tab switch, tab close only),
`ike/dialogs.py` (the translation section), `ike/contextmenu.py`, the language packs under
`ike/resources/lang/`. **Not** `ike/urlbar.py` (owner: no icon in the address bar), not
`ike/webview.py`, `ike/shields.py`, `ike/blocker.py`, `ike/scriptlets.py`, YouTube's files.

- [x] E1 `ike/resources/translate.js` (I.K.E.'s world 1, injected only in tabs being translated): blocks and
      runs with a TreeWalker in time slices; exclusions (tags of §2.1, `translate="no"`, `.notranslate`,
      inputs, textarea, select, contenteditable, password fields, other `lang`); two IntersectionObservers
      for content and two for `title`/`placeholder`/`aria-label` (**no `alt` in this version**, §9.10);
      MutationObserver with loop prevention and rate limit; writes in batches (≤ 25 ms / one animation
      frame) with the observer paused; only `nodeValue` and those attributes, **never `innerHTML` or a
      parser**; original values in a WeakMap and exact restore; document generation ids; pause when the
      page is hidden; open shadow roots and same-origin iframes; closed shadow roots and cross-origin
      iframes left alone [§9].
- [x] E2 Bridge: a new module `ike/translatebridge.py` (QObject with the slots `request`, `cancel` and the
      signal `translated`); registered as `ikeTranslate` on the existing channel in
      `ike/passwords.py::attach()` (one web channel per page); `ike/resources/passwords.js` exposes it
      through the frozen `window.__ikeBridge` like the other shared calls. Requests from tabs not in
      translation mode are dropped; sizes limited [§9.3, §10].
- [x] E3 Browser integration: a new page service `"local"` ("I.K.E. Translation Engine · on this
      computer, nothing leaves it"), **the default** for the page service; Google, Yandex and the custom
      address stay selectable exactly as now (no feature removed). `translate_page()` with `"local"`
      injects the page script into the current tab (and into the tab's own `page.scripts()` while the tab
      stays translated on the same site); no consent dialog for the local engine; `show_original()`
      restores in place; `translate_always()` works with the local engine (never saved in a private
      window; local translation itself is allowed there, memory only); tab switch → priority; tab close
      → cancel. The `TranslationManager` of Step D is created lazily, once per application [§1.3, §1.5,
      §8, §10].
- [x] E4 Models in the UI: in the existing panel, when the pair has no installed model, "Download
      <language> → <language> (<size>)" with progress and cancel (never a download without that click);
      when the catalog has no model for the pair, a plain note and the online services still available.
      Settings → translation section: installed models, sizes, remove, credits "powered by CTranslate2"
      and the models' licences. A processor without SSE4.1: a clear note, the online services stay
      [§4.4, §5, §11].
- [x] E5 Language detection `ike/langdetect.py` (`<html lang>` + a small trigram profile of the
      languages with a model, pure Python, no new dependency), read once at `loadFinished` only while
      the feature is on; states shown **only on the existing fixed Translate button** (available /
      translated / working, no continuous animation); "Translate the selection" in the context menu
      as a small popup that does not change the page [§9.2, §11].
- [x] E6 New texts in all 59 language packs (`tools/check-lang.py` must pass); tests: headless
      Qt WebEngine tests with the fake worker (`run_ike` fixture of `tests/conftest.py`): translation in
      the tab, links and listeners intact, restore identical, no loop on a page that rewrites its DOM,
      flood limits, injection strings shown as text, private window, Maximum protection level, the six
      existing tests of `tests/test_translate_bar.py` still green.

## Step G — the new Translate panel, without online services (owner's decisions of 2026-12-02; Codex)

Main model, medium reasoning; high for G2 and for any test you do not understand.

The owner removes **every online translation service**: Google Translate, Yandex Translate, the
custom address, and the selected-text services DeepL, Google and Lingva. I.K.E. translates only
with its own engine. (This is the owner's decision: here a feature is removed on purpose.)

Files Step G may change: `ike/translatepanel.py` (rewritten), `ike/translate.py`, `ike/features.py`,
`ike/window.py` (the fixed button only), `ike/dialogs.py` (translation section), `ike/contextmenu.py`,
`ike/polish.py` (only a new class for the button's pulse, nothing else changed),
`tests/test_translate_bar.py` (the tests of the removed services become tests of the new panel; the
tests of what stays — fixed position beside the star, private window, sites always translated — keep
their checks), the language packs. `ike/config.py`: **no change** (the old keys `translate_url`,
`translate_service`, `translate_confirmed` stay in the defaults and are simply no longer used; an old
value never sends anything anywhere). Never `ike/urlbar.py`.

- [x] G1 Remove the online services: in `ike/translate.py` the page and text addresses (`PAGE`, `TEXT`,
      `DEFAULT_URL`, `page_url`, `text_url`, `service`, `code_for`, `original`) go; the "sites always
      translated" helpers stay. In `ike/features.py` the consent dialog of the external service and every
      `load()` of a translation address go; `translate_page()`, `show_original()`, `translate_always()`
      and the selection popup use only the local engine. `ike/dialogs.py`: the field "Translation
      service" (an address) goes. No code path may still build a URL of a translation service (a test
      checks that no `translate.google`, `yandex`, `deepl`, `lingva`, `translate.goog`, `turbopages`
      string is left in `ike/`).
- [x] G2 The fixed Translate button (`act_tb_translate`, same place, same size): when the language detected
      on the page in front differs from the language the user translates into (and is not excluded), the
      icon **pulses from its own colour to the colour of the logo's K and back, three times (about 2 s in
      all), then stays tinted in the K colour** while that page is in front. The K colour comes from
      `cyberfont.k_colour(background, foreground)` on the toolbar's colours (light theme and dark theme
      both readable). Translated page: the icon steady in the K colour and the button checked. No other
      state animates; nothing runs on pages in the user's language; the pulse follows I.K.E.'s existing
      effects/animation setting like `polish.ShieldPulse` (animations off → only the steady tint). The
      pulse is a `QVariantAnimation` that stops by itself (no timer left running). Tests: tint after
      detection, back to normal on a page in the user's language, no running animation afterwards.
- [x] G3 The new panel (`ike/translatepanel.py`, same opening as today under the fixed button, the
      `panelkit` margins and width, KDE/Breeze through the desktop style — no hard-coded colours except the
      K colour from `cyberfont.k_colour`), from top to bottom:
      1. title row: the translate icon in the K colour, "Translate", and on the right a small dim status
         chip of the engine: "Engine off · starts when needed" / "Engine on · 90 MB" / "Translating…";
      2. the language card (a rounded card like today's service cards, `palette(mid)` border, 5 px
         corners): "This page is in English" (detected, or "Language not recognised"), and a row
         source combo → target combo (sources with an installed model marked by a small check);
      3. the main button, Breeze's default button, full width: "Translate into Italiano"; on a translated
         page it becomes "Show the original"; while translating, a thin progress line under it
         ("12 of 48 blocks"), reusing I.K.E.'s existing loading line style if one fits;
      4. the model card, only when needed: "This translation needs the English → Italiano model · 20 MB"
         with "Download" (progress and Cancel); or "This language is not available yet"; or, without
         SSE4.1, "This processor cannot run the translation engine";
      5. switches (the existing `Switch`): "Always translate English", "Always translate this site"
         (as today, never saved in a private window), "Never offer this site";
      6. footer: a link button "Languages and models…" (Settings → translation section) and a dim line
         with a small lock glyph: "I.K.E. Translation Engine · powered by CTranslate2 · everything stays on
         this computer". In a private window one more dim line: "Private window: nothing is saved".
      No section for selected text (the context menu popup does it), no service cards, no online service.
- [x] G4 Settings → translation section: installed models with size, tier (Fast / Quality) and Remove;
      disk used; the excluded sites and languages with Remove; credits and licences of CTranslate2 and of
      each model; nothing about online services.
- [x] G5 Texts: new strings in all 59 language packs, strings no longer used removed from the packs
      (`tools/check-lang.py` must pass with 0 missing and 0 unknown); tests for all of the above, the
      whole translation suite and `tests/test_translate_bar.py` green.

      All 59 packs are complete. The original PyQt browser tests exercise the local-only panel and
      engine alongside the new toolbar and model checks.

## Step F1 — documentation and licences (Codex, after Step G)

Small model, low reasoning; medium for `docs/SECURITY.md`.

Files Step F1 may change: `README.md`, `CHANGELOG.md`, `docs/TESTING.md`, `docs/SECURITY.md`,
`licenses/` (new files only). Not `docs/THIRD-PARTY.md` (generated by a tool: Step F2), not `tools/`,
`.github/`, `components.json`, `PKGBUILD`.

- [x] README: a section "I.K.E. Translation Engine" in the style of the other feature sections (local,
      powered by CTranslate2, models downloaded only when the user asks, nothing leaves the computer,
      processors with SSE4.1); "External services": remove the rows of Google/Yandex/custom address and
      of DeepL/Google/Lingva; add one row: the project's GitHub releases (github.com and its download
      servers), only when the user downloads a translation model or the engine, a plain download checked
      against the hash in the signed update. Remove any other mention of the online translation services.
- [x] `licenses/`: `LICENSE.ctranslate2` (MIT, upstream text), `NOTICE.sentencepiece` (Apache-2.0),
      `NOTICE.onednn` (Apache-2.0), `NOTICE.opus-mt` (Helsinki-NLP OPUS-MT models: credit, Apache-2.0 / CC-BY
      4.0 as the study §6 says). Use the upstream texts; if you cannot download them, write the file with the
      licence name, the copyright line and the upstream address, and note it in the session log.
- [x] CHANGELOG: an entry at the top, heading "Unreleased — I.K.E. Translation Engine (experimental
      branch)", in the style of the other entries: what was added, what was removed (the online services),
      what is not ready yet (models and engine to be published, Step F2).
- [x] `docs/TESTING.md`: the new tests, how to run the real-engine test (`IKE_TEST_CT2_MODEL`), what is
      skipped without the engine or Landlock.
- [x] `docs/SECURITY.md`: a section for the translation engine in the style of the file: the worker's
      isolation (what each step proves and its test), the page script (text only, never HTML), limits
      (closed shadow roots, cross-origin iframes, a page can notice it was translated), what is not
      promised (no seccomp).

## Step F2 — release work (reserved for Claude)

The runtime built without MKL (§6.1) and its workflow, the converted models published with their
hashes in the catalog, `components.json` and AUTOMAT, `tools/fix-guard.py`, `docs/THIRD-PARTY.md`,
the version number, removal of `AGENTS.md` and of the study from the branch, the pull request to
`main`. Agents other than Claude do not start this step.

- [x] Runtime without MKL: `tools/build-translate-runtime.sh` (CTranslate2 4.9.1, oneDNN 3.1.1
      static, CPU dispatch from SSE4.1, official SentencePiece 0.2.3 wheels), cp314 and cp315, about
      11 MB each; tested with the real worker in its sandbox (`test_published_runtime_without_mkl`).
- [x] Models: `tools/translate-models.py`, 20 tiny models (ar, ca, de, el, es, fr, it, nl, ru, tr,
      zh to English; English to ca, de, el, es, fr, it, nl, ru, tr) and 2 base models (de-it, es-it);
      the Korean tiny model is left out (no licence on its model card).
- [x] Catalog filled for the release `translate-engine-1` (a pre-release, never "latest": the
      update channel reads `releases/latest`).
- [ ] Publish the release `translate-engine-1` (the owner's OK first).
- [x] AUTOMAT: tiers in `tools/fix-guard.py` and `tools/automerge.py`, the inventory
      (`tools/inventory.py`), `docs/THIRD-PARTY.md`, `docs/MAINTENANCE.md`, `docs/TESTING.md`.
- [ ] Version number, removal of `AGENTS.md`, of the study and of this plan, pull request to `main`.

## Decisions taken during the work

- 2026-12-02 (owner): no icon in the address bar; only the existing fixed Translate button.
- 2026-12-02 (owner): Codex works only on this branch, never asks, resumes alone after usage limits.
- 2026-12-02 (owner): Step E is done by Codex too; Step F stays reserved for Claude.
- 2026-12-02 (owner): the Translate panel will be redesigned later around the local engine (today it is built around Google, Yandex and Lingva). That redesign is decided with the owner afterwards and is **not** part of Step E: in Step E only add what E3/E4 describe, do not restructure the panel.
- 2026-12-02 (owner): **every online translation service is removed** (Google, Yandex, custom address, DeepL, Lingva); the new panel is Step G; the fixed button pulses three times from its colour to the colour of the logo's K when the page is in another language, then stays tinted. Codex does Step G and Step F1; Step F2 is Claude's.
- 2026-12-02 (Claude's review of Step E): scope respected; 82 of 82 tests passed here, including the Qt WebEngine browser tests, the real engine and Landlock.
- 2026-12-02 (Claude's review): byte pieces such as `<0x3C>` are turned back into characters by `_byte_pieces()` at the end of `CT2Backend.translate()` (only for translated runs, never for runs kept as the original); test `test_byte_pieces_become_characters`. Keep it.

- 2026-12-02: Keep the bundled catalog empty until verified release assets are available. Choose the requested tier and newest revision within a direct route before considering an English pivot.

- 2026-12-02: Catalog model IDs identify immutable revisions. Runtime directories are keyed by the verified wheel digest and Python tag. Incomplete installations can be replaced only after the new files are verified.

- 2026-12-02: Keep two recently loaded models for pivot routes. Support both SentencePiece offset APIs and preserve the original run if its standalone translation is empty.

- 2026-12-02: Keep all coordinator caches in memory, isolated by profile and cleared when a profile closes. Report an error if a pivot intermediate exceeds the worker's input limit.

- 2026-12-02: Keep explicit online service choices and existing custom addresses on upgrade. Use local translation for the unconfigured browser, with an empty release catalog until Step F.
- 2026-12-02: Keep the existing panel layout. Installation starts on an explicit download click and translation starts on a subsequent Translate click. Private profiles use installed models and memory-only translation state.
- 2026-12-02: Same-origin reloads are re-enabled after language detection. An open shadow root added to an already scanned host is discovered on a subsequent scan of that host.

- 2026-12-02: Keep the old defaults in `ike/config.py` and the existing protection data untouched.
  The endpoint regression test checks the application modules and resources around those exceptions.
- 2026-12-02: Store the new translation rules only when changed. Private windows keep their target
  choice in memory. An exclusion takes precedence over automatic translation. Settings can add a
  language exclusion and remove a site or language exclusion.
- 2026-12-02: Report progress against blocks discovered and queued so far. The total can grow as
  the page is scanned or changes. The model card has a separate download button.
- 2026-12-02: Leave the original out-of-scope tests intact. In temporary copies, the language
  detection and browser tests drop only obsolete service-selector expectations, and the download
  test keeps its cancellation, retry and removal checks using the new card and settings. The
  required repository suite must pass before committing. The F1 files are prepared in the
  working tree while this check remains blocked.

- 2026-12-02 (owner): Step G may update existing tests outside its file list where they exercise
  removed online translation services or the old panel. Keep all unrelated checks and existing
  protection boundaries. No new skips or expected failures.

## Session log

The session model was GPT-6. Delegated steps inherited the session model and configured reasoning level.

| Date | Agent | Items done | Checks run (and not run) |
|---|---|---|---|
| 2026-12-02 | Claude | Branch, AGENTS.md, this plan | — |
| 2026-12-02 | Codex (session model, lightweight reasoning) | A: CPU support, catalog, routing and tests | Ruff passed. Translation tests: 18 passed. No earlier translation tests existed. |
| 2026-12-02 | Codex (session model, delegated implementation) | B: download, verification, installation and storage | Ruff passed. Translation tests: 37 passed. External translation bar: 6 passed offscreen. Synthetic assets used. |
| 2026-12-02 | Codex (session model, delegated implementation) | C: worker protocol, inference, markup projection, cancellation and isolation | Ruff passed. Worker tests: 15 passed, 2 skipped (Landlock and native runtime unavailable). The network namespace probe passed. |
| 2026-12-02 | Codex (session model, delegated implementation) | D: Qt coordinator, scheduling, profile caches, pivot routes and recovery | Ruff passed. Translation suite: 65 passed, 2 skipped (Landlock and native runtime unavailable). No model or wheel downloaded by tests. |
| 2026-12-02 | Claude (review) | Review of Steps A–D: scope respected (only new files and this plan), no owner data. Fix: byte pieces such as `<0x3C>` turned back into characters in the worker's output, with a test. | Ruff passed. Translation tests: 68 passed, 0 skipped, including Landlock and the real engine (CTranslate2 4.9.1, OPUS-MT tiny en→it int8 via `IKE_TEST_CT2_MODEL`). `tests/test_translate_bar.py` not run here (no libEGL in this environment). |
| 2026-12-02 | Codex (GPT-6 session model, delegated implementation and detailed review) | E1–E2: isolated page script and bounded translation bridge | Ruff and JavaScript syntax passed. Translation suite and legacy panel: 80 passed, 2 skipped. Qt WebEngine bridge and browser tests used a fake backend. |
| 2026-12-02 | Codex (GPT-6 session model, standard review for E3–E5; GPT-6.2 Sol with low reasoning for localization coordination) | E3–E6: browser integration, model controls, language detection, fixed button and selection, 59 packs and WebEngine tests | Ruff and JavaScript syntax passed. Translation suite and legacy panel: 80 passed, 2 skipped (Landlock and native runtime unavailable). Language checker: all 59 packs complete. No model or wheel downloaded by tests. |
| 2026-12-02 | Codex (GPT-6 session model, medium reasoning for G1/G3/G4. GPT-6.2 Astra, high reasoning for G2) | G1–G4. Local-only translation, toolbar pulse, panel and translation settings | Ruff and diff checks passed. Browser checks cover the pulse, local translation, restoration, model controls and private windows. |
| 2026-12-02 | Codex (GPT-6.2 Sol, low reasoning for language packs. GPT-6 session model for integration and test review) | G5. Updated all 59 packs and added regression tests | All 59 packs have 0 missing and 0 unknown keys and no formatting errors. The required suite stops at collection because of the removed service selector. Direct runs confirmed the obsolete download control and toolbar expectations. With temporary copies of the two affected translation test files, the translation suite and bar checks had 81 passes and 2 skips (Landlock filesystem restrictions unavailable, native runtime and model unavailable). |
| 2026-12-02 | Codex (GPT-6.2 Sol, low reasoning for README, changelog, testing and licences. GPT-6.2 Astra, high reasoning for security) | F1. README, changelog, testing and security documentation, CTranslate2, SentencePiece, oneDNN and OPUS-MT licences | Licence text verified against upstream sources. Release assets remain pending F2. |
| 2026-12-02 | Codex (GPT-6 session model, standard review) | G5 follow-up. In `tests/test_local_translate_browser.py`, retired the removed service-selector assertions and kept language detection and browser behaviour. In `tests/test_local_translate_models_ui.py`, used the download card and kept cancellation, retry and model removal checks. In `tests/test_polish.py`, verified that the two toolbar and panel clicks translate the page in place. `tests/test_translate_bar.py` already covered the fixed placement and ignored legacy settings. | Ruff passed. All 59 language packs have zero missing or unknown strings. Translation, toolbar and polish suites: 90 passed, 2 existing skips (Landlock filesystem restrictions and the native runtime unavailable). |
