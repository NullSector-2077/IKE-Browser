# I.K.E. Engine Privacy Layer / fingerprint protection: inventory (reference 1.1.33)

Read-only analysis. Reference tree: I.K.E. 1.1.33 (PR #249, commit 54c0ee1),
checked out at `scratchpad/ike-1.1.33`. Compared with `main` (1.1.32, a74d077).
Paths below are relative to the 1.1.33 tree. `fp.js` = `ike/resources/fingerprint.js`
(1.1.33: 4,356 lines, 241,378 bytes; 1.1.32: 4,158 lines, 231,291 bytes).

Line numbers: for fp.js and shields.py they are 1.1.33's. Most were read directly
with grep in the 1.1.33 tree; a few inside long blocks were worked out from the
1.1.32 lines plus the diff offset (+5 after fp.js:326, more after the 1.1.33
insertions). They may be off by 1-3. app.py, webview.py, fontallow.py, fontcheck.py,
timezone.py, osinfo.py, chromever.py, securebar.py, ike_boot.py are byte-identical
between 1.1.32 and 1.1.33. config.py differs only by Translate settings (+6 lines
after line 362) and `set_site_level(..., explicit=False)` (config.py:755).

Markers: **[verified]** read in the code; **[doc]** taken from repository
documentation; **[inference]** my reasoning, not checked by running anything. Nothing
was executed: this container has no PyQt6 (`ModuleNotFoundError`), so no test ran.

---

## 0. What changed 1.1.32 -> 1.1.33 (EPL-relevant only)

| Area | 1.1.32 (main) | 1.1.33 | Where |
|---|---|---|---|
| Site's own unprotectable workers at **Maximum** (service workers, shared workers from a file, dedicated workers whose protected copy is refused) | **allowed** like Kontrol (owner's decision 2026-11-28 morning, ROADMAP line 84), except a safety-warning page or a user block | **always refused** (back to 1.1.31's strictness, with 1.1.32's code). No exception: not a "workers allowed" choice made at Kontrol, not the site's fingerprint switch | JS: `keepWorkersOut = strict && (maximum \|\| ...)` fp.js:311-326. Python: `if lv >= 4 or self.s.worker_danger(first_host) or (...)` shields.py:779 |
| Kontrol | own workers run (counted `workers_open`) | the same, plus: sites where they ran are remembered for the session (`workers_open_sites` / `workers_open_private`, shields.py:1061-1065, 788-791, `workers_ran()` 1598-1602) so the octagon gives no green there | shields.py |
| "Use Kontrol on this site" | - | `set_site_level(host, level, explicit=True)` keeps a site level equal to the global level so a parent domain's Maximum does not apply | config.py:755 |
| VideoFrame / ImageBitmap read-backs of a canvas | **real pixels** via `new VideoFrame(canvas)` -> VideoEncoder (EPL-1) | `VideoFrame` constructor, `createImageBitmap`, `OffscreenCanvas.transferToImageBitmap` take the canvas's exported noisy copy (page and workers) | fp.js:2828-2880 (page), 2019-2035, 2099-2145 (worker) |
| AudioWorkletNode inputs and AudioParams | **real samples** (EPL-2) | `AudioNode.connect/disconnect` wrapped: anything connected to an `AudioWorkletNode` input or an `AudioParam` goes through a `GainNode` with the site's factor (1 +- up to 0.1 %, never 1) | fp.js:2993-3076 |
| Tests | - | new `tests/test_fp_coverage.py` (absolute context x level matrix), `tests/test_fp_media_reads.py`; `test_site_workers.py` rewritten for Maximum (656 lines) | tests/ |
| Docs | SECURITY.md says own workers run at Kontrol **and Maximum** | SECURITY.md: refused at Maximum; new row EPL-1/EPL-2 with the limits; new `docs/review/worker-guard-study.md` (not adopted) | docs/ |

Stale/contradicting text found:
- In **1.1.32** (main) the comments at fp.js(1.1.32):3244-3249 ("at Maximum the request
  check refuses its script") and :3335 ("Not at Maximum, where the file is refused")
  contradicted the code (Maximum let the file run). In 1.1.33 they are correct again.
- `docs/review/fp-audit-1.1.32.md` table says Maximum "refused" for shared/service
  workers from a file: wrong for 1.1.32's final code, right again for 1.1.33.
- `docs/SECURITY.md` "Known limits (not solved)": "Workers started from a file of the
  site see the real values of the computer" is outdated for *dedicated* workers at
  Kontrol/Maximum (wrapped since 1.1.25); still true at Balanced, and true for shared
  and service workers at Kontrol.
- ROADMAP.md lines 84-92 (1.1.32: "Maximum runs the sites' own workers too") are
  superseded by 1.1.33 (CHANGELOG 1.1.33, first bullet). I did not check whether
  ROADMAP in the 1.1.33 tree was updated.

---

## 1. Architecture

### 1.1 Delivery
- **One profile script** named `"content"` (`FP_SCRIPT`, shields.py:416; the neutral
  name avoids "ike-fp" in error stacks, audit M-5). Built in `Shields.apply_settings`
  (shields.py:1658-1760): `fp_cfg` dict (shields.py:1725-1743) is `json.dumps`-ed and
  substituted for `__IKE_CFG__` in the whole fp.js text, wrapped by `limited()`
  (shields.py:444-450: a `// ==UserScript== @exclude chrome-error://*` footer so it
  never runs in blocked-frame error pages).
- `setInjectionPoint(DocumentCreation)`, `setWorldId(MainWorld)`,
  `setRunsOnSubFrames(True)` (shields.py ~1746-1749) **[verified]**. So it runs in
  the page's own world before any page script, in every frame (same- and
  cross-origin, each frame its own instance), never in workers or worklets (Qt
  `QWebEngineScript` cannot reach workers; worker-guard-study.md section 1 **[doc]**).
- Inserted after `ike-mediahook` ("content-2", MainWorld, only with the Plasma
  extension) and before consent.js (ApplicationWorld). Removed and re-inserted on
  every `apply_settings()` call (shields.py ~1677-1680), i.e. on any settings change,
  site-level change, warning bypass (securebar.py:126), fontcheck result
  (fontcheck.py:170), lookalike bar, repair etc. New script text applies to **new
  documents only** **[inference: Qt semantics]**.
- Same-origin windows the engine does not inject into (fresh `about:blank` iframes,
  pop-ups, `location.replace('about:blank')`): protected by the page's instance via
  `install(cw)` from the frame guard (`adopt` fp.js:3981, `sweep`, `guard`
  fp.js:3997-~4318) which hooks DOM insertion methods, innerHTML, document.open/write
  and a parser-time MutationObserver.
- Realm reuse detection: `REUSED` (fp.js:19-25) and `ownInstance` (fp.js:~1618).
- Payment frames (`CFG.payframes` = PAYMENT_SITES): the script returns immediately
  in a non-top frame of PayPal/Stripe (fp.js:197-203): **no protection at all there**.
- Off (`lv === 0`): returns (fp.js:244). Compatibility / site "fp" switch off
  (`nofp` -> `lv = min(lv,1)`, fp.js:246-255): only GPC getter (fp.js:257-262),
  passkey answers as Proxies, and the Firefox identity on Google sites (fp.js:264-285).
- Anti-detection layer: captured built-ins before page scripts (fp.js:26-158:
  `RAPPLY`, frozen WeakMap/WeakSet wrappers, typed-array getters, `then()` with an own
  species), `Function.prototype.toString` patched per realm to return native text
  for every replacement (`natives` map; `method/accessor/wrap/getter/setter`
  fp.js:~1345-1392), error stacks cleaned of "userscript" lines (`clean`, ~1321),
  `ErrorEvent.filename/lineno` remapped for patched worker addresses (fp.js:3959-3969).

### 1.2 Seed / keys
- Python: `profile_keys[id(profile)] = secrets.token_hex(16)` at `make_profile`
  (shields.py:1508): **random per profile per browser session** (normal profile,
  each container profile, the private profile, the watcher's quiet profile each get
  their own). `CFG.key` carries it.
- JS: `SITE_KEY = sha256(CFG.key + '|' + siteOf(host))` (fp.js:440);
  `seed = parseInt(SITE_KEY.slice(0,8),16)` (fp.js:457); `CFG.key = null` after use.
  `host` = **top-level site**: `location.ancestorOrigins` last entry, else
  `top.location.hostname` (fp.js:174-181), so every frame of a page (including
  cross-origin frames) shares the page's level and noise. `siteOf` = registrable
  domain from the Public Suffix List, passed as 24-bit FNV codes (`CFG.psl`,
  shields.py `psl_codes()` 299; fp.js:342-376); fallback heuristic lists.
- Private windows: one off-the-record profile created lazily and kept for the app's
  lifetime (`App.private_profile`, app.py:168-172; `_private` never reset **[verified:
  no other assignment found]**): all private windows of one session share one key,
  different from the normal profile's.
- Other derived keys: `EXPORT_SALT` (fp.js:688-694, export jitter), AudioWorklet
  `fudge` (fp.js ~3020), data: workers and module blob workers get a **random own
  seed** (`preludeFor(..., ownSeed)` uses `crypto.getRandomValues`, fp.js:2424-2433).
  `report_key` (incompat diagnosis) and `media_keys` are separate secrets.

### 1.3 How settings reach the page script
`fp_cfg` (shields.py:1725-1743): `level` (global `shield_level`), `sites`
(`site_levels` + LOGIN_HOSTS -> compatibility + SENSITIVE_HOSTS -> off), `key`, `gpc`,
`nofp` (sites with fp switch off), `rk`, `wkout` (`workers_out()`: user's per-site
worker choices map, exact hosts of warnings, LAN-allowed sites; shields.py:1637-1657),
`payframes`, `ffua`/`ffsignin`/`ffsites` (Firefox identity for Google), `os`,
`platform`, `platformVersion` (""), `ffAppVersion`, `ffOscpu`, `fonts`
(`fontcheck.findable()`: the masked names this machine can actually render, or None =
all 714), `psl`. JS resolves the level with `levelFor(host)` walking parent domains
(fp.js:183-191).

### 1.4 Per-site vs global
Applied **per site** (page script reads `CFG.sites`; request interceptor uses
`cfg.level_for(first_host)` per request): everything in fp.js; header rewrites
(Accept-Language at >=3, full-version reduction at >=3, network hints at >=2,
referrer trim at >=2, worker-script refusal at >=3); LocalFontsAccess permission
denied at >=Kontrol (webview.py:675-678).

**Global / engine- or profile-wide** (cannot differ per site):

| Item | Levels | Mechanism | Takes effect | Where |
|---|---|---|---|---|
| Font allowlist (only DejaVu, Liberation, Noto, Cantarell, SourceHan, wqy) | **global** Kontrol/Maximum | `FONTCONFIG_FILE` -> generated config with `<selectfont>` reject/accept globs; also affects I.K.E.'s own UI | restart | fontallow.py:38-46, `apply()` 115; called app.py:2008 |
| `--lang=<first language>` | all levels; value from `engine_language(global level)` (Maximum or "Common English": en-US; Kontrol: first tag; else user's first) | engine switch | restart | app.py:1753-1756, `engine_lang_switch` 1795; config.py:795-812 |
| Profile Accept-Language (`setHttpAcceptLanguage`) | all; global level: Maximum `en-US,en;q=0.9`, Kontrol `xx-YY,xx;q=0.9`, else Chrome-style q-values | profile setting | live on `apply_settings` | shields.py:1662; config.py:806-847 |
| User agent | all levels: `Mozilla/5.0 (X11; Linux x86_64) ... Chrome/<engine major>.0.0.0 Safari/537.36` | `profile.setHttpUserAgent` | live | shields.py:1465-1490 `_identity`; osinfo.py:79-83; chromever.py:97-99 (engine's own major) |
| Client hints | all levels: `clientHints().resetAll()`, platform "Linux", platformVersion "", model "" | profile `clientHints()` | live | shields.py:1479-1488; osinfo.py:53-68 |
| Default font families (Times New Roman / Arial / Monospace / Comic Sans MS / Impact) | all levels | `QWebEngineSettings.setFontFamily` | live | shields.py:1586-1596 |
| Time zone UTC | opt-in `protect_timezone` (default False), any level | `TZ=UTC` in env while the engine starts, restored for I.K.E. | restart | timezone.py:33-57; app.py:2066 |
| StaticStorageQuota, ReduceUserAgentDataLinuxPlatformVersion, PartitionConnectionsByNetworkIsolationKey, LNA features | all levels | `--enable-features` | restart | app.py:1609-1620, 1777-1786 |
| ConversionMeasurement, BrowsingTopics off; blink AttributionReporting, TopicsAPI off | all levels | `--disable-features`, `--disable-blink-features` | restart | app.py:1627-1628, 1787-1790 |
| WebRTC "public interfaces only" | all levels (setting `webrtc_hide_ip`, default True), per-site off via site_opt "webrtc" | page `WebRTCPublicInterfacesOnly` | per navigation | webview.py:202-206, 574-585; shields.py:1666-1669 |

Consequences noted in docs/SECURITY.md "Known limits of the noise" **[doc]**: a site
set to Kontrol/Maximum *by itself* (global Balanced) gets no font allowlist (CSS
`@font-face local()` and file workers still find installed fonts) and, at site
Maximum, the engine's own texts and time-zone names stay in the system language.
**[inference]** Conversely, at global Maximum a site lowered to Balanced still sends
`en-US,en;q=0.9` (profile header) and the engine's `--lang=en-US`, because the
interceptor only rewrites Accept-Language upward (lv>=3).

---

## 2. Protection table

Levels: C=Compatibility, B=Balanced, K=Kontrol (`strict` internally), M=Maximum.
Contexts: **P** top document, **SF** same-origin frame (own instance; empty frames via
guard), **XF** cross-origin frame (own instance, top site's level/seed),
**IW** inline blob/data/filesystem dedicated or shared worker (prelude), **FW**
dedicated worker from the site's file, **NW** nested worker, **MW** module worker,
**ShW** shared worker from a file, **SW** service worker, **AWL** AudioWorklet,
**PWL** PaintWorklet. "prelude" contexts = IW, FW (K/M only), NW, MW.

| # | Surface | Levels | Mechanism | Contexts covered | Noise / fixed | fp.js lines (1.1.33) |
|---|---|---|---|---|---|---|
| 1 | Canvas 2D `getImageData` | B,K,M | JS wrapper; B: `farble` over all opaque pixels (lowest bit set from hash of seed, pixel and previous pixel; ~1/8 of sampled pixels; stride grows above 400k bytes); K/M: `canvasTrack` marks canvases of only solid rects/putImageData as exact, else `farbleEdges` (only pixels differing from 4 neighbours) | P, SF, XF; workers for OffscreenCanvas | per-site deterministic noise | farble 483-510, farbleEdges 632-670, canvasTrack 736-828, wrapper 2716-2731 |
| 2 | Canvas exports `toDataURL`/`toBlob` | B,K,M | JS: draw into a fresh canvas, getImageData + noise + `jitter(EXPORT_SALT)` (1 in 32 of noise-eligible pixels), putImageData, export the copy (`noisyCopy`) | P, SF, XF | site noise + site export jitter (same at every export on a site since 1.1.30) | jitter 695-719, exported 2690, noisyCopy 2695-2707, wraps 2708-2715 |
| 3 | OffscreenCanvas `getImageData`/`convertToBlob` | B,K,M | as 1-2 (`offNoisyCopy` in 1.1.33) | P, SF, XF, prelude workers | noise | page 2724-2750; worker 2000-2040 |
| 4 | **VideoFrame from canvas**, `createImageBitmap(canvas)`, `transferToImageBitmap` (NEW 1.1.33) | B,K,M | Proxy on `VideoFrame` constructor; wrap createImageBitmap / transferToImageBitmap; feed noisyCopy/offNoisyCopy | P, SF, XF, prelude workers (OffscreenCanvas) | noise (as toDataURL) | page 2822-2880; worker 2099-2145 |
| 5 | `VideoFrame.copyTo` | B,K,M | JS: `viewNoise` on destination after the promise | P, SF, XF, prelude workers | noise | page ~2811-2820, worker ~2088-2097 |
| 6 | Text width (`TextMetrics.width`) | K,M | getter: `widthNoise` factor 1 +- (1..30)e-7 keyed on width bits + seed | P, SF, XF, prelude workers | noise (never 1) | 517-528; page 2752-2760; worker 1856-1860 |
| 7 | WebGL vendor/renderer (UNMASKED_*) | B | `getParameter` wrap: one of 8 common Intel-Mesa/NVIDIA models of the real maker (`gpuFor`), per site per session | P, SF, XF, prelude workers | fixed per site (random per session) | GPUS 986-995, gpuFor 1005-1018, page ~2797-2806, worker 2073-2080 |
| 8 | WebGL extensions | B: hide random subset of 20 rare extensions per site; K/M: fixed list of 23 (`GLX.exts`), `WEBGL_debug_renderer_info` never offered | JS wrap getExtension/getSupportedExtensions or `glIdentity` | same | B: per-site; K/M: fixed for all users | EXT_POOL ~1021-1031, GLX 1052-1070, glIdentity 836-896 |
| 9 | WebGL limits (`getParameter` numeric, `getShaderPrecisionFormat`?, sample counts) | K,M | `glIdentity`: fixed floor (never above real) | same | fixed | 836-896, GLX.lim 1059-1069 |
| 10 | WebGL `readPixels`, WebGL2 pixel-pack buffer `getBufferSubData`/`copyBufferSubData` | B,K,M | `glReads` + `viewNoise` (byte arrays only; float reads exact; K/M skip flat pixels) | P, SF, XF, prelude workers | noise | viewNoise 588-619, glReads 904-960, page ~2770-2810, worker ~2048-2085 |
| 11 | WebGPU | B: `GPUAdapterInfo` vendor/architecture = fake model, device/description ""; K/M: `requestAdapter()` resolves null | JS | P, SF, XF, prelude workers | fixed per site / none | gpuInfo 1599-1611; page 2881-2893; worker 2171-2194 |
| 12 | Audio: OfflineAudioContext rendered buffers (`getChannelData`, `copyFromChannel`), `OfflineAudioCompletionEvent.renderedBuffer`, ScriptProcessor `inputBuffer` | B,K,M | buffers marked as engine-rendered; each sample * (1 +- 0.1 %) from hash(seed, sample bits, previous sample); once per Float32Array (`seenBuffers`) | P, SF, XF (no audio in workers) | noise | audioNoise ~2907-2912, 2913-2968 |
| 13 | `AnalyserNode` float and byte data | B,K,M | per-call loop: float factor as 12; byte: lowest bit of ~1/8 of values from (index ^ seed) | P, SF, XF | noise (byte noise depends on index only) | 2969-2992 |
| 14 | **AudioWorkletNode inputs and any AudioParam** (NEW 1.1.33) | B,K,M | wrap `AudioNode.connect/disconnect`: insert a GainNode with `fudge` (one factor per input/param) | main-thread graph (P, SF, XF); the worklet code itself runs unpatched | single scalar factor per input (ratios kept; ConstantSource can recover it [doc SECURITY.md EPL row]) | 2993-3076 |
| 15 | `navigator.hardwareConcurrency` | B,K,M | getter: 4 or 8 (<= max(real,4)) per site | P, SF, XF, prelude workers | fixed per site | 962-972, 3099; worker 1935 |
| 16 | `navigator.deviceMemory` | K,M | getter 8 | P, SF, XF, prelude workers | fixed | 3100; worker 1936 (`c.mem`) |
| 17 | `navigator.plugins`/mimeTypes | B: real list + 2 invented names per site; K/M: Chrome's 5 PDF viewers in a per-site order (1 of 120) | Proxy views via engine getters | P, SF, XF | per site | pluginList ~1212-1275, pluginPrototypes ~1278-1314, 3083-3098 |
| 18 | `navigator.languages`/`language`, Intl defaults | B: page untouched (engine `--lang` + Chrome-style list); workers get the page's list. K: [first, base]. M: ['en-US','en'] + `language` + Intl constructors/`toLocale*`/`localeCompare` default locale rewritten (skipped when the engine already answers en-US) | JS + `--lang` + Accept-Language | P, SF, XF, prelude workers | fixed | langs 1074-1093; page 3112-3195; worker 1945-1990 |
| 19 | Accept-Language header | B: profile (Chrome q-values); K: `xx-YY,xx;q=0.9`; M: `en-US,en;q=0.9` | interceptor rewrites at lv>=3 only when it differs from the profile's | all requests incl. workers' | fixed | shields.py:894-901; config.py:806-847 |
| 20 | Time zone | opt-in, all levels | engine `TZ=UTC` | **all contexts incl. ShW/SW/AWL** (engine-level) | fixed | timezone.py |
| 21 | Screen size, avail*, availLeft/Top, colorDepth/pixelDepth, outerWidth/Height, screenX/Y | K,M | getters: smallest common size >= real from 12 sizes; avail = size; 24-bit; outer = inner; position 0 | P, SF, XF (no screen in workers) | fixed | SCREENS 1094, usualScreen 1096-1101, 3248-3298 |
| 22 | `matchMedia` device-width/height/aspect-ratio | K,M | rewrite each device-* feature to always-true/false for the shown size; `MediaQueryList.media` restored | P, SF, XF | fixed | mq* 1103-1180, 3264-3287. CSS `@media` still sees real size [doc] |
| 23 | `devicePixelRatio`, viewport | none | - | - | real | (not wrapped [verified by grep]) |
| 24 | Fonts by measurement | K,M | `maskFonts`: one empty FontFace (unicodeRange U+D800) per findable masked name in `document.fonts`; FontFaceSet iteration/size/has/delete/clear/load hide them; `FontFace` Proxy strips `local()` | P, SF, XF, prelude workers (built lazily) | fixed (same for all users) | MASKED_FONTS (714 names), maskFonts 2493-2610; worker 1745-1830 |
| 25 | Fonts at engine level | global K/M only | fontconfig allowlist | all contexts incl. ShW/SW and CSS `local()` | fixed | fontallow.py |
| 26 | `queryLocalFonts` | K,M | reject NotAllowedError + permission denied in Python | P, SF, XF | - | 3308-3316; webview.py:675-678 |
| 27 | Speech voices | B: voices of page languages + English; K/M: default voice only | wrap getVoices | P, SF, XF | filter | 3196-3237 |
| 28 | Battery | K,M | getters: charging true, level 1, chargingTime 0, dischargingTime Infinity | P, SF, XF | fixed | 3240-3247 |
| 29 | `mediaDevices.enumerateDevices` | K,M | resolves [] | P, SF, XF | fixed | 3297-3302 |
| 30 | `Keyboard.getLayoutMap` | K,M | rejects SecurityError | P, SF, XF | - | 3303-3307 |
| 31 | `navigator.connection` (NetworkInformation) | B,K,M | getters 4g / rtt 50 / downlink 10 / saveData false | P, SF, XF, prelude workers | fixed | NET 1073, 3101-3111, worker 1937-1944 |
| 32 | Network client hints (rtt, downlink, ect) | B,K,M | interceptor rewrites only hints already sent | requests | fixed | shields.py:347, 385-397, 889-891 |
| 33 | UA string | all | profile UA = engine's Chrome major, reduced | all contexts incl. ShW/SW | fixed | shields.py:1465-1490 |
| 34 | `userAgentData.getHighEntropyValues` | K,M | JS: versions -> `major.0.0.0`, architecture x86, bitness 64, platform Linux, platformVersion "", model "", wow64 false, formFactors Desktop (keys kept in engine order) | P, SF, XF, prelude workers | fixed | 3317-3345; worker 2146-2170 |
| 35 | Sec-CH-UA-Full-Version(-List) headers | K,M | interceptor `_reduce_full_version` | requests | fixed | shields.py:399-420, 892-893 |
| 36 | Client hints platform version | all | profile clientHints platformVersion "" + engine feature ReduceUserAgentDataLinuxPlatformVersion | all incl. ShW/SW | fixed | shields.py:1484-1487; app.py:1616 |
| 37 | Firefox identity (Google sites, `login_compat`) | C..M (not Off) | headers: Firefox UA, empty Sec-CH-UA*; JS: navigator.userAgent/appVersion/vendor/productSub/oscpu/buildID, delete userAgentData, NavigatorUAData, window.chrome; Firefox passkey caps | P, SF, XF only — **not in workers** [verified: no ffua in workerPatch] | fixed | fp.js:211-225, 1580-1596; shields.py:46, 791-803 |
| 38 | `window.chrome` (loadTimes, csi, app) | B,K,M (not Firefox sites) | JS object as Chromium 140 | P, SF, XF | values from page timing | chromeObject 1399-1486 |
| 39 | `navigator.permissions.query` states | B,K,M | change "denied" (or "prompt" where Chromium says granted) to Chromium 140's answers for 17 names | P, SF, XF — **not workers** | fixed | CHROMIUM_PERMS 1493, chromiumPermissions 1499-1525 |
| 40 | Passkeys (`isUserVerifyingPlatformAuthenticatorAvailable`, `isConditionalMediationAvailable`, `getClientCapabilities`) | C,B,K,M | answered like Chromium 140 (conditionalCreate false); at C as Proxies of the natives | P, SF, XF | fixed | PASSKEY_CAPS 231-241, passkeys 1543-1576 |
| 41 | GPC | C..M if `send_gpc` | `navigator.globalPrivacyControl = true` (page only) + `Sec-GPC: 1` header | page realms; header on all requests incl. workers | fixed | fp.js:257-262, 2647-2653; shields.py:843, 888 |
| 42 | WebRTC local IPs | all (setting) | engine attribute public interfaces only | engine | - | webview.py:202-206 |
| 43 | Storage quota | all | engine feature StaticStorageQuota | engine | fixed 10 GiB | app.py:1612-1616 |
| 44 | `window.name` across sites | B,K,M | cleared on a top-level cross-site navigation not opened by a script | P | - | fp.js:446-455 |
| 45 | Referer cross-site | B,K,M (`trim_referrer`) | interceptor trims to origin | requests | - | shields.py:902-918 |
| 46 | Attribution Reporting, Topics | all | engine switches off | engine | - | app.py:1621-1628 |
| 47 | HTTP/3, partitioned connections | all | `--enable-quic`, PartitionConnectionsByNetworkIsolationKey | engine | - | app.py:1770-1776, 1616-1620 |

Not covered at all [verified by grep]: devicePixelRatio, performance.now / timers
(no clamping), getBoundingClientRect/ClientRects, CSS `@media` device features,
`captureStream()` of a canvas (and MediaStreamTrackProcessor on it) [doc SECURITY.md
EPL row], float WebGL reads, permissions/GPC/Firefox identity inside workers.

---

## 3. Workers in detail (1.1.33)

### 3.1 Interception points (page and every adopted realm)
`install()` replaces `window.Worker` and `window.SharedWorker` with Proxies
(fp.js:3745-3896), wraps `URL.createObjectURL/revokeObjectURL` to remember every Blob
(`ALL_BLOBS`, shared by all realms the instance protects; fp.js:3727-3744), and, at
K/M, wraps `Worker.prototype.postMessage/terminate` for the queue (Kontrol only,
fp.js:3659-3684) and `ServiceWorkerContainer.register` (when `keepWorkersOut`,
fp.js:3909-3957).

The constructor (fp.js:3749-3895):
1. Address read once (TrustedScriptURL via its own toString), normalized against the
   document base so ` blob:`, `BLOB:`, `filesystem:` are recognized (fp.js:~3764-3772).
2. Options read once into a fresh object (`workerOptions`, fp.js:2440-2452) so a
   getter cannot say classic here and module to the engine.
3. **Inline blob/filesystem**: blob text taken from `ALL_BLOBS`, else read by sync
   XHR; new Blob = `preludeFor(url, module)` + original blob (fp.js:3813-3842). If the
   text cannot be read (connect-src without blob:), `blobLoader`: prelude that loads
   the address itself via importScripts / import() (fp.js:3477-3501).
4. **Inline data:**: prelude injected into the data URL (base64 or percent), always
   with its own random seed (fp.js:3843-3855).
5. **Dedicated worker from a file, K/M only** (`strict && name === 'Worker' &&
   !inline`, fp.js:3802-3812): `fromFile` (fp.js:3457-3475) checks http(s) and same
   origin as the document, then makes a blob holding the prelude which runs the real
   file with `importScripts(abs)` (classic) or a module blob `MODULE_TOP` that imports
   a prelude module then `await import(abs)`, holding messages until it has run
   (fp.js:2397-2420). Inside, `workerPatch` rewrites relative URLs against the file's
   address (importScripts, fetch, XHR.open, Request, WebSocket, EventSource) and hides
   the file from performance entries (fp.js:1864-1933); `location`/errors show the
   file's address.
6. **Shared worker from a file**: never wrapped (no branch for it). When
   `keepWorkersOut` (Maximum, or warnings / user block / cross-site frame at Kontrol)
   its `name` gets an invisible random suffix (`⁣` + random) so the engine must
   fetch the script again and the interceptor refuses it, instead of joining an
   instance started earlier at a lower level (fp.js:3775-3797).
7. **Balanced**: file dedicated, shared-from-file and service workers are started as
   asked, unprotected (interceptor only acts at lv>=3).

### 3.2 The prelude
`WP_HEAD + WCFG + WP_TAIL + seed + address` (fp.js:2376-2389, 2424-2433): the whole
source text of `workerPatch` (fp.js:1627-2367) plus `rng, farble, gpuFor, viewNoise,
cssLocal, glReads, farbleEdges, canvasTrack, glIdentity, widthNoise, jitter` as source
strings; ~58 KB of code [measured: byte count of those line ranges in 1.1.33] plus
WCFG JSON (cores, mem, langs, strict/maximum, GPUS, PICK, hidden extensions, GLX,
NET, MODULE_TOP, and at K/M the masked font list (up to 10.3 KB for 714 names, less
with `fontcheck.findable()`) and the 812-byte blank font). Prelude revokes its own blob
URL before the worker's code runs (audit H-B). Workers started inside a protected
worker get the same prelude (`meHead`/`preludeOf`, fp.js:2195-2365), including
file workers at K/M (fp.js:2294).

### 3.3 Kontrol vs Maximum vs Balanced (who stays out)
`keepWorkersOut` (fp.js:311-326, 381-390):
- Balanced/C: n/a (false).
- **Maximum: always true** (1.1.33). (1.1.32: computed as Kontrol.)
- Kontrol: true when the host is in `wkout.exact` (warning pages: lists bypassed,
  http allowed, Sosia lookalikes), `wkout.map[host] === true` (user blocked workers),
  the site is in `wkout.sites` (LAN allowed), or the frame is of another site than the
  top (cross-site frame).

Interceptor (shields.py:762-794): for `ResourceTypeServiceWorker/SharedWorker/Worker`
at lv>=3: `block` if `lv >= 4` or `worker_danger(first_host)` or (fp on and (not own
site or user blocked)); else counted `workers_open` and the site recorded in
`workers_open_sites`. Note the order: `sensitive_hands_off` (shields.py:743) and
`payment_owned(host)` (758) return earlier, so payment/sensitive services' workers are
never refused. The protected copy loads the site's file as a *script* (importScripts
/ import()), so it is not caught by this worker-type rule.

What happens per context at K and M:

| Context | Kontrol | Maximum (1.1.33) | Maximum (1.1.32) |
|---|---|---|---|
| inline blob/data/filesystem (dedicated or shared), nested | protected | protected | protected |
| dedicated from site file, CSP allows blob | protected copy (with hello handshake + message queue, `adopt` fp.js:3608-3658) | protected copy (no hello) | protected copy |
| dedicated from site file, CSP `worker-src` refuses blob (WhatsApp/Telegram) | protected copy refused -> `securitypolicyviolation` (enforced, worker directive) sets `blobRefused`; `adopt` swaps in `new Worker(file)` inside the same object, queued messages delivered; later workers of the document start from the file directly -> **unprotected, engine values** | file started as asked -> interceptor refuses it (error event like a fetch failure); report `protected_worker_refused` | ran unprotected |
| Trusted Types: server allows only its own policy names and page has a default policy (`asAsked`, fp.js:~3414-3417) | worker started as the page asked: inline -> **unprotected** (any level >= B); file -> unprotected at K | inline unprotected; file refused | - |
| shared worker from file | runs, **engine values** (full version 140.0.7339.264, real GPU name, no noise [doc fp-audit-1.1.32]) | refused (renamed + interceptor) | ran unprotected |
| service worker | runs, **engine values** | `register()` for own origin rejects with the engine's fetch-failure TypeError without asking (fp.js:3909-3957); registrations unregistered at script start (fp.js:4324-4350); script refused by interceptor; one already running still serves the page it started for [doc] | ran unprotected |
| cross-site frame's file workers | refused (keepWorkersOut + interceptor `not own`) | refused | refused |
| site fp switch off (`nofp`) | lv treated as C in JS; interceptor: not blocked, not counted | **still refused** (lv>=4 first) | allowed |

CSP report hygiene: the protection's own refusals (blob, its TT policy name,
require-trusted-types-for) are stopped from reaching page listeners
(`securitypolicyviolation` capture listener, fp.js:3692-3726); server `report-uri`
reports cannot be suppressed [doc in code].

### 3.4 What remains unprotected
- Balanced: every worker loaded from the site's files (dedicated, shared, service)
  sees the engine's values (real GPU name, no canvas noise, full version in
  userAgentData, real cores) [doc fp-audit-1.1.32 + test_balanced_workers_from_files_are_unchanged].
- Kontrol: shared and service workers from the site's files; dedicated file workers
  whenever the site's CSP refuses blob workers; workers under the Trusted Types
  carve-out. These are the site's own code only (third-party scripts can only make
  blob/data workers, which stay protected).
- All levels with the TT carve-out: inline workers start as asked (unprotected).
- Inside protected workers: no permissions rewrite, no GPC getter, no Firefox
  identity on Google sites [verified: none in workerPatch]. **[inference]** On
  Google's sites a worker's `navigator.userAgent` says Chrome while the page says
  Firefox; the worker's requests still carry the Firefox UA header (interceptor).
- Text in shared/service workers uses the engine's default font (a fingerprint of
  the engine, at every level) [doc fp-audit-1.1.32].
- Engine-level protections do reach every worker: `--lang`, Accept-Language header,
  UA/client-hint reductions done in the profile, TZ=UTC (if on), the fontconfig
  allowlist (global K/M), storage quota.

### 3.5 Worklets
- **AudioWorklet**: no prelude (`audioWorklet.addModule` not wrapped, grep finds
  no reference). The worklet code reads samples: 1.1.33 makes everything *connected
  into* an AudioWorkletNode input or into any AudioParam pass through a per-site gain
  (fp.js:2993-3076). Output of the worklet rendered offline is then noised again by
  getChannelData (row 12). Limits [doc SECURITY.md]: one scalar per input; a
  ConstantSourceNode can measure and divide it out; the processor's internal
  computations (e.g. Math in the worklet) are unprotected. `AudioWorkletGlobalScope`
  has no navigator, so hardware values do not leak there [inference].
- **PaintWorklet**: not covered (no reference in fp.js). **[inference]** Low risk:
  `PaintRenderingContext2D` has no read-back API and the painted result cannot be read
  by script without a canvas re-draw. Not tested.
- worker-guard-study.md (not adopted) notes AudioWorklet and PaintWorklet are
  pausable DevTools targets: a privileged channel could reach them; rejected for
  security.

---

## 4. Cost hotspots

### 4.1 Per document / frame (every navigation, every frame, every new empty frame)
- Parse + run fp.js (241 KB in 1.1.33) **plus** the inlined `fp_cfg` JSON. The cfg
  includes `psl` (the PSL as 4 characters per rule, sorted; [inference] about 9-10k
  rules -> roughly 40 KB; not measured here, the system PSL file is not in this
  container) and the `fonts` list. **[inference]** No V8 code cache is guaranteed for
  Qt profile scripts; each frame compiles the source.
- Per-document site setup: PSL lookups + `sha256` in JS: 0.24-0.41 ms cold (Node)
  [doc tests-and-performance.md "per-site values once per document"].
- Install: ~0.3 ms per frame, 4-5 ms top page; re-measured 1.1.20: ~2.5 ms per new
  frame, of which 1.6 ms is the engine building WebGL interfaces when touched
  [doc tests-and-performance.md ~1006-1015].
- K/M font masks: one `FontFace` per findable masked name per document; 714 masks
  cost ~20 ms per frame, hence `fontcheck.findable()` (50 of 714 on the test machine)
  [doc fontcheck.py:1-16, tests-and-performance ~1277].
- Frame guard: hooks on appendChild/insertBefore/... (~0.3 us per call, ~50 ns per
  engine getter look), MutationObserver only while the parser builds the page
  [doc tests-and-performance 184-266, 1006].
- 1.1.25 measurement (`tests/measure_fp125.py`): 30 frames inserted and loaded:
  Balanced ~352 ms, Strict ~1056 ms, Maximum ~1035 ms [doc]. Speedometer 3.1: Maximum
  11.2 vs 11.9 without fingerprint.js; renderer time per iteration 3,780 ms vs
  3,484 ms without it (8 %), half of it during frame loads [doc tests-and-performance 520-575].

### 4.2 Per worker start
- Prelude ~58 KB code + WCFG (up to ~12 KB more at K/M with fonts) compiled in every
  inline/protected worker; workerPatch fonts built lazily.
- Inline blob worker to first message: ~33 ms Balanced, ~41-44 ms Strict/Maximum
  (1.1.25); file worker at K/M: 17-21 ms vs 8-12 ms unprotected; 20 file workers at
  once: 204-227 ms vs 78-93 ms [doc tests-and-performance 87-140].
- Blob from another realm: synchronous XHR to read its text (fp.js:~3816-3825).
- worker-guard-study: "about 1.8 MB per protected worker (the prelude itself)" in
  memory [doc, measured with the DevTools prototype].

### 4.3 Per call
- `getImageData`: noise recomputed on every call (no cache); B: hash per sampled
  pixel (stride 4 bytes, larger above 400,000 bytes); K/M: neighbour comparisons
  (`farbleEdges`). 1000x1000 canvas with text: ~7.5-8.7 ms per call; solid rects at
  K/M 3.2 ms (no noise) [doc 1.1.25 table].
- `toDataURL`/`toBlob`/`convertToBlob`/(1.1.33) `new VideoFrame(canvas)`/
  `createImageBitmap(canvas)`/`transferToImageBitmap`: a full canvas copy each time
  (create canvas, drawImage, getImageData, noise, jitter, putImageData). 1000x1000:
  ~17 ms per toDataURL; 1280x720 VideoFrame: +7-10 ms per frame vs <1 ms off
  [doc CHANGELOG 1.1.33 / SECURITY.md EPL row]. Hotspot for video/WebCodecs apps.
- WebGL `readPixels` 256x256: ~0.3 ms extra at K/M (neighbour compare) [doc].
- `getParameter`: B: extra engine call only for 37445/37446; K/M: `glIdentity` table
  lookup; 10,000 calls ~1.1-1.3 ms [doc].
- `TextMetrics.width`: a few integer ops per read; 10,000 measureText+width ~8 ms [doc].
- Audio: `getChannelData` noise once per Float32Array (cached by `seenBuffers`);
  `AnalyserNode.get*` loop over the whole array on every call (for real-time
  visualizers: every animation frame) [inference from code].
- AudioWorklet (1.1.33): one extra GainNode per worklet input / AudioParam connection
  (audio-thread cost of a gain stage) [inference].
- `matchMedia` with "device-": two engine evaluations + regex rewrite; plugins and
  screen size cached per realm; Intl default check cached per kind (first call
  constructs two formatters).
- Request interceptor (Python, every request): `level_for` walk, `site_opt`, header
  loops for network hints (>=2), full version (>=3), Accept-Language (>=3).

### 4.4 Python side
- `apply_settings()` rebuilds the script for every profile: string replace on 241 KB
  + `json.dumps(fp_cfg)` + `workers_out()`; called on many UI actions (list in 1.1).
- `psl_codes()` cached on disk (20.5 ms -> 2.1 ms) [doc tests-and-performance 687].

---

## 5. Tests that cover fingerprinting (1.1.33)

How they run [verified conftest.py / harness.py]: `run_ike(script, settings=..., env=...)`
fixture starts the real browser from the repo (`IKE_TEST_APP` for an installed copy)
with an empty temp profile, `QT_QPA_PLATFORM=offscreen`, `QTWEBENGINE_CHROMIUM_FLAGS=--no-sandbox`,
`QTWEBENGINE_DISABLE_SANDBOX=1`, quiet settings (no downloads, a tiny filter list),
loads `tests/harness.py` via `IKE_TEST_HOOK`; the test script defines
`steps(ike, qapp, out)` as a generator yielding wait times; `out` is written as JSON.
Tests needing the AdBlock engine use `needs_engine` (skips if `vendor/adblock` is not
built). WebGL tests pass `GL_FLAGS = "--no-sandbox --enable-unsafe-swiftshader
--use-angle=swiftshader --ignore-gpu-blocklist"`. Local `http.server` threads serve
probe pages. Run: `python3 -m pytest tests/test_fp_coverage.py` (CI shards via
`tools/shard-tests.py`). Needs PyQt6 + PyQt6-WebEngine (not present in this container).

| File | Lines | What it covers |
|---|---|---|
| tests/test_fp_coverage.py (NEW 1.1.33) | 105 | absolute matrix: fp_audit probe in page, frames, blob/data/file/nested workers, shared (blob, file), service worker, per level; tests `test_every_protected_place_gives_the_pages_values`, `test_the_noise_is_there`, `test_a_lost_worker_protection_is_seen`. Best base for experiments. |
| tests/fp_audit.py | 207 | the audit probe + `measure`/`site` fixture; manual: `python3 -m pytest -s -q tests/fp_audit.py`, `FP_AUDIT_LEVELS=off,balanced`, `FP_AUDIT_OUT=/tmp/audit.json` |
| tests/test_fp_media_reads.py (NEW) | 174 | VideoEncoder chunks of canvas frames, ImageBitmap, OffscreenCanvas, worker OffscreenCanvas; AudioWorklet inputs and AudioParam; differ from Off, stable in a session, differ across sessions |
| tests/test_fingerprint.py | 231 | full probe (canvas, WebGL, audio, navigator, screen, CH, media devices, WebGPU, worker, frame, native-looking functions) with/without uBO scriptlets, Balanced and Maximum; `IKE_TEST_FP_OUT` dumps values |
| tests/test_fingerprint_125.py | 531 (changed in 1.1.33) | identity consistency in every place incl. headers; SW unregister; strict WebGL identity; edge-only canvas noise |
| tests/test_fingerprint_125_workers.py | 354 (changed) | file workers protected at K/M, unchanged at B, addresses, CSP against blob, fonts in every context, toString leaks; probes in tests/data/fingerprint-125/ (p.html..p5.html, w*.js, csp*.html, sbx*.html...) |
| tests/test_fingerprint_gpu.py | 284 | GPU name in 23 places; same maker |
| tests/test_site_workers.py | 656 (rewritten) | Kontrol runs own workers, Maximum refuses whatever the site says, repair/explain, queue semantics, report-only CSP, module first, cross-site frame, quiet line, no-green |
| tests/test_worker_addresses.py | 148 | ` blob:`/`BLOB:`/data variants, foreign blobs |
| tests/test_worker_conformance.py | 90 (changed) | queue vs Chrome 140 recording (tests/compat/webtech) |
| tests/test_trusted_types_workers.py | 464 (changed) | Cloudflare TT carve-out cases |
| tests/test_canvas_exports.py | 159 | export = site picture |
| tests/test_cover_your_tracks.py | changed | "randomized" across two sites; plugin order 1/120 chance accepted |
| tests/test_engine_privacy_129.py | 212 | q-values, `--lang`, ConversionMeasurement/Topics off, QUIC, partitioning, window.chrome/permissions/network |
| tests/test_client_hints.py, test_accept_language.py, test_engine_switches.py, test_passkeys.py, test_google_firefox.py, test_script_limits.py, test_runtime_paths.py, test_strict_gate.py | | headers, switches, passkeys, Firefox identity, where scripts run, fast paths, strict gate |
| tests/test_width_noise.py | | runs `widthNoise` source in **Node** (no Qt needed): quick harness pattern for pure functions (farble, viewNoise, jitter, gpuFor are also self-contained) |
| tests/measure_fp125.py | 196 | cost benchmark: `python3 tests/measure_fp125.py LISTS_DIR BEFORE_DIR AFTER_DIR [STARTS] [LEVELS...]`; also measure_perf.py, measure_dom.py |

---

## 6. Engine switches and env (unchanged 1.1.32 -> 1.1.33)

Built in `_chromium_flags(config)` (app.py:1709-1792), called at app.py:2004 before
QApplication; result written back to `QTWEBENGINE_CHROMIUM_FLAGS`. Starting from the
inherited variable:
- dropped (unless `IKE_ALLOW_UNSAFE_ENGINE=1`): sandbox/site-isolation/web-security/
  cert/remote-debugging switches and features (app.py:1583-1606, `_engine_safety`
  1662-1695); forced dark mode stripped (1485-1511).
- `--widevine-path=<lib>` if found (1734-1738).
- `--enable-smooth-scrolling` (setting) (1739-1742).
- `--lang=<engine_language first tag>` (1753-1756).
- `--no-sandbox` only as root with the unsafe opt-in (1757-1762).
- `--site-per-process` (1763-1768).
- `--enable-quic` (1769-1776).
- `--enable-features=LocalNetworkAccessChecks:LocalNetworkAccessChecksWarn/false,
  LocalNetworkAccessForNavigations,LocalNetworkAccessChecksWebRTC,StaticStorageQuota,
  ReduceUserAgentDataLinuxPlatformVersion,PartitionConnectionsByNetworkIsolationKey`
  (1609-1620, 1777-1786), plus video features when `video_hw` = on.
- `--disable-features=ConversionMeasurement,BrowsingTopics` (1627, 1787-1789)
  (+ AcceleratedVideoDecodeLinux when video off).
- `--disable-blink-features=AttributionReporting,TopicsAPI` (1628, 1790).
- No GPU flags forced (owner rule) [verified].
Env: `FONTCONFIG_FILE` (global K/M, fontallow.apply at app.py:2008), `TZ=UTC`
(opt-in, app.py:2066). launcher/ike-browser.c only sets the lib dir and execs python3;
PKGBUILD and ike_boot.py set no engine flags [verified by grep].

From docs/review/engine-privacy-study.md (section 8 / 9 "approved changes"), confirmed in code:
- ConversionMeasurement + BrowsingTopics off, blink AttributionReporting + TopicsAPI off: **adopted** (app.py:1627-1628).
- `--lang` at every level: **adopted** (app.py:1753-1756).
- Accept-Language with Chrome q-values: **adopted** (`chrome_accept_language`, config.py:814-831; applied at Balanced and below via `_engine_language`).
- `--enable-quic` ("to measure"): **adopted** (app.py:1769-1776, 1.1.30).
- PartitionConnectionsByNetworkIsolationKey: adopted (1.1.30).
- `window.chrome` emulation: study said "not recommended", but **adopted** in JS at B+ (chromeObject, 1.1.30); permission states and network quality (rtt) simulated in JS (adopted).
- Removing FLEDGE/AdInterestGroup/SharedStorage (study section 3, "69 facts, 0 broken"): **not adopted** (no such switches in app.py) [verified].
- "Common English language" setting (`common_english`): en-US at every level (config.py:405, 806-808).
