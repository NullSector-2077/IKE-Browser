# AUTOMAT key facts (from subagent read of main, 2026-11-28)
- Tier B (never AI): .github/, tests/, tools/, launcher/, licenses/, vendor/, ike/resources/ (folder! but fingerprint.js is PROTECTED_JS tier A), ike/app.py (engine switches: UNSAFE_SWITCHES :1583, PRIVACY_FEATURES :1616, ENGINE_SAFETY :1654), ike_boot.py, updater, PKGBUILD. tools/fix-guard.py tier() :161-174.
- tier-b.py refuses any text naming --switch/QTWEBENGINE_/sandbox even with AUTOMAT_TIER_B (:91-92). check-autofix-patch.py:196-207 refuses lines naming app.py protection-list terms. => NPL switches in app.py never AI-repairable; scenario S02 says waits "retrying" for Claude.
- fontallow.py tier "" ; env lines blocked by PERSON_LINES automerge.py:197-203. New ike/resources/*.json rules = tier B + must be in tools/inventory.py OWN_RESOURCES.
- fingerprint.js: tier A + strict gate (3 reviewers, only stricter rows) tier-b.py:100,115-118; automerge.py:1233-1261.
- Qt update flow: check-components.py ARCH_PACKAGES (qt6-webengine closure incl fontconfig, fonts) -> daily-check.yml 05:17 -> arch.yml on main; arch-testing.yml (Wed 04:23 + on news). Pass = nothing. Fail -> autofix if Tests passed.
- GAP: "Nothing gets worse" compares main vs candidate on same engine; skipped when files identical; arch.yml has no no-regression step => engine-caused fingerprint changes are invisible.
- tools/engine-features.py weekly (health.yml Mondays) checks Chromium feature names still exist.
- feature/engine-identity-check (unmerged): engine-identity.yml Tuesdays, informational, probe vs Arch Chromium same version, baseline.json, lines in release-ready notice.
- Test categories test-categories.py:44-73; no-regression (MAINT:2945-3174) covers navigator, screen, fonts, canvas, WebGL, audio, CH, frames, workers; tools/env-axes.py matrix; data in tests/data/no-regression/*.json read from main.
- Perf tests exist (test_performance, test_start_speed, test_fluidity, measure_*.py) but no timing gate. tests/compat/ manual only.
- CI: ubuntu-24.04 runners, Arch in container; tests.yml 4+4 shards (60 min); arch.yml 4+4; NR check ~365 s, --runs 3 ~18 min.
- No formal shadow mode; replay bench not implemented; drill automat-drill.yml exists (scenario qt); proposed drill-flag-gone, drill-surface not built (docs/automat/SCENARIOS.md:110-117); surface census proposed S24.
- AI change size cap 8 files/400 lines. Free quotas; NPL fixes = class 2.
## 1.1.33 addendum
- Guard/merge files identical to main. engine-identity-check still unmerged.
- New tests: tests/test_fp_media_reads.py (VideoEncoder + AudioWorkletNode noise), tests/test_fp_coverage.py (absolute coverage per level/context incl. negative case; Maximum: site's shared/service workers don't start). Tier B.
- New native dep pattern (python-pyqt6-pdf): ARCH_PACKAGES in tools/check-components.py:111-113, tools/inventory.py:93, arch.yml:244, EXPECTED_SKIPS test-categories.py:170-172 -> four tier-B edits.
