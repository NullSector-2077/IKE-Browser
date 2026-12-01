# I.K.E. after 1.1.36 — inventory, comparison, gaps and the work done

The owner's brief of 2026-11-30 asks to bring I.K.E. closer to Chrome,
Chromium, Brave, Firefox, LibreWolf, Mullvad Browser, Tor Browser and
Falkon where that is feasible, safe and measurable, without weakening any
protection and without undoing 1.1.36's optimisations. This report is the
programme's technical record; `PROGRESS.md` is its running log.

Marks used below: **[M]** measured in this programme (method and numbers in
the section named); **[D]** measured or verified by an earlier study of the
project (the document named); **[S]** read in the source of the component
named (version given); **[V]** the other browser's documented design, not
measured here.

## Sintesi per il proprietario (italiano)

- **Base di partenza**: la 1.1.36 com'è su `main` (verificata). Le
  ottimizzazioni di oggi (allocatore, restituzione della memoria, perdite delle
  animazioni, profilo dei font, indice degli scriptlet, filtri cosmetici, font
  negli iframe, avvio dell'antifingerprinting, cache delle impostazioni,
  animazione della nuova scheda, controlli e rimozione del Dark Engine) sono
  intatte: nessuna è stata toccata.
- **Tre lacune reali trovate e chiuse**, ognuna con test che falliscono sulla
  1.1.36 e passano ora, in tre PR separate:
  1. **Cache HTTP condivisa tra siti** (privacy): un file di un tracciatore
     salvato in cache sotto un sito veniva riusato sotto un altro, a ogni
     livello. Chrome, Firefox e Brave la separano; Qt la lascia spenta. Ora è
     separata (due interruttori nativi del motore, nessuno script).
  2. **Sospensione delle schede che perdeva dati**: dopo 60 minuti una scheda
     veniva scaricata anche con un messaggio scritto a metà in un editor (tipo
     webmail: il testo spariva) o con una finestra di accesso aperta da lei.
     Ora resta viva in quei casi, le altre si sospendono come prima; sotto
     pressione di memoria si legge anche la pressione reale del kernel.
     Revisione indipendente di Fable: ha trovato un difetto grave (le schede
     aperte col tasto centrale non si sarebbero più sospese), misurato e
     corretto.
  3. **Download**: i pacchetti Arch (`pacman -U`), Flatpak, Snap, script KDE
     e altri ora chiedono conferma come i programmi, se vengono da siti mai
     visitati o segnalati.
- **Già coperto da Qt WebEngine** (misurato): cookie partizionati, localStorage,
  IndexedDB, Cache API, service e shared worker, BroadcastChannel e
  connessioni separati per sito; cookie di terze parti bloccati da Balanced.
- **Benchmark** (stessa macchina dell'audit, senza scheda grafica):
  Speedometer: I.K.E. a ogni livello ≈ Falkon (stesso motore); Chromium 158
  ≈ 40 % e Firefox 161 ≈ 50 % più veloci — è il motore di Qt (Chromium 140),
  non il codice di I.K.E. Memoria con 20 schede: I.K.E. Balanced 1,33 GB,
  Falkon 1,17, Firefox 1,04, Chromium 0,99; **Maximum 1,71 GB**: è la lacuna
  di memoria più grande (le maschere dei font per ogni documento).
- **Dove migliorare** (sezione 9): la memoria di Maximum; misure su un computer vero
  (GPU, ECH, Certificate Transparency); i download interni di I.K.E. tramite
  Qt; la tua decisione sui cookie partizionati (CHIPS); Brave, LibreWolf,
  Mullvad e Tor nei prossimi benchmark.
- **consent.js**: lasciato a te, come hai chiesto.

## 1. Starting point

- `main` at `2acc6a5` (2026-11-30), version 1.1.36, verified: CHANGELOG's
  1.1.36 block, `docs/review/performance-audit-1.1.35/` (the audit and the
  open points R-K1, R-EPL1, R-UI1 done, R-PV1 left), ROADMAP's status.
- 1.1.36's optimisations, to be preserved: R-M1 (glibc `mmap` threshold in
  `ike_boot.py`) and R-M2 (memory given back), R-L1 (animation leak), R-L2
  (font check's profile), R-SC1 (scriptlet index), R-C1 (cosmetic filters
  once), R-K1 (font masks in frames), R-EPL1 (fingerprint.js setup), R-UI1
  (Settings cache), R-NT2 (new tab light at rest), R-DE1 / R-DE2 (Dark
  Engine checks and removal). None of the files that hold them is changed by
  this programme except `ike/app.py`, in two unrelated places (the engine's
  feature list and the memory-pressure check).
- Measuring environment: the 1.1.35 audit's (`scripts/env/README.md`): 4
  vCPU Xeon @ 2.1 GHz, 16 GB, **no graphics card** (Mesa llvmpipe), Arch
  Linux chroot with qt6-webengine 6.140.0 (Chromium 140.0.7339.264 with
  backports), PyQt6 6.12.1, Python 3.14.10, KWin 6.8.3 Wayland (virtual
  2560×1440), Chromium 158, Firefox 161, Falkon 26.08. No result here stands
  for hardware acceleration.

## 2. Inventory: what I.K.E. already has

(From README.md, docs/SECURITY.md and the studies in docs/review/, checked
against the code where a row says so.)

| Area | I.K.E. 1.1.36 | Where |
|---|---|---|
| Engine | Qt WebEngine from Arch (Chromium 140 + Chrome security backports up to 157) | docs/SECURITY.md |
| Renderer sandbox | Chromium's (namespaces + seccomp); never turned off by I.K.E.; unsafe switches dropped | `ike/app.py` `UNSAFE_SWITCHES` |
| Site Isolation | on (`--site-per-process`; Qt leaves it off) | `ike/app.py` |
| Protection levels | Off, Compatibility, Balanced, Kontrol, Maximum, per site | `ike/shields.py` |
| Content blocking | adblock-rust 0.13.6 (Brave's engine), 12 lists, uBO scriptlets, cosmetic filters | `ike/blocker.py`, `ike/scriptlets.py` |
| Cookie banners | refusal + hiding (`consent.js`, lists) | owner's work in progress |
| Tracking links | Brave's debounce list, AMP to publisher, URL parameters | `ike/debounce.py` |
| Bounce tracking | cleanup of redirect-only sites after 30 s | `ike/bounce.py` |
| Third-party cookies | blocked from Balanced up (cookie filter; also blocks third-party storage, measured [M]) | `ike/shields.py` |
| Partitioning | connections, HTTP/3 and Alt-Svc per top-level site (1.1.30); storage partitioning inherited [M] | `ike/app.py` `PRIVACY_FEATURES` |
| HTTPS | automatic HTTPS for top-level pages | `ike/shields.py` |
| Home network | I.K.E.'s address check + the engine's Local Network Access (also DNS rebinding) | docs/SECURITY.md |
| Fingerprinting | EPL (fingerprint.js: per-site noise, common values at Kontrol/Maximum, workers) + NPL (engine fonts, memory) | docs/review/npl-*.md |
| Advertising APIs | Attribution Reporting and Topics off | `ike/app.py` |
| Phishing / malware | Phishing URL Blocklist, Malicious URL Blocklist (local), Sosia lookalike warning | `ike/lookalike.py` |
| Downloads | executables from unknown/listed sites ask; mixed downloads stopped | `ike/safedownload.py` |
| Passwords | AES-256-GCM vault, scrypt (N=2^17), auto-lock, fill on click, HIBP k-anonymity (opt-in), FIDO2 passkeys | `ike/passwords.py` |
| Privacy of I.K.E.'s own traffic | listed services only, no telemetry | README "External services" |
| Memory | glibc tuning (1.1.36), tab suspension after 60 min, memory-pressure suspension, per-site limits, battery saver | `ike/app.py`, `ike/resources.py`, `ike/battery.py` |
| Dark mode | I.K.E. Dark Engine, or Chromium's own | docs/DARK-ENGINE.md |
| Updates | signed (Ed25519), staged, expiring; AUTOMAT maintenance | docs/UPDATES.md, docs/MAINTENANCE.md |

## 3. Comparison matrix

Rows where I.K.E.'s state changed in this programme are marked ★.

| Protection / feature | I.K.E. 1.1.36 | I.K.E. after this work | Chrome / Chromium [V] | Brave [V] | Firefox [V] | LibreWolf / Mullvad / Tor [V] | Falkon [V] |
|---|---|---|---|---|---|---|---|
| Renderer sandbox | yes | yes | yes | yes | yes (own) | yes | yes (Qt) |
| Site Isolation | yes | yes | yes | yes | Fission | Fission | no (Qt default) |
| Separate GPU / network processes | no (Qt runs them in the browser process) [D] | no — Qt limit | yes | yes | yes | yes | no |
| Third-party cookies | blocked ≥ Balanced | same | allowed (default) | blocked | Total Cookie Protection (partitioned) | partitioned / blocked | allowed |
| Partitioned cookies (CHIPS) | blocked ≥ Balanced, partitioned at Off [M] | same | yes | yes | yes | yes | ? |
| Storage (localStorage, IndexedDB, Cache API) of third parties | partitioned at Off, blocked ≥ Balanced [M] | same | partitioned | partitioned + ephemeral | partitioned | partitioned | ? |
| Service and shared workers of third parties | partitioned [M]; refused at Maximum | same | partitioned | partitioned | partitioned | partitioned | ? |
| BroadcastChannel | partitioned [M] | same | partitioned | partitioned | partitioned | partitioned | ? |
| ★ HTTP cache | **shared between sites** [M] | **partitioned** [M] | partitioned | partitioned | partitioned | partitioned | shared (Qt default) |
| ★ Compiled-script (code) cache | shared [S] | partitioned [S] | partitioned | partitioned | partitioned | partitioned | shared |
| Connections, HTTP/3, Alt-Svc | partitioned (1.1.30) [M] | same | partitioned | partitioned | partitioned | partitioned | shared |
| Bounce tracking | cleanup (ike/bounce.py) | same | yes (bounce tracking mitigation) | debounce + unlinkable bouncing | bounce tracking protection | yes | no |
| Tracking parameters | debounce list | same | no | yes | query stripping (strict) | yes | no |
| Content blocker | adblock-rust + uBO lists and scriptlets | same | no (MV3 extensions) | adblock-rust | ETP lists (+uBO add-on) | uBO built in | AdBlock (simple) |
| Fingerprinting | per-site noise + common values | same | none | per-site farbling | FPP / RFP (Tor: uniformity) | RFP, letterboxing | none |
| Certificate revocation | none (no CRLSet) [D] | same — Qt limit | CRLSet | CRLSet | OCSP / CRLite | OCSP / CRLite | none |
| HSTS preload | not applied by the engine [D]; automatic HTTPS for pages | same | yes | yes | yes | yes | ? |
| Safe Browsing | local lists only (no remote lookups) | same | Google Safe Browsing | proxied Safe Browsing | Safe Browsing (local hash lists) | off (LibreWolf) | no |
| ★ Tab discarding | after 60 min, without the engine's safety rules [M] | engine's rules made usable + typed-text check + PSI pressure [M] | Memory Saver (protects forms, audio, capture) | as Chrome | unloads tabs on low memory | as Firefox | no |
| Password manager | AES-256-GCM vault, local | same | Google Password Manager | own | own (Lockwise), primary password | same | KWallet |
| Telemetry | none | none | yes | opt-in parts | yes (opt-out) | none | none |

## 4. Gaps confirmed, and gaps already covered by Qt WebEngine

### 4.1 Storage Protection — measured [M]

Method: `scripts/storage/` (HTTPS server for `a.test`, `b.test` and the third
party `t.test` on one port through the engine's resolver rules, a
throw-away CA in the test profile's NSS database). `a.test` and `b.test`
embed a frame of `t.test`: the frame writes every kind of storage under
`a.test`, reads under `b.test`; `t.test` is then opened as a site of its
own, and `a.test` again (the control). Three levels (Off, Balanced,
Maximum), real I.K.E. on qt6-webengine 6.140.0.

| What | Off (engine's own behaviour) | Balanced / Kontrol | Maximum |
|---|---|---|---|
| Unpartitioned third-party cookie | shared between sites (as Chrome by default) | blocked | blocked |
| Partitioned cookie (CHIPS) | partitioned (seen only under `a.test`) | blocked | blocked |
| localStorage, IndexedDB, Cache API | **partitioned** | blocked in third-party frames (SecurityError) | blocked |
| Service worker | partitioned (registered under `a.test`, absent under `b.test`) | partitioned | refused |
| Shared worker | partitioned (`b.test`'s frame did not meet `a.test`'s) | partitioned | refused |
| BroadcastChannel | partitioned (no message across) | partitioned | partitioned |
| Connections | partitioned (new TCP and TLS connection per top-level site; reused within `a.test`) | same | same |
| **HTTP cache** | **shared**: `b.test`'s frame and `t.test` itself got `a.test`'s cached copy (one request to the server for four contexts) | **shared** | **shared** |
| HTTP cache, top-level pages (two processes) | **shared**: `b.test`'s page got the copy cached by `a.test`'s page | **shared** | — |
| Storage Access API | present; `hasStorageAccess()` true at Off, false ≥ Balanced | | |

Cause [S]: in Qt's Chromium 140 (`qtwebengine-chromium`, branch
`140-based`, `net/base/features.cc`) `SplitCacheByNetworkIsolationKey` and
`SplitCodeCacheByNetworkIsolationKey` are `FEATURE_DISABLED_BY_DEFAULT`;
Chrome turns them on through its field-trial configuration, which Qt
WebEngine does not have, and Qt's own `web_engine_context.cpp` (6.140.0) does
not enable them. The same was true of `PartitionConnectionsByNetworkIsolationKey`,
which I.K.E. turned on in 1.1.30.

Fix ★ (`ike/app.py`, `PRIVACY_FEATURES`): both features on, at every level,
like the connections. After the fix [M]: four contexts, four fetches; the
second page of `a.test` still used `a.test`'s copy. Regression test:
`tests/test_storage_partitioning.py` (fails on 1.1.36 with `b.test` given
`a.test`'s copy, passes now), plus the flag test in
`tests/test_engine_privacy_129.py`. Cost: a file common to many sites (a
font, a library from a CDN) is downloaded once per site instead of once:
Chrome's own measurement when it shipped the change (2020) was a small rise
in cache misses [V]; not measured here.

Not measured (no local method): the DNS cache, TLS session tickets across
partitions (the server saw no resumption at all), HSTS state as a
supercookie, favicon cache.

### 4.2 Memory Engine — measured [M], source [S]

`QWebEnginePage.recommendedState` (Qt's `determineRecommendedState`,
`src/core/web_contents_adapter.cpp`, identical in v6.140.0 and `dev`) [S]:

- **Active** (never discard): visible, loading, recently audible, related to
  another open page (`GetRelatedActiveContentsCount() > 1`), DevTools,
  capturing camera / microphone / screen, crashed;
- **Frozen** (no discard): form interaction, PDF; and *every* Active page —
  the form and PDF rules are read only from Frozen;
- **Discarded** otherwise.
- `setLifecycleState(Discarded)` enforces none of this (from Active it
  refuses only a visible page or one with DevTools open).
- The value is cached, refreshed on visibility, loading, capture devices,
  DevTools and lifecycle changes only.

What 1.1.36 did: after 60 minutes (or under memory pressure, 3 tabs per
minute) it called `setLifecycleState(Discarded)` directly, with its own two
checks (sound, loading).

Measured on the real engine (`tests/test_tab_memory.py`, run on 1.1.36's
code and on the new code):

| Background tab | 1.1.36 | After the reload | New |
|---|---|---|---|
| text typed in a form's field | discarded | the engine restored the text | kept, running |
| text typed in an editor (`contenteditable`, as web mail), also after clicking elsewhere | discarded | **text lost** | kept, running |
| text typed in a field made by a script | discarded | **text lost** | kept, running |
| opener of a pop-up still open (`rel=opener`, `window.open`), and the pop-up | discarded | the pop-up's way back lost | kept |
| tab opened with the middle button, and the tab it came from | discarded | — | discarded, as before |
| plain page, never shown | discarded | — | discarded at once, as before |

Three engine facts found on the way [M]:

1. Qt's own form rule never fired: the engine kept advising "Discarded" for a
   page with typed, trusted input (Chromium's `FormInteractionTabHelper` is
   not fed in Qt).
2. Qt's "related" is wider than Chrome's: a tab opened with the middle button
   is started in its opener's site instance (`OpenURLFromTab` initialises the
   new page with the source's; web_contents_delegate_qt.cpp) [S], so the
   engine advised "Active" for the source and the new tab for as long as both
   were open (measured: the source page and its middle-click tab both
   "Active"; `target=_blank` and `noopener` tabs not related). Following the
   advice blindly would have kept every tab opened from a news front page
   running for ever: a regression against 1.1.36. Found by the independent
   review (Fable 5.2), measured before the fix.
3. Recommended "Frozen" for a PDF would make a simple implementation freeze
   and wake the page at every check.

The rules now (`ike/tabmemory.py`):

- typed text is I.K.E.'s own check: a listener in I.K.E.'s application world
  (unseen by the page; one `input` listener per document, at most 32
  elements remembered) notes the fields and editors the user really typed
  in, shadow roots included; when the user leaves a tab its frames (at most
  64) are asked once whether one of them still holds text that is not the
  page's own; also an editor in focus, or a visible text field changed
  before the listener was there. The answer stands until the user comes back
  (a hidden tab cannot be typed in). A tab never shown needs no question.
- a relation counts only if the pages can still use it: a page with
  `window.opener`, and the tab that opened it (I.K.E. records which tab
  opened which in `createWindow`). For a tab I.K.E. knows to be related
  otherwise, the engine's "Active" stands only for a capture (the site was
  allowed the camera or the microphone, or the user shared a screen from it)
  or a PDF (its address).
- a page the engine wants only frozen is left running until it is shown
  again (no freeze-and-wake every minute).

Real sites, nobody typing [M] (`scripts/memory/study_edits_realsites.py`,
the 57 sites of the 1.1.35 audit, each shown 7 s then left): a first rule
that also counted boxes, lists and sliders kept **10 of 57** tabs alive
(Wikipedia's and the Arch wiki's skin settings, selects set by scripts, a
range slider, reCAPTCHA's hidden text area). The shipped rule (text fields,
text areas and editors only, visible): **0 of 57**.

Memory pressure: 1.1.36 acted when less than 10 % of memory was available.
Kept, plus: less than 20 % **and** the kernel's pressure-stall information
`some avg10` ≥ 10 % (tasks really waiting for memory; with zram, CachyOS's
default, the available memory alone says little). Order under pressure: a tab
whose page process serves no other open tab first (unloading it frees the
whole process), then the one left alone longest, as before. The 60-minute
rule is unchanged.

Cost [M] (`scripts/memory/study_listener_cost.py`, 7 runs per start, three
starts of each copy alternated, medians): the first listener, on `input`
events, made 200,000 script-dispatched `input` events take ≈ 650 ms instead
of ≈ 335 ms (+1.6 µs per event, even though it returned at once for
untrusted events). Pages and their test suites send such events, so the
listener moved to what only a person does (keys, pasting, dropping, an input
method's text): then 359–376 ms against 334–381 ms for 1.1.36, and 300 frames
made and removed in 2.52–2.61 s against 2.64–2.71 s — no cost left above the
noise. The question when a tab is left: at most one short read-only script per
frame, once.

Review findings fixed: the middle-button relation (above), editors not in
focus, shadow roots, PDF freeze-and-wake, a page left frozen by an exception
(now restored in a `finally`), no new question to a frozen page (it cannot
answer: it is asked before I.K.E. freezes it), "Suspend inactive tabs now"
suspending a tab not yet asked a moment later and counting it. Left: a tab
moved to another workspace while shown is asked at its first check instead
of when left (one minute later).

### 4.3 Downloads — code read, gap closed [M by unit test]

`ike/safedownload.py` asks before a program or script from a site on the
lists or never visited, and stops mixed downloads. Its list of programs was
made for generic Linux and Windows names: on Arch it missed the one thing
`pacman -U` installs (an Arch package runs its install script as root),
Flatpak bundles and references (a reference adds a remote), Snaps, KWin
scripts and Plasma widgets, other shells' scripts, Perl and Ruby, and Windows
programs Wine opens (`.com`, `.scr`, `.vbs`, `.hta`). Added, by name and by
type; nothing else changes (same questions, same defaults); plain archives
(`.tar.zst`) and signatures (`.sig`) stay unasked. Chrome's own list of
dangerous types is wider [V]; I.K.E.'s asks only for programs from unknown or
listed sites, so the extra names cost no question on a known site.

Not done: comparing the declared type with the content (an ELF or a script
named `.pdf`): on Linux a file is not run by its content unless it is made
executable, and the desktop opens it by its name; no measurable gain.

### 4.4 Other areas of the brief — state, from the code and the earlier studies

| Area | State | Gap and what can be done | Source |
|---|---|---|---|
| Certificate revocation | not checked (no CRLSet in Qt) | Qt limit: no component updater; OCSP is off in Chromium on Linux by design. Possible only with an I.K.E.-side CRLSet fetch fed into the engine, which Qt has no API for. Left | [D] engine-privacy-study.md §10, [S] |
| HSTS preload | not applied by Chromium 140's static list | I.K.E.'s automatic HTTPS covers top-level pages; sub-resources of plain-http pages are the gap | [D] |
| Certificate Transparency | not measurable here (the test host's certificate expired; the container's proxy terminates TLS) | measure on a real computer | [D] |
| ECH | Chromium 140 supports ECH with DNS HTTPS records [V]; not measurable here (TLS-terminating proxy) | measure on a real computer, with and without DoH | — |
| Mixed content | blocked by the engine; mixed downloads stopped by I.K.E. | — | [D] |
| DNS rebinding, home network | the engine's Local Network Access + I.K.E.'s address check | WebSocket to a public name that points home only warned (Chromium 140); behind a proxy only I.K.E.'s check | [D] SECURITY.md |
| WebRTC IP leaks | public interfaces only | — | [D] |
| Password vault | AES-256-GCM, scrypt N=2^17 r=8 p=1 (≈ 128 MiB), random salt and nonce, parameter allow-list, auto-lock | comparable with the best desktop managers [V]. A Rust component to wipe the key: rejected for now — the entries themselves are Python strings that cannot be wiped either, so wiping the key alone would not shorten the time secrets stay in memory | `ike/passwords.py` |
| I.K.E.'s own connections | the listed services only, no cookies (urllib), the pages' User-Agent | their TLS fingerprint is Python's, not Chromium's: the list hosts can tell I.K.E.'s downloads apart (no personal data in them). Moving them to Qt's network stack was already an open point of the 1.0.3 audit (also for Plasma's proxy settings) | [D] security-audit.md E |
| Phishing | local lists twice a day + Sosia | newly registered domains: no free, privacy-respecting local list was found that fits AUTOMAT's licence rules; left | — |
| Fingerprinting (EPL / NPL) | per-site noise, common values, NPL fonts and memory | the open points stay those of docs/review/npl-study.md and worker-guard-study.md (the owner's decisions); nothing changed here | [D] |
| AUTOMAT | the new code is in ordinary modules (`ike/tabmemory.py`, `ike/safedownload.py`) and in two lines of tier-A `ike/webview.py` / `ike/shields.py` and tier-B `ike/app.py`; no new dependency; the drill's data follows the moved code | — | `tools/fix-guard.py` |

## 5. Benchmarks

Same machine and method as the 1.1.35 audit (section 1; no graphics card:
nothing here stands for hardware acceleration). Each configuration started
with a fresh profile (I.K.E.: the template profile with the 12 filter lists),
configurations interleaved within each round, three rounds.

### 5.1 Speedometer 3.1 (local copy, `release/3.1`)

| Configuration | median | min–max | per round | against 1.1.36, per round |
|---|---|---|---|---|
| I.K.E. 1.1.36, Balanced | 9.19 | 8.97–9.65 | 8.97 9.19 9.65 | — |
| I.K.E. new, Balanced | 8.98 | 8.42–9.63 | 8.42 8.98 9.63 | −6.1 −2.3 −0.2 % |
| I.K.E. new, Off | 9.10 | 9.00–9.71 | 9.00 9.10 9.71 | +0.3 −1.0 +0.6 % |
| I.K.E. new, Kontrol | 8.85 | 8.81–9.58 | 8.85 8.81 9.58 | −1.3 −4.1 −0.7 % |
| I.K.E. new, Maximum | 9.21 | 9.00–9.34 | 9.00 9.21 9.34 | +0.3 +0.2 −3.2 % |
| I.K.E. new, Maximum + Dark Engine | 8.24 | 7.64–8.52 | 7.64 8.52 8.24 | −14.8 −7.3 −14.6 % |
| Chromium 158 (XWayland) | 12.80 | 11.80–13.20 | 11.80 13.20 12.80 | +31.5 +43.6 +32.6 % |
| Firefox 161 (XWayland) | 13.80 | 12.80–14.30 | 13.80 14.30 12.80 | +53.8 +55.6 +32.6 % |
| Falkon 26.08 (Qt WebEngine 6.140) | 9.16 | 8.48–9.77 | 9.16 9.77 8.48 | +2.1 +6.3 −12.1 % |

Reading:

- The run-to-run spread of one configuration is up to ±7 % here (Falkon
  8.48–9.77; every configuration was faster in round 3). The new Balanced
  against 1.1.36 (−2.3 % median, all three rounds below) is inside that
  spread and is not a demonstrated slowdown; Off, Kontrol and Maximum, which
  carry the same changes, are within ±1 % in median. The only change that
  could cost a page anything per event, the typed-text listener, was
  measured on its own (4.2) after its redesign: nothing left above the noise.
  These runs used its first design (`input` events); Speedometer dispatches
  far fewer than the 200,000 of the microbenchmark.
- I.K.E. at every protection level is where the Qt WebEngine browser
  without protections is (Falkon), as in the 1.1.35 audit: the protections
  cost little in Speedometer.
- The Dark Engine costs ≈ 10–15 % in Speedometer (the audit found −9.9 %).
- **Chromium 158 is ≈ 40 % and Firefox 161 ≈ 50 % faster than every Qt
  WebEngine browser.** That gap is the engine: Qt WebEngine 6.140 is
  Chromium 140 (with security backports), and Falkon, with no I.K.E. code at
  all, is in the same place. It is not closable by I.K.E. without a newer Qt
  WebEngine (it follows Arch's `qt6-webengine`). Two caveats: Chromium and
  Firefox ran on XWayland (on the virtual Wayland output their pages got no
  frames, PROGRESS.md), the Qt browsers on Wayland; and llvmpipe (no GPU).

Raw results: `raw/speedometer-results.jsonl`; harness: `scripts/bench/`.

### 5.2 Memory with 5 and 20 tabs

The audit's local pages (light, 120 images, 12,500 DOM elements, 30 frames,
20,000 CSS rules, 400 requests) in turn, every tab loaded (checked from the
server's log: 20 distinct tabs for every browser), proportional memory (PSS)
of the whole process tree after 45 s, median of 3 samples, 2 runs each
(`scripts/bench/runmem.sh`, raw `raw/mem/`).

| Browser | 5 tabs (MB) | 20 tabs (MB) | 20 tabs: browser process / pages' processes | processes (20 tabs) |
|---|---|---|---|---|
| Chromium 158 | 614 | 992 | 233 + GPU 101 + utility 47 / 590 | 30 |
| Firefox 161 | 785 | 1,035 (1,004–1,065) | one tree, 1,004 | 12 |
| Falkon (Qt WebEngine 6.140) | 757 | 1,170 | 516 / 619 | 25 |
| I.K.E. 1.1.36, Balanced | 833 | 1,348 (1,341–1,355) | 559 / 745 | 26 |
| I.K.E. new, Balanced | 833 | 1,326 (1,321–1,331) | 551 / 733 | 26 |
| I.K.E. new, Maximum | 957 | 1,706 | 571 / 1,103 | 25 |

Reading:

- The new code costs no memory: equal at 5 tabs, 22 MB lower at 20 tabs
  (two runs each, ranges apart; not claimed as a gain without more runs).
- Against Falkon (the same engine, no protection) I.K.E. Balanced costs ≈ 76
  MB at 5 tabs and ≈ 156 MB at 20 (≈ 6–8 MB per tab: the per-document
  protections, as the 1.1.35 audit found, E-2).
- **Maximum costs ≈ 380 MB more than Balanced at 20 tabs**, almost all in the
  pages' processes (1,103 against 733 MB): the font masks every document gets
  at Kontrol and Maximum (the audit's E-2 and R-K1: ≈ 5.6 MB per document).
  This is the largest memory gap of I.K.E. found here, and the first item of
  the memory roadmap (section 9).
- Chromium 158 holds 20 tabs in ≈ 1 GB, 180 MB less than Falkon with the same
  pages: a newer engine and Chrome's own allocator (PartitionAlloc), which Qt
  WebEngine does not use (the audit's E-1). Firefox is close to Chromium.

## 6. Solutions implemented

| # | Change | Files | Tests | State |
|---|---|---|---|---|
| S-1 | HTTP and code cache partitioned per site | `ike/app.py` | `tests/test_storage_partitioning.py`, `tests/test_engine_privacy_129.py` | PR #293 |
| S-2 | Memory Engine: safe suspension, PSI | `ike/tabmemory.py`, `ike/features.py`, `ike/resources.py`, `ike/window.py`, `ike/webview.py`, `ike/shields.py`, `ike/app.py`; AUTOMAT drill data | `tests/test_tab_memory.py` (4 tests, 2 on the real engine), `tests/test_resources.py`, `tests/test_fluidity.py`, `tests/test_automat_drill.py` | reviewed (Fable 5.2), findings fixed; PR #294 |
| S-3 | Downloads: Arch packages, Flatpak, Snap, KDE add-ons, other scripts asked like programs | `ike/safedownload.py` | `tests/test_safe_downloads.py` | PR #295 |

The report itself: PR #296. PR #288 (another session's 1.1.37 round) raises
the version: once it is merged, the lines of `CHANGELOG-1.1.37.md` go under
its heading.

## 7. Discarded or left, with the reason

| Idea | Why not (now) |
|---|---|
| consent.js (audit point C-4) | the owner's own work (2026-11-30); a draft was discarded unseen |
| Following `recommendedState` as it is | it keeps middle-button tabs and their source running for ever (measured, 4.2): a memory regression |
| A typed-text listener on `input` events | +1.6 µs per script-dispatched event (measured); replaced by keys, paste, drop, input method |
| Counting boxes, lists and sliders as typed text | 10 of 57 real sites kept alive with nobody typing (measured) |
| Ranking tabs by their memory size under pressure | no measurement that it helps more than "oldest first"; only "whole process first" kept |
| Wiping the vault key with a Rust component | the entries are Python strings that cannot be wiped either: no shorter exposure |
| Comparing a download's declared type with its content | on Linux a file runs by its name and permission, not its content: no measurable gain |
| Allowing partitioned cookies (CHIPS) from Balanced up | partitioned cookies cannot track across sites, and some embedded services need them, but it loosens a level's behaviour: the owner's decision, proposed in 9 |
| jemalloc, turning off the spare renderer | already rejected by the 1.1.35 audit (R-J1, R-SP1) |

## 9. Roadmap of what is still open

In priority order (security and privacy gain for the effort, then memory and
speed):

1. **Measure on a real computer** what this container cannot: Certificate
   Transparency, ECH (with and without DoH), WebRTC host candidates, the GPU
   path, scrolling and video, and Speedometer with a real GPU.
2. **I.K.E.'s own downloads through Qt's network stack** (open since the
   1.0.3 audit, point E): the same TLS fingerprint as the pages and Plasma's
   proxy settings. Touches the update chain (tier B): with the owner.
3. **CHIPS at Balanced and Kontrol** (owner's decision): allow partitioned
   cookies of third parties (not unpartitioned ones). Compatibility gain for
   embedded services, no cross-site tracking (measured partitioned, 4.1).
4. **Maximum's memory** (5.2: ≈ 380 MB more than Balanced with 20 tabs):
   the font masks per document. A study of sharing them across the documents
   of one page process, with the protection proven identical by the existing
   font tests (the method of R-K1), is the largest memory gain in sight.
5. **Memory with 50 and 100 tabs** and long sessions (the audit's 4×80-page
   session) with the new suspension rules (the harness is ready:
   `scripts/bench/runmem.sh`).
6. **Brave, LibreWolf, Mullvad Browser and Tor Browser** in the same
   benchmarks (binary downloads; not installed in this round), and the
   privacy test sites (CreepJS, BrowserLeaks, Cover Your Tracks: through the
   container's TLS-terminating proxy their network part is not meaningful;
   a real computer is the right place).
7. **The engine's lag**: the 40–50 % Speedometer gap to Chromium 158 and
   Firefox 161 is Qt WebEngine's Chromium 140; it closes only with Arch's
   next `qt6-webengine` (AUTOMAT's Qt drill rehearses such an update).

## 8. Structural limits (Qt WebEngine)

- No CRLSet (certificate revocation) and no component updater [D].
- GPU and network services run inside the browser process [D].
- The engine's form-interaction rule for discarding is not fed [M].
- No per-site Local Network Access permission [D].

## 10. Second round of the study (2026-11-30, evening)

The owner (after the first round): finish the study and list the solutions;
memory and CPU belong to the performance session (findings about them are
sent there, `PROGRESS.md`); implementations come later, on the owner's word.
So this round measures and proposes; it changes no code.

### 10.1 I.K.E.'s own connections [M]

A logging proxy (`scripts/net/logproxy.py`: host names only, never content)
in front of I.K.E. with a new profile and default settings, 4 minutes (start,
new tab page, the first checks, rest; `scripts/net/study_own_connections.py`):

| Host | When | Documented in README's "External services" |
|---|---|---|
| versionhistory.googleapis.com | at start | yes |
| easylist.to, ublockorigin.github.io, malware-filter.gitlab.io, easylist-downloads.adblockplus.org, secure.fanboy.co.nz | at start (lists) | yes ("filter list sites …") |
| raw.githubusercontent.com | at start | **partly**: Dark Reader's lists are listed; **Brave's debounce list** (`ike/debounce.py`, fetched daily by the browser since 1.1.34) is not |
| www.startpage.com | at start | yes (the search engines' icons) |

Nothing else: no telemetry, no other Google host, nothing at rest. The one
finding is a documentation gap (proposal P-7).

### 10.2 Trackers that reach the network: I.K.E. against the other browsers [M]

Twelve real news and shopping sites (Italian, British, US, German, French),
opened as tabs, 75 s, two rounds, each browser with a fresh profile and its
default settings, every connection logged by the same proxy
(`scripts/net/runtrack.sh`). The hosts were sorted by two lists: Disconnect's
(the base of Firefox's tracking protection, independent of I.K.E.) and
EasyList + EasyPrivacy's domain rules (the lists I.K.E. and Brave use: biased
in their favour, shown for completeness). Medians of the two rounds:

| Browser | hosts contacted | trackers (Disconnect) | ads and trackers (EasyList + EasyPrivacy) |
|---|---|---|---|
| **I.K.E. Maximum** | 146 | **17** | 12 |
| **I.K.E. Balanced** | 152 | **19** | 15 |
| LibreWolf 161 (uBlock Origin built in) | 177 | 41 | 45 |
| Brave 1.100 (Chromium 158), shields default | 204 | 60 | 59 |
| Falkon 26.08 (its AdBlock, EasyList) | 208 | 62 | 61 |
| Firefox 161, standard tracking protection | 281 | 107 | 107 |
| Chromium 158 | 397 | 223 | 214 |

I.K.E. lets the fewest trackers reach the network, a third of LibreWolf's and
Brave's. Limits: a connection is counted, not what was sent on it (see
10.3); nobody accepted or refused the cookie banners by hand; page breakage
is not measured here (the web compatibility campaign of 2026-11-28 is the
reference for that); Mullvad and Tor Browser are not in the table (their
HTTPS-only mode and Tor's network need a set-up of their own).

### 10.3 Preconnect hints open connections to blocked trackers [M, S] — Qt limit

Several of the 17–19 trackers above are hosts I.K.E. blocks
(`securepubads.g.doubleclick.net`, `www.googletagservices.com`,
`connect.facebook.net`). A local page with only hints
(`scripts/net/study_preconnect.py`) shows why: `<link rel=preconnect>` to
doubleclick and google-analytics opened a connection to each, at Off,
Balanced and Maximum alike. No request is made (no cookie, no address, no
referrer), but the tracker's server sees the user's IP address, the host name
and the time. Cause [S]: Blink sends the hint to the browser's
`SimpleNetworkHintsHandlerImpl`, which Qt binds unconditionally
(`content_browser_client_qt.cpp`), and it goes straight to
`NetworkContext::PreconnectSockets`, never through the request interceptor;
Qt 6.140 has no setting for it. Not solvable in I.K.E.'s code without
removing hints before Blink reads them, which a page script cannot do in time
(the parser acts on the element at once). To do: report it to Qt (a setting,
or the interceptor asked for preconnects) — proposal P-8.

### 10.4 HSTS as a cross-site identifier [M, S] — gap, native fix found

`scripts/storage/hsts_server.py` + `study_hsts.py`: a tracker on `a.test`
loads `https://bN.t.test/set` for each 1-bit of an identifier (the answer
carries `Strict-Transport-Security`); on `b.test` it loads
`http://bN.t.test/probe` for every bit, and a probe that arrives over https
reads 1.

| Engine | written | read on another site |
|---|---|---|
| I.K.E. (Qt WebEngine 6.140), Off, Balanced, Maximum | 10110010 | **10110010** (the whole identifier) |
| I.K.E. with `HstsTopLevelNavigationsOnly` on, every level | 10110010 | 00000000 |
| Chromium 158, Brave 1.100 (`scripts/storage/hsts_chrome.sh`) | 10110010 | 00000000 |

Cause [S]: Chromium's `HstsTopLevelNavigationsOnly` (only a top-level
navigation is upgraded by HSTS; `transport_security_state.cc`) is disabled by
default in Qt's Chromium 140. What it costs: a plain-http sub-resource of a
plain-http page is no longer upgraded by remembered HSTS (the page is
insecure anyway; on https pages the engine upgrades mixed content itself).
Proposal P-1: turn it on with the other privacy features, test it the same
way, and check that top-level navigations are still upgraded.

### 10.5 What Chromium launched between 140 and 158 that Qt's 140 has off [S]

A comparison of the feature defaults in Qt's Chromium 140 and Chromium
158.0.8127.88 (`net/base`, `services/network`, `content`, `blink`,
`content_settings` feature files), filtered for security and privacy. Each is
a candidate, to be measured like 10.4 before any change:

| Feature | What it does | Note |
|---|---|---|
| `CapReferrerToOriginOnCrossOrigin` | caps every cross-origin referrer (header and `document.referrer`) to the origin, whatever the page's policy | measured, 10.7: I.K.E. trims only the header of sub-resources; a navigation and `document.referrer` gave the next site the full address — proposal P-2 |
| `DataUrlWorkerOpaqueOrigin` | a `data:` worker gets an opaque origin (security) | interacts with fingerprint.js's worker prelude: needs the worker tests (P-3) |
| `WebRtcPqcForDtls` | post-quantum key exchange for WebRTC's DTLS | security; compatibility to check with real calls (P-3) |
| `DIPS` (bounce tracking mitigation) | Chromium's own | Qt turns it off on purpose (`!BUILDFLAG(IS_QTWEBENGINE)`); I.K.E.'s `bounce.py` does the job |
| `SplitCacheByNetworkIsolationKey`, `PartitionConnectionsByNetworkIsolationKey` | partitioning | confirmed enabled for Chrome by field trial (Chromium's `fieldtrial_testing_config.json`); on in I.K.E. (PR #293, 1.1.30) |

### 10.6 Speedometer 3.1 with Brave and LibreWolf [M]

Same harness as 5.1, three rounds interleaved with I.K.E. (new, Balanced) as
the reference:

| Browser | per round | median |
|---|---|---|
| I.K.E. new, Balanced | 9.31 9.00 9.03 | 9.03 |
| Brave 1.100 (Chromium 158) | 16.9 16.9 16.3 | 16.9 |
| LibreWolf 161 | 10.8 (error) 9.91 | ≈ 10.4 (two valid runs; one run stopped with a test error) |

Brave is faster than Arch's own Chromium 158 here (12.8, 5.1): its official
build is optimised with profiles, Arch's package is not (not measured further).
LibreWolf turns on Firefox's fingerprinting resistance, which coarsens the
timers Speedometer measures with: its figure is less reliable than Firefox's.
Mullvad Browser and Tor Browser were left out for the same reason (and their
HTTPS-only mode refuses the local test pages; with it off Mullvad still did
not open them here).

### 10.7 The full address of a page given to the next site [M] — gap, native fix found

`scripts/net/study_referrer.py`: a page of `a.test` at
`/secret/page?token=42` with `<meta name=referrer content=unsafe-url>` loads a
picture of `b.test`, then goes to `b.test`.

| | picture's Referer | navigation's Referer | `document.referrer` on `b.test` |
|---|---|---|---|
| I.K.E. Balanced and Maximum, as now | `http://a.test/` (I.K.E. trims it) | **`http://a.test/secret/page?token=42`** | **`…/secret/page?token=42`** |
| with `CapReferrerToOriginOnCrossOrigin` | `http://a.test/` | `http://a.test/` | `http://a.test/` |

Pages that ask for `unsafe-url` (some analytics and affiliate set-ups) hand
the next site the path and query of the page the user was on, tokens
included, at every level; I.K.E.'s own trimming covers only sub-resources.
The native feature closes it for the header and for `document.referrer`
alike. Same-site navigations keep their full referrer (it is a
cross-origin cap).

### 10.8 Memory with Brave and LibreWolf [M]

Same method as 5.2 (2 runs each; sent to the performance session):

| Browser | 5 tabs (MB) | 20 tabs (MB) |
|---|---|---|
| I.K.E. new, Balanced (this batch) | 820 | 1,326 |
| Brave 1.100 | 658 | 1,083 |
| LibreWolf 161 | 712 | 927 |

## 11. Proposals, for the owner's decision (none built in this round)

In order of benefit for effort. "Native" means an engine switch of Qt's own
Chromium, no page script; each would come with a test that fails without it,
like PR #293's.

| # | Proposal | Kind | Benefit | Risk / cost | Evidence |
|---|---|---|---|---|---|
| P-1 | `HstsTopLevelNavigationsOnly` on | native, 1 line | closes HSTS as a cross-site identifier (8 of 8 bits read today, 0 with it); top-level HSTS still upgrades | an http sub-resource of an http page is no longer upgraded by remembered HSTS | 10.4 |
| P-2 | `CapReferrerToOriginOnCrossOrigin` on (from Balanced up, or every level) | native, 1 line | the next site no longer gets the page's path and query | a site that relies on the full cross-site referrer (rare; Firefox and Brave already cap) | 10.7 |
| P-3 | `DataUrlWorkerOpaqueOrigin`, `WebRtcPqcForDtls` on (Chromium launched both by 158) | native | security hardening of `data:` workers; post-quantum WebRTC | the first interacts with the fingerprinting protection's workers: needs the worker tests; the second real calls | 10.5 |
| P-4 | CHIPS (partitioned third-party cookies) allowed from Balanced up | I.K.E.'s cookie filter | embedded services that need a cookie work, no cross-site tracking (measured partitioned) | loosens a level's behaviour: the owner's decision | 4.1, 7 |
| P-5 | Maximum's memory (font masks per document, ≈ 380 MB over Balanced with 20 tabs) | performance session | the largest memory gap | protection must stay identical | 5.2, sent |
| P-6 | I.K.E.'s own downloads through Qt's network stack | code | same TLS fingerprint as the pages, Plasma's proxy | touches the update chain (tier B) | 4.4 |
| P-7 | README's "External services": Brave's debounce list (raw.githubusercontent.com, daily since 1.1.34) | docs | the list of hosts complete | none | 10.1 |
| P-8 | Report to Qt: preconnect hints bypass the request interceptor | upstream | a blocked tracker gets no connection either | none for I.K.E. | 10.3 |
| P-9 | Measure on a real computer: GPU, video, scrolling, Certificate Transparency, ECH, WebRTC | measurement | what this container cannot show | — | 9 |

## Sintesi del secondo giro (italiano)

- **Connessioni di I.K.E.**: verificate una per una; nessuna telemetria. Manca
  solo una riga nella documentazione (la lista "debounce" di Brave, scaricata
  ogni giorno).
- **Tracciatori sui siti reali** (12 siti, elenco indipendente): I.K.E. ne
  lascia arrivare in rete 19 a Balanced e 17 a Maximum; LibreWolf 41, Brave
  60, Firefox 107, Chromium 223. È il risultato migliore del confronto.
- **Tre lacune nuove trovate e misurate, due con la cura nativa pronta**:
  1. **HSTS come supercookie**: un tracciatore scrive un codice nella memoria
     HTTPS e lo rilegge da un altro sito (8 bit su 8, anche a Maximum).
     Chromium 158 e Brave no. Cura: un interruttore del motore (P-1).
  2. **Indirizzo completo passato al sito successivo** quando la pagina lo
     chiede, anche a Maximum. Cura: un interruttore del motore (P-2).
  3. **Preconnect**: le pagine possono far aprire una connessione verso un
     tracciatore bloccato (vede l'IP, non riceve dati). È un limite di Qt,
     da segnalare a Qt (P-8).
- **Velocità**: Brave 16,9 e LibreWolf ≈ 10,4 su Speedometer; I.K.E. 9,0.
  **Memoria con 20 schede**: LibreWolf 0,93 GB, Brave 1,08, I.K.E. 1,33.
  La memoria è della sessione prestazioni: le ho mandato i numeri.
- **Proposte** (sezione 11): tutte da decidere con te; nessuna è stata
  applicata in questo giro.
