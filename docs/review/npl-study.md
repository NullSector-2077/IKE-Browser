# Native Privacy Layer (NPL): feasibility study (2026-11-28) — partly feasible

Owner's brief: "I.K.E. Native Privacy Layer (NPL) — studio di fattibilità e
ricerca sperimentale". Question: can the fingerprinting protection move from
injected JavaScript (the Engine Privacy Layer, `ike/resources/fingerprint.js`)
down to the engine, so that every context (pages, frames, every kind of worker,
worklets) gets normalised values before a script reads them, with better
protection, better compatibility, less detectability and fewer resources, on
the official Qt WebEngine only?

Status: study only, nothing implemented. The owner's decisions on the proposals
are pending (section 9). The probes, prototypes and raw results were study
material and are not kept in the repository; section 3 says how to rebuild
them.

Snapshot studied: 1.1.33 (`54c0ee1`, PR #249). Environment: an Arch Linux
container of 2026-11-28 with the official `qt6-webengine 6.140.0-2` (Chromium
140.0.7339.264, security patches of 157.0.8103.50), `qt6-base 6.12.1`,
`python-pyqt6-webengine 6.140.1`, `mesa 26.3.1` (llvmpipe, no real graphics
card), `fontconfig 2.18.4`, `icu 78.3`, Python 3.14; I.K.E. 1.1.33 built with
`makepkg` and installed with pacman; a user without root; the engine's sandbox
on in the renderers (`Seccomp: 2`, `NoNewPrivs: 1`, own PID namespace); Xvfb
1920x1080, `--ignore-gpu-blocklist` only to get WebGL without a GPU, 4 vCPU.
References: Arch Chromium 158.0.8127.88, Brave 1.100.59 (Chromium 158), the
brave-core source at `1922673406d2a0a1dfe2c854e17a1b2345876e03` (1.102.48,
Chromium 159), the qtwebengine tag `v6.140.0` and qtwebengine-chromium
`140-based` (`853695a`).

The study ended with an independent adversarial review (Fable 5.2, high
reasoning), which re-ran the main experiments in the same container; its
corrections are folded in below and listed in section 10.

Marks: **[measured]** run in this study (and, where said, re-run by the
reviewer); **[source]** read in the code, not measured; **[hypothesis]** not
verified.

## 1. Verdict

| Part of the idea | Result |
|---|---|
| Normalise values natively before every context | **Possible for a few values, and only as one value for every site**: cores, language, time zone, storage quota, kernel version [measured] |
| Per-site randomisation by the engine | **Not possible**: no native lever takes a per-site value; Chromium's own canvas noise (`CanvasNoise`, `CanvasInterventions`, FingerprintingProtectionFilter) needs Chrome-only parts that Qt never creates [measured, source] |
| Native protection of canvas, WebGL, audio pixels/samples, the GPU name | **Not possible** without changing Chromium (Brave patches Blink for it) [source]; the GPU name only through a Mesa trick, rejected (section 6) |
| One font list in every context through fontconfig | **Not obtainable without less protection** (section 6) |
| A site's shared workers from a file at Maximum with equivalent protection | **Sharing demonstrated, equivalence not**: the prototype is vulnerable (section 5); a second study step is needed |
| A site's service workers at Maximum with equivalent protection | **Not possible** within the constraints (section 6); the reviewer found no other path |

The rule that remains: **constants that are the same for everyone belong to
the engine (NPL); noise that differs per site belongs to the EPL.** The useful
constants are few, so the NPL is not a new component but a handful of engine
settings. Recommendation: proceed partially and small (section 9).

## 2. What 1.1.33 does, measured context by context

A probe read the same values in twelve places: page, a frame of another site,
dedicated worker from a file, nested, blob, `data:` and module workers, shared
and service workers from a file, AudioWorklet, PaintWorklet. In the bare engine
all twelve agree. In I.K.E. 1.1.33 (two loads per level, Balanced one):

| Level | Page and frames | Dedicated (file, blob, nested) | Module and `data:` | Shared and service from a file |
|---|---|---|---|---|
| Off, Compatibility | engine values | engine | engine | engine |
| Balanced | protected | file and nested: engine; blob: protected | module: engine; `data:`: protected, own seed | engine |
| Kontrol | protected | protected, same as the page | protected, **another seed at every load** | engine values: real GPU, 13 fonts instead of 4, full version `140.0.7339.264` instead of `140.0.0.0` |
| Maximum | protected | protected | as Kontrol | refused |

Incoherences found (all re-run by the reviewer):

1. Shared and service workers list one language (`["en-US"]`) where the page
   lists two (`["en-US","en"]`), at every level, Off included.
2. `navigator.globalPrivacyControl` is in pages only, absent in every worker,
   from Compatibility up (Brave has it in workers too).
3. Fonts at Kontrol: 4 in pages (JS masks), 13 in shared/service workers
   (the fontconfig allowlist, "allowed ∩ installed"); `local()`: none in
   pages, DejaVu and Liberation there.
4. Module and `data:` workers at Kontrol and Maximum: the canvas noise changes
   at every load (by design for `data:`, a known limit for module workers,
   SECURITY.md V-3).
5. Full version at Kontrol: `140.0.0.0` in pages, the engine's in shared and
   service workers. At Maximum those contexts do not start.

Not covered by the EPL and not in the first matrix (found by the reviewer):
`PressureObserver` exists in pages, dedicated and shared workers;
`--disable-blink-features=ComputePressure` removes it everywhere.

The real guarantee at Maximum is the native request check in `shields.py`: it
refuses every request the engine types as worker, shared worker or service
worker. That is why a page cannot start the site's file directly.

## 3. Native levers, tested one by one

Blink runtime features apply to the whole renderer, so to every worker and
worklet too; a misspelled name is ignored silently, so each lever was tested,
not assumed.

| Lever | Effect | Contexts | Verdict |
|---|---|---|---|
| `--enable-blink-features=ReduceHardwareConcurrency` (or `--enable-features=`) | `hardwareConcurrency` = 8 (hard-coded in `navigator_concurrent_hardware.cc`, with a `TODO(435582603)` to vary it later) | **all**, shared and service included | **usable** [measured, re-run] |
| `--enable-blink-features=ReduceScreenSize` | screen = viewport, also CSS `device-width`; `screenX/Y` 0 | pages | works [measured]; not recommended: it gives the window's size, which fingerprint.js deliberately avoids |
| `StaticStorageQuota`, `ReduceUserAgentDataLinuxPlatformVersion` | quota = usage + 10 GiB; no kernel version | all | already in I.K.E. [measured] |
| `--lang` + one language in the profile + the header completed by the interceptor | one `navigator.languages` and Intl locale everywhere; `it-IT,it;q=0.9` on every request | all | works [measured; the reviewer re-ran it with `it-IT` on 16 kinds of request, CORS preflight, WebSocket, beacon and `fetch()` inside shared and service workers included]; two traps, section 7 |
| `TZ` | time zone | all, AudioWorklet included | works [measured] |
| `FONTCONFIG_FILE` | the engine's fonts | all (fonts are matched in the browser process) | works [measured]; already in I.K.E. |
| `QWebEngineProfile.setHttpUserAgent` | UA string | all | works [measured] |
| `QWebEngineClientHints` | full version, model... | pages and dedicated workers only; shared/service keep the engine's; setting the list reorders the brands | rejected [measured] |
| `ReadingFromCanvasEnabled=false` | 2D reads throw; WebGL and shared/service untouched | partial | rejected: blocks instead of protecting [measured] |
| `CanvasNoise`, `CanvasInterventions` | none in Qt | - | dead [measured] |
| `--disable-features=FontSrcLocalMatching` | `local()` finds **more** fonts (falls back to family names) | - | rejected [measured] |
| `--user-agent=...` | high-entropy client hints become empty | - | rejected [measured] |
| `--disable-accelerated-2d-canvas` | changes the canvas print | - | forbidden: turns acceleration off [measured] |
| Mesa `force_gl_renderer` / `force_gl_vendor` | GPU name replaced in every context | all | rejected, section 6 [measured] |
| CPU affinity (`taskset`) | reported cores = assigned cores (`sched_getaffinity`, cached in the zygote) | all | forbidden: takes real power away [measured] |
| `--force-effective-connection-type`, `--disable-blink-features=UserAgentClientHint` | no effect in Qt | - | [measured by the reviewer] |
| `--font-render-hinting=none`, `--disable-lcd-text`, `--force-color-profile=srgb` | no change here | - | inconclusive without real hardware (reviewer) |
| `deviceMemory` | no lever; Chromium 140 caps it at 8 (`approximated_device_memory.cc`) | - | [source] |

Why shared and service workers do not get the profile's languages and client
hints: Qt's `ContentBrowserClientQt` has no `UpdateRendererPreferencesForWorker`,
and `GetUserAgentMetadata()` returns one static engine default
(`src/core/content_browser_client_qt.cpp:1072`). Two small omissions in Qt, not
in Chromium; a bug report to the Qt project would remove both incoherences for
good (an allowed path, proposed by the reviewer; not filed).

Rebuilding the probe: one script that collects UA, client hints (also high
entropy), cores, memory, languages, Intl, time zone, an OffscreenCanvas 2D hash
and text width, fonts by measurement and by `FontFace` `local()`, WebGL
(renderer and a `readPixels` hash), WebGPU, storage quota, network and
`jsHeapSizeLimit`, loaded by `importScripts` (or as a module) in every worker
kind, plus audio, screen and media queries in the page; a local server on
127.0.0.1 with the frame on `localhost` (two sites, both secure contexts);
runners for the bare engine (flags, profile UA, Accept-Language, client hints,
canvas setting, an interceptor) and for the installed I.K.E. through
`tests/harness.py` with the sandbox on. Note for a CI version: renderers forked
from the zygote carry the zygote's command line, so a sandbox check must not
look for `--type=renderer` in `cmdline` (the study's first scan missed them).

## 4. Brave, as the reference

- Per site (scheme + eTLD+1) a random 128-bit token, XOR a token made at every
  start; private windows separate. Read inside Blink in C++
  (`brave_session_cache.cc`), so every worker is covered with nothing
  injected: dedicated workers use the top-level site, shared and service
  workers their own origin. Every technique is a source change to
  Chromium/Blink: I.K.E. can only reimplement the ideas (MPL-2.0 is per file;
  reimplementing from a description needs no MPL).
- What users actually get (Balanced; Strict is hidden behind a disabled flag):
  canvas about 512 low bits chosen by an HMAC of the pixels (fixed cost);
  WebGL renderer and `readPixels` real; audio factor 0.999-1.0; cores between
  4 and real; memory between 4 and real (16 seen: normal for Chromium 158,
  which reports 16 itself; the cap of 8 is Chromium 140's); screen rounded to a
  standard size; one language; **no font filtering on Arch**; **nothing for
  AudioWorklet or PaintWorklet** (1.1.33's input gain covers more).
- Measured with the same probe: every context coherent, canvas noise stable in
  a session and different across sessions, WebGL real, GPC in every worker.
- Worth taking: one value per site in every context, noise stable within a
  session, exceptions per surface rather than per site (its remote list has 19
  rules, 7 for the canvas), a fixed noise cost. Not worth taking: fake objects
  that fail brand checks (Brave's iOS JS version).

## 5. The shared worker hub (new idea, second study step)

Telegram Web (K and A) fails at Maximum in the compatibility run (section 8)
because its shared workers (`index.worker-*.js`, `crypto.worker-*.js`,
`sharedState.worker-*.js`) are refused. The idea: start the site's shared
worker from a protected blob copy (prelude + `importScripts` of the site's
file), as 1.1.33 does for dedicated workers, and let every document of the
site find and use **the same blob address**, so the engine connects them all
to one instance, as the web expects.

Engine behaviour [measured, re-run by the reviewer]:

| Test | Result |
|---|---|
| A second tab (or frame) constructs `SharedWorker(sameBlobURL, sameName)` | the same instance |
| The creating document closed (its blob revoked), then a new tab joins | the same instance |
| Every client gone, then the old address | an `error` event; a new copy makes a new instance (correct) |
| A frame of the same site under two different top-level sites, other profiles | separate instances, locks and channels (partitioned by top-level site) [reviewer] |

The prototype (discovery over a `BroadcastChannel` with a secret name, Web
Locks for the decision, a `MessageChannel` relay as the returned object) shared
one instance among four tabs opened at once. The reviewer then broke it:

| Attack or failure | Result |
|---|---|
| The lock name holds the secret; `navigator.locks.query()` in any worker of the origin reads it, the page answers on the channel | a second tab gets the site's file **unprotected** |
| The page replaces `Promise.prototype.then`; the hub's own `.then` hands it the native `SharedWorker` | an unprotected worker; with a page-made blob it passes Maximum's request check (the file arrives typed "script") |
| Visible tabs, the first busy for 600 ms | **two instances** (native: one); the "60 + 120 ms" waits were measured on hidden tabs |
| A `ReadableStream` in the transfer list | lost (native: delivered) |
| A missing script | no `error` event |
| The worker script's own CSP (`connect-src 'none'`) | ignored: a blob copy inherits the document's policy. **This already holds for 1.1.33's protected dedicated workers from a file and is not in SECURITY.md** |
| A policy that allows blob workers but not the import | no worker, no error |

The reviewer's design for the second step: a registry on authenticated
shared-mode Web Locks (`HMAC(key, address | worker key)` in the name, never the
key itself; no channel, no timeouts, kept by the browser process for as long
as a client lives); a handshake of the prelude over the port instead of
timers; the existing wrapper's standard (captured natives, the existing Proxy,
errors re-fired as `sameErrors`, the copy revoked at once); every attack above
as a permanent test, plus module workers, Trusted Types, third-party frames,
private windows, visible, hidden and busy tabs. Maximum keeps refusing shared
workers until all of that passes. Size: several hundred lines of defensive
code, maintained by hand (fix-guard refuses AI changes that reach out).

## 6. Rejected, and why

- **Service workers protected or allowed at Maximum**: no allowed path. Qt has
  no response interceptor at all (QTBUG-61071 open), service workers cannot be
  blob or redirected, `QWebEngineScript` never runs in workers, Qt's extensions
  (6.10+) have no `chrome.scripting` or `chrome.debugger`, a Rust/C++ module has
  exactly JavaScript's access; DevTools is excluded by the owner
  (worker-guard-study.md). A stand-in (`register()` succeeds, the script runs
  in an ordinary protected worker, no fetch interception) is recorded as an
  option only if a campaign shows sites that break just because `register()`
  fails.
- **GPU name through Mesa's `force_gl_renderer`**: Mesa drivers only (not
  NVIDIA's), and the same string drives the engine's GPU workaround list, so a
  false name can drop a needed driver workaround (stability, security,
  acceleration): fragile interception of a system library.
- **One font list everywhere through fontconfig**: fontconfig cannot hide a
  font from detection while keeping it for rendering, as the JS masks do.
  Cutting the list to the four names pages see loses emoji and CJK and changes
  I.K.E.'s own interface; dropping the masks shows pages "allowed ∩ installed"
  (12-13 here, different per user). Keep the masks; record "fonts in
  shared/service workers at Kontrol" as a known limit.
- **Showing the real full version** to make pages agree with shared/service
  workers: at Maximum there is nothing to reconcile, so it would only remove a
  protection the owner decided on 2026-11-20; at Kontrol those workers also
  show the real GPU and pixels, so agreeing on the version alone hides nothing.
- `--user-agent`, `FontSrcLocalMatching`, `ReadingFromCanvasEnabled`,
  `QWebEngineClientHints` for the full version, `taskset`,
  `--disable-accelerated-2d-canvas`: section 3.
- A Qt profile per site (switches stay global, cross-site sign-in breaks,
  shared/service ignore the profile), a second I.K.E. process for Maximum (a
  permanent process, double memory), a rewriting proxy (needs HTTPS
  interception): rejected. Rust or C++: no measurable advantage; the levers
  are switches already written in Python.

## 7. Trade-offs of what is usable

- **Cores fixed at 8**: the per-site 4/8 variation goes; a 4-core PC (the
  old processor) announces 8, and sites that size thread pools from it
  oversubscribe; a 16-core PC announces 8 and sites use fewer threads. The
  switch is global: sites at Off and the hands-off Google, PayPal and Stripe
  pages get 8 too, which touches "pages must not see I.K.E. outside the chosen
  protections" and, above 8 cores, "never reduce real CPU power".
- **One language everywhere**: (1) at Balanced and Off it would cut the user's
  "Languages for websites" to its first entry, so Kontrol and Maximum only;
  (2) the requests the interceptor leaves untouched on purpose (sensitive
  Google services, 1.1.14; PayPal's and Stripe's parts) would leave with a bare
  `it-IT`, because those paths return before any header work; (3) the page
  would say `["it-IT"]` with `it-IT,it;q=0.9`, a pair that is neither Chrome's
  nor Brave's.
- "Nothing gets worse" will read the intended changes as regressions; its
  baselines are tier B and must be recorded again by hand.

## 8. Measurements

**Compatibility** (tests/compat, 44 sites, Dark Engine on, real filter lists,
sandbox on; 1.1.33 against 1.1.33 + `ReduceHardwareConcurrency`):

| Configuration | ok | partial | FAIL | data-centre block |
|---|---|---|---|---|
| Kontrol 1.1.33 | 30 | 3 | 10 | 1 |
| Kontrol + cores lever | 30 | 3 | 10 | 1 |
| Maximum 1.1.33 | 27 | 5 | 11 | 1 |
| Maximum + cores lever | 27 | 5 | 11 | 1 |

The lever changed no site's verdict. The ten failures at both levels
(Discord, YouTube, Vimeo page and player, Dailymotion player, RaiPlay live,
Bitmovin, eBay, Outlook, Claude) are the same with and without it and belong
to the environment (data centre, no GPU, software video, automated-access
refusals), as in the campaign of 2026-11-28; they were not analysed again.
Kontrol → Maximum changes three sites: WhatsApp (ok → partial; no worker in the
blocked list, cause not investigated), Telegram K (ok → FAIL) and Telegram A
(ok → partial), both because of refused shared workers.

**Speedometer 3.1** (a local copy of WebKit/Speedometer `release/3.1`, five
alternated rounds, same conditions):

| Configuration | Mean ± SD |
|---|---|
| bare Qt WebEngine | 13.46 ± 0.68 |
| I.K.E. Off | 13.72 ± 0.42 |
| Balanced | 13.40 ± 0.52 |
| Kontrol | 13.38 ± 0.63 |
| Maximum | 13.46 ± 0.74 |

All within noise (five rounds exclude only differences above about 8 %). The
native levers add no process and no per-page code (two getters fewer). No
performance gain is claimed. Not measured (no real hardware): Basemark Web
3.0, GPU, scrolling, video, many tabs, detailed PSS.

## 9. Recommendation and the owner's pending decisions

Proceed partially and small:

1. **Yes**: `ReduceHardwareConcurrency`, with a fallback based on the real
   core count. Python passes the real number to the EPL. If the native value
   equals the real one (and the real one is not 8), the lever is gone: the EPL
   installs its getter again and the shield says so. Otherwise the EPL uses the
   native value, whatever a future Chromium picks. Plus GPC in dedicated
   workers (`defineProperty` on `WorkerNavigator`, as the page does).
2. **Maybe**: one language everywhere, only at Kontrol and Maximum and only
   after the traps of section 7 are solved; otherwise wait for Qt's fix.
3. **Second study step**: the shared worker hub inside the real EPL
   (section 5). Maximum stays as it is until it is proven.
4. **No**: fonts through fontconfig, the real full version, the Mesa GPU name,
   anything for service workers at Maximum, a large native component replacing
   the EPL.

Questions for the owner:

- Cores at 8: always (Off and hands-off sites too), or only while the global
  level is Balanced or above (a restart on change, as fonts already need)? Is
  losing the per-site 4/8 variation acceptable?
- Language: accept the trade-off at Kontrol and Maximum (which changes the
  hands-off rule of 1.1.14 for the header), or keep today's behaviour with the
  known limit "shared/service workers at Kontrol give the first language only"?
- Worker policy: the protected copy runs a site's worker under the document's
  CSP instead of its script's (already true for dedicated workers from a
  file): accept and document it in SECURITY.md, or read the script's policy
  first and refuse when it has its own?
- `PressureObserver`: remove it (`ComputePressure`), protect it in the EPL, or
  leave it?
- May Claude file the two Qt bug reports (section 3)? A public action.

## 10. Independent review (Fable 5.2, high reasoning)

Confirmed by re-running: cores at 8 everywhere; language coherence (also
`it-IT`, 16 request kinds); 1.1.33's incoherences; the hub's sharing; the
partitioning; the sandbox on the live renderers; the rejections; "service
workers impossible". No fabricated or contradicted measurement.

Corrected in this document (the first draft claimed them): one font list
through fontconfig; the hub's "equivalent protection"; the real full version;
Brave's "unnatural" 16 GB; the under-specified single language; hub timings
from hidden tabs; an optimistic AUTOMAT plan; evidence gaps (the sandbox scan,
one load at Balanced).

Added by the reviewer: the request check as Maximum's real guarantee; the Qt
bug reports; the service-worker stand-in; `PressureObserver`; the workers'
CSP; the no-regression baselines; old and many-core computers.

## 11. AUTOMAT

- Everything except `fingerprint.js` is tier B (switches in `ike/app.py`,
  tests, rule files under `ike/resources/`, `tools/engine-features.py`, the
  no-regression baselines, `tools/inventory.py`): no AI introduces or repairs
  it; it is Claude's work.
- A lever that vanishes after an Arch engine update must not stall the
  verified merges: "lever gone, fallback active in pages" is a pass with a line
  in the signing notice; red only when page contexts disagree.
- The absolute test extends `tests/test_fp_coverage.py` with the expected
  value per context. Its negative test must look at a context with no
  fallback (shared or service worker at Kontrol); otherwise the fallback makes
  it pass without the lever. It runs in the weekly Arch and `[testing]` runs,
  where "Nothing gets worse" cannot see engine changes.
- `tools/engine-features.py` reads only `BASE_FEATURE(...)`; Blink runtime
  features live in `runtime_enabled_features.json5`, so it needs that second
  source (the Blink names already used, `PRIVACY_OFF_BLINK`, are not checked
  today either).
- A "flag-gone" drill (already proposed in docs/automat/SCENARIOS.md) removes
  the lever and checks that the fallback acts. Cost: about 30 s per level
  inside the existing jobs; no new workflow.

## 12. Reopening the study

- Qt WebEngine gets a way to rewrite responses (QTBUG-61071): service and
  shared workers could get the prelude directly.
- Qt fixes the two worker omissions (languages and client hints of
  shared/service workers).
- Chromium's own canvas noise becomes reachable from Qt.
- The engine moves past Chromium 140: re-check `ReduceHardwareConcurrency`
  (its TODO) and the `deviceMemory` cap (Chromium 158 reports 16).
