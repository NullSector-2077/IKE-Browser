# Engine probe and the weekly engine identity check (archive, 1.1.29)

Study material, not part of the browser or the package, and not run by
anything. Kept here when the branch `feature/engine-identity-check` was
removed (the owner's decision of 2026-12-01: keep the studies, remove the old
branches). The study that used these tools is
[engine-privacy-study.md](../engine-privacy-study.md); its conclusions were
adopted in 1.1.30.

| Path | Content |
|---|---|
| `tools/engine-probe/` | The probe: what websites can observe of the engine, measured the same way on I.K.E. and on a Chromium of the engine's version (its own README says how to run it) |
| `tests/test_engine_identity.py` | The tests the weekly check had on its branch (not collected: `pyproject.toml` runs only `tests/`) |
| `workflow/engine-identity.yml.txt` | The weekly workflow as it was proposed, saved as text so that GitHub never runs it |

The paths inside these files are the ones they had on the branch
(`tools/engine-probe/…`, `.github/workflows/engine-identity.yml`): to use the
probe again, copy `tools/engine-probe/` back to `tools/`.
Two edits from the branch's version, so that the repository's checks pass: one
import order in `run.py` (ruff), and in `extra.html` the WebRTC comment says
"connection candidates" and its pattern reads `ic[e]-options` (the same
match), so that the old-name check of `tests/test_brand.py` does not take
WebRTC's term for the browser's earlier name.

The rest of the two old branches (`feature/engine-identity-check` and
`feature/1.1.29-dark-engine`) is already in `main`'s history, file for file:
the Dark Engine experiment (`docs/DARK-ENGINE-EXPERIMENT.md`, removed in
74edbbd5), the review notes `docs/review/changes.md`, `dependencies.md` and
`remaining-work.md` (removed in 54b5912a), the R3 candidates
(`tests/dark_engine/r3-candidates/`, removed in 74edbbd5) and the Dark Reader
code that 1.1.29 replaced. `git log --all -- <path>` finds each one.
