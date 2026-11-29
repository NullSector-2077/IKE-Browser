# Native fingerprinting levers in Qt WebEngine (Arch `qt6-webengine` 6.140.0) — source research

Date: 2026-11-28. Research only; no repository was changed.

Legend: **[SRC]** = verified by reading source at the revision below (logic traced end to end).
**[TEST]** = source suggests it works but it must be runtime-tested in the Arch container.
**[DEAD]** = source shows it cannot work in Qt WebEngine with the allowed levers.

## 0. Exact baseline (corrects the brief)

- Arch package `extra/qt6-webengine` is **6.140.0-2** (built 2026-11-23); `python-pyqt6-webengine` **6.140.1-1**.
  Qt WebEngine adopted a new version scheme ("6.140" = Chromium 140 line). The PKGBUILD builds
  `git+https://code.qt.io/qt/qtwebengine#tag=v6.140.0` with its pinned submodule, system ICU, system re2, system ffmpeg,
  proprietary codecs, pipewire.
- `qtwebengine` tag `v6.140.0`, file `CHROMIUM_VERSION`:
  `Based on Chromium version: 140.0.7339.264` / `Patched with security patches up to Chromium version: 157.0.8103.50`.
- The tag pins `src/3rdparty` = qtwebengine-chromium commit `e2b413ea3e2dc3c533335e12297abfda95b26cfa`.
  I read the head of branch `140-based` (`853695aaa7d1d588733b64f24ff7510c67200261`, 2026-11-26, a later CVE backport);
  differences vs the pin are security backports only. Paths below are relative to `chromium/` in that repo.
  For the key files I diffed against upstream tag `140.0.7339.264` (gitiles): `canvas_interventions_helper.cc`,
  `user_agent_utils.cc`, `quota_manager_impl.cc`, `zygote_linux.cc`, `time_zone_monitor.cc` are byte-identical;
  `offscreen_canvas.h`, `web_shared_worker_impl.cc`, `web_embedded_worker_impl.cc`, `html_canvas_element.cc`,
  `runtime_features.cc`, `runtime_enabled_features.json5` differ only by backported hunks unrelated to the logic cited.
- Qt side: `qtwebengine` tag `v6.140.0`, paths under `src/core/`.

## 1. How the allowed levers actually reach the engine

### 1.1 Command line (Qt) [SRC]
`src/core/web_engine_context.cpp` `WebEngineContext::initCommandLine()`:
- If `QTWEBENGINE_CHROMIUM_FLAGS` is set, argv is replaced by `argv[0]` + the env value (and `--webEngineArgs`
  in argv is ignored with a warning). Otherwise only arguments **after** `--webEngineArgs` in
  `QCoreApplication::arguments()` are passed to Chromium. Read once, at WebEngineContext creation → **restart needed**.
- `initializeFeatureList()`: Qt's own lists are merged with user `--enable-features/--disable-features`;
  `base::FeatureList::InitInstance(enable, disable)`. Qt's built-in disables (lines ~705-740):
  `EyeDropper`, `BackgroundFetch`, `InstalledApp`, **`WebGPUService`**, `WebOTP`, `WebPayments`, `WebUsb`,
  `SanitizeOriginalUrlDuringNavigation`; blink: `--disable-blink-features=EyeDropperAPI`, `WebOTP`,
  `DocumentPictureInPictureAPI`; always `--disable-speech-api`, `--in-process-gpu`; enables
  `NetworkServiceInProcess`, `TracingServiceInProcess`. Enabling a Qt-disabled feature prints
  "An unsupported feature has been enabled from command line".
- `QTWEBENGINE_DISABLE_SANDBOX` → `--no-sandbox` (forbidden). `QTWEBENGINE_REMOTE_DEBUGGING` or
  `--remote-debugging-port` → Qt also auto-adds `--remote-allow-origins=*` (forbidden).

### 1.2 Propagation to renderers [SRC]
- Base features are copied to every child process (standard ChildProcessLauncher feature-switch copying).
- `content/browser/renderer_host/render_process_host_impl.cc` `PropagateBrowserCommandLineToRenderer`:
  `CopyFeatureSwitch(... kEnableBlinkFeatures)` / `kDisableBlinkFeatures` (collects **all** occurrences in argv via
  `FeaturesFromSwitch`, `content/common/content_switches_internal.cc:126`, so Qt's extra
  `--disable-blink-features=` appends do not clobber the user's). Also forwarded: `kEnableLowEndDeviceMode`,
  `kEnableUnsafeWebGPU`, `kForceDeviceScaleFactor`, `kWebglAntialiasingMode`, `kAudioBufferSize`, `kNoSandbox`, ...
- In the renderer, `content/child/runtime_features.cc` `SetRuntimeFeaturesDefaultsAndUpdateFromArgs()`:
  base features → `WebRuntimeFeatures::UpdateStatusFromBaseFeatures()`, then `--enable-blink-features`,
  then `--disable-blink-features` (last wins).
- `runtime_enabled_features.json5` header: every RuntimeEnabledFeature **without** `base_feature: "none"` gets an
  auto-generated `base::Feature` with the same name (`blink::features::k<Name>`), default enabled only if
  `status: "stable"`; when overridden on the command line it drives the Blink flag ("enabled_or_overridden").
  So for such features **both** `--enable-features=<Name>` and `--enable-blink-features=<Name>` work.
- Misspelled names are **silently ignored** in release builds (`runtime_enabled_features.cc.tmpl`:
  `DLOG(ERROR) << "RuntimeEnabledFeature not recognized"`; unknown base features are ignored too).
  → every string below must be runtime-tested.
- RuntimeEnabledFeatures are **process-global statics** in the renderer: they apply to the main thread and to
  every dedicated/shared/service worker and worklet thread in that process.

### 1.3 Process layout relevant to env/OS levers [SRC]
- GPU runs **in the browser process** (`--in-process-gpu` appended by Qt). The browser process = the PyQt6 app.
- Font matching for renderers runs **in the browser process** (font_service, §2.7).
- Device service (TimeZoneMonitor) runs in the browser process.
- Renderers are forked from the zygote; values computed in `PreSandboxInit()` in the zygote are inherited (§2.1).

## 2. Hardware / locale surfaces — where Blink reads them and what can change them

### 2.1 navigator.hardwareConcurrency (window + all workers)
- `third_party/blink/renderer/core/frame/navigator_concurrent_hardware.cc` (identical upstream):
  ```cpp
  constexpr unsigned kReducedHardwareConcurrencyValue = 8u;
  if (RuntimeEnabledFeatures::ReduceHardwareConcurrencyEnabled()) return kReducedHardwareConcurrencyValue;
  return static_cast<unsigned>(base::SysInfo::NumberOfProcessors());
  ```
  `WorkerNavigator` mixes in `NavigatorConcurrentHardware` → same code in dedicated/shared/service workers.
- Feature: `runtime_enabled_features.json5` `name: "ReduceHardwareConcurrency", settable_from_internals: true`
  (no status → off; auto base::Feature `ReduceHardwareConcurrency`, disabled by default).
  Chrome turns it on only via `WebPreferences::api_based_fingerprinting_interventions_enabled`
  (`web_view_impl.cc:1943`: sets ReduceHardwareConcurrency + ReduceScreenSize), which only `chrome/` sets;
  Qt never sets it (grep: only mojom/traits references).
  **Lever:** `--enable-blink-features=ReduceHardwareConcurrency` (or `--enable-features=ReduceHardwareConcurrency`).
  Global, startup only, fixed value 8 (not configurable). [SRC] for logic, [TEST] for spelling/effect in workers.
- Real value: `base/system/sys_info_posix.cc:149-202`: `sysconf(_SC_NPROCESSORS_CONF)` then, on Linux,
  `sched_getaffinity(0, ...)` → `CPU_COUNT_S`; cached in a function-local static. `content/app/content_main_runner_impl.cc`
  `PreSandboxInit()` calls `base::SysInfo::NumberOfProcessors()` and runs in the zygote
  (`if (!IsUnsandboxedSandboxType(...) || process_type == switches::kZygoteProcess) PreSandboxInit();`) →
  computed **before the fork**, inherited by all renderers.
  **OS lever:** CPU affinity of the app at launch (`taskset -c 0-3 ike`) changes the reported value — but also
  limits real CPUs and thread-pool sizes (`content/common/thread_pool_util.cc:16`). Not recommended; the
  Blink flag is free. [SRC]

### 2.2 navigator.deviceMemory (window + workers)
- `navigator_device_memory.cc` → `ApproximatedDeviceMemory::GetApproximatedDeviceMemory()`;
  `third_party/blink/common/device_memory/approximated_device_memory.cc`: `AmountOfPhysicalMemoryMB()` rounded to the
  nearest power of two, **capped at 8**. Physical memory = `sysconf(_SC_PHYS_PAGES)*page size`
  (`base/system/sys_info_linux.cc`), not cgroup-aware, pre-warmed in the zygote.
- No Chromium "ReduceDeviceMemory" feature exists in 140 (grep). Only `--enable-low-end-device-mode`
  (`base/system/sys_info.cc:37`: forces 512 MB → deviceMemory 0.5) — **forbidden**: it changes memory/perf
  policies everywhere. Machines with ≥ ~6 GB already report 8. No safe lever. [SRC]

### 2.3 screen.* / screenX/Y / device-width media queries (window only)
- Source of truth: Qt `src/core/desktop_screen_qt.cpp` builds `display::Display` from `QScreen::geometry()`,
  `availableGeometry()`, `depth()`, `devicePixelRatio()`.
- Feature `ReduceScreenSize` (json5: "screen sizes ... limited to the size of the viewport unless Window
  Management permission has been granted", `settable_from_internals`, auto base::Feature, off).
  `core/frame/screen.cc`: width/height/availWidth/availHeight → `innerWidth/innerHeight`, availLeft/Top → 0,
  colorDepth/pixelDepth → 24, isExtended → false; `local_dom_window.cc:1712/1734`: screenX/screenY → 0;
  `core/css/media_values.cc:170`: `device-width/height` media queries → viewport size.
  **Lever:** `--enable-blink-features=ReduceScreenSize`. Global, startup. Screen is not exposed to workers.
  Note: it trades screen entropy for window-size entropy (already exposed via innerWidth). [SRC] / [TEST]

### 2.4 WebGL UNMASKED_VENDOR/RENDERER (window + OffscreenCanvas in workers)
- `modules/webgl/webgl_rendering_context_base.cc:4108-4137`: returns `ContextGL()->GetString(GL_RENDERER/GL_VENDOR)`
  whenever `WEBGL_debug_renderer_info` is enabled; `webgl_debug_renderer_info.cc`: `Supported()` → `return true;`.
  GPU side `gpu/command_buffer/service/gles2_cmd_decoder_passthrough_doers.cc:1983` `DoGetString`: default →
  `api()->glGetStringFn(name)` (ANGLE string, e.g. `ANGLE (Intel, Mesa Intel(R) HD Graphics 4000 (IVB GT2), OpenGL ...)`).
  **No Chromium switch/feature masks or sanitizes it** (grep for mask/sanitize in gpu/ and webgl/: nothing).
  `--gpu-testing-vendor-id/--gpu-testing-device-id` only affect GPUInfo collection for blocklist decisions,
  not GL strings → forbidden (wrong workarounds). `--use-gl/--use-angle` change the backend (forbidden: the engine
  must choose the GPU path).
- **Possible OS lever (Mesa only) [TEST, fragile]:** Mesa driconf string options `force_gl_vendor` and
  `force_gl_renderer` (Mesa main `src/util/driconf.h:268-272`, declared for all Gallium drivers in
  `src/gallium/auxiliary/pipe-loader/driinfo_gallium.h:43-44` — crocus (Ivy Bridge), iris, radeonsi, r600, nouveau,
  zink, llvmpipe) can be overridden by **environment variables of the same name**
  (`src/util/xmlconfig.c:431`: `os_get_option(name)` → "default value of option %s overridden by environment"),
  and Mesa returns them from `glGetString` (`src/mesa/main/getstring.c:131-136`). Because the GPU thread is
  in-process, env vars of the app process would apply. Caveats: Mesa only (not NVIDIA proprietary), ANGLE still
  adds its own prefix/vendor, the same strings feed Chromium's driver-bug-workaround matching (risk on old GPUs),
  and Qt's own UI GL context in the same process sees them too. Version on Arch must be checked. Not recommended
  without a careful test on several GPUs.
- Other WebGL parameters (MAX_* limits, extensions, shader precision, readPixels output) have no lever.
- `WebGLEnabled=false` / `--disable-webgl` do **not** disable WebGL on OffscreenCanvas — see §3.2.

### 2.5 WebGPU
- `gpu/config/gpu_finch_features.cc:226-233`: `WebGPUService` is **disabled by default on Linux** upstream, and Qt also
  pushes it into its disable list. `modules/webgpu/gpu.cc:432` only logs "WebGPU is experimental on this platform";
  `navigator.gpu` stays exposed (`navigator_gpu.idl`/`worker_navigator_gpu.idl`, SecureContext) and
  `requestAdapter()` should resolve to `null`. GPUAdapterInfo is therefore unreachable. Keep it that way:
  never pass `--enable-unsafe-webgpu`, `--enable-features=WebGPUService,Vulkan`. [SRC] / [TEST: requestAdapter()===null]

### 2.6 Web Audio (AudioContext, OfflineAudioContext, AudioWorklet)
- Sample rate comes from the PulseAudio/PipeWire server (`media/audio/pulse/audio_manager_pulse.cc`), not per-process
  configurable. `--audio-buffer-size=<n>` (`media/audio/audio_manager_base.cc:654`, a debugging switch, forwarded to
  renderers) changes output buffer size → may change `baseLatency`/`outputLatency` [TEST, low value].
- DSP output depends on CPU SIMD paths; no switch. AudioWorklet runs on the renderer audio thread: unreachable by
  injected JS and by any native lever. `WebAudioBypassOutputBuffering` (stable on Linux) is a latency feature, not a
  privacy one. **No native normalisation lever for audio.**

### 2.7 Fonts (enumeration, fallback, local(), rendering)
- Renderer: `content/renderer/renderer_blink_platform_impl.cc:197-207` sets
  `SkFontConfigInterface::SetGlobal(sk_make_sp<font_service::FontLoader>(...))` → all matching/fallback goes over mojo
  to `font_service`. Browser: `content/browser/render_process_host_impl_receiver_bindings.cc:358-360` →
  `content/browser/font_service.cc` runs `font_service::FontServiceApp` **in the browser process** (thread pool),
  which uses `SkFontConfigInterface::GetSingletonDirectInterface()` (fontconfig).
  → `FONTCONFIG_FILE` (and other fontconfig env) of the **app process at launch** controls the fonts every renderer,
  every worker (OffscreenCanvas text) and `local()` matching can see. It also changes Qt's own UI fonts (same
  process, same FcConfig, initialised by Qt first) → must be set before `QApplication`. [SRC] / [TEST]
- Rendering params: Qt `web_contents_adapter.cpp:558-564` copies `gfx::GetFontRenderParams()` (fontconfig) into
  `RendererPreferences` (antialias, hinting, subpixel); Blink applies them via process-global
  `WebFontRenderStyle::Set*` (`web_view_impl.cc:3457+`) → also controlled by the fontconfig file. [SRC]
- `FontSrcLocalMatching` (`content/common/features.cc:303`, enabled by default; Blink flag `base_feature: "none"`)
  only changes how `local()` is resolved; it does not stop font probing. Neutral, not recommended.
- `queryLocalFonts()`: Blink `FontAccess` is stable; Qt gates it with `QWebEnginePermission::PermissionType::LocalFontsAccess`
  (deny it in the app; disabling the Blink feature would make IKE look different from Chrome).
- Generic font families: Qt defaults come from `QFont::defaultFamily()` per style hint (`web_engine_settings.cpp`),
  i.e. not Chrome's. Set them with `QWebEngineSettings::setFontFamily`. Dedicated workers copy the page's
  generic families (`worker_settings.cc`), but **shared and service workers get empty `GenericFontFamilySettings()`**
  (`web_shared_worker_impl.cc:241-246`, `web_embedded_worker_impl.cc:196-201`) → worker/page mismatch possible [TEST].

### 2.8 Timezone (window + workers)
- Browser → zygote: `content/common/zygote/zygote_communication_linux.cc:117` writes the **browser's**
  `icu::TimeZone::createDefault()` ID into every fork request; `content/zygote/zygote_linux.cc:566-570` calls
  `icu::TimeZone::adoptDefault(...)` in the child.
- Browser → renderer at runtime: `services/device/time_zone_monitor/time_zone_monitor.cc` `AddClient()` immediately sends
  the browser's zone; renderer `core/timezone/timezone_controller.cc` `SetIcuTimeZoneAndNotifyV8()` adopts it and
  notifies all isolates **including worker threads** (`WorkerThread::CallOnAllWorkerThreads`).
- `time_zone_monitor_linux.cc:192`: if `TZ` is set, the monitor does not watch `/etc/localtime`.
  **Lever:** `TZ=<IANA zone>` in the app environment **before any ICU use** (i.e. before importing/initialising
  QtWebEngine; safest in the launcher). Process-wide, all profiles, restart needed; Qt's UI clock follows it too.
  [SRC] / [TEST: `Intl.DateTimeFormat().resolvedOptions().timeZone` and `new Date().getTimezoneOffset()` in
  window, dedicated, shared, service worker].

### 2.9 Language: navigator.language(s), Intl locale, Accept-Language
- Documents: Qt `web_contents_adapter.cpp:541` and `profile_adapter.cpp:706` set
  `RendererPreferences.accept_languages` from `QWebEngineProfile::httpAcceptLanguage()` (qualities stripped) and the
  network context's Accept-Language (all requests of the profile, workers included).
- Dedicated workers: `DedicatedOrSharedWorkerGlobalScopeContextImpl::GetAcceptLanguages()` returns
  `renderer_preferences_.accept_languages`, created from the parent frame's prefs (`render_frame_impl.cc`).
- **Shared and service workers:** prefs come from `ContentBrowserClient::UpdateRendererPreferencesForWorker()`
  (`shared_worker_host.cc:377`, `embedded_worker_instance.cc:399`), whose base implementation is empty
  (`content_browser_client.cc:554`) and **Qt does not override it** → `accept_languages == ""` →
  `navigator_language.cc` `ParseAndSanitize()` falls back to `DefaultLanguage()` = `PlatformLanguage()` =
  renderer `--lang` (`render_thread_impl.cc:733`). Qt sets the renderer's `--lang` from
  `ContentBrowserClientQt::GetApplicationLocale()` = `--lang` switch or `QLocale().bcp47Name()`
  (`web_engine_library_info.cpp:475`), and the zygote's ICU default locale (Intl default) from the same value
  (`content_main_delegate_qt.cpp:132` `SetICUDefaultLocale(getApplicationLocale())`, zygote gets `--lang` in
  `content_browser_client_qt.cpp:367`).
  **Lever:** pass `--lang=<first language of httpAcceptLanguage>` (or set QLocale/LANG accordingly) so window,
  dedicated, shared and service workers and `Intl` agree. Use a single-language `setHttpAcceptLanguage` value.
  [SRC] / [TEST]
- `ReduceAcceptLanguage` (`services/network/public/cpp/features.cc:206`, disabled by default; Blink flag mapped in
  `runtime_features.cc`): the JS side (`navigator_language.cc`) keeps only the first language in every context, but
  Qt returns `nullptr` from `ProfileQt::GetReduceAcceptLanguageControllerDelegate()` (`profile_qt.cpp:199`), so the
  header negotiation side does not run → header/JS mismatch. Prefer a single-language Accept-Language instead.

### 2.10 User agent and UA Client Hints
- Documents: `navigator.userAgent` and `navigator.userAgentData` come from `RendererPreferences.user_agent_override`
  set by Qt (`web_contents_adapter.cpp:539-540`; updated live by `ProfileAdapter::setHttpUserAgent` and
  `setClientHint` → `SyncRendererPrefs`).
- Dedicated workers inherit the document's values: `dedicated_worker.cc:598`
  (`execution_context->UserAgent(), execution_context->GetUserAgentMetadata()`). [SRC]
- Shared workers (`shared_worker_host.cc:454-456`) and service workers (`service_worker_version.cc:2436-2438`) get
  `GetUserAgentBasedOnPolicy(browser_context)` → Qt returns the **profile's httpUserAgent** (good), but
  `GetUserAgentMetadata()` → Qt returns a **static `embedder_support::GetUserAgentMetadata()`**
  (`content_browser_client_qt.cpp:1072-1076`, comment "Implemented only for safe-keeping"). So
  `QWebEngineClientHints` setters (Qt 6.8+, `profile_adapter.cpp:765+`) **do not reach shared/service workers'**
  `navigator.userAgentData`; their brands also come from a different generator than `ProfileQt::initUserAgentMetadata()`.
  [SRC] / [TEST: compare `getHighEntropyValues([...])` in window vs SW/SharedWorker].
- Kernel version leak: `components/embedder_support/user_agent_utils.cc:617-641` `GetPlatformVersion()` returns
  `major.minor.bugfix` of the kernel on Linux unless `blink::features::kReduceUserAgentDataLinuxPlatformVersion`
  is enabled (json5 `ReduceUserAgentDataLinuxPlatformVersion`, `status: {"Linux": "experimental"}`, auto base::Feature).
  Both metadata paths (profile and static) call this function.
  **Lever:** `--enable-features=ReduceUserAgentDataLinuxPlatformVersion` → `platformVersion` "" everywhere.
  Trade-off: stock Chrome on Linux reports the kernel version. [SRC] / [TEST]
- `--user-agent=<ua>`: Qt ignores it for the UA string, but `embedder_support::GetUserAgentMetadata()`
  (`user_agent_utils.cc:684-692`) then returns **low-entropy-only** metadata (or blank with
  `--enable-features=UACHOverrideBlank`) — for both the profile defaults and the static worker metadata. Side
  effects unclear; [TEST] only, not recommended.
- Network: Sec-CH-UA headers are computed browser-side via `ClientHints::GetUserAgentMetadata()` (profile metadata,
  `client_hints.cpp:161`) for all request types. `QWebEngineClientHints::setAllClientHintsEnabled(false)` stops
  persisting/adding hints requested via Accept-CH (`client_hints.cpp`), JS API unaffected.

### 2.11 navigator.storage.estimate() quota (window + workers)
- `storage/browser/quota/quota_manager_impl.cc:1230-1273` + `CalculateReportedQuota()` (`:138-153`): with
  `storage::features::kStaticStorageQuota` (`"StaticStorageQuota"`, `quota_features.cc:40`, **disabled by default**)
  the reported quota is `usage + 10 GiB` (disks ≥ 10 GiB) instead of a disk-size-derived value. Path used by
  `content/browser/quota/quota_manager_host.cc:28` (StorageManager for frames and workers).
  **Lever:** `--enable-features=StaticStorageQuota`. Global, startup. [SRC] / [TEST]

## 3. Chromium's own fingerprinting protections in 140 and Qt

| Feature (exact string) | Kind / default | Depends on | Workers | Verdict in Qt |
|---|---|---|---|---|
| `CanvasNoise` (`fingerprinting_protection_interventions::features::kCanvasNoise`, param `enable_in_regular_mode`) + Blink `CanvasInterventions` | base::Feature, off; Blink flag `base_feature:"none"`, `browser_process_read_write_access` | incognito state; **browser-side per-navigation override** by `InterventionsWebContentsHelper` (chrome tab helper) | yes (uses `top_level_frame_security_origin`) | **[DEAD]** |
| `EnableFingerprintingProtectionFilter`, `...InIncognito` | base::Feature, off | chrome throttles + component-updater ruleset | n/a | **[DEAD]** |
| `ReduceHardwareConcurrency` | Blink RuntimeEnabledFeature + auto base::Feature, off | nothing (chrome sets via WebPreferences) | yes | **usable** |
| `ReduceScreenSize` | same, off | Window-Management permission cache | window only | **usable** |
| `ReduceUserAgentDataLinuxPlatformVersion` | Blink flag + base::Feature, off (Linux experimental) | read browser-side in embedder_support | yes (both metadata paths) | **usable** |
| `ReduceAcceptLanguage` | network base::Feature, off; Blink flag mapped | header part needs `ReduceAcceptLanguageControllerDelegate` (Qt: nullptr) | JS part yes | partial, not advised |
| `ReduceUserAgentMinorVersion`, `ReduceUserAgentPlatformOsCpu` | Blink, stable | — | — | irrelevant: Qt builds its own reduced UA (`Chrome/140.0.0.0`) and IKE sets the UA |
| `StaticStorageQuota` | storage base::Feature, off | — | yes | **usable** |
| `api_based_fingerprinting_interventions_enabled` (WebPreferences) | pref | chrome only | — | not settable through Qt API |
| Privacy Sandbox: `TopicsAPI`, `Fledge`, `SharedStorageAPI`, `AttributionReporting`, `FencedFrames` | Blink stable; `BrowsingTopics`, `SharedStorageAPI`, `InterestGroupStorage`, `ConversionMeasurement`, `PrivateAggregationApi` base features enabled | ContentBrowserClient: `IsInterestGroupAPIAllowed`/`IsSharedStorageAllowed` → false, `IsPrivacySandboxReportingDestinationAttested` → false, `HandleTopicsWebApi` → true but no topics service; Qt overrides none | — | web-exposed but functionally inert [TEST]; disabling them makes IKE *differ* from Chrome |

CanvasNoise detail [SRC]: `canvas_interventions_helper.cc` `ShouldApplyNoise()` requires a 2D context, a trigger op,
a texture-backed (GPU) snapshot **and** `GetRuntimeFeatureStateOverrideContext()->IsCanvasInterventionsForceEnabled()`.
`runtime_feature_state_override_context.cc.tmpl`: `Is*ForceEnabled()` only reads `override_values_` sent by the browser
per navigation; `--enable-blink-features=CanvasInterventions` sets the global flag, not the override. The only writer is
`components/fingerprinting_protection_filter/interventions/browser/interventions_web_contents_helper.cc:50-57`
(`SetCanvasInterventionsEnabled`), created only by chrome's tab helpers; Qt never creates it (grep empty). Enabling
`CanvasNoise` in Qt would only generate an unused per-BrowserContext token (`web_contents_impl.cc:1447`).

## 4. Qt WebEngine public settings with privacy impact

### 4.1 `QWebEngineSettings::ReadingFromCanvasEnabled` (since 6.6) [SRC]
Maps to `WebPreferences::disable_reading_from_canvas = !attr` (`web_engine_settings.cpp:416`) → Blink
`Settings::disableReadingFromCanvas`.
- Blocks: `HTMLCanvasElement::OriginClean()` returns false (`html_canvas_element.cc:1528`) → `toDataURL/toBlob/getImageData`
  on 2D canvases, `VideoFrame(canvas)` (`webcodecs/video_frame.cc:648` WouldTaintOrigin), ImageBitmap from canvas
  inherits taint; OffscreenCanvas **2D** contexts created in a window or **dedicated worker**
  (`offscreen_canvas_rendering_context_2d.cc:112-123`, WorkerSettings copied from the page,
  `worker_settings.cc:47`).
- Does **not** block:
  - **WebGL `readPixels`** on any canvas: `webgl_rendering_context_base.cc:5219-5221` only has
    `DCHECK(Host()->OriginClean())` (no-op in release) — identical at upstream tag line 5221.
  - OffscreenCanvas with WebGL / bitmaprenderer contexts (flag set only by the 2D context constructor;
    `offscreen_canvas.cc:468` `OriginClean() = origin_clean_ && !disable_reading_from_canvas_`).
  - 2D OffscreenCanvas in **shared and service workers**: their WorkerSettings are hard-coded
    `false /* disable_reading_from_canvas */` (`web_shared_worker_impl.cc:241`, `web_embedded_worker_impl.cc:196`).
  - WebGPU (disabled anyway).
- Side effect: with the setting off, uploading any 2D canvas to WebGL throws SecurityError ("Tainted canvases may
  not be loaded"), breaking many sites. [TEST all of the above]

### 4.2 `WebGLEnabled` [SRC]
`webgl1_enabled/webgl2_enabled` prefs → `HTMLCanvasElement::IsWebGL1Enabled()` checks Settings, but
`offscreen_canvas.h:139-141`: `IsWebGL1Enabled() { return true; }`, `IsWebGL2Enabled() { return true; }`,
`IsWebGLBlocked() { return false; }` → `new OffscreenCanvas(1,1).getContext('webgl')` works in windows and all
workers even with `WebGLEnabled=false`. `--disable-webgl` only feeds the same prefs and about:gpu (it does not mark
`GPU_FEATURE_TYPE_ACCELERATED_WEBGL` blocklisted; `gpu/config/gpu_util.cc:198` uses only the driver blocklist).
→ There is **no safe way to fully disable WebGL** (only `--disable-gpu`, forbidden). [TEST]

### 4.3 `Accelerated2dCanvasEnabled` [SRC]
Per-page pref, but `web_view_impl.cc:1673` writes it into the **process-global**
`RuntimeEnabledFeatures::SetAccelerated2dCanvasEnabled()`, which also gates OffscreenCanvas 2D in workers
(`offscreen_canvas.cc:556-560`, `offscreen_canvas_rendering_context_2d.cc:204`, `graphics_context_3d_utils.cc:20`).
Setting it to false **profile-wide** gives CPU (Skia software) raster for every 2D canvas, removing GPU/driver
dependence of 2D canvas pixels (CPU SIMD path differences remain, e.g. AVX vs AVX2). Mixed per-page values in one
renderer process = last writer wins. Cost: slower heavy canvas apps on old PCs. Global form:
`--disable-accelerated-2d-canvas` (Qt reads it as the default, `web_engine_settings.cpp:266`). [TEST: hash of a
fixed 2D drawing across two different GPUs]

### 4.4 Other settings
- `WebRTCPublicInterfacesOnly` → `RendererPreferences.webrtc_ip_handling_policy = default_public_interface_only`
  (`web_engine_settings.cpp:484`); global override `--force-webrtc-ip-handling-policy=disable_non_proxied_udp`
  (Qt honours it, `kForceWebRtcIPHandlingPolicy`). Values: `default`, `default_public_and_private_interfaces`,
  `default_public_interface_only`, `disable_non_proxied_udp`.
- `DnsPrefetchEnabled` (off by default), `HyperlinkAuditingEnabled`, `BackForwardCacheEnabled` (off by default),
  `TouchEventsApiEnabled` (auto-detected touch screen → fingerprint bit; force it false).
- There is **no public API to set arbitrary WebPreferences/RendererPreferences**: `ContentBrowserClientQt::OverrideWebPreferences`
  only applies `WebEngineSettings`.

### 4.5 QWebEngineProfile
- `setHttpUserAgent`, `setHttpAcceptLanguage`, `clientHints()` (Qt 6.8+; `setFormFactors` 6.10+), `setPushServiceEnabled`
  (default off), `setPersistentPermissionsPolicy`, spellcheck. Live for existing WebContents; shared/service workers
  get values at worker start (UA yes, client hints no, accept-language never — §2.9/2.10).
- Permissions (`QWebEnginePermission::PermissionType`): `MediaAudioCapture`, `MediaVideoCapture`,
  `MediaAudioVideoCapture`, `DesktopVideoCapture`, `DesktopAudioVideoCapture`, `MouseLock`, `Notifications`,
  `Geolocation`, `ClipboardReadWrite`, `LocalFontsAccess`.

### 4.6 Interceptor / scheme handler / scripts
- `QWebEngineUrlRequestInterceptor`: `ContentBrowserClientQt::WillCreateURLLoaderFactory` (`content_browser_client_qt.cpp:1288`)
  proxies **every** factory type (no type filter) → worker main scripts (`ResourceTypeWorker`, `ResourceTypeSharedWorker`,
  `ResourceTypeServiceWorker`) and worker/SW subresources are seen. Requests without a frame
  (`net/proxying_url_loader_factory_qt.cpp:246-262`) reach only the **profile-level** interceptor. It can block,
  redirect, set headers; it cannot rewrite bodies. Redirecting worker scripts to a custom scheme to prepend code is not
  viable (cross-origin worker script redirects fail; SW scripts may not redirect; blob:/data: workers never hit the
  network factory). [SRC] / [TEST]
- `QWebEngineUrlSchemeHandler`: custom schemes only (not http/https).
- `QWebEngineScript`: documents/frames only. Qt's renderer worker hooks
  (`renderer/content_renderer_client_qt.cpp:466-505`) only forward to the extensions dispatcher. **No path into workers.**

## 5. Scope and runtime changeability

| Lever | Scope | Change at runtime? |
|---|---|---|
| `--enable-features/--disable-features/--enable-blink-features/--disable-blink-features`, other switches | process-wide, all profiles | no (restart) |
| `TZ`, `LANG`/`LC_*` (→ QLocale → `--lang`), `FONTCONFIG_FILE`, Mesa `force_gl_*`, CPU affinity | process-wide | no (must be set before Qt/ICU/fontconfig init) |
| `--lang` | renderer DefaultLocale + zygote ICU locale | no |
| `QWebEngineProfile::setHttpUserAgent / setHttpAcceptLanguage / clientHints` | per profile | yes for pages (shared/SW only at start; see gaps) |
| `QWebEngineSettings::*` | per page or profile default | yes (`scheduleApply`); `Accelerated2dCanvasEnabled` is effectively per renderer process; `ReadingFromCanvas` copied into dedicated workers at creation |
| Permissions, interceptor | per profile (interceptor also per page) | yes |

## 6. Forbidden switches (reason)

- `--no-sandbox`, `QTWEBENGINE_DISABLE_SANDBOX`, `--disable-seccomp-filter-sandbox`, `--disable-namespace-sandbox`,
  `--disable-setuid-sandbox`, `--disable-gpu-sandbox`, `--disable-landlock-sandbox`: sandbox weakening.
- `--remote-debugging-port`, `--remote-debugging-pipe`, `QTWEBENGINE_REMOTE_DEBUGGING`, `--remote-allow-origins`:
  DevTools protocol exposure (Qt even adds `--remote-allow-origins=*`).
- `--disable-web-security`, `--allow-file-access-from-files`, `--allow-running-insecure-content`,
  `--disable-site-isolation-trials`, `--disable-features=IsolateOrigins,site-per-process`, `--single-process`,
  `--in-process-renderer`: break same-origin / Spectre isolation.
- `--disable-gpu`, `--use-gl=swiftshader`, `--use-angle=swiftshader`, `--enable-unsafe-swiftshader`,
  `--use-gl=*`, `--use-angle=*`, `--ignore-gpu-blocklist`, `--gpu-testing-vendor-id`, `--gpu-testing-device-id`,
  `--enable-features=Vulkan`: force or disable the GPU path (project rule: engine chooses), break old GPUs.
- `--enable-unsafe-webgpu`, `--enable-features=WebGPUService`, `--enable-webgpu-developer-features`: attack surface +
  exposes adapter info.
- `--enable-low-end-device-mode`: changes deviceMemory but also global memory/perf policies.
- `--enable-experimental-web-platform-features`, `--enable-blink-test-features`: expose extra APIs (more entropy, less
  stable).
- `--js-flags=...`: V8 internals, fragile across updates.
- `--disable-reading-from-canvas`: global equivalent of the Qt setting; breaks sites, leaves holes (§4.1).
- `--user-agent`, `UACHOverrideBlank`: side effects on UA-CH metadata (§2.10) — test-only.

## 7. Runtime test checklist (exact strings)

Flags to test, one at a time then combined, via `QTWEBENGINE_CHROMIUM_FLAGS`:
```
--enable-blink-features=ReduceHardwareConcurrency
--enable-features=ReduceHardwareConcurrency
--enable-blink-features=ReduceScreenSize
--enable-features=ReduceUserAgentDataLinuxPlatformVersion
--enable-features=StaticStorageQuota
--lang=en-US
--disable-accelerated-2d-canvas
--force-webrtc-ip-handling-policy=disable_non_proxied_udp
--enable-features=CanvasNoise            (expect: no effect — confirms [DEAD])
--enable-blink-features=CanvasInterventions (expect: no effect)
```
Env: `TZ=Etc/UTC` (or chosen zone), `LANG=en_US.UTF-8`, `FONTCONFIG_FILE=<ike fonts.conf>`, (optional, Mesa only)
`force_gl_renderer=...`/`force_gl_vendor=...`.

Probe in **each** context: window, iframe, dedicated Worker, SharedWorker, ServiceWorker, AudioWorklet (only
`sampleRate`), and OffscreenCanvas inside each worker:
`navigator.hardwareConcurrency`, `navigator.deviceMemory`, `navigator.language(s)`, `navigator.userAgent`,
`navigator.userAgentData.brands` + `getHighEntropyValues(['platformVersion','architecture','bitness','model','fullVersionList','formFactors'])`,
`Intl.DateTimeFormat().resolvedOptions()` (`locale`, `timeZone`), `new Date().getTimezoneOffset()`,
`navigator.storage.estimate()`, `screen.*`, `screenX/Y`, `matchMedia('(device-width: Npx)')`,
`navigator.gpu?.requestAdapter()`, WebGL `getParameter(UNMASKED_RENDERER_WEBGL)` on HTMLCanvas and OffscreenCanvas,
2D canvas `toDataURL` / `getImageData` / OffscreenCanvas `convertToBlob` / WebGL `readPixels` with
`ReadingFromCanvasEnabled=false` and `WebGLEnabled=false`, canvas text hash with two fontconfig files.

## 8. What has no native lever (residual gaps)

- AudioContext sample rate / OfflineAudioContext output / AudioWorklet DSP.
- WebGL renderer string (except the fragile Mesa env trick), WebGL limits/extensions, readPixels.
- deviceMemory on machines < 8 GB; `performance.memory.jsHeapSizeLimit` (V8 heap sized from physical memory;
  not verified in this pass).
- Canvas 2D pixel differences from CPU SIMD paths even with software raster.
- Shared/service worker inconsistencies created by Qt itself: empty accept-languages (fallback `--lang`), static UA-CH
  metadata, hard-coded `disable_reading_from_canvas=false`, empty generic font families.
- Worker-based core counting by timing (cannot be fixed by any flag).
