# Deep web-compatibility audit (2026-12-06, I.K.E. 1.1.47)

> A diagnostic study, not a change of the browser: nothing in I.K.E., its
> tests, its workflows or AUTOMAT was changed. Its tools are in
> [study/web-compat-deep/](../../study/web-compat-deep/README.md). It builds on
> [web-compat-2026-11.md](web-compat-2026-11.md) (44 sites, the worker
> problem) and [engine-privacy-study.md](engine-privacy-study.md) (what the
> engine reveals, TLS and HTTP/2 included); what those measured is not
> measured again here. Every proposal in section 9 waits for the owner.

Question (the owner): why do Google sign-in and Gmail (intermittent, "this
browser may not be secure"), Google AI Studio's API keys, the Google Cloud
console, the Cloudflare dashboard, sites behind Cloudflare's checks,
WhatsApp Web and Telegram Web fail in I.K.E., while similar problems are
seen in Falkon? Is there a general, native, verifiable solution that keeps
security, privacy, speed and a fully working Maximum?

## 1. Summary

1. **Confirmed, I.K.E.'s own (Google).** On every Google site I.K.E.
   presents a Firefox (since 1.0.0 on the sign-in page, since 1.1.27 on all of
   Google), but in the same requests the engine sends Chromium's own client
   hints: `Sec-CH-UA-Full-Version-List: "Chromium";v="140.0.7339.264"`,
   `-Arch`, `-Bitness`, `-Full-Version`, `-Platform-Version`, `-Model`,
   `-WoW64`, `-Form-Factors` (Google asks for all of them with `Accept-CH` on
   every page, measured), plus `Sec-CH-UA`, `-Mobile` and `-Platform` sent
   **present and empty**. No Firefox sends any `Sec-CH-UA*` header. The page's
   JavaScript says Firefox while every Blink trait stays (V8 stack format,
   `Error.captureStackTrace`, `navigator.connection`, `performance.memory`,
   `webkitRequestFileSystem`, `-webkit-app-region`, no `-moz-` CSS), the
   `Accept` header is Chromium's, and the page's dedicated, shared and service
   workers say "Chrome 140" with `navigator.userAgentData`. Google's own
   policy for accounts.google.com forbids exactly this ("must not use another
   browser's User-Agent string, such as Chrome or Firefox", "must not ...
   rewrite HTTP headers"). This is the most likely reason Google's risk check
   calls I.K.E. "not secure", and the only cause found that is fully in
   I.K.E.'s hands.
2. **Confirmed, Qt WebEngine (sign-in on other sites).** Qt WebEngine 6.140
   exposes FedCM (`IdentityCredential`) but a FedCM request **never settles**
   (Chromium 158 rejects it at once). Google's "Sign in with Google" library
   uses FedCM whenever `IdentityCredential` exists and the engine is Chromium
   123 or newer (read in `accounts.google.com/gsi/client`): One Tap and
   FedCM-mode buttons on other sites (the Cloudflare dashboard offers Google
   sign-in) wait for ever. One native engine switch,
   `--disable-blink-features=FedCm`, removes the API and the library falls
   back to its classic flow (verified in bare Qt and in I.K.E. at Balanced,
   Kontrol and Maximum).
3. **Confirmed, structural (Qt WebEngine).** The engine is Chromium 140
   (security fixes of 157) while stable Chrome is 158: Chromium 140's TLS
   handshake, HTTP/2 settings and missing APIs say "a Chromium from 2025" to
   every server, whatever I.K.E. claims (engine-privacy-study.md). Qt gaps that
   anti-bot scripts can see were measured again: no `PaymentRequest`, USB,
   WebOTP, EyeDropper, Document Picture-in-Picture; `window.chrome` with only
   `runtime`; seven permissions `denied` where Chromium says `prompt`;
   `getClientCapabilities()` never settles (I.K.E. already answers it);
   `setAllClientHintsEnabled(false)` changes nothing. No application can close
   these; only Qt WebEngine releases can.
4. **Cloudflare: no I.K.E.-specific breakage found.** With Cloudflare's own
   test sitekeys Turnstile's script, frame and workers run and give their token
   at every level, exactly as in bare Qt; Cloudflare's own troubleshooter
   reports the same verdicts for bare Qt and I.K.E. at every level. What
   remains is Cloudflare's scoring, which this environment cannot reproduce
   (data-centre address, TLS re-terminated by a proxy): it needs the owner's
   manual runs (section 12). Cloudflare itself gives "custom or heavily
   modified browser engines and embedded browsers" only limited support, which
   is consistent with Falkon failing too.
5. **WhatsApp and Telegram: as known.** I.K.E. shows their sign-in pages at
   every level (bare Qt is refused by WhatsApp: "update Chrome", because of the
   `QtWebEngine/` word I.K.E. removes). Telegram Web K stays empty at Maximum
   because Maximum refuses the site's shared and service workers, by the
   owner's decision of 2026-11-28 (the bar offers "Use Kontrol on this site").
   Anything after sign-in needs the owner's manual checks.
6. **Proposed** (section 9): present the engine's own, consistent identity on
   Google too (removes code, no protection lowered, smaller fingerprint);
   switch FedCM off in the engine; report four engine gaps to Qt; a guided
   manual A/B over several days before anything is merged. Maximum stays as it
   is.

## 2. Method and limits

| What | Where |
|---|---|
| Engine | PyQt6-WebEngine 6.140.1 from PyPI (`tools/test-requirements.txt`): Qt WebEngine 6.140.0, Chromium 140.0.7339.264, security patches 157.0.8103.50 (the engine of Arch's `qt6-webengine 6.140.0`) |
| I.K.E. | this checkout (1.1.47, `main` at cbc800f), started through `ike_boot.py` with an empty profile per run, its AdBlock engine built from `ike-adblock/`, the tests' tiny filter list (`tests/conftest.py`); levels Off, Compatibility, Balanced, Kontrol (`strict`), Maximum |
| Reference | `study/web-compat-deep/bare_qt.py`: Qt WebEngine with nothing of I.K.E. |
| Chromium | Playwright's Chromium 158.0.8127.88, for the FedCM and permission comparison only |
| Machine | an Ubuntu 24.04 container, 4 cores, no GPU (Mesa llvmpipe), offscreen, engine sandbox off (root) |

Limits, which apply to every program alike:

- The container's traffic leaves from a data centre through a proxy that
  **re-terminates TLS**: a real server sees the proxy's TLS and HTTP/2, not the
  engine's, and the data centre's address. No verdict of Google's or
  Cloudflare's risk scoring from here means anything; those are the owner's
  manual tests (section 12). The identity measurements were made on a local
  server instead, where the browser's own requests arrive unchanged.
- No sign-in was attempted, no account used, no CAPTCHA or challenge touched.
  Public pages were loaded once per program and level.
- Falkon, qutebrowser, Brave and Firefox are not installable in this
  container: their behaviour comes from their sources and trackers (section 8)
  and from the owner's manual runs.
- The "experimental Qt engine" studied earlier in the project is Qt WebEngine
  with switches (engine-privacy-study.md); no newer Qt WebEngine build exists
  for Arch today, so the comparison with a newer engine is the Chromium 158
  baseline.

## 3. The code (phase 1)

### 3.1 Identity

| Place | What it does | Since |
|---|---|---|
| `ike/osinfo.py` `chrome_user_agent` | `Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/<engine major>.0.0.0 Safari/537.36`: the engine's real major version, no `QtWebEngine/` | 1.1.14 |
| `ike/shields.py` `_identity` | `profile.setHttpUserAgent`, `clientHints().resetAll()` (the engine's own brand list and order), platform "Linux", platform version "" , model "" | 1.1.25 |
| `ike/app.py` `PRIVACY_FEATURES` | `ReduceUserAgentDataLinuxPlatformVersion` (no kernel version, workers included) | 1.1.25 |
| `ike/shields.py` `Interceptor` | at Kontrol and Maximum the full version in `Sec-CH-UA-Full-Version*` reduced to `140.0.0.0`; device memory and network hints made common | 1.1.20-1.1.34 |
| `ike/config.py` `google_site`, `ike/shields.py` `firefox_request` | **every request** of a page of Google's sites, of a Google sign-in frame anywhere and of what it loads: `User-Agent` = the Firefox "of the calendar", `Sec-CH-UA`, `-Mobile`, `-Platform` set to "" (Qt cannot remove a header) | 1.0.0 (sign-in page only, header only), 1.1.26 (Firefox 140), 1.1.27 (all of Google, current Firefox) |
| `ike/resources/fingerprint.js` `firefoxIdentity` | in every frame of those pages: Firefox's `userAgent`, `appVersion`, `vendor`, `productSub`, `oscpu`, `buildID`; `navigator.userAgentData`, `NavigatorUAData` and `window.chrome` deleted; at every level except Off, also where fingerprinting protection is off for the site | 1.1.27 |
| `ike/osinfo.py` `firefox_major` | the Firefox version estimated from 161 on 2026-11-24, one more every 28 days | 1.1.27 |
| `ike/config.py` `level_for` | Google's sites keep the user's level; the "sign-in pages at Compatibility" rule (`LOGIN_HOSTS`) no longer reaches accounts.google.com | 1.1.27 |
| `ike/resources/fingerprint.js` `passkeys` | the three WebAuthn questions Qt never answers are answered as Chromium 140 (Firefox 161 on Google's sites) | 1.1.32 |

History of the Google problem (git log, CHANGELOG): 1.0.0 gave
accounts.google.com a Firefox header while JavaScript, the client hints and
every other Google site said Chromium; 1.1.12 put Google's sensitive services
at Compatibility; 1.1.14 left Google's own requests untouched there; 1.1.26
gave a fixed Firefox 140; 1.1.27 extended a current Firefox to all of Google in
headers and JavaScript, with the hints emptied. The sign-in failures were
reported before and after each step. **No released version ever gave
Google a single consistent identity**: the engine's own Chromium, consistent
everywhere, has never been tried on accounts.google.com.

Two small drifts found on the way: the setting "Make sign-in with Google,
Microsoft and Apple accounts work (lighter protection on their sign-in pages
only)" (`ike/dialogs.py`) no longer lightens anything on Google's sign-in
since 1.1.27 (it now means "present Firefox there"); and the comment of
`CHROMIUM_HINTS` in `shields.py` ("on Google's sites they go out empty, never
contradicting the Firefox identity") is not what the engine does (section
5.1). `tests/test_google_firefox.py` checks only first visits, before
Google's `Accept-CH` has been seen, so it cannot see the high-entropy hints.

### 3.2 Engine switches (`ike/app.py` `_chromium_flags`)

`--site-per-process`, `--enable-quic`, `--lang=<first language>`,
Local Network Access checks, `StaticStorageQuota`,
`ReduceUserAgentDataLinuxPlatformVersion`,
`PartitionConnectionsByNetworkIsolationKey`,
`CapReferrerToOriginOnCrossOrigin`, `SplitCacheByNetworkIsolationKey`,
`SplitCodeCacheByNetworkIsolationKey`, `HstsTopLevelNavigationsOnly`;
`ConversionMeasurement` and `BrowsingTopics` off (blink
`AttributionReporting`, `TopicsAPI`); unsafe switches dropped. None of them
was found involved in the failures studied: they are standard Chromium
behaviour (QUIC, partitioning, referrer cap as in Brave and Firefox), the
cross-site process isolation is what Cloudflare's checks need (qutebrowser
#7208: Turnstile fails in single-process mode), and Local Network Access
concerns only pages that reach the home network.

### 3.3 The rest of phase 1

| Area | Finding |
|---|---|
| Cookies (`_cookie_filter`) | third-party cookies blocked from Balanced up, except Google's own domains on Google's pages, `LOGIN_HOSTS` frames and PayPal/Stripe. Google's sign-in, Gmail, AI Studio and the console use only Google's domains: not involved. Turnstile does not need third-party cookies (its test widget worked at every level) |
| Storage | `StaticStorageQuota` gives every site 10 GiB; I.K.E. answers `persistent-storage` "prompt" and `storage-access` "granted" (bare Qt: "denied" for both) |
| Workers | Balanced and Kontrol run the sites' own service and shared workers with the engine's values; Maximum refuses them (shield bar, "Use Kontrol on this site"); dedicated workers keep the protection at every level (web-compat-2026-11.md, 1.1.32) |
| Ad blocking, scriptlets | Same site, free way at Compatibility and Balanced; Google's own domains count as one site on Google's pages; video sites always checked. Nothing on the paths studied was blocked by the lists (tiny list here; the November campaign used the real lists) |
| Popups, frames | `JavascriptCanOpenWindows` off: popups only after a click, as sign-in buttons do; COOP of Google's pages measured `same-origin-allow-popups` |
| TLS, HTTP/2, HTTP/3 | the engine's own; QUIC on since 1.1.30 (direct connections only). The handshake is Chromium 140's (engine-privacy-study.md) |
| Fingerprinting | noise per site and session (canvas, audio, WebGL at Balanced; common identities at Kontrol and Maximum; `WEBGL_debug_renderer_info` absent at Kontrol and Maximum). Canvas: two exports equal and two reads equal at every level (1.1.30 replaced the per-export noise of 1.1.27), but a read written back and exported differs from a direct export from Balanced up (section 5.4) |

## 4. Diagnostic set-up (phase 3)

`run_identity.py` serves the same probe page as accounts.google.com and as an
ordinary site (www.example.test) from one local HTTPS server that answers like
Google (`Accept-CH: Sec-CH-UA-Arch, -Bitness, -Full-Version,
-Full-Version-List, -Model, -WoW64, -Form-Factors, -Platform,
-Platform-Version`, measured on accounts.google.com, AI Studio and the Cloud
console on 2026-12-06). Each program opens each page twice (the second visit
carries the hints the first answer asked for) with a fresh profile; the
server records every request. Raw tables: `study/web-compat-deep/results/identity-tables.md`.

## 5. Results (phase 4)

### 5.1 What a server receives

Second visit, document request, I.K.E. Balanced, accounts.google.com (order
as received):

```
sec-ch-ua: 
sec-ch-ua-mobile: 
sec-ch-ua-full-version: "140.0.7339.264"
sec-ch-ua-arch: "x86"
sec-ch-ua-platform: 
sec-ch-ua-platform-version: ""
sec-ch-ua-model: ""
sec-ch-ua-bitness: "64"
sec-ch-ua-wow64: ?0
sec-ch-ua-full-version-list: "Not=A?Brand";v="24.0.0.0", "Chromium";v="140.0.7339.264"
sec-ch-ua-form-factors: "Desktop"
Upgrade-Insecure-Requests: 1
User-Agent: Mozilla/5.0 (X11; Linux x86_64; rv:161.0) Gecko/20100101 Firefox/161.0
Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
Sec-GPC: 1
Sec-Fetch-Site: none
...
```

| Program | Google page, its scripts and fetches | Ordinary site |
|---|---|---|
| bare Qt | Chrome 140 + `QtWebEngine/6.140.0`, 11 hints, all naming Chromium 140 (platform version = the machine's real kernel) | same |
| I.K.E. Off | Chrome 140, 11 hints, consistent | same |
| I.K.E. Compatibility, Balanced, Kontrol, Maximum | **Firefox 161**, 3 hints empty, 8 hints naming Chromium 140 (Kontrol, Maximum: `140.0.0.0`) | Chrome 140, 11 consistent hints |
| worker scripts and service-worker fetches on the Google page | Firefox 161 with the 3 empty hints | Chrome 140 |
| I.K.E. Balanced, "Make sign-in work" off | Chrome 140, 11 consistent hints | same |
| bare Qt with `clientHints().setAllClientHintsEnabled(False)` | **still 11 hints**: the switch has no effect on 6.140 | same |

### 5.2 What scripts see

| Program, Google page | page | dedicated worker | shared worker | service worker |
|---|---|---|---|---|
| bare Qt | Chrome 140 (+QtWebEngine), uaData | same | same | same |
| I.K.E. Compatibility to Kontrol | **Firefox 161, no uaData, 8 of 8 Blink traits** | Chrome 140, uaData | Chrome 140, uaData | Chrome 140, uaData |
| I.K.E. Maximum | Firefox 161, 8 of 8 Blink traits | Chrome 140, uaData | refused (by design) | refused (by design) |
| I.K.E. Balanced, sign-in help off | Chrome 140, uaData | Chrome 140, uaData | Chrome 140, uaData | Chrome 140, uaData |

The Blink traits counted are things any page can test and that a real
Firefox 161 answers the other way: V8's `    at` stack lines,
`Error.captureStackTrace`, `navigator.connection`, `performance.memory`,
`webkitRequestFileSystem`, `CSS.supports('-webkit-app-region')`, no
`-moz-appearance`, no `mozInnerScreenX`. On the ordinary site every realm of
I.K.E. agrees (Chrome 140), at every level.

Even if every script check could be hidden, three facts cannot be changed by
an application: the worker realms (Qt gives shared and service workers its
default client hints, QTBUG-140444, still open on 6.11.2), the request headers
Qt cannot remove, and the TLS and HTTP/2 handshake of Chromium. **A
consistent Firefox identity on Qt WebEngine is not achievable.** The
combination I.K.E. presents today ("Firefox 161" built on Blink 140 with
Chromium's hints) is, moreover, very rare on the Internet: a tracker-free
signal that singles out I.K.E.'s users to Google.

Side finding: the Firefox of the calendar assumes a release every 28 days,
but Firefox now releases every 14 days (Mozilla's product-details: 154 on
2026-08-18 ... 161 on 2026-11-24): the estimate falls about one version behind
per month.

### 5.3 FedCM, WebAuthn and permissions

| Question | bare Qt 6.140 | I.K.E. (Balanced, Maximum) | Chromium 158 |
|---|---|---|---|
| `'IdentityCredential' in window` | true | true | true |
| `navigator.credentials.get({identity: ...})` to a server without a provider | **never settles** (6 s) | never settles | rejected at once (NetworkError) |
| the same with `--disable-blink-features=FedCm` | API absent, rejected (NetworkError) | API absent, rejected (NetworkError; at Maximum after more than 6 s, within 20 s) | - |
| `getClientCapabilities()` | never settles | answered (I.K.E.'s passkey answers) | answered |
| `PaymentRequest`, `OTPCredential`, `USB`, `EyeDropper`, `DocumentPictureInPicture`, `BackgroundFetchManager` | absent | absent | present |
| `window.chrome` | `{runtime}` | `{runtime}` (deleted on Google's pages) | absent in the headless test build |
| permissions `persistent-storage`, `storage-access`, `payment-handler`, `background-sync`, `idle-detection`, `midi`, `screen-wake-lock` | denied | `prompt`/`granted` for the first two, denied for the rest | prompt |
| Permissions-Policy features `payment`, `usb` | "Unrecognized feature" in the console (Turnstile's frame sends them) | same | recognised |

**Correction (experimental branch,
[web-compat-deep-2026-12-results.md](web-compat-deep-2026-12-results.md)
section 3):** "never settles" above is wrong: the 6-second window was shorter
than Chromium's random delay before a failure is reported (4 to 52 s
measured). In Qt WebEngine a FedCM sign-in never gives a token: with a working
provider it is rejected at once (no account chooser), otherwise after that
delay. The conclusion of C5 and N2 stands.

Google's sign-in library (`accounts.google.com/gsi/client`, read on
2026-12-06) starts FedCM calls ("Starting FedCM call. Mode: ...") whenever
`"IdentityCredential" in window` and the Chromium version is 123 or later.
In Qt the call never returns, so the library never falls back.

### 5.4 Canvas and WebGL

| Program | canvas: exports equal / reads equal / read written back = export | WebGL renderer (`--ignore-gpu-blocklist`, test only) |
|---|---|---|
| bare Qt, I.K.E. Off, Compatibility | = / = / = | the real one (here ANGLE llvmpipe), 35 extensions |
| I.K.E. Balanced | = / = / ≠ | a common card of the same vendor ("Mesa Intel Xe" here), 32 extensions |
| I.K.E. Kontrol, Maximum | = / = / ≠ | `WEBGL_debug_renderer_info` absent, 22 extensions |

Cloudflare's own troubleshooter (browser-compat.turnstile.workers.dev,
v1.3.4) gave the same verdict to bare Qt and to I.K.E. at every level:
"No interference detected" without WebGL; with WebGL, "Graphics Information
Appears Fake" for bare Qt and Balanced (its rule flags every renderer name
containing "Mesa", which is every Intel or AMD card on Linux with the open
drivers, real Chrome included), "No interference" at Kontrol and Maximum. Its
canvas test (three exports compared) passes at every level. Its Turnstile
status stayed "loading" for every program alike (data centre).

### 5.5 Turnstile mechanics

`pages/turnstile.html` with Cloudflare's documented test sitekeys, on
localhost: "always passes" gave its token, "always blocks" error 600010,
"forces interactive" showed its checkbox (not clicked), in bare Qt and in
I.K.E. at Off, Compatibility, Balanced, Kontrol and Maximum alike. The
Turnstile frame's Trusted Types and worker fix of 1.1.32 (#233) holds.

### 5.6 WhatsApp Web, Telegram Web (public pages, real network)

| Program | WhatsApp | Telegram K | Telegram A |
|---|---|---|---|
| bare Qt | "WhatsApp works with Google Chrome 100+ ... update Chrome" (the `QtWebEngine/` word) | QR page | QR page |
| I.K.E. Balanced, Kontrol | sign-in page ("Scan to log in") | QR page | QR page |
| I.K.E. Maximum | sign-in page | **empty** (shared and service workers refused, by design) | page without its buttons yet |

## 6. Classification (phase 4)

| # | Problem | Class | Evidence | Status |
|---|---|---|---|---|
| C1 | Google: Firefox User-Agent with Chromium client hints (8 naming Chromium 140, 3 empty) in the same requests | 1 I.K.E. + 4 identification | 5.1, measured | **confirmed** |
| C2 | Google: Firefox in the page, Blink in every trait, Chrome 140 + uaData in the page's workers | 1 + 4 | 5.2, measured | **confirmed** |
| C3 | Google's policy forbids another browser's UA and rewritten headers on accounts.google.com | 5 remote | Google Developers Blog, 2020-08-28 | confirmed (text) |
| C4 | Google's decision is risk-based and intermittent (address, cookies, history) | 5 + 6 | qutebrowser v3.7.0 ("wildly inconsistent"), QTBUG-79703, WebKit 240041 | probable |
| C5 | FedCM never settles: "Sign in with Google" (One Tap, FedCM buttons) on other sites waits for ever | 2 Qt | 5.3, measured; GIS source | **confirmed** (mechanism); effect on a given site: probable |
| C6 | Engine age: Chromium 140 vs Chrome 158 (TLS, APIs, CSS, JS); Qt-only gaps; system ICU | 2 Qt | engine-privacy-study.md, 5.3 | confirmed, not fixable by I.K.E. |
| C7 | `setAllClientHintsEnabled(false)` changes nothing; no per-request header removal; client hints of shared/service workers not the profile's | 2 Qt | 5.1; QTBUG-140444 | confirmed |
| C8 | `getClientCapabilities()` never settles | 2 Qt (already worked around) | QTBUG-149575, 5.3 | confirmed, handled |
| C9 | Cloudflare loops on some sites | 5 remote + 2 Qt; 3 not shown | 5.4, 5.5; Cloudflare's docs ("embedded" and "heavily modified" engines: limited support); Falkon too | **undetermined** (7) for I.K.E.'s share: owner's tests |
| C10 | Balanced and up: a canvas read written back exports differently from a direct export | 3 protection | 5.4 | confirmed; effect on scoring unknown |
| C11 | Kontrol and Maximum: `WEBGL_debug_renderer_info` absent, generic WebGL | 3 protection | 5.4 | confirmed; Cloudflare's troubleshooter does not flag it |
| C12 | Telegram K empty, WhatsApp after sign-in likely broken at Maximum | 3 protection (by decision) | 5.6, web-compat-2026-11.md | confirmed, bar already offers Kontrol |
| C13 | WhatsApp refuses `QtWebEngine/` | 4 (bare Qt only) | 5.6 | handled by I.K.E. since 1.1.14 |
| C14 | AI Studio's API keys, Cloud console errors | 7 | need an account; all requests stay on Google's domains (no list, cookie or worker block in the code paths read) | undetermined: owner's tests after C1 |
| C15 | Firefox estimate falls behind (14-day releases) | 1 | Mozilla product-details | confirmed (moot if C1 is fixed) |

Excluded as causes (with the reason): third-party cookie blocking (Google's
flows stay on Google's domains, exempted since 1.1.27); HTTP/3 (QUIC is on,
and Cloudflare counts h2 and h3 together); the Dark Engine (not involved in
the November campaign either); process model (site-per-process is what
Turnstile needs); Turnstile's worker and Trusted Types path (5.5);
per-export canvas noise (gone since 1.1.30; 5.4); WhatsApp's version check
(I.K.E.'s UA passes it, 5.6); Private Access Tokens (Cloudflare: a 401 there
is expected and not a block).

## 7. Structural limits of Qt WebEngine (what no application can fix)

1. The Chromium generation: Qt WebEngine 6.140 is Chromium 140 with
   backported security fixes (157); its TLS handshake, HTTP/2 settings, JS
   built-ins and CSS are 140's. Claiming a newer Chrome is caught
   (engine-privacy-study.md section 4); only a Qt WebEngine update helps.
2. APIs compiled out or without a browser side: Payment Request, WebUSB,
   WebOTP, EyeDropper, Document PiP, Background Fetch, speech recognition,
   built-in AI; FedCM present but without its browser side.
3. Request headers can be set but never removed
   (`QWebEngineUrlRequestInfo::setHttpHeader` only); low-entropy client hints
   cannot be disabled, and `setAllClientHintsEnabled(false)` does not stop the
   others on 6.140.
4. Shared and service workers get the engine's default client hints, not the
   profile's (QTBUG-140444); no page script can run in them.
5. WebAuthn: security keys only; `getClientCapabilities()` hangs
   (QTBUG-149575); no platform or phone passkeys (QTBUG-148073).
6. Arch builds it with the system ICU (other `Intl` lists than Chromium's).

## 8. What other projects do (phase 2)

| Project | Google | Cloudflare / WhatsApp |
|---|---|---|
| qutebrowser (main, 2026-12) | Firefox UA **only on `accounts.google.com/*`** (quirk `ua-google`, Firefox 149), the engine's Chromium elsewhere; changelog v3.7.0 (2026-04-03): "unclear if this will fix the issue as the behavior is wildly inconsistent"; v3.6.0 worked around QTBUG-140515 (per-domain UA lost on redirects, fixed in Qt 6.10.1) | v3.5.0 (2025-04): default UA without `QtWebEngine/`, `ua-whatsapp` removed ("masquerade as Chromium instead of the constant pointless fight"); `js-whatsapp-web` quirk unregisters the service worker on the "update Chrome" page; #7208: Turnstile fails in single-process mode |
| Falkon | no automatic per-site UA; bug 415467 fixed by a newer Firefox preset (2022), bug 434238 still open; 25.08: presets incl. a Chrome one that follows the engine | bug 497657 (Cloudflare) closed unmaintained |
| Konqueror | bug 490013 (Google sign-in) open, no reply; changing identification for accounts.google.com reported not to help | bug 453607: WhatsApp thinks Chrome is too old |
| Qt | QTBUG-79703 (Qt developer, 2020: Google blocks embedded Chromium "kind of random"); QTBUG-130897 (Cloudflare loop) closed out of scope; QTBUG-107451 fixed in 6.5 (client hints, Accept-Language) | |
| Brave | its farbling is deterministic per site and session (like I.K.E. since 1.1.30); Brave #45608 "fixed-by-website" | |
| Firefox | RFP breaks Turnstile (bug 2036440), FPP does not | |
| Cromite (Chromium fork with canvas/audio/text noise) | | #2365: Turnstile passes only with its noise off |
| Small QtWebEngine/Electron projects, Sep-Nov 2026 (weak sources) | a Firefox UA on Chromium refused; the engine's untouched, consistent identity passed (Eclipse #69, Moon-Browser #25, vibeconf #499, Obsidian forum) | |

Google's own rules (Google Developers Blog, 2020-08-28, "Guidance to
developers affected by our effort to block less secure browsers"): the browser
"must not proxy or alter the network communication", "must not ... rewrite
HTTP headers", "must identify itself clearly in the User-Agent when connecting
to accounts.google.com" and "must not use another browser's User-Agent
string, such as Chrome or Firefox on that host"; "modern browsers with
security updates will continue to be supported". Google's help page
(support.google.com/accounts/answer/7675428) adds that sign-ins may be
stopped for browsers "embedded in a different application" or "controlled
through software automation", and that "some old browser versions might not
be supported". Cloudflare
(developers.cloudflare.com/cloudflare-challenges/reference/supported-browsers):
"custom or heavily modified browser engines and embedded browsers" have
limited support; privacy extensions, "fingerprinting protection, or canvas
blockers can interfere"; in WebViews it asks for "a consistent User Agent
throughout the session". Cloudflare's Browser Developer Program (2025)
offers a channel to browsers with incomplete Web APIs, under an agreement.

## 9. Solutions (phase 5)

### 9.1 Recommended: the I.K.E. Native Compatibility Layer, three native steps

**N1. One identity everywhere: the engine's own, on Google too.** Remove the
Firefox identity (header, emptied hints, `firefoxIdentity`, the Firefox
passkey answers, `firefox_major`): Google's pages, sign-in and workers then
see exactly what every other site sees, Chrome 140 on Linux without
`QtWebEngine/`, with the engine's consistent client hints (full version
reduced at Kontrol and Maximum as today), in every realm.

- Native: no new code, about 80 lines and one test file's assertions
  removed; the profile's identity (`_identity`) already does the rest.
- Protections: unchanged at every level (Google keeps the user's level, its
  lists, noise, cookies; Maximum unchanged).
- Privacy: better. "Firefox on Blink" is near-unique to I.K.E.; Chrome 140
  on Linux is what every Qt WebEngine browser that hides `QtWebEngine/`
  presents (qutebrowser's default since 2025).
- Cost: less work per Google request (no header rewrite) and per Google
  frame (no getters): negative, not measurable on its own.
- Risk: Google may still refuse an engine 18 versions old or "embedded"
  (C4, C6). That is why N1 is tested by the owner before (section 12, test
  G) with the existing setting: "Make sign-in with Google, Microsoft and
  Apple accounts work" **off** gives exactly N1's identity on Google today
  (measured, 5.1 and 5.2), without changing code.
- Variants to compare in the same manual test, if plain N1 is not enough:
  N1b, the engine's untouched User-Agent (with `QtWebEngine/6.140.0`, as
  Google's policy asks a browser to "identify itself clearly") **only on
  accounts.google.com**, the reference browser `bare_qt.py --manual` gives
  it; N1c, qutebrowser's model (Firefox on accounts.google.com only): not
  recommended, it keeps C1 on the sign-in page, and qutebrowser itself calls
  the result "wildly inconsistent".

**N2. FedCM off in the engine.** Add `FedCm` to the blink features I.K.E.
already switches off (`PRIVACY_OFF_BLINK` in `ike/app.py`), at every level.

- Effect: `IdentityCredential` disappears, Google's library takes its
  classic popup/redirect flow, as in Firefox; a FedCM call rejects instead of
  hanging (5.3).
- Fingerprint: one API fewer than Chromium 140, of the same kind as Qt's
  other gaps; Firefox and Safari have no FedCM either.
- Cost: none (a switch read at start). Privacy: FedCM is Google's own
  sign-in channel inside the browser; removing a channel that does not
  work removes nothing the user had.
- Maintenance: when a future Qt WebEngine gives FedCM a browser side, the
  switch is taken out; a test that a FedCM call settles catches either case.

**N3. Report to Qt (upstream, no change in I.K.E.).** With the bare Qt
reproducers of `study/web-compat-deep/` (no I.K.E. involved):

1. FedCM: `navigator.credentials.get({identity})` never settles; Qt should
   disable FedCm by default until it has a browser side (new report).
2. `QWebEngineClientHints::setAllClientHintsEnabled(false)` does not stop
   the `Sec-CH-UA*` headers on 6.140 (new report, after re-reading the
   documented semantics in the 6.140 docs).
3. A way to remove a header from a request
   (`QWebEngineUrlRequestInfo`), and client hints of shared and service
   workers (comment on QTBUG-140444 with the measurement).
4. Permission states: seven `denied` where Chromium says `prompt` (new
   report, low priority); `getClientCapabilities` (comment on QTBUG-149575).

### 9.2 Possible, for the owner's decision after the manual tests

- **P1. Canvas read written back (C10).** Make the per-site noise idempotent
  (a pixel already carrying the noise is not changed again), so that a read
  written back exports the same picture. Changes protected code
  (`fingerprint.js`); only if the Cloudflare tests (section 12, test C) show
  that Balanced fails where Compatibility passes.
- **P2. `WEBGL_debug_renderer_info` at Kontrol and Maximum (C11).** Expose
  the extension with the common identity instead of removing it, as Chrome
  always has it; same condition as P1 (Kontrol/Maximum failing where
  Balanced passes). Not needed according to Cloudflare's troubleshooter.
- **P3. Cloudflare Browser Developer Program.** A channel to report
  I.K.E.'s failures to Cloudflare; it needs an agreement signed by the
  owner (Cromite's maintainer declined an NDA). The owner's call.

### 9.3 Rejected

| Idea | Why not |
|---|---|
| A better Firefox (more JS overrides, a "Firefox" in workers) | impossible to make consistent: headers that cannot be removed, worker realms, TLS/HTTP2 (5.2, section 7); it adds code to every Google frame |
| Claiming a newer Chrome (158) | caught by TLS, APIs, CSS (engine-privacy-study.md section 4); vibeconf's report: Meet refused a version ahead of the engine |
| `window.chrome.loadTimes/csi/app` emulation | simulates an obsolete API; rejected in engine-privacy-study.md, nothing new |
| Lowering protections on Google, Cloudflare or chat sites automatically, a list of exempted sites, Maximum off for a domain | forbidden by the constraints of this study and by ROADMAP.md |
| Per-site quirk scripts (WhatsApp service-worker reset, ...) | not needed (5.6), and a list of sites |
| `--disable-features=WebAuth` | breaks security keys; the passkey answers of 1.1.32 already avoid the hang |
| A different engine | out of scope |

## 10. Risks

| Step | Security | Privacy | Compatibility |
|---|---|---|---|
| N1 | none (no protection changed; less header rewriting) | better (no rare identity); Google sees Chrome 140 Linux like every site | Google could keep refusing for C4/C6, as today; Firefox-only code paths of Google's apps no longer served to a Blink engine (fewer odd bugs) |
| N2 | none | neutral to better | a site that requires FedCM with no fallback would stop instead of hanging; none known (Google's library has its fallback) |
| N3 | none | none | none |
| P1, P2 | none | small loss of protection to weigh (P2 gives a stable value that was absent) | possibly fewer Cloudflare loops; unproven |

## 11. Performance

N1 removes per-request work on Google's pages (a host check and four
header writes per request) and a getter installation in every Google frame;
N2 is a start-up switch. Expected: no measurable change in start-up, memory or
page loads; if anything, less work. To confirm on the branch that would carry
them: `tests/measure_perf.py` on a Google-like local page before and after
(the identity comparison of this study already runs both variants).

## 12. Manual tests for the owner (needed; nothing here can replace them)

Rules: the owner's own accounts, by hand, at most a few sign-ins a day per
account, over at least three days and two networks if possible (home,
phone hotspot). A single success proves nothing; note every attempt in the
table below. Close the program between attempts. No CAPTCHA is "solved" by
any tool.

| Date and time | Network | Program and level | Profile (new / used / signed in before) | Service and step | Result (exact message) |
|---|---|---|---|---|---|

**Test G (Google sign-in, Gmail, AI Studio, Cloud console).** Programs, in
a different order each day:
1. I.K.E. as it is (Balanced) - today's behaviour;
2. I.K.E. with Settings → "Make sign-in with Google, Microsoft and Apple
   accounts work" **off** (= N1's identity) at Balanced, then at Maximum;
3. as 2, started with `QTWEBENGINE_CHROMIUM_FLAGS=--disable-blink-features=FedCm ike-browser`
   (= N1 + N2);
4. the reference: `BARE_PROFILE=$HOME/.cache/ike-study-bare python3 study/web-compat-deep/bare_qt.py --manual https://accounts.google.com/`
   (bare Qt, its own profile);
5. Falkon (default settings), Chromium, Firefox.

For each: new profile once, then the same profile on the next days. Steps:
open accounts.google.com, type the e-mail address, note the message
("Couldn't sign you in ... not secure" or the password page); finish the
sign-in only where it goes on; open Gmail; on AI Studio open "Get API key"
and only look whether the list loads (no key created); open
console.cloud.google.com and note errors. Also "Sign in with Google" on
dash.cloudflare.com/login with 1, 2 and 3 (does the Google window open?).

**Test C (Cloudflare).** In each program of test G and at Compatibility,
Balanced, Kontrol and Maximum: open https://browser-compat.turnstile.workers.dev/
and note "Privacy Tools" and "Turnstile Status" after 30 s; then
dash.cloudflare.com/login and one site that usually shows "Verify you are
human" (note whether it passes without a click, after a click, or loops).
If Balanced loops where Compatibility passes, P1 is worth trying; if
Kontrol/Maximum loop where Balanced passes, P2.

**Test W (WhatsApp, Telegram).** At Balanced, Kontrol and Maximum, signed
in: does the chat list appear, do messages arrive after a restart, do
notifications come? At Maximum, use the bar's "Use Kontrol on this site" and
note whether it then works.

I.K.E.'s own diagnosis (the shield's panel, "what was blocked on this page")
should be copied into the notes for every failure.

## 13. Proposed regression tests (to write with N1/N2, if approved)

1. Identity consistency (local server answering with Google's `Accept-CH`,
   as `run_identity.py`): for Google's names and an ordinary site, at every
   level, the `User-Agent` family is the same in the document, sub-resource,
   worker-script and service-worker requests and in `navigator.userAgent` of
   the page and of every worker; no `Sec-CH-UA*` header is sent empty; the
   high-entropy hints name the same brand and major version as the UA. (It
   replaces the Firefox assertions of `tests/test_google_firefox.py`, which
   only the owner can approve changing.)
2. FedCM: at every level a `navigator.credentials.get({identity})` call
   settles within 20 s and `IdentityCredential` is absent.
3. Turnstile mechanics with Cloudflare's test sitekeys at every level
   (needs the network: a weekly informational run, not a gate).
4. The canvas round trip, informational, until P1 is decided.

## 14. Sustainability through AUTOMAT

N1 removes the only part of the identity that needed a calendar estimate
(the Firefox version, already drifting) and keeps the identity that follows
the engine by itself (`chromever.engine_major()`), so every Qt WebEngine
update keeps I.K.E. consistent without anyone touching it. N2 is one name in
an existing list; if a Qt update renames or removes the feature, test 2
fails and says so, which an AI repair can handle under AUTOMAT's rules (the
switch list is browser code, not tier B). The tests of section 13 are tier
B: written by a person, as every test. The upstream reports (N3) are a
person's task; their outcome reaches I.K.E. through Arch's `qt6-webengine`
updates, which the weekly Arch runs already test.

## 15. Implementation order (proposal)

1. The owner's manual tests G, C and W (section 12) with today's settings
   and the environment switch: a few days.
2. If test G (variant 2 or 3) is no worse than today: N1 and N2 together on
   their own branch, with the tests 1 and 2 of section 13, measured before
   and after; the setting's text "Make sign-in ... work" brought in line
   with what it then does (Microsoft and Apple sign-in pages at
   Compatibility); CHANGELOG and README updated.
3. The Qt reports of N3.
4. P1/P2 only if test C points at them.
