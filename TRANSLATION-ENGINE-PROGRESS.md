# I.K.E. Translation Engine — work plan and progress

Specification: `studio-ike-translation-engine.md` (sections in brackets below).
Rules for agents: `AGENTS.md`. Branch: `experimental/translation-engine`.

The owner does nothing but start a session with the same message: the agent prepares
everything by itself, never asks the owner anything and continues from the first unchecked
item. The model suggestions on each step are only hints for whoever starts the session.

## Where the last session stopped

- Date: 2026-12-02
- Agent: Codex
- Last item finished: Step E6. Steps E1–E6 are complete.
- Half-done work: None.
- Next action: Step F, reserved for Claude.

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

## Step F — release work (reserved for Claude)

The runtime built without MKL (§6.1) and its workflow, the converted models published with their
hashes in the catalog, `components.json` and AUTOMAT, `tools/fix-guard.py`, README "External
services", CHANGELOG, docs, licences, removal of `AGENTS.md`, the pull request to `main`.
Agents other than Claude do not start this step.

## Decisions taken during the work

- 2026-12-02 (owner): no icon in the address bar; only the existing fixed Translate button.
- 2026-12-02 (owner): Codex works only on this branch, never asks, resumes alone after usage limits.
- 2026-12-02 (owner): Step E is done by Codex too; Step F stays reserved for Claude.
- 2026-12-02 (owner): the Translate panel will be redesigned later around the local engine (today it is built around Google, Yandex and Lingva). That redesign is decided with the owner afterwards and is **not** part of Step E: in Step E only add what E3/E4 describe, do not restructure the panel.
- 2026-12-02 (Claude's review): byte pieces such as `<0x3C>` are turned back into characters by `_byte_pieces()` at the end of `CT2Backend.translate()` (only for translated runs, never for runs kept as the original); test `test_byte_pieces_become_characters`. Keep it.

- 2026-12-02: Keep the bundled catalog empty until verified release assets are available. Choose the requested tier and newest revision within a direct route before considering an English pivot.

- 2026-12-02: Catalog model IDs identify immutable revisions. Runtime directories are keyed by the verified wheel digest and Python tag. Incomplete installations can be replaced only after the new files are verified.

- 2026-12-02: Keep two recently loaded models for pivot routes. Support both SentencePiece offset APIs and preserve the original run if its standalone translation is empty.

- 2026-12-02: Keep all coordinator caches in memory, isolated by profile and cleared when a profile closes. Report an error if a pivot intermediate exceeds the worker's input limit.

- 2026-12-02: Keep explicit online service choices and existing custom addresses on upgrade. Use local translation for the unconfigured browser, with an empty release catalog until Step F.
- 2026-12-02: Keep the existing panel layout. Installation starts on an explicit download click and translation starts on a subsequent Translate click. Private profiles use installed models and memory-only translation state.
- 2026-12-02: Same-origin reloads are re-enabled after language detection. An open shadow root added to an already scanned host is discovered on a subsequent scan of that host.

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
