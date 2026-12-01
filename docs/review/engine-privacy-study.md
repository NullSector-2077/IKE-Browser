# Engine Privacy Layer: feasibility study (2026-11-27)

> Written for 1.1.30, where its conclusions were adopted (CHANGELOG.md, 1.1.30;
> `tests/test_engine_privacy_129.py`). Still the reference for what engine
> switches can and cannot change. The probe tools it names
> (`tools/engine-probe/`) are study material, archived in
> [engine-probe-archive/](engine-probe-archive/README.md).

Question (the owner): can I.K.E. present one consistent identity to websites
natively, with engine switches rather than injected JavaScript, without
replacing or forking Qt WebEngine, without weakening any protection, and
maintained automatically by AUTOMAT?

## Setup (verified)

| Program | Version | Where |
|---|---|---|
| Qt WebEngine (Arch `qt6-webengine 6.140.0-2`) | Chromium 140.0.7339.264, security patches of 157.0.8103.50 | local Arch chroot and GitHub Actions (archlinux:latest) |
| I.K.E. (this checkout) at Off, Compatibility, Balanced, Strict (now Kontrol), Maximum | same engine | both |
| Arch Chromium 140.0.7339.207 (Arch Linux Archive): the same engine generation without I.K.E., used as the baseline | same generation | GitHub Actions |
| Arch Chromium 158.0.8127.88: a newer engine generation, used to measure the engine's age | newer | both |

Same machine and conditions per run (Xvfb 1920x1080, Mesa llvmpipe through
ANGLE for WebGL, root in a container so the sandbox is off for every program,
LANG en_US, TZ Europe/Rome). Facts that depend on the machine (GPU, screen,
fonts, memory, network hints) are classified "environment" and left out of
the counts. Repeated runs of bare Qt WebEngine differ in 14 facts (all ECH
GREASE length and network hints): that is the noise.

The probe (`probe.html`) records about 48,000 facts per program: every global
and every interface member (page, same-origin frame, dedicated, shared and
service workers), CSS computed properties, 160 `CSS.supports` tests, 23
at-rules, 26 media queries, 47 V8 error messages, stack format, native
function text, Intl/ICU, navigator and all client hints, WebGL 1/2, WebGPU,
canPlayType/MSE/MediaRecorder/WebCodecs/WebRTC codecs, EME key systems, 37
permissions, the permission policy, `window.chrome`, 24 WebAssembly features,
request headers (names, order, values), the TLS ClientHello (JA4, sorted JA3)
and the HTTP/2 preface (Akamai fingerprint).

## 1. What sites can tell about I.K.E.'s engine (verified)

Page-level facts that differ from the baseline (environment excluded),
GitHub Actions run 46010536780:

| | facts different from Chromium 140 (Arch) |
|---|---|
| Qt WebEngine bare | 474 |
| I.K.E. Off | 451 |
| I.K.E. Compatibility | 472 |
| I.K.E. Balanced | 483 |
| I.K.E. Strict | 464 |
| I.K.E. Maximum | 462 |
| Balanced + candidate switches | 571 |

Against the newer generation (Chromium 158) every row is about 1,800 facts
apart: most of what a site can tell is the engine's age. Strict and Maximum
also refuse service workers and shared workers from a file (by design), which
removes two whole realms (about 11,000 facts); not counted above.

Three layers:

**A. Engine age (the dominant signal, about 75 % of the facts against a
newer engine).** Chromium 140 against 158: 88 interfaces missing, 74 CSS
properties, new CSS functions and selectors, `Temporal`, `Math.sumPrecise`,
permission-policy features, WGSL language features. Network: the TLS
ClientHello of Qt WebEngine equals Chromium 140's (JA4
`t13d1516h2_8daaf6152771_d8a2da3f94cd`, also on tls.browserleaks.com); 158
adds the Trust Anchor IDs extension (0xca34) and ML-DSA signature algorithms.
Only an Arch update of `qt6-webengine` closes this.

**B. Qt WebEngine's own gaps (present in Chromium of the same version, absent
in Qt), independent of the version:**
- 36 globals: PaymentRequest family (5), WebUSB (16), Background Fetch (3),
  Document Picture-in-Picture (2+1), EyeDropper, WebOTP (OTPCredential), Web
  Speech recognition (`webkitSpeechRecognition` family, 5), built-in AI
  (Summarizer, Translator, LanguageDetector, CreateMonitor); plus
  `navigator.usb`, `navigator.getInstalledRelatedApps`,
  `ServiceWorkerRegistration.backgroundFetch`; permission-policy `payment`,
  `usb`, `otp-credentials`.
- `window.chrome` exists but is empty (Chromium has `app`, `csi`,
  `loadTimes`).
- `navigator.permissions.query`: 17 permissions `denied` where Chromium says
  `prompt` or `granted`.
- Intl: Arch builds Qt WebEngine with the system ICU (12 collations, 162
  currencies, 78 numbering systems) where Chromium 140 bundles its own (10,
  159, 69): this reveals "Qt WebEngine on a distribution".
- WGSL language features: 0 (Chromium 140: 4).
- HTTP/3: Qt never uses QUIC (cloudflare-quic.com, third load: `h2`);
  Chromium uses `h3`.
- Widevine: only when I.K.E. finds a CDM (`ike/drm.py`); plain Chromium has
  none either.
- The same as Chromium 140, verified: CSS, V8 errors and stack, WebAssembly
  features, WebGL extensions and parameters on the same GPU, codecs, HTTP/2
  preface, header order of plain Qt.

**C. I.K.E.'s own choices:** a user agent without "QtWebEngine" and brands
consistent in every realm; the kernel version hidden; Balanced adds two
random plugins; the Sec-GPC header and `navigator.globalPrivacyControl`;
Strict and Maximum report `140.0.0.0` as the full version, refuse service and
shared workers, and normalise WebGL to a minimal profile. At the time of the
study Balanced sent `Accept-Language: en-US,en` with no q-values, which no
Chromium sends (fixed by this study, section 8).

**Public tools (GitHub Actions):** CreepJS: bare Qt 63 % "like headless",
I.K.E. at every level 44 %, no lies reported. Cover Your Tracks: every program
unique or nearly unique on the CI machine (an unusual machine, so not
informative about the engine); I.K.E. "some protection". BrowserLeaks TLS:
the same as Chromium 140.

## 2. What engine switches can and cannot do (verified)

Blink's feature lists of 140 and 158 (`runtime_enabled_features.json5`): 399
features stable in 158 do not exist in 140's code at all; only 57 exist
behind a switch (41 experimental, 13 test). Each experiment on bare Qt, with
facts counted against the 158 engine:

| Experiment | fixed | broken | new unique | verdict |
|---|---|---|---|---|
| `--enable-blink-features=` the 57 | 147 | 76 | 14 | no: early implementations differ from the shipped ones (AnimationTrigger, permission element) |
| `--enable-experimental-web-platform-features` | 200 | 633 | 5 | no |
| `--js-flags=--harmony` / `--js-staging` | 0 | 0 | 0 | no effect: Temporal, sumPrecise not built |
| `--enable-features=TLSTrustAnchorIDs` | 0 | 0 | 0 | no effect: needs a root store data file Qt does not have |
| `--enable-blink-features=ScriptedSpeechRecognition` | - | - | - | page process killed ("No binder found for interface media.mojom.SpeechRecognizer") |
| PaymentRequest, EyeDropper, WebOTP, DocumentPictureInPictureAPI, Translation/LanguageDetection/AISummarization APIs | 0 | 0 | 0 | no effect: compiled out or gated elsewhere |
| WebUSB, InstalledApp | appear, `getDevices()` = [] | | | technically possible; adds a hardware-access surface with no chooser in Qt: rejected |
| `--disable-blink-features=Fledge,AdInterestGroupAPI,SharedStorageAPI,AttributionReporting` (+ matching `--disable-features`) | 69 | 0 | 0 | works, but see sections 3 and 7 |

## 3. Removing the Privacy Sandbox advertising APIs

Removing Protected Audience/FLEDGE, Shared Storage, Attribution Reporting and
Private Aggregation: 69 facts closer to the newer engine, none broken,
nothing new. Privacy benefit: these are cross-site advertising and
measurement APIs. Cost (GitHub Actions, 8 alternated runs): probe page median
2542 ms against 2525 ms, start-to-result 3.8 s both: within noise. The same
69 facts move I.K.E. away from Chromium 140, the version it truthfully
presents (TLS, CSS and V8 all say 140), so the change is decided on what it
does for privacy, not on disguise. The independent review (section 7) found
that only Attribution Reporting is active in Qt; section 8 replaces this
candidate.

## 3b. HTTP/3 (QUIC)

Qt WebEngine leaves QUIC off. A server sees "Chromium user agent, never
QUIC": a network-level difference no page script can see but any CDN can log.
`--enable-quic` turns it on (verified). Open points: why Qt leaves it off
(proxies, its own network settings), whether I.K.E.'s DNS-over-HTTPS, proxy
handling and request interception (ad blocking) still apply to QUIC requests.

## 4. Presenting a newer version: not credible (verified)

The engine would claim 158 while the TLS handshake (no 0xca34, no ML-DSA), 88
missing interfaces, 74 CSS properties and JavaScript built-ins say 140.
Anti-bot services compare exactly these. The decision of 1.1.14
(`ike/chromever.py`: present the engine's real version) is confirmed.

## 5. Ideas outside engine switches (assessed, not built)

- `window.chrome.{app,csi,loadTimes}` from I.K.E.'s page script: cheap, would
  remove one classic test; but it simulates a deprecated API (values must be
  plausible) and the rule "no artificial responses" argues against it.
  Owner's decision.
- `Accept-Language` with Chromium's q-values at Balanced (`en-US,en;q=0.9`):
  a fix in I.K.E.'s own Python, no simulation; recommended (adopted).
- QUIC: `--enable-quic` (verified on GitHub Actions run 46016302796): Qt and
  I.K.E. Balanced then use `h3` on cloudflare-quic.com; the probe's facts are
  unchanged (0 fixed, 0 broken). See 3b.
- Missing Qt APIs, permission states, system ICU: not removable without
  changing Qt WebEngine or Arch's build.

## 6. Maintenance (proposal)

`tools/engine-probe/identity_guard.py` (prototype) checks, after each Qt
WebEngine update: the layer's switches still remove their APIs in every realm
(a renamed feature is ignored silently by the engine: this notices it); one
identity in page, frame and workers; JA4 equals the same-generation Chromium;
no new Qt-only gap beyond a recorded baseline. Proposed home: the weekly Arch
runs (`arch.yml`, `arch-testing.yml`) with Chromium of the engine's own
version, its failures routed like any Arch failure to AutoFix. Section 7
point 5 found it unfit in this form; section 8 says what replaces it.

## 7. Independent review (Fable 5.2, high reasoning) and corrected conclusions

The reviewer re-ran experiments in the same Arch chroot (results not
committed). Findings 1 and 4 were reproduced from its result files.

1. **Ad APIs, corrected.** Qt's ContentBrowserClient leaves
   `IsInterestGroupAPIAllowed` and `IsSharedStorageAllowed` at their default
   `false` (Chromium 140 `content_browser_client.cc`): FLEDGE and Shared
   Storage are already inert in Qt (`sharedStorage is disabled`). Attribution
   Reporting is **active** (`IsAttributionReportingOperationAllowed` defaults
   to `true`): a response with `Attribution-Reporting-Register-Source` wrote
   rows in the profile's `Conversions` database on bare Qt and on I.K.E. Off
   and Balanced; I.K.E. sent `Attribution-Reporting-Eligible` and
   `Sec-Browsing-Topics`. `--disable-features=ConversionMeasurement` stops it
   (no header, no database). The section 3 candidate removed the inert APIs
   and kept the working one: replaced by section 8.
2. **References.** Only Arch's own Chromium builds are faithful references
   for the engine (a test build differed in 147 facts at the same version).
   `CookieDeprecationLabel` and `Request.targetAddressSpace` are not Qt gaps.
3. **More Qt tells, none removable by a switch** (supports conclusion 2):
   `new URL('foo:bar').origin` is `"foo://"` (Chromium `"null"`);
   `navigator.connection.rtt` 0 / downlink about 10 (Chromium 100 / about
   1.5); `PublicKeyCredential.getClientCapabilities()` never settles; PDF in a
   frame leaves an `<embed>`; `wakeLock`, MIDI, Picture-in-Picture refused;
   `hrefTranslate`, `allowPaymentRequest` missing.
4. **One identity everywhere was false**: shared and service workers reported
   `languages ['en']` and the page's Intl locale was `en`, while the page said
   `en-US`; GPC was absent in workers. `--lang=<user's language>` (then set by
   I.K.E. only at Maximum) fixes Intl and the workers' language (verified).
5. **identity_guard.py** as proposed is unfit: JA4 must drop GREASE signature
   algorithms (fixed in `run.py`); its realm check compares too little; it
   ignores refused realms; and its files are tier B, so no AI may repair it:
   failures would wait in "retrying" forever.
6. Numbers carry noise: I.K.E. refused the self-signed test certificate (18
   TLS facts counted; I.K.E.'s HTTP/2 preface not measured), header facts are
   counted once per request (about 6 real signals), Balanced's random plugin
   names add 6 per comparison. "Byte for byte" TLS: only JA4 and sorted JA3
   were shown equal.
7. No switch set makes I.K.E. match a real crowd of users: switches are
   decided on what they do, not on disguise.
8. `--enable-quic`: Chromium uses QUIC only for direct connections (a proxy is
   not bypassed); interception (ad blocking) is above the transport.
   Unmeasured: the QUIC handshake fingerprint, CPU on old PCs, Local Network
   Access over h3; Alt-Svc in `Network Persistent State` becomes cross-site
   state (connections are not partitioned by default in 140).
9. I.K.E.'s own: autoplay allowed without a gesture at Off and Balanced;
   Strict fetched worker scripts with `Sec-Fetch-Dest: script`; no WebRTC
   connection candidates (by design).

## 8. Conclusions after the review

- Verified not feasible: closing the version gap, removing Qt's own gaps,
  presenting a newer version, by switches or otherwise without changing Qt.
- Worth doing (native, small, measured), adopted in 1.1.30:
  1. `--disable-features=ConversionMeasurement` (and the blink feature
     `AttributionReporting`): stops a working cross-site ad-measurement API;
     `BrowsingTopics` off as well. Cost: 16 page facts away from the newer
     engine, none toward anything rarer that is not already distinct.
  2. `--lang=<user's language>` at every level: one language in every realm.
  3. `Accept-Language` with Chromium's q-values at Balanced.
- To measure before deciding: `--enable-quic` (fingerprint, CPU, Local
  Network Access, Alt-Svc state).
- Not recommended: exposing APIs Qt cannot serve (renderer kills, hangs),
  `window.chrome` emulation (a simulated API).
- Maintenance: an informational line in `release-ready.yml`'s notice from a
  weekly probe against Arch's Chromium of the engine's version, with the
  removed-API list derived at run time; not an AutoFix job.

## 9. Round 2: Chromium of the engine's version as the only baseline

The owner's request (2026-11-27). GitHub Actions run 46024103140, Arch
container. Baseline: Arch's Chromium 140.0.7339.207 (Arch Linux Archive), the
closest Arch build to Qt WebEngine's 140.0.7339.264; picked by the workflow
from the installed engine's version, so it follows Qt WebEngine updates by
itself. Each program run twice to measure noise. `tools/engine-probe/classify.py`
sorts every page-level difference:

| I.K.E. | engine (from Qt) | I.K.E.'s own | noise | test artefact |
|---|---|---|---|---|
| Off | 332 facts / 73 signals | 23 / 7 | 27 / 5 | 15 / 2 |
| Balanced | 332 / 73 | 52 / 11 | 27 / 5 | 15 / 2 |
| Strict | 323 / 71 | 63 / 15 | 9 / 2 | 15 / 2 |
| Balanced + approved changes | 330 / 71 | 59 / 19 | 27 / 5 | 15 / 2 |
| Strict + approved changes | 321 / 69 | 80 / 24 | 9 / 2 | 15 / 2 |

Approved changes (`--lang`, `ConversionMeasurement`/`BrowsingTopics` off,
blink `AttributionReporting`/`TopicsAPI` off, Accept-Language in Chromium's
form): the language is the same in every realm (Intl locale fixed), the
Accept-Language difference is gone, and the profile keeps no attribution
source (bare Qt and I.K.E. before: 3 rows in `Conversions`; Chromium 140:
none, so Qt stores more than Chromium does). They add 8 to 9 API signals
(`attributionSrc`, `browsingTopics`, ...) that Chromium 140 still exposes.

The 71 engine signals are 14 things: Payment Request, WebUSB, Background
Fetch, Document Picture-in-Picture, EyeDropper, WebOTP, speech recognition,
built-in AI (4), `hrefTranslate`/`allowPaymentRequest`, empty
`window.chrome`, 17 permission states, system ICU (3 lists), network quality
(rtt 0), `Pragma`/`Cache-Control` on `no-store` fetches. Behaviour
(extra.html): URL origins of unknown schemes (`"foo://"` against `"null"`),
WebAuthn (`getClientCapabilities` hangs, no public-key credentials), Wake Lock
and MIDI refused. I.K.E.'s own: GPC, plugins, client-hint platform version,
autoplay without a gesture (Off/Balanced), Picture-in-Picture off.

None of the 71 engine signals has an engine switch (round 1 and the review).
Closing them needs either Qt WebEngine changes or page-script simulation:
possible for `window.chrome`, permission states, network quality and URL
origins (values only), impossible honestly for the missing APIs (they would
have to work).

## 10. Security part (the owner's request, 2026-11-27)

Measured on Arch Linux (GitHub Actions run 46030855554 and the local chroot):

| Check | Qt WebEngine / I.K.E. | Chromium 140 (Arch), baseline |
|---|---|---|
| ELF hardening (PIE, full RELRO, NX, stack protector, fortify) | yes | yes |
| V8 heap sandbox compiled in (`--js-flags=--sandbox-testing` recognised) | yes | yes |
| expired, wrong host, self-signed, untrusted root, Superfish, eDellRoot (badssl.com) | blocked | blocked |
| TLS 1.0/1.1, RC4, 3DES, NULL, DH1024 | refused | refused |
| revoked certificate (revoked.badssl.com) | **opens** | blocked (CRLSet) |
| key pinning (pinning-test.badssl.com) | opens | opens |
| HSTS preload list (12 long-preloaded names, sub-resources of an http page) | **not applied** | not applied |
| Certificate Transparency (no-sct.badssl.com) | not measurable: the test host's certificate has expired | |

Revocation: Qt WebEngine has no component updater, so no CRLSet; no engine
switch turns it on. HSTS preload: Chromium 140 itself no longer applies the
list (the build is too old for it; the newer engine applied 10 of the 12);
I.K.E.'s own automatic HTTPS (`https_only`, on by default) still sends every
top-level `http://` page to HTTPS, so the gap is limited to sub-resources of
plain-HTTP pages.
