# Experimental findings (Arch container, qt6-webengine 6.140.0-2 / Chromium 140.0.7339.264, Qt 6.12.1, PyQt6-WebEngine 6.140.1, mesa 26.3.1 llvmpipe, --ignore-gpu-blocklist, Xvfb 1920x1080, user tester, sandbox: renderer Seccomp:2 NoNewPrivs:1 own pid ns)
Probe: npl/probe (collect.js, probe.html, run.py bare, ike_run.py installed I.K.E. 1.1.33 pkg)
## Bare Qt baseline: all contexts identical (doc, xframe, dw file, nested, blob, data, module, shared, service). AudioWorklet: no navigator; tz visible. langs 'en' with LANG=en_US (locale 'en').
## I.K.E. 1.1.33 levels (2 loads each)
- off/compat: no noise anywhere; shared/service langs 'en-US' vs doc 'en-US,en' (all levels). compat: gpc true doc only.
- balanced: doc/xframe/blob noisy & spoofed GPU (Intel Xe); dw file, nested, module, shared, service = REAL (llvmpipe, unnoised). data worker: noisy but different seed from doc.
- strict(Kontrol): doc/xframe/dwfile/nested/blob coherent; data & module workers noisy with seed differing per load AND from doc (c2d/pix change between loads in same session); shared/service REAL incl he full version 140.0.7339.264 vs doc 140.0.0.0, fonts 13 vs 4, real GPU string.
- maximum: like Kontrol; shared/service refused (ERR).
- gpc: true in doc, absent (undefined) in ALL workers at every level >= compat -> inconsistency.
## Native levers (bare Qt)
- X1 setHttpAcceptLanguage(it-IT,it,en-US,en): doc/xframe/dedicated(all kinds) navigator.languages follow; shared/service = application locale only ('en'); Intl locale stays 'en'.
- X1b + --lang=it-IT: shared/service = ['it-IT'] (single entry), Intl locale it-IT everywhere. => shared/service languages can only be ONE language natively.
- X2 setHttpUserAgent + QWebEngineClientHints (fullVersion, fullVersionList, platformVersion, model): doc/xframe/ALL dedicated workers incl file/module/nested follow (UA + userAgentData); shared/service: UA string follows, userAgentData/high-entropy = engine defaults (real full version, kernel). Setting fullVersionList reorders brands.
- X5 TZ env: all contexts incl AudioWorklet. FONTCONFIG_FILE: all contexts incl shared/service (process wide).
- X6 ReadingFromCanvasEnabled=false: 2D getImageData SecurityError in doc/frames/dedicated; WebGL readPixels unaffected; shared/service unaffected. Blocking, not protecting.
## Fonts with extra fonts installed (Roboto, Inter, Fira, Ubuntu, Cantarell)
- off: all 17 visible everywhere.
- Kontrol global: doc/frames/dedicated = 4 (Arial,Helvetica,TNR,Courier New via JS masks); shared/service = 13 (fontconfig allowlist: DejaVu, Noto, Liberation, Cantarell + aliases). Roboto/Inter/Fira/Ubuntu hidden in ALL contexts natively. Incoherence doc vs shared/service.
## Speedometer 3.1 (local copy, release/3.1), 5 alternated rounds, 4 vCPU, llvmpipe
bare 13.46±0.68 (median 13.6); off 13.72±0.42; balanced 13.40±0.52; Kontrol 13.38±0.63; maximum 13.46±0.74 -> all within noise.
## Native flags (bare Qt), y-series
- ReduceHardwareConcurrency (blink or base feature): hc=8 in doc, frames, all dedicated, shared, service. VERIFIED.
- taskset -c 0,1: hc=2 everywhere (sched_getaffinity) -> affinity works but limits real CPUs: rejected.
- ReduceScreenSize: screen 1280x800 = viewport, avail same, device-width MQ = viewport (1280 matches, 1920 not), screenX/Y 0. VERIFIED.
- StaticStorageQuota: quota 10 GiB (usage+10GiB: service shows 10737424939). ReduceUserAgentDataLinuxPlatformVersion: platformVersion '' everywhere. VERIFIED (already in I.K.E.).
- --disable-accelerated-2d-canvas: canvas hash changes (GPU vs CPU raster) -> canvas fp depends on raster path; disabling accel forbidden.
- CanvasNoise/CanvasInterventions: NO effect (as source predicted). 
- Mesa force_gl_renderer/force_gl_vendor env: WebGL UNMASKED renderer becomes "ANGLE (NPLVendor, NPL Generic Renderer...)" in all contexts. Works on Mesa only; feeds GPU blocklist/workarounds -> rejected.
- performance.memory.jsHeapSizeLimit = 3.76e9 in window (memory signal; workers null).
- local() FontFace in all contexts finds Roboto, Ubuntu, DejaVu Sans, Liberation Sans (bare).
## Shared worker hub (engine behaviour) VERIFIED
- blob: SharedWorker created by doc A; doc B (iframe or separate tab, same profile) new SharedWorker(sameBlobURL, sameName) -> SAME instance (id equal, n increments).
- after creator document/tab closed (blob revoked): join still connects to the live instance.
- when no client left: join -> error event; create again -> new instance.
## Third batch (z)
- --user-agent switch: high-entropy UA-CH blanked (empty platformVersion/arch/bitness/model/fullVersion) in doc; all empty in shared/service -> artificial, rejected.
- --disable-features=FontSrcLocalMatching: local() finds MORE fonts (falls back to family matching): Roboto, Inter, Fira Sans, Ubuntu, Cantarell, DejaVu, Liberation, Noto -> worse, rejected.
- Language: profile Accept-Language 'en-US' + --lang=en-US + interceptor header 'en-US,en;q=0.9': navigator.languages ['en-US'] in ALL contexts incl shared/service; header en-US,en;q=0.9 on every request incl worker/sharedworker/serviceworker/audioworklet/paintworklet script fetches. VERIFIED.
- QWebEngineClientHints fullVersion/fullVersionList: docs+dedicated get 140.0.0.0 but brand order changes (Chromium first); shared/service keep engine 140.0.7339.264 and native order -> inconsistency; reducing full version cannot reach shared/service.
- Bare Qt without setHttpAcceptLanguage sends no Accept-Language header.
## Hub prototype (hubproto.js: BroadcastChannel secret + Web Locks + facade MessageChannel)
- 4 tabs constructing simultaneously -> one protected instance (same id). Creator closed -> join OK. All closed -> fresh instance. VERIFIED (bare Qt, sandbox on).
- Costs: first construction waits <=60 ms (ask) + 120 ms connect probe; detectability: transient lock in navigator.locks.query(), facade not a native SharedWorker (EPL Proxy would fix), worker location blob: (EPL prelude emulates), script fetched with Sec-Fetch-Dest script.
