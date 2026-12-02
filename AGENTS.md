# Instructions for coding agents (Codex and others) — branch `experimental/translation-engine`

This file exists only on the experimental branch of the I.K.E. Translation Engine.
It must be removed before anything of this branch is proposed for `main`.

## Read first, every session

1. `CLAUDE.md` — the project's rules. They apply to every agent, not only to Claude.
   The most important for you:
   - **No information about the owner in the repository, ever** (name, e-mail, account,
     computer, hardware, habits, places...): not in files, comments, tests, commits or PRs.
   - Code, comments, commit messages and repository documentation in **English**.
   - Do not change YouTube ad blocking; do not reorganize menus, panels or settings.
2. `studio-ike-translation-engine.md` — the approved technical study (in Italian). It is the
   specification: follow its decisions, do not redo the study.
3. `TRANSLATION-ENGINE-PROGRESS.md` — the work plan, what is done and where the last session
   stopped. **Continue from the first unchecked item.**

## Autonomy: never ask the owner

- Never stop to ask questions or confirmations. When something is ambiguous, take the
  study's recommendation (or the simplest safe choice), write it under "Decisions taken"
  in `TRANSLATION-ENGINE-PROGRESS.md`, and continue.
- A session can end because of usage limits. Work so that the next session can resume alone:
  - commit small, coherent steps often (each commit leaves the tests green);
  - after every finished sub-item, tick it in `TRANSLATION-ENGINE-PROGRESS.md` and update
    "Where the last session stopped" (file, function, what is half done, next action);
  - when you feel the session is close to its end, stop starting new things: commit, update
    the progress file, and finish.
- At the start of every session: read the three files above, run the tests of the files
  already written, then continue from the first unchecked item without asking anything.
- If the item for this session is finished early, continue with the next unchecked item of
  the same step. Never start a step marked "reserved for Claude" (Step F2).

## Models and reasoning levels: you choose them

Choose the model and the reasoning level yourself for each part of the work, to save the
owner's limited quota: the smallest model with low reasoning for simple work (Step A,
repetitive tests, updating the plan), the main model with medium reasoning for Steps B and D,
the main model with high reasoning for Step C (alignment projection, process isolation) and for
any failure you do not understand at the first attempt. If your tool lets you switch model or
level, or hand a part to a sub-agent with another model, do it without asking; if it does not,
keep the model you have and adjust how deeply you reason. Record the model and level used for
each item in the session log.

## Scope (hard limits)

- Work only on the branch `experimental/translation-engine`. If your tool opens a pull
  request, its **base must be `experimental/translation-engine`, never `main`**. Never merge
  anything. Do not use branch names starting with `chatgpt/` or `automation/`.
- You may **create** only the new files listed in the progress file, plus their tests under
  `tests/`, and edit `TRANSLATION-ENGINE-PROGRESS.md`.
- You may **modify** existing files only where the step you are working on (E, G or F1 of the
  progress file) names them, and only as that step says. Step G removes the online translation
  services on the owner's order: that removal is allowed, nothing else is removed or weakened.
- You may **not modify** anything else: `ike/urlbar.py` (the owner: no icon in the address bar),
  `ike/config.py` in Step G and F1, `ike/webview.py`, `ike/shields.py`, `ike/blocker.py`,
  `ike/scriptlets.py`, YouTube's files, `tools/`, `.github/`, `vendor/`, `ike-adblock/`, `PKGBUILD`,
  `components.json`, `docs/THIRD-PARTY.md`, `CLAUDE.md`, `ROADMAP.md`, `pyproject.toml`. Those
  belong to Step F2, reserved for Claude.
- Do not reorganize other panels, menus or settings: only the Translate panel and the translation
  section of the settings, as Step G describes.
- No new dependency in the package. `ctranslate2` and `sentencepiece` are imported **lazily**,
  only inside the worker process. Every test must pass **without** `ctranslate2` installed:
  tests that need the real engine are skipped with a clear reason when it is missing.
- No network access is needed or allowed in tests: use a local `http.server` on 127.0.0.1 or
  local files. Never download models or wheels in tests.
- Never weaken a protection, never add an external service.

## Style and checks

- Follow the style of the existing code (`ike/translate.py`, `ike/translatepanel.py`): plain
  module docstrings that explain why, small functions, no needless abstractions.
- `pyproject.toml` targets Python 3.9 syntax for ruff; the system Python is 3.14. Use newer
  standard library functions (for example `os.unshare`, 3.12) only through `getattr` with a
  fallback.
- Before every commit: `ruff check .` and `python3 -m pytest -q tests/test_local_translate_*.py`.
  Report honestly what could not be run (for example PyQt6 missing): never claim a check you
  did not run.
- Commit messages: short English summary of the change; no owner information.
