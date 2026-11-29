# Brave "farbling" in brave-core: what I.K.E. can reproduce without changing Chromium

Feasibility research for I.K.E. (PyQt6 + official, unmodified Qt WebEngine, Chromium 140.0.7339.x).
No code was changed in any repository.

## 0. What was studied

- Repository: https://github.com/brave/brave-core (shallow, blobless, sparse clone)
- **Commit `1922673406d2a0a1dfe2c854e17a1b2345876e03`**, committed 2026-11-28T08:50:58+09:00
  ("[WebPanel] Fix blank main pane when a tab closes while the web panel is active (#41965)").
- `package.json` at that commit: brave-core `1.102.48`, Chromium tag `159.0.8154.34`. That is
  19 major versions newer than I.K.E.'s Chromium 140, so Blink internals differ, but the
  JS-visible APIs discussed below exist in 140.
- I fetched a few upstream Chromium files at tag `140.0.7339.0` from the GitHub mirror to check
  how worklets and workers get their content-settings client:
  `third_party/blink/renderer/core/workers/{threaded_worklet_messaging_proxy.cc, worklet_global_scope.cc, dedicated_worker.cc}`
  and `third_party/blink/renderer/modules/webaudio/audio_buffer.cc`.
- Compatibility exception list: `brave/adblock-lists`, `brave-lists/webcompat-exceptions.json`
  (master branch on 2026-11-28; 19 rules). The GitHub API refused to give me the commit hash for
  that file, so I did not record one.
- How Brave applies changes: (1) files in `chromium_src/...` replace or wrap an upstream file
  (`#define X X_ChromiumImpl` and then `#include <upstream file>`); (2) small `patches/*.patch`
  files add a macro hook such as `BRAVE_GET_IMAGE_DATA` inside an upstream function; (3) new
  Brave code lives under `brave-core/third_party/blink/renderer/...`. **Every farbling technique
  below is therefore a source change to Blink, Chromium content or Chromium browser code.** The
  question for each one is whether I.K.E. can get an equivalent result some other way.

All paths below are relative to brave-core at the commit above, unless they start with
`chromium/` (upstream 140.0.7339.0).

---

## 1. Farbling architecture

### 1.1 The token: what it is and how it is made (browser process)

`components/brave_shields/core/common/shields_settings.mojom`:

```
enum FarblingLevel { OFF, BALANCED, MAXIMUM };
struct ShieldsSettings {
  FarblingLevel farbling_level;
  mojo_base.mojom.Token farbling_token;   // 128-bit
  array<string> origins_to_allow_scripts;
  bool reduce_language;
  bool enforced_script_blocking;
  bool hide_brave_brand;
};
```

The token is **no longer an HMAC of a session key and the domain**, which is the older design
many write-ups describe. In the current code it is a **random 128-bit token stored per site**,
then XORed with a **per-profile token created once per browser run**.
`components/brave_shields/core/browser/brave_shields_settings_service.cc`:

```cpp
base::Token CreateFarblingToken(const GURL& url) {
  if (!g_stable_farbling_tokens_seed) {
    return base::Token::CreateRandom();
  }
  ...
base::Token BraveShieldsSettingsService::GetFarblingToken(const GURL& url, base::span<const uint8_t> additional_entropy) {
  if (!url.SchemeIsHTTPOrHTTPS()) return token;          // zero token for other schemes
  auto shields_metadata = GetShieldsMetadata(&*host_content_settings_map_, url);
  if (auto* farbling_token = shields_metadata.FindString("farbling_token")) { token = ...FromString... }
  if (token.is_zero()) {
    token = CreateFarblingToken(url);
    shields_metadata.Set("farbling_token", token.ToString());
    SetShieldsMetadata(&*host_content_settings_map_, url, std::move(shields_metadata));
  }
  // Apply additional entropy for containers if needed.
  if (!additional_entropy.empty()) { high ^= PersistentHashU64(entropy); low ^= PersistentHashU64(high); }
  // Apply another round of entropy with a profile-session bounded token to
  // prevent the token being the same across browser restarts.
  if (base::FeatureList::IsEnabled(brave_shields::features::kBraveFarblingTokenReset)) {
    if (profile_level_farbling_entropy_.is_zero())
      profile_level_farbling_entropy_ = CreateProfileLevelFarblingToken();   // CreateRandom()
    token = base::Token(token.high() ^ profile_level_farbling_entropy_.high(),
                        token.low()  ^ profile_level_farbling_entropy_.low());
  }
```

- Storage scope: `chromium_src/components/content_settings/core/browser/content_settings_registry.cc`
  registers `BRAVE_SHIELDS_METADATA` with `WebsiteSettingsInfo::REQUESTING_SCHEMEFUL_SITE_ONLY_SCOPE`
  and `DONT_INHERIT_IN_INCOGNITO`. So the key is the **schemeful site (scheme + eTLD+1)**.
  Private windows (off-the-record profiles) keep their own map and their own settings service,
  so they get **different tokens**. Note that "persistent" here means only that the per-site part
  is saved in the profile.
- `kBraveFarblingTokenReset` is `FEATURE_ENABLED_BY_DEFAULT`
  (`components/brave_shields/core/common/features.cc:64`). Result: **the effective token changes
  each time the browser starts** (and per profile, per private window and per container), but
  stays stable within a run for a given site.
- Containers: the container id is mixed in as `additional_entropy`.

### 1.2 Delivery to the renderer

- **Documents (frames).** `browser/brave_shields/brave_shields_web_contents_observer.cc`,
  `ReadyToCommitNavigation` then `SendShieldsSettings`:
  ```cpp
  const GURL& primary_url = navigation_handle->GetParentFrameOrOuterDocument()
      ? navigation_handle->GetParentFrameOrOuterDocument()->GetOutermostMainFrame()->GetLastCommittedURL()
      : navigation_handle->GetURL();
  ... GetFarblingToken(primary_url, additional_entropy) ...
  agent->SetShieldsSettings(brave_shields::mojom::ShieldsSettings::New(farbling_level, farbling_token, ...));
  ```
  This is an associated mojo interface (`brave_shields.mojom` `SetShieldsSettings`) sent to
  `BraveContentSettingsAgentImpl` (`components/content_settings/renderer/brave_content_settings_agent_impl.cc:474`)
  before the navigation commits. **The key is the top-level (outermost main frame) URL. Third-party
  iframes get the top site's token, not their own.**
- In the renderer, `GetBraveShieldsSettings(webcompat_type)`
  (`brave_content_settings_agent_impl.cc:382`) clones the stored settings. It sets the level to
  OFF for one surface when a per-site webcompat rule (`BRAVE_WEBCOMPAT_*` content setting,
  matched on the top-frame URL) says ALLOW. It also calls `OnWebcompatFeatureInvoked(type)` so
  the Shields panel can show which APIs the page used.
- RendererPreferences are not used. WebPreferences carry only the Tor / GPC flags
  (`chromium_src/third_party/blink/renderer/core/exported/web_view_impl.cc`).

### 1.3 From ExecutionContext to settings (renderer)

`third_party/blink/renderer/core/farbling/brave_session_cache.{h,cc}`. In this commit the file
lives here, not under `chromium_src/.../core/`.

- `BraveSessionCache` is a `Supplement<ExecutionContext>`: one per document or worker global
  scope, created lazily by `BraveSessionCache::From(context)`.
- `GetContentSettingsClientFor(context)`:
  - excludes `file:`, `chrome-extension`, `chrome-untrusted` and display-isolated schemes, using
    `GetOriginOrPrecursorOriginIfOpaque()->Protocol()`;
  - `LocalDOMWindow`: first tries the **incumbent window's frame** (`GetDisconnectedFrame()` in
    `chromium_src/.../core/frame/dom_window.cc`, i.e. `IncumbentDOMWindow(isolate)->GetFrame()`),
    then the window's own frame. In both cases it uses `local_frame->LocalFrameRoot().GetContentSettingsClient()`
    ("Dynamic iframes without a committed navigation don't have content settings rules filled, so
    we always look for the root frame"). This closes the classic "read a pristine API from a
    fresh or detached iframe" bypass;
  - `WorkerOrWorkletGlobalScope`: `worker_or_worklet->ContentSettingsClient()`.
- Constructor: `default_shields_settings_ = settings_client->GetBraveShieldsSettings(BRAVE_WEBCOMPAT_NONE)`.
  If the `BlinkStorageKey` has a nonce (first-party ephemeral storage, credentialless/anonymous
  iframes, fenced frames), the token is XORed with `base::FastHash(nonce)`:
  ```cpp
  default_shields_settings_->farbling_token = base::Token(high ^ storage_key_nonce_hash, low ^ storage_key_nonce_hash);
  ```
- Per-surface level: `GetBraveFarblingLevel(type)` caches the level per `ContentSettingsType` in
  `farbling_levels_`. The first call per type does a synchronous fetch from the settings client.
- PRNG (`components/brave_shields/core/common/farbling_prng.h`):
  ```cpp
  using FarblingPRNG = absl::random_internal::randen_engine<uint64_t>;
  ```
  It is seeded by `token.high() ^ token.low() ^ static_cast<uint64_t>(key)`
  (`MakePseudoRandomGenerator(FarbleKey)`). Canvas and random strings use **HMAC-SHA256 keyed
  with the token** plus a 64-bit LFSR:
  ```cpp
  inline uint64_t lfsr_next(uint64_t v) { return ((v >> 1) | (((v << 62) ^ (v << 61)) & (~(~zero << 63) << 62))); }
  ```
- Everything is deterministic for a given (token, input). There is no `Math.random`-style
  per-call noise anywhere.

### 1.4 Farbling levels: current state

- `components/brave_shields/core/browser/brave_shields_utils.cc` `GetFarblingLevel()`: shields
  down or fingerprinting ALLOW gives OFF; `ControlType::BLOCK` gives `MAXIMUM`; `DEFAULT` gives
  `BALANCED`.
- `GetFingerprintingControlType()` maps a stored BLOCK to DEFAULT unless
  `kBraveShowStrictFingerprintingMode` is enabled. That feature is `FEATURE_DISABLED_BY_DEFAULT`
  (features.cc:87, "show Strict (aggressive) fingerprinting mode in Brave Shields"). **For
  ordinary users MAXIMUM ("strict") is unreachable today.** It survives only behind a flag or a
  policy, and the code carries removal TODOs (`brave_session_cache.h`: "Remove this helper once
  the MAXIMUM ("strict") farbling mode is removed", issue brave-browser#58021; WebGL #57897).
  **BALANCED is the real product.**
- Related Blink features (`chromium_src/third_party/blink/common/features.cc`):
  `kBraveBlockScreenFingerprinting` ENABLED on Win/Mac/Linux;
  `kWebGLBalancedFingerprintingProtection` **DISABLED**; `kBraveRoundTimeStamps` DISABLED;
  `kRestrictWebSocketsPool` ENABLED; `kRestrictEventSourcePool` ENABLED on desktop;
  `kNavigatorConnectionAttribute` DISABLED (removes `navigator.connection`);
  `kBraveGlobalPrivacyControl` ENABLED.

### 1.5 Workers and worklets: which seed each context gets

| Context | Settings client | Token keyed on | Source |
|---|---|---|---|
| Document, any frame | frame-root `BraveContentSettingsAgentImpl` | **top-level** site (outermost main frame) | `brave_shields_web_contents_observer.cc` |
| Dedicated worker (also blob:/data:) | `WorkerContentSettingsClient_BraveImpl`, created from the frame (`chromium/.../dedicated_worker.cc:381`, `CreateWorkerContentSettingsClient()`) | top-level site, via `ContentSettingsManager::GetBraveShieldsSettings(frame_token)` and then `GetBraveShieldsSettingsOnUI` (`rfh->GetOutermostMainFrame()->GetLastCommittedURL()`) | `chromium_src/chrome/renderer/worker_content_settings_client.cc`, `chromium_src/chrome/browser/content_settings/content_settings_manager_delegate.cc` |
| Nested dedicated worker | `Clone()` of the parent worker's client; the copy constructor copies `shields_settings_` | same as parent | `worker_content_settings_client.cc`, `chromium/.../dedicated_worker.cc:387` |
| Shared worker | `SharedWorkerContentSettingsProxy`, then `SharedWorkerHost::GetBraveShieldsSettings(url)`, then `WorkerGetBraveShieldSettings(url, ...)` | **the worker's own origin** (`origin_.GetTupleOrPrecursorTupleIfOpaque()`), not the top-level site | `chromium_src/content/browser/worker_host/shared_worker_content_settings_proxy_impl.cc`, `shared_worker_host.cc`, `browser/brave_content_browser_client.cc:986` |
| Service worker | `ServiceWorkerContentSettingsProxyImpl::GetBraveShieldsSettings` then `WorkerGetBraveShieldSettings` | **the service worker's origin** | `chromium_src/content/browser/service_worker/service_worker_content_settings_proxy_impl.cc` |
| Threaded worklet (AudioWorklet) | `frame_client->CreateWorkerContentSettingsClient()` (`chromium/.../threaded_worklet_messaging_proxy.cc:146`) | top-level site, but see caveat | upstream |
| Main-thread worklet (Paint/Layout) | same client type; `GetStorageKey()` in `brave_session_cache.cc` special-cases `IsMainThreadWorkletGlobalScope()` | top-level site, but see caveat | `brave_session_cache.cc:87` |

Consequences:
- For first-party pages, the top document, iframes, dedicated workers, and shared and service
  workers of the same eTLD+1 get the **same token**, because the metadata is keyed by schemeful
  site. They therefore see the same `hardwareConcurrency`, the same canvas noise for the same
  pixels, and so on.
- For a **third-party** iframe, the document and its dedicated workers use the *top* site's
  token, but a shared or service worker it registers uses the *third party's own* site token.
  That is an inconsistency between contexts which a third-party script could in principle
  observe. This is inferred from reading the code, not tested.
- **Worklets (unverified inference):** `chromium/.../worklet_global_scope.cc` builds worklet
  scopes with `SecurityOrigin::CreateUniqueOpaque()` (no precursor).
  `GetContentSettingsClientFor()` returns `nullptr` when `Protocol()` is empty, which I believe
  is the case for such an origin. In that case `BraveSessionCache` falls back to
  `ShieldsSettings::New()` (level OFF) inside worklets. Either way, no farbling hook is reachable
  from worklet scopes: `AudioBuffer` and `AnalyserNode` are not exposed there, and
  `AudioWorkletProcessor.process()` gets raw `Float32Array`s that no Brave code touches. **I found
  no AudioWorklet or PaintWorklet farbling and no worklet browser test** (`git grep -i worklet`
  in `browser/farbling` and `test/data` returns nothing). Raw samples from an OfflineAudioContext
  routed through an AudioWorkletNode therefore look **unfarbled** in Brave. This was not
  verified at runtime.

### 1.6 Compatibility: exceptions

- A remote list: `components/webcompat/content/browser/webcompat_exceptions_service.cc` reads
  `webcompat-exceptions.json`, shipped by the component updater (built from
  `brave/adblock-lists/brave-lists/webcompat-exceptions.json`, see `brave-core-crx-packager`
  `scripts/packageLocalDataFiles.js`). It contains URL patterns mapped to surface names, from
  `kWebcompatNamesToType`: `all-fingerprinting, audio, canvas, device-memory, eventsource-pool,
  font, hardware-concurrency, keyboard, language, media-devices, plugins, referrer, screen,
  speech-synthesis, usb-device-serial-number, user-agent, webgl, webgl2, webgpu, websockets-pool`.
  The rules become `BRAVE_WEBCOMPAT_*` content settings with source `kRemoteList`.
- Current list: 19 rules. Canvas ×7 (Google Maps on 17 ccTLDs, meet.google.com,
  workspace.google.com, maps.gsi.go.jp, nperf.com, harkins.com, athenacrisis.com); language ×3
  (britishairways/ba.com, hanes.com, homedepot.com); screen ×2 (www.google.com, tools.usps.com);
  keyboard ×2 (editor.graphite.art, tileman.io); plugins (docs.google.com); audio (vizzy.io);
  webgl2 (ospfranco.com); hardware-concurrency (web.whatsapp.com); referrer (fedex.com).
  **Canvas is clearly the surface that breaks the most sites.**
- Hard-coded: the Accept-Language exceptions in
  `browser/net/brave_reduce_language_network_delegate_helper.cc` (`kFarbleAcceptLanguageExceptions`:
  aeroplan.rewardops.com, login.live.com, ulta.com, www.ulta.com). Scheme exclusions are in
  `GetContentSettingsClientFor` (file:, extensions, chrome-untrusted).
- Users can turn each surface off per site through the same content settings.

### 1.7 Detectability

Brave patches C++, so all getters and functions stay **genuine native bindings**:
`Function.prototype.toString`, property descriptors, brand checks and `instanceof` behave
exactly as in stock Chrome. Fake objects are real Blink objects (`DOMPlugin`,
`SpeechSynthesisVoice`). Values are cached (`farbled_integers_`, the audio helper, the WebGL
extension handler) and derived from one token, so they agree across calls and across same-site
contexts. The remaining tells are statistical, such as canvas LSB noise or a fake extension
name. The iOS port has no Blink to patch and shows the JS alternative (see 2.17).

---

## 2. Surfaces, one by one

Notation: **B** = BALANCED (default), **M** = MAXIMUM (hidden).

### 2.1 Canvas 2D / OffscreenCanvas / toDataURL / toBlob

- Hooks:
  - `chromium_src/.../modules/canvas/canvas2d/base_rendering_context_2d.cc` (`BRAVE_GET_IMAGE_DATA`
    inside `getImageDataInternal`; the IDL is patched to `[CallWith=ScriptState]`). The base class
    is shared by `CanvasRenderingContext2D` and `OffscreenCanvasRenderingContext2D`, so
    **OffscreenCanvas getImageData in workers is covered** too.
  - `chromium_src/.../core/html/canvas/html_canvas_element.cc` (`BRAVE_TO_DATA_URL_INTERNAL` in
    `ToDataURLInternal`, perturbs `data_buffer->pixmap_multable()` before encoding).
  - `chromium_src/.../core/html/canvas/canvas_async_blob_creator.cc` (`BRAVE_CANVAS_ASYNC_BLOB_CREATOR`,
    used by `HTMLCanvasElement.toBlob` and `OffscreenCanvas.convertToBlob`).
- Algorithm (`BraveSessionCache::PerturbPixelsInternal`), active in **B and M**:
  ```cpp
  auto canvas_key = crypto::hmac::SignSha256(default_shields_settings_->farbling_token.AsBytes(), data);
  uint64_t v = base::U64FromNativeEndian(base::span(canvas_key).first<8u>());
  for (uint8_t key : canvas_key) {          // 32 bytes
    uint8_t bit = key;
    for (int j = 0; j < 16; j++) {
      if (j % 8 == 0) bit = key;
      uint8_t channel = v % 3;                         // R, G or B, never alpha
      size_t pixel_index = 4 * (v % pixel_count) + channel;
      data[pixel_index] = data[pixel_index] ^ (bit & 0x1);   // flip LSB or leave it
      bit = bit >> 1;
      v = lfsr_next(v);
    }
  }
  ```
  - **Content-dependent:** the noise positions come from HMAC(token, *all pixel bytes*). The
    same drawing on the same site in the same run gives the same output, so repeated reads
    cannot be averaged away. A different drawing gives different positions.
  - **Fixed cost of perturbation:** exactly 512 steps, at most about 256 LSB flips, whatever the
    canvas size. Large canvases cost O(n) for the HMAC only, and the visual change is
    negligible. A side effect: each 8-bit pattern is used twice per key byte (`bit` is reset at
    `j==8`).
  - Alpha is never touched, which avoids premultiplied-alpha round-trip artefacts.
- `measureText`: only in **M** (`BRAVE_BASE_RENDERING_CONTEXT_2D_MEASURE_TEXT` returns an empty
  `ShapedText`). `isPointInPath` and `isPointInStroke` return `false` only in **M**
  (`canvas_2d_recorder_context.cc`). **In B, measureText and the text metrics are not farbled.**
- WebGL canvases exported through `toDataURL`/`toBlob`, or drawn into a 2D canvas and read with
  `getImageData`, are perturbed by the same code.

### 2.2 WebGL / WebGL2

`chromium_src/.../modules/webgl/webgl_rendering_context_base.cc`, `webgl2_rendering_context_base.cc`,
`third_party/blink/renderer/bindings/core/webgl/webgl_farbled_extension_handler.cc`.

- `getParameter(UNMASKED_VENDOR_WEBGL / UNMASKED_RENDERER_WEBGL)`: **B** returns the real value,
  unless `kWebGLBalancedFingerprintingProtection` is on (off by default), in which case it
  returns `"Brave"`. **M** returns `GenerateRandomString("UNMASKED_VENDOR_WEBGL", 8)`: 8
  alphanumerics from HMAC(token, label) plus the LFSR.
- `getSupportedExtensions` / `getExtension`: with the B + flag combination, **one fake extension
  is appended**, chosen as `seed % 21` from names like `"EXT_texture_sampler"` … `"EXT_draw_blender"`.
  `getExtension(fakeName)` (case-insensitive) builds a V8 object whose class name and
  `Symbol.toStringTag` are `ExtTextureSampler` and so on. **M** reduces the list to
  `WEBGL_debug_renderer_info` only.
- WebGL2 `getParameter` in **B** (unconditional, no flag): 12 integer limits
  (`MAX_VERTEX_UNIFORM_COMPONENTS`, `MAX_VERTEX_UNIFORM_BLOCKS`, `MAX_VERTEX_OUTPUT_COMPONENTS`,
  `MAX_VARYING_COMPONENTS`, `MAX_TRANSFORM_FEEDBACK_INTERLEAVED_COMPONENTS`, `MAX_FRAGMENT_UNIFORM_*`,
  `MAX_FRAGMENT_INPUT_COMPONENTS`, `MAX_UNIFORM_BUFFER_BINDINGS`, `MAX_COMBINED_*`) are each
  reduced by 1 with probability 1/2. The draw is `prng.discard(n); if (prng() % 2) value -= 1;`
  with a different discard per parameter. **M** returns null for these and for `VERSION` /
  `SHADING_LANGUAGE_VERSION`.
- **M only:** about 20 WebGL1 getters return null/0/-1/empty
  (`getShaderPrecisionFormat`, `getActiveAttrib`, `getUniform`, `getTexParameter`, …) and
  **`readPixels` returns without writing anything** (`BRAVE_WEBGL_RENDERING_CONTEXT_BASE_RETURN`
  in `ReadPixelsHelper`).
- **In B, WebGL `readPixels` output is not farbled at all.** There is no hook other than the M
  early return. The WebGL1 non-debug `getParameter` values are not farbled in B either.

### 2.3 WebGPU

`chromium_src/.../modules/webgpu/gpu_adapter.cc` (`BRAVE_SCRUB_WEBGPU_ADAPTER_INFO` in
`CreateAdapterInfoForAdapter`): `vendor`, `architecture` and `device` become empty strings in
**M**, or in **B** only with `kWebGLBalancedFingerprintingProtection` (off by default). **Limits
and features are not farbled.** The default B therefore exposes the real upstream adapter info.

### 2.4 Web Audio

`third_party/blink/renderer/platform/brave_audio_farbling_helper.cc`, plus hooks in
`chromium_src/.../modules/webaudio/{audio_buffer.cc, analyser_handler.cc, realtime_analyser.{cc,h}}`.

- Parameters (`BraveSessionCache::GetAudioFarblingHelper`, cached per context):
  ```cpp
  const uint64_t fudge = token.high();
  const double fudge_factor = 0.999 + ((fudge / maxUInt64AsDouble) / 1000);   // in [0.999, 1.0]
  const uint64_t seed = token.low();
  ```
- **B:** multiplies every sample by `fudge_factor`, an amplitude change of at most 0.1%,
  constant per site and run. This applies to `AudioBuffer.getChannelData`,
  `AudioBuffer.copyFromChannel` (only the copied `count` samples) and the 4 `AnalyserNode`
  getters, where the farbled versions recompute `GetFloatFrequencyData`/`GetByteFrequencyData`
  (dB conversion of `fudge*magnitude`) and the time-domain data.
- **M:** replaces the data with LFSR white noise `(v/UINT64_MAX)/10`, i.e. values in [0, 0.1).
- `OfflineAudioContext` is covered only indirectly: its result is an `AudioBuffer`.
- Observation from reading the code (not tested): `getChannelData` farbles the **internal
  channel array in place**. The upstream `getChannelData(unsigned)` returns `channels_[i]`
  (`chromium/.../audio_buffer.cc`), so each call multiplies the stored samples by the fudge
  factor again. The change compounds and also affects later playback of that buffer.
- Not covered: AudioWorklet (see 1.5), `AudioContext.baseLatency` / `outputLatency`,
  `sampleRate`, `maxChannelCount`.

### 2.5 Fonts

- Hooks:
  - `chromium_src/.../platform/fonts/font_fallback_list.cc`, in `BRAVE_GET_FONT_DATA` inside
    `FontFallbackList::GetFontData`: "This only runs if the relevant font selector (CSS or
    offscreen) does NOT find a matching font, because we want to allow web fonts
    unconditionally". A non-generic family that is not allowed resolves to `nullptr`, so the
    browser falls back as if the font were absent.
  - `chromium_src/.../core/css/local_font_face_source.cc`: `@font-face { src: local(...) }`
    applies the same rule.
  - Wired up by `BraveSessionCache::Init()` (`RegisterAllowFontFamilyCallback`) from
    `chromium_src/.../core/core_initializer.cc`.
- Rule (`BraveSessionCache::AllowFontFamily`): active only if the font level is not OFF **and**
  `IsReduceLanguageEnabled()`. Allowed fonts are: those on the platform list
  (`third_party/blink/renderer/brave_font_whitelist.cc`), plus the locale-specific list for the
  first two letters of `DefaultLanguage()`, plus, for about 70 well-known "fingerprinting
  fonts" (`kFontFarblingSet`: calibri, helvetica neue, gill sans, …), a pseudo-random 1-in-20
  chance per family:
  ```cpp
  prng.discard(family_name.Impl()->GetHash() % 16);
  return ((prng() % 20) == 0);
  ```
  Everything else is hidden.
- **Linux detail that matters for Arch:** the lists exist only for Ubuntu 20.04/22.04/24.04 and
  Fedora (detected through `base::GetLinuxDistro()`). For any other distro
  `kFontWhitelist = kEmptyFontSet`, and `AllowFontByFamilyName()` returns `true` when the list
  is empty (`if (fontWhitelist.empty()) return true;`). **So on Arch/CachyOS Brave does no font
  restriction at all.**
- Local Font Access (`queryLocalFonts`): I found no Brave-specific code. It is left to the
  upstream permission.

### 2.6 navigator.hardwareConcurrency

`chromium_src/.../core/execution_context/navigator_base.cc`. It hooks the DevTools-emulation
probe `probe::ApplyHardwareConcurrencyOverride`, so it works in `Navigator` **and**
`WorkerNavigator`. If the true value is below 4, the true value is returned. **B:**
`4 + prng() % (true + 1 - 4)`, which gives a value in [4, true]. **M:** the same formula with
true treated as 8.

### 2.7 navigator.deviceMemory

`chromium_src/.../core/frame/navigator_device_memory.cc` (the IDL gets `CallWith=ScriptState`).
Valid values are `{2, 4, 8, 16, 32}`. **B:** a random choice between 4 and the true value (if
the true value is 2, it returns 4). **M:** any of the 5 values. Workers are covered through the
`ScriptState` context.

### 2.8 navigator.plugins / mimeTypes

`chromium_src/.../modules/plugins/dom_plugin_array.cc` (hook `BRAVE_DOM_PLUGINS_UPDATE_PLUGIN_DATA__FARBLE_PLUGIN_DATA`).
**B:** the built-in "Chrome PDF Plugin/Viewer" get a random name built from 3 word lists
(`"Chrome |Chromium |Brave |Web |…"` + `"PDF |Portable Document Format |…"` +
`"Viewer|Renderer|…"`) and a 32-character random filename. Two fake plugins with random
strings are appended, and the list is shuffled (`std::shuffle(..., prng)`). **M:** the list is
cleared, then the fakes are added. The fakes are genuine `DOMPlugin`/`MimeClassInfo` objects.

### 2.9 Screen and window geometry

The feature `kBraveBlockScreenFingerprinting` is on for Linux. It applies in **B and M**.
- `window.outerWidth/outerHeight` = top window `innerWidth/innerHeight` + `FarbleInteger(0..8)`;
  `screenX/screenY` = `0 + (0..8)` (`chromium_src/.../core/frame/local_dom_window.cc`).
  `resizeTo` and `moveTo` compensate for the offsets.
- `screen.*`: `ChromeClientImpl::BraveGetScreenInfos`
  (`chromium_src/.../core/page/chrome_client_impl.cc`, called through
  `#define GetScreenInfos BraveGetScreenInfos` in `core/frame/screen.cc`). It reports the
  smallest of `1280x800, 1366x768, 1440x900, 1680x1050, 1920x1080, 2560x1440, 3840x2160` that
  is ≥ outer size; `available_rect = rect`, `is_extended=false`, `is_primary=false`.
  `devicePixelRatio` and `colorDepth` are unchanged.
- CSS media features `device-width/height`: `chromium_src/.../core/css/media_values*.cc`
  replace them with the top viewport plus `0..8`, with an `early` flag to avoid IPC while
  styles are cached. This changes **native CSS evaluation**, not only `matchMedia`.
- Mouse, pointer and touch `screenX/screenY`: `clientX*zoom + (0..8)`
  (`core/events/mouse_event.h`, `pointer_event.h`, `core/input/touch.h`).
- `window.open` features: x/y are offset and width/height are capped to the farbled screen
  (`core/page/create_window.cc`).
- The integer offsets come from `FarbledInteger(key, …)`, which uses a PRNG seeded with
  `token ^ key` (keys `kWindowInnerWidth`, …) and is cached per context.

### 2.10 User agent and Client Hints

- `navigator.userAgent`: only in **M**, the real UA plus 0–4 trailing spaces
  (`navigator_base.cc`, `FarbledUserAgent`). No change in B.
- `navigator.userAgentData` / `Sec-CH-UA`: `MaybeHideBraveBrand` renames the "Brave" brand to
  "Google Chrome" for sites on brave-checks.txt (patch `navigator_ua.cc`).
- Client Hints: `chromium_src/third_party/blink/common/client_hints/client_hints.cc` sends only
  `UA`, `UA-Mobile` and `UA-Platform` by default.
  `chromium_src/third_party/blink/common/client_hints/enabled_client_hints.cc` honours requests
  only for UA, Arch, Bitness, FullVersionList, Mobile, Model (forced empty), Platform,
  PlatformVersion (clamped), WoW64 and viewport width/height. All others (device-memory, DPR,
  ECT, RTT, …) are dropped.

### 2.11 Languages and Accept-Language

- `navigator.languages`: **B** keeps only the first language (`languages_.Shrink(1)`); **M**
  uses `["en-US","en"]` (`chromium_src/.../core/frame/navigator_language.cc`). It works in
  workers, as the browser tests show.
- `Accept-Language` (browser network delegate,
  `browser/net/brave_reduce_language_network_delegate_helper.cc`): **B** sends the first
  language, plus its base code, plus a fake q value chosen by the per-site PRNG from
  `;q=0.5..0.9` (for example `de-DE,de;q=0.7`). **M** sends `"en-US,en;q=0.9"`. A header that
  page script set explicitly is left alone. There is a hard-coded exception list.

### 2.12 Timezone

**Nothing.** No timezone or Intl code exists in `chromium_src/third_party/blink`.

### 2.13 mediaDevices.enumerateDevices

`chromium_src/.../modules/mediastream/media_devices.cc` (hook in `DevicesEnumerated`). With more
than 2 devices, every device after the first is shuffled with the per-site PRNG. IDs and labels
are not changed by Brave; upstream already makes them origin-specific.

### 2.14 speechSynthesis.getVoices

`chromium_src/.../modules/speech/speech_synthesis.cc` (`OnSetVoiceList`). **B:** the real voices
plus one clone of the default voice with `is_default=false` and a name picked from 14 fake first
names (`"Hubert", "Vernon", …`). **M:** an empty list.

### 2.15 Other surfaces

- **Battery:** `chromium_src/.../modules/battery/battery_manager.cc` **always** returns
  charging=true, level=1.0, chargingTime=0, dischargingTime=Infinity. This is unconditional and
  ignores the farbling level.
- **navigator.keyboard:** returns `null` whenever farbling is not OFF, B included
  (`modules/keyboard/navigator_keyboard.cc`).
- **WebUSB `serialNumber`:** HMAC-random 16 characters derived from the real serial
  (`modules/webusb/usb_device.cc`).
- **StorageManager.estimate():** `quota` is **always** 2147483648
  (`bindings/modules/v8/v8_storage_estimate.h`).
- **navigator.connection:** removed by default (`platform/bindings/idl_member_installer.cc`
  skips the `connection` attribute unless `kNavigatorConnectionAttribute` is on).
- **WebSocket / EventSource pool limits per eTLD+1** (against pool-exhaustion cross-site
  tracking): `ResourcePoolLimiter` in `modules/websockets/websocket_channel_impl.cc` and
  `modules/eventsource/event_source.cc`. Active when farbling is not OFF.
- **High-resolution time rounding to 1 ms:** `core/timing/time_clamper.cc`, feature **off** by
  default.
- **GPC:** the runtime feature `BraveGlobalPrivacyControl` (navigator API) plus the `Sec-GPC`
  header. On by default.
- **WebRTC:** `RTCPeerConnection` is blocked only in Tor windows and the AI-chat sandbox
  (`modules/peerconnection/rtc_peer_connection.cc`). I found no Brave code changing the WebRTC
  IP-handling policy in this commit (grep for `ip_handling` finds nothing). I did not check
  further.
- **Handwriting recognition API:** always throws NotSupported.
- Permissions: only Brave permission names were added. There is no fingerprint farbling of
  permission states.
- Brave's compile-time feature defaults (`app/feature_defaults_unittest.cc` lists them) turn off
  Topics, FedCM, WebOTP, Digital Goods, Fenced Frames, Prerender2 and the AI APIs (Prompt,
  Summarizer, Writer, Translation, LanguageDetection), among others. Each of these is a plain
  `base::Feature`.

### 2.16 Summary of PRNG and cost tricks

- Per-context caches: the farbling level per surface, the farbled integers, the audio helper and
  the WebGL extension handler.
- Canvas: O(1) perturbation, with the O(n) HMAC used only to make the noise content-dependent.
- Audio: one multiplication per sample.
- Font check: a per-family binary search; the PRNG runs only for the ~70 "farbling set" fonts.
- `media_values_cached.cc` passes `early=true` so style caching does not trigger a settings IPC.

### 2.17 Brave's own JS implementation (iOS): the closest model for I.K.E.

`ios/browser/brave_shields/resources/farbling.ts` plus `farbling_args.mm` and
`farbling_javascript_feature.mm`. Brave iOS uses WebKit, so it must farble from JS:
- It is injected in `kPageContentWorld`, `InjectionTime::kDocumentStart`, `TargetFrames::kAllFrames`,
  `kInjectOncePerWindow`. The args come from a **synchronous native message**
  (`sendTokenizedWebKitMessageSynchronously`), keyed by the **frame's** security origin rather
  than the top frame, using the same `GetFarblingToken`.
- The browser derives the args from the token: `fudgeFactor` in [0.99, 1.0], `fakeVoiceName`,
  `fakePluginData`, `randomVoiceIndexScale`, `randomHardwareIndexScale`. The script then wraps
  the `AnalyserNode` getters (multiplies by fudge; **`AudioBuffer.getChannelData` is not
  wrapped**), adds fake plugins with `Object.create(Plugin.prototype, …)`, adds a fake voice and
  redefines `navigator.hardwareConcurrency` as an own property in [2, true].
- **No canvas, WebGL, screen or font farbling, and no worker coverage on iOS.**
- The new TS version does not hide wrapper `toString`. The older
  `ios/brave-ios/.../FarblingProtectionScript.js` ran through `__firefox__.js`, whose `$()`
  helper fakes `"function X() { [native code] }"` (`generateToString`, `secureToString`).
- Fake `Plugin` objects made with `Object.create` fail brand checks (calling native getters on
  them throws "Illegal invocation"). This is the main detectability weakness of a JS
  implementation.

---

## 3. Workers and worklets: exact code paths (summary)

1. Dedicated worker creation: `DedicatedWorker::CreateWebContentSettingsClient()` →
   `LocalFrameClient::CreateWorkerContentSettingsClient()` → `WorkerContentSettingsClient_BraveImpl`
   (it holds `frame_token_`, `top_frame_origin_` and `document_origin_`). Nested workers use
   `Clone()`, which copies the cached `shields_settings_`.
2. In the worker, `BraveSessionCache::From(WorkerGlobalScope)` → `GetContentSettingsClientFor` →
   `WorkerOrWorkletGlobalScope::ContentSettingsClient()` →
   `GetBraveShieldsSettings(type)` → `EnsureShieldsSettings()` → sync mojo
   `ContentSettingsManager::GetBraveShieldsSettings(frame_token_)` → browser
   `ContentSettingsManagerDelegate::GetBraveShieldsSettings` → `GetBraveShieldsSettingsOnUI`
   (outermost main frame URL → level + token).
3. Shared worker: renderer `SharedWorkerContentSettingsProxy::GetBraveShieldsSettings` (sync
   mojo; converts blink→non-blink struct) → `SharedWorkerContentSettingsProxyImpl` →
   `SharedWorkerHost::GetBraveShieldsSettings(url)` →
   `BraveContentBrowserClient::WorkerGetBraveShieldSettings(url, ctx, storage_partition_config)`,
   keyed on the worker origin.
4. Service worker: `ServiceWorkerContentSettingsProxy` → `ServiceWorkerContentSettingsProxyImpl`
   → `WorkerGetBraveShieldSettings(origin url, …)`, keyed on the SW origin.
5. Worklets: the threaded worklet gets `frame_client->CreateWorkerContentSettingsClient()` at
   global scope creation. As noted in 1.5, there is in practice no farbled API inside, and the
   opaque worklet origin may switch farbling off. Unverified.
6. Every hook calls `BraveSessionCache::From(*ExecutionContext::From(script_state))`. Because
   the hook sits in shared Blink code (`NavigatorBase`, `BaseRenderingContext2D`,
   `CanvasAsyncBlobCreator`), workers are covered automatically, with no per-context script
   injection. A JS layer cannot match this as a property of the engine; it must re-inject
   into every realm.

---

## 4. Classification for I.K.E.

(a) = can be reproduced with JS injection (QWebEngineScript at DocumentCreation, MainWorld,
sub-frames, plus I.K.E.'s worker blob prelude). (b) = can be reproduced with an engine switch,
a Qt WebEngine API, or OS configuration. (c) = needs Blink/Chromium source changes. "(a) with
limits" means the JS version is detectable or leaves gaps.

| # | Brave technique | Class | Notes for I.K.E. |
|---|---|---|---|
| 1 | Per-site random token, XOR per-run token, separate for private profile | (a)+(b) | Python generates and stores a random 128-bit value per eTLD+1 (with a PSL) XOR a per-launch random value; a separate store for off-the-record profiles. The **per-site value** goes into the page. Never put a master secret literally into injected function source, because pages can `toString` your functions. |
| 2 | Token keyed on top-level site for all frames | (a) with limits | A cross-origin iframe cannot read the top URL except through `location.ancestorOrigins` (Chromium supports it). Otherwise Python must give each frame's script the top site's seed. Per-frame injection with the right seed is the hard part. |
| 3 | Storage-key-nonce XOR (credentialless iframes, ephemeral storage) | (c) | Not visible to JS. Low value. |
| 4 | Incumbent/root-frame settings for fresh or detached iframes | (a) with limits | JS must also patch `iframe.contentWindow` of about:blank/srcdoc frames synchronously (hook `HTMLIFrameElement.prototype.contentWindow`, `window.frames`, `open()`). A classic leak; test it. |
| 5 | Canvas getImageData / toDataURL / toBlob / convertToBlob, content-keyed LSB noise | (a) | Wrap the 2D and OffscreenCanvas `getImageData`, `toDataURL`, `toBlob`, `convertToBlob`; workers via the prelude. A synchronous hash is needed: WebCrypto is async, so use a pure-JS hash (FNV-1a/xxHash/SHA-256) over the pixels or a strided sample. toDataURL/toBlob need a scratch copy (draw, getImageData, perturb, putImageData, export), which costs more than Brave's in-place perturbation. Keep 512 steps, RGB only, LSB XOR. |
| 6 | measureText / isPointInPath (M only) | (a) | Not part of default Brave. |
| 7 | WebGL UNMASKED_* strings, fake extension, WebGL2 limits −1 | (a) with limits | Wrap `getParameter` / `getSupportedExtensions` / `getExtension` on both prototypes and in workers (OffscreenCanvas WebGL). A fake extension object built in JS needs a native-looking class. The real `GL_RENDERER` cannot be changed at engine level without forced GL flags, which the owner's rule forbids. |
| 8 | WebGL readPixels blank (M) | (a) | Brave B does not noise readPixels; I.K.E. may add noise to readPixels (a) for parity with its canvas protection. |
| 9 | WebGPU adapter info scrub | (a) | Wrap `GPUAdapter.prototype.info` (and `requestAdapterInfo` if present in 140) in windows and workers. Limits are untouched by Brave. |
| 10 | Audio fudge on AudioBuffer.getChannelData / copyFromChannel / AnalyserNode | (a) | Wrap on the main thread. Recommendation: farble a **copy** or keep a per-buffer flag so repeated calls do not compound (Brave compounds, per our reading). `OfflineAudioContext` results are covered through `AudioBuffer`. |
| 11 | AudioWorklet raw samples | (c) in Brave terms (no Blink hook in Brave); (a) partly possible for I.K.E. | Brave does not cover it. I.K.E. could wrap `audioWorklet.addModule` to prepend a prelude that wraps `registerProcessor` → `process(inputs…)` and scales inputs. Possible, but heavy, and it needs testing for detectability and timing. |
| 12 | Font allowlist + 1/20 random allow; local() and fallback | (b) | **fontconfig**: give the I.K.E. process its own `FONTCONFIG_FILE` with `<selectfont><acceptfont>`/`<rejectfont>` (an allowlist of common Arch fonts). Chromium on Linux asks fontconfig for local fonts and fallback, so this works below the JS API, in every context, at zero runtime cost. The per-site random 1/20 allow cannot be done with fontconfig, because it is process-wide; that part is (c). JS can only wrap `document.fonts.check`, `FontFace` with `local()`, and `queryLocalFonts`; it cannot touch layout-based width probing. Note that Brave itself does nothing here on Arch. |
| 13 | Local Font Access | (b) | Deny the Qt permission for local fonts (QWebEnginePermission, Qt ≥ 6.8, `LocalFontsAccess`; recalled from memory, check the installed Qt), or (a) remove `queryLocalFonts`. |
| 14 | hardwareConcurrency [4, true] | (a) | Getter on `Navigator.prototype` and `WorkerNavigator.prototype` (prelude). Brave's engine-level hook is the DevTools probe `ApplyHardwareConcurrencyOverride`, which CDP `Emulation.setHardwareConcurrencyOverride` drives. Qt has no public CDP API; using `--remote-debugging-port` would open a local debug port, which is not acceptable for protection. |
| 15 | deviceMemory {4..true} | (a) | Same as 14. Brave also drops `Sec-CH-Device-Memory` (see 18). |
| 16 | plugins / mimeTypes shuffle + fakes | (a) with limits | Fake `Plugin` objects fail brand checks, as on iOS. Alternative: keep the real list unchanged, since PDF-viewer plugins are standard in Chromium ≥ 94 and identical for everyone. Faking adds detectability for little gain. |
| 17 | Screen size buckets; outer*/screenX/Y; pointer screenX/Y; window.open clamp | (a) for JS getters; **(c) for CSS `device-width/height` media queries** | JS can override `Screen.prototype` getters, `outerWidth/Height`, `screenX/Y/Left/Top`, `MouseEvent.prototype.screenX/Y`, `Touch`, `matchMedia` (wrapper), `window.open`. CSS `@media (device-width…)` is evaluated natively and can be read back via `getComputedStyle`, so it leaks. (b) alternative: I.K.E.'s own window can use letterboxing or standard window sizes (a Qt widget choice), which shrinks the leak without spoofing. |
| 18 | Client Hints restriction; UA brand | (b) | `QWebEngineProfile::setHttpUserAgent`; `QWebEngineProfile::clientHints()` / `QWebEngineClientHints` (Qt ≥ 6.8: `setAllClientHintsEnabled`, platform/arch/model/fullVersion setters; recalled from memory, verify). Brave's per-hint allowlist (drop device-memory, DPR, ECT, …) is (c), except as far as Qt exposes switches. `navigator.userAgentData` consistency in JS: (a). |
| 19 | navigator.languages first-only | (a) | Getter on `Navigator.prototype`/`WorkerNavigator.prototype`. Keep it consistent with `Intl` (unchanged in Brave). |
| 20 | Accept-Language first lang + fake q | (b) | `QWebEngineProfile::setHttpAcceptLanguage` (static) or `QWebEngineUrlRequestInterceptor::interceptRequest` → `setHttpHeader("Accept-Language", …)` per request with the per-site q value. Do not override when the page set it explicitly (the interceptor cannot always tell). Service-worker fetches also pass through the profile interceptor. |
| 21 | Timezone | n/a in Brave | (b) for I.K.E. if wanted: `TZ` env for the process. Process-wide, not per site. |
| 22 | enumerateDevices shuffle (keep first) | (a) | Wrap `MediaDevices.prototype.enumerateDevices`. Window-only API. |
| 23 | speechSynthesis fake voice | (a) with limits | Wrap `getVoices` + `voiceschanged`; the fake voice object fails brand checks. Qt WebEngine on Linux usually has speech-dispatcher voices or none. Low value. |
| 24 | Battery constant | (a) | Wrap `navigator.getBattery` to resolve constants, or remove it. Whether Qt WebEngine has a battery backend is unverified. |
| 25 | keyboard → null | (a) | Getter returning `null` on `Navigator.prototype.keyboard`. |
| 26 | USB serial | (a) | WebUSB in Qt WebEngine is likely unavailable; low priority. |
| 27 | Storage quota constant 2 GiB | (a) | Wrap `StorageManager.prototype.estimate` (windows and workers). |
| 28 | navigator.connection removed | (a), or (b) if a Blink runtime feature gates it | `delete Navigator.prototype.connection` (and `WorkerNavigator`). `--disable-blink-features=<name>` only works if a runtime-enabled feature gates the attribute; I have not verified the feature name. |
| 29 | WebSocket / EventSource pool limit per eTLD+1 | (c) | A cross-process count is not possible from page JS. |
| 30 | Time rounding (off by default) | (a) | Chromium already clamps (5 µs / 100 µs); not needed. |
| 31 | GPC header + navigator.globalPrivacyControl | (a)+(b) | Interceptor `setHttpHeader("Sec-GPC","1")` + a JS getter. |
| 32 | Disabled upstream features (Topics, FedCM, WebOTP, …) | (b) | `QTWEBENGINE_CHROMIUM_FLAGS="--disable-features=…"`. These are ordinary `base::Feature`s; many are already absent in Qt WebEngine. |
| 33 | Per-surface remote exception list | (a)+(b) | A Python-side list (pattern → surfaces) controls which wrappers the per-site script enables. Start with Brave's 19 rules; canvas exceptions for Google Maps and Meet are the most useful. |
| 34 | Keeping native getters and toString (detectability) | (c) for full fidelity | JS can get close (wrappers installed with property descriptors equal to the originals, `Function.prototype.toString` patched through a WeakMap of wrappers and itself patched, `length`/`name` preserved, `Proxy` around natives), but brand checks, stack traces and cross-realm checks (fresh iframe's `Function.prototype.toString.call(wrapped)`) remain tells. Brave on desktop has none of these. |

**Fundamentally Blink-only (c):**
- CSS media-feature farbling (`device-width/height`);
- engine-wide coverage of every realm without injection, including worklets and contexts JS
  injection misses (early about:blank frames, `data:`/`blob:` workers if the prelude misses them,
  service workers registered before the script runs);
- the per-site 1/20 random font availability inside layout;
- client-hint allowlisting beyond Qt's switches;
- pool limits;
- storage-key-nonce mixing;
- the undetectability of native code.

---

## 5. Licence

- brave-core is under **MPL-2.0** (`LICENSE`). Every file read carries the standard header
  ("This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0…"). None
  of the files read carries the "Incompatible With Secondary Licenses" notice.
- MPL-2.0 is a **file-level** copyleft. If I.K.E. copies MPL-covered code or data into a file
  (for example the font lists in `brave_font_whitelist.cc`, the fake extension and fake voice name
  lists, the plugin name parts, or a line-by-line translation of `PerturbPixelsInternal` or
  `brave_audio_farbling_helper.cc` into JS), **that file stays under MPL-2.0**. It must keep the
  MPL notice, its source must be available, and modifications to it are MPL too.
  Larger-work combination with I.K.E.'s GPL-3.0 code is allowed (MPL §3.3 "Secondary License";
  GPL-3.0 is a listed Secondary License). The combined distribution would carry MPL-2.0 for the
  copied file(s).
- Ideas and algorithms ("XOR LSB of 512 pixels chosen by an LFSR seeded from an HMAC of the
  pixels", "multiply samples by 0.999..1.0", "bucket the screen size") are not protected by
  copyright. A clean reimplementation from a written description, like this document, needs no
  MPL. That is the low-friction path: write I.K.E.'s own code and data. The Linux font lists are
  themselves derived from Mozilla's `StandardFonts-linux.inc` (MPL) and are irrelevant to Arch
  anyway.
- Brave's name and branding must not be used. Fake strings such as `"Brave "` in plugin names
  should not be copied.

---

## 6. Things I could not verify

- Runtime behaviour: nothing was built or run. In particular unverified: (1) that worklet scopes
  resolve to farbling OFF (inferred from the opaque origin plus the empty-protocol check);
  (2) that `getChannelData` compounds on repeated calls (inferred from code); (3) the
  third-party shared/service worker token mismatch.
- Qt WebEngine API availability (`QWebEngineClientHints`, `QWebEnginePermission::LocalFontsAccess`,
  `QWebEngineSettings::ReadingFromCanvasEnabled`): recalled from Qt documentation from memory,
  not checked against the installed Qt version.
- Whether Qt's DocumentCreation scripts reach dynamically created about:blank iframes
  synchronously.
- The commit hash of `brave/adblock-lists/brave-lists/webcompat-exceptions.json` (the API
  request was refused). The content shown is from the master branch on 2026-11-28.
- brave-core targets Chromium 159. Hook points such as `ReadPixelsHelper` or `GPUAdapter` info
  creation may differ in 140. That matters only for (c), which I.K.E. cannot do anyway.
