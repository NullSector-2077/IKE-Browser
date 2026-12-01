# Research records

Studies, audits and measurements made while building I.K.E., kept so that
later work can build on them. The current state of I.K.E. 1.1.33 is described
in [README.md](../../README.md), [docs/SECURITY.md](../SECURITY.md) and
[CHANGELOG.md](../../CHANGELOG.md); open work and decisions are in
[ROADMAP.md](../../ROADMAP.md). Each dated record says at the top for which
version it was written and what supersedes parts of it.

| File | Content |
|---|---|
| [architecture.md](architecture.md) | How 1.1.33 is built: processes, parts of the program, trust boundaries, notes for later work |
| [security-audit.md](security-audit.md) | The security audit of 1.0.3 and the reviews of 1.1.17: method, findings with their fixes and tests, limits |
| [engine-privacy-study.md](engine-privacy-study.md) | Engine Privacy Layer study (1.1.30): what engine switches can and cannot change in what sites see, and the engine's security measurements |
| [engine-probe-archive/](engine-probe-archive/README.md) | The engine probe of 1.1.29 and the weekly engine identity check that was proposed and never merged (archive of the branch `feature/engine-identity-check`) |
| [web-compat-2026-11.md](web-compat-2026-11.md) | Web compatibility campaign (1.1.30): 44 sites and the web technologies at every protection level, the worker problem at Kontrol and Maximum, its solutions |
| [worker-guard-study.md](worker-guard-study.md) | Worker guard study (1.1.32): protecting the sites' own workers through a DevTools channel, and why it is not adopted |
| [fp-audit-1.1.32.md](fp-audit-1.1.32.md) | Fingerprinting audit of 1.1.32: what a site can read in each place (page, frames, workers) at each level |
| [npl-study.md](npl-study.md) | Native Privacy Layer study (1.1.33): which fingerprinting values the engine itself can normalise in every context (cores: yes; per-site noise, canvas, WebGL, fonts: no), a shared-worker hub for Maximum (sharing proven, protection not yet), compared with Brave; pending owner decisions |
| [npl-review.md](npl-review.md) | Native Protection Layer review (1.1.34): three proposals measured (fonts, client hints, session permissions); the font filter from the system's folders and the fallback families under one common name (588 → 96 masks per document), two corrections; client hints experimental |
| [tests-and-performance.md](tests-and-performance.md) | Measurements from 1.0.1 to 1.1.25: start, tabs, page loads, memory, fingerprinting and frame guard costs, Speedometer |
