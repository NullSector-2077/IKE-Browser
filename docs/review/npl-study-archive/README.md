# Native Privacy Layer study: archive of the working material (2026-11-28)

Kept at the owner's request (2026-11-29) on this branch only, not in `main`.
The study itself is [../npl-study.md](../npl-study.md) in `main`.

| Path | Content |
|---|---|
| `RELAZIONE-NPL.md` | The full report for the owner, in Italian, revised after the review |
| `REVIEW-FABLE.md` | The independent adversarial review (Fable 5.2, high reasoning) |
| `prototipi/` | The multi-context probe (`collect.js`, `probe.html`, worker and worklet files, `server.py`), the runners (`run.py` bare Qt WebEngine, `ike_run.py` installed I.K.E. through `tests/harness.py`, `probe-brave.js` Brave through Playwright), the shared-worker hub prototype (`hubproto.js`, `hubprototest.py`, `hubtabs.py`), the Speedometer series (`perf1.sh`) and the EPL patch of the "1.1.33 + NPL" prototype |
| `risultati/` | Raw results: probe outputs per configuration (`out-*.json`), the native-lever batches (`exp2.out`, `exp3.out`, `hdr.log`), Speedometer (`perf1.tsv`), the compatibility matrix (`compat-matrix.md`), the research notes (Brave, Chromium/Qt, EPL inventory, AUTOMAT) |
| `review-fable/` | The reviewer's own tests and outputs (hub attacks, partitioning, language on 16 request kinds) |

Study material: not part of the browser, not run by the tests or by AUTOMAT.
Paths inside the files refer to the study's container. The probe's sandbox
scan misses zygote-forked renderers (see npl-study.md, section 3).
