# I.K.E. 1.1.35 — performance, CPU, GPU and memory audit

Study commissioned by the owner on 2026-11-30: where do the 250–300 MB that
I.K.E. uses more than Falkon go, which part of that is necessary, which can be
taken back, and which other bottlenecks, redundant work, leaks, stalls and
inefficiencies exist, without weakening any protection or removing any feature
or visual effect. **This is a study: nothing in I.K.E. was changed.** The
measurements, scripts and raw results are in this folder
(`scripts/`, `raw/`); every number below can be reproduced with them.

Base: the official package `ike-browser-1.1.35-1-x86_64.pkg.tar.zst` of the
GitHub release v1.1.35 (sha256 `bf8b2e6d…66`, commit `b3555d7`), installed
with `pacman -U` in an up-to-date Arch Linux.

**Status (2026-11-30, the owner's decision after reading the study: "all the
changes suggested, without breaking any feature")** — applied in 1.1.36:
R-M1 (the allocator), R-L1 (with six more fades of the same kind found while
fixing it: the star's pop, the site's colour, the tab bar's hover and new-tab
fades, the vertical tabs' rows, the shield panel's bars, the bars over the
page, the download button's pop), R-L2, R-SC1 (as a shared cache format:
14.2 → 4.7 MB and faster to read, the same scripts), R-NT2 (six pulses, then
rest until the page is used), R-C1, R-DE2; tests in
`tests/test_performance.py`, `tests/test_newtab_logo.py` and
`tests/test_dark_engine_experiment.py`. Not applied: R-DE1 (the checks exist to
catch what no mutation tells — late shadow roots, `insertRule`, scripted
animations — and skipping them risks dark pages left light, for ≤ 6 % of the
engine's time), R-NT1 (no saving measured here), R-PV1 and R-UI1 (medium risk
for small gains), R-EPL1 and R-K1 (studies), R-SP1 and R-J1 (not recommended).
Then (the owner, the same day): R-K1, R-EPL1, R-PV1 and R-UI1 studied, tried
and measured before and after, also in 1.1.36 — R-K1 (a page of 30 frames at
Kontrol loads in 1.69 s instead of 2.50, 140 MB less), R-EPL1 and R-UI1
changed, R-PV1 left as it is: `open-points-1.1.36.md`.

---

## 1. Sintesi generale (per il proprietario)

**La differenza con Falkon c'è ed è stata riprodotta**: con una pagina leggera
I.K.E. usa circa 65 MB più di Falkon; dopo aver navigato su alcuni siti reali la
differenza sale a **circa 200–250 MB**, come hai osservato.

**Da dove viene**, in ordine di grandezza:

1. **Memoria già liberata ma non restituita al sistema (≈ 85–100 MB in più di
   Falkon dopo pochi siti).** I.K.E. usa per un attimo blocchi di memoria molto
   grandi (le "fotografie" della pagina per le anteprime delle schede e la
   dissolvenza, il caricamento del motore AdBlock). L'allocatore di Linux
   (glibc), dopo averli visti, smette di restituire al sistema quella memoria.
   **Una sola riga** all'avvio (`mallopt`) la riporta al livello di Falkon:
   misurato −185 MB nel processo principale dopo 5 siti, senza cambiare nulla
   di ciò che si vede. Nella prova finale, stessi 5 siti nella stessa ora,
   I.K.E. con quella riga ha usato **meno memoria di Falkon** (1.346 MB contro
   1.443; I.K.E. di oggi 1.525).
2. **Le protezioni in ogni pagina (≈ 8–10 MB per scheda).** Lo script
   anti-fingerprinting gira in ogni pagina e in ogni riquadro (iframe). A
   Kontrol e Maximum le "maschere" dei font costano molto di più sulle pagine
   piene di riquadri (≈ 5,6 MB e ≈ 150 ms di processore per riquadro, solo
   durante il caricamento). È il prezzo della protezione: si può solo studiare
   come farla in modo più pigro, senza indebolirla.
3. **Il motore AdBlock con le sue 12 liste (≈ 40–45 MB).** Circa 10 MB si
   possono risparmiare tenendo l'indice degli scriptlet in forma compatta.
4. **L'isolamento dei siti** (un processo per sito, una scelta di sicurezza che
   Falkon non ha): da qualche MB a qualche decina, secondo la pagina.
5. **Python e PyQt6 non sono la causa**: un browser minimale in PyQt6 con lo
   stesso motore usa meno memoria di Falkon.

**Problemi trovati e confermati**:

- **Una perdita di memoria** nelle animazioni delle icone delle schede (con gli
  effetti attivi): ogni scheda aperta lascia dietro di sé un'animazione e un
  pezzetto della scheda chiusa (≈ 35–50 KB), per sempre. Correzione di 2 righe.
- **Un profilo nascosto** del controllo dei font che resta aperto dopo il primo
  avvio (≈ 18 MB). Correzione di 2 righe.
- **La pagina Nuova scheda non è mai a riposo** mentre è visibile: la luce del
  logo pulsa all'infinito, ≈ 17 volte al secondo durante ogni impulso (qui, senza
  scheda video, ≈ 45 % di un processore e ≈ 490 risvegli al secondo; con il logo
  fermo 0,1 %). Si ferma correttamente quando la scheda è nascosta o la finestra
  è ridotta a icona. Proposta: farla riposare dopo i primi impulsi finché non si
  usa la pagina — **è una tua decisione estetica**.
- Piccoli lavori ripetuti: i filtri estetici calcolati due volte per ogni
  pagina; i controlli del Dark Engine a 0,5 / 1,5 / 4 / 10 secondi che girano
  anche quando la pagina non è cambiata.

**Il resto è sano**: a riposo I.K.E. è più silenzioso di Falkon (0,4 risvegli al
secondo contro 14), i menu e i pannelli si aprono senza blocchi, le pagine reali
si caricano **più in fretta** che in Falkon (−22 %, perché si scarica meno), lo
scorrimento è altrettanto fluido, la memoria cresce in modo lineare con le
schede, nessun timer gira senza motivo.

**Dark Engine**: costa circa il 10 % in Speedometer. **Il peggioramento dal
10,8 % al 14,7 % della 1.1.35 non si riproduce**: fra 1.1.34 e 1.1.35 la
differenza misurata in 6 giri alternati è −0,9 %, dentro il rumore (una singola
prova varia del 5–10 %). Le novità della 1.1.35 costano circa il 6 % del tempo
del motore scuro, invisibile nel punteggio.

**Quanto si può recuperare** senza toccare protezioni, effetti o funzioni:
I.K.E. diventa **≈ 150–200 MB più leggero** dopo un po' di navigazione, quasi
tutto con la riga dell'allocatore e le due correzioni; la distanza da Falkon si
riduce di ≈ 100–150 MB (anche Falkon trattiene un po' di memoria), e nella prova
finale I.K.E. con quella riga era già sotto Falkon. Quello che resta in altri
casi (≈ 8–10 MB per ogni scheda in più, molto di più sulle pagine piene di
riquadri a Kontrol/Maximum) è il costo dell'isolamento dei siti, delle liste
ricche e delle protezioni in ogni pagina.

**Limiti**: l'ambiente di prova non ha una scheda video vera (il disegno è
fatto dal processore), quindi i numeri sulla grafica sono confronti, non valori
reali; vanno verificati sul tuo PC (sezione 29).

## 1b. Summary (English)

- The gap is real and reproduced: +65 MB over Falkon on one light page,
  **≈ +200–250 MB after real browsing** (5 sites: I.K.E. ≈ 1,230 MB, Falkon
  ≈ 950–1,235 depending on the hour, the bare engine ≈ 1,030; 57 sites: median
  1,200 against 1,002 MB).
- **Python/PyQt6 cost nothing measurable** (a minimal PyQt6 browser uses less
  than Falkon).
- The largest recoverable item is **glibc keeping freed memory** in the main
  process (127–189 MB after five sites, Falkon 40–100): I.K.E.'s large
  transient blocks (page read-backs for previews and the page fade, the engine's
  deserialisation) raise glibc's dynamic `mmap` threshold. **One `mallopt` call
  in `ike_boot.py`: −185 MB measured**; a periodic `malloc_trim`: −160 MB. In
  the final same-hour run on five sites, I.K.E. with that line used less than
  Falkon (1,346 against 1,443 MB; I.K.E. as shipped 1,525; Chromium 158 1,100).
- **Leaks**: L-1 `polish.fade_icon` keeps an animation, closures and the closed
  tab's view per tab (effects on); L-3 the font check keeps its
  off-the-record profile. Both 2-line fixes.
- **The new tab page's logo light never rests** while shown (≈ 45 % of a core
  on llvmpipe, 490 wake-ups/s; 0.1 % with it off); it stops correctly when
  hidden.
- **Per-page protections**: +8–10 MB per tab; Speedometer −5.6 % (Balanced vs
  Off); at Kontrol/Maximum ≈ 5.6 MB and 150 ms per frame (font masks).
- **Dark Engine**: −9.9 % in Speedometer; 1.1.35 vs 1.1.34 −0.9 % (not
  significant; the 10.8 → 14.7 % step was not reproduced). The four scheduled
  checks are ≈ 4 % of its time; the first pass and mutation handling > 90 %.
- At rest I.K.E. is quieter than Falkon; menus never stall; pages load 22 %
  faster than in Falkon; growth with tabs is linear.
- **≈ 150–200 MB recoverable** without touching protections, effects or
  features (the gap to Falkon closes by ≈ 100–150 MB; Falkon keeps some freed
  memory too). Roadmap in 28.

---

## 2. Test environment

| Item | Value |
|---|---|
| Machine | cloud container, 4 vCPU Intel Xeon @ 2.1 GHz (AVX2 and AVX-512 present), 16 GB RAM, **no graphics card** (no `/dev/dri`) |
| Kernel | 6.18.44 (the host's) |
| System | Arch Linux bootstrap (chroot), fully updated on 2026-11-30 |
| Python / PyQt6 | 3.14.10 / python-pyqt6 6.12.1, python-pyqt6-webengine 6.140.1 |
| Qt / Qt WebEngine | qt6-base 6.12.1, qt6-webengine 6.140.0-2 = **Chromium 140.0.7339.264** |
| AdBlock engine | ike_adblock 1.0.0 = adblock-rust 0.13.6 (the package's `vendor/adblock/ike_adblock.abi3.so`) |
| Desktop | **KDE Plasma's KWin 6.8.3, Wayland**, virtual output **2560×1440 @ 60 Hz**, XWayland on; plasma-integration 6.8.3 (`QT_QPA_PLATFORMTHEME=kde`), Breeze |
| Graphics | Mesa 26.3.1 **llvmpipe** (software OpenGL 4.6, "Accelerated: no"); Chromium's WebGL is blocklisted on it ("WebGL1 blocklisted") |
| Sandbox | on in every I.K.E. run: renderers with seccomp mode 2, NoNewPrivs, own PID and network namespaces (`/proc/PID/status`, `/proc/PID/ns`); Site Isolation on (I.K.E.'s `--site-per-process`) |
| Fonts | ttf-dejavu, ttf-liberation, noto-fonts, noto-fonts-cjk, noto-fonts-emoji |
| Reference browsers | Falkon 26.08.3 (same Qt WebEngine), Chromium 158.0.8127.88 (Arch, its own engine), a minimal PyQt6 browser (`scripts/minimal_browser.py`: one window, a QTabWidget of QWebEngineViews, a persistent profile, nothing else) |
| Network | the container's HTTPS proxy (TLS re-terminated; its CA in NSS for every browser); the same for every browser |
| Filter lists | downloaded by I.K.E. itself at 03:53 UTC: EasyList 202611300344 (80,108 lines), EasyPrivacy 202611300344 (57,691), EasyList Italy 202611300342 (4,261), uBlock filters (43,339; 29 Nov 23:25), Quick fixes (591), Privacy (3,672), Badware (7,074), Unbreak (6,096), Cookie notices (5,804), EasyList Cookie List (29,386), Online Malicious URL Blocklist (113,992), Phishing URL Blocklist (40,488); engine cache 29.5 MB, scriptlet cache 3.4 MB; Dark Reader lists 866 KB, Brave debounce list |

**What the environment cannot represent.** There is no real GPU: Chromium's
compositing, rasterisation and Qt's own scene graph run on the processor
(llvmpipe). Every number about painting, animations, scrolling smoothness,
WebGL and "GPU memory" is therefore **not representative of a real graphics
card**: on real hardware the same work is mostly done by the GPU and costs the
processor far less (the relative comparisons, "the same page with and without
an effect", remain meaningful). Qt WebEngine has no separate GPU process: its
GPU service runs as a thread of the browser process ("main" below), so here
the software renderer's buffers (libLLVM, libgallium, Mesa's memfd) are counted
in the main process of **every** browser alike.

A bare KWin (no plasmashell) crashes when a client asks it for an activation
token (`XdgActivationV1Integration::requestToken → EffectsHandler::startupAdded`,
backtrace in `raw/kwin-backtrace.txt`); I.K.E. asks one with `activateWindow()`. This is a KWin
bug of the stripped-down session, not of I.K.E. Every browser therefore ran
with `QT_WAYLAND_DISABLED_INTERFACES=xdg_activation_v1` (Chromium native is
not affected).

## 3. Methodology

- **Isolation.** Arch chroot; a dedicated user; a fresh profile per run copied
  from one template made by I.K.E. itself (lists, engine cache, Dark Reader and
  debounce lists downloaded by I.K.E.; welcome done; self-update off so that no
  update lands in the middle of a run). Falkon and the minimal browser start
  from an empty profile; Falkon with its defaults (its own AdBlock on, EasyList).
- **Memory**: `/proc/PID/smaps_rollup` of every process of the browser's tree,
  read as root from outside the browser (the sandboxed renderers are not
  readable otherwise): **PSS** (summed: correct for totals, shared pages
  divided), USS (private), RSS (only for reference, never summed into
  conclusions). Per kind of process: main (browser + network service + GPU
  thread), renderers, zygotes.
- **Allocator**: glibc's own statistics through `gdb -p PID -batch -ex 'call
  malloc_stats()'`, then `call malloc_trim(0)` and PSS again: the difference is
  memory that is free inside the process but not given back to the system.
  Done at the end of a run (it changes the process).
- **CPU and wake-ups**: `utime+stime` of every process and the voluntary +
  involuntary context switches of every thread (a wake-up ≈ a context switch),
  per window of time; processes that end during a window keep their last
  value (fixed during the study: see 4).
- **Inside I.K.E.**: the official test hook (`IKE_TEST_HOOK`, `tests/harness.py`,
  shipped in 1.1.35) runs a script inside the browser: it drives the real
  windows and tabs (`add_tab`, `close_tab`, `show_shield_menu`,
  `set_dark_mode`…), counts Qt and Python objects, reads `mallinfo2()`, takes
  `tracemalloc` snapshots (only in the runs marked instrumented). Nothing of
  the installed browser is modified; experimental variants (an instrumented
  Dark Engine, the Dark Engine of 1.1.34, one `mallopt` line) are **copies**
  under `/opt/audit/apps/`, run with their own `ike_boot.py`.
- **Other browsers** are driven with the DevTools protocol
  (`QTWEBENGINE_REMOTE_DEBUGGING` for Falkon and the minimal browser,
  `--remote-debugging-port` for Chromium); the page-side measurements
  (navigation timing, resources, DOM size, scrolling frames) use the same
  JavaScript for every browser (`scripts/pagejs.py`; in I.K.E. it runs in a
  separate isolated world so that the fingerprinting protection's timer
  coarsening does not alter it).
- **Repeats**: memory variants 3 runs (medians, ranges), allocator 2–3
  interleaved runs, Speedometer 6 interleaved rounds (paired per round),
  stress runs once with internal counters every 100 cycles.
- **Profilers used**: heaptrack 1.5 (main process, start + one page), Linux
  perf 7.3 (renderer; Qt WebEngine is stripped, symbols are not resolved),
  tracemalloc (25 frames), an instrumented copy of `darkengine.js`
  (per-function inclusive times, aggregated over every document of a run),
  an event-loop lag probe (a 5 ms timer in the interface thread; gaps above
  50 and 100 ms are stalls).

## 4. Limitations of the study

- **No real graphics card** (2). CPU numbers of drawing (new tab page,
  scrolling, animations, video) are inflated, GPU memory is ordinary memory
  here, WebGL is blocklisted on llvmpipe (Three.js and the WebGL aquarium
  loaded but drew nothing in 3D), WebGPU is not available. The results of
  sections 9, 16 and 17 are relative ("with/without an effect"), not absolute.
- **No Plasma shell**: KWin alone (Wayland, virtual output). The owner's
  Plasma adds plasmashell, KRunner and the desktop's services; I.K.E.'s Plasma
  integration (MPRIS, KRunner, downloads) talks to D-Bus here but no Plasma
  service answers. The program cannot restore its own minimized window on
  Wayland, so "minimized then restored" was measured as two separate states.
- **A shared cloud machine**: 4 vCPU shared with other work; identical runs
  differ by 5–10 % in CPU and Speedometer and by a few MB in memory.
  Comparisons were made **within a batch** (interleaved runs); absolute values
  moved by up to ≈ 100 MB between batches after the compositor was restarted
  once (2 h limit of the session's background tasks), for every browser.
- **Real sites change while they are measured** (ads, articles, A/B tests):
  the same tour an hour later loaded different amounts (renderers 451–775 MB
  for the same five sites). Real-site numbers are medians over many sites,
  compared between runs close in time.
- **Falkon's window**: Falkon opens at ≈ 1920×1080 in a new profile (the
  others fill the 2560×1440 screen); the first batches ran so, the later ones
  with a KWin rule maximizing it (13 MB surface like the others). The minimal
  browser was always maximized and is the strict reference.
- **Not done**: Brave (not in Arch's repositories, only in the AUR: not
  installed; Chromium 158 stands for the Chromium family); video playback quality
  and resolution changes, fullscreen video (no hardware video decoding and no
  GPU: meaningless here); translation, reader mode, print preview and PDF;
  containers and workspaces; KDE Connect; sessions longer than 15 minutes;
  sites behind a login (X, Facebook, Instagram, Discord, WhatsApp and Telegram
  showed only their public or login pages; nothing was bypassed); MotionMark,
  JetStream and Basemark (MotionMark measures the GPU path that does not exist
  here; JetStream measures the JavaScript engine, identical in every Qt
  WebEngine browser and not touched by I.K.E. except through its page scripts,
  which Speedometer already covers).
- **perf** could not name functions inside Qt WebEngine (Arch's build is
  stripped and debuginfod was not used): Chromium-side hot spots are
  identified by experiment (with/without a feature), not by symbol.
- The **instrumented** runs (tracemalloc, heaptrack, the Dark Engine's timers)
  change what they measure; their numbers are used only to attribute
  shares, never as costs.
- **Errors of method found during the study and corrected** (the wrong runs are
  kept in `raw/` and not used): the first tab-scaling runs of I.K.E. measured
  "at rest" before the pages had loaded (rerun: `tabs3/`); the first
  timelines lost the CPU of processes that ended (fixed in `bench.py`, the
  tours rerun); the DevTools driver did not reconnect after a dropped
  connection (fixed, the tours of Falkon and the minimal browser rerun);
  Falkon's smaller window (above).

## 5. Comparison with Falkon

Falkon 26.08.3 uses the same `qt6-webengine` 6.140.0 (Chromium 140) as I.K.E.,
so the comparison is of everything around the engine. Its defaults were kept
(its AdBlock on with EasyList, its speed dial not shown because a page was
given on the command line). Differences that cannot be removed: Falkon has no
Site Isolation switch (one renderer for a tab and its frames), its own AdBlock
(EasyList only, C++), no anti-fingerprinting, no Dark Engine, no new tab page
of I.K.E.'s kind.

| Scenario | I.K.E. | Falkon | Difference |
|---|---|---|---|
| One light page (7.1) | 635 MB | 570 MB | **+65 MB** (+118 over the bare engine, Falkon +53) |
| Five real sites (7.2) | 1,225–1,240 MB (main 713–724) | 947–1,235 MB (main 486–574) | **≈ +150 to +250 MB**, main ≈ +150 to +200 |
| 57 real sites, median after each site (19) | 1,200 MB | 1,002 MB | **≈ +200 MB** |
| 20 tabs of local pages (21.1) | 1,406 MB | 1,144 MB | +262 MB |
| 50 tabs (21.1) | 2,560 MB | 2,097 MB | +463 MB |
| At rest, light page | 0.0 %, 0.4 wake-ups/s | 0.3 %, 14 /s | I.K.E. quieter |
| At rest, new tab / speed dial in front | 41–46 % | — (not measured: Falkon's start page was not shown) | |
| Loads, 57 sites (median) | 2,037 ms | 2,604 ms | I.K.E. −22 % |
| CPU per site, 57 sites (median) | 81 % | 74 % | +7 points (main process) |
| Speedometer 3.1 (median of 6) | 8.48 | 9.37 | Falkon +7.6 % (noisy; I.K.E. Off: 9.00) |

**Where the 250–300 MB the owner sees come from**, after real browsing:

| Share | MB | Why | Can it be taken back? |
|---|---|---|---|
| Memory glibc keeps after it was freed (L-2) | ≈ 85–100 more than Falkon | I.K.E.'s large transient blocks raise glibc's `mmap` threshold | **yes, all of it** (R-M1 / R-M2, measured) |
| Page scripts in every document | ≈ 8–10 per tab (more at Kontrol/Maximum on pages with frames) | fingerprint.js and the other scripts (12) | partly, with care (R-EPL1, R-K1: studies) |
| AdBlock engine and scriptlet index | ≈ 40–45 | richer lists than Falkon's EasyList (12 lists, 392,000 lines) | ≈ 10 (R-SC1) |
| Site Isolation's extra renderers (spare, cross-site frames) | ≈ 10–60 depending on the page | a security choice (Falkon has none) | no (protection) |
| Python, the interface | ≈ 20–30 | I.K.E.'s own code | marginal |
| Leaks (L-1, L-3) | 0–50 depending on the session's length | bugs | **yes** (R-L1, R-L2) |

So, without touching any protection, effect or feature (R-M1, R-L1, R-L2,
R-SC1), **I.K.E. itself gets ≈ 150–200 MB lighter after some browsing**, and the
gap to Falkon closes by ≈ 100–150 MB (Falkon keeps some freed memory too); in
the final same-hour run on five sites, I.K.E. with R-M1 used less than Falkon
(7.3b). What remains on other workloads (≈ 8–10 MB per extra tab, more on
frame-heavy pages at Kontrol/Maximum) is the price of Site Isolation, the
richer filter lists and the per-page protections.

## 6. Comparison with the other browsers

**The minimal PyQt6 browser** is the strict reference: the same engine, the
same window, Python and PyQt6, and nothing else. It measures what I.K.E.'s
choice of Python costs: **nothing measurable** (it uses less memory than
Falkon's C++, 517 against 570 MB on a light page, and the same CPU). Every
difference between it and I.K.E. is I.K.E.'s features.

**Chromium 158** (Arch's, its own newer engine; a new profile, its default
component extensions) is not an equal comparison — another Chromium version,
its own allocator (PartitionAlloc), a separate GPU process — but it shows what
a browser of the same family costs:

| | total PSS | processes | at rest |
|---|---|---|---|
| Chromium 158, light page (3 runs) | **478–483 MB** (GPU process 99, browser 180–184, renderers 98–101 + 39 for its extensions, utilities 39) | 13 | 1.1–1.3 %, 117–122 wake-ups/s |
| Minimal PyQt6 + Qt WebEngine (Chromium 140) | 504–517 | 6 | 0 %, 0.3 |
| Falkon | 557–580 | 6 | 0.3 %, 14 |
| I.K.E. Balanced | 627–663 | 7 | 0 %, 0.4 |
| Five real sites, the same hour as the others (7.3b) | **1,100 MB** (browser 218, GPU 98, 13 renderers 704) | 22 | — |
| Speedometer 3.1 | not obtained: the runner did not report within 25 min through DevTools (4) | | |

Chromium's own allocator is the main reason it keeps less after browsing
(its browser process: 218 MB after five sites, against 577–721 MB for the Qt
WebEngine browsers, whose GPU thread and network service are inside); Qt
WebEngine cannot use it, which is why the allocator
setting of 7.3 matters for every Qt WebEngine browser and most for I.K.E.

**Brave**: not measured (4).

## 7. The memory difference, item by item

### 7.1 One light page (the clean case)

One tab with a light local page, 30 s after the start, then 15 s at rest;
every browser maximized at 2560×1440; 3 runs each (medians, per-run totals in
brackets); `raw/results/final/light_*`.

| | total PSS | main | renderers (n) | glibc in use | idle CPU, wake-ups/s |
|---|---|---|---|---|---|
| I.K.E. 1.1.35 Balanced | **635** (663, 635, 627) | 488 | 102.8 (2) | 318 MB | 0.0 %, 0.4 |
| I.K.E., spare renderer off (`--disable-features=SpareRendererForSitePerProcess`) | 629 (639, 626, 629) | 490 | 91.5 (1) | 318 | 0.0 %, 0.3 |
| Falkon 26.08.3 (its AdBlock on) | **570** (580, 570, 557) | 447 | 76.4 (1) | 321 | 0.3 %, 14.3 |
| Minimal PyQt6 browser | **517** (517, 517, 504) | 397 | 73.1 (1) | 276 | 0.0 %, 0.3 |

The minimal PyQt6 browser costs less than Falkon: **Python and PyQt6 are not
where the difference is.** Falkon's own AdBlock (EasyList) and features cost it
≈ 50 MB over the bare engine; I.K.E.'s cost it ≈ 118 MB. An earlier batch
(`var/light_*`, the same pages, Falkon's window then smaller) gave I.K.E. 673,
Falkon 516, minimal 509 MB: in that batch glibc also kept 44–66 MB of freed
memory in I.K.E.'s main process right after the start (`malloc_trim` gave it
back), in the final batch 0.3 MB — the start-up share of L-2 depends on the
run; the share that comes with browsing (7.2) appeared in every batch.

What the ≈ 118 MB over the bare engine are (main process unless stated;
variant runs of `var/`, tracemalloc and heaptrack of `anat*`, `ht/`):

| Item | MB | How it was measured | Class |
|---|---|---|---|
| AdBlock engine (Rust, adblock-rust 0.13.6) | ≈ 26–30 | glibc in use with and without AdBlock: 316 → 280 (36 MB with the scriptlet index); heaptrack: 30.4 MB peak inside `ike_adblock.abi3.so` | A/B |
| Scriptlet index (Python dicts: 24,013 domains, 37,545 rules) | **14.4** | tracemalloc: `scriptlets.py:389` (`json.loads` of the 3.4 MB cache) | B |
| Other Python of I.K.E. (271 modules, the interface's objects) | ≈ 20 | tracemalloc total 40.8 MB, minus the 14.4 above and ≈ 5 of the test hook itself; the minimal browser's own Python ≈ 8 MB (PyQt6) | A/B |
| Interface (Qt widgets, icons, styles, shield) | ≈ 10–15 | the rest of the main process after a trim | A |
| Memory freed but kept by glibc | 0–66 | `malloc_trim(0)` at the end of each run (above) | B (L-2) |
| Chromium's spare renderer (Site Isolation keeps one warm) | ≈ 6–11 | the run with it off: one renderer less, the page's own a little larger | A/F |
| I.K.E.'s page scripts in the page's renderer | ≈ 14–19 | Balanced 102.6 vs Off 88.8 renderers (`var/`); Kontrol/Maximum 108.0 | A/B (12) |

### 7.2 After real browsing: the 250 MB

Five real sites one after the other in one tab (en.wikipedia.org/wiki/Linux,
bbc.com/news, ansa.it, amazon.it, repubblica.it; each loaded, 6 s, scrolled).
2 runs each, `raw/results`: `ret/`, `alloc/`, `alloc3/`.

| | total PSS | main | renderers (n) | `malloc_trim` gives back | glibc system / in use |
|---|---|---|---|---|---|
| I.K.E. Balanced | 1225 / 1240 | **713 / 724** | 452 / 456 (3) | **189 / 146** | 553 / 344 MB |
| I.K.E. without AdBlock | 1159 / 1127 | 610 / 590 | 490 / 477 (4) | 123 / 94 | 456 / 317 |
| Falkon (window ≈ 1920×1080) | 1015 / 947 | 554 / 486 | 395 (1) | 100 / 40 | 424 / 302 |
| Falkon maximized (2 h later: heavier pages that hour) | 1235 / 1203 | 550 / 574 | 620 / 565 (2) | 43 / 72 | 415 / 356, 441 / 345 |
| Minimal browser | 1036 / 1021 | 540 / 538 | 429 / 417 (1) | 50 / 67 | 403 / 312 |

This reproduces the owner's observation: **about 250 MB more than Falkon**
after a few sites (≈ 200 MB of it in the main process, ≈ 60 MB in the
renderers). The main process is the key:

- **≈ 85–100 MB more memory that glibc keeps after it was freed** (I.K.E.
  127–189 MB in three batches, Falkon 40–100, minimal 50–67). Qt WebEngine is built with the system
  allocator (Chrome uses its own PartitionAlloc), so every Qt WebEngine browser
  keeps some; I.K.E. keeps about twice as much. Cause, measured: glibc raises
  its `mmap` threshold by itself each time a large block is freed (it starts at
  128 KB and follows the largest block freed, up to 32 MB). I.K.E. frees large
  blocks often: the engine's deserialisation at start, the 3.4 MB scriptlet
  text, and the **read-backs of the whole page** (`QWidget::grab()` of a
  2560×1440 view: 13.6 MB, plus the same again for the mirrored copy; heaptrack:
  `QImageData::create` 50.7 MB at the peak, from `QWidget::grab →
  QImage::mirrored_helper`) taken for the tab previews (`tabpreview.py:44`)
  and the page fade (`pagefade.py:76`). After that, blocks of that size come
  from the heap and its holes are never given back. Fixing the threshold in
  the main process alone (one `mallopt` call) brings the main process down to
  Falkon's level (7.3).
- **≈ 40–45 MB of live data**: the AdBlock engine and the scriptlet index
  (in use: I.K.E. 344–348 MB, without AdBlock 317–323, Falkon 301–302).
- **≈ 60 MB in the renderers**: I.K.E.'s page scripts in every document
  (fingerprint.js and the others, 12), the renderers Site Isolation adds for
  the pages' cross-site frames, and the spare renderer (≈ 6–11 MB); Falkon and
  the minimal browser keep one renderer for a tab and its frames.

### 7.3 The allocator: what one line can recover

Same 5-site tour; the main process at the end (no final trim), 2–3
interleaved runs. Only the main process was changed (renderers are untouched
by these options except where noted).

| Option | main PSS | left for a trim | main-process CPU of the tour |
|---|---|---|---|
| glibc as shipped | 710–726 | 127–189 | 71–90 s |
| `mallopt(M_MMAP_THRESHOLD, 256 KiB)` in `ike_boot.py` before Qt starts | **522–531** | 1–4 | 92–96 s |
| `malloc_trim(0)` ≈ 5 s after each page | **548–575** | ≈ 0 | 88–92 s (each call 2–11 ms) |
| `GLIBC_TUNABLES=glibc.malloc.arena_max=2` | 634–683 | 92–138 | — |
| jemalloc (`LD_PRELOAD`, every process) | 522–542 | — | 65–68 s total |
| mimalloc (`LD_PRELOAD`, every process) | 698–709 | — | worse |
| `GLIBC_TUNABLES=…mmap_threshold=262144` (every process) | 527–528 | 2–3 | renderers +200 MB, tour CPU 110 s |

**7.3b — every browser on the same five sites in the same hour** (11:51–11:59,
one run each; `raw/results/final5/`):

| | total PSS | main | renderers | glibc kept (trim gives back) |
|---|---|---|---|---|
| Chromium 158 | **1,100** | 218 (+ GPU process 98) | 704 (13) | — (PartitionAlloc) |
| Minimal PyQt6 | 1,215 | 577 | 573 (2) | 118 |
| Falkon | 1,443 | 633 | 745 (2) | 116 |
| **I.K.E. 1.1.35** | **1,525** | 721 | 743 (4) | 150 |
| **I.K.E. + `mallopt` (R-M1)** | **1,346** | **530** | 756 (4) | 3 |

With the one-line allocator setting I.K.E. used **less memory than Falkon**
on the same sites in the same hour.

The two first options need no new dependency and give back **160–185 MB**
after a few sites, more over a long session. The CPU difference is within
the noise of real sites (their own content changed between runs: renderer
totals moved from 451 to 775 MB between batches); a `mallopt` threshold makes
every large block a fresh `mmap` (zeroed pages), a cost of a few per cent of
the main process at most. Load times of the five pages did not change
(1.0–1.5 s, 2.0–2.4, 5.0–6.4, 0.4–0.8, 2.3–3.0 s with every option).

### 7.4 The rest of the list asked for

| Asked | Measured |
|---|---|
| Python | interpreter + modules ≈ 11 MB of code objects (tracemalloc `importlib` 11.9 MB, enum classes of PyQt6 5.4 MB, shared with any PyQt6 program) |
| PyQt6 | = the minimal browser: no difference with Falkon's C++ |
| Qt WebEngine | ≈ 275 MB in use in the main process of every Qt WebEngine browser here (most of it the software renderer and the compositor; not representative of a GPU) |
| AdBlock engine | ≈ 26–30 MB (Rust) + its transient at start (part of what glibc keeps, L-2) |
| Filter lists | their text is not kept in memory: the engine is deserialised from its 29.5 MB cache; the text is read only for a rebuild |
| Scriptlets | 14.4 MB of Python objects for 24,013 domains (most sites have none) |
| Anti-fingerprinting | renderer side: ≈ 14 MB per light page at Balanced, ≈ 19 at Kontrol/Maximum; the script source 335 KB per document (12) |
| NPL / EPL | font masks at Kontrol: ≈ 7 MB per document (13) |
| Dark Engine | ≈ 2–4 MB per light page (dark run 104.8 vs 102.6); 119 KB of source per document once installed |
| Interface | ≈ 10–15 MB (Qt widgets, icons) plus the dialogs kept (15) |
| Images and background | the new tab photo: ≈ 118 MB per open new tab page (17) |
| Fonts | fontconfig 0.6 MB (heaptrack) |
| Cache | 512 MB disk cache (on disk, not in memory) |
| WebEngine profiles | one; the font check makes a second, off the record, at a first start and keeps it (L-3) |
| Renderer processes | one per site (Site Isolation) + one spare (≈ 6–11 MB) |
| GPU process | none in Qt WebEngine (a thread of the main process) |
| Background services | Plasma integration (D-Bus), the update check: no measurable memory |
| Started early | the AdBlock engine and the scriptlet index at start (needed before the first request); the scriptlet index could be loaded per site instead (25) |

## 8. CPU

| Where | Measured | Comment |
|---|---|---|
| Start, light page | 1.9–2.1 s of CPU over 30 s (all processes; Falkon 1.4, minimal 1.2) | the engine deserialised (29.5 MB), the interface built, the first page |
| Loading real pages, main process | **45 %** of a core per site against 35–37 % (19) | request check in the interface thread (11.5 µs each), cosmetic filters twice (C-1), shield, icon fades, read-back of the page for the tab preview (C-5) |
| Loading real pages, renderers | 31 % against 27–30 % | page scripts (12) |
| Pages with frames at Kontrol/Maximum | ≈ 150 ms per document | font masks (13) |
| Speedometer (in-page JavaScript) | −5.6 % Balanced vs Off; −9.9 % Dark Engine | 12, 14 |
| Dark Engine on a 20,000-rule style sheet | ≈ 2.4 s once | 20 |
| At rest | ≈ 0 %, except the new tab page in front (≈ 45 % here) | 10, 17 |
| Interface operations | menus and panels with effects off: no stall above 50 ms (max 7–32 ms); Settings 565–728 ms; a new private window 418–552 ms | 15 |

Python is not a bottleneck anywhere measured: the request check costs 11.5 µs
per request with the Rust engine's call included, the interface thread's
work per site is ≈ 0.5–0.9 s over a 15 s visit, and no Python function showed
up as a hot spot. The CPU that matters is the engine's (Chromium) and the
pages' own; I.K.E.'s visible shares are the per-document scripts and the new
tab page's animation.

## 9. GPU

Without a graphics card the GPU could not be measured; what could be said:

- Qt WebEngine has no GPU process: its GPU thread (`Chrome_InProcGp`) runs in
  the browser's main process, for I.K.E., Falkon and the minimal browser
  alike. Here it used ≈ 125 MB of the main process (heaptrack: libgallium 91
  MB, libLLVM 35 MB mapped) in every Qt WebEngine browser: on a real card this
  is video memory and driver memory instead.
- **The work I.K.E. gives the GPU** was measured by its CPU cost on llvmpipe,
  which is proportional to what a GPU must draw: the new tab page's logo light
  (17 frames a second while shown, 17); the read-backs of the page for the tab
  previews and the page fade (C-5: on a GPU a read-back also stalls the
  pipeline, 8 ms measured in 1.1.23); the glass panes' `backdrop-filter:
  blur(12–14px)` over the fixed 4K photo of the new tab page (`newtab.html:42,
  52, 127`) and the `filter: blur(40px)` layer of the edit mode
  (`newtab.html:383`), redrawn when anything under them changes.
- Everything else of the interface is drawn by Qt in software already (the
  widgets, the shield, the counters) and costs nothing measurable at rest.
- Not measurable here: video decoding (VA-API), WebGL, compositing cost on old
  GPUs. The owner's real machine (any GPU, ≥ 10 years old) is the place to
  measure the new tab page's frames per second and the GPU's load with
  `nvtop`/`intel_gpu_top`/`radeontop` (29).

## 10. The browser at rest

**I.K.E. at rest is very quiet — except for its new tab page.**

| Situation (nothing touched) | I.K.E. | Falkon | Minimal |
|---|---|---|---|
| One light page, 15 s window after 30 s | 0.0–0.1 % CPU, **0.4 wake-ups/s** | 0.2–0.3 %, 14 /s | 0.0 %, 0.3 /s |
| Kontrol / Maximum / Dark Engine, same page | 0.1–0.2 %, 3.6–3.7 /s (V8's idle tasks) | | |
| New tab page in front | **41–46 %, 480–490 /s** (17) | | |
| New tab page, effects off or logo light off | 0.1–0.2 %, 1–3 /s | | |
| New tab page in a background tab / window minimized | 0.03 % / 0.0 % | | |
| 5 / 10 / 20 / 50 tabs of local pages (one with a canvas animation and a 10 Hz timer in each six) | 0.5 / 0.9 / 0.6 / 0.1 % — 3.7 / 7.7 / 12 / 2.3 /s | 0.5 / 0.5 / 1.5 / 0.2 % — 18 / 24 / 29 / 29 /s | 0.0 / 0.1 / 0.2 / 0.1 % — 1 / 2 / 4 / 5 /s |
| A page with a running canvas animation in front | 246–249 % (the page's own work, G) | | |
| The same page in a background tab | 0.7–0.8 %, 61–63 /s (Chromium's throttling of background timers, F/G) | | |
| 15 minutes, two tabs (local page + Wikipedia), memory every 30 s | **0.01 %, 0.3 /s; 743–745 MB, flat** | 0.27 %, 14.3 /s; 692–702 MB | 0.00 %, 0.2 /s; 558 MB, flat |

- The interface process has **three live timers at rest** (18) and no polling:
  the update check (1 h), the session save (1 min), the sleep check (1 min).
- Animations that look still do not keep timers: the shield's interference
  animation runs only while a state is shown and the button is visible
  (`interference.py`), the octagon's confirmation once per load, the logo's
  pulses only while the new tab page is visible; the loading mark only while a
  tab loads (`loadingline.py`: shown only for loads over 0.15 s).
- **Hidden really means stopped**: minimized windows and background tabs
  report `visibilityState = "hidden"`, and the new tab page's pulse stops.
- What the sites do in the background (timers of a background tab) is
  throttled by the engine as in any Chromium browser; I.K.E. adds nothing to it
  (the background tab with a 10 Hz timer: the same 0.7 % in I.K.E. as the
  engine's 1 Hz alignment gives).
- Durations: 15 s, 20 s, 38–40 s windows (above) and 15 minutes: over 15
  minutes nothing grew (±2 MB) and nothing woke up more often. The 30-minute
  and longer sessions asked for were not run (4).

## 11. Protection levels

| | Off | Compatibility | Balanced | Kontrol | Maximum |
|---|---|---|---|---|---|
| Light page: total / renderers PSS (MB, 3 runs) | 657.5 / 88.8 | 661.5 / 91.1 | 672.7 / 102.6 | 678.9 / 108.0 | 679.2 / 108.1 |
| Light page: start CPU (all processes, 30 s) | 1.9 s | 2.0 s | 1.9 s | 3.5 s | 3.4 s |
| Light page at rest: wake-ups/s | 0.4 | 0.4 | 0.4 | 3.6 | 3.7 |
| Speedometer 3.1 (vs Balanced) | +5.6 % | — | — | — | — |
| 30-frame page: CPU over 10 s | 1 % | 1 % | 4 % | 45 % | 38 % |
| 20 tabs × 30 frames: renderers | 615 MB | — | 927 MB | **4,086 MB** | (as Kontrol) |
| 57 real sites: median CPU / PSS | 106 % / 1,135 MB | — | 81 % / 1,200 MB (2 h later) | — | 67 % / 1,036 MB |

- **Off keeps the engine loaded** (the main process is the same at every
  level: 526–529 MB): switching a level, or a site's level, never waits for a
  rebuild. Its memory is the AdBlock part of 7.1.
- **Compatibility and Balanced cost little per page** (+2 to +14 MB of
  renderer for a light page, ≈ 15 ms of CPU per document while it loads),
  **Kontrol and Maximum cost much more on pages with frames** (the font masks,
  13). Between Kontrol and Maximum there is no measurable difference in cost.
- On real sites a stricter level uses **less** CPU and memory than Off because
  it blocks more (19); at equal work (local pages) the costs are those above.

**Single protections.** The ones that can be switched off alone were measured
alone; the others share code paths that cannot be separated without changing
I.K.E., and were assessed by their code and micro-measurements:

| Protection | Measured | Result |
|---|---|---|
| AdBlock (ads, trackers, malware and phishing lists, scriptlets: one engine) | yes (`comp_adblock`, `comp_consent` off) | main process −90 to −117 MB (7); request check 11.5 µs; cosmetic CSS ≈ 1 ms per call, twice per navigation (C-1) |
| Tracker, malware, phishing blocking | part of the same engine and lists | the Online Malicious URL list is the largest list (12.5 MB of text, 113,992 lines); its share of the engine's memory was not separated (the engine is built from all lists at once) — H |
| Cookie-banner handler (`consent.js`) | partly (synthetic page) | up to 24 attempts per document and frame over ≈ 19 s (C-4) |
| Anti-fingerprinting (EPL) | by level | 12 |
| Frame protection (frame guard) | by code | a MutationObserver only while the document is parsed (1.1.18); not separated |
| Worker protection | by code | workers' own script fetched by the worker (1.1.25), +10 ms per worker from a file at Kontrol/Maximum (earlier studies); no worker-heavy page here |
| NPL | yes | 13 |
| Engine Privacy Layer's header reducer | by code | in the request check above (11.5 µs includes the engine; the header work is the rest of the ≈ 33 µs) |
| Scriptlets | yes (memory) | 14.4 MB of index; per-host script build 0.07 ms |
| Cookie management (third-party cookies blocked) | engine setting | no cost found |
| Local network protection (LNA) | engine features | no cost found |
| Request interception | yes | 11.5 µs per request in the interface thread; ≈ 9 % of a core more in the main process during real loads (19) |
| Automatic HTTPS | engine + a set of upgraded hosts | no cost found |
| Tracking redirects (debounce, bounce tracking) | by code | a dict of 590 rules; no cost found |
| Incompatibility diagnosis | by code | event-driven, capped probes (18) |

**Work done while a protection is off**: fingerprint.js runs in every document
at Off too (and returns early for what it does not apply: its cost at Off is
inside the Off figures above); the Dark Engine stays installed after dark mode
is turned off (C-3); the AdBlock engine stays loaded at Off (by design, above).

## 12. Anti-fingerprinting (Engine Privacy Layer)

The EPL is mostly one profile script, `content` (`shields.py:1840-1873`):
`fingerprint.js` (241 KB) with its configuration inlined (the Public Suffix
List's codes, 35 KB; the findable fonts, 15 KB; levels, keys, sites): **335 KB
of source in every document and every frame**, in the page's own world, at
document creation, at every level including Off (where it returns early for
the protections it does not apply). Its companion `content-2` (4.5 KB) and the
header reducer in the request check complete it.

| Measured | Result |
|---|---|
| Speedometer 3.1 (≈ 300 documents, mostly frames) | Off **+5.6 %** over Balanced, in each of 5 paired rounds (+3.8 to +11.8) |
| Renderer memory, one light page | Off 88.8 MB, Compatibility 91.1, **Balanced 102.6**, Kontrol 108.0, Maximum 108.1 (2 renderers each, the spare included) |
| Renderer memory per tab | ≈ 36–38 MB per tab of local pages against 27–31 for the minimal browser and Falkon: **+8–10 MB per tab** (21.1) |
| Request check (`request_action`) | 11.5 µs per request in the interface thread (the whole interceptor ≈ 33 µs: 1.1.18's own measure) |
| At rest | no timer of its own (no `setInterval`, no `requestAnimationFrame` in fingerprint.js); light page at Kontrol: 3.6 wake-ups/s (V8's idle tasks of a larger heap), 0 % CPU |

The 5.6 % of Speedometer is consistent with the cost the earlier studies
measured per frame (≈ 2.5 ms, 1.6 of it the WebGL identity's setup) multiplied
by Speedometer's many frames; earlier single runs (1.1.23, 1.1.33) found no
difference because a single run's noise (5–10 %) hides it. **Where it costs**:
the script runs in every frame even where nothing it protects is used. Its
source is the same for every document of a session (the configuration changes
only with the settings), so V8 already compiles it once per renderer: the cost
is its execution, the wrapping of hundreds of functions per document.
Possibility (25, R-EPL1): set up the parts that only matter when a page uses
them (the WebGL identity, audio, canvas, fonts) at the first call of the API
they protect, as the worker fonts already are (1.1.25). It changes protection
code (tier A): only with the owner's agreement and the fingerprinting tests,
and only where the protection stays identical (a lazy wrapper must still be in
place before any page script can read the real value).

## 13. Native Protection Layer

The NPL (1.1.34–1.1.35) is the engine's own font filter at Kontrol and
Maximum (`fontallow.py`: a fontconfig file that accepts only the common
families from the system's folders; 1.1.35: only Regular and Bold of the
single-script Noto families). It runs once, before Qt and the engine read
fontconfig: **no cost at run time** of its own. What it changes is the work of
the EPL: fingerprint.js masks only the names the engine can still find (321
here instead of 584 before 1.1.35).

Measured (one tab, a page with 30 same-site frames, CPU per 5 s window;
`raw/results/tabs2/cot_*`):

| | load: CPU in the first 10 s | at rest (after 25 s) | memory, one tab |
|---|---|---|---|
| Balanced | 26 % for 5 s | 0 % | 614 MB |
| Kontrol | **91 % + 35 %** (two 5 s windows) | 0 % | **826 MB** (+212 MB) |

The masks are made in **every document and frame** (`fingerprint.js:2638`,
`maskFonts`): ≈ 6–7 MB and ≈ 120–150 ms of CPU (every process, this
machine) per frame at Kontrol with 321 names (one tab: +212 MB and 3.7 s more
than Balanced for 31 documents; twenty tabs: 5.6 MB and ≈ 150 ms per document,
21.2; npl-review measured 12 MB and 36 ms of the page's own time with 588
names). That is the price of the font
protection at Kontrol and Maximum, already known and accepted; it matters on
pages with many frames (ads, embeds). It is not repeated work and stops when
the page has loaded (0 % at rest after 25 s). Twenty such tabs at Kontrol: 4.1 GB of renderers against
0.9 GB at Balanced and 0.6 GB Off (21.2).

The other NPL candidates (one fallback name, ReduceHardwareConcurrency, the
client hints switch) are owner decisions already documented in
`npl-review.md`; this study measured nothing new about them.

## 14. Dark Engine

### 14.1 Speedometer 3.1: the cost and 1.1.34 against 1.1.35

A local copy of Speedometer 3.1 (WebKit/Speedometer, branch `release/3.1`)
served from 127.0.0.1, one I.K.E. per run, the window 2560×1440. Six
**interleaved** rounds (each round runs every configuration once, so that the
machine's drift hits all of them alike); scores and the ratio to Balanced in
the same round. The Dark Engine of 1.1.34 is the file of the v1.1.34 release
(`777f223`) put in a copy of the 1.1.35 installation (the rest unchanged:
`darkengine.py` did not change between the two).

| Configuration | median score (range) | vs Balanced, paired median (per round) |
|---|---|---|
| Balanced, dark mode off | 8.48 (8.05–8.96) | — |
| Off | 9.00 (8.56–9.46) | **+5.6 %** (+5.6, +7.6, +4.4, +11.8, +3.8) |
| Chromium's own dark mode | 8.86 (7.74–9.07) | +2.7 % (−5.6 … +7.1): no cost |
| **Dark Engine 1.1.35** | 7.71 (7.07–8.43) | **−9.9 %** (−7.8, −0.5, −12.1, −14.0, −12.2, −5.8) |
| Dark Engine 1.1.34 | 7.97 (7.21–8.18) | −8.5 % (−9.5, −3.4, −10.1, −7.5, −10.4, −5.9) |
| 1.1.35 against 1.1.34, paired | | **−0.9 %** (+1.8, +3.1, −2.2, −7.0, −1.9, +0.1) |
| Falkon | 9.37 (8.23–10.00) | +7.6 % (noisy: −2.9 … +18.1) |
| Minimal browser | 8.64 (7.93–9.27) | +3.5 % (noisy) |

**The step from 10.8 % to 14.7 % of the release notes was not reproduced
here**: between the two Dark Engines the difference is −0.9 % with a spread of
±5 % between rounds, that is within the noise. A single Speedometer run on a
shared machine moves by 5–10 % (the scores of one configuration spread by
0.9–1.9 points here), so two single runs can easily show 10.8 and 14.7 with
the same code. The cost of the Dark Engine itself is real and stable: about
10 % (5–14 % per round), against 28–32 % for Dark Reader in the earlier studies.

### 14.2 Where the Dark Engine spends its time

An instrumented copy of `darkengine.js` (`scripts/mkapp.py --prof`: each
function wrapped with a timer, the four scheduled checks and the
MutationObserver's callback timed, per document, summed into the top page when
a document goes) on the same Speedometer run, 210 documents:

| Function (inclusive) | 1.1.35 calls | 1.1.35 ms | 1.1.34 calls | 1.1.34 ms |
|---|---|---|---|---|
| `begin` (the first pass over a document) | 210 | 15,188 | 210 | 15,236 |
| `tree` (a subtree: inline styles, then `visit` of every element) | 309,152 | 24,907 | 295,378 | 24,197 |
| `visit` (per element) | 4,531,991 | 19,714 | 4,159,312 | 19,280 |
| `sheetOf` (a style sheet) | 324,933 | 12,601 | 300,803 | 12,049 |
| `handle` (a batch of the page's changes) | 1,211 | 10,946 | 1,183 | 10,155 |
| MutationObserver callback | 1,475 | 3,970 | 1,463 | 3,477 |
| `lookAt` / `look` (pictures) | 6,900 | 3,221 | 6,790 | 3,670 |
| the check at 500 ms | 64 | 1,049 | 33 | 258 |
| `halos` / `seenNow` | 131 / 90 | 589 / 584 | 100 / 51 | 337 / 290 |
| `animations` (new in 1.1.35) | 90 | 481 | — | — |
| `grown`, `scanRoots`, `shadow`, `adopted` | | 330, 204, 176, 127 | | 311, 219, 153, 101 |
| `checkIcons` + `iconColours` (new in 1.1.35) | 274 | 6 | 243 | 2 |
| sum of the engine's own time per document (`stats.ms`) | | **27,941** | | **26,362** |

(The wrappers make the small, very frequent functions look heavier than they
are: `visit` is called 4.5 million times. The relative weights hold.)

- **More than half of the time is the first pass** over each new document
  (`begin → tree → visit → sheetOf`), and nearly all the rest the page's
  changes (`handle → tree`). Speedometer creates a document per test and
  changes its DOM thousands of times: this is the case the engine is slowest
  at, by construction. **The scheduled checks (500 ms, 1.5 s, 4 s, 10 s) are
  ≈ 4 % of the engine's time here**; Speedometer's documents rarely live past
  1.5 s.
- **What 1.1.35 added costs ≈ 6 % more engine time** (27.9 s against 26.4 s):
  `animations()` (`document.getAnimations()` on every check: it brings the
  styles up to date, ≈ 5 ms a call here), the 500 ms check now running in
  more documents, the halos and the 25-point look; the icon checks
  (`iconsLater`, `iconColours`) cost nearly nothing (6 ms in total). 6 % of
  the engine's time is ≈ 0.6 % of the benchmark: invisible in the scores.

### 14.3 The scheduled checks (500 ms, 1.5 s, 4 s, 10 s)

`darkengine.js:2334`: after `begin()` each document runs, at the four times,
`hosts → shadow`, at 1.5 s `scanRoots()` (`querySelectorAll('*')` of the whole
document), `grown(true)` (every known sheet and every shadow root's adopted
sheets), `checkIcons()` → `iconColours(null)` (`querySelectorAll` of up to 100
icon selectors, then `getBoundingClientRect` and `getComputedStyle` of every
element not seen yet), `animations()` (`document.getAnimations()`) and
`halos(true)` (every `<img>`'s `getBoundingClientRect`, then 25 hit tests:
`elementFromPoint` and `getComputedStyle` up six ancestors). They run **whether
or not the page changed** since the previous check, in every frame of every
page (the engine runs in subframes). Each one forces a style recalculation
and a layout if the page has pending changes; on a static page they cost one
style/layout pass each (≈ 16 ms per document at 500 ms in Speedometer's
documents, measured). Proposal (25, R-DE1): skip a check when nothing
happened since the previous one (no mutation batch, no sheet growth, no
scroll, no `load` of a picture: the engine already knows all of these), and
`animations()` only when `document.getAnimations().length` changed — not
measured as a change, estimated at most the 4 % + 1.7 % of the engine's time
above.

### 14.4 Other Dark Engine measurements

| | result |
|---|---|
| Memory, light page | renderer 104.8 MB vs 102.6 without dark mode; main unchanged |
| At rest | 3.7 wake-ups/s on a light page (0.4 without): V8's idle tasks after the checks; 0 % CPU |
| New tab page with dark mode | the same 41 % (the logo's pulse, 17) |
| Installed in the profile | at the first page made dark (`darkengine.prepare → site → install`); taken out only when Chromium's dark mode is chosen or the component is off (`darkengine.forget`): **after dark mode is turned off it stays installed**, its 119 KB parsed in every document and frame, returning at once (`reg[topHost]` empty). Not measurable in time here (< 0.1 ms per frame estimated); cleanliness more than speed |
| Speedometer wall time | 85–100 s per run against 55 s without dark mode (the score counts only the measured parts; the engine also works between them) |

### 14.5 On the 57 real sites

Balanced with the Dark Engine against Maximum and Off of the same morning
(19): median load 2,536 ms (2,165–2,298 without), CPU per site 86.7 % (66.5 at
Maximum, 81.2 at Balanced two hours later), PSS 1,125 MB. The engine adds
≈ 0.3–0.4 s to the median load and a few points of CPU per site; scrolling
stayed at 59 fps median (slow frames 327 against 304–311).

## 15. Interface

The interface was driven through I.K.E.'s own methods (the hook), a plain page
in front (no new tab page animating behind), with an event-loop probe in the
interface thread (a 5 ms timer: a gap above 50 ms is a stall the user can
feel); `raw/results/stress/uifront_*`.

| Operation (count) | worst gap, effects on / off | stalls > 50 ms | CPU of the main process |
|---|---|---|---|
| Shield panel opened and closed (100) | 46 / 30 ms | 0 / 0 | 10 % |
| Dark mode panel (100) | 46 / 22 ms | 0 / 0 | 11 % |
| ☰ menu (100) | 14 / 20 ms | 0 / 0 | 8.5 % |
| Every window refreshed: bookmarks bar, icons (300) | 7 / 7 ms | 0 / 0 | 26 % for 2 s |
| New tab opened and closed (100) | 255 / 250 ms | 305 / 306 (≈ 3 per new tab) | 107 % |
| Window resized (200, 40 ms apart) | 261 / 281 ms | 208 / 209 | 72 % |
| Protection level changed (50) | 167 / 155 ms | 177 / 156 | 88 % (the page reloads) |
| Dark mode on/off (25) | 216 / 237 ms | 96 / 107 (the page reloads) | 87–94 % |
| Settings opened and closed (20) | **556 / 586 ms** | 29 / 31 | 43 % |
| Private window opened and closed (20) | **446 / 420 ms** | 76 / 81 | 51–81 % |

- Menus and panels are instant (no stall at all); the 1.1.23 and 1.1.35 work
  on the toolbar and the bookmarks bar holds.
- **Settings** builds ≈ 1,000 widgets at every opening (`dialogs.py`,
  `SettingsDialog`): one stall of ≈ 0.6 s here, every time (R-UI1). A **new
  private window** ≈ 0.4–0.45 s (a window, its toolbar and an off-the-record
  profile).
- New tab, resize, level and dark mode: the stalls are the engine's new
  frames composited in software in the interface thread (F-1): on llvmpipe each
  2560×1440 frame costs 50–250 ms. Not representative of a GPU; the same in
  every Qt WebEngine browser.
- The first dark mode on a site loads Dark Reader's lists (≈ 14,000 Python
  objects, once: lazy, correct).
- Window minimize/maximize: hidden pages stop drawing (10); restoring could
  not be driven by the program on Wayland (4).
- Tab previews: taken on hover or 0.6 s after a load (1.1.23), one read-back
  each (C-5). Vertical and horizontal tabs, the bookmarks bar, the address bar
  and its suggestions were not stress-tested one by one: no timer of theirs is
  alive at rest (18), and the 300 refreshes of every window cover the
  bookmarks bar.

## 16. Graphic effects

The interface effects (`ui_effects`, Settings → Interface effects) are cheap
**except two things**:

| Effect | Cost found | Class |
|---|---|---|
| The new tab page's logo light (with the name under the logo and its lights) | ≈ 45 % of a core here and ≈ 490 wake-ups/s while shown; ≈ 37 MB of layers; stops when hidden (17) | B (R-NT2) |
| Fade of a tab's icon, of the shield's, reload's and dark button's icons (`polish.fade_icon`) | **leaks** its animation and closures (L-1): +2 objects per tab, +1 per level change or dark toggle | D (R-L1) |
| Menus' and panels' fade (`effects.fade_in`: one `_Fader` per popup, reused) | none measurable: worst gap 46 ms with effects against 30 without, no stall | A |
| Page fade (`pagefade.py`) | one read-back of the page per navigation (13.6 MB transient, part of L-2) | B (R-M1 removes the memory part) |
| The shield's interference animation, the octagon's confirmation, the lines of the counter, the digits | only while a state is shown and the button is visible; none at rest; 0 stalls when the shield is used 100 times | A |
| Glass panes, shadows, transparency of the new tab page | part of the new tab page's frames (`backdrop-filter` over the fixed photo); nothing at rest without the logo's light | A |
| Loading mark of tabs | only for loads over 0.15 s (1.1.23) | A |

**With effects off everything else stays the same**: the same memory (± noise),
the same responsiveness, no object growth at all (21.3).

## 17. New tab page

One window 2560×1440, the new tab page shown, nothing touched; 38–40 s
windows after 15 s of start; `raw/results/idle/nt_*`.

| Configuration | CPU, % of one core (main / renderer) | wake-ups/s | total PSS | its renderer | main |
|---|---|---|---|---|---|
| Default (photo, logo light "full", effects on) | **45.8** (38.4 / 7.5) | **492** | 852 | 222 | 587 |
| No background photo | 41.6 (34.8 / 6.8) | 479 | 735 | 147 | 543 |
| Logo light off (`newtab_logo_fx: off`) | **0.10** | 1.2 | 813 | 185 | 584 |
| Interface effects off | 0.21 | 3.1 | 755 | 183 | 528 |
| Dark mode on | 41.4 | 478 | 802 | 220 | 537 |
| Default, window minimized | 0.00 | 0.6 | 842 | 216 | 582 |
| Default, page in a tab behind another | 0.03 | 1.8 | — | — | — |
| A second window showing a new tab page | 50.3 (both windows) | 537 | +310 | +122 | +190 |

- **The logo's light is the whole cost of a new tab page at rest.** With the
  light off the page is at 0.1 % of a core; with it, ≈ 45 % here and ≈ 490
  wake-ups per second, for as long as the page is in front
  (`newtab.html:917-972`: a pulse of ≈ 3 s moved by a timer every 60 ms, then 2 s
  of rest, 3 s after three pulses, forever). Most of the CPU is in the main
  process: every step changes `stroke-dashoffset`, opacity and masks of dozens
  of SVG strokes, which the engine cannot animate on the compositor alone, so
  each step means style, paint and a new frame, and Qt WebEngine then
  composites the whole 2560×1440 frame into Qt's scene graph. On llvmpipe that
  frame is drawn by the processor: **the 45 % is not what a real GPU costs**.
  On a real GPU the processor still prepares ≈ 17 frames a second and the
  wake-ups stay; the GPU draws them. It is the one item of the study that keeps
  the computer busy while nothing happens.
- **It stops where it should**: a minimized window and a tab behind another
  report `document.visibilityState = "hidden"` and the pulse stops
  (`newtab.html:968`); 0.0 %. Effects off, reduced motion and the battery saver
  stop it too.
- **The background photo costs ≈ 118 MB per new tab page**: 74 MB in the
  page's renderer (the 3840×2160 WebP decoded: 33 MB of pixels, plus the
  scaled copy and the glass panes' backdrop) and 44 MB in the main process
  (the compositor's surfaces). The file stays 4K on disk; the page draws it
  `cover` at 2560×1440. A second new tab page in another window decodes it
  again (+122 MB renderer); new tab pages in tabs of one window share nothing
  either (one renderer each). `newtabbg._default_content()` keeps the 1.7 MB
  file in the main process (`lru_cache`), served to each page.
- **The logo's light also costs ≈ 37 MB** of the renderer (185 → 222 MB):
  the layers of the animated strokes.
- Clock and weather: at rest they wake once a minute (`newtab.html:869`,
  1.1.23); not measurable. The edit mode (with its 40 px blur layer) and the
  widgets one by one were not measured separately; the photo at another size
  was (below).

**The photo at the screen's size, tried** (an experimental copy whose file is
the same photo scaled to 2560×1440; logo light off to keep the runs quiet; 2
runs each, `raw/results/misc/ntbg_*`): the page's renderer 184.4–184.7 MB with
the 4K file, **148.5–149.3 MB** with the 2560×1440 file (−36 MB), but the main
process 481–489 → **509–519 MB** (+28 MB): the total moved by −6 MB, within the
noise. With the image at the size of the viewport the engine keeps its
decoded copy in the GPU thread (the main process) instead of the renderer's
tiles; without a graphics card both are ordinary memory. **Not shown to save
memory here**; on a real GPU the decoded texture would be 14.7 MB instead of
33 MB of video memory — to be measured on real hardware before deciding
(R-NT1).

Proposal (25): let the logo's light rest after the first pulses until the
page is used again (R-NT2, a design decision for the owner; the look of a pulse
unchanged).

## 18. Secondary features

What runs in the interface process at rest, from the census of live
`QTimer`s (light page, 25 s after the start; `raw/results/anat.json.hook.json`):
**three**, every one justified — the hourly update and history check
(`app.py:131`), the minute's save of the session (`app.py:137`) and the
minute's check of tabs to put to sleep (`app.py:141`). Everything else is
event-driven:

| Feature | When it works | Cost found |
|---|---|---|
| Plasma integration (MPRIS, KRunner, downloads) | `plasma.py:162`: a 1 s poll **only while media plays** (`_poll.start()` at play, `stop()` at pause) | none at rest |
| Password manager | its script (21 KB) in the main frame only, ApplicationWorld, at DocumentReady; it stops watching once a login is filled (1.1.13) | ≈ 1 isolated world per page |
| Vault lock | a timer only while the vault is open (`vaultlock.py:70`) | none at rest |
| Page watcher | a 60 s timer only when watches exist (`watcher.py:99,116`) | none without watches |
| Incompatibility diagnosis (`incompat.py`) | single shots after evidence (`_schedule`), a capped number of probes per page (`MAX_PROBES`) | event-driven |
| Tab sleep | the minute's check above; suspends after 60 min | positive: −50 MB per sleeping tab (1.1.23's measure) |
| Favicons | `refresh_windows` 800 ms after a burst of icons (`app.py:93`); a refresh ≈ 2.5 ms since 1.1.35 | fine |
| User scripts | their index written 1.5 s after a change (`userscripts.py:525`) | none at rest |
| Weather, clock, greeting (new tab page) | once a minute while the page is shown | not measurable |
| Updater | once a day | none |
| Font check (`fontcheck.py`) | 15 s after a start without a cached answer (a first start, a font change) | its off-the-record profile stays until exit (L-3) |
| Media check (`mediacheck.py`) | once, its page and profile deleted afterwards (`_finish`) | none |
| Site resources window (Shift+Esc) | a 5 s check only while open or while a limit is set | none by default |

## 19. Real sites

57 public sites in seven groups (documentation, search engines, news, shops,
social and web apps, video, heavy pages: maps, WebGL demos, framework sites),
`scripts/sites.txt`. One tab, the sites one after the other: load (up to 25 s),
6 s, then 3 s of scrolling (15 slow steps, 15 fast ones) with every frame's
time measured in the page. CPU per site = every process during the load and
the 6 s. The full table (57 × 6 runs) is `raw/sites-table.md`.

**I.K.E., Falkon and the minimal browser, measured within the same hour**
(medians per site; `raw/results/sites/*_v2.json`):

| | load (ms) | CPU % (main / renderers) | total PSS (MB) | scroll fps (p95 frame) | slow frames (> 34 ms), all sites | blocked (ads + scripts) |
|---|---|---|---|---|---|---|
| I.K.E. Balanced | **2,037** | 81 (45 / 31) | **1,200** | 59 (16.8 ms) | 304 | 287 |
| Falkon | 2,604 | 74 (37 / 30) | 1,002 | 57 (16.8) | 396 | (its own list, not counted) |
| Minimal | 2,369 | 66 (35 / 27) | 968 | 59 (16.8) | 333 | 0 |

By group (median load ms / CPU % / PSS MB):

| group | I.K.E. Balanced | Falkon | Minimal |
|---|---|---|---|
| documentation (10) | 1,537 / 17 / 884 | 1,681 / 18 / 733 | 1,556 / 23 / 702 |
| search (5) | 1,295 / 61 / 985 | 591 / 80 / 813 | 2,204 / 52 / 800 |
| news (12) | 2,830 / 181 / 1,187 | 3,058 / 129 / 1,015 | 3,354 / 148 / 1,014 |
| shops (6) | 3,647 / 114 / 1,337 | 4,514 / 164 / 1,172 | 1,846 / 104 / 1,003 |
| social and apps (9) | 1,999 / 94 / 1,287 | 1,827 / 72 / 1,109 | 1,774 / 82 / 1,067 |
| video (6) | 3,058 / 106 / 1,568 | 3,872 / 97 / 1,305 | 3,697 / 112 / 1,371 |
| heavy (9) | 2,033 / 67 / 1,215 | 1,816 / 38 / 994 | 1,785 / 45 / 934 |

- **Pages load faster in I.K.E.** (−22 % against Falkon, −14 % against the
  bare engine, median): less is downloaded and run. Scrolling is as smooth
  (59 fps median, the same 95th percentile; fewer slow frames in total).
- **Memory: ≈ 200 MB more than Falkon**, the same gap as in 7.2 and 21.1, and
  growing along the tour as the allocator keeps memory (L-2): the tour is one
  tab, so this is the main process plus one or two live renderers.
- **The main process works more during loads** (45 % of a core against 35–37 %):
  the request check (≈ 33 µs per request, in the interface thread), the
  cosmetic filters (twice, C-1), the shield and its counter, the tab's icon
  fades and the loading mark, the tab preview's read-back after each load.
  Per site it is ≈ 0.5–0.9 s of CPU more over the ≈ 15 s of a site; the
  renderers' share is equal (31 against 27–30 %).
- News sites: I.K.E. 181 % against 129–148 %: the most blocked requests and
  cosmetic rules (12 blocked on a median news site, 42 on corriere.it).

**The levels and the Dark Engine on the same sites** (earlier the same
morning: compare with care, the sites' own weight changed by ≈ 190 MB of
median PSS between I.K.E.'s two Balanced tours at 08:00 and 10:20):

| | load (ms) | CPU % | PSS (MB) | resources | blocked |
|---|---|---|---|---|---|
| Maximum (08:28) | 2,187 | 66.5 | 1,036 | 78.5 | 458 |
| Off (08:41) | 2,165 | **106.2** | 1,135 | 86 | 0 |
| Balanced + Dark Engine (08:54) | 2,536 | 86.7 | 1,125 | 78.5 | 278 |
| Balanced (08:00, CPU not comparable: first tour) | 2,298 | — | 1,009 | 81 | — |

Off uses **more** CPU and memory than Maximum on real sites: what is not
blocked is downloaded and run. This is the "less consumption because more is
blocked" effect the brief warned about: it is not efficiency of the engine,
and the synthetic pages (20) measure the levels at equal work. The Dark Engine
added ≈ 0.4 s to the median load (2,536 against 2,187–2,298 ms) and ≈ 20 % of
CPU per site.

Not measurable or limited: X, Facebook, Instagram, Discord, WhatsApp Web and
Telegram Web show login pages to a visitor; Google Maps and the WebGL demos
drew no 3D (WebGL blocklisted on llvmpipe); YouTube's video was loaded, not
played at length; no CAPTCHA or wall was bypassed.

## 20. Synthetic benchmarks

**Speedometer 3.1**: 14.1 (levels and Dark Engine). MotionMark, JetStream and
Basemark: not run (4). The repository's own `tests/measure_*.py` were not
re-run as such: their methods (the test hook, `/proc` sampling) are the base
of this study's scripts, which add the other browsers, PSS per process kind,
wake-ups and the allocator.

**Local pages** (`scripts/` makes them; served from 127.0.0.1): 30 frames;
400 requests (small images); 12,500 DOM elements (2,500 table rows with a
button each, 5,000 CSS classes); a 20,000-rule style sheet; 120 images; a
canvas animation with CSS animations and a 10 Hz DOM timer. One I.K.E. per
level, each page loaded after `about:blank`, CPU of every process over the
10 s after the navigation, median of 2 rounds (`raw/results/synth/`):

| page | Off | Compatibility | Balanced | Kontrol | Maximum | Balanced + Dark Engine |
|---|---|---|---|---|---|---|
| 30 frames | 1 % | 1 % | 4 % | **45 %** | **38 %** | 16 % |
| 400 requests | 25 % | 13 % | 8 % | 16 % | 14 % | 13 % |
| 12,500 elements | 2 % | 6 % | **14 %** | 8 % | 9 % | 13 % |
| 20,000 CSS rules | 1 % | 2 % | 3 % | 2 % | 2 % | **24 %** |
| 120 images | 2 % | 8 % | 4 % | 5 % | 8 % | 1 % |
| canvas + animations | 251 % | 245 % | 254 % | 258 % | 253 % | 239 % |

- **Frames at Kontrol/Maximum**: the font masks again (13, 21.2).
- **A big style sheet with the Dark Engine**: 20,000 rules mapped into an
  override sheet: ≈ 2.4 s of renderer CPU once, +240 MB of renderers in that
  run (the override sheet and the colour caches).
- **Many elements at Balanced** (14 % against 2 % Off): the cookie-banner
  handler (`consent.js`: up to 600 of the page's 2,500 buttons read with
  `innerText` at each of up to 24 attempts) and the generic hiding rules'
  collection of 6,000 classes and ids; not separated (C-4).
- The rest is within the noise of two rounds (the 400-request page shows the
  noise: Off cannot cost more than Balanced there, both skip same-site
  requests).
- An animated page costs the same at every level: its own work (G).

## 21. Stress tests

### 21.1 Scaling with tabs

Local pages in rotation (light, 120 images, 12,500-element DOM, canvas
animation + 10 Hz DOM timer, 30 frames, 20,000-rule style sheet); every
browser maximized, the same settle time (40 + 2 s per tab), then 15 s at rest;
`raw/results/tabs3/`.

| Tabs | I.K.E. total / main / renderers (n) | Falkon total / main / renderers | Minimal total / main / renderers |
|---|---|---|---|
| 1 | 687 / 541 / 102 (2) | 579 / 456 / 76 | 504 / 384 / 73 |
| 5 | 842 / 544 / 260 (6) | 713 / 458 / 216 | 664 / 421 / 204 |
| 10 | 1054 / 579 / 438 (11) | 848 / 460 / 352 | 777 / 409 / 331 |
| 20 | **1406** / 587 / 785 (21) | **1144** / 504 / 605 | **1050** / 460 / 555 |
| 50 | **2560** / 704 / 1822 (51) | **2097** / 657 / 1406 | **1844** / 533 / 1277 |

- Growth is **linear** for every browser, nothing runs away: I.K.E. +38 MB
  per tab (renderers ≈ 36 MB each), Falkon +31, minimal +27.
- **I.K.E.'s renderers cost ≈ 8–10 MB more per tab** than the same engine
  without anything (+30–35 %): its page scripts in every document (12),
  frames included (the 30-frame page counts 31 documents). At 50 tabs the
  renderers are 545 MB of the 716 MB between I.K.E. and the minimal browser
  (one more renderer, the spare, included); the main process accounts for the
  rest (+171 MB: the AdBlock data and the memory the allocator keeps, 7).
- At rest every browser is near zero (I.K.E. 0.1–0.9 %, 2–12 wake-ups/s).
- An earlier run of this test with an error of method (the measurement of
  I.K.E. started as soon as the last tab was opened, before the pages had
  loaded) showed I.K.E. at 13.5 % "at rest" with 50 tabs; repeated properly
  it is 0.13 %. Kept in `raw/results/tabs/` and not used.

### 21.2 Twenty tabs of 30-frame pages (620 documents)

Same-site frames (a small styled document each), 120 s after the tabs were
opened, then 20 s at rest; `raw/results/tabs3/iframes20_*`.

| | total PSS | renderers (21) | main | CPU to load (all processes) | at rest |
|---|---|---|---|---|---|
| I.K.E. Off | 1455 | 615 | 805 | 17 s | 0.15 % |
| I.K.E. Balanced | 1770 | 927 (**+0.5 MB per document**) | 808 | 26 s | 0.0 % |
| I.K.E. Kontrol | **4933** | **4086** (**+5.6 MB per document**) | 812 | **111 s** | 0.05 % |
| Minimal browser | 1449 | 551 (20) | 863 | 14 s | 0.10 % |

At Kontrol (and Maximum, the same masks) each document and frame gets the
font masks of fingerprint.js (`maskFonts`, 321 `FontFace` objects): ≈ 5.6 MB
and ≈ 150 ms of CPU per document on this machine. It ends when the page has
loaded (nothing at rest), but on pages made of frames it is by far the
largest single cost of a protection level. On real sites it is partly paid
back by the frames Kontrol and Maximum block (19).

### 21.3 Repeated operations

One I.K.E., the internal hook (`scripts/hooks/ui_stress.py`, `leak.py`);
Qt objects under the windows, Python objects, the main process after a trim:

| Operation × count | Effects on | Effects off |
|---|---|---|
| Shield panel opened and closed × 100 | +14 Qt objects (made once) | +10 |
| Dark mode panel × 100 | +96 (the panel, made at first use) | +92 |
| ☰ menu × 100 | +4 | 0 |
| Refresh of every window (bookmarks bar) × 300 | 0 | 0 |
| New tab opened and closed × 100 / × 300 | **+201 / +600** | 0 |
| Tab with a page opened, navigated, closed × 200 / × 300 | **+457 / +734** | 0 |
| Window resized × 200 | 0 | 0 |
| Protection level changed × 50 | +59 (the shield's icon fade: L-1's pattern, a replaced fade never deleted) | 0 |
| Dark mode on/off × 25 | +26 (the dark button's icon fade, the same) | 0 |
| Settings opened and closed × 20 / × 30 | +3,594 once (the last dialog kept), then 0 | the same |
| Private window opened and closed × 20 / × 30 | +109 actions once, then 0 | the same |

The only growth that does not stop is L-1 (22). Memory after a trim at the
end of the whole sequence: 500 → 623 MB with effects on, 494 → 564 MB with
effects off (the engine's caches and the pages' leftovers; the in-use part
went 297 → 350 MB and 297 → 306 MB respectively).

Interface responsiveness during these operations: (15).

### 21.4 Long session

15 minutes untouched with two tabs, memory every 30 s (`raw/results/final/long_*`):
I.K.E. 743–745 MB (flat), Falkon 692–702 MB, minimal 558 MB (flat); CPU 0.01 %,
0.27 %, 0.00 %. Nothing accumulates at rest; the growth found (L-1, L-2) comes
with use, not with time.

## 22. Confirmed memory leaks

### L-1 (D, confirmed): the fade of a tab's icon keeps its animation, its closures and the closed tab

`polish.fade_icon()` (`ike/polish.py:262-302`) makes a `QVariantAnimation(owner)`
whose parent is the **window** (`window.py:1640`: `polish.fade_icon(self,
id(view), old, ic, …, lambda icon, v=view: self._show_tab_icon(v, icon))`). At
the end `done()` only takes it out of the dict `_ike_icon_fades`; the
animation is never deleted, and it keeps its two closures (`step`, `done`),
the two icons (`old`, `new`, often a `BlendIconEngine`) and, through `apply`,
the Python object of the **tab's view** with everything in its `__dict__`
(its preview picture, `last_icon`…). The key is `id(view)`, new for every
tab, so nothing is ever reused. Measured with interface effects on
(`raw/results/leak/`):

| cycles | animations children of the window | Qt objects | Python objects | QPixmaps kept (MB) |
|---|---|---|---|---|
| start | 9 | 928 | 108,437 | 4 (0.2) |
| 150 tabs opened, loaded 2.5 s, closed | **351** | 1,270 | +45 per tab (closures, functions, QIcon, dict) | **46 (5.0)** |
| 300 new tabs opened and closed (another run) | 609 | 1,528 | +31.5 per tab | — |
| then 300 pages opened and closed | +734 | 2,262 | +45 per tab | — |

≈ 2.3 animations, ≈ 2.7 icons and ≈ 35–50 KB per tab ever opened, until
the window is closed: small per tab, unbounded (1,000 tabs in a long session:
≈ 2,300 dead animations under the window, every `findChildren` of the window
slower, ≈ 40–50 MB). **With interface effects off there is none** (Qt objects
1,011 → 1,011 after the same cycles). Fix (one line, no visible change):
`anim.finished.connect(anim.deleteLater)` and `deleteLater()` where a running
fade is replaced (`anim.stop()` in the same function); the same pattern
should be checked in `pop_in` (`window.py:2980`).

### L-2 (D-like, confirmed): memory glibc keeps after it was freed

Not a leak of I.K.E.'s objects but the effect is the same for the user: the
main process grows with browsing and does not shrink (7.2, 7.3). After 5
sites 146–189 MB, after the stress run of 21 more than 470 MB free inside the
heap (`mallinfo`, before the probe's own trims). Cause and fix in 7.2–7.3.

### L-3 (D, confirmed, small): the font check keeps its off-the-record profile

`fontcheck.Checker._run` (`ike/fontcheck.py:133-141`) makes an off-the-record
`QWebEngineProfile(self)` and a page; `_end` deletes the page but never the
profile, and the `Checker` lives as long as the browser. Measured 50 s after a
start without the cached answer (`raw/results/misc/fontcheck_*`): **2 profiles
alive instead of 1**, the main process 521.8 MB against 503.7 MB with the
answer cached (one run each; ±10 MB noise). Only on a first start or after the
installed fonts changed. Fix: `deleteLater()` of the profile after the page
(as `mediacheck.py` already does, the page first).

### Not leaks (checked)

| Suspected | Result |
|---|---|
| Settings dialog | the last one closed stays (≈ 1,000 widgets, ≈ 3,600 Qt objects, ≈ 11 MB) until the next opening deletes it (`app.py:1334 _show`); 30 openings: no growth after the first. By design; it could be deleted on close (B) |
| Private windows | 30 opened and closed: Qt objects flat after the first (its menus, 109 actions, made once) |
| Bookmarks bar (fixed in 1.1.35) | 300 refreshes of every window: its actions stay at 3 (the fix holds) |
| Logo pulses (fixed in 1.1.35) | no animation left between two pulses (the page's own counter, `drop()`) |
| `shields.stats`, `closed_tabs`, `upgraded`, `lan_blocked` | per-host counters popped at each navigation; closed tabs capped at 25 (`window.py:1708`) |
| Font check's profile | **confirmed, small (L-3)**: see below |
| Opening and closing a second window | main process +150 MB after it closed: allocator (L-2), not objects (Qt objects back to their count) |

## 23. Confirmed redundant work

| # | Where | What | Measured | Class |
|---|---|---|---|---|
| C-1 | `webview.py:181` and `:673` | the page's cosmetic filters (`blocker.cosmetic_css`, then the CSS sent to the page) are worked out on **`urlChanged` and again on `loadFinished`**: twice per navigation, and once more at every address change of a single-page site (YouTube, Reddit, X change it at every click) | 0.1–0.9 ms per call (first call of a session 12.6 ms), ≈ 31 KB of CSS and 1,072 selectors on news sites, sent with `runJavaScript` each time | C (small) |
| C-2 | `darkengine.js:2334` | the four scheduled checks run whether or not the page changed since the previous one; `animations()` asks the whole document's animations each time | ≈ 4 % + 1.7 % of the Dark Engine's time in Speedometer; one forced style/layout pass each | C |
| C-3 | `darkengine.py` install / `prepare` | the Dark Engine's 119 KB stays in the profile after dark mode is turned off, parsed in every document and frame, and returns at once | not measurable here (< 0.1 ms per frame, estimated) | C (cleanliness) |
| C-4 | `consent.js:118-131` (the cookie-banner handler) | up to 24 attempts per document **and frame** (`setRunsOnSubFrames(True)`), each a `querySelectorAll` of up to 600 buttons with `innerText` (a layout), over ≈ 19 s, even in frames that can hold no banner (an ad's frame, a video player) | not isolated: Balanced costs ≈ 15 ms of CPU per document more than Off while 620 frames load (fingerprint.js and this handler together, 21.2); nothing at rest | B |
| C-5 | `tabpreview.py:44`, `pagefade.py:76` | a full-size read-back of the page (13.6 MB at 2560×1440, then copied again by `QImage::mirrored`) to make a thumbnail, or to keep the picture of the page being left | 8 ms each (1.1.23's own measure) and the transient blocks behind L-2 | B |
| C-6 | `webview.py:181` (`urlChanged → _inject_cosmetics`) and the per-page `runJavaScript(_COLLECT_JS)` | the generic hiding rules are asked once per load (classes and ids of up to 6,000 elements); fine — but they are not asked again for content added later, while the per-URL CSS of C-1 is sent twice | — | C |

What was looked for and **not** found:

- **NPL and EPL do not do the same work twice.** At Kontrol/Maximum the
  engine (fontconfig, NPL) removes the families pages must not find, and
  fingerprint.js (EPL) masks only the names the engine can still find
  (`fontcheck.findable()`, 321 names on this system): two different jobs. The
  only shared input is the list of findable fonts, computed once and cached.
- The same document is not processed twice by I.K.E.'s scripts: each profile
  script runs once per document (Qt's injection), the Dark Engine guards itself
  (`window.__ikeDE`).
- The engine is not rebuilt when the settings are applied with the same lists
  (1.0.3) and is shared by every tab and profile (one per session).

## 24. Confirmed bottlenecks

| # | Bottleneck | Evidence | Class |
|---|---|---|---|
| E-1 | **The system allocator in the main process.** Qt WebEngine uses glibc's `malloc` (Chrome uses PartitionAlloc); with glibc's dynamic `mmap` threshold, I.K.E.'s large transient blocks (page read-backs, the engine's deserialisation, the scriptlet text) turn into heap holes that are never given back | 7.2–7.3: 127–189 MB kept after five sites, 0 with `mallopt` or a trim | E (with F) |
| E-2 | **Per-document page scripts.** fingerprint.js (335 KB with its configuration) runs in every document and frame at every level; at Kontrol/Maximum its font masks are ≈ 5.6 MB and ≈ 150 ms per document | 12, 13, 21.2: +8–10 MB per tab, Speedometer −5.6 %, 620 frames: 4.1 GB at Kontrol | A/B (protection by design) |
| E-3 | **The new tab page's logo light** runs a timer at ≈ 17 Hz and makes full frames while the page is shown | 17: 45 % of a core here, 490 wake-ups/s; 0.1 % without it | B |
| E-4 | **The Dark Engine's first pass and mutation handling** on documents that change much (`tree`/`visit` over every added subtree) | 14.2: > 90 % of its time | B |
| E-5 | **Opening heavy dialogs in the interface thread**: Settings ≈ 1,000 widgets built at each opening (one stall of 565–728 ms here), a new private window 418–552 ms | 21.3 lag probe | B |
| F-1 | Qt WebEngine composites each frame of the page into Qt's scene graph in the main process; on llvmpipe this dominates every animation's cost | 17, 9 | F |
| F-2 | No separate GPU process in Qt WebEngine: GPU and network share the main process with the interface | 9 | F |

## 25. Possible optimisations

Ordered by benefit for effort. "Measured" = the saving was measured on a
prototype of the change in this study (an experimental copy or an equivalent
switch); "estimated" = derived from the measurements, not built.

| # | Change | Saving | CPU | RAM | GPU | Smoothness | Complexity | Regression risk | Security risk | Compatibility risk | Maintenance | Priority |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **R-M1** | One `mallopt(M_MMAP_THRESHOLD, 256 KiB)` call in `ike_boot.py` before Qt starts (main process only) | **measured: −185 MB** main after 5 sites (713 → 529 MB), retention 127–157 → 1–4 MB | ≤ +3–6 % main (within noise) | ★★★ | — | = | 1 line | low (glibc only; no-op elsewhere) | none | none | none | **1** |
| **R-M2** | `malloc_trim(0)` a few seconds after a page has loaded / a tab closed, at most every 30 s, in a worker thread or when idle | **measured: −160 MB** (713 → 554 MB); each call 2–11 ms | = | ★★★ | — | = (off the UI thread) | ≈ 15 lines | low | none | none | none | 1 (alternative or complement of R-M1) |
| **R-L1** | `fade_icon`: `deleteLater()` the animation when it ends or is replaced (L-1); the same in `pop_in` | measured leak: 2.3 objects and ≈ 35–50 KB per tab ever opened, kept for the window's life | = | ★ (long sessions ★★) | — | = | 2–4 lines | very low | none | none | none | **1** |
| **R-L2** | Font check: delete its off-the-record profile after the page (L-3) | ≈ 18 MB once (measured, ±10) | — | ★ | — | — | 2 lines | very low | none | none | none | 2 |
| **R-NT1** | New tab photo served at the screen's size (scaled copy made once per screen size and kept on disk; the 4K original kept) | **measured here: −36 MB renderer, +28 MB main, total −6 MB (noise)**; on a GPU: 14.7 instead of 33 MB of texture (estimated) | − | ? | ★★ (estimated) | = | ≈ 40 lines (`newtabbg.py`) | low (visual: at the screen's size nothing is lost) | none | none | small | 5 (measure on a real GPU first) |
| **R-NT2** | Logo light: rest after the first pulses until the page is used (mouse, keys, focus), or a longer rest when calm; the pulse itself unchanged | estimated −45 % of a core here / ≈ 490 wake-ups/s → ≈ 0 when nobody looks | ★★★ (new tab at rest) | ★ (37 MB of layers while running) | ★★★ | = | ≈ 10 lines of `newtab.html` | low | none | none | none | 2 (**owner's design decision**) |
| **R-SC1** | Scriptlet index: keep the cache's JSON text (or a compact `{domain: offset}` table) and parse one domain's rules when a page of it loads (an LRU of parsed hosts) | estimated −10 to −12 MB of the 14.4 | = (a few µs per new host) | ★★ | — | = | ≈ 60 lines (`scriptlets.py`) | medium (scriptlets are tier-A protection code: tests must cover it) | must stay identical | none | small | 3 |
| **R-DE1** | Dark Engine: skip a scheduled check when nothing happened since the previous one; `animations()` only when the count of animations changed | estimated ≤ 4–6 % of the engine's time on dynamic pages; on static pages 4 forced style/layout passes per document | ★ | — | — | ★ | ≈ 20 lines | low–medium (pages that change without mutations: CSS-in-JS `insertRule`, shadow roots — the existing tests cover them) | none | to be checked with `tests/dark_engine/` | small | 3 |
| **R-DE2** | Dark Engine: uninstall it from the profile when dark mode is off for every site | ≈ 0.1 ms per frame (estimated) | ★ | — | — | — | ≈ 10 lines (`darkengine.py`) | low | none | none | none | 4 |
| **R-C1** | Cosmetic filters once per navigation (on `loadFinished`, or on `urlChanged` only when the host or path changed) | ≈ 1 ms and ≈ 31 KB of `runJavaScript` per navigation and per SPA address change (measured per call) | ★ | — | — | ★ (SPA) | ≈ 10 lines (`webview.py`) | medium (early hiding of ads before load must stay: keep the `urlChanged` call, drop the repeat) | ads shown a moment longer if done wrong | none | none | 3 |
| **R-PV1** | Tab preview and page fade: grab only the visible part needed (or skip the fade's read-back when the new page is a different site already drawn) | estimated: two 13.6 MB transients and ≈ 8 ms per read-back; part of E-1 (R-M1 removes the memory effect) | ★ | ★ (with R-M1: —) | ★★ (read-backs stall the GPU) | ★ | medium (Qt 6.12 bug with partial grabs, `tabpreview.py:51`) | medium | none | none | small | 4 |
| **R-EPL1** | fingerprint.js: install the heavy parts lazily (at the first use of the API they protect) where the protection stays identical | estimated: part of the +8–10 MB per tab and of the Speedometer −5.6 % | ★★ | ★★ | — | ★ | high | **high** (tier-A protection code; timing differences are themselves a fingerprint) | **must be reviewed** | medium | medium | 5 (study first) |
| **R-K1** | Kontrol/Maximum font masks: fewer `FontFace` objects per frame (e.g. masks only in frames that run scripts, or a shared mask set per renderer if the engine allows) | estimated: up to 5.6 MB and 150 ms per document | ★★★ on frame-heavy pages | ★★★ | — | ★★ | high | high | **must keep the protection identical** | medium | medium | 5 (NPL study) |
| **R-UI1** | Settings dialog: built in parts (pages on first view) or kept and reused instead of rebuilt; deleted on close | one 565–728 ms stall per opening here; ≈ 11 MB kept | ★ | ★ | — | ★★ | medium | low | none | none | small | 4 |
| **R-SP1** | Spare renderer off (`SpareRendererForSitePerProcess`) | measured: −6 to −11 MB | — | ★ | — | ✗ slower first paint of a new site | 1 switch | low | none | none | none | **not recommended** |
| **R-J1** | jemalloc in every process (`LD_PRELOAD` in the launcher) | measured: −190 MB main, −170 MB total | = | ★★★ | — | = | small, but a **new dependency** | medium (allocator change in Chromium processes) | to review | none | a package dependency | not recommended (R-M1 gives the same without it) |

What was considered and **not** proposed:

- Rewriting parts in Rust or C++: the hot spots found are an allocator
  setting, a page script's design and a page's animation; none is Python's
  speed (the request check costs 11.5 µs; Python's own memory ≈ 20 MB). No
  gain shown for a rewrite.
- Removing or weakening a protection, an effect or the photo.
- A different engine build: I.K.E. uses Arch's `qt6-webengine` by decision.

## 26. Overall estimate of recoverable resources

Without touching any protection, effect or feature (R-M1 or R-M2, R-L1, R-L2,
R-SC1, R-C1, R-DE1, R-DE2):

| Situation | I.K.E. today | after the changes (measured ▸ / estimated ▹) | Falkon |
|---|---|---|---|
| One light page | 635 MB (673 when the start leaves memory with glibc) | ▹ ≈ 625 (−10 R-SC1; −0 to −60 R-M1 depending on the start; −18 at a first start, L-3) | 570 |
| Five real sites | ≈ 1,230 MB, main ≈ 715 | ▸ main ≈ 530 (R-M1) / ≈ 555 (R-M2): **≈ 1,045–1,070** | ≈ 950–1,235 |
| A long session (hundreds of tabs opened and closed) | grows: L-1 (≈ 40–50 KB per tab) + L-2 | ▸ no growth from L-1; ▸ L-2 given back | — |
| New tab page left in front | ≈ 45 % of a core here, 490 wake-ups/s | ▹ ≈ 0 % with R-NT2 (owner's decision) | — |
| Speedometer with the Dark Engine | −9.9 % | ▹ −9 to −9.5 % (R-DE1: a few % of the engine's own time) | — |

**The answer to the owner's question**: of the 250–300 MB more than Falkon
seen after browsing, **≈ 150–200 MB can be recovered**, almost all of it by
one allocator setting (R-M1) and the two leak fixes, with no visible change.
What remains — ≈ 60–100 MB after a few sites, ≈ 8–10 MB per extra tab, and
much more on frame-heavy pages at Kontrol/Maximum — is what Site Isolation,
twelve filter lists and the per-page protections cost. Getting closer than
that would mean doing less protection work per page, which the brief excludes;
the studies R-EPL1 and R-K1 look for ways to do the same protection work
lazily, without a promise of results.

## 27. Risks and trade-offs

- **R-M1 / R-M2 (allocator)** change nothing the user sees and no protection.
  R-M1 makes every block above 256 KiB a fresh `mmap`: in this study the main
  process used 92–96 s of CPU for the tour against 71–90 s as shipped, within
  the drift of real sites but possibly a few per cent; R-M2 has no cost of its
  own but returns memory only when it runs (a peak can still be high between
  two trims). Either works only with glibc (Arch, CachyOS: always).
  `ike_boot.py` belongs to the start and update chain (tier B for the AIs): the
  owner's change.
- **R-L1, R-L2** are bug fixes without trade-off.
- **R-NT1** showed no saving here (the decoded picture moves from the
  renderer to the GPU thread); if a real GPU shows one, the scaled copy must
  be made for the largest screen and device pixel ratio the window is on
  (HiDPI) and remade when that changes; the original stays the source.
- **R-NT2** changes what the owner chose ("a pulse about every 3 s while the
  page stays in front", 1.1.34): only the owner can decide it. It is the
  largest saving at rest the study found.
- **R-SC1, R-C1, R-DE1, R-EPL1, R-K1** touch protection code (tier A): each
  must keep the protection identical, prove it with the existing tests
  (adblock, fingerprinting, dark engine suites) and go through AUTOMAT's
  review rules; R-EPL1 and R-K1 need a study of their own first.
- What not to do: jemalloc as a dependency (R-M1 gives the same), turning off
  the spare renderer (slower navigation for ≈ 10 MB), anything that reduces a
  level's protection for speed.

## 28. Proposed optimisation roadmap

**Step 1 — quick, no visible change (one release):** R-M1 (or R-M2), R-L1,
R-L2. Expected: the main process −160 to −185 MB after some browsing, the
I.K.E.–Falkon gap after browsing from ≈ 250 MB to ≈ 70–100 MB; no leak left in
the tab icons.

**Step 2 — the new tab page (owner's choice):** R-NT2 (the logo's light rests
when nobody uses the page). Expected: a new tab page at rest at ≈ 0 % instead
of ≈ 45 % of a core (llvmpipe) and ≈ 490 wake-ups/s, and ≈ 37 MB less while it
rests. R-NT1 only after a measurement with a real GPU.

**Step 3 — smaller savings in protection code (with tests, through AUTOMAT's
gates):** R-SC1 (−10 MB), R-C1, R-DE1, R-DE2, R-UI1.

**Step 4 — studies, not changes:** R-EPL1 (lazy setup of fingerprint.js),
R-K1 (font masks per frame), measured on the owner's real computer with a real
GPU (the new tab page, scrolling, video).

## 29. Regression tests needed

| For | Test |
|---|---|
| R-M1 / R-M2 | `tests/measure_perf.py` "4×80-page session memory" before/after (PSS of the main process must fall, CPU within noise); a start-up time check (`measure_startup.py`); the 5-site tour of this study (`scripts/alloc3.sh`) |
| R-L1 | a hook test: open and close 100 tabs with effects on; `window.findChildren(QVariantAnimation)` must stay constant (this study's `hooks/leak.py`, series `newtab` and `preview`) |
| R-L2 | start without `fonts-findable.json`; after the check, one `QWebEngineProfile` alive |
| R-NT1 | a screenshot of the new tab page at 1920×1080, 2560×1440 and 3840×2160 (and at 2× scale) compared with the 4K original (no visible loss); renderer PSS of the new tab page |
| R-NT2 | the page's own counter of animations (1.1.35's test) + CPU of a new tab page left alone for 60 s; the pulse unchanged when the page is used |
| R-SC1 | `test_adblock.py` scriptlet cases for many hosts; the injected script byte-identical to today's for a sample of 1,000 hosts |
| R-C1 | cosmetic hiding present before `loadFinished` on a page with ads (the existing adblock tests) and after SPA navigation (YouTube, Reddit page models) |
| R-DE1 / R-DE2 | `tests/dark_engine/techniques.py` (108 pages), `review_fixtures`, CSS-in-JS and late shadow roots cases; Speedometer with the Dark Engine (≥ 6 interleaved rounds: a single run cannot tell 4 %) |
| Every change | the existing `pytest` suite, the sandbox test, the fingerprinting audits; on the owner's PC: the new tab page and scrolling with the real GPU |

## 30. Conclusions

1. I.K.E. 1.1.35 is, at rest and in use, a well-behaved browser: three timers
   in the interface process at rest, background tabs and hidden pages
   stopped, menus and panels without stalls, linear growth with tabs, faster
   page loads than Falkon. The work of 1.1.17–1.1.35 on these points holds.
2. **The 250–300 MB over Falkon are mostly not features but the allocator.**
   Qt WebEngine uses glibc's `malloc`; I.K.E.'s large transient blocks make
   glibc keep 100–190 MB of freed memory after some browsing. One `mallopt`
   line before Qt starts brings the main process to Falkon's level (−185 MB
   measured). This is the first thing to do.
3. Two small leaks (L-1 tab icon fades, L-3 font check's profile) and two
   small redundancies (C-1 cosmetic filters twice, C-2 Dark Engine checks on
   unchanged pages) are confirmed, with simple fixes.
4. The new tab page's endless logo light is the only feature that keeps the
   computer busy while nobody uses it; letting it rest is the owner's choice.
5. What remains is the price of I.K.E.'s protections and is paid where the
   protection works: ≈ 8–10 MB per tab for the page scripts, ≈ 40 MB for
   twelve filter lists, and at Kontrol/Maximum a heavy cost on pages made of
   frames (the font masks). These can only be made cheaper by doing the same
   protection lazily (R-EPL1, R-K1): studies, not quick wins.
6. The Dark Engine costs ≈ 10 % in Speedometer; the 1.1.35 regression reported
   in the release notes is within the noise of single runs and was not
   reproduced in six paired rounds; its scheduled checks are a small share
   that can still be trimmed (R-DE1).
7. Everything about the GPU (the new tab page's frames, scrolling, video, the
   photo's texture) must be measured once on real hardware before any decision
   that depends on it.

Nothing in I.K.E. was changed for this study. The proposals of section 25 are
for the owner to decide; the scripts in `scripts/` reproduce every measurement.
