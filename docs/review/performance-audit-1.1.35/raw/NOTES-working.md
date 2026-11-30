# Working notes (raw findings as they come; the report is written from these)

## Environment
- Ubuntu 24.04 container (host kernel 6.18.44), 4 vCPU Xeon @2.1 GHz (AVX2/AVX-512), 16 GB, no GPU, no /dev/dri.
- Arch Linux bootstrap chroot, updated 2026-11-30: Python 3.14.10, PyQt6 6.12.1, PyQt6-WebEngine 6.140.1,
  qt6-webengine 6.140.0 (Chromium 140.0.7339.264), Qt 6.12.1, KWin 6.8.3 (Wayland, virtual backend 2560x1440@60),
  Mesa 26.3.1 llvmpipe (software GL), Falkon 26.08.3, Chromium 158.0.8127.88.
- I.K.E.: the official package ike-browser-1.1.35-1-x86_64.pkg.tar.zst from the GitHub release (sha256 bf8b2e6d...),
  installed with pacman -U; adblock-rust 0.13.6 inside ike_adblock 1.0.0.
- Lists (downloaded by I.K.E. itself on 2026-11-30 03:53 UTC): EasyList 202611300344 (80108 lines), EasyPrivacy
  202611300344 (57691), uBlock filters (43339), Quick fixes (591), Privacy (3672), Badware (7074), Unbreak (6096),
  Online Malicious URL Blocklist (113992), Phishing URL Blocklist (40488), EasyList Italy 202611300342 (4261),
  EasyList Cookie List (29386), uBlock Cookie notices (5804). Engine cache 29.5 MB, scriptlets cache 3.4 MB.
- Env artefact: bare KWin (no plasmashell) crashes in XdgActivationV1Integration::requestToken ->
  EffectsHandler::startupAdded when a client asks an activation token (I.K.E.'s activateWindow). Workaround for
  every browser: QT_WAYLAND_DISABLED_INTERFACES=xdg_activation_v1. Not an I.K.E. bug.
- Qt WebEngine runs the GPU service in the browser process (no gpu-process): its memory (llvmpipe here) is in "main".

## Light page, 1 tab, 3 runs each, medians (MB PSS)
| variant | total | main | main after trim | renderers (n) | trim saves | malloc in use | malloc system | idle wake/s |
| default | 672.7 | 527.8 | 469.6 | 102.6 (2) | 58.3 | 316.4 | 379.6 | 0.4 |
| falkon | 515.7 | 394.9 | 390.0 | 75.5 (1) | 4.9 | 279.1 | 289.3 | 14.3 |
| minimal | 508.8 | 390.6 | 389.1 | 72.9 (1) | 1.3 | 276.0 | 278.7 | 0.3 |
| noadblock | 581.4 | 438.4 | 413.5 | 100.9 (2) | 24.9 | 280.0 | 305.6 | 0.4 |
| off | 657.5 | 526.6 | 461.1 | 88.8 | 65.6 | | | 0.4 |
| kontrol | 678.9 | 528.4 | 483.5 | 108.0 | 44.5 | 330.9 | | 3.6 |
| dark (IKE DE) | 678.2 | 531.1 | 474.0 | 104.8 | | | | 3.7 |
- second renderer: --renderer-client-id=4, ~24 MB, no QWebEnginePage owns it (census: 1 page) -> spare renderer?
- tracemalloc: 40.8 MB Python total; scriptlets.py:389 json.loads 14.4 MB (by_domain dict of the 3.4 MB cache).
- heap timeline: free heap 22 MB at +1.5 s -> 64 MB at +3.7 s (after first page) and stays; trim -> PSS -54.
  After 5 real sites: free 112-158 MB; trim gives back 117 MB of main PSS.
- cosmetic_css runs on urlChanged AND loadFinished (webview.py:181, 673): twice per navigation + on every SPA URL change.
- fontcheck.py:139: off-the-record profile kept after the check (page deleted, profile not).
- newtab.html:917-972: logo pulse forever while visible (3 s pulse at ~17 steps/s, 2-3 s rest).
- darkengine: installed in the profile at first dark page, never removed (darkengine.py install/prepare).
- fingerprint.js 241 KB + cfg (PSL 35 KB, fonts 15 KB) injected in every document and frame (MainWorld, DocumentCreation).

## Retention after 5 real sites in one tab (wikipedia, bbc, ansa, amazon.it, repubblica), 2 runs each
| run | total | main | renderers (n) | trim saves | malloc system | in use | main after trim | tour CPU s |
| falkon 1/2 | 1015 / 947 | 554 / 486 | 395 (1) | 100 / 40 | 424 / 358 | 302 / 301 | 454 / 446 | 48 / 51 |
| minimal 1/2 | 1036 / 1021 | 540 / 538 | 429 / 417 (1) | 50 / 67 | 403 | 312 | 490 / 470 | 61 / 67 |
| ike default 1/2 | 1225 / 1240 | 713 / 724 | 452 / 456 (3) | 189 / 146 | 553 / 556 | 344 / 348 | 524 / 577 | 60 / 61 |
| ike noadblock 1/2 | 1159 / 1127 | 610 / 590 | 490 / 477 (4) | 123 / 94 | 456 / 441 | 317 / 323 | 487 / 496 | 67 / 68 |
-> IKE - Falkon ~ +250 MB after browsing (owner's observation reproduced). Main +198 MB, renderers +59.
-> glibc retention exists in Falkon too (40-100 MB): Qt WebEngine uses the system allocator (F). IKE retains ~2x.

## Allocator options, same 5-site tour, 2 runs (main PSS / total PSS at the end, no final trim)
| option | main | total | notes |
| glibc as shipped | 713 / 724 | 1225 / 1240 | trim would give back 146-189 |
| GLIBC_TUNABLES arena_max=2 | 634 / 683 | 1175 / 1193 | still 92-138 trimmable |
| malloc_trim after each page (+5 s) | 575 / 548 | 1101 / 1062 | each call 2.0-10.8 ms on the UI thread |
| jemalloc LD_PRELOAD | 522 / 542 | 1063 / 1090 | new dependency; renderers also use it |
| mimalloc LD_PRELOAD | 709 / 698 | 1366 / 1344 | worse |
Load times of the 5 pages: within noise across options.

## Speedometer 3.1 (local copy, release/3.1), 6 interleaved rounds, scores
default 8.48 (8.05-8.96); off 9.00 (8.56-9.46, +5.6 % paired, all 5 rounds +3.8..+11.8); darkchr 8.86 (+2.7 %, noise);
dark135 7.71 (-9.9 % paired); dark134 7.97 (-8.5 %); dark135 vs dark134 paired -0.9 % (per round +1.8 +3.1 -2.2 -7.0 -1.9 +0.1) -> not significant;
falkon 9.37 (+7.6 %, noisy); minimal 8.64 (+3.5 %, noisy). Run took 55 s (no dark) vs 85-100 s (Dark Engine) wall time.
Instrumented DE (per-function inclusive ms over 210 documents; wrappers inflate small hot functions):
 1.1.35: tree 309k calls 24.9 s, visit 4.53M 19.7 s, begin 210 15.2 s, sheetOf 325k 12.6 s, handle 1211 10.9 s, mo_callback 4.0 s,
         lookAt 3.2 s, sched500 64 calls 1.05 s, halos 0.59, seenNow 0.58, animations 90 calls 0.48 s, grown 0.33, scanRoots 0.20,
         checkIcons 274 calls 4 ms, iconColours 2 ms. Sum of stats.ms per document 27.9 s.
 1.1.34: same structure, 26.4 s; sched500 33 calls 0.26 s; animations/iconColours absent.

## Micro measurements (in-process)
cosmetic_css: 0.1-0.9 ms per call (first call 12.6 ms avg of 5: warm-up), ~31 KB CSS / 1072 selectors on news sites; called twice per navigation.
generic_css 0.94 ms; request_action 11.5 us; scriptlets: 24013 domains, 37545 rules (14.4 MB of Python objects).
Profile scripts: 'content' (fingerprint.js + cfg) 335 KB MainWorld DocumentCreation all frames; content-2 4.5 KB; ike-pw 21 KB;
ike-consent 6.6 KB; video scripts 87+18+7+2 KB limited to video hosts.

## heaptrack, start + light page, 34 s (main process)
peak heap 362 MB: ?? (Chromium, no symbols) 130 MB, libgallium (llvmpipe, env artefact) 91 MB, QImageData::create 50.7 MB over 506 calls
(13.6 MB single blocks from QWidget::grab -> QImage::mirrored_helper: full-window read-backs), adblock 30.4 MB, QtWebEngineCore 19 MB,
QByteArray realloc 16.9 MB, Python 7.4 MB.

## Allocator, second batch (5-site tour; real sites drift over time, compare within a batch)
mmap_threshold=256 KB via GLIBC_TUNABLES (all processes): main 527 / 528, trim leftover 3.2 / 2.4 MB, but renderers 672/715 (n4) and tour CPU 110 s;
ui_effects off: main 716 / 756 (no better than default: the grabs of the effects are not the cause).
-> third batch (alloc3): default vs mallopt(M_MMAP_THRESHOLD=256 KB) in the main process only (ike_boot.py, experimental copy) vs trim per site, 3 interleaved rounds.

## New tab page at rest (1 window 2560x1440, KWin virtual, llvmpipe), 38-40 s phases
| config | visible CPU % (main / renderer) | wake/s | total PSS | newtab renderer | main |
| default | 45.8 (38.4 / 7.5) | 492 | 852 | 222 | 587 |
| no background photo | 41.6 (34.8 / 6.8) | 479 | 735 | 147 | 543 |
| logo light off (newtab_logo_fx off) | 0.10 | 1.2 | 813 | 185 | 584 |
| interface effects off | 0.21 | 3.1 | 755 | 183 | 528 |
| dark mode on | 41.4 | 478 | 802 | 220 | 537 |
Minimized: 0.0 % (visibilityState "hidden"), all configs. The window could not be restored by the program itself on Wayland
(no xdg-shell request for it), so the phases after the minimize were all measured minimized: re-done in idle_tabs without minimizing.
-> the photo costs ~118 MB (74 renderer + 44 main), the logo's endless pulse ~45 % of a core on llvmpipe while the page is shown.

## Allocator, third batch: 3 interleaved rounds, 5-site tour (main PSS at the end; main-process CPU of the tour)
default 726 / 710 / 713 (trim leftover 157 / 155 / 127), main CPU 71 / 85 / 90 s
mallopt(M_MMAP_THRESHOLD=262144) in ike_boot.py only: 531 / 522 / 529 (leftover 1-4), main CPU 96 / 94 / 92 s
malloc_trim(0) ~5 s after each page: 564 / 549 / 554 (leftover ~0), main CPU 89 / 92 / 90 s; each call 2-11 ms
(renderer totals vary 451-775 MB with the sites' own content over time: not comparable across batches)

## Later batches (see the report for the tables)
- tabs3 (same settle for every browser), iframes20, final light (maximized), Falkon retention maximized,
  font check (2 profiles at a first start), synthetic pages per level, new tab photo at 2560x1440 (no net saving),
  interface stress with a page in front, 57-site tours (I.K.E./Falkon/minimal same hour), Chromium light,
  15-minute rest (flat), final 5-site same hour: Chromium 1100, minimal 1215, Falkon 1443, I.K.E. 1525, I.K.E.+mallopt 1346.
- Chromium Speedometer via DevTools did not report (abandoned).
- Method errors found and corrected during the study: (1) early stop of the I.K.E. tab-scaling runs (DONE_FILE seen by
  the sampler) -> rerun as tabs3; (2) CPU of processes that ended was lost in the timelines -> fixed, tours rerun;
  (3) the CDP driver did not reconnect -> fixed, tours rerun; (4) Falkon's window smaller -> KWin rule, reruns.
