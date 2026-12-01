# Performance audit of I.K.E. 1.1.35 — files

- `studio-ike-performance-audit.md` — the report.
- `consent-c4.md` — C-4, the cookie-banner handler, studied and measured
  (after 1.1.36), and 1.1.35 against 1.1.36 on the 57 sites at Maximum with
  the Dark Engine.
- `open-points-1.1.36.md` — the four points the report left open (R-K1,
  R-EPL1, R-PV1, R-UI1), studied and measured before and after (1.1.36);
  its scripts: `scripts/rk1.sh`, `epl.sh`, `ui1.sh`, `queue5.sh`, `trail.sh`,
  `webp*.sh`, `webp_half.py`, `scripts/hooks/` (`fpprof`, `frames_load`,
  `pagejs`, `settings_prof`, `settings_cprof`, `grab_prof`, `trail`,
  `newtab_anim`) and `scripts/pages/` (`masktime.html`, `xrealm.html`,
  `trackers.html`).
- `raw/NOTES-working.md` — the notes taken while measuring, in order.
- `raw/sites-table.md` — the 57 real sites, every browser and level.
- `raw/environment.txt` — versions of the test system.
- `raw/results/results.tar.gz` — every result file (JSON per run: process
  tree snapshots, timelines, hook outputs; text summaries; logs). Not included:
  heaptrack's 7.6 MB trace (its printed summary `ht/peaks.txt` is).
- `scripts/` — everything used to measure:
  - `archrun`, `audit-up`, `session.sh`, `env.sh`: the Arch chroot, the
    headless KWin session (Wayland, 2560×1440) and the local web server.
  - `procmem.py`: PSS/USS/RSS, CPU and context switches of a process tree
    (`/proc/PID/smaps_rollup`, `stat`, `task/*/status`); `smaps_groups()`.
  - `bench.py`: starts a browser (I.K.E., Falkon, the minimal PyQt6 browser,
    Chromium) with a fresh profile, samples it, optionally runs a hook inside
    I.K.E. (`IKE_TEST_HOOK` + `tests/harness.py`), probes glibc with gdb
    (`GDBPROBE=1`: `malloc_stats`, then `malloc_trim`).
  - `minimal_browser.py`: the minimal PyQt6 + Qt WebEngine browser.
  - `hooks/*.py`: scenarios run inside I.K.E. (`anatomy` memory census,
    `idle_newtab` / `idle_tabs` rest phases, `ui_stress`, `leak`, `site_tour`,
    `speedometer`, `synth`, `tabs_scale`, `microbench`, `heaptimeline`).
  - `site_tour_ext.py`, `speedo_ext.py`, `tabs_ext.py`, `cdp.py`: the same
    scenarios for the other browsers through the DevTools protocol.
  - `mkapp.py`: experimental copies of the installed I.K.E. (an instrumented
    or older Dark Engine); `variants.sh`, `retention.sh`, `alloc*.sh`,
    `speedo.sh`, `newtab_idle.sh`, `queue*.sh`: the batches as they were run.
  - `phases.py`, `sumvar.py`, `sumsites.py`: the summaries of the report.
- `scripts/make_pages.py` writes the local test pages
  (light, 120 images, 12,500 DOM elements, 30 frames, 20,000 CSS rules, 400
  requests, canvas + animations); Speedometer 3.1 is the `release/3.1` branch
  of WebKit/Speedometer served locally.

Nothing here is part of the browser; the study itself modified nothing of I.K.E.
(the changes it led to are in the CHANGELOG).
