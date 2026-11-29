# Independent review of "I.K.E. Native Privacy Layer (NPL): studio di fattibilità"

Reviewer: Fable (adversarial, independent). Date: 2026-11-28. Reviewed: `RELAZIONE-NPL.md` (602 lines, §12-bis
not yet appended when I read it), `risultati/`, `prototipi/`, I.K.E. 1.1.33 sources, the Chromium 140 and
qtwebengine v6.140.0 checkouts.

Nothing in any repository was changed; no commit, push, PR or workflow. All my tests ran in the `npl` container as
user `tester`, with the engine sandbox on, with short runs (the compatibility campaign was left alone). My test
material and raw outputs are in
`/tmp/claude-0/-home-user-IKE-Browser/40cb0aea-b5be-5509-b654-b505fd69f4b6/scratchpad/review-fable/`
(`rrun.py`, `srv.py`, `www/`, `t-*.json`; outputs in `out-from-container/`).

Marks: **[R]** I reproduced the study's own experiment · **[N]** a new experiment of mine · **[S]** I read it in the
source · **[L]** I only read the study's raw result.

Short version: the measurements are honest and reproduce. The *native coherence layer* is real but smaller than the
summary says (cores and language: yes; fonts: not demonstrated and probably not obtainable without a regression).
The *shared-worker hub* shares an instance exactly as claimed, but "equivalent protection, demonstrated" is
overstated: the prototype as written can be turned into an unprotected worker in two ways, splits into two instances
under ordinary load, loses messages, and changes the site's own security policy. All of these look fixable, but none
is fixed or tested yet, so Maximum must not open shared workers on the strength of this prototype.

---

## 1. Verified

| # | Claim | Result |
|---|---|---|
| V1 | `--enable-blink-features=ReduceHardwareConcurrency` gives `hardwareConcurrency` 8 in page, cross-site frame, dedicated (file, nested, blob, data, module), shared and service worker, on a 4-vCPU machine | **[R]** true (`r-y1.json`). **[S]** `navigator_concurrent_hardware.cc`: a hard-coded 8, one code path for every context |
| V2 | "1.1.33 + NPL" prototype: 8 everywhere at Kontrol without the JS getter | **[R]** true at Kontrol incl. shared and service (`r-ikenpl-strict.json`). At Maximum shared and service are refused, so "all contexts, shared and service included, at Kontrol **and Maximum**" (§9.4) is loosely worded |
| V3 | Language coherence (z3): one profile language + `--lang` + header completed by the interceptor | **[R]** and extended **[N]** with `it-IT`: `navigator.languages`, `navigator.language` and `Intl` are `it-IT` in page, dedicated, shared and service worker; the header is `it-IT,it;q=0.9` on 16 kinds of request, including the ones I expected to escape the interceptor: CORS preflight (OPTIONS), WebSocket handshake, `sendBeacon`, EventSource, prefetch, `fetch()` made *inside* a shared and a service worker, and a page fetch routed through a service worker (`o-lang.json`, `req.log`). The claim is stronger than the study showed |
| V4 | 1.1.33 incoherences at Kontrol: fonts 4 vs 13, `local()` none vs DejaVu/Liberation, languages `[en-US,en]` vs `[en-US]`, full version `140.0.0.0` vs `140.0.7339.264`, real GPU string, GPC only in documents, module/data workers with another seed | **[R]** all true (`r-ike-strict.json`) |
| V5 | §2 table for Off, Compatibility, Balanced, Maximum | **[L]** matches `out-ike-*.json` line by line |
| V6 | Hub, engine behaviour: one blob address used by a second tab joins the same instance; still joins after the creator closed; error when nobody is left | **[R]** (`hubtabs.py`, `r-hubtabs.json`) |
| V7 | Hub prototype: 4 tabs at once get one instance; first closed then new joins; all closed then new is fresh | **[R]** (`hubprototest.py`), with the caveat in W6 |
| V8 | Storage partitioning claim (§11: BroadcastChannel, Web Locks and shared workers are split by top-level site) | The study only asserted it. **[N]** true in Qt 6.14: the same third-party frame under two top-level sites gets two shared-worker instances, separate lock lists, and hears no broadcast from the other (`o-part.json`, `o-part2.json`) |
| V9 | Sandbox on in renderers | **[N]** true on the live I.K.E. renderers of the campaign (`Seccomp: 2`, `NoNewPrivs: 1`). See W9 for the evidence gap |
| V10 | Speedometer table | **[L]** means and deviations recomputed from `perf1.tsv`: correct. "Within noise" is the right reading (n=5 can exclude only differences above roughly 8%) |
| V11 | Qt does not give shared/service workers the profile's languages or client hints | **[S]** `ContentBrowserClientQt` has no `UpdateRendererPreferencesForWorker`, and `GetUserAgentMetadata()` is one static engine default. The study's diagnosis is right |
| V12 | y/z series (ReduceScreenSize, StaticStorageQuota, kernel version, `--user-agent` blanks the hints, FontSrcLocalMatching worse, CanvasNoise dead, Mesa string, ClientHints reorder) | **[L]** `exp2.out`/`exp3.out`/`hdr.log` say what the report says. Not re-run |

Rejections I find sound: Mesa `force_gl_renderer` (feeds the GPU workaround list, Mesa only), `taskset`,
`--disable-accelerated-2d-canvas`, `--user-agent`, `FontSrcLocalMatching`, `ReadingFromCanvasEnabled`,
`QWebEngineClientHints` for the full version, a per-site profile, a second process, Rust/C++.

---

## 2. Wrong or overstated

**W1. "Fonts: the same list everywhere" (§0, §6, §10, §23) is not demonstrated, and I think it is not obtainable
as written.** Every measurement shows the opposite (4 vs 13). The proposal "fontconfig list = exactly what pages
are shown" has only two readings, both bad:
- cut the native list to the 4 names pages see: `fontallow.py` keeps DejaVu, Noto (emoji, CJK), Cantarell, Source
  Han and WenQuanYi because the engine *renders* with them, and I.K.E.'s own interface uses the same list. Pages
  would lose emoji and CJK glyphs;
- or drop the JS masks and show pages the native list: pages go from 4 visible names to "allowed ∩ installed"
  (12 here, 13 with Cantarell added), which differs between users. That is a reduction of protection.

The JS masks hide fonts from *detection* while leaving them for *rendering*; fontconfig cannot do that. This row
should be [IPOTESI] at best, and step 2 of the plan should be dropped or rewritten. Note also that §14 marks the
only expected saving (font masks) as an unmeasured hypothesis.

**W2. "Shared workers at Maximum with equivalent protection: [DIMOSTRATO] §8.3" (§1, §23).** What was demonstrated
is that an instance is *shared*. Protection was not: the prototype's prelude is the one line
`self.__npl_prelude = true`, I.K.E.'s real 58 KB prelude was never run through the hub, and the hub is not
integrated in the EPL. The parts that carry the claim are listed in the report as future work (Proxy, `location`,
`locks.query` filter, CSP, Trusted Types, third-party frames, private windows). See §4 for what breaks today.
Correct label: sharing [DIMOSTRATO], equivalence [IPOTESI].

**W3. "Leave the real full version" (§6, §22 decision 3) reduces protection for no gain where it matters.** At
Maximum shared and service workers do not run (or, with the hub, run behind the prelude), so there is no
incoherent context to reconcile: exposing `140.0.7339.264` to every page there only removes a protection the
owner decided on 2026-11-20. At Kontrol the only contexts that disagree are the ones that also show the real GPU
and unnoised pixels, so agreeing on the version alone hides nothing. Recommendation: keep `140.0.0.0`.

**W4. "Brave's 16 GB is a value Chrome never gives" (§3, §9.6, §20) is wrong for Brave's own engine.** **[N]**
Stock Arch Chromium 158.0.8127.88 in this container (16 GB) reports `navigator.deviceMemory = 16`
(`www/dm.html`). The 8 GB cap is true for Chromium 140 **[S]** (`approximated_device_memory.cc`), i.e. for
I.K.E.'s engine, not for Chromium 158. Brave is natural there. Remove "unnatural value" from the Brave findings
and from the comparison table; keep 8 for I.K.E. while its engine is 140, and note that the cap will move when Qt
moves.

**W5. The single-language proposal is under-specified and has two traps the report does not mention.**
- I.K.E. already narrows the language by level (`config.py: _engine_language`: Maximum `en-US,en;q=0.9`, Kontrol
  first language + base, otherwise the user's full list). The report does not say at which levels the profile
  would get one language. At Balanced and Off it would silently cut the user's "Languages for websites" setting
  to its first entry.
- Today the header is produced natively from the profile's list. Moving the base language to the interceptor
  means the requests the interceptor deliberately leaves untouched get the bare `it-IT`: the sensitive Google
  services ("no changed header", 1.1.14) and PayPal/Stripe's own parts return before any header work
  (`shields.py`, `sensitive_hands_off`, `payment_owned`). Those are the sites most sensitive to an unusual
  browser. Either the header must be completed before those early returns (a change to an owner rule) or the
  design is wrong.
- It moves an oddity from a rarely inspected place (service/shared workers, Kontrol and below) to the most
  inspected one: the page's `navigator.languages` (`["it-IT"]`) no longer matches its own header
  (`it-IT,it;q=0.9`) the way Chrome's does. Brave does the same in JS but with a different header weight, so the
  pair is I.K.E.'s own. This is a real trade, not a pure gain, and the owner should see it stated that way.

**W6. The hub test passed partly because of how it was run.** The test pages have no view, so they are hidden and
their timers are throttled to one per second. **[N]** Same prototype, visible tabs: the first tab is on a 600 ms
main-thread task (ordinary page work) while a second tab constructs the worker. The second tab's 60 ms question
times out and it creates **a second instance** (`o-busy.json`: ids `5soqz3` and `omlaci`; a third tab then joins
whichever answers first). The native engine gives one instance in the same sequence (`o-busy-native.json`). In
hidden tabs the hub's first answer took about 890 ms instead of about 150 ms, because the hub's own timers are
throttled. The "60 ms + 120 ms" cost in §13 is the best case of a visible, idle site.

**W7. "A Qt WebEngine update is never blocked and no protection is lost silently" (§18).** The page can fall back;
shared and service workers cannot (no I.K.E. script runs there), so what is lost there is lost with only a test
to notice. And the fallback test "native value is not 8" cannot tell a working lever from a real 8-core computer,
and will misfire the day Chromium changes the constant (the source carries `TODO(435582603)`: vary the number by
platform and form factor): the getter would then say 8 in pages while shared/service say the engine's new number,
an incoherence created by the fallback itself. See advice A4.

**W8. `tools/engine-features.py`: "just add the new names" (§18) does not work.** **[S]** The tool looks for
`BASE_FEATURE(... "Name" ...)` in `.cc/.h/.mm` files and reads names only from three constants of `ike/app.py`.
`ReduceHardwareConcurrency` and `ReduceScreenSize` are declared only in `runtime_enabled_features.json5` (their
base feature is generated at build time); the tool would report them absent or "not verified". The tool needs a
second source, and it is tier B. The Blink names I.K.E. already disables (`PRIVACY_OFF_BLINK`) are not checked
today either.

**W9. Evidence gaps (the facts are true, the files do not show them).**
- Every `out-ike*.json` has `"sandbox": []`; the bare runs list only zygote lines. The scan in `run.py` and
  `ike_run.py` tests `cmdline[0].endswith("QtWebEngineProcess")`, but renderers forked from the zygote have their
  whole command line in one string, so they are skipped. I checked live renderers by hand (V9).
- §2 says two loads per level; `out-ike-balanced.json` has one.
- "WebGPU off on Linux in Qt: [DIMOSTRATO]" was measured on a machine with no GPU; for I.K.E. it is off by its own
  flag (`WebGPUService`), for bare Qt on real hardware it is unproven.
- Network row of the matrix: "real (rtt 0)" in shared/service is not the real network. It is the engine's default
  (`rtt 0`, `downlink` 10) with Chromium's per-origin, per-session rounding noise (9 to 10 in my runs).
- Every GPU-dependent result (canvas hashes, y5, y7) is from llvmpipe with `--ignore-gpu-blocklist`. The report
  says so; the summary for the owner should too.
- §17 "about a hundred lines" for the hub: the existing worker wrapper is several hundred lines of defensive code
  (captured natives, `RAPPLY`, Trusted Types, CSP events, `adopt`, `sameErrors`); a hub written to that standard,
  with the fixes below, is several times the estimate.
- §12-bis (compatibility results) was not in the file I reviewed; single language and the hub were not tested on
  any real site, as the report says.

---

## 3. Missed

**M1. The native request check is the real guarantee at Maximum, and the report never says so.** `shields.py`
blocks every request the engine types as worker, shared worker or service worker at Maximum. That is why a page
that reaches a native constructor still cannot start the site's file directly. The hub works *because* its copy
loads the site's file as a plain script. The same fact is the hub's weak point: **[N]** a native `SharedWorker`
given a blob that the page made (`importScripts(site file)`) arrives as `ResourceTypeScript` and passes
(`o-grab.json`: `prot: false`, both fetches of the file typed `ResourceTypeScript`). So every route to the native constructor is a route to an unprotected shared
worker at Maximum. Today's synchronous wrapper exposes very little; an asynchronous hub exposes much more (§4).

**M2. Upstream reports are an allowed path nobody proposed.** Both root causes are small omissions in Qt, not in
Chromium (V11): no `UpdateRendererPreferencesForWorker` (languages of shared/service workers) and a static
`GetUserAgentMetadata()` (client hints of shared/service workers ignore `QWebEngineClientHints`). Two bug reports
to the Qt project, next to QTBUG-61071, cost nothing, break no constraint, and would remove the language and
full-version questions for good. The report cites only QTBUG-61071.

**M3. A service-worker stand-in was not considered.** I agree no allowed path gives a *real, protected* service
worker: no response rewriting (**[N]** this Qt has no response interceptor class at all, only the request one),
no redirect, no blob, no script injection into workers, `ServiceWorkersAllowed` exists only for I.K.E.'s own URL
schemes. But "refuse" is not the only alternative to "protect": `register()` could answer with a stand-in and run
the site's script inside a protected ordinary worker, without `fetch` interception or push. That is an emulation
with a large surface, probably not worth building, but the compatibility campaign should first say which sites
break at Maximum *because* `register()` fails; if the answer is "sites that only check that it succeeds", a
stand-in that runs nothing is a cheap, safe repair. The report should record the option and why it is or is not
taken.

**M4. Levers I checked that the report does not list (all negative or marginal, so nothing important was missed).**
**[N]** `--force-effective-connection-type` (4G, 3G): no effect in Qt, `navigator.connection` stays `4g,0,~10`
everywhere. `--font-render-hinting=none`, `--disable-lcd-text`, `--force-color-profile=srgb`: no change of the
canvas hash here (inconclusive without real hardware and real LCD text). `--disable-blink-features=UserAgentClientHint`:
no effect. `--disable-blink-features=ComputePressure`: works, removes `PressureObserver` in every context.
`PressureObserver` exists in bare Qt (window, dedicated and shared workers), is covered neither by the EPL nor by
the study's matrix, and delivered no sample in 4 s here; worth one line in the matrix and a decision. **[S]**
`SharedWorker` is itself a runtime feature (`--disable-blink-features=SharedWorker` would remove the constructor
natively, not tested): useless with the hub, listed for completeness.

**M5. The site's own security policy.** A worker started from a file obeys the `Content-Security-Policy` its
*script's* response carries; a worker started from a blob inherits the *document's*. **[N]** Worker script served
with `connect-src 'none'`: natively its `fetch` is blocked, through the hub it is allowed (`o-csp-native.json` vs
`o-csp-hub.json`). The hub would make a site's shared worker run under a looser policy than the site asked for.
The same already holds for dedicated workers from a file in 1.1.33, and I found it in neither `SECURITY.md` nor
the report. Under "security first" this needs an explicit decision (see A8).

**M6. Policies that allow blob workers but not the import.** **[N]** Document policy
`script-src 'unsafe-inline' https://cdn.example; worker-src 'self' blob:`: native shared worker starts; through the
prototype nothing happens at all, no worker and no error event (`o-csp-hub.json`, step "b"). The report's CSP
bullet covers only "the policy refuses blobs". For dedicated workers 1.1.33 has `adopt` (a hello through
`postMessage`); shared workers have no global `postMessage`, so that mechanism must be redesigned over the port.

**M7. "Nothing gets worse" will read the intended changes as regressions.** Cores from 4/8 per site to a fixed 8,
one language, (if adopted) the real full version: the baselines under `tests/data/no-regression/` are tier B and
must be re-recorded by hand. Not in the plan.

**M8. Old computers.** A 4-core Ivy Bridge will announce 8 to every site, Off and hands-off sites included; sites
that size thread pools from it (WASM, encoders) oversubscribe. Today's EPL already says 4 or 8 per site, so this
is not new at Balanced and above, but it is new at Off, and on a 16-core machine Off sites lose the truth they get
today. The report notes it as a regression; it should be put to the owner as a question about the rule "never
reduce real CPU power" (A5).

---

## 4. Attacks on the hub (prototype `hubproto.js`, bare Qt, sandbox on)

| # | Attack or failure | Result |
|---|---|---|
| H1 | **Secret leak, then poisoning, with no trick at all.** The lock name is `SECRET|url|name`, and `navigator.locks.query()` works in any worker of the origin. A page-made worker polls it, reads the secret, opens the same BroadcastChannel and answers every question with an address of its choice | **[N] Succeeds.** A second tab of the site then gets the bare file: `prot: false`, `location` the real URL (`o-atk2.json`). At Kontrol the listener can be a service worker or a policy-refused worker, where I.K.E. has no script and can filter nothing |
| H2 | **Native constructor leak through a prototype the hub calls.** The page replaces `Promise.prototype.then`; the hub's own `.then(function (w) …)` hands it the native `SharedWorker`, whose `constructor` is the engine's | **[N] Succeeds**: `gotNativeCtor: true`, then an unprotected worker (`o-atk1.json`). The same page also read the lock name and the channel name through `LockManager.prototype.request` and `BroadcastChannel.prototype.postMessage`. With the blob variant (M1) this passes Maximum's request check |
| H3 | Split instance under load (W6) | **[N] Happens** in visible tabs with a 600 ms task in the holder |
| H4 | Transfer of objects that cannot be copied. The relay forwards `m.data` with only `m.ports` | **[N]** A `ReadableStream` posted with a transfer list never arrives through the hub (no reply); natively it arrives (`o-xfer.json` vs `o-xfer-native.json`). ArrayBuffers are silently copied instead of moved |
| H5 | Errors. `new SharedWorker("does-not-exist.js")` | **[N]** Natively an `error` event; through the hub nothing in 2 s. A dead connection that reports late (after the 120 ms guess) is also silent |
| H6 | The site's worker policy replaced by the document's (M5) | **[N] Confirmed** |
| H7 | Blob allowed, import refused (M6) | **[N]** Silent failure |
| H8 | Relative addresses inside the worker (`importScripts("lib.js")`, `fetch("api")`) | **[N]** Fail in the prototype (blob base). **[S]** I.K.E.'s real prelude already rewrites them for dedicated workers, so this one is expected to be fine once the real prelude is used; it must be shown in a shared worker |
| H9 | The blob address reaches the site (worker `location`, error file names) | **[N]** Harmless if the copy is revoked at once: construct, revoke immediately, a second tab still joins by the string, and the blob's text is unreadable (`o-rev.json`). The prototype never revokes, so its prelude text (in I.K.E.: the seed) stays readable |
| H10 | Cross-site frames, other profiles | **[N]** Partitioned as the report says (V8). No leak found |
| H11 | Denial of service | Only against the site itself (holding the lock, deleting answers). Not a privacy issue; it becomes one only through H1 |
| H12 | Detectability | Constructor is not native-looking in the prototype (`facadeIsNative: false`, expected to be fixed by the EPL Proxy); first message about 75 ms vs 45 ms visible, about 0.9 s hidden; the script is fetched as `script` instead of `sharedworker`; a transient lock is visible unless filtered in *every* context |

Not tested by anyone: module shared workers (imports run before a prelude that is in the same module), Trusted
Types, the real prelude inside `SharedWorkerGlobalScope`, a site whose level changes while an instance lives, back
and forward cache with an open channel (the prototype opens a channel in every document, even ones that never use
a shared worker).

H1 and H2 are faults of the prototype, not proof that the idea is unsound. But they show where the difficulty is:
the dedicated wrapper is synchronous and touches four natives; the hub is asynchronous, lives across tasks and
leans on promises, timers, channels, locks and maps. Each of those is a place where the page can stand.

---

## 5. Advice

**A1. Change the hub's registry so it needs no answer from another tab.** Let every document connected to an
instance hold a *shared-mode* Web Lock whose name carries the blob address, authenticated
(`HMAC(key, address | worker key)`); a newcomer takes the exclusive decision lock, reads `locks.query()`, verifies
the tag, joins or creates. The browser process keeps that list: no timeouts, no dependence on a busy or throttled
tab (fixes W6/H3), no BroadcastChannel at all (removes H1's injection path; a forged entry fails the tag, a
replayed one points at a protected instance or a dead one). The lifetime matches the instance's: alive while one
client document lives. Derive every name with its own label; never put the key itself in a name.

**A2. Replace the two timers with a handshake.** The prelude can answer the first port message itself before the
site's `onconnect` runs; wait for that or for `error`, never for 120 ms. This also gives the "protected copy
really started" signal that `adopt` needs for shared workers (M6).

**A3. Write the hub to the standard of the existing wrapper, and prove it.** Every method through captured
natives, no value of I.K.E.'s ever passed through a page-reachable `then`, the returned object the engine's own
`SharedWorker` behind the existing Proxy if at all possible (a relay cannot preserve transfer lists: H4), errors
re-fired as `sameErrors` does (H5), the copy revoked at once (H9), the channel or lock created lazily. Then add
H1–H7 as permanent tests, plus module workers, Trusted Types, third-party frames, private windows, visible and
hidden tabs, a busy tab. Only after those pass should Maximum's rule change; until then keep "refused".

**A4. Give the EPL the real core count and compare.** Python knows the real number; pass it in the script's
configuration. "Native equals real and real is not 8" means the lever is gone: use the getter and tell the
shield. "Native differs from real" means the lever works: use *the native value* for worker configuration,
whatever number a future Chromium picks. Tests should assert "equal in every context, and different from the
machine's count when the test pins the count to something else" (the test may use `taskset`; the product may
not), not the literal 8.

**A5. Put three more questions to the owner, beside the report's three.** (1) Cores: may sites at Off, and the
hands-off Google/PayPal/Stripe sites, see 8 instead of the truth, or should the switch be set only when the global
level is Balanced or above (restart on change, as fonts already need)? (2) Language: per level, and what happens
to the user's own language list. (3) The site's worker policy (M5/A8).

**A6. Language: fix the hands-off trap or keep today's native header.** If the single language goes ahead, the
header must be completed before the early returns, with tests for a sensitive Google host and a payment frame.
Otherwise keep the profile list as it is (page and header natural, Chrome-like) and accept one known limit:
shared/service workers at Kontrol and below say the first language only. At Maximum that limit does not exist.

**A7. Drop decision 3 (real full version) and step 2 (fonts) from the plan**, for the reasons in W3 and W1. Keep
the JS font masks; record "fonts in service workers at Kontrol: allowed ∩ installed" as a known limit.

**A8. Worker policy.** Decide whether the protected copy may run a site's worker under the document's policy
instead of its script's. Options: accept and document it (it already holds for dedicated workers); or have the
page-side wrapper learn the script's policy first and refuse or fall back when the script carries one of its own.
Write whichever is chosen into `SECURITY.md`.

**A9. AUTOMAT plan, made realistic.**
- Everything except `fingerprint.js` is tier B: switches (`ike/app.py`), tests, rule files under
  `ike/resources/`, `engine-features.py`, no-regression baselines, `inventory.py`. No AI will introduce or repair
  any of it; say so in the plan and budget it as Claude's work.
- Decide what colour a vanished lever is. If the absolute test goes red on `main` after an Arch engine update,
  nothing is "fully verified" any more and the daily candidates stall on a fault no AI is allowed to fix. Make
  "lever gone, fallback active in pages" a pass with a notice in the signature list, and keep red for "page
  contexts disagree" only.
- The negative test must look at a context with no fallback (shared or service worker at Kontrol), otherwise the
  fallback makes it pass without the lever.
- The hub is code that reaches out (workers, locks, channels). `fix-guard.py` exists to refuse AI changes of that
  kind, so in practice the hub will be maintained by hand; three reviewers will not change that.
- Extend `engine-features.py` to read `runtime_enabled_features.json5` (W8) and include the Blink names already
  in use.
- Fix the sandbox scan in the probe runners before the probe becomes a CI check (W9).

**A10. File the two Qt bugs (M2)** and list them in §19 with QTBUG-61071 as the conditions for reopening the
study.

**A11. Before any implementation, on the owner's PC:** real GPU (NVIDIA proprietary and Mesa), a real multi-tab
session of one site that uses a shared worker, and the campaign's answer to "which sites break at Maximum only
because of shared or service workers". If that list is short, the hub's cost may exceed its value.

---

## 6. Verdict

- **Native coherence layer: go, reduced.** `ReduceHardwareConcurrency` is solid, cheap and reproduced; adopt it
  with A4 and the owner's answer to A5(1). Language coherence is technically proven (more strongly than the report
  shows) but is a trade with two traps (W5); decide it per level, not as a blanket change. Fonts: no. Full
  version: no.
- **Shared-worker hub: promising, not yet a basis for changing Maximum.** Sharing is proven. "Equivalent
  protection" is not: the prototype yields an unprotected worker by two routes (H1, H2), splits under load (H3),
  loses messages (H4) and errors (H5), and alters the site's policy (H6). A redesign along A1–A3 plausibly closes
  all of these, and I found no flaw in the idea itself or in the engine's partitioning. Treat it as a second
  study step with its own prototype inside the real EPL and its own adversarial tests.
- **Service workers at Maximum: the "no" stands.** I looked for another allowed path and found none.
- **Constraints:** no proposal uses a forbidden mechanism (no fork, no DevTools, no interception, sandbox
  intact). Three proposals conflict with "no reduction of protection" or "security first" and need to be dropped
  or explicitly decided: real full version (W3), fonts (W1), worker policy (M5). One touches "never reduce real
  CPU power" at Off (M8).
- **Honesty of the study:** good. I found no fabricated or contradicted measurement; every number I re-ran came
  out the same. The problems are in three summary-level labels ([DIMOSTRATO] on fonts, on hub equivalence, on
  Brave's memory) and in the optimism of the plan's sizing.
