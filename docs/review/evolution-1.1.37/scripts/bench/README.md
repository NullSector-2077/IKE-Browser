# Benchmarks

The 1.1.35 audit's harness (`../../../performance-audit-1.1.35/scripts/`,
installed as `/opt/audit` in the chroot: `bin/` its Python scripts, `hooks/`
its hooks, `env.sh`, `session.sh` for the headless KWin session), with:

- `bench.py`: the audit's, plus Firefox (a fresh profile with first-run pages
  and telemetry prompts off) and `CHROME_OZONE` (Chromium on XWayland here).
- `server.py` (installed as `/opt/audit/bin/bserver.py`): static server that
  records the results the pages POST.
- `reporter.js`: added to the local Speedometer 3.1 (`release/3.1`, commit
  1386415b) `index.html`; posts the score with the run's tag.
- `runspeedo.sh OUT "configs" "rounds"`: Speedometer 3.1 rounds, configurations
  interleaved within each round; I.K.E. through the hook `speedo2.py`
  (`DARK=ike` for the Dark Engine), the other browsers by their address.
- `mkbase.sh` + `getlists.py`: the profile template with the 12 filter lists
  downloaded by I.K.E. itself (engine cache 29.5 MB, as in the audit).
- `dbgchrome2.py`: the check that found Chromium stuck at "running" on the
  virtual Wayland output (fixed with XWayland).
