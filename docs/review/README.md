# Research records

Studies, audits and measurements made while building I.K.E., kept so that
later work can build on them. The current state of I.K.E. is described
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
| [web-compat-deep-2026-12-results.md](web-compat-deep-2026-12-results.md) | The study's solutions applied and measured on the experimental branch `experimental/native-compat-layer` (from 1.1.47): one identity everywhere, FedCM off, canvas export = read, the card's name at Kontrol/Maximum; tests changed, results, what only the owner can check |
| [web-compat-deep-2026-12-qt-reports.md](web-compat-deep-2026-12-qt-reports.md) | Drafts of the reports to Qt (not filed): FedCM without an account chooser, client hints switch, workers' client hints, header removal, permission states, getClientCapabilities |
| [web-compat-deep-2026-12.md](web-compat-deep-2026-12.md) | Deep web-compatibility audit (1.1.47): Google sign-in, AI Studio, Cloud console, Cloudflare, WhatsApp and Telegram; I.K.E. against bare Qt WebEngine at every level; the Firefox identity on Google contradicted by the engine's own client hints and workers, FedCM that never answers in Qt, the limits of Qt WebEngine; proposals for the owner; tools in [study/web-compat-deep/](../../study/web-compat-deep/README.md) |
| [worker-guard-study.md](worker-guard-study.md) | Worker guard study (1.1.32): protecting the sites' own workers through a DevTools channel, and why it is not adopted |
| [fp-audit-1.1.32.md](fp-audit-1.1.32.md) | Fingerprinting audit of 1.1.32: what a site can read in each place (page, frames, workers) at each level |
| [npl-study.md](npl-study.md) | Native Privacy Layer study (1.1.33): which fingerprinting values the engine itself can normalise in every context (cores: yes; per-site noise, canvas, WebGL, fonts: no), a shared-worker hub for Maximum (sharing proven, protection not yet), compared with Brave; pending owner decisions |
| [npl-review.md](npl-review.md) | Native Protection Layer review (1.1.34): three proposals measured (fonts, client hints, session permissions); the font filter from the system's folders and the fallback families under one common name (588 → 96 masks per document), two corrections; client hints experimental |
| [code-order.md](code-order.md) | The order of the code (2026-12-04): what was read, what was tidied, the rule for every change and the test that keeps it, the restructurings left to the owner |
| [tests-and-performance.md](tests-and-performance.md) | Measurements from 1.0.1 to 1.1.25: start, tabs, page loads, memory, fingerprinting and frame guard costs, Speedometer |
| [performance-audit-1.1.35/](performance-audit-1.1.35/README.md) | Performance audit of 1.1.35 against Falkon, Chromium and Firefox: memory, processor at rest, page loads, Speedometer, the allocator, animations, font masks; its open points studied for 1.1.36 |
| [evolution-1.1.37/](evolution-1.1.37/REPORT.md) | Evolution programme after 1.1.36: I.K.E. against other browsers (privacy, security, memory with 5 and 20 tabs, Speedometer), the Memory Engine, cache partitioning, HSTS and referrer; progress log in PROGRESS.md |
| [evolution-1.1.37/SPEED.md](evolution-1.1.37/SPEED.md) | Speed study (2026-12-01): start-up, page loads and Back against Falkon, Brave and Chromium, each gap traced to its cause (the page fade's picture, the fingerprinting script per document, the window built while the first page waits, the back/forward cache off); proposals V-1 to V-4, not applied (the owner: left as it is) |
| [speed-1.1.37/](speed-1.1.37/REPORT.md) | Speed study of 1.1.37 at every protection level, Dark Engine off and on (Speedometer, JetStream, MotionMark, real page loads), with its raw data and scripts |
| [ci-audit-2026-12-01.md](ci-audit-2026-12-01.md) | CI audit (2026-12-01): where a round of tests spends its time, and how the rounds were made faster with no runner more (pull request #338) |
| [fontmask-names/](fontmask-names/README.md) | Font masks at Kontrol and Maximum with fewer names (experiment after 1.1.38, not a release): memory, protection and interface measured for each variant; its branches are `claude/font-names-*` |
| [fp-resources-1.1.44/](fp-resources-1.1.44/README.md) | What the fingerprinting protection costs in 1.1.44 at each level, part by part; what cannot be saved and why (WebGL later, the script's text, lazy masks); the saving adopted at Kontrol and Maximum (the Noto families of a single script get a name no page can ask for: 255 font masks -> 43), with protection, look, speed and memory before and after; and a gap found on the way (an empty frame written in a frame's own HTML), closed. Scripts and raw data |
| [search-theme/](search-theme/README.md) | The I.K.E. Search Theme (1.1.40): the ten default search engines as KDE Breeze pages, how it is built and measured (since 1.1.41 its switch is in Settings > Appearance) |
| [../../study/cyber-effects/](../../study/cyber-effects/REPORT.md) | The Cyber Effects study (1.1.43, in Italian): prototypes, previews and benchmarks of the effects |

**Speed and memory: read these before measuring again**, in this order:
tests-and-performance.md (1.0.1 to 1.1.25), performance-audit-1.1.35/ (the
full audit and its open points), evolution-1.1.37/REPORT.md section 5 and
section 10.8 (other browsers), evolution-1.1.37/SPEED.md (start-up, page
loads, back/forward). Each one says what it measured, how, and what was
rejected and why.
