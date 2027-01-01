# Changelog

## 1.2.6

- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.282 -> 2.1.283)
- adblock-rust (AdBlock engine): 0.13.11 -> 0.14.0 (engine: travels in the signed self-update; adapt ike-adblock/src/lib.rs if the API changed)
- uBlock Origin scriptlets: 832faa22c8 (2026-12-20) -> 6e0acf8de0 (2026-12-23) (1 changed, 0 new, 0 removed)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.283 -> 2.1.284)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (siphasher 1.0.5 -> 1.0.6)
- Translation Engine runtime (CTranslate2, oneDNN, SentencePiece): CTranslate2 4.9.1, oneDNN 3.1.1, pybind11 2.13.6, spdlog 1.10.0, cpu_features 0.7.0, SentencePiece 0.2.3 -> CTranslate2 4.9.5, oneDNN 3.15, pybind11 2.13.6, spdlog 1.17.0, cpu_features 0.11.0, SentencePiece 0.2.3 (pybind11 3.1.0 waits until CTranslate2 is built with it (it names 2.13.6))

## 1.2.5

- What is published carries nothing of the computer that builds it: the AdBlock engine and the launcher are
  built with fixed names for the build's folders, the package no longer holds makepkg's record of the build,
  and the publishing command checks the package and the self-update before it signs. Nothing else of a
  release changes.
- New tab page: the name of the service the weather comes from, Open-Meteo, is shown under the weather's text,
  small, with a link to its site, as its licence (CC BY 4.0) asks. Nothing is sent to it unless the link is
  clicked; a right click on it opens the page's own menu. With a weather text of one line nothing else of
  the page moves.
- New tab page: the file of the preview picture is 21 KB smaller: a block of data that was not part of
  the picture is taken out. The picture is the same, pixel for pixel.

## 1.2.4

- Carbon and Cyber graphite paint their carbon fibre in the bookmarks bar too, as in the toolbar.
- A theme's colour of icon lines (Cyber graphite's azure) paints the icons of a set shipped with I.K.E.
  only: with the desktop's icons every icon keeps the text colour, none half azure, half white.
- Cyber QML: menus, drop-down lists, drop-down boxes, buttons, text fields and Settings' chosen page take the
  tabs' look, corners cut at 45 degrees and thin lines in the accent colour (cyber azure with Cyber graphite),
  in every widget style, only with a Cyber theme (I.K.E. Cyber, Cyber graphite): with "Follow the system"
  or another theme they stay as they were, and a change of theme shows at once. Only the drawing changes;
  the classic interface is unchanged (docs/cyber-qml/ARCHITECTURE.md).
- adblock-rust (AdBlock engine): 0.13.10 -> 0.13.11 (engine: travels in the signed self-update; adapt ike-adblock/src/lib.rs if the API changed)
- uBlock Origin scriptlets: 107ff911f2 (2026-11-27) -> 832faa22c8 (2026-12-20) (5 changed, 1 new, 0 removed)

## 1.2.3

- adblock-rust (AdBlock engine): 0.13.9 -> 0.13.10 (engine: travels in the signed self-update; adapt ike-adblock/src/lib.rs if the API changed)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (libc 0.2.191 -> 0.2.192; psl 2.1.281 -> 2.1.282)
- Cyber QML, an experimental interface (Settings, Appearance, last rows; Classic stays the default): the
  tabs drawn by Qt Quick over the window's own tab list, in three shapes, with I.K.E. Cyber Icons. Its QML
  reaches nothing on the network, a window whose strip cannot be made keeps the classic tabs, and a run that
  does not end normally brings the classic interface back at the next start, said once
  (docs/cyber-qml/).
- In both interfaces: a dark grey theme, "Cyber graphite", with cyber azure lines; I.K.E. Cyber Icons among
  the icon sets; and "Icon lines" in the theme editor, a theme's own colour for the icons' lines.

## 1.2.2

- The automation's verified fixes, in a new version after the last signed one (no AI).
- Download protection checks received bytes locally before making files
  available. The existing Downloads warning can show mismatched content,
  misleading names, archive findings and an optional SHA-256 mismatch. A folder
  on FAT, exFAT or NTFS (a USB stick, a Windows disk) still receives files.
- adblock-rust (AdBlock engine): 0.13.6 -> 0.13.9 (engine: travels in the signed self-update; adapt ike-adblock/src/lib.rs if the API changed)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.274 -> 2.1.281; rustc-hash 2.1.4 -> 2.1.5; siphasher 1.0.4 -> 1.0.5; smallvec 1.16.6 -> 1.16.7)
- Security: yanked-serde-1.0.229: serde 1.0.229 -> 1.0.230

## 1.2.1

### The Cyber Effects exactly in the middle

The padlock's effect is centred on what the padlock really draws, measured
from its own pixels, and the card's sheets sit on the window's real pixels on
a screen scaled by a fraction (125 %, 150 %). The shield's count is centred
between its rails, the two rails are the mirror of each other and the figures
are centred by their own outline, while they turn too.

### A taller address bar

The address bar is 32 px tall (30 before), with the lock and the search
engine's button at 18 px (16 before); the shield's octagon and the effects on
it grow with it.

### The toolbar no longer turns black as pages load

The toolbar's buttons could disappear behind a black background after the
Cyber Effects or while pages loaded, and came back only when another program
came to the front. Qt draws again only the changed part of a window while the
card's sheets and the page come and go, and the card could keep an old
picture of the rest. Now the whole window is drawn again, once, whenever a
sheet of the card comes or goes, the page's surface changes or a page starts
or ends loading: what a window losing focus did by hand
(`ike/cardlight.py`, `redraw_later`).

### New tab page: put each element where you want it

- **A finer grid.** "Edit page" has four points between two of the grid's,
  drawn smaller. An element goes where it is dropped, to within half a point;
  before, a move of less than a step of the grid (about 60 x 75 px) sent it
  back to its place. Places kept by earlier versions do not move.
- **Resized where it is.** An element made larger or smaller stays where it
  is: one in a corner grows from its corner, one of the column from its
  middle, and the round handle follows the pointer. Before, it jumped to the
  nearest point of the grid.
- **Each element back to its place, its size too.** "Back to its place" in
  an element's own menu (right click) puts back its place and its size, and
  is there also for an element only resized; in "Edit page" the same button
  is beside the element, with Configure and Remove. Dropped by its place, an
  element goes back there and keeps its size.

### Every external part followed by the automatic maintenance

An audit of every part I.K.E. takes from others found some that the
automatic maintenance did not keep up to date, and now does:

- the lists the browser keeps current by itself (Dark Reader's lists,
  Brave's debounce list, Mozilla's revocation lists) are tried every day
  with the browser's own reader on that day's data: a change upstream that
  the browser would refuse is repaired before you are left with old lists.
  A new list of this kind is found by itself;
- the Translation Engine's libraries (oneDNN, pybind11, spdlog,
  cpu_features) follow their own releases within the versions CTranslate2
  is built with, instead of staying at old ones; their licences are listed
  with the others;
- the Python tools the translation's build installs are all listed, and a
  version written by hand where nothing would update it is reported.

### Code that is easier to read and to change (nothing you see changes)

The browser window and Settings, the two largest parts of I.K.E.'s code,
are split into small modules: the window's parts in `ike/window*.py` (how it
is built, menus, layout, tabs, navigation, panels, bookmarks and history,
About, a site's data cleaned) and each page of Settings in its own
`ike/settings*.py`. Every method kept its text: both classes, as Python
sees them, were compared before and after the move and are the same
(docs/review/code-order.md).

## 1.2.0

### Revoked certificates recognised

Sites whose certificate was revoked are recognised, with Mozilla's revocation
lists (CRLite, downloaded once a day and checked against Mozilla's
signature). The page opens as always; if its certificate was revoked, the
safety bar says so, with "Go back" and "Continue anyway". Nothing waits for
it. The engine has no revocation check of its own on Linux: for each https
site opened, I.K.E. reads its certificate once a day, in the background.
Three new hosts of Mozilla's, approved by the owner on 2026-12-06:
`firefox.settings.services.mozilla.com` (the lists' index),
`firefox-settings-attachments.cdn.mozilla.net` (the lists) and
`content-signature-2.cdn.mozilla.net` (their signature).

### Synchronization through an encrypted file

Settings, Privacy and data: bookmarks, passwords, settings and history stay
the same on your computers through a folder they share (Nextcloud,
Syncthing, a USB stick). No server, no account. Each computer writes its own
sealed file (AES-256-GCM, the key made from the sync password with scrypt)
and reads the others': the last change wins and deletions travel too.
Passwords are sealed with the vault's master password as well; the settings
that belong to one computer stay on it. In every language.

### The toolbar's buttons no longer stay black after a Cyber Effect

With "Use the graphics card for everything possible" and the Cyber Effects
on, the buttons that can be moved (Downloads, Bookmarks, Workspaces, the
private window's...) sometimes turned black and came back only when the
mouse passed over them or another program came to the front. The card draws
each effect on a see-through sheet laid over the button, and when the sheet
went the card could keep its last empty picture there. Now, once an
effect's sheet is gone, I.K.E. asks for the place it covered to be drawn
again, once: one small rectangle at the end of each effect, nothing at every
picture (`ike/cybereffects.py`).

### Address bar

- **The lock and the search engine's button are always drawn.** The
  shield's button covered the whole field's outline, far outside the button,
  and Qt left the lock and the search engine unpainted until the mouse passed
  over them.
- **The selected address is on Qt's own rectangle again**, without the cut
  corners of 1.1.48, and the field has no focus frame of the desktop's style
  round it.

### Code that is easier to read and to change (nothing you see changes)

I.K.E.'s own code was tidied so that people and AI agents can read and change
it safely, one step at a time, each with its tests first and the old and new
code compared on the same inputs (docs/review/code-order.md, "I.K.E.'s long
functions, one at a time").

- **No long functions left in `ike/`.** The 17 longest, the request
  interceptor, the start of the program and the application object, the
  window's toolbar, menus and parts, Settings' "Apply", the settings of an
  older version, the right-click menu, the welcome and the panels among them,
  are each a short list of named steps. Before each split, tests were written
  for what it does and faults were put in the old code on purpose, until the
  tests caught every one; after it, the steps put back in place give the old
  code statement for statement.
- **Errors caught by name.** Where I.K.E. caught every error around a step
  that can fail in one known way (a damaged database, a file that cannot be
  written, an unreadable system language), it now catches that one, with a
  test of it; where it must catch everything (the engine, the network, a
  native library, a thread whose answer must come back), a comment says why.
- **More tests**: the page scripts each choice gives a profile, every entry
  of the menus and every button of the toolbar, the start step by step, the
  settings of a profile of before.
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (memchr 2.8.3 -> 2.8.4; psl 2.1.268 -> 2.1.274; rustc-hash 2.1.3 -> 2.1.4; serde_json 1.0.154 -> 1.0.157)

## 1.1.49

### Widevine: a system package, installed and updated by the package manager

The owner, to lower the legal exposure and the upkeep: I.K.E. no longer
downloads Widevine, the proprietary Google module that Netflix and similar
services need. Until 1.1.48 it asked Google's component updater for the
module and kept a copy in its own folder; all of that is gone
(`ike/drm.py` went from 454 lines to about 100, with its tests of the
download).

- **The same button in Settings** (Web pages, DRM video): "Install
  with the package manager…". Before anything else a notice says that
  Widevine is a proprietary component of Google, separate from I.K.E. and
  under its own licence; that the licence text Google ships with it says it
  may not be used, modified, sold or distributed without a separate
  agreement with Google; that I.K.E. cannot tell whether a use is allowed.
  Only "I accept, continue" goes on; Cancel is the default.
- **The package manager does the work.** A terminal runs `paru -S --needed
  chromium-widevine` (or yay): the AUR helper takes the package from a
  repository that has it (chaotic-aur), else builds it from the AUR (the
  notice adds that the AUR is not checked by Arch Linux, and to read its
  PKGBUILD). The password is asked in the terminal: I.K.E. never runs as
  administrator, nor runs pacman itself. Settings notices the package by
  itself and offers to restart; at every start I.K.E. finds it where the
  package puts it (`/usr/lib/chromium/WidevineCdm/`). Updates come with the
  system's (`paru -Syu`).
- **Nothing that can install it here** (no paru, no yay): the steps by hand
  (`git clone` the AUR package, `makepkg -si`), or the distribution's own
  package.
- **An old copy is not deleted by itself.** A copy an earlier I.K.E.
  downloaded is still used while there is no system package (Settings says
  it no longer updates); the package's copy comes first once installed.
  "Remove the old copy" deletes it, after a question.
- **What was checked, and what is still in doubt:** docs/THIRD-PARTY.md,
  "Widevine". No legal compliance is claimed.

### Translation

- **Russian and Bulgarian told apart by their letters.** A page that does not
  say its language is recognised by its trigrams, and on a short sentence
  Russian and Bulgarian were within the margin of each other: the new texts of
  this version tipped one test sentence below it. A Cyrillic language whose
  alphabet lacks the text's letters (more than one in a hundred, so a quoted
  name does not count) is now left out first: "ы" is not Bulgarian, "ї" and
  "є" are Ukrainian only (`ike/langdetect.py`).

## 1.1.48

### Every graphic effect on the graphics card

The owner, for 1.1.48: every graphic effect is drawn by the graphics card
wherever there is one, the cards built into the processor (AMD, Intel)
included, whether "Use the graphics card for everything possible" is on or
off. That switch only asks the engine for the card where it would not choose
it by itself. A software stand-in (llvmpipe, softpipe, swrast) is no card.

- **Cyber Effects drawn by the card.** Every effect is redrawn in the living
  circuit style (`ike/cybershaders.py`, on the bars' card sheet): the vault's
  padlock opens and closes, Purge's scan line dissolves the page into light
  cells, Data Transfer's packets run along a circuit into the Downloads
  button. No processor drawing is left: without a card the effects do not
  play. One effect at a time in a window.
- **Three removed, four new.** Circuit Rest, Network and Kontrol HUD are gone
  with every trace (their switches are dropped from settings.json). New, off
  by default: Secure Channel (a page loaded over HTTPS), Tab Shatter (a tab
  closed), Window Boot (a new window), Tracker Spark (a tracker blocked;
  purely visual: the blocker is untouched). Like the others, their names are
  names, not translated; what each shows is.
- **Their window.** A line for each effect to turn it off, and a new "Effect
  speed" slider (`cyber_speed`, 0.5 to 2, default 0.85).
- **The new tab page's robot drawn by the card.** Its moods, dances,
  breathing and blinking are worked out and drawn by the card in one step per
  picture: its drawing painted once, each mood read once from the page's CSS
  into a small table on the card, then only the time sent. At rest it asks
  for no pictures but a short blink now and then. Without a card, or when the
  card is lost, the robot shows its mood's still pose, with no loop on the
  processor. The explanation mood's holo panel shows again (a CSS rule lost
  to a heavier one).
- **The name's light under the logo** is drawn by the card wherever there is
  one, switch or not; Settings' line that tied it to the switch is gone.

### NVIDIA: video decoding as its own experimental switch

With many videos open for a long time, I.K.E. 1.1.47 could end by itself:
the engine stopped on one of its own checks (`SIGTRAP`) in a thread of the
translator NVIDIA's cards decode videos through (`nvidia_drv_video.so`,
nvidia-vaapi-driver, which the engine does not support). Qt WebEngine runs the
card's work inside I.K.E.'s own process, so the whole browser went. The
switch's safety net watched only the first half hour.

- **Its own switch.** Under "Use the graphics card for everything possible",
  shown only with an NVIDIA card: "Videos decoded by the NVIDIA card
  (experimental, after a restart)", on by default, greyed out while the main
  switch is off. Off, the card still draws everything else and videos are
  decoded by the processor.
- **Watched for the whole run.** While the card decodes, its mark
  (`nvidia-video-trial`) lasts until I.K.E. closes normally. After a bad end
  only the NVIDIA video decoding goes off, said once at the next start; a
  second bad end then turns the whole switch off, as before. Other cards keep
  the half-hour mark.

### The new tab page

- **I.K.E.'s robot** (an original mecha with I.K.E.'s logo on its chest and
  the logo's K as crest, in the page's accent colour) stands top left and
  says the greeting in a box grown from its mouth. The greeting's group
  chooses its mood: alert, serious, party, wave, laugh, explain, friendly or
  rest. Its own menu: on or off, the dance, calm after a while, each mood.
  Without the interface's effects, or with reduced motion, it holds still.
- **The logo's light rests** once it has been lit for the page's calm time
  (20 s), instead of after six pulses.
- **Moved elements stay apart.** An element of the middle column (logo, name,
  search, tiles, counter) moved in "Edit page" leaves an empty box of its own
  size, so the others no longer jump; one removed still closes up.
- **"Back to its place"** in the menu of every element moved, its size kept.
  In "Edit page" its place is outlined in the accent colour while it is
  dragged; dropped within a grid step of it, it goes back.
- **The tiles' close buttons** are I.K.E.'s red close buttons, lighter under
  the mouse, darker pressed, with a ring when reached with Tab.

### Interface themes

- **Renewed built-in themes.** I.K.E. becomes I.K.E. Cyber; Neon city is new;
  Carbon, Aurora and Porcelain take the place of Night, Forest and Paper (a
  stored old theme leads to its successor); High contrast is unchanged. The
  bars' pictures are painted once per size, with no timer and no card needed.
- **A theme from a picture.** Settings, Appearance, "From a picture...": the
  bars it is shown on, one picture across them or repeated, its position, a
  veil for reading (never under what the text needs), colours suggested by
  the picture (readable text, an accent among five), a preview and a name.
  I.K.E. keeps a reduced copy without the file's other data, removed with its
  theme.
- **The address field's cut corners in every theme**, I.K.E.'s mark: its ends
  are half a regular octagon at every height, and the shield's octagon,
  a little smaller, shares their centre, the same room on every side. Its
  rails, number and lights follow it, and so do the focus ring (all the way
  round the shield) and the selected address's ground, which has cut corners
  too. The slanted sides are drawn a little heavier, as a smoothed 45-degree
  line looks thinner than a straight one. The tabs keep their shape: Qt cannot
  draw other shapes well.

### Settings

Twelve entries in four areas: General, Language and translation, Appearance,
New tab page, Search, Web pages, Tabs and windows (new), Protection with five
tabs (Level, Ads and trackers, Privacy and data, Passwords, Site
permissions), Downloads, Updates, System and Extensions (only the real ones).
Switches only moved, their settings unchanged; every old page name and
extension still opens the right page and tab. Closing Settings now frees the
window and its pages (about 1160 widgets).

### Measured against 1.1.47

The same measure as for 1.1.47 (5 starts per case, 8 new tab pages each, no
graphics card: the engine draws with the processor), medians:

| | 1.1.47 | 1.1.48 |
|---|---:|---:|
| Processor, a new tab page left in front (% of one core) | 40.7 | 2.2 |
| New tab page: open to first paint (ms) | 202 | 171 |
| Start to the window painted (ms) | 359 | 355 |
| Settings, second open, painted (ms) | 226 | 215 |
| Memory, one new tab page (MiB, PSS) | 423 | 433 |

The page at rest costs almost nothing now: the logo's light and the robot
rest after 20 s. The memory grows a little with the robot and the themes'
pictures. With the interface effects off, nothing changes at rest (0 % both).

### Measured: AVX2

The AdBlock engine built for processors with AVX2 (`x86-64-v3`) was measured
against the usual build: no gain worth a second copy. Its text search already
chooses AVX2 by itself where the processor has it
(docs/review/tests-and-performance.md).

## 1.1.47

### Videos decoded by the graphics card, NVIDIA's cards too

With "Use the graphics card for everything possible" on, Settings' line
"Videos" could still say "Processor: no video driver (VA-API)" though the
card's video driver answered (`vainfo`).

- **The engine's own name.** Chromium calls its video decoding on Linux
  `AcceleratedVideoDecoder`; the name I.K.E. asked for since 1.1.16,
  `AcceleratedVideoDecodeLinux`, is none of the engine's, so nothing was
  turned on (the weekly "Automation health" issue had said so,
  `tools/engine-features.py`). Qt WebEngine turns the real one off wherever it
  leaves GBM off; asked by its name, it is on again.
- **NVIDIA's cards: GBM.** Qt WebEngine leaves GBM off for NVIDIA's cards (an
  old fault of NVIDIA's driver), and GBM is how the engine hands a decoded
  frame to the screen: decoding on, the card decoded and no frame was drawn
  (the engine's "non-existent mailbox", over and over). With the switch on
  and an NVIDIA card (the PCI maker of a render node, as the kernel shows it)
  I.K.E. now asks Qt WebEngine for it (`QTWEBENGINE_FORCE_USE_GBM=1`, never
  over the user's own value); the card decodes and the frames are drawn
  (`chrome://gpu`: "Video Decode: Hardware accelerated" and the formats;
  `nvtop`: the decoder at work while a video plays). Qt calls that variable a
  debugging aid: a start that does not end well turns the switch off, as
  before. GBM works on NVIDIA's cards only through NVIDIA's own GBM piece
  (`/usr/lib/gbm/nvidia-drm_gbm.so`, in its driver from 495 on): where it is
  missing, an old driver, nothing is asked for videos, and they stay with the
  processor instead of a card whose frames could not be drawn. Not tried on a
  real card without it.

### The switch's safety net: no more false alarms

The switch turned itself off at a start after a session that had not
crashed: nothing was recorded by the system (`coredumpctl`, the journal).
The trial mark of the session before was still there, and was taken for a
bad end, when:

- **I.K.E. was started while another still ran**: still closing, or a
  second start that only hands its pages to the one running (it reads the
  mark before it knows another runs). The mark now holds the I.K.E. that
  wrote it (its process number and the moment it started, as `/proc` shows
  them): while that one runs, nothing went badly, and only it removes its
  mark at its end.
- **I.K.E. was ended by a signal**: Ctrl+C in a terminal, the terminal
  closed, the computer shutting down (`SIGINT`, `SIGHUP`, `SIGTERM`). These
  now close I.K.E. as closing its windows does: the session is saved and
  the mark removed. A crash sends none of them, and still turns the switch
  off.
- **A restart from I.K.E. kept GBM**: the restarted I.K.E. inherited
  `QTWEBENGINE_FORCE_USE_GBM` as if the user had set it, the switch turned
  off included. I.K.E. now marks its own value and decides it again.

## 1.1.46

### Use the graphics card for everything possible

The owner: one option, near the graphic effects, "Usa la scheda grafica per
tutto il possibile", off by default (everything as before), and beside it a
line for each thing that says the truth, "graphics card" or "processor", and
why, that the owner can check. Settings → Appearance:

- **The switch** (`gpu_all`, after a restart). On, I.K.E. asks the web engine
  for the card where it would not choose it by itself: its list of drivers it
  does not trust set aside (`--ignore-gpu-blocklist`: the pages, WebGL, so the
  new tab page's logo and planet too), the pages' pictures drawn on the card
  (`--enable-gpu-rasterization`) and videos decoded with it (1.1.16's
  "On", `app.VIDEO_ON`). The bars' lights are put on the card in any window,
  even one the engine did not put together with OpenGL, and the light of the
  name under the new tab page's logo is drawn by the card as the logo's is
  (`nameCard`, from the same CSS; the name's band and its turning K). A switch
  the user turned off in the environment stays off. On a computer that shows
  no graphics card (no render node in /dev/dri) nothing is asked: the engine
  would then draw with OpenGL done by the processor, slower than its own way.
  The standard error says what was asked.
- **One choice for videos.** "Video decoding with the graphics card"
  (Automatic, On, Off) is no longer in "Speed and memory": the switch holds it.
  A profile with it "On" has the switch on; "Automatic" and "Off" have it off,
  the engine's own choice (the owner: "fai come vuoi").
- **The safety net**, 1.1.16's for videos, now for the whole switch: if
  I.K.E. does not close normally in its first half hour with the switch on, it
  is off at the next start and a notice says so (the same file as before, so a
  bad start with 1.1.45's video decoding "On" is seen too).
- **The lines** (`ike/gpustatus.py`): the bars' lights as I.K.E.'s own sheets
  found them; the new tab page (logo, name and planet), videos and web pages
  as the web engine reports them on chrome://gpu, the page anyone can open to
  check, read in a hidden page of a profile that keeps nothing. "Graphics
  card" (for videos, with the formats the card decodes), or "Processor" and
  why: no card the engine can use, the engine turned it off for this card
  (the switch asks for it) or even when asked, no video driver (VA-API). The
  engine counts OpenGL done by the processor as a card once its list is set
  aside (seen here: every line "Hardware accelerated" on Mesa's llvmpipe), so
  what draws its OpenGL is read too, never shown. They replace 1.1.45's line
  "Graphic effects".
- The rule "the web engine chooses the GPU path, no forced flags" stays for
  whoever does not touch the switch (CLAUDE.md, ROADMAP.md). The README says
  how to switch it on and check each line with commands (`eglinfo`, `vainfo`,
  `nvtop`, chrome://gpu, chrome://media-internals) and which video driver to
  install for each card.

`tests/test_gpu_all.py`, `tests/test_newtab_name_card.py`.

### The card draws the bars' lights in every kind of OpenGL window

The owner, on 1.1.45: the shield's new lights did not show, and the standard
error said "the bars' lights are drawn by the processor: OpenGL's calls are
not to be had in this window". The sheets (`ike/cardlight.py`) took OpenGL's
calls from Qt's ready-made sets, which exist for some kinds of context only:
a window put together with the "core" kind, or with OpenGL ES, had none, and
its lights were painted by the processor on a computer with a graphics card.
The few calls used are now asked of the window's own context (`_Calls`),
whatever its kind; in a core context the programs are written in its words
(`_today`, the text itself changed, not left to the driver's preprocessor)
and drawn with the array it requires. Checked with Mesa in the three kinds,
not on a real card.

## 1.1.45

### The shield's lights on the graphics card: richer, and the octagon takes them in

The owner, on 1.1.44: nothing looked new round the octagon and on the rails
above and below its number. It was so: the card drew the same lights as the
painter, only more often. Where the card draws them (`ike/cardlight.py`,
"shield"), the rails' light is now a comet with a halo and a white-hot head,
the rail wakes under it, it leaves sparks that drift towards the number, and
the node at the rail's far end lights up while the light turns there. Back at
the octagon the light is taken in: from where each rail meets the rim it runs
round it, the two lights meet on the far side in a flash, and a wave leaves
the rim (0.7 s, `ShieldButton.CHARGE_MS`; not while the pulses of I.K.E.
Interference have the rim). Without a card the painter draws them as before,
and the processor's part is the same few numbers for each picture.
`tests/test_cardlight.py` looks at the octagon taking the light in, and at
the sheet dark and at rest after it.

### The photo's lights no longer stop with "Circuit Rest"

The owner, on 1.1.44: the new tab page's effects made one round and did not
come again. With the Cyber Effect "Circuit Rest" on (the logo's circuits light
once, then rest) the photo's arcs and grid, new in 1.1.44, were started by the
logo's pass and ended with it. They are not that effect's matter: the logo and
the name still light once, and the photo's lights keep their rhythm (and their
calm) after it (`tests/test_newtab_earth.py`).

### The grid's tail no longer stays lit after a pulse

A test of the photo's lights failed once on GitHub: the grid still lit long
after the pulse. The scanner's last moment was the pulse's end itself, so a
last step that fell on that moment to the millisecond drew the grid lit and
asked for no other step; the tail stayed on the planet until the next pulse
(about one pulse in several hundred). The step that ends a pulse now draws
all out, as a stop does (`tests/test_newtab_earth.py`, with the page's clock
held on that moment).

### Passwords in Settings

The owner: "tutte le voci relative alla password ... nella sua parte di
impostazioni", and no option twice. The Settings have a page "Passwords" in
their list, under "Privacy and security", with the icon theme's own picture
of a password. It holds everything of the password manager: its switch (it
was a card of "I.K.E. extensions", which no longer shows it), the way to its
window and to the generator, the offer to save a login, the check against
known data breaches, and when the vault locks itself. These four options were
in the manager's own window, where a change was saved at once; they are now
saved with the other Settings. "Site permissions" has a camera as its icon,
no longer a padlock like Passwords'. The menus are as they were
(`tests/test_menus_extensions.py`, `tests/test_menus_reorg.py`,
`tests/test_vault_lock.py`).

### Settings: each thing in one place

The owner: "controlla che nei menu' impostazioni non ci siano doppioni delle
stesse funzioni, organizza tutto meglio", and chose "each feature on its own
page". Five features had their switch twice, on their page of Settings and as
a card of "I.K.E. extensions", and the filter lists were on two pages:

- The switch of an I.K.E. extension is now on the page that holds its options,
  and only there: dark mode on "Web pages", the translation of pages on
  "Language and translation", containers on "Privacy", the weather on "New tab
  page", Plasma integration on "System", the password manager on "Passwords".
  "I.K.E. extensions" keeps the ten features that have no page (cookie
  banners, split view, automatic scrolling, the middle click, ads in videos,
  the floating video, page watching, the command bar, user scripts, site
  resources); a card's "Options…" opens that feature's own window and no
  longer sends to another page.
- The filter lists are all on "Ads and trackers": their daily update and
  "Update now" are under the lists, no longer a box of "Updates", which is
  now about new versions of I.K.E. only.
- The translation extension said "Sends the page to a translation service";
  pages are translated on this computer since the I.K.E. Translation Engine,
  and its description now says so, in every language. Its name on its switch
  was shown in English in every language: translated.

- "New tab page" was one long list: after the tiles, the counter and the
  clock, the greeting, the holidays, the weather and the background (the
  photo and its lights) are each in a box with its name. On "Privacy" the
  containers have their box, between the encrypted DNS and the browsing data.

The menus keep all the switches. Two entries moved, on the owner's word: in
the Extensions menu and in ☰ → I.K.E. extensions "Weather on the new tab page"
is under "Browsing and appearance" (it was under "System and resources"), and
in the ☰ menu "Search engines…" is beside "Settings…" (it was in "Performance
and tools", whose explanation no longer names it, in the 59 languages).
Three texts no longer shown left the 59 language packs
(`tests/test_menus_extensions.py`, `tests/test_menus_reorg.py`).

### A card that could not be asked is tried all the same, and I.K.E. says who draws

The owner could not tell whether the graphics card draws the bars' lights, and
nobody else can look. Two things, with no new switch:

- What draws OpenGL is asked apart from any window, three seconds after the
  start. Where that question got no answer, 1.1.44 gave up and painted the
  lights. Now a sheet is tried all the same and asks in its own window, the
  one that would draw it; it steps back only if the processor answers.
- Once for each answer, on the standard error: `I.K.E.: the bars' lights are
  drawn by the graphics card`, or `... by the processor: ` and why (the window
  is not put together with OpenGL, OpenGL is drawn by the processor, the
  card refused a program). Never the card's name.

- In Settings, Appearance, under the interface's effects: "Graphic effects:
  Drawn by the graphics card", or "Drawn by the processor" (the owner asked
  for the line; 59 languages).

`tests/test_cardlight.py`.

### Fixed: a maximized window came back small from a video's full screen

The owner, on 1.1.44: a video put in full screen and then taken out of it left
I.K.E.'s window small, when the window was maximized before. 1.1.44's fix
("A video leaving full screen leaves the window as it was") covered a window
that F11 had put in full screen, and asked for "maximized" again after the
video; on Wayland that request, made while the window is still in full
screen, is not kept, and the full screen itself had been asked in a way that
dropped "maximized".

- Full screen is now put on and taken off as one part of the window's state,
  the rest left under it (`MainWindow._full_screen`): a maximized window is
  maximized under the video, and the window system puts it back by itself.
  The same for F11.
- Checked in the real browser on Wayland and on X: maximized, normal and F11's
  full screen each come back as they were
  (`tests/test_fullscreen.py::test_the_window_goes_back_to_what_it_was_after_a_video`,
  which now looks at "maximized" during the video too).

## 1.1.44

### Cyber Effects redrawn: on the element, in I.K.E.'s circuit

The owner found 1.1.43's Cyber Effects ugly and full of defects. Each effect
played a small picture (a box, a lock, a star, dashes) loaded from a file of
SVG frames, over the middle of what it concerned: too small to see on a
button (the bookmark star got a few dots; the switch, the find count, the
split view and a private window showed nothing), or a stray picture over the
page (a little box in the middle of it after the history was cleared).

- **One language for all eighteen**: a stroke of I.K.E.'s circuit drawn on
  the element itself, in the accent colour, round I.K.E.'s octagon where it
  goes round something. A light runs once round a tab, a button, the shield
  or the find count (B, H, J, K, O, Q); two lights meet round the bookmark
  star, the Export button or the password manager's window (L, M, F); a line
  wipes the page after clearing history or data, or crosses the repair bar,
  the translation panel's head or a download's bar (A, C, E, I); a light runs
  down the split view's divider (P); the toolbar's lower edge of a new private
  window lights up in its purple (D); four corners close round the QR code,
  never over it or its quiet zone (G). Kontrol (N): the traces grow again, as
  before 1.1.43, then the first three pads lock on once.
- **Lighter**: drawn with QPainter, no SVG parsed for every picture, no file
  of pictures in the package (`ike/cyber-trial.dat` removed); at most 30
  pictures a second, only the effect's own places painted again, its length
  at the desktop's animation speed; one movement in each place, several
  places at once (a new workspace's tab no longer cancels the workspace's
  effect).
- **Defects fixed**: clearing a site's data says "Data of ... deleted." again
  (the effect changed the message); the bookmark star keeps its own pop; a
  switch's effect comes only from a click or Space ("Select all" started
  eighteen); a private window's effect starts once the window is drawn and the
  split view's once both pages are laid out (they played unseen); the effect
  follows its element when it changes size (the find count's ended at once)
  and goes round the shield's octagon, not the whole address bar's end; the
  update check's lap is not cut short; the new tab's effect goes round the
  search field (it guessed a place on the background picture); nothing on
  locking the password manager.
- The previews of the eighteen switches play the real effect on a stand-in of
  its element, one at a time.

### I.K.E.'s photo: its arcs light up and a grid crosses its planet

On I.K.E.'s own photo, filling the page, the arcs of the photo light up with
the logo's light, node to node from the middle of their network, and a
scanner lights a grid of hexagons on the planet as the logo's I, K and E
light (the owner: "a submenu to use them").

- **Chosen** in the Background photo's menu, under "Photo effects", and in
  Settings, on the new tab page's under the photo: no arcs, light arcs (the
  first choice) or smooth arcs, and the grid on or off (the owner: their
  level chosen in the menus, to pick the one wanted later). The submenu is
  greyed out with another photo, with none, or with the photo not filling
  the page: the shapes are drawn on that photo.
- **Drawn by the graphics card where there is one** (the owner: "elaborati
  dalla GPU invece che la CPU"; a processor's own card counts): at its first
  light the page asks its engine for a card to draw with; then the
  card draws the arcs, their nodes and the grid (WebGL) and the page only
  tells it the time: its own work for one picture is 0.04 ms against 0.40 in
  the test environment. Nothing is forced in the engine: the page takes what
  the engine already offers.
- **In full detail there** (the owner: "belli dettagliati senza
  risparmiare"): at the screen's own rhythm (every picture of it with the
  smooth arcs, one in two with the light ones); a soft light round each lit
  arc, a running light with a glow round it, a tail that thins out and a
  head that goes white; a glow in each node's flash and a second ring; the
  grid's lines with their own glow, brightest right behind the scanner, and
  the scanner's thin line of light on the planet.
- **Without a card, light on the processor**: with no card, with a driver
  the engine refuses, or where the engine would draw WebGL with the processor
  (measured: that costs as much as the SVG, 16.2 s of processor against 15.3
  in 25 s, so it is never used), an SVG draws them, the arcs at 30 pictures a
  second (smooth) or 15 (light) and the grid at 15; and if the card is lost
  on the way, the SVG takes over at once.
- **Behind the glass** (the owner: "tutto il giro completo"): the lights pass
  behind the page's panes (the search field, the tiles, the counter, the
  greeting, the clock), blurred by them. Without a card this costs the
  processor about a sixth more (13.5 to 15.6 s in 25 s with the light arcs
  and the grid).
- **Light**: their shapes are sent to the page only then, and who draws them
  is made at the first light, not while the page opens; they run only while
  the logo's light runs and rest and stop with it; none with "Interface
  effects" off, with reduced motion or in battery saver.

### The logo's light is drawn by the graphics card

On the new tab page the light that runs over the logo (its circuit, its rim,
the flow under the letters, the letters and the grid behind them) is drawn
by the graphics card where there is one (the owner: "stessa cosa per la
pagina iniziale, voglio il massimo dettaglio ma tutto sulla gpu").

- **One description of the light**: it is still written once, in the page's
  CSS. At the first pulse the page reads from itself what a pulse lights (131
  shapes and their 160 animations, as the engine resolved them), and from
  then on the card draws every picture of it (WebGL) at the screen's own
  rhythm, where the page moved the SVG on 17 times a second; the SVG stays
  unseen and still. The timing and the look are the CSS's: at four moments of
  a pulse the card's drawing, without its own additions, lights as many
  pixels as the SVG's within a tenth, and fewer than 4 in 100 of them are far
  off.
- **In full detail** (the owner: "belli dettagliati senza risparmiare"): a
  soft light round every running light, on the circuit's traces a tail that
  fades and a head that goes white, and a soft light round the pads, the
  letters, the rings and the grid's cells.
- **Its cost**: the page's own work for one picture is 0.4 ms in the test
  environment, and the card does the drawing (one step of the SVG took the
  page 0.2 ms, and the engine then drew its 131 shapes again); nothing at
  all between two pulses, as before, and the light still rests and sleeps
  as it did.
- **Without a card, as before**: with no card, with a driver the engine
  refuses, or where the engine would draw WebGL with the processor, the SVG's
  own animations draw the light; and if the card is lost, the SVG is seen
  again and takes over at once, a pulse on its way starting again with it.
- **The rim's light stays on the rim** (the owner: "la luce che c'è nel bordo
  del logo non è centrata bene, è troppo all'interno del bordo"): the card's
  soft light round the rim's strokes went past the rim's inner side, over the
  dark face, where it shows, and past the outer one over the page, where on a
  pale page it does not, so the light looked moved inwards (measured on an
  enlarged picture: its middle 2 px inside the rim's, of a rim 11 px wide).
  Where the card draws, nothing of the rim's light now goes past the rim's
  own sides (its middle within a third of a pixel of the rim's).
- The light of the name under the logo is still the page's own.

### Fixed: a thin line beside the K of the name while it turns

On the new tab page, while the K of "Internet Kontrol Experience" turned, a
thin vertical line showed before it and a fainter one after it (the owner:
"perchè c'è quella linea verticale prima della K nella scritta sotto?"). It
was the K's own shadow, left in the name: the name's shadow was made on the
picture the K's hole is cut in, and a shadow is made before a hole, so it was
the shadow of the whole name, K included, and the hole then took the K and
left the part of its shadow that fell outside. It was there since the K
turns (1.1.34), with or without a graphics card. The shadow is now made
around the picture, of what the hole leaves: the same shadow at rest, and
nothing at the K's sides while it turns.

### The address bar's lights are drawn by the graphics card

The loading line, the pulses round the shield's octagon and the light on its
number's rails (the owner: "tutti gli effetti grafici di ike passino per la
gpu ... la cpu deve fare l'essenziale per il funzionamento del browser"; "la
barra che scorre quando carichi un sito la voglio disegnata dalla gpu ... il
piu' dettagliata possibile con effetto scia").

- **The loading line**: light runs along the bar to a white-hot head, with a
  halo round the head, a glow that fades behind it and the sparks it leaves
  on its way; it goes out softly when the page has come.
- **The shield**: the two pulses round the octagon are comets with a tail
  that thins out, a halo and a hot head, and the rim's light, the inner pulse
  and the wave where they meet; the light on the rails has a white head too.
  60 pictures a second (15 before).
- **How**: a see-through sheet over each, where the card runs a small program
  for every pixel; the processor hands it a few numbers for each picture and
  repaints nothing (the page's frames under the loading line repainted it
  before). What does not move (the octagon, the rails, the number) and the
  number's turning wheels are painted as before.
- **Without a card**: where no card draws the windows, where the processor
  stands in for one, or when the card refuses a program, all three are
  painted as before (the flat line; the pulses and the rails' light 15 times
  a second). Nothing is forced, in the engine or in the windows: I.K.E. asks
  once, at the first light, what draws them.
- **Not measured on a card**: the test environment has none (the tests' card
  is drawn by the processor), so there is no figure of the processor time
  saved.

### A real card or not: the browser says it, the protection is untouched

The owner: "la GPU deve andare ... e che non comprometta il fingerprinting".
The new tab page's lights (the photo's, the logo's) are the card's only where
a real card draws; where the processor would draw them in a card's place, the
page's SVG costs less.

- **What was wrong**: the page asked the card's name to tell the two apart.
  It cannot: the protection against fingerprinting gives every page, I.K.E.'s
  own too, another card's name, so that check let every card through. With a
  real card nothing changed (the card drew, as wanted). Without one, the
  engine's own refusal to draw WebGL with the processor was the only thing
  that kept the page's lights off it (it does refuse, measured on a display
  whose OpenGL is the processor's: no WebGL at all for the page).
- **Now**: the browser itself reads what draws its windows, as it does for
  the address bar's lights (the name never leaves the browser's own code),
  and the page is told one thing, on I.K.E.'s own page only: "no real card"
  or nothing. The page no longer asks for a name. The protection against
  fingerprinting is not touched and no site sees anything new.
- **Tested**: where the browser knows the processor draws, the page's SVG
  draws the logo's light even with an engine that would hand the page a
  WebGL drawn by the processor; where the tests' card counts as real, the
  card draws it. The address bar's lights were also run on a Wayland display
  (not only X): the sheets are made and draw there too.
- Before the browser has asked (the first three seconds after the window is
  built), the engine's own refusal still decides for the page.

### A video leaving full screen leaves the window as it was

A window in full screen (F11) stayed so no more when a video in it left its
own full screen: the window followed the video out (the owner). It now goes
back to what it was before the video: in full screen, maximized or not.

### The toolbar's buttons move when they are clicked

The owner: "the broom could pretend to sweep, the others turn or move in some
way"; then, of half a second, one and two seconds shown side by side: one
second). Each toolbar button without a movement of its own now gets one on a
click, of about a second so that the eye follows it (the broom's sweep 1.3 s). Only the icon moves, inside its own
button, whatever the icon theme:

- Back and Forward take two steps their way, and Home hops.
- The reader's page turns, and the screenshot's shutter closes with a flash.
- Picture-in-picture jumps to its corner, and the split view parts.
- The private window hides a moment.
- The broom sweeps twice and raises a little dust.
- Zoom and Site resources pulse twice.
- The bookmarks tilt out of their shelf.
- The printer feeds its sheet, twice.
- Send flies off and comes back.

Reload (its fade into Stop), the Dark Engine (its sun turning into the moon)
and Downloads (its arrow, ring and pop) keep their own.

- **Their length is chosen** in the toolbar's menu (a right click on the
  toolbar) and on the strip shown while it is arranged, under "Button
  animations": no animation, half a second, one second (the first choice) or
  two seconds (the owner).
- **Light**: at most 30 pictures a second, only the button painted again, its
  length at the desktop's animation speed, nothing running at its end.
- **Off** with "Interface effects" off, with reduced motion, in battery
  saver, and while the toolbar is being arranged.
- New module `ike/toolpress.py`, drawn by the toolbar's own style
  (`polish.RoundHoverStyle`).
- Tests: `tests/test_toolbar_press.py`.

### The new tab page keeps its order when the window is resized

The clock and the weather did not keep their place (the owner, "look at how
KDE does it"). Moved or made larger in "Edit page", they were placed once,
before the weather and its details arrived: the block then ran out of the
window, or stood away from its edge after a resize. In a narrow window, the
clock and the weather covered the blocked counter.

- **Each element keeps to its side, as a widget of KDE's**: placed again
  whenever its own size changes (the weather, its details, the fonts, a
  window resized), never half out of the window; one moved keeps its own
  width instead of wrapping against the window's edge, and its margin is
  counted without the scroll bar.
- **The corners keep their room, as KDE's panels**: the greeting, Settings,
  the background photo's button, the clock and the weather. The column in
  the middle moves away from them instead of running under them. In a window
  too small for both, the logo and the gaps get smaller first; then the
  clock and the weather go under the column, which scrolls. With nothing in
  the way, the page is exactly as before.
- Tests: `tests/test_newtab_room.py` (eight window sizes, a live resize, the
  weather arriving later, an element moved and made larger).

### Faster: the start and new tabs

Measured before changing anything, on the usual start (the session restored,
the new tab page with I.K.E.'s own photo, the default filter lists) and on
new tabs; no protection, setting or page changed (the record and the method:
docs/review/tests-and-performance.md, "1.1.44, start and new tabs").

- **A new tab opens in about half the time** (about 190 → 105 ms to the
  loaded page in the test environment) and **the first page of a start comes
  about a quarter sooner** (about 615 → 450 ms). Most of both was the photo
  behind the new tab page: 3840 x 2160, decoded whole for every new tab and,
  at each start, once more in the interface's thread for the grid that keeps
  the page's text readable. Now the page is given a copy of the photo no
  larger than the largest screen needs to be filled by it (a JPEG, a PNG for
  a photo with transparent parts), made once and kept in
  `~/.cache/ike-browser/newtab-photo` with the grid; both are read back at
  the next start. The stored photo is never changed, a 4K screen and the
  "centre" placement still get the photo itself, a larger screen plugged in
  gets a larger copy, and removing or changing the photo removes what was
  kept. The same holds for a photo of the user's.
- **A restored session shows its page sooner**: the page of the tab the
  window shows is asked for while the window is being built, as the first
  page of a start without a session has been since 1.1.23, with the request
  interceptor, the filter engine and the page scripts in place at that
  moment. The other tabs wait until they are shown, as before; a tab of a
  container is asked for as before.
- **Small costs of every start removed**: Qt is no longer asked a second time
  to follow the system's colours (it read the desktop's theme and styled
  every widget again, about 9 ms); Python does not search for garbage among
  the modules and settings it is loading (about 10 ms) and sets them aside
  once the application is made, so later searches are shorter too; the
  widgets of the Resources window are loaded when it opens (about 7 ms).
- **Page loads, with the translation on**: after every page load the
  translation catalogue (122 models) was read and checked whole to learn
  which languages it knows (about 8 ms of the interface's thread per page):
  read once now. The first page of a session that does not say its language
  made the window stand still for about 0.2 s while 34 language packs were
  read and counted to recognise it: the result is kept in the cache folder
  (`language-trigrams.json`), the same trigrams, the same language found, in
  3 ms.
- The whole of I.K.E. was gone through again for speed, memory and processor
  (the record: docs/review/tests-and-performance.md, "The rest looked at").
  Python's own share of the main process is 22 MB of 313; nothing else of
  I.K.E.'s own costs more than 2 ms of a page load. Five further ideas change
  something that is seen or cost memory, and wait for the owner's word.

### Faster: while it is used

The owner asked for a general and deep pass on speed and responsiveness while
I.K.E. is used, at every protection level, with the Dark Engine off and on,
with nothing broken or taken away. Every level was measured with dark mode
off and on, the page from inside with the engine's own profiler, and the
interface on its common actions (docs/review/tests-and-performance.md,
"1.1.44, while it is used"). What reads the whole history on the interface's
thread was the one cost that grows with the years (the history is kept for
ever unless the user chooses otherwise):

- **The address bar's suggestions**: a few letters that many addresses hold
  made every page that matched be grouped and sorted before six were shown
  (58 ms with 100,000 pages in the history, 15 ms with 30,000, each time the
  typing paused). The history now gives only its first six: at most 14 ms
  and 4 ms. The same pages are suggested, the bookmarks first; among pages
  opened as often, the last seen comes first (their order was left to
  chance).
- **The broom's panel** read the whole history once for each other site of
  the page, to tell the trackers from the sites the user opens himself (3 ms
  each with 30,000 pages, 10 ms with 100,000; a page with twenty other sites:
  0.2 s). It reads it once for all of them, with the same answer for every
  site.
- **A toolbar button's panel** (the broom's, dark mode's, the zoom's, the
  downloads', the translation's) was refreshed twice each time it opened;
  the broom's counted the site's cookies and stored data twice. Once now:
  the broom's panel opens in 13 ms instead of 43 in the test environment.
- **The protection and the Dark Engine were measured, not changed.** A frame
  of a page costs 3 to 4 ms at Balanced and above for the fingerprinting
  protection (most of it the engine preparing WebGL's two interfaces, which
  the protection must cover before the page can reach them) and about 3 ms
  with the Dark Engine; the Dark Engine's own work on a page of 3,000
  elements is 20 ms. No work done twice was found in either on these local
  pages: they stay as they are there (a real site's palette of thousands of
  colours: the next section).
- At rest I.K.E. uses nothing on the new tab page once the logo's light has
  gone to rest, and under 1 % of a processor on a page (the shield's light).

### Faster: sites with a palette of thousands of colours (Dark Engine)

The owner asked for faster page loads only if the Dark Engine and the
protection keep working as they do, checked on real sites. Fourteen well-known
sites were loaded live at Balanced with the engine's own profiler (an
encyclopedia, developer documentation, a distribution's wiki, news and
technology sites, video sites, a forum, a search page). With the Dark Engine
off, I.K.E.'s own scripts take 15 to 126 ms of a page: nothing worth a change.
With it on, most pages cost 0.1 to 0.6 s and one technology news site 1.9 s:
three of its rules hold about 1,870 colour variables each
(docs/review/tests-and-performance.md, "1.1.44, real sites").

- **A large rule's variables are read in one pass.** The web engine finds a
  custom property by going through its whole block, so reading thousands one
  by one costs with the square of their number (110 ms each time such a rule
  was read). From 200 declarations on, the Dark Engine reads them once from
  the block's own text. The reading is checked against the block (the same
  names in the same order, the block's own answer for the first and the last
  of them); a text that is not what was expected is read one by one, as
  before. Smaller rules are read as before.
- **A rule read again does not write what is already there.** A rule is read
  again each time one of its pictures comes back (six times on that site),
  and every value written before was written once more, one by one. A value
  still in the block as the engine left it is now left; one the page changed,
  removed or overwrote meanwhile is written, as before.
- **The gain**: the engine's work on that site's page from 1.7-2.0 s to
  0.25-0.35 s; three other sites 0.1 s less; the others unchanged. 1.1.37
  had made the first writing of such a rule fast (the rule made again once);
  its reading, and every later reading, had stayed as slow.
- **The same result as before**, which is what was asked. Saved copies of the
  fourteen pages give the same rules' text, the same eighteen colour
  properties on every element and the same picture with both engines, as
  loaded and again after the page is scrolled and changed by script (its
  palette changed, styles and content added, a theme switched and back);
  where two runs differ (a carousel's position, the order of the page's own
  late scripts), two runs of the same engine differ as they do. The one-pass
  reading gave the values of all 56,723 variables of the fourteen live sites
  exactly as the reading one by one. The sites used live as a reader does
  (scrolled to the bottom, an article opened, back), two rounds with each
  engine: no part left light that was dark before, no text that cannot be
  read, no error of the engine. The protection's code is not touched, and
  of 2,688 requests made in both of two live sessions none was decided
  differently.
- New test: `test_dark_engine_large_rule.py` loads a page with the engine as
  it is and with the same engine made to read and write one by one, while the
  page changes a large rule between one late picture and the next, and wants
  the same rules and colours; an engine that skips too much is found out.

### Lighter at Kontrol and Maximum: fonts no page can ask for

The owner asked whether the fingerprinting protection can use less memory and
processor without giving up any function or any protection. Measured part by
part (docs/review/fp-resources-1.1.44/README.md): Balanced costs about 3 ms and
0.3 MB for each document and nothing in it can be put off without a page
seeing it; at Kontrol and Maximum three quarters of the cost was the font
masks, 255 blank fonts made again in every document and frame (about 9 ms and
1.3 MB each time).

- **The masks are no longer needed**: a mask is there because a page could
  ask for an installed family by its name. I.K.E.'s own fontconfig file now
  makes those names useless to a page, with two rules. The Noto families of a
  single script ("Noto Sans Thai"...: 212 of the 255 names) get a name no page
  can ask for: their own followed by a key of 128 random bits, made once for
  the profile and kept in that file; every font's full and PostScript names
  get the key too. For the families that must keep their names (Noto Sans,
  DejaVu, Liberation, Cantarell, the CJK and emoji ones: the system's own
  rules name them), a page's request by name is turned into one for a name no
  font has, so the engine treats the family as not installed. All are used as
  before when a page shows their script (chosen by its characters) or asks
  for a generic family. 2 masks are left (the system's alias names).
- **Measured** on a page of 30 frames, the same commit before and after, at
  Kontrol: load 782 -> 453 ms, processor 1.52 -> 1.04 s, 29 MB less in the
  page and 79 MB less in all of I.K.E.'s processes; the protection's script
  in a document 15.1 -> 4.9 ms, in a frame 10.0 -> 1.3 ms. Maximum the same.
  The start and Balanced are unchanged.
- **The protection is better**: a page finds none of the 714 names of the
  list and none of the system's 586 families, before and after; and three
  ways round the masks are closed. A style sheet's `local()` loaded 929 font
  names and loads none; a shared worker found 100 families and finds none
  (the limits left open in 1.1.33); a page that asked for a family in bold
  or italic, with a text of many scripts, found 91 of the 255 masked names
  and finds none (the engine then asks the system for the family's regular
  style, past any font face: a mask never hid a family from that question;
  found during this work). The key never reaches a page: no mask and no
  script carries it, and the list of the local fonts is refused to every site
  while names are hidden.
- **The measure still decides**: the font check asks the engine itself, as
  before, and a family whose request is refused has no mask only while the
  check does not find it. It asks again when the engine's version changes.
- **Nothing looks different**: the interface and its font chooser keep the
  plain names; a PDF that names a font without carrying it is drawn as
  before (the viewer's requests are left alone); a desktop that names its
  interface font (KDE with Noto Sans) sees no change.
- **Every language checked** (the owner's order, 2026-12-05): every character
  of Unicode 16 in pages and in the interface (154 998, four fonts each in
  pages and eight in the interface), the real text of 348 Wikipedia languages
  (134 787 pieces), 62 live sites in about 50 languages (8145 pieces at
  Kontrol, 8100 at Maximum), and I.K.E.'s own interface in each of its 60
  languages (every text, 106 284 of them, and 26 pictures of the Settings,
  the menus and the error page for each language), before against after, at
  Kontrol and Maximum: all drawn the same, but for one bold button of one
  live site, which names an installed family (the limits below).
- Limits: the global levels Kontrol and Maximum only; the system's alias
  names "Sans", "Serif" and "Monospace" answer as on every Linux, with the
  default font of the common packs, as before; a bold or italic text for
  which a site names an installed family, in a script its other fonts lack,
  is now drawn with the script's default font, as the regular style always
  was at these levels; a style sheet that offers an installed font with
  `local()` before a download now downloads; a rule of the user's own
  fontconfig file that names one of the hidden families no longer acts
  inside I.K.E. at these levels; a site allowed the list of the local fonts
  at a lower level loses that permission at these levels.
- Tests: `tests/test_font_hidden_names.py` (new), `tests/test_font_names_140.py`.

### Fixed: an empty frame written in a frame's own HTML was not protected

Found while measuring frames, at Balanced, Kontrol and Maximum: an empty
`<iframe>` written in the HTML of a frame of the site, or of a `srcdoc` frame,
answered with the engine's own values (canvas without noise, the real number
of cores, the real graphics card), to that document's script and to the page
around it. Such a document keeps the window the page around had protected;
its own protection found the work done and stopped without setting a guard
for the new document, and the guard of the page around watched the empty
document it replaced. Three lines of script on any page were enough.

- The protection of such a document now sets its guard too (the watch of the
  parser while it is built, `document.open`, the load of a frame); the
  window's DOM hooks are already there and are not put twice.
- Cost: 0.15 ms for each document of a frame; a script in such a frame that
  inserts very many nodes now pays what the same script always paid in a page
  (about half a microsecond for each node: the engine's own cost in a
  document that was watched while it was built).
- Test: `tests/test_frame_guard.py` (four new cases, read from inside the
  frame and from the page; they fail without the fix).

### Fixed: the error page in languages written from right to left

Found while checking I.K.E.'s 60 languages: the page shown when a site cannot
be reached stayed from left to right in Arabic, Hebrew, Persian, Urdu and the
other languages written from right to left: the text started from the left
and its full stop ended on the wrong side.

- The page now follows the language: the title, the text, the warning sign
  and the "Try again" button start from the right; the address and the
  engine's own error words stay from left to right. Nothing changes in the
  other languages.
- Test: `tests/test_error_page_direction.py` (Arabic, Hebrew, Italian).

### Fixed: a bar left at the bottom of the window

The owner: now and then a bar in the window's colour appeared at the bottom
and stayed until I.K.E. was closed. It was the status bar, which I.K.E. shows
only for the hint "Move button to a new position" while a toolbar button
held for a moment is ready to be moved.

- The bar was hidden again only if it still showed that hint. The mouse over
  a menu entry puts the entry's status tip in its place (or empties it), and
  the bar then stayed for good. It now goes with the hint whatever it says,
  and it is never left showing nothing: once its message is gone it hides,
  and a button still held gets its hint back.
- Screenshot, Print and Send to device open their menu at the press, and the
  menu then has the mouse: held for a moment (a menu read for a second), the
  button was readied all the same, with nothing that could end it. A button
  whose press opens its menu is no longer readied by a long press, nor is
  any button while a menu is open; it is moved in "Customise toolbar", as
  before. A press whose release goes to another window ends there.
- The second fault the owner reported, the toolbar's movable buttons
  missing with black behind them until the mouse passes over them, could
  not be made to happen: about 2,000 random sequences of what rebuilds,
  hides, moves and repaints the toolbar, on a real X11 screen with the
  engine's composition and a backing store cleared before each paint (the
  case in which an unpainted area shows black), at whole and fractional
  scales, left no area unpainted. Nothing was changed for it; it is open.

### No personal identity in the commits

Git writes the computer's own name and e-mail address into every commit, and
an agent working with them put them on GitHub. AGENTS.md now tells every agent
(Codex included) the repository's privacy rule and to commit with its own
anonymous identity, and every pull request is checked: "No personal identity
in the commits" (`tools/check-identities.py`, in "tests checks", reading the pull
request's commits with git alone, with no token or right for the job) fails
when an author or a committer uses an address that is not an anonymous one (GitHub's
noreply addresses, its bots, the agents' own); it never prints the address.

### The code kept in order

The owner asked whether the code is in order and easy to update, to tidy it
where needed, and for that to be a strict rule for every change from now on
(the review: docs/review/code-order.md).

- **Tidied**, with nothing that is seen or measured changed: six definitions
  nothing used are removed (two colours of the close button, a constant of
  the weather, three helpers, and in `ike/webview.py` a way to add a script
  to one page together with the step that removed such scripts at each
  navigation, which had nothing left to remove); the four icons drawn by
  their own `paint()` share one `pixmap()` (`icons.PaintedEngine`) instead of
  carrying four copies; the gliding mark of the tabs and of Settings is
  painted from one place (`polish.MarkGlide.paint_on`). 113 lines less, 44
  more.
- **The rule**: "Clean code" in CLAUDE.md, AGENTS.md and ROADMAP.md, for
  people and for every AI agent: one thing in one place, nothing dead left
  behind, functions short enough to follow, every module saying what it is
  for, no larger rewrite without the owner's word.
- **What keeps it**: `tests/test_code_order.py`, on every pull request,
  refuses a module without a docstring, something defined and never used,
  the same function written twice, a new function over 100 lines and one of
  today's 18 long ones growing further.
- Left for the owner, none done: the window's class (185 methods) and
  Settings' (84) each split into their natural parts, the long functions,
  the 109 `except Exception`.

## 1.1.43

### Experimental Cyber Effects

- Appearance includes 18 opt-in effects (CE-A through CE-R), with an example
  preview and an individual switch for each. The effects start disabled and
  follow the interface effects setting, reduced motion and battery saver.
- Short feedback accompanies real browser events such as reopening a frozen
  tab, unlocking the password manager, saving a bookmark or switching workspaces.
  The new-tab map uses a brief, bounded overlay on the official background.
- Matrix adds a local QR preview for HTTP(S) page addresses up to 106 encoded
  bytes. The drawing stays outside the code and its quiet zone.

## 1.1.42

### The I.K.E. Translation Engine: fast or quality models

- **Translation models: Fast or Quality**, in the Translate panel of the
  toolbar button and in Settings (Language, Translation): one choice, the
  same in both; a private window keeps its own, never saved.
  "Fast" is the default and changes nothing. "Quality" uses larger OPUS-MT
  models that translate better but more slowly, for the 17 pairs that have
  one:
  - English to Italian, French, Spanish, Greek and Turkish, and French and
    Turkish to English: the large "tc-big" models (about 230 MB each,
    CC BY 4.0);
  - Arabic, German, Spanish, Italian, Dutch, Russian and Chinese to English,
    and English to German, Dutch and Russian: the "base" models (about 79 MB
    each).
- On 200 sentences of FLORES-200 the quality models score about 1 to 5
  COMET points above the fast ones. They handle website menus and buttons
  better, and they keep names with accented letters (Erdoğan, Fernández) and
  symbols such as "$" intact.
- Each quality model is downloaded only when a translation needs it. Until
  it is downloaded, the fast model already on the computer translates. A
  language without a quality model keeps its fast one.
- Catalan, both ways, and Greek to English keep only their fast model: the
  quality candidates translated worse. Quality models for more languages can
  be added later without any other change.

### Signing

- `tools/publish.py` leaves nothing on the owner's computer once it ends:
  makepkg's folders, the packages (they are on the release), the signed files,
  the translation engine's files and the Rust crates of the build (no longer
  in `~/.cargo`), of this version and of earlier ones.

### Startpage with the Dark Engine

- **Startpage with the Dark Engine on a dark desktop**: Startpage follows the system's dark
  theme by itself, and the Dark Engine darkening it again left its results
  page blank about one time in two. I.K.E. now tells the Dark Engine that
  Startpage is dark by itself on a dark desktop (its own hint, kept with every
  Dark Reader list, `ike/darkfixes.py`): 20 loads of 20 shown. On a light
  desktop the Dark Engine darkens it as before.
- **Startpage's search field too light in light mode** on a dark desktop:
  Startpage went dark by itself under the theme's white field. The theme's
  light colours now apply only when the system is light; on a dark system the
  light theme keeps Startpage's own dark field and text, with KDE's shapes.

## 1.1.41

### The I.K.E. Translation Engine: pages translated on your computer

- **Translate on your computer.** CTranslate2 translates pages in place and
  opens selected text in a popup. The page address and text never leave your
  computer, and you can restore the original page.
- The fixed Translate button pulses three times when a page in another
  language can be translated, then stays tinted. The panel shows the
  detected language, translation progress and any model needed. You can
  always translate a language or a site, or exclude a site. Private windows
  keep their own choices. Translation settings show installed models, the
  space they use, exclusions and credits.
- **No Intel MKL**: the engine is CTranslate2 4.9.1 built by I.K.E. with oneDNN
  (free licences: MIT, Apache-2.0), from SSE4.1: it runs on a 10-15 year old
  processor without AVX2 and on a new one, which gets AVX2 or AVX-512 by
  itself. OPUS-MT models (University of Helsinki): the small "tiny" ones for
  the most common languages, German and Spanish straight to Italian, and the
  languages below; the others through English.
- **Downloaded only when needed, and checked**: the engine (11 MB) and each
  model (21 MB, 79 MB for German and Spanish to Italian) are downloaded the
  first time a translation needs them, from this release's own files, and
  each is checked against the SHA-256 the signed update carries
  (`ike/resources/translate-catalog.json`). The engine runs in its own
  sandbox, without network.
- Removed Google Translate, Yandex Translate and custom addresses for page
  translation, and DeepL, Google Translate and Lingva for selected text.

### The I.K.E. Translation Engine: 51 languages

- **51 languages translated on your computer**: Afrikaans, Albanian,
  Armenian, Azerbaijani, Basque, Belarusian, Bengali, Bosnian, Bulgarian,
  Croatian, Czech, Danish, Estonian, Filipino, Finnish, Galician, Hebrew,
  Hindi, Hungarian, Icelandic, Indonesian, Japanese, Korean, Latvian,
  Lithuanian, Macedonian, Marathi, Norwegian, Polish, Portuguese, Romanian,
  Serbian, Slovak, Slovenian, Swahili, Swedish, Ukrainian, Urdu and
  Vietnamese join English, Italian, German, French, Spanish, Dutch, Russian, Turkish,
  Greek, Catalan, Arabic and Chinese. Georgian, Tamil and Thai pages are
  translated into the other languages.
  Every language reaches every other through English.
- OPUS-MT "base" models (University of Helsinki, Apache-2.0; English to
  Korean CC-BY-4.0), about 75 MB each (210 MB English to Korean), downloaded
  only when a translation needs them. A model that writes several
  languages (English to Bosnian, Croatian, Slovenian and Serbian) is one
  model: the catalog tells it which language to write. English to Korean is
  made from the University of Helsinki's original model: the copy on Hugging
  Face lost its Korean vocabulary and writes nonsense.
- Every model is tried on sample sentences when GitHub builds it, in the
  right language and script, before it can be published.
- **The Translation Engine keeps itself up to date** (AUTOMAT, no AI): every
  day a newer CTranslate2, oneDNN or SentencePiece, every Monday a model
  whose weights, vocabulary or settings changed (not a change of its
  description). Only what changed is built, tried against the version in use
  (quality, speed, memory, the code of older processors, the worker in its
  sandbox) and published with the next signed version; every other model
  keeps its file, and nothing already downloaded is downloaded again.
- A page that does not say its language is recognised among the 54 languages
  by I.K.E.'s own language packs: a language with its own letters (Hebrew,
  Korean, Thai...) by its letters, the others by their most frequent groups of
  letters, now told apart even when close (Spanish and Galician, Danish and
  Norwegian, Bulgarian and Macedonian).
- Japanese and Chinese translations lose the spaces some models put between
  words.

### The search theme: no more jerks, cleaner light pages

- **The jerks, especially in dark mode** (the owner): a few of the theme's rules
  made the engine restyle the whole page at every change of a class: one that
  hid a logo inside a box found by part of its class name, `:has()` rules with
  a descendant, a round-corner rule for wrappers. On DuckDuckGo's images a
  change cost 20-70 ms with the theme on and 0.03 ms off; the Dark Engine
  changes classes all the time. Now every rule is about the element itself:
  the same 0.03 ms as without the theme (DuckDuckGo, YouTube, Startpage, light
  and dark), and a test refuses such rules (tests/test_searchtheme.py).
- **Light pages**: darker text (#1b1e20), secondary text and links (#454e57,
  #17608f); the browser's own controls (drop-down lists, check boxes) keep their
  look, no black frames; Startpage's text drop-downs ("All regions", "Any
  time") are left as text; no frame round the sites' icons.
- **Cleaner**: Startpage's product ads, DuckDuckGo's ads, Google's, Bing's,
  Qwant's and Ecosia's sponsored results, Bing's photo, its dark overlays and
  feedback buttons are hidden.
- The switch moves to Settings > Appearance (the owner), with a description of
  what it does now.

### Interface effects: screenshot corners, sliding switches, Settings bar

The owner's choices of the effects study (F with P4, A, B, P1, P2), in the
same version as the translation engine (the owner). Everything here is off with
"Interface effects", with the desktop's reduced motion and in battery saver,
as the effects before it, and each has its switch in `ike/polish.py` PARTS.
Nothing new runs while the interface is still: no thread, timer or polling,
no WebGL, shader, blur or extra picture.

- **I.K.E. Capture** (F): once a screenshot is taken (visible part, whole
  page, chosen area), four corners in the accent close round what was taken,
  as the frame of a camera, and fade: a fifth of a second. They are a widget
  of the window laid over the page after the picture was made: the picture
  never holds them, no second picture is taken, no white flash, and the
  window that saves the picture opens at once. While an area is chosen, its
  rectangle has the same corners, still (P4).
- **Switches that slide** (A): turned by a click, Space or the program, a
  switch's knob slides to its other end in 120 ms and the track takes the
  accent on the way. At both ends it is drawn exactly as before; a switch
  not shown yet, and the small switches of the menus (which close on the
  click), do not move.
- **Settings: the accent bar glides** (B): the bar beside the page in view
  glides to the page chosen next, as the vertical tabs' mark (the same
  `MarkGlide`, repainting only the band it moves through); on the right from
  right to left. The vertical tabs' mark is on the right from right to left
  too.
- **Plasma's animation speed** (P1): every transition of the interface takes
  Plasma's "Animation speed" (`AnimationDurationFactor`, kept between 0.1
  and 4 times; "instant" turns the effects off, as before). The loading line,
  tied to the page's progress, keeps its pace.
- **30 pictures a second over the page** (P2): what moves over the page (the
  page's fade, the flying icons, the sliding pictures, the toasts) is drawn
  at most 30 times a second, its last step always, so the page under it is
  composed again half as often. One movement at a time in each place: a new
  screenshot replaces the corners still shown.

## 1.1.40

- **Cover Your Tracks says "randomized fingerprint" again at Kontrol and
  Maximum**. It wants four values of five (audio, canvas, WebGL, plugins,
  cores) that differ between two sites. Audio, canvas and WebGL always did;
  the plugins never did: Cover Your Tracks sorts the plugins' texts before it
  compares them (`identify_plugins`: `plist.sort()`), so 1.1.30's order of the
  site's own gave the same value on every site, and I.K.E.'s own test, which
  did not sort, did not see it. The cores differ only where the computer has
  8 or more (4 or 8 per site), so on a computer of 4 cores it said "unique".
  Now each of Chrome's five PDF viewers lists its two types (application/pdf,
  text/pdf) in an order of the site's own too: the same entries and types,
  a sorted text that differs between two sites 31 times in 32. A page sees
  them as the engine's own (the same plugin at every read, `item()`,
  `namedItem()`, a type's `enabledPlugin`), checked against the shield off.
  Balanced keeps its two invented entries (`ike/resources/fingerprint.js`
  `swappedPlugin`; tests/test_cover_your_tracks.py, which now compares the
  plugins sorted as Cover Your Tracks does, on six sites).

### The new tab page: this month's counter only; holidays of your country and famous sentences

- The blocked counter shows this month only (the owner); the month before
  stays on the ike:kontrol page.
- Greeting, "Holidays to remember": a new choice, "Holidays of my country":
  the public holidays, civil and religious, of the country of the system's
  language and region (34 countries: Italy, Germany, Austria, Switzerland,
  France, Belgium, the Netherlands, Spain, Mexico, Argentina, Portugal,
  Brazil, the United Kingdom, Ireland, the United States, Canada, Australia,
  Poland, Czechia, Slovakia, Hungary, Romania, Greece, Sweden, Norway, Denmark,
  Finland, Russia, Ukraine, Türkiye, Japan, South Korea, China, India), "Today
  in Italy: Festa della Repubblica", the holiday under its own name, the
  country's name from the engine. Fixed dates, days from Easter (western and
  Orthodox) and "the n-th Monday" kinds, worked out in the page; nothing is
  asked of the network (`ike/resources/holidays-national.json`). Off like the
  other traditions until chosen.
- 30 famous sentences of philosophy and history among the friendly lines
  (Socrates, Seneca, Marcus Aurelius, Laozi, Confucius, Kant, Camus, Caesar,
  Galileo, Newton, Armstrong, Martin Luther King Jr., Marie Curie...), with who
  said them, in all 59 languages.

### The search engines in KDE's style, clean pages

A switch in Settings > Search, "Search engines in KDE Breeze colours", off
until it is turned on (ChatGPT's prototype in `experimental/search-theme-engine`,
integrated and redone on the owner's mock-up): the ten default engines
(Startpage, DuckDuckGo, Brave Search, Qwant, Ecosia, Mojeek, Google, Bing,
Wikipedia, YouTube's results) as sober KDE pages.

- KDE's shapes everywhere: square, flat bars; fields with 6 px corners and a
  1 px frame (KDE's blue when focused); buttons, tabs, chips and menus 5 px;
  nothing left round but real switches and radio buttons.
- Each result in a KDE card (8 px, a thin frame, a little space around it),
  the results' titles and the chosen tab in KDE's blue, the rest neutral.
- The engine's logo gives way to its name, in KDE's blue (DuckDuckGo's and
  Brave's results bars: a small name, or nothing where there is no room).
- Clean pages: the engines' pop-ups, promotions of their apps, extensions,
  browsers and subscriptions, their feeds and feedback buttons are hidden;
  the results, their pictures and videos, the search field and every
  setting stay as they are, in the same order.
- Light: Breeze's colours. Dark: the dark mode's own colours (the Dark Engine
  or the engine's own), with KDE's cards, titles and shapes; the Dark Engine
  leaves the theme's sheet as it is (`darkengine.js`, one line).
- Local and light: one constructed style sheet per engine (a few KB) from
  I.K.E.'s isolated world, run by Qt WebEngine only on the engines' exact hosts;
  no timer, observer, process, request or element added; nothing at all on
  other sites. The protection, Maximum's included, is the same with it on.
- Checked by a measuring script on every page that could be reached (no round
  corner, no name over the search field, the search field there), by
  tests/test_searchtheme.py and tests/test_search_theme_browser.py; measured
  with `tests/measure_search_theme.py` (docs/review/search-theme/README.md).
  The results of Google, Ecosia, Mojeek and Wikipedia could not be seen from
  the cloud machine (their "not a robot" pages): their rules are from the
  engines' known structure.

### Lighter at Kontrol and Maximum: fewer font masks

At Kontrol and Maximum fingerprint.js puts a blank "mask" in every document
and frame for each font name a page could ask for, so no site learns which
fonts the computer has (the owner: can it cost less with the same protection?).
fontconfig gave a font every family name it carries: "Noto Sans CJK JP" and
"Noto Sans CJK JP Light", "Noto Sans" and "Noto Sans Black", "DejaVu Sans" and
"DejaVu Sans Condensed". Now every font keeps only its first name at these
levels; a weight is still reached by its weight (font-weight), every script
by its own font.

- 322 masks -> 255 in every document and frame (Arch with noto-fonts, -cjk,
  -emoji). A page with 30 frames at Kontrol: 1446 -> 1296 ms (-10 %), CPU
  -9 %, memory -5 % (docs/review/fontmask-names/README.md).
- **A small leak closed**: four scripts of noto-fonts carry a second name
  (Noto Sans EgyptHiero, ImpAramaic, InsPahlavi, PsaPahlavi) that Qt does not
  list, so they had no mask and a page could find them. They are gone now,
  and tests/test_font_names_140.py checks that every name the engine can find
  has a mask.
- I.K.E.'s interface draws every script as before (50 scripts measured: the
  same font and width); pages too; the protection's 132 tests pass.
- The renaming happens when fontconfig reads the font files, so these fonts
  get a cache of their own in ~/.cache/ike-browser/fontconfig (about 1.5 MB):
  made once, about 0.3 s more at the first start at Kontrol or Maximum and
  again after the installed fonts change; every other start as before.
- Tried and not adopted: one name per script (214 masks, -14 % time and
  memory) changes how ten scripts look in the interface and turns a script's
  serif style into its sans in pages.

## 1.1.39

- uBlock Origin scriptlets: f8827a4e1e (2026-11-28) -> 107ff911f2 (2026-11-27) (1 changed, 0 new, 0 removed)

## 1.1.38

### Faster with the Dark Engine

A study of 1.1.37's speed (the owner: pages felt slow), every level from Off
to Maximum with the Dark Engine off and on, 26 real sites and 7 local pages,
Speedometer 3.1, JetStream 2.2, MotionMark 1.3 (docs/review/speed-1.1.37/).
Without the Dark Engine 1.1.37 loads pages as fast as 1.1.36 (594 pairs of the
same page: 0.998); the Dark Engine made pages 25-36 % longer to load and some
seconds longer.

- **A site's palette of colour variables no longer holds the page up**. Sites
  that define their colours as CSS variables, the whole palette repeated in
  dozens of their rules, had every variable written three times (background,
  text, border) one by one: the engine looks a variable up through the whole
  rule, which grew with each write, so the cost grew with the square (a large
  news site: 114,644 writes, its first paint 4 s later). Such a rule is now made
  again once, at its place, with the variables appended. Measured: that site's
  engine work 3.7 -> 0.9 s and its first paint 4.0 -> 1.3 s, a code host's
  4.1 -> 1.2 s; the colours of all 24,000 elements of five saved pages
  identical. Speedometer 3.1 with the Dark Engine: 7.03 -> 7.42, a run 10 %
  shorter.
- **The engine's own downloads wait their turn**: the pictures it judges, other
  sites' style sheets and icon files, at most 4 at a time and at a low
  priority. On a site's first visit (an empty cache) it asked for every
  picture its rules name at once, about 230 on Speedometer 3.1, competing with
  the page's own requests.
- **A logo the lists invert stays right when it is light already**. Dark
  Reader's lists invert some sites' logos and icons, written for the site as it
  was drawn then (a dark logo on a light bar); a site that draws the same logo
  white on its own dark bar got it black on the dark page. An element an
  invert rule reaches is now looked at once: a light drawing on transparency
  keeps its colours, anything else is inverted as before. On 25 large sites
  with invert rules: one element spared, the logo that was wrong.

### Dark Engine: level badges and chart labels

- **A chart's tooltip drawn in SVG reads again** (a chart library's box that
  follows the mouse: a path with its colour as an attribute, drawn just before
  its text, in the chart's large SVG). The box was coloured as an icon's mark:
  a dark tooltip turned light under its light text, a white one stayed white.
  It is now coloured as a background, in charts only (an SVG larger than 320
  px; badges in small SVGs keep their handling). The test:
  `tests/test_dark_engine_chart_labels.py`.
- **A level's badge whose box gives its colours** (a site's users' levels next
  to their nicknames: an SVG with no colour of its own, its box giving the white
  of the number and the level's colour) keeps its white number: the engine's
  colour for SVGs drawn with no colour (the text's) is now inherited from the
  page's root, no longer given to every svg, which cut the white the svg takes
  from its box (the number had the hexagon's colour: red on red, gold on gold).
  The test: `tests/test_dark_engine_badges.py`.

### Lighter

- **No white flash, at no cost** (the owner's choice). 1.1.37 asked a page that
  is not made dark for its background at each step of its loading, which made
  the engine compute the page's style while it was still being built (about 4 %
  of the load time of the study's pages); the small script that looks once, at
  the page's first frame, is back (nothing measurable). No white flash either
  way (`tests/test_load_flash.py`).
- **The cookie-banner handler's watch costs nothing between its looks**: it
  was told of every change of every page and frame for about 19 s; it now notes
  the first change and stops listening until its next look. The same banners
  refused at the same moments.

### Installation

- **pacman upgrades from any earlier version again**. Up to 1.1.36 the install
  script compiled the Python files on the computer; 1.1.37 carried the same
  compiled files inside the package, at the same paths, and pacman refused the
  upgrade ("exists in filesystem", no packages upgraded: measured, 1.1.36 ->
  1.1.37). The package holds no compiled file any more; the install script
  compiles them right after installing, as before 1.1.37, so the start keeps
  its speed. Measured with pacman: 1.1.36 -> 1.1.38 and 1.1.37 -> 1.1.38 go
  through, the personal data untouched (`tests/test_package_upgrade.py`, which
  fails on 1.1.37's package).

### Interface

- **An option's explanation opens in KDE's style** (the owner): the small window
  an ⓘ opens has the window's colours, Breeze's thin line round it and
  slightly rounded corners, as I.K.E.'s other small bubbles; it was Qt's own,
  pale yellow with square corners on every desktop. It opens and closes as
  before (a click, Space or Enter; Esc or a click closes it).
- **Breeze's icons as KDE's own browser uses them** (the owner: "as Falkon"):
  where Breeze has a one-colour drawing for a menu or toolbar entry, I.K.E.
  now takes it instead of a colourful one (export as PDF, page source,
  close tab, recently closed tabs, the screenshot camera, the night and
  weather pictures, the extensions' list), and Quit is Breeze's
  application-exit, as in Falkon. The Settings sidebar and the ⓘ next to an
  option keep their colours. Other icon themes are unchanged.
- **The K of the name under the logo turns clean**: the turning copy of the K
  took a sliver of the "o" next to it, which turned with it as a thin light
  line at its sides.

### Safer

- **The HTTP cache and the compiled scripts' cache kept apart for each site**:
  a tracker's file cached under one site was served under another, at every
  level, so it could keep an identifier there (Chrome, Firefox and Brave keep
  them apart; Qt's Chromium does not by itself).
- **HSTS can no longer carry an identifier from one site to another**:
  remembered HSTS applies only to the pages the user opens.
- **Another site learns only the site a link came from**, never the page (a
  page asking for its full address to be sent gave the next site its path and
  query, tokens included).
- **Downloads**: Arch packages, Flatpak bundles, Snaps, KWin scripts and Plasma
  widgets, other shells' and Perl and Ruby scripts and Windows programs are
  asked like programs when they come from a listed or never visited site.
- **The owner first**: a release's staged rollout starts a day after its
  signature; "Check for updates" takes it at once.
- **Tab suspension loses nothing**: a tab holding text the user typed, or the
  opener of a pop-up, is kept; memory pressure is read from the kernel too.
- **Dark Reader's lists only from its published releases** (the owner's
  security plan, point 4). I.K.E. fetched them every day from the head of Dark
  Reader's repository, where changes not yet released land. It now reads the
  version of Dark Reader's last release and takes the lists of that release
  only, never an older one than it has; the same release is not downloaded
  again. The daily maintenance builds the copy I.K.E. comes with, and uBlock
  Origin's scriptlets, from their published releases too.

## 1.1.37

### Lighter

- **I.K.E. starts about 0.3 s sooner** (the owner). The package now carries its
  Python files compiled: the folder it is installed in is the system's, so the
  browser could never keep them itself and compiled every module again at every
  start (measured: 1.48 s to the start page without them, 1.14 s with them).
- **The cookie-banner handler works less on every page** (performance audit,
  C-4). It looks for a banner up to 24 times in about 19 seconds; each time it
  searched the whole page for the known platforms' buttons and read the text
  of up to 600 buttons, even when nothing had changed since the time before.
  Both looks now wait for a change of the page (a node added or removed, an
  attribute changed, a style sheet or picture loaded, a transition or
  animation started or ended, the window resized), and anyway come every
  fourth time and at the last; the known platforms' shadow roots are looked
  into every time, as before. Measured on 56 real sites: 17.5 ms of work per
  page instead of 41.0 (the most costly page 187 ms instead of 534), the same
  banners refused at the same moment, late banners too
  (docs/review/performance-audit-1.1.35/consent-c4.md).

### Dark Engine: marks drawn on shapes of their own

The owner's report of 1.1.36: the numbers of a site's level badges (white on
gold hexagons) were no longer white with the Dark Engine. A study of every way
pages draw icons, badges, counters, pills, ticks, rings, stars and flags (80
new pages in the technique catalogue, `tests/dark_engine/techniques_layers.py`,
from the icon libraries' documentation and the problems other dark modes'
users reported): 1.1.36 got 24 of them wrong, now 4 (docs/DARK-ENGINE.md,
"Known limits"). The whole catalogue of 187 pages: 26 wrong before, 6 now.

- **A badge drawn as one SVG keeps its colours** (a number on a gold hexagon,
  a glyph on a light disc, a tick on a green circle, a calendar's day, a bar
  with its value, in a `<symbol>` too): a mark on a shape of the same drawing
  that reads worse than the page drew it is shown with the page's own colours,
  its shape too, as a picture is. Drawings a page adds later (comments with
  their badges) are looked at half a second after.
- **Menus' bars, close crosses, slider dots, status dots, stepper lines and
  switch knobs drawn as small boxes of colour stay visible**: their colour is
  a mark's, made light as text is, not dark as a background (they were
  invisible on the dark page). A counter with its number keeps its dark box.
- **Small SVG drawings used as backgrounds** (a select's arrow, a close
  button's cross) are made light when dark: with no size of their own they
  were taken for large pictures and left dark.
- **An icon cut by a mask whose colour another rule gives**, **an SVG
  filter's tint** and **an SVG pattern** (a chart's hatched area: a white
  field before) are made dark and readable.
- Speed: Speedometer 3.1 over 8 rounds, the Dark Engine costs 10.9% (1.1.36:
  9.2%, the difference within the rounds' spread; Dark Reader: 26.2%). Pages
  load as fast as with 1.1.36 (Dark Reader: about twice the engine's time).

### Dark Engine: buttons keep their edge

The owner asked whether buttons could be hard to see once the page is made
dark. A study of how sites and the common libraries draw buttons (fills,
outlines, rings, shadows, gradients, glass, native buttons, design tokens,
chips, tabs, pagination, sign-in and cookie buttons: 56 new pages in the
technique catalogue, `tests/dark_engine/techniques_buttons.py`, each judged
by its label on its fill and by its edge against the page): the Dark Engine
got 4 wrong, now 1.

- **A dark button on a light page keeps its edge**: a black sign-in button,
  a design system's navy button, as dark as the page made dark (1.1:1), is
  given a faint light outline inside it (not while it is focused, when the
  page's own ring shows); its colours, its hover and its pressed state stay
  the page's. Only buttons (`button`, `role="button"`, the submit inputs and
  links whose class says button), each looked at once.
- **A thin ring drawn as a shadow** (`box-shadow: 0 0 0 1px`, the edge of
  buttons and cards in many design systems) is mapped as a border, light on
  the dark page; it was mapped as a background, dark on dark.
- Still: a link made a button whose class does not say so is not looked at
  (every link of a page would be).

### Interface

- **The shield's two lights a little thicker, and lighter on the computer**
  (the owner: thicker, not longer, so they stand out a little more). The
  trail running round the octagon and the light on the number's two lines
  are 30 % thicker, as long as before. While both run, the octagon's
  pictures (24 a second) now also paint the lines' light in the same
  repaint, and the number's turning wheels share one clock with the
  lines' light (24 pictures a second, one repaint for both): before,
  three clocks (24, 30 and 30 a second) each asked for its own repaint of
  the address field. Measured at double scale with every effect on (the
  octagon's pulses, the lines' light and the number changing 4 times a
  second): 7.2-7.3 % of a processor before, 4.9-6.2 % now; the octagon's
  pulses and the lines' light together 4.7-5.0 % before, 3.8-5.1 % now.
  And the shield's button now paints the address field's own background
  under itself, so a picture of its effects no longer repaints the
  address field and the toolbar behind it (the same look, pixel for
  pixel, light and dark): every effect on, 5.0-5.9 % before, 4.3-4.7 %
  now; the number turning with the lines' light 3.5-3.6 % before,
  2.6-2.9 % now. The number's wheels and the lines' light now move on one
  clock at 15 pictures a second, as the octagon's pulses now (the owner's
  choice of the preview: 24 before; their animations woke the program at
  every frame of the screen, 60 a second); a repaint draws only the parts
  it reaches; the number at rest is one picture made once; the points
  along the octagon's rim and the lines' shape are worked out once, not at
  every picture; and the octagon's trail is drawn in 12 pieces on every
  screen (24 on a scaled one before), the same look. Measured at double
  scale with every effect on: about 7 % of a processor in 1.1.36, about
  3 % now; the number turning with the lines' light about 2 %.

### No white flash while a page arrives

- **Never white before a page paints, whatever the site and the mode** (the
  owner: a dark site, and a dark site set light while dark mode is on,
  flashed white before loading, sometimes others too; "at most a dark grey
  flash"). A page that is not made dark showed the browser's white behind it
  until it painted itself: a dark site whose style comes late was white for
  20-30 ms in light mode. The colour behind such a page is now dark grey
  while it arrives; a page with no background of its own (it counts on the
  browser's white) gets its white back as soon as it has arrived: the browser
  asks it, in I.K.E.'s own world that the page never sees, at each step of
  its loading once its address has changed (and once more when it has
  loaded); nothing is added to the pages themselves, the new tab page
  included.
  Pages made dark and the new tab page keep their colours as before.
  `tests/test_load_flash.py` photographs the window every few milliseconds
  while a dark site arrives slowly (its style late, or its style sheet):
  white frames with 1.1.36 in light mode, none now.

## 1.1.36

### Lighter: the open points of the performance audit of 1.1.35

The four points the audit of 1.1.35 left open (R-K1, R-EPL1, R-PV1, R-UI1;
docs/review/performance-audit-1.1.35/), each studied and measured before and
after; only what measured a real gain was changed. No protection, feature,
picture or animation changed.

- **Kontrol and Maximum load pages with frames a third faster** (R-K1). To
  hide the installed fonts, every document gets an empty mask for each font
  the engine can find (321 here). An empty frame got its own 321 masks, built
  again for nothing: the masks made for the page are now put in its empty
  frames as they are (a mask of another document hides the font the same way:
  the same widths, the same answers). In a frame's own document the blank font
  is handed over as the engine's own kind of buffer: the checked constructor
  of a protected frame had refused the first kind and caught the error, 321
  times in every frame. Measured at Kontrol, a page of 30 frames, 3 rounds
  each: the page loaded in 1.69 s instead of 2.50, the browser worked 28.5 s
  instead of 37.8, and the pages' processes held 444 MB instead of 584. The
  fonts found by measuring text are the same in the page, its frames, empty
  frames (by canvas and by their own text, also after their font set was
  emptied) and every kind of worker.
- **The protection against fingerprinting starts quicker in every page and
  frame** (R-EPL1). Two things only a worker of the site needs (the number of
  lines of the workers' prelude, counted character by character, and the
  workers' settings written in ASCII) were worked out in every document and
  frame; they are now worked out at the first worker, from the same strings
  with the same functions taken at the script's start. The settings
  themselves are still written before any page script. Measured at
  Balanced, a page of 30 frames, 240 frames each: the script's work in a
  frame 0.9 ms instead of 2.4, in the page 6.0 ms instead of 7.8; at Kontrol
  its setup in a frame 1.1 ms instead of 2.6 (the masks of the fonts aside).
- **The Settings open quicker from the second time** (R-UI1). They read every
  language pack whole (59 files) to learn its name and scaled the new tab
  photo down again at each opening; both are now kept while the file keeps
  its size and time, and read again when it changed. Measured over 14
  openings: the pages are built in 146 ms instead of 245 (Language 7 ms
  instead of 86, New tab 26 instead of 72). The rest of an opening is the
  drawing of its 1,000 controls: building the pages only when shown would
  change how the Settings are made, for a small gain, and was left.
- Studied and left as it is (R-PV1): a picture of the page costs 40 ms here
  without a graphics card (about 8 ms with one), and a page loaded in the tab
  in front takes two (the fade's, and the tab's preview 0.6 s after the
  load). The preview is taken then so that changing tabs never waits for a
  picture (1.1.23); every way found to take fewer moves a picture back into
  the change of tab or risks the new page showing in the fade.

### Lighter: the performance audit of 1.1.35

The owner's study of I.K.E.'s memory and processor against Falkon
(docs/review/performance-audit-1.1.35/): the 250-300 MB more than Falkon
after some browsing were mostly memory the browser had already freed and
the system allocator kept. No protection, feature or effect changed.

- **Freed memory goes back to the system.** glibc raises its threshold for
  large blocks by itself each time one is freed, and I.K.E. frees large blocks
  often (a picture of the page for a tab preview or the page fade: 14 MB at
  2560x1440; the AdBlock engine's cache as it is read): afterwards blocks of
  that size came from the heap and the holes they left were never given back
  (127-189 MB kept after five real sites). The threshold is now fixed at
  256 KiB in I.K.E.'s own process before Qt starts. Measured on the same five
  sites: the main process 713 -> 529 MB; in the same hour I.K.E. used 1,346 MB
  in all, Falkon 1,443, I.K.E. 1.1.35 1,525. Page loads unchanged.
- **The small fades of the interface no longer pile up.** The fade of a tab's
  icon (and of the shield's, reload's, dark mode's), the star's pop, the
  site's colour on the address bar, the tab bar's hover and new-tab fades, the
  shield panel's growing bars, the fade of the bars over the page and the
  download button's pop each left their animation behind when it ended or was
  replaced; the tab's icon fade also kept the closed tab's view and its
  preview picture. 150 tabs opened and closed: 342 animations and 5 MB of
  pictures kept until the window closed, now none. Effects off had none.
- **The font check lets its off-the-record profile go** after its one
  measure (a first start, or new fonts): it stayed for the whole session.
- **The scriptlet index takes 4.7 MB instead of 14.2** and reads faster
  (22 ms instead of 29): its cache writes each of the 5,332 different rules
  once for the 24,013 domains that name them. The same scripts for every site
  (checked on 3,005 domains); the cache is made again once after the update.
- **The new tab page's logo light rests when nobody looks at it** (with
  "calm", the default): after six pulses, about half a minute, it waits until
  the page is used again (the pointer moves on it, a key, the wheel, the window
  or the tab comes back) and starts over. Left in front, the page made 17
  pictures a second for ever (measured without a graphics card: 45 % of a
  processor, 490 wake-ups a second; resting: 0.1 %). The pulse itself is the
  same.
- **The cosmetic filters are worked out once per page address**: they were
  asked of the engine when the address changed and again when the page had
  loaded; the CSS is still put in the page both times.
- **The Dark Engine leaves the profile when no page is dark** (dark mode off
  and no site of its own): it stayed installed and was read in every document
  and frame. The next page made dark puts it back.

- Rust crates of the AdBlock engine: 88 crates -> 88 crates (arrayvec 0.7.8 -> 0.7.9; psl 2.1.264 -> 2.1.268)
- uBlock Origin scriptlets: 5934db2a04 (2026-11-21) -> f8827a4e1e (2026-11-28) (1 changed, 0 new, 0 removed)

### Dark Engine

- **Icons in two layers of an icon font keep their colours**: a shape (a
  hexagon, a shield, a badge in its colour) drawn under a sign (a number, a
  tick) by two characters of an icon font; both were made light as text is,
  and the sign could no longer be told from its shape (a dark tick on a
  yellow badge turned light on yellow). The two layers of one element are
  now shown in their own colours, as a picture is.
- **Lighter on pages left as they are** (the performance audit of 1.1.35):
  the checks 0.5, 1.5 and 4 seconds after a page starts look at its icons and
  at what the window shows only when the page changed since the last check;
  the last check, at 10 seconds, always does, and the light looks for what no
  change reports (rules added by script, shadow roots, animations) run every
  time.
- No site is named in the Dark Engine's notes, code and tests any more (the
  owner's rule): the examples are described, not named.

## 1.1.35

### Interface

- **The logo's outline light runs the same every round** (the owner: it
  worked once, then went wrong from the second round). The page pauses each
  pulse's animations to move them on itself, and a paused CSS animation
  stays on its element after the class that made it is gone: each pulse
  left its finished copies behind, the old outline's fade-out (held at its
  end) hid the next rounds' outline light until their very end, and the
  copies piled up, pulse after pulse. Each pulse's animations are now
  cancelled when it ends: every round identical, none left at rest (160 in
  the logo during a pulse, 0 between two; before, 160 more each round).
- **The light runs along the name under the logo again** (the owner:
  "Kontrol" did not light up). The K's turn cut the K out of the light with
  a second animation of the same mask position, and the later animation
  sets the whole property: the light never ran, it stood at the name's left
  end and then jumped to its middle. One animation now moves both layers
  of the mask: the light runs from left to right and leaves the turning K
  out, one animation fewer.
- **The logo's outline light, cooler at the same cost** (the owner's choice
  "B" of the preview): the same strokes as before, nothing more to draw;
  the two lights speed up from the top and slow down as they meet, the
  white head sparkles and turns pale blue halfway, its soft edge breathes,
  the long trail is a deeper blue, and where the lights meet a ring of
  light opens (it was a small filled flash). The logo still runs 160
  animations during a pulse, none at rest.
- **The light on the number's two lines next to the octagon ends the same
  way each time and leaves no dot** (the owner). The lines' octagon end and
  the light's soft edge reach past the part a step of the light painted
  again: what the octagon's own animation painted there stayed on the
  screen (measured: 4 to 39 pixels of light left after a run, now none in
  12 runs). Each step now paints both lines whole; the light comes out of
  the octagon, runs off the far end, comes back and goes into the octagon
  whole (it stopped half seen at the octagon and went out at once), and the
  last picture of a run is always drawn.
- **The bookmarks bar no longer piles up what it showed before** (issue
  #257). The windows refresh at every site icon that arrives, and each
  refresh cleared the bar and added everything again: `QToolBar.clear()`
  deletes nothing, so the old bookmarks' actions and the holders of the
  bar's fixed pieces stayed in the bar, and the "more" button and the room
  before it were given to no window and back each time (measured: after
  1500 refreshes, 45,000 actions, 3000 holders and 1500 windows never
  shown). The bar's fixed pieces are now made once; the same bookmarks only
  take their new icons; other bookmarks replace the old ones, which are
  deleted. After 1500 refreshes the bar holds exactly what it shows, and a
  refresh of the windows takes about 2.5 ms instead of 15.

### I.K.E. Native Protection Layer (experimental)

- **Fewer font masks at Kontrol and Maximum** (the owner): the Noto families
  of single scripts (Thai, Hindi, Ethiopic…) are read only in their Regular
  and Bold files, while the families pages name in full (DejaVu, Liberation,
  Noto Sans/Serif/Mono, the CJK and emoji fonts) keep every weight. Every
  script is still drawn and I.K.E.'s own interface is unchanged in all 59
  languages and the other scripts, but pages can find 321 font names
  instead of 584, so the fingerprinting protection makes 45 % fewer masks in
  every page and frame. Measured on Arch: a page with 30 frames loads 28 %
  faster with 27 % less processor time and 64 MB less memory; on 15 real
  sites about 1 % less processor time and 5 MB less memory a site, the load
  time unchanged. A page asking a Light or Medium weight of such a script
  gets Regular or Bold (docs/review/npl-review.md).

### Dark Engine

- **The techniques of light pages, studied one by one** (the owner: the
  Dark Engine must know how pages are built; `tests/dark_engine/techniques.py`,
  108 small pages: 106 right, 1.1.34: 91). A product photo "cut out" with
  `mix-blend-mode: multiply` no longer turns black; a logo made black with
  `filter: brightness(0)` is made light; icons given by `content: url()`, by
  a sprite file (`<use href="icons.svg#...">`) and SVGs with no colour at all
  (black by default) are made light; text drawn by its shadow keeps a
  readable colour; `scrollbar-color`, `border-image` and a box's
  `background: currentColor` are made dark; colours animated by script (Web
  Animations) are mapped; a chart on a white canvas is made dark as a
  screenshot; large light backdrops are dimmed more (their text 3.8:1
  before). Left as they are: a closed shadow root, a part a page inverts
  itself.
- **Icons found on real sites**: a size written as a formula
  (`calc(var(--font-size-medium, 1rem) + 4px)`) is understood, and an icon
  whose colour another rule gives (an encyclopedia's menu and search icons,
  1.4:1 and 1.0:1) is drawn in the colour of the text around it.
- **Colours written as "h, s%, l%"** (a design system's, used as
  `hsla(var(--x), 1)`) are made dark as the "h s% l%" of shadcn/ui were:
  a hosting company's home page stayed white.
- Measured on 20 public sites against 1.1.34: words and icons unreadable 12
  → 5, light left on the screen 10.5 % → 6.1 %, sites with no fault 14 → 18.
  Speedometer 3.1: 14.7 % slower than the page without dark mode (1.1.34:
  10.8 %, Dark Reader about 28 %).

## 1.1.34

### Interface

- **The logo's light is lighter on the computer** (the owner): the light
  that runs round the logo's outline now trails two strokes on each side, a
  shorter brighter one and a long fainter one, without the wide halo, and
  its white head is a bigger, longer dot with a soft edge (the owner's
  choice: a longer trail, a much bigger head, slightly shaded); before, 18 faint strokes and 6 wide halo strokes moved at
  once. The circuits, the
  letters and the name's light are unchanged. The old outline light could
  use up the engine's shared memory: with Docker's 64 MB the new tab page
  stopped answering (found with a bisect on Arch: with the new outline the
  page and the weather tests pass there). The Arch CI container now also
  gets a desktop's 2 GB of shared memory.
- **KDE's coloured icons in the menus, the settings and the panels** (the
  owner): where Breeze draws the same thing in colour (`icons.COLOURED`,
  each checked against breeze-icons: Settings, Extensions, Tools, Printing,
  Profiles, Plasma integration, the globe, the weather, the store and
  others), those places show it, as KDE's own settings and menus do; the
  toolbar, the tabs and the address bar keep the one-colour icons, as KDE's
  toolbars. Only with KDE's Breeze theme and no shipped set chosen.
- **The window's buttons are KDE's own** (the owner: "check how KDE's are
  made"): drawn from Breeze's decoration source (`breezebutton.cpp`). The
  close button (the window's, the vertical tabs', a tab's under the mouse)
  is a red disc plain to see at rest with the cross in the title bar's
  colour, `red.lighter()` under the mouse, `red.darker()` pressed, the
  inactive window's text colour on an inactive window; the cross runs from
  5 to 13 of the button's 18 units with Breeze's 1.01 pen. Minimize,
  maximize and restore are Breeze's own chevrons and diamond, no longer the
  icon theme's pictures; pressed, their circle is the window's colour mixed
  30 % toward the text's, as Breeze's.
- **Toolbar buttons hover as Breeze's flat buttons**: only the Highlight's
  1-px outline under the mouse, the Highlight at 30 % inside it while
  pressed, Breeze's rectangle and 4.5-px radius (the fill under the mouse
  is gone). The translate panel's button is drawn by the desktop's style
  (Breeze's default button); the error page's button follows Breeze's
  default button colours, and it, the address box and the theme dialog's
  colour buttons have Breeze's 5-px corners.
- **A private window says so with its own button** (the owner): the
  "Private" badge of 1.1.33 is gone; in a private window the toolbar's
  "New private window" button is shown on, its icon a light pink on a soft
  pink ground with a pink edge, the toolbar a little purple as before. The
  button keeps it when the toolbar's buttons are moved. Every grey of a
  private window's chrome is now its own purple (the owner: the same steps
  as a dark normal window): the address field and the find bar's field, the
  find bar and the notice bars, the separator lines beside the vertical tabs
  and above the page take the same purple mixed into their own colours, so
  the darker vertical tabs stay darker than the toolbar, as in a normal
  window.
- **The shield's number turns as a counter's wheel** (the owner: as a
  little wheel that spins with the number): each figure that changes, or
  appears, is on a small drum that spins up through the figures before it
  and stops on the new one with a light click, the figures on its sides
  leaning away and darker, in about two fifths of a second; the figures that
  stay the same do not move; with the effects turned off the number
  changes at once, as before. The rails above and below the number are a
  little thicker and start two pixels further from the octagon, and a
  light runs along them, as
  along the logo's circuits, the whole rail to the end of its 45-degree
  cut, there and straight back in one run, then two
  seconds of rest, in the colour of the protection level chosen (yellow,
  green, blue, pink). Only the run itself moves (1.4 s); in the rest
  nothing is drawn again, and it
  stops while the number is not shown, the window is minimized, protection
  is off or the effects are turned off.
- **The main menu's icons in one style** (the owner: some were coloured
  application pictures among the line icons): "File and downloads" has the
  desktop's "Open" icon (in Breeze its old one, several documents, was the
  same picture as "Edit"'s Copy); "Web page", "Audio and video", "Browser
  appearance", "I.K.E. extensions", the site permissions, the passwords, the
  site resources, the keyboard shortcuts, the dark mode for pages, the user
  scripts, the cookie banners, the weather, the Plasma integration and the
  Chrome Web Store ask the desktop for its plain line icons first (the old
  names stay after them for the other desktops). Only the protection
  levels' shields, the containers' colours, I.K.E.'s logo and the red of
  closing and deleting keep their colours.
- **The last rounded parts in KDE's style** (the owner): the page shown when
  a site cannot be opened has KDE's warning sign and a Breeze button and
  field (it had a ringed "!" and a pill button); the Translate panel's
  cards and button, the broom panel's counts, the find bar's "1 of 145" and
  the full-screen notice have corners just softened as KDE's (3 or 5 px)
  instead of pills and large curves.
- **Reader mode's toolbar in KDE's style** (the owner: corners just
  softened as KDE's, not round): a panel with a thin edge and a light
  shadow, flat buttons that take KDE's blue under the mouse and when chosen,
  colour swatches and thin lines between the groups (size, colours, width, type),
  in the light, sepia and dark readings alike.
- **Small icons with a circuit** (the owner): I.K.E.'s icon at 16, 22, 24
  and 32 pixels (tabs, the window, the menus and the desktop's panels) is
  drawn again pixel by pixel: I K E with a small circuit as the logo's, a
  line above and below the letters with their traces and dots; at 32 pixels
  I.K.E with its dots, the letters lit above and darker below as in the logo
  (it was the large logo made smaller, blurred). 48 pixels and up stay the
  logo itself.
- **Octagonal switches** (the owner: to set I.K.E. apart): every switch of
  I.K.E. (Settings, the menus, the lists) is an octagon, as I.K.E.'s shield,
  its knob the track's own end made smaller, so the same room shows all
  round it, along the slanted sides too; their corners just softened; the
  colours as before.
- **Menus put in order** (the owner): "Save as PDF…" and "Page source" have
  the same icon in every menu (the red PDF and the coloured globe); the new
  tab page's "Background photo" a line icon; "Insert a generated password"
  KDE's password wand; "Open “…”" KDE's go-to-address icon. In Italian,
  "Redo" is "Rifai" as in KDE, and "workspace" is "area di lavoro".
- **Symbolic icons at full size on a high-density screen**: a theme's icon
  whose name ends in "-symbolic" (drawn in the text colour) came out at half
  its size at 2x scaling (icons.py asked the theme for a 2x picture and drew
  it as a 1x one into a quarter of the icon); it is now exactly as large as
  the others.
- **Automatic scrolling shows KDE's sign** (the owner): the ring that marks
  where the middle button was pressed now holds KDE's sign for moving up and
  down, two arrows and a dot; the arrow of the way the page scrolls turns
  blue.
- **Calmer shield** (the owner): the ring that opened around the octagon and
  the "+N" that rose from it when something was blocked are gone; the
  octagon's safety animations (Interference, the turn to another level, its
  colours) stay.
- **"Edit page" on the new tab page, made after KDE Plasma's own edit
  mode** (the owner: as when one edits KDE's desktop). A right click on an
  empty part of the page, "Enter Edit Mode": the page zooms out on a card
  with the toolbar as its header ("Add Elements…", "Grid", "Background
  photo", "Reset to default layout", "Exit Edit Mode"), the page around it
  blurred and dimmed, as Plasma does. Every element of the page (the
  greeting, the logo, the name, the search bar, the site tiles, the
  counter, the clock and the weather, the two buttons) can be dragged on a
  grid it snaps to and cannot leave, the place where it lands shown while
  it moves; beside the element under the pointer, as a KDE widget's,
  "Configure…", its own background (with a photo) and "Remove", with round
  handles at its corners to make it larger or smaller. "Add Elements…"
  opens the side panel of the page's elements, as Plasma's widgets: a
  search, each element with the desktop's icon, a green 1 on those shown;
  one dragged onto the page goes back there. Escape, a click outside the
  page or "Exit Edit Mode" closes it; the layout is kept, and a window of
  another size keeps each element where it was (it sits on the grid by its
  nearer side). Nothing changed: the page exactly as before, in the same
  tidy column. KDE Plasma's own words in every language that has them.
- **Each element's options with a right click, as KDE's widgets** (the
  owner: no gear inside the widgets any more): the clock and the weather,
  the counter, the site tiles, the logo and the greeting open their own
  menu, a real menu of I.K.E.'s drawn by Qt as the toolbar's, ending with
  "Remove" and "Enter Edit Mode"; a site's tile and the search box keep the
  page's own menu. The Background photo button has its own menu on a click
  (a photo, I.K.E.'s own or none, its placement, its veil). Every choice in
  these menus is a switch, as in the toolbar's, never a round mark. The
  page's own right-click menu starts with "Enter Edit Mode", "Background
  photo" and "New tab page settings…". Only the page itself can ask for
  these menus or change its layout (the session's key); a web page cannot.
- **The logo's menu**: its light on or off, the whole show or only the
  circuit, and "Calm after a while" (on by default): three pulses with 2
  seconds of rest, then 3 seconds of rest after each pulse (the owner) while
  the page stays in front.
- **The greeting's menu**: on or off, its tone (greetings only, or also
  friendly messages), how often a new message comes (at every new tab,
  every hour, every two hours, once a day), the holidays to remember.
- **The Reader mode button has its own menu**: the text of the article
  only, its theme (automatic, light, sepia, dark), the column's width, the
  font and the size of the text, applied at once; F9 and the page's menu
  still switch Reader mode directly.
- **The site tiles' icons sharp and steady** (the owner: perfect icons
  that do not keep changing, no strange black parts). Each tile shows the
  site's own large icon, the one it gives for a phone's home screen (its
  home page names it, else /apple-touch-icon.png), kept apart from the
  tabs' icons, so a site's badge, its dark variant or a passing icon no
  longer changes the tile; it is asked for once and again after 30 days,
  PNG and ICO only. An icon meant for a dark theme is never taken (the
  black parts came from those). The icon is put in the page itself, so
  the tile is drawn whole at once, with no letter first. Every icon is
  shown whole and as the site made it, never cut, stretched or recoloured,
  with the same small margin in a squarer button with slightly rounded
  corners; a plain white ground around a drawing that stays readable on
  the page's glass is left out (the drawing in its own colours on the
  glass), a dark drawing keeps its own white square; a dark drawing on
  nothing gets a light plate (never dark on dark); a site with only a
  small icon shows it at its own size, never blurred; a site with none,
  its letter on a colour of its own, always the same. The labels under the
  tiles and the buttons are squarer too, as KDE's.
- **The logo on the new tab page comes alive a little more** (the owner's
  choice D, seen in a preview): in the same pulse as the circuit's light,
  which stays as it was, two lights in a lighter blue run along the logo's
  light blue rim from the top in opposite directions, as the octagon in the
  address bar does, and meet at the bottom as the circuit's lights meet in
  the middle; then the current reaches the letters, and I, K and E light up
  one after the other and go out slowly. Light on the computer as before:
  nothing between two pulses, nothing in a tab not shown, nothing without
  the interface's effects or with reduced motion. Lighter than the old
  logo: each step moves only the lights running at that moment, about 17
  steps a second (measured with everything on and the calm rhythm: about
  5% of one core with software drawing; the old logo about 11%).
- **The name under the logo lights up with it** (the owner): in the same
  pulse a pale blue light runs along the whole of "Internet Kontrol
  Experience" from left to right, passing I, K and E as the logo's own
  letters light up, and the K turns round once as the light goes over it;
  then all is as before, the page never moving. Off with the logo's light (its menu), with only
  the circuit, without the interface's effects or with reduced motion.
- **The window buttons' circles centred**: the hover circle is in the middle
  of the button and the symbol's own drawing in the middle of the circle (an
  icon theme draws the minimize chevron low).

### I.K.E. Native Protection Layer (experimental)

- **The first steps of the I.K.E. Native Protection Layer (NPL)** (the
  owner): the engine itself now does part of the protection that the Engine
  Privacy Layer (EPL, I.K.E.'s own page scripts and request check) did by
  hand, and the two work together without doing the same work twice: what is
  the same for everyone belongs to the engine, the noise that differs per
  site stays with the EPL. Experimental; the review and every measurement
  are in docs/review/npl-review.md.
- **Private fonts stay private** (found by the review): 1.1.33 let a page
  find a font of the user's own whose folder or file name began like an
  allowed family (`~/.local/share/fonts/NotoCorp/…`, a patched Nerd Font in
  the home folder): the allowed families now come only from the system's
  font folders. Checked on CreepJS and BrowserLeaks. (A further step, one
  common name for the fallback fonts, made pages much lighter at Kontrol
  and Maximum but broke Thai, Ethiopic and Indian scripts in I.K.E.'s own
  menus and tabs, so it stays out for now: docs/review/npl-review.md.)
- **"Always block" blocks every site** (found by the review): a site that
  had been allowed notifications, the camera, the microphone or the location
  kept that permission after the kind was blocked for every site in
  Settings, restarts included, because the engine answered it on its own.
  Now the old "allowed" is withdrawn and the site is refused as any other.
- **The memory the computer reports is the same everywhere** (Kontrol and
  Maximum): JavaScript said 8 GB, while the hint a site could ask for said
  the computer's own memory (4 on a 4 GB computer); now both say 8.

### Repair this site

- **One protection at a time** (the owner): "Repair this site" no longer
  turns every protection off at once. The probable cause comes first, then
  the protections in the order they usually break pages (the filter lists,
  the cookie-banner refusal, cross-site cookies, the scripts blocked on the
  site, the site's workers, the fingerprinting protection...): only that one
  is off for a moment, every other stays on, and the bar asks whether the
  page works; the first one that makes it work is the one that stays off,
  for that site only. A site is never left without every protection while
  the search runs: only when no single protection helps does the bar ask
  "Go on?" before trying them all off and in groups, as before (a page
  broken by two of them), and "Cancel" puts everything back.

### Privacy

- **Brave's list of tracker stops kept up to date by I.K.E. itself** (the
  owner's decision): the list that lets a link skip the tracker's stop on
  the way to its page (1.1.30) is now fetched by the browser once a day,
  as Dark Reader's lists, so a change of the list needs no new version.
  Https only, from Brave's repository on GitHub only, no cookies, nothing
  about the user; a download too large, not a list of rules, much shorter
  than the copy I.K.E. came with or with more than a fifth of its rules
  outside I.K.E.'s limits is refused and the last good copy stays; the
  copy I.K.E. came with serves the first start and a computer offline. A
  link no rule names is never touched, and a list that cannot be read
  touches no link.

### Dark Engine

- **A picture of a light screen is made dark with the page** (the owner: a
  white screenshot of an app glared in the middle of a page made dark). A
  large picture that is nearly all white or light grey, its text and lines
  grey and only a few coloured marks, gets the page's dark (its colours
  kept); photos, a product on white and small icons are left as they are,
  and JPEG pictures are never touched.
- **Dark scrollbars on pages that are dark already**: a page left as it is
  because it is dark already still gets the dark scheme for what the engine
  itself draws there (its scrollbars and its form controls), so they are no
  longer white and light grey.
- **Rules a page adds inside its own groups are made dark too** (the owner:
  on a site with a dark look the band of moving pictures at the bottom
  stayed white). Some CSS-in-JS libraries make their groups at the start
  (an empty `@media{}` block per kind of rule) and later insert every rule
  into those, so the style sheet's own length never changes and the Dark
  Engine never saw the new rules: a band drawn later stayed white, and text
  coloured with the page's palette kept the palette's background mapping
  (dark text on the dark page). The first groups of each sheet are now
  watched as the sheet itself is.
- **Icons drawn with a CSS mask are readable** (the review of 1.1.34): an
  icon whose shape is a mask (`mask-image: url(icon.svg)`) is painted with its
  background colour, which was made dark as a background: a dark icon stayed
  dark on its button made dark (1.02:1). That colour is now made light as
  text is, also for `::before`, inline styles, two masks, `:hover`,
  `:focus-visible` and `:disabled` (11.3:1, 14:1, 7.9:1, 6.8:1). Only what is
  plainly an icon (a mask of pictures, at most 64 px, no text); a large panel
  cut by a mask stays dark, and an avatar's initials on a masked shape keep
  their dark ground.
- **Light photos saved as PNG are no longer shown as negatives**: a silver
  product on white or a snowy landscape passed for a screenshot. A photo's
  own pixels have nearly all a colour of their own, a screen's only a few;
  screenshots, also resized ones, are still made dark.
- **Captions over a background photo get the halo** that captions over an
  `<img>` had (2.0:1 to 5.1:1), and **dark charts on a transparent canvas**
  are made light (their labels 1.3:1 to 9.4:1). Both are looked at in 25
  points of the window when the page is still, never by scanning the page.
- **Shadow roots attached late** (on any element, by a page's script after
  it arrived) are made dark: once more at 1.5 s, where the window shows them
  and where the reader presses.
- **A large animated background picture keeps moving** (WebP, AVIF, APNG,
  GIF, told by their first bytes, not by their name); a still GIF backdrop
  is now dimmed. A small light texture is still made dark (kept light and
  moving, the words drawn on it were unreadable).
- **Faster with background pictures**: the engine reads a picture from the
  browser's cache and decodes it away from the page's thread; it no longer
  holds up the page's load event (a page with 21 light backgrounds: +13 ms
  instead of +53 ms, Dark Reader +48 ms).
- **A page is left as it is only by Dark Reader's lists** (the owner's
  decision): the 1,315 sites dark already and the hints of the lists, Dark
  Reader's lock and a page's colour scheme `dark`. Any other page is made
  dark, also a site's own dark theme with white parts left in it;
  a site dark by itself is shown in its own colours by turning the Dark
  Engine off for it. Guessing (a dark `data-theme`, 25 points of the window
  looked at) cost two more passes over the page (23 ms on 1,300 elements).
  Speedometer 3.1: the Dark Engine 4 to 11 % slower than the page without
  dark mode, Dark Reader 28 to 29 %.

## 1.1.33

### Protection

- Kontrol and Maximum treat the sites' own workers differently again (the
  owner's decision of 2026-11-28). The "worker guard" studied twice before
  (docs/review/worker-guard-study.md) is not adopted: it would need a
  privileged DevTools channel that cannot be narrowed. Workers that get
  I.K.E.'s protection (made from a page's text, dedicated workers from a
  site's file through their protected copy, and the workers they start) stay
  protected at both levels. For the workers that cannot be protected (a
  site's own service workers and shared workers, and a dedicated worker whose
  protected copy the site's policy refuses):
  - Kontrol lets them run, as in 1.1.32. The shield now says plainly that
    they can show the computer's real details, and the user can block them on
    the site and allow them again. The octagon never plays its green on a
    site where they ran in this session (service and shared workers live on
    across its pages), nor on a page a service worker serves.
  - Maximum refuses them again, as 1.1.31 did, with 1.1.32's code (nested
    workers, queues and transfers, Trusted Types, frames). No exception lets
    them in at Maximum: neither a "workers allowed" choice made at Kontrol (it
    stays stored and counts at Kontrol only) nor the site's fingerprinting
    switch (1.1.31 let the latter in). Where a site waits on them, the octagon
    turns orange and the shield explains why and offers "Use Kontrol on this
    site", the user's own choice (the site's level in the shield undoes it).
    "Repair this site" never lets them in at Maximum, and the level is never
    lowered by itself. A service worker registered earlier at a lower level
    still serves the page it was started for (Qt WebEngine cannot stop it at
    once): it is unregistered, its script refused, and the octagon gives no
    green on such a page.

  (`ike/shields.py`, `ike/resources/fingerprint.js`, `ike/incompat.py`,
  `ike/repair.py`, `ike/shieldpanel.py`, `ike/window.py`;
  tests/test_site_workers.py.)
- Two read-backs that gave the real values now get the site's noise, at every
  level (found by the experiments of the fingerprinting study): a
  `VideoEncoder` encoding a frame made from a canvas (the frame, or an
  `ImageBitmap` of the canvas, is now made from the canvas's exported, noisy
  copy, in pages and workers), and the samples an `AudioWorkletNode` reads,
  its inputs and its own parameters (they now pass through a gain of the
  site's tiny factor). tests/test_fp_media_reads.py checks both and fails on
  1.1.32's code. The limits are in docs/SECURITY.md (a canvas's
  `captureStream()`; the audio factor is one number per input; a 720p frame
  made from a canvas costs about 7-10 ms more).

### Dark Engine

- A site's dark logo with a small coloured mark is made light. The engine
  lifts a flat dark drawing (a logo, an icon), but a coloured mark beside dark
  grey letters made such a logo look like a photo of many tones. Now a picture
  that is mostly dark grey ink with hardly anything bright is lifted too, but
  only when the page itself says it is its logo (the owner's rule: recognise
  logos, do not generalise): "logo" in its file name or in its link's or
  holder's name, the link back to the site's home, or the site's name as its
  text. The same picture anywhere else, a dark product or a portrait, stays as
  before. A battery of 26 ways a light site puts dark text on screen found
  three more cases of the same kind, now lifted as well, logos only: a logo
  drawn large for fine screens (pictures over 512 x 512 were taken for
  photos), a logo from another site that allows it (CORS; it is asked once
  more without credentials, as backgrounds are) and a logo given as a
  background whose file is named "logo". Still left: a logo from another site
  that does not allow it (it cannot be read), and text drawn in a canvas
  (charts) (`ike/darkengine.js`, tests/test_dark_engine_experiment.py).

### Interface

- A new print window (the owner's choice from the previews, "variant B").
  Print… shows the sheets exactly as they come out (the engine's own PDF of
  the page drawn by QtPdf, sharp at any zoom and white whatever dark mode
  does), with the choices beside them, drawn as I.K.E.'s panels are: the
  printer or "Save as PDF", all the pages or some ("1-3, 5"), the copies, the
  orientation, the paper, the margins, and the page's background colours and
  pictures. "More printer settings…" opens the system's window for what only
  the printer knows. The preview stays in memory (a private window leaves no
  file), and "Save as PDF" writes the very PDF shown. It needs Arch's
  `python-pyqt6-pdf`, a new dependency of the package (312 KiB, the owner's
  decision), which pacman installs with I.K.E.'s package. A copy updated by
  I.K.E.'s own update channel before the package is installed again keeps
  Qt's own preview until then.
- The new tab page's widgets look like the toolbar's menus (the owner's
  choices from the previews): the weather's and the counter's panels take
  their sizes, switches, rows, highlight and colours from the code that draws
  I.K.E.'s Qt menus, with the switch before its text; the gear that opens them
  sits inside its widget, top left. The site buttons, Settings and Background
  photo are a frosted glass in the page's colour, and a site's icon lies on a
  light plate (a dark one under an icon drawn light on nothing, so a white
  logo stays visible).
- The octagon stays still. It moved at every block as its number grew; now
  the number stands before the octagon, a little smaller (half the octagon's
  height, it was 0.6), in three cells of the same width (from 1000 on "1k",
  "2k"... "99k"; the full number stays in the shield's panel). The shield's
  button keeps one width, so neither the octagon nor the icons Qt shows before
  it in the address bar (the zoom's sign, a site's question) move any more.
  Two rails frame the number (the owner's choice "A" of the preview): the
  octagon's rim goes on above and below it, 2 px away from its slanted edges,
  as far as the number's first figure, the ends cut at 45 degrees as the
  logo's letters and the rim's blue lighter towards them, drawn as one path
  made once for each width of the number. The "+N" rises before the number;
  the pulse ring and I.K.E. Interference follow the octagon where it is
  (`ike/shieldpanel.py` ShieldButton, `ike/polish.py` ShieldCount).
- No clear button in the address bar: a click on the bar selects its whole
  text, so typing replaces it; a long address stops 8 px before the number's
  rails instead of running into them (`ike/urlbar.py`).
- Translate is a fixed button beside the address bar, with its own panel. It
  sits right after the bookmark button, can be neither moved nor hidden
  (except where I.K.E.'s translation is switched off), and is greyed on pages
  that cannot be translated; the bar, the bookmark button and Translate are
  centred as one block. Its panel, in the style of the other buttons' panels,
  shows the page's own language, the languages to translate from and into,
  "Translate the page into ...", "Show the original page" on a translation,
  the service for pages (Google Translate, the default; Yandex Translate; or
  an address of one's own, the former Settings entry "Translation service",
  kept as it was), the selected text sent to DeepL, Google or Lingva in a new
  tab (at most 3000 characters), the sites always translated (never in a
  private window, and not again in a tab where its original was asked for),
  and a line on what leaves I.K.E. and when. Checked on 2026-11-28: Google's
  and Yandex's page addresses translate a whole page; Microsoft's page
  translator no longer answers, so it is not offered (`ike/translate.py`,
  `ike/translatepanel.py`; three new settings: translate_service,
  translate_target, translate_sites; texts in the 59 language packs).
- No panel cuts a text any more. The broom's panel cut its switches' texts:
  it now grows with its longest line (a switch, its title and the site's
  name), up to twice its width, where a very long site name is shortened in
  its middle and shown whole in its tooltip. A test opens every toolbar panel
  and the shield's in every shipped language, with the desktop's font and a
  bigger one, and finds no cut text.
- The vertical tabs keep the width the user gave them (the owner's rule: once
  set, the user's width is followed in every case, and only a new choice of
  the user replaces it). Only a drag of the panel's edge stores a width now. A
  start with the tabs hidden wrote the panel's smallest width (120) over the
  user's, so after a restart the panel came back narrow, and the hidden panel
  slid in at least 160 wide whatever the user's width (`ike/features.py`).
- The bookmarks bar is a few pixels lower: each bookmark's button is 4 px
  lower than the style makes it (34 → 30 px with Breeze), its icon and text
  unchanged (`ike/window.py` BookmarksBar).
- A private window is all in its purple: the bookmarks bar and the tabs (the
  horizontal row or the vertical panel) get the navigation bar's purple, also
  with an interface theme (`polish.PrivateTint`). The "Private" badge is drawn
  as Breeze marks a chosen item (the owner's choice "A" of the preview): a
  light purple fill, a clear purple edge, the icon in purple, the text deep
  purple on light themes and pale on dark ones.
- Window buttons in Breeze's style, without the system's title bar: minimize
  and maximize under the mouse show a full circle in the text's colour (white
  on a dark theme) with the symbol in the window's colour, as Breeze's window
  buttons do. The circle is exactly as large as the close button's red disc
  and placed as it is, and the buttons are the same square.

## 1.1.32

- Sign-in pages no longer wait for ever for passkeys. Arch's Qt WebEngine
  never answers a page that asks whether passkeys can be used
  (`PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable()`,
  `isConditionalMediationAvailable()`; no build answers
  `getClientCapabilities()`). From Compatibility up I.K.E. answers as
  Chromium 140 answers on Linux (measured): no passkey built into the
  computer, the browser's list of passkeys available, and the same
  capabilities in the same order, except a silent passkey upgrade after a
  password sign-in (`conditionalCreate`), which Qt WebEngine cannot do. On
  Google's sites, where I.K.E. presents itself as Firefox, it answers as
  Firefox 161 on Linux. The answers come a moment later, as the engine's
  would; at Compatibility the three functions are the engine's own behind a
  proxy and nothing else of the page changes. A site's silent passkey request
  waits without a word, and a security key still reaches I.K.E.'s own window.
  Off, and PayPal's and Stripe's pages and frames, still meet the engine as it
  is (`ike/resources/fingerprint.js`, tests/test_passkeys.py).
- WhatsApp and Telegram work at Kontrol. The web compatibility campaign of
  2026-11-28 (docs/review/web-compat-2026-11.md: I.K.E. built with makepkg and
  installed in Arch, 44 sites at the four levels against the plain engine)
  found the cause by lifting one rule at a time: since 1.1.25 Kontrol and
  Maximum refused the sites' own service workers, shared workers and workers
  from their files, and unregistered older service workers; and where a
  site's policy refuses blob: workers (WhatsApp, Telegram, Google's apps,
  GitHub) the protected copy of a dedicated worker was refused after the
  Worker object was made, so the site had no worker at all. Now Kontrol lets
  the site's own workers run (only the site's files can be in them) and keeps
  older service workers. A dedicated worker whose protected copy the policy
  refuses gets the site's own file inside the same Worker object (messages
  posted meanwhile are copied at once, as the engine does, and delivered; the
  refusal is not shown to the page), and the document's later workers start
  from the file at once (only for a policy the page enforces). Every worker a
  page's script makes from its own text keeps the protection, and a frame of
  another site gets no free worker. What these workers can read is in
  docs/SECURITY.md; the shield counts them ("Site's own workers allowed").
- "Repair this site" becomes a diagnosis and repair centre, and the shield's
  octagon says what it found. The rule: protect as much as possible,
  interfere as little as possible, act only on a protection that really
  breaks a site. A finding needs a protection that really acted on the page
  (as I.K.E.'s request check saw it, which a page cannot write into), an
  error coherent with it, a real sign that something important does not work
  (a worker the page waits on refused, a page that stays empty, a player in
  error, checked by a probe in I.K.E.'s own world a few seconds after the
  load), and a repair narrower than "everything off" where one exists. What
  the page itself reports, through a channel with a key it cannot read, only
  adds to that; ordinary blocks (ads, trackers, cookies, a service worker
  alone, the site's own errors) never raise anything. Nothing is turned off by
  itself, the level never changes by itself, nothing is sent anywhere, no
  other site is touched. Over the octagon's rim two pulses run in opposite
  directions: yellow (#FACC15, slow) when a protection may stop a feature of a
  site that stays usable; orange (#FF9100) when it may stop something
  essential; red (#FF254F) only while one of I.K.E.'s own safety warnings is
  in effect (a lookalike site, a page on the malware and phishing lists, a
  missing secure connection, an attack on the home network, a certificate the
  engine refused), never with "Repair this site"; and a short green (#00E676,
  once) when a main page loaded well over a secure connection with nothing to
  say, protection on and no exception on the site ("I.K.E. found nothing
  wrong while loading this page. This does not prove the site is safe."). Red
  comes first, then orange, yellow, green. The words are in the shield's
  tooltip, for screen readers and in the shield panel, with the probable
  cause and what the repair changes; there "Repair this site" turns off the
  probable cause first, for that site only, and "This site works fine" ends
  the finding. Yellow and orange stay until the site works again (a repair
  kept and the page verified by the probe, or the user's word). Per tab and
  per site; a private window keeps its own evidence. Nothing runs without a
  finding; with one, about 24 pictures a second of the octagon alone, none
  while the window is hidden; with the interface's effects off, a still rim
  (and no green). The bar above the page for refused workers is gone,
  absorbed into the shield. "Repair this site" also knows dark mode and
  WebRTC's local addresses as protections of their own. An independent review
  tried to break all of it in the real browser; what it found is fixed and
  tested (tests/test_diagnosis_review.py): a frame's console message could
  turn the octagon red; the green could play on a page of the lists opened
  anyway or with a parent domain's exception; an empty-looking page of web
  components or a sign-in form, or a missing video, could turn it orange
  after an ordinary tracker block (now the probe reads them, and those two
  causes are yellow); a kept repair did not end the finding by itself; a
  service worker could come back on a site's second page where its workers
  are blocked; and the worker queue answered three odd calls differently from
  the engine (`ike/incompat.py`, `ike/interference.py`, `ike/securebar.py`,
  `ike/shieldpanel.py`, `ike/window.py`, `ike/repair.py`;
  tests/test_interference.py, tests/test_site_workers.py; new texts in every
  language pack).
- The sites' own workers run at Maximum too, except where it is not safe (the
  owner's decision of 2026-11-28: "i siti devono funzionare, almeno quelli
  fidati"; changed again in 1.1.33). Maximum treats a site's own service
  workers, shared workers and workers from its files as Kontrol does. They
  stay out on a page of one of I.K.E.'s safety warnings (a page on the
  malware and phishing lists opened anyway, a site opened without its secure
  connection or allowed into the home network, a lookalike of a famous site)
  and on a site where the user blocked them. The shield panel says "This site
  uses background programs: it works better, but protects you a little less."
  with "Block them on this site" (remembered for the site; "Allow them again"
  takes it back), at Kontrol too. "Repair this site" offers only the user's
  own block, and "Undo the repair" brings the block back. Where they stay out,
  a page cannot join a shared worker started before in a tab still open, nor
  take back an unregistered service worker. Nothing the site stored is
  deleted (`ike/shields.py` `worker_danger`, `ike/resources/fingerprint.js`,
  `ike/repair.py`, `ike/shieldpanel.py`, `ike/securebar.py`;
  tests/test_site_workers.py, tests/test_fingerprint_125.py,
  tests/test_fingerprint_125_workers.py, tests/test_trusted_types_workers.py).
- The protected workers behave as the engine's own: a page of the
  compatibility suite (tests/compat/webtech/conformance.html) compares I.K.E.
  at Kontrol and Maximum with the plain engine (Chromium 140) on 22 points
  (message order, transferred buffers, ports, OffscreenCanvas, copies made
  when posting, clone and transfer errors, terminate(), late listeners,
  errors, nested, module and concurrent workers): all the same, except for
  isTrusted of an event I.K.E. passes on, written down in docs/SECURITY.md
  (tests/test_worker_conformance.py).
- Lower navigation and bookmarks bars (the owner's choice "A" from a
  preview): only the empty room above and below the buttons goes (2 px left
  instead of 5); with Breeze the address bar's row is 40 px (was 46) and the
  bookmarks bar 34 px (was 40). Buttons, icons and the address field keep
  their size (`ike/polish.py` `SlimBarStyle`).
- A reusable web compatibility suite (tests/compat/, outside the automatic
  tests, GitHub Actions and AUTOMAT): real sites at every level with their own
  checks, and a local page of web technologies (workers, WebAssembly, WebGL,
  codecs, DASH/HLS/Widevine, WebRTC, storage, upload and download).
- Cloudflare's Turnstile checks pass again at Balanced, Kontrol and Maximum.
  Found by switching I.K.E.'s protections off one at a time in the real
  engine: the cause was the workers. Cloudflare's challenge frame allows only
  its own Trusted Types policies by name; I.K.E. starts a page's worker from an
  address with its protection in it, made trusted by a policy of its own,
  which that frame refuses, and Turnstile's workers never started. Now, where
  the site refuses I.K.E.'s policy and has a default policy of its own, the
  worker starts as the page asked (the page itself stays protected);
  everywhere else workers keep the protection. Checked on Cloudflare's
  Turnstile demo at every level (`ike/resources/fingerprint.js`,
  tests/test_trusted_types_workers.py).
- A page's script cannot take the protection out of its workers (found by two
  independent reviews of the change above): I.K.E.'s policy is made as a
  document from the network starts, before any script of the page, so only
  the policy the site's server sent can refuse it, not a `<meta>` a script
  adds later; empty frames, srcdoc and blob: documents never start a worker
  without the protection; a page that used up the stack, or gave a `data:`
  worker an address with a character beyond Latin-1, now gets an error or a
  protected worker; and the page no longer sees the protection's own
  refusals, while its own Trusted Types errors and events still reach it.
- Older ways to a worker without the protection are closed (found by the
  independent reviews): an address the engine takes but I.K.E. did not
  recognise (`' blob:…'`, `'BLOB:…'`, `' data:…'`), in a page or a worker; a
  blob address made in another frame or a worker whose text the page cannot
  read; a `filesystem:` address holding the page's own text; and, the most
  serious, a page that requires Trusted Types itself with a default policy of
  its own, which received the protection's address as a bare string and so
  could read the protection with the site's seed in it, or start its own text
  in its place. The protection's address is now always made trusted by
  I.K.E.'s own policy (in workers too), the page's default policy never sees
  it, and where that cannot be done the worker is refused, never started
  without the protection (tests/test_worker_addresses.py,
  tests/test_trusted_types_workers.py).
- The noise's seed is no longer handed to such a page: the protection's
  policy was named 'p' + the site's seed, and a site that refuses it reads the
  name in the refusal (and in the report its server receives). The name is now
  random, another in every document.

## 1.1.31

- Pages that steal passwords are stopped: the Phishing URL Blocklist (curben's
  malware-filter, from OpenPhish, IPThreat and PhishTank, updated twice a day,
  CC BY-SA 4.0) is on by default next to the malware list, and every profile
  gets it once (whoever turns it off keeps it off). A page it stops can still
  be opened with "Open anyway" (`ike/config.py`, tests/test_security.py).
- The password vault locks itself (`ike/vaultlock.py`): after 15 minutes in
  which I.K.E. was not used (the Passwords window offers Never, 5, 15, 30 and
  60 minutes), and when the desktop locks the screen, the screen saver starts
  or the computer goes to sleep (a switch, on). Its next use asks for the
  master password and the Passwords window closes. Nothing runs while the
  vault is locked, and a message on the bus can only lock it
  (tests/test_vault_lock.py).
- Spell checking while typing (`ike/spelling.py`, Settings → Language and
  translation → Spelling, on): misspelled words in the page's text fields are
  underlined and the right-click menu offers corrections, in the language of
  the system and of the interface (English when there is no dictionary for
  it). Hunspell's dictionaries on this computer: nothing typed is sent
  anywhere. Each `hunspell-*` package brings them (`hunspell-it`,
  `hunspell-en_us`: new optional dependencies); Settings say which are in use,
  or which package to install (tests/test_spelling.py).
- The history kept for a chosen time (Settings → Privacy → Browsing data,
  "Keep the history"): Always (the default), 1, 3 or 6 months, 1 or 2 years.
  Older pages and downloads are deleted by themselves at the start, every hour
  and when the choice is applied; bookmarks, passwords, cookies and settings
  stay (tests/test_history_keep.py).
- Print preview: Print… (Ctrl+P, the menus, the page's menu) first shows the
  pages as they will be printed, then the system's print window
  (tests/test_print_preview.py).
- No white frame between two pages: the page's backdrop colour is given again
  when the new page starts and when its address changes, so the renderer of
  another site gets it from its first frame (`ike/webview.py`).
- Dark Engine: a background of a gradient and a colour is darkened. Chromium
  reads a layer without a picture as `initial`; written back so, the whole
  dark declaration was invalid and the page's light one stayed. Such a layer
  is now written as `none` (tests/test_dark_engine_hard.py).
- The new tab page is customised from the new tab page: a small gear beside
  the clock and the weather and one beside the counter open a small panel with
  the switches of the rest of I.K.E. (clock, weather, its city and units; the
  counter, this month or since installation; the site tiles: bookmarks, most
  visited or none, hidden tiles shown again). Only the page itself can do it
  (the session's key), a web page cannot (`ike/newtab.py`,
  tests/test_newtab_panels.py).
- The names of the favourite sites are readable (they were grey): in the text
  colour, a little heavier, in the light and the dark theme.
- A clearer glass on the new tab page: over a photo, each group of text sits
  on a glass that shows the photo, with a thin edge, and the letters have a
  soft halo in the page's colour. The glass is tinted only as much as the
  photo under it asks (from 8 %, was 18 %): every text still reads at 4.5:1 on
  the worst part of the photo, the large figures at 3:1, the sites' small
  names at 7:1 (tests/test_newtab_readability.py).
- The clock and the weather are smaller: the clock 32 px (was 42), the
  weather's symbol about 1.15 cm (was 2 cm); in a narrow window its details
  fit too.
- The logo lights up on the new tab page: a light runs from both ends of the
  logo's circuit to the middle, where the two lights meet in a small flash,
  lighting each branch and pad as it passes; about 3 seconds of light, then 2
  of rest. Only with the interface's effects on (not with reduced motion or
  the battery saver), nothing in a hidden tab; about 3 % of one core more
  while shown (tests/test_newtab_logo.py).
- Pages change softly: the old page's picture stays over the tab until the
  new page has drawn its first content, then fades away in a fifth of a
  second; turning dark mode on or off fades the same way. The new page loads
  as fast as before under the picture (`ike/pagefade.py`,
  tests/test_graphics_131.py).
- The page mode's sun turns into the moon and back, and the shield's octagon
  turns half a turn, as a coin, to show a new protection level (with the
  interface's effects only).
- I.K.E. Kontrol (`ike:kontrol`, also from the counter's panel on the new tab
  page): what I.K.E. blocked, counted on this computer only: this month, the
  month before and since installation, and this session's counts by kind and
  the sites that tried most, drawn as traces of the logo's circuit. The sites
  of private windows are never listed, they only add to the totals; a web page
  can neither open nor read the page (`ike/resources/kontrol.html`,
  tests/test_kontrol.py).
- About I.K.E. names Dark Reader's lists, with the date of the lists in use,
  and no longer a Dark Reader version: since 1.1.30 only its lists are part
  of I.K.E.

## 1.1.30

1.1.29 was never published on its own: everything prepared for it is in this
release.

Protection and privacy:

- Strict is now called Kontrol (the owner's choice, the K of I.K.E.): the
  shield's fourth level keeps its protections and its place, and every saved
  setting keeps its level (inside, the level is still "strict"). The shield
  shows a K drawn like the logo's, in its light blue (#65C2EF), instead of
  the S; every language calls the level Kontrol.
- Cover Your Tracks says "randomized fingerprint". Its code counts five values
  that differ between two sites (audio, canvas and WebGL pictures, plugins,
  cores) and needs four. The canvas and WebGL pictures varied at every export
  (1.1.27), so it counted them as one value. Now every export is the site's
  own picture (another on every site and in every session), the plugins
  differ at every level (Kontrol and Maximum: Chrome's five PDF viewers in an
  order of the site's own) and the cores are 4 or 8 per site where the
  computer has 8: four or five of five at Balanced, Kontrol and Maximum
  (tests/test_cover_your_tracks.py). The common graphics card name tried while
  preparing this release is gone again: Cover Your Tracks counted its Linux
  name as 1 browser in 58,876, against 1 in 183 for "None".
- Skip the tracker's stop (the owner's decision of 2026-11-27): a link that
  only passes through a tracker, with the real address written inside it
  (newsletters such as Mailchimp, ActiveCampaign, Amazon SES or Postmark;
  shops' affiliate links; some ad networks), opens that address at once: the
  tracker never sees the click. Google's AMP copies of articles open on the
  publisher's own site. The rules are Brave's public debounce list (MPL-2.0),
  shipped unchanged as `ike/resources/brave-debounce.json` and followed by the
  daily maintenance (`components.json`, entry `brave-debounce`; the manifest
  now also follows an upstream with no releases by the newest commit of a
  branch). From Balanced up, with "Remove tracking parameters from links" on
  (the default); "Repair this site" turns it off for a site. I.K.E.'s own
  limits on any rule (`ike/debounce.py`): only http or https, never this
  computer or the home network, never an address with a user name, never the
  same site, never a sign-in or payment service, never the stops that check
  the destination for the user's safety (Facebook's and Instagram's link
  shim, Steam's link filter, Google's and YouTube's own redirect pages), at
  most three stops in a row. The new address goes through every protection
  again, as the engine reads it. A rule may only name trackers: a pattern for
  every site or a whole public suffix, a template leading elsewhere than
  YouTube, or a slow regular expression is left out, and a new list with such
  a rule fails the tests, so it never reaches main by itself
  (tests/test_debounce.py). AMP pages on a publisher's own site are left as
  they are.
- Sites see a more ordinary Chromium (the Engine Privacy Layer study,
  docs/review/engine-privacy-study.md). At Balanced and above `window.chrome`
  is the one Chromium 140 has (`loadTimes`, `csi`, `app`), `permissions.query`
  answers as Chromium where Qt WebEngine said "denied" for everything it has
  no prompt for, and the network a page reads (rtt, downlink) and the network
  hints are the common values Kontrol already showed (Qt said rtt 0).
- No advertising measurement: Attribution Reporting and Topics are off in the
  engine (`ConversionMeasurement`, `BrowsingTopics`; their APIs taken from
  pages). Qt WebEngine kept an advertiser's attribution source in the profile
  and sent the Topics header.
- One language everywhere: the engine is given the first language sites are
  told at every level (it was at Maximum only), so shared and service workers,
  dates and numbers say what the page says. The language header is written
  with weights (`de-DE,de;q=0.9,en-US;q=0.8`; Qt sent the list without them),
  and at Kontrol and Maximum it keeps the engine's own place among the
  headers.
- The Octagon: "Common English language": sites are told American English at
  every level; I.K.E.'s own menus keep the user's language.
- HTTP/3 (Qt WebEngine leaves it off): faster on weak or changing networks,
  never through a proxy; a `--disable-quic` of the user's keeps it off. Each
  site's connections, HTTP/3 sessions and what the engine remembers of servers
  are kept apart (`PartitionConnectionsByNetworkIsolationKey`), so one site's
  traffic cannot mark another's. Measured on real sites: no difference in CPU
  or load time beyond the runs' own spread.
- Measured, not changed (the study's security part): Qt WebEngine has no
  certificate revocation list (a revoked certificate opens), and Chromium 140
  no longer applies its built-in HSTS preload list; I.K.E.'s own
  automatic HTTPS (on by default) still sends every `http://` page to HTTPS.

Dark mode:

- Dark Reader leaves I.K.E. (the owner's decision, after trying the I.K.E.
  Dark Engine in 1.1.28): the Dark Engine is the dark mode for pages,
  Chromium's own the other choice (Settings → Web pages → Dark mode method). A
  profile that had Dark Reader gets the engine by itself; Dark Reader's colours
  and per-site themes leave the profile (`dark_theme`, `dark_site_themes`),
  and its engine, panel and theme modules go with their tests. The toolbar's
  Dark mode button always opens the "I.K.E. Dark Engine" panel (greyed, with a
  note, under Chromium's own dark mode). Dark Reader's lists stay (MIT,
  `darkfixes.py`, `darklists.py`), fetched by the browser once a day.
- AUTOMAT follows Dark Reader's lists only: the engine, its builder and its
  re-anchoring are gone (`tools/build-darkreader-lists.py` rebuilds the
  shipped lists byte for byte with `ike/darklists.py`'s own functions); the
  lists are checked every day and fetched by the browser itself.
- No white while a page arrives: a page that is plainly light is darkened as
  soon as its body and its style sheets are there, and what arrives later is
  handled as it comes; a page that may be dark already is judged at
  DOMContentLoaded as before (tests/test_dark_engine_detect.py).
- No white flash in frames: a page in a frame is covered dark until the engine
  has mapped it, then a frame meant to be transparent is transparent again
  (Speedometer 3.1: frames with more than a quarter of light pixels 211 → 12).
- More colours are darkened (tests/test_dark_engine_hard.py): colours kept
  only as the initial value of a registered custom property (`@property`); a
  variable's fallback colour (`var(--theme-bg, #fff)`), in style sheets and
  style attributes; rules a page inserts by script (`insertRule`, CSS-in-JS),
  now looked at again 0.3, 1.5, 5 and 15 s after the page last changed, and a
  style element rewritten in place at once; a gradient next to a variable in
  one background value.
- Text over a photo stays readable: text laid over a large picture, which is
  kept as it is while the text is made light, now gets a dark halo.
- A page with many pictures can no longer keep the engine busy: making room in
  its picture memory, the engine let small icons go, the page asked for them
  again, and so on without end (the page stopped answering). A picture left as
  it is now keeps that verdict, only pictures that hold data are let go for
  their size, and a sheet, rule or element is written again for a returning
  picture at most 40 times in 10 s.
- The live check (`tests/dark_engine/live-diag.py`) can click a site's
  cookie question first (`--click "Accept"`), takes a page that never stops
  loading as it is after 20 s, runs inside a running I.K.E. on the page as it
  is seen, lists light text on a light layer with the site's own rules, and
  writes `diagnose.txt`: the large light areas left and where their colour
  comes from.

Interface:

- Menus and Settings reorganised (the owner's request; no function added or
  removed, every shortcut unchanged: tests/test_menus_reorg.py compares
  everything reachable with 1.1.30's inventory).
  - The menu bar: File (open, save, print, downloads, backups, quit), Edit,
    Tabs (new tabs and windows, containers, profiles, workspaces, close), Page
    (zoom, reader, dark mode, translation, sound, source and developer
    tools), View (only the window's bars), History, Bookmarks, Privacy
    (levels, repairs, passwords, clearing data), Extensions, Tools (command
    bar, resources, watched pages, search engines, Settings), Help (now with
    About I.K.E.).
  - The ☰ menu: no "More" any longer. New tab, window and private window,
    then the owner's categories (Tabs and windows, Web page, Edit, File and
    downloads, Audio and video, Bookmarks and history, Privacy and security,
    Browser appearance, I.K.E. extensions, Performance and tools, Backup and
    restore), Settings, Help, About, Quit; never more than two levels.
  - Both are described in one place, `ike/menus.py`, and share the same
    QActions.
  - The extensions under five headings (Privacy and security, Browsing and
    appearance, Audio and video, Productivity, System and resources), the same
    in the menus and in Settings → I.K.E. extensions.
  - Settings: the crowded pages split (Web pages: zoom, dark mode, the Dark
    Engine, sound and DRM videos; Ads and trackers: the blocker and its lists;
    Site permissions; the translation service under Language and
    translation), and the 14 pages in four areas (Basics, Appearance and
    browsing, Privacy and security, System and extensions). Icons 28 px (were
    22). Every link and the page names of earlier versions open the right
    page; the search also finds an area by its name.
- The Settings' search no longer misses options (it could take an option for
  one already seen: Python's id() of a short-lived Qt wrapper reused).
- The shield's numbers in the logo's letters: the number beside the octagon,
  the rising "+N" and the new tab page's figures are written in Orbitron, the
  typeface of the logo, in the colour of the logo's K (always readable at
  3:1). The font file is shipped unchanged (SIL OFL 1.1,
  `ike/resources/fonts/orbitron.ttf`) and never installed in the system's font
  list, so no page can find it (`ike/cyberfont.py`); languages it has no
  letters for keep their own font.
- Where a link goes, again: the address of the link under the mouse in a small
  box at the page's bottom corner (the other corner when the mouse is there).
  1.0 had put it in the status bar, which made the whole page shake, and 1.0.1
  removed it; the box lies over the page and moves nothing.
- The broom has its own panel: what the site keeps (its cookies, the data it
  stored, its cache, the cookies of the other sites its page loaded that the
  user never opened, the permissions given to it), each with a switch and its
  count; "Clear" deletes what is on (everything but the permissions at first),
  loads the page again and says what went. A switch cleans the site by itself
  when its last tab is closed.
- The new tab page thinks: 205 new lines (80 thoughts of I.K.E.'s own, 20 tips
  with real shortcuts, 60 more fun facts, 45 more kind words, in every
  language); I.K.E.'s thoughts are written letter by letter (about 2.5
  seconds; not with reduced motion).
- A download flies to the Downloads button: the file's icon goes in an arc
  from the pointer to the button (0.45 s).
- Touchpad: the swipe shows itself: a round arrow comes in from the page's
  edge while the fingers swipe back or forward, and fills with the theme's
  blue when letting go will act.
- Short messages in Plasma's style (zoom, notes): the window's colour with a
  thin line, a soft shadow and slightly rounded corners, rising a few pixels as
  they fade in.
- A lighter toolbar: the octagon and its letter a little smaller; the
  navigation and bookmarks bars a little lower (35 and 30 px instead of 39 and
  34; buttons, icons and the address field keep their size); the bookmarks
  bar's "more" button shows KDE's own double arrow.
- The switches' knob keeps its colour on and off; only the track becomes the
  theme's blue.
- Icons and texts aligned in the extensions' cards and the containers' dots in
  the menus.
- Menus as wide as their entries, every time: after a window had been closed,
  a menu could open 20 to 40 px narrower than its entries. PyQt could hand
  I.K.E.'s style a menu entry wrapped as something else; the style now reads
  it as a menu entry every time (`ike/uistyle.py`, tests/test_text_fit.py).
- The note on Chrome extensions no longer names uBlock Origin, Dark Reader and
  Consent-O-Matic: I.K.E. has all three built in.

## 1.1.28

- The I.K.E. Dark Engine (the owner's decision): I.K.E.'s own dark mode for
  pages, a choice beside Dark Reader and Chromium's own (Settings → Web pages
  → Dark mode method; Dark Reader stays the default while the engine is
  tried). It gives Dark Reader's colours at about half its cost (Speedometer
  3.1: -15 % from the page without dark mode, Dark Reader -32 %), uses only
  Dark Reader's lists (MIT, the rules it can use: `darkfixes.engine_css`),
  recognises sites that are dark already also when they do not declare it,
  never hides an element, keeps what the user writes in editors and mails as
  written, prints the page's own colours, and a page cannot stop it. Measured
  against Dark Reader's own test scenarios (122 of 125 alike, the 3 others
  deliberate) and page by page (docs/DARK-ENGINE.md). The hidden switch of the
  experiment (`dark_engine_experiment`) becomes the choice in Settings by
  itself.
- Its own panel under the toolbar's Dark mode button (a moon when the page is
  dark, a sun when it is not): on everywhere and on this site, four styles
  (Graphite, Midnight, Warm, Nordic), background depth, text brightness,
  dimmed pictures, sites dark already left as they are; a slider shows its
  effect at once and every open page takes the look when it is let go, nothing
  loaded again. The same options are in Settings; every language pack has its
  texts.
- Copies handed to a desktop app (an image to the image viewer, a PDF to the
  PDF reader) are asked of the engine one at a time: asked together on a busy
  computer, one could be lost without a word (tests/test_handoff.py).
- Dark Reader's lists update by themselves inside I.K.E., with no new version
  of I.K.E. for each change. The browser fetches Dark Reader's fixes for
  single sites, its list of sites that are dark already and its detector hints
  from Dark Reader's repository (raw.githubusercontent.com) once a day in the
  background, like the filter lists (only with automatic updates on), and
  checks them as the builder does (`ike/darklists.py`, kept identical to the
  builder by a test): only data for Dark Reader, nothing that could be a
  script, not much shorter than the shipped copy, at most 8 MB, https and that
  host only. A refused or failed download changes nothing and is tried again a
  few hours later; the shipped copy is used until then, and again when it is
  newer (tests/test_darklists.py).
- Dark Reader (engine and lists): 4.9.135, lists 26d0621d65 (2026-11-25) -> 4.9.135, lists 2bd262585f (2026-11-25) (lists changed)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.263 -> 2.1.264)

### Also in this release: 1.1.27 (never published on its own)

- A new Breeze octagonal logo, dedicated icons for small sizes (at 16, 22 and
  24 px the letters I K E drawn pixel by pixel, the K blue) and the new
  wordmark on frosted glass over the local 4K WebP Earth background on Home
  and New Tab. About I.K.E. shows the logo beside the text.
- The protection control shows the applied level inside an octagon, with a
  centred count; the level's letter has a colour of its own (C yellow, B
  green, S light blue, M pink, each at 7:1 or more on the octagon's dark
  centre), drawn as straight strokes on the screen's pixel grid so it stays
  sharp at 16 px; off keeps its white X (tests/test_launcher_icons.py). Reload
  comes before Home, the bookmarks overflow uses two Forward arrows, the page
  mode button shows a sun or a moon, and About I.K.E. sits above Quit.
- The toolbar's Screenshot button has a menu: Visible part (Ctrl+Shift+S),
  Whole page and Selected area, the same entries as Page → Screenshot…
  (tests/test_screenshot_menu.py).
- Plasma's task bar no longer flashes black: 1.1.27 had given the windows'
  icon its 512 and 1024 px pictures too, and the desktop gets a window's icon
  whole (5.6 MB instead of 0.4); the windows carry pictures up to 256 px
  again.
- The new logo reaches the menu by itself (every release reaches every user
  with no command): the package installs the launcher's icons under
  /usr/share/icons, which a self-update never touches. A few seconds after each
  start I.K.E. copies the icons of the version in use into the user's own icon
  folder (~/.local/share/icons/hicolor, read first): the same files the
  package installs, only those that differ, nothing when I.K.E. is not
  installed as an application (`ike/desktopicons.py`).
- Google's sites see a current Firefox, with the protections on (the owner's
  decision). Google's sign-in kept refusing I.K.E. now and then ("this browser
  may not be secure"), and AI Studio's API key page did not work: Google takes
  Qt WebEngine's older Chromium for an embedded program or a bot. Until 1.1.26
  only accounts.google.com was given a fixed, old Firefox 140 while the
  engine's client hints still said Chromium, and Google's sensitive services
  were left with no protection at all. Now every request and frame of a page
  of Google's sites (google.com and its services, Google's search in every
  country, gstatic.com, googleapis.com...; YouTube is not one of them), a
  Google sign-in embedded in another site and what it loads present the
  Firefox of the calendar (estimated from the date, nothing fetched; never
  ahead of a real release): in the header, with the engine's client hints sent
  empty, and in JavaScript in every frame (Firefox's navigator texts, no
  `navigator.userAgentData`, no `window.chrome`). Google's sites keep the
  user's protection level (fingerprinting noise, filter lists, address
  clean-up, cookies, GPC): no more "Compatibility" or "off" forced there. At
  Balanced Google's own domains count as one site on Google's pages, its ad
  and analytics domains do not. With the shield off on a site, or with "Make
  sign-in work" off, nothing changes. Microsoft's and Apple's sign-in, PayPal
  and Stripe keep their light protection (`ike/config.py` `google_site`,
  `ike/shields.py` `firefox_request`, `ike/resources/fingerprint.js`
  `firefoxIdentity`, `ike/osinfo.py` `firefox_major`;
  tests/test_google_firefox.py, tests/test_page_traces.py).
- Cover Your Tracks shows a randomized fingerprint again: it draws its canvas
  twice and calls the fingerprint "randomized" when the two pictures differ;
  I.K.E.'s noise was the same for every read of a site, so it showed
  "unique". Now a canvas exported as a picture (`toDataURL`, `toBlob`,
  `convertToBlob`; WebGL too) gets, on top of the site's noise, a little noise
  that changes at every export, only at the edges of the drawing, never in
  flat areas. Averaging many exports gives back the site's noisy picture,
  never the real one; `getImageData` still gives the same pixels at every
  read (tests/test_canvas_exports.py).

## 1.1.26

- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.261 -> 2.1.263)
- Dark Reader (engine and lists): 4.9.135, lists 586f4b900d (2026-11-24) -> 4.9.135, lists 26d0621d65 (2026-11-25) (lists changed)

## 1.1.25

Fingerprinting: what the sites' own checks found (a run of I.K.E. against
public fingerprinting test pages, the owner's decisions of 2026-11-24, then
three rounds of an independent adversarial review; docs/SECURITY.md,
tests/test_fingerprint_125.py, tests/test_fingerprint_125_workers.py):

- At every level the page, its frames, every kind of worker and the request
  headers give the same brand list in the same order, the same Chrome version
  and no kernel version. Service and shared workers get the engine's own
  client hints, never the profile's (they gave "Chromium" only, the engine's
  full version and the real kernel). The profile keeps the engine's own list,
  versions and order, and the platform version is empty everywhere.
- Strict and Maximum: a worker a site starts from a file of its own (classic
  or module, nested, in a frame of another site) gets the same protection as
  the page: it starts from a blob holding the protection, which then runs the
  site's script with its real address. Where a page's security policy forbids
  that, the worker is refused, never started without the protection. No
  service worker and no shared worker from a site's own file (one registered
  before at a lower level is unregistered).
- Strict and Maximum: Chrome's own five PDF plugins with their two types; one
  WebGL identity for everyone (no card name, a fixed list of common
  extensions, a fixed floor of limits never above the real ones, in pages,
  frames, workers and WebGL 2); canvas noise only on opaque pixels at an edge,
  none on a canvas of solid rectangles, and the same for a pixel read alone as
  for the whole picture; text widths whose noise does not depend on a font's
  name; the same fonts found in the page, its frames and every kind of worker;
  no secret handed to a function a page could have replaced; the languages as
  the header says them; one common network speed in JavaScript and in the
  client hints (4g, 50 ms, 10 Mbit/s). Maximum differs from Strict by its
  language only.
- Balanced: inline workers show the page's languages.
- The cost is measured in docs/review/tests-and-performance.md ("1.1.25
  fingerprinting", tests/measure_fp125.py).

Dark Reader:

- Dark Reader keeps updating by itself, cleaned of useless links (the owner's
  decisions of 2026-11-24, `tools/build-darkreader.py`): after every update
  the builder removes every link Dark Reader's code does not need (links in
  comments; donation, social, news, analytics and advertising links). Only
  the links it needs or its MIT licence's notice stay, each listed with its
  reason; none is ever contacted. A link nobody has judged yet, a new network
  call, a missing part of what I.K.E.'s Dark Reader panel uses, or site fixes
  that look like a script stop the update until Claude or a person looks.
- A speed patch that no longer fits no longer holds Dark Reader back: the
  update ships without it (and the patches that depend on it), and the notes
  and the signing notice say which. The proxy change that keeps Google's sites
  working is not optional: without it the update waits.
- A panel for the toolbar's Dark mode button (removed with Dark Reader in
  1.1.30): dark mode for every site and for this site, Dark or Light,
  Brightness, Contrast, Sepia, Grayscale, font, text stroke, colours, scroll
  bars, selection colour and per-site choices; a slider shows on the page at
  once without a reload. Every value is checked before it is kept or reaches a
  page, and nothing a page does can change them (`ike/darkpanel.py`,
  `ike/darktheme.py`, tests/test_dark_panel.py). The scroll bars of dark pages
  follow the page's colours.
- Dark Reader (engine and lists): 4.9.135, lists 16a1eccbfa (2026-11-21) -> 4.9.135, lists 586f4b900d (2026-11-24) (lists changed)

Interface:

- Panels for the toolbar's Zoom and Downloads buttons (`ike/panelkit.py`):
  - Zoom (`ike/zoompanel.py`): the site's name, − 110 % +, a slider from 30 %
    to 400 %, "Remembered for this site" (or "Not remembered in a private
    window"), "Actual size" (Ctrl+0), the default zoom and "Also with Ctrl and
    the mouse wheel".
  - Downloads (`ike/downloadpanel.py`, `ike/downloadlist.py`; Ctrl+J and the
    button open it, the downloads window stays under "Show all downloads"):
    one row per download with its kind's icon, its name and one line of state
    (bytes, speed and time left with a slim bar while it runs; paused; size,
    site and time once done; why it failed, with "Retry"; a download stopped by
    I.K.E.'s checks with the reason and "Download anyway…", which asks the same
    question again with "Cancel" chosen). New: pause and resume, speed and time
    left, retry (through every check of a new download), stopped downloads
    listed, one entry removed. The list survives a restart: the last 50
    entries of normal windows, metadata only, in I.K.E.'s database next to the
    history; a private window shows its own downloads only and never writes
    them; clearing the history clears it.
- One look for every menu, and a new History menu (the menus keep the same
  entries, in the same order). On KDE Plasma, Breeze still draws the menus
  (and Oxygen and Kvantum where they are the style); with any other widget
  style I.K.E. draws them itself as Breeze does (`ike/uistyle.py`). On every
  desktop: every entry has an icon where KDE has one; the titles inside two
  menus are real section names; History has Back, Forward, Home, Reopen
  closed tab and Recently closed tabs at the top, then the last 15 pages
  under Today, Yesterday, This week and Earlier with icon, title and site, and
  at the bottom "Show all history" (Ctrl+H) and the new "Clear recent
  history…" (the last hour, today or everything; only the history: cookies,
  cache, permissions, passwords, bookmarks and private windows are left as
  they are) (tests/test_menus_125.py).
- "Bookmark this page" is fixed right after the address bar, can no longer be
  moved or hidden, and the bar and the button are centred as one block; a
  bookmarked page shows the filled bookmark. The shipped Breeze set was built
  again from breeze-icons 6.32.0 for the new names.
- The "more" buttons of the bookmarks bar and the toolbar show KDE's double
  arrow (`arrow-right-double`), centred.
- The History window shows the sites' stored icons (nothing fetched for
  them), and every day with a calendar icon (tests/test_extras_124.py).
- Weather units you can choose: wind in km/h, mph, m/s or knots, pressure in
  hPa, millibar, inHg or mmHg; "Automatic" (the default) follows the
  temperature as before. The conversions are done on the computer (settings
  `weather_wind_unit`, `weather_pressure_unit`; tests/test_newtab_weather.py,
  tests/test_settings.py).
- A few weather details, kept simple: one discreet row with felt
  temperature, wind (speed and direction), humidity, pressure and chance of
  precipitation, each read aloud with its name. They come with the same single
  request to Open-Meteo (still only the rounded coordinates and the
  temperature unit are sent); if the service refuses the last field, the
  request is made once more without it. Over a photo the row reads at 4.5:1;
  in a small window it gives way.
- The weather's symbol and its text are aligned on the same middle line,
  whatever the font and the zoom (the page measures where the symbol's ink
  really is), checked at 100, 150 and 200 % in every language
  (tests/test_newtab_weather.py).
- 23 more greeting lines for the moments of the day and of the week, in all 59
  languages (the week of the page's language). Nothing about a religion; a
  holiday the user chose still wins all day, and "Greetings only" still shows
  no line (tests/test_greeting.py).

## 1.1.24

Privacy package (A2b; every item agreed by the owner):

- Bounce tracking is cleaned up (on by default; Settings → Protection): a site
  the user only passes through, because a link sends there and it redirects on
  at once without a click, loses its cookies and stored data half a minute
  later. Never for sites used in the last 45 days (a click, a key, an address
  typed; sites already in the history count as used), open in a tab,
  bookmarked, allowed in the shield, or for sign-in and payment services
  (`ike/bounce.py`, tests/test_privacy_124.py).
- Protected time zone (in the shield, off by default): every site sees UTC, in
  pages, frames and every kind of worker, because the web engine itself runs in
  UTC; I.K.E.'s own menus, history and clock keep the real time. Some sites
  show wrong times; it applies after a restart (`ike/timezone.py`).
- Quiet permission questions (on by default; Settings → Privacy): a request for
  notifications, location, camera or microphone shows a small sign in the
  address bar instead of a window; a click on it answers. Notifications asked
  for without a click on the page are refused at once, and the refusal is not
  remembered (`ike/quietperms.py`).
- Password breach check (off by default; the Passwords window): Have I Been
  Pwned's range service is asked with only the first 5 characters of the
  password's SHA-1 fingerprint (and the padding header); the comparison is
  made on the computer (`ike/breach.py`).
- "Update the system": when the signed update information names a security
  problem of the web engine fixed in a newer version than the installed one,
  I.K.E. says so once per session, with `sudo pacman -Syu`. The field is
  written by the release tool from `data/engine-advisory.json` and read only
  after the signature is verified (`ike/advisory.py`, docs/UPDATES.md).
- Battery saver (off by default; Settings → System): on battery, background
  tabs pause after a minute and the interface's animations and tab preview
  pictures stop. The power state comes from UPower's own signal, nothing
  polled (`ike/battery.py`).

Security and system:

- xdg-utils is no longer used (its Arch advisory AVG-1420 has no fix and
  stopped every automatic merge): files, folders and links go to the XDG
  desktop portal through I.K.E.'s own D-Bus code (OpenFile with a descriptor
  of the very file, OpenDirectory, OpenURI); with no portal, the desktop's own
  opener (kioclient, gio, exo-open), else a message saying where the file is;
  never xdg-open. "Make I.K.E. the default browser" writes
  `~/.config/mimeapps.list` itself, as the XDG specification says, keeping
  every other entry. xdg-utils left the optional dependencies
  (`ike/handoff.py`, tests/test_handoff.py).
- Safer downloads: a program or a script (AppImage, .run, .sh, .exe, .msi,
  .deb, .rpm, .jar, .py, .bat, .cmd, .ps1, .desktop) from a site on I.K.E.'s
  protection lists or from a site never visited before asks first; a file over
  http from an https page is stopped. "Cancel" is the default; "Download
  anyway" works after a moment, for that one download. Nothing is asked of the
  network (`ike/safedownload.py`, tests/test_safe_downloads.py).
- "Clear this site's data" says what it removed (cookies, storage, caches,
  permissions), counted in I.K.E.'s own script world. Fixed on the way: a
  cookie the site set again in a later answer was left behind; every cookie
  the site may still have is now deleted (tests/test_clean_site.py).
- "Not secure" in the address bar: a page over plain http shows a small red
  "Not secure" after the lock (not for localhost, 127.x.x.x, ::1, file:,
  about: or ike: pages).
- Desktop notifications without libnotify: I.K.E. calls the desktop's
  notification service over D-Bus instead of `notify-send`; a page's text can
  still never become an option or markup. `libnotify` is no longer an optional
  dependency.
- The Public Suffix List cache is plain JSON instead of marshal; an old marshal
  copy is deleted and a damaged copy is rebuilt.
- A question with a delayed "yes" button answered "no" before the delay ended
  no longer raises an error.
- Stronger audio fingerprinting protection: each sample the engine renders is
  changed by up to 0.1 % (was 0.01 %), still far below hearing; two sessions
  now give the same rounded audio fingerprint about one time in fifty instead
  of one in six.
- The frame guard looks less and protects as before: nodes in trees built
  outside the document are no longer inspected further, and swaps no longer
  count frames twice (14-38 % of the guard's own cost on such pages). A new
  test plays every quick path as an attack (132 frames read at once through
  every way, frames in frames, swapped frames, a page lying about its DOM,
  shadow roots). The remaining cost and a known limit (a script put in
  together with a frame runs before the guard looks) are in
  docs/review/tests-and-performance.md, "1.1.24, the frame guard"
  (tests/test_frame_guard_paths.py).

Desktop integration:

- Handoffs to the desktop's apps, shown only when the desktop has the app:
  "Open with Okular" for a PDF, "Open image in Gwenview", "Open the page source
  in Kate", "Add to calendar" for `.ics` links, and in the downloads window
  "Show in folder", "Open with Ark" and "Add to calendar" (other desktops' own
  apps by name). An image or PDF is fetched by the engine into a private
  folder (`~/.cache/ike-browser/handoff`, emptied after a day) and handed over
  only when its content is of that kind.
- Touchpad gestures: a horizontal swipe goes back or forward, a pinch zooms
  the page (kept for the site), with Qt's native gestures.
- Dark PDFs (off by default; Settings → Appearance → Web pages): PDFs in
  I.K.E.'s own viewer are shown with their colours turned around; nothing runs
  on other pages, nothing at all while it is off.
- KDE's Breeze icons come with I.K.E.: Settings → Appearance → Icons offers
  "Breeze (KDE) (included with I.K.E.)", so the icons are KDE's even without
  breeze-icons installed (not a dependency). Only the 103 icons I.K.E. uses
  are shipped (84 KB, from breeze-icons 6.32.0, LGPL-3.0-or-later,
  `licenses/LICENSE.breeze-icons`). `tools/build-breeze-icons.py` copies them
  (anything but a plain drawing stops it), and the daily maintenance follows
  new releases (`components.json`, entry `breeze-icons`); a release that lost
  an icon is refused (tests/test_breeze_icons.py).

Interface:

- A welcome at the very first start (`ike/welcome.py`): four short steps
  before the first window: the language, how much I.K.E. blocks, the search
  engine and, only if ticked, I.K.E. as the default browser. "Skip" changes
  nothing; it is never shown again, nor to a profile that already had
  settings.
- A greeting and friendly messages on the new tab page: "Good morning",
  "Good afternoon", "Good evening", "Good night" in I.K.E.'s language, and at
  most one short line from a pool of 98 messages (days away, an update, the
  hour, a season, the weather, fun facts, encouragement), not repeated within
  three days. Settings → New tab page: the greeting, the tone and "Holidays to
  remember" (one switch per tradition, all off; I.K.E. never guesses them),
  with the days from the engine's own calendars and a small table
  (`ike/resources/holidays.json`). Everything is worked out in the page and
  kept in I.K.E.'s own settings; nothing is asked of the network; the words go
  into the page as data, never as script (`ike/greeting.py`,
  `ike/resources/greeting.js`, tests/test_greeting.py). The "Add" tile is as
  visible as the Settings button.
- The new tab page's Settings button follows the icon choice (KDE's Breeze
  "configure" icon by default), drawn in the page's text colour; only a plain
  drawing goes into the page.
- The K of I.K.E. is light cyan (#7df3ff) in the logo, every icon size and
  "Kontrol" of the full name (`tools/make-brand.py`,
  `tools/make-small-icons.py`, tests/test_brand.py).
- Squared switches, closer to Plasma: rounded rectangles with a square knob,
  a little smaller in windows, Settings and lists.
- One mark on the current tab, Breeze's own, and it glides: Breeze's line
  along the tab's top edge (3 px, its radius and highlight colour) glides from
  tab to tab; in Breeze the tab bar is pixel for pixel what Breeze draws
  itself (tests/test_touches_124.py). Other styles get the same shape in their
  highlight colour. The current tab also stands a shade lighter.
- The close button of a tab glows red under the mouse, drawn by the same code
  as the window's own close buttons (`ike/closebutton.py`).
- Tabs slide aside while one is dragged, horizontal and vertical; the vertical
  panel widens and narrows smoothly; a tab pulled more than 40 px out of the
  tab bar follows the mouse as a small picture and opens in a new window when
  dropped outside every tab bar.
- The vertical tabs' panel keeps the width the user drags it to, after a
  restart and in a new window (held between 120 px and the smaller of 720 px
  and half the screen).
- Quick actions confirm in a small on-screen box ("Link copied", "Bookmark
  added", "Screenshot saved", the zoom); tooltips fade in and out; the find
  bar slides in and flashes red when nothing is found; Ctrl or Alt held for a
  second shows the keys of the toolbar buttons; tab groups take Breeze's
  colours and fold smoothly. None of these costs anything at rest, and each
  follows "Interface effects" and the desktop's reduced motion (`ike/polish.py`,
  `ike/tabs.py`, `ike/motion.py`, `ike/gestures.py`).
- The ☰ menu regrouped with one logic: new tab and windows; this page (Find,
  Zoom, Dark mode, Reader mode, Translate); keeping it (Print, Save as PDF,
  Save page as, Screenshot); the library (History, Bookmarks, Downloads);
  Protection, I.K.E. extensions and More; Settings and Help; Quit. "Check for
  I.K.E. updates" and "About I.K.E." moved into a Help submenu. Nothing was
  removed and every shortcut is the same (tests/test_menus_124.py).
- "More" fixed: its texts no longer touch the arrows of their submenus in
  Breeze; in every menu and widget style an entry that opens a submenu gets
  half a line of room before its arrow, measured in all 59 languages. The menu
  bar's View and Tools are in groups.
- A search field in the Settings: it finds an option by its name, its ⓘ
  explanation or a choice of its list, ignoring capitals and accents, in every
  language; Esc empties it, Ctrl+F goes to it.
- The Settings in a clearer order (General, Appearance, New tab page, Search,
  Downloads, Protection, Privacy, I.K.E. extensions, Language, Updates,
  System), Appearance in groups, options aligned on every page.
- Toolbar buttons you can add (off until chosen): Zoom, Manage bookmarks,
  Print or save as PDF, Send to device (KDE Connect) and Site resources.
- History by day: "Today", "Yesterday", then the date, each page with the time
  of its last visit.
- Reader mode: a narrow, medium or wide column and serif or sans-serif type,
  remembered.
- Screenshot of the whole page (up to 16,000 pixels) or of an area dragged
  with the mouse, besides the visible part (`ike/screenshot.py`).
- "Copy clean link" in a link's right-click menu (the address without the
  tracking parameters I.K.E. already removes).
- History → Recently closed tabs: the last 10, newest first; private windows
  keep no list.
- 41 new interface strings in all 59 languages, measured by the text-fit test
  (tests/test_extras_124.py).

## 1.1.23

- Widevine installs again (Settings → DRM video): Google no longer serves the
  old zips ("HTTP Error 404" in 1.1.22). I.K.E. now asks Chrome's component
  updater (update.googleapis.com) for the Widevine component, as a Chromium on
  x64 Linux would, downloads the package it names only over https from
  Google's servers, and installs it only if its SHA-256 matches, it is signed
  with Widevine's own key and it holds a 64-bit x86-64 Linux library. When
  Google offers nothing, the message says so and names the AUR package
  chromium-widevine. "Check for a newer version" asks the same question.
- The application icon can be read when it is small: at 16 to 64 px the
  shield is drawn again for each size's own pixels, with larger, bolder
  letters on whole pixels (`tools/make-small-icons.py`, tests/test_brand.py).
- Pages run faster with the fingerprinting protection, with exactly the same
  answers: the frame guard no longer reads through the HTML a page writes when
  the page has no frame (Speedometer's jQuery page at Balanced: 284 → 261 ms);
  at Maximum, when the engine already speaks English, dates, numbers, sorting
  and case that ask for no language go straight to the engine. Tests compare
  the quick and the usual ways' answers. I.K.E.'s own work costs a few percent
  of the whole benchmark (docs/review/tests-and-performance.md, "1.1.23,
  Speedometer: the engine and the protection").
- Dark Reader skips the frames nobody sees (hidden or a pixel or two, as
  trackers use): about 20 ms less per such frame; shown frames look exactly as
  before (tests/test_darkreader_frames.py; docs/review/tests-and-performance.md,
  "1.1.23, Dark Reader in frames").
- Dark Reader: the colours of selected text written as colours instead of a
  variable (the owner's decision), which saved a full restyle of the selection
  style on pages with many variables; selected text has the same colours,
  pixel for pixel.
- No white flash at the start: a new tab shows the new tab page's own colour
  before the page paints.
- The new tab page no longer jumps when it opens: the bookmarks bar ("only on
  a new tab") follows the address the tab was asked to open, so it stays put
  (tests/test_start_flash.py).
- The tab preview keeps no pictures it does not show.
- Nothing gets worse (automatic maintenance, nothing changes in the browser):
  every commit is measured against `main` with the real browser on the same
  fixed inputs (ad and tracker blocking, YouTube's requests included, the
  fingerprinting surface at every level, the hosts contacted by itself, the
  security settings), and anything weaker fails (`tools/no-regression.py`, the
  step "Nothing gets worse" of tests.yml, docs/MAINTENANCE.md). A change a
  person accepted goes in tests/data/no-regression/allowlist.json.
- uBlock Origin scriptlets: 2bc679d99a (2026-11-10) -> 5934db2a04 (2026-11-21) (1 changed, 0 new, 0 removed)
- Rust crates of the AdBlock engine: 88 crates -> 88 crates (psl 2.1.253 -> 2.1.261; regex 1.13.1 -> 1.13.2; regex-automata 0.4.18 -> 0.4.19; regex-syntax 0.8.11 -> 0.8.12; smallvec 1.16.5 -> 1.16.6)
- Dark Reader (engine and lists): 4.9.135, lists 30e8a10e65 (2026-11-16) -> 4.9.135, lists 16a1eccbfa (2026-11-21) (lists changed)

Speed and fluidity (numbers in docs/review/tests-and-performance.md, "1.1.23,
speed and fluidity"):

- Pages with blocked ads load sooner: I.K.E.'s page scripts no longer run in
  the error page of a frame the shield blocked, and a site's own scriptlets
  (and, with the owner's OK, the video sites' scripts) are compiled only on
  that site (a page with 20 blocked ad frames: 580 → 383 ms). What the scripts
  do where they run is the same (tests/test_script_limits.py; the YouTube
  tests unchanged).
- The new tab page's clock wakes once a minute instead of every second (2.5 %
  of a core instead of 5.6 %).
- Changing tab is about twice as quick: the tab's preview picture is taken
  when the mouse comes to the tabs or once its page has loaded.
- Loading costs less: the loading mark repaints only its own tab, the line
  between the bars and the page no longer repaints with every video frame, the
  loading line appears only for loads over 0.15 s, the shield's "+N" and ring
  move at 30 pictures a second, and hovers no longer repaint the whole window.
- The first page is asked for about 40 ms sooner, with every protection
  already in place (tests/test_start_speed.py).
- History and site icons use SQLite's WAL mode: saving no longer waits for the
  disk.
- Background tabs are suspended after an hour (was 20 minutes; the owner's
  choice): whoever kept the old 20 gets 60 once; with little memory, sooner as
  before.

The look, in the colours of the theme in use:

- One corner radius for everything I.K.E. draws, a flat loading bar, spacing
  on Breeze's 4-px step, Breeze's hover colour fading softly on the toolbar's
  buttons and the tabs, new and closed tabs fading, a focus ring on I.K.E.'s
  own buttons, one colour for every separator line.
- The ☰ menu button and the dark mode button show their icon only.
- A private window is easier to tell apart: a slightly purple toolbar and a
  "Private" badge with an icon and a border.
- The address suggestions and the shield's and site's panels have the same
  corner radius and a light shadow.

## 1.1.22

- The switches are whole in every desktop style: with Breeze only the first
  part of each switch showed, and in the shield panel its text was drawn over
  it; the switch is now measured and placed by I.K.E. itself.
  tests/test_switches.py checks every switch in Breeze, Fusion, Windows,
  Oxygen and Kvantum.
- Every text fits in every widget style: the text-fit test also runs in
  Breeze, Oxygen, Kvantum and Qt's Windows style on Arch Linux, and with KDE
  Plasma's and GNOME's own themes. Fixed what it found: buttons keep room
  above and below their text, menu entries no longer touch the menu's side in
  the Windows style, and long choice lists no longer widen the Appearance
  page.
- On KDE, KDE's own icons only: each icon asks first for Breeze's name for the
  same thing (tests/test_icons.py fails on any icon that is not Breeze's).
- The other desktops' own look too: on GNOME, Xfce, MATE, Cinnamon or LXQt the
  icons come from that desktop's theme, one-colour icons are painted in the
  text colour, text the desktop's colours left too pale is made readable, and
  no Settings page or window exceeds the screen (tests/test_icons.py,
  tests/test_desktop_colours.py).
- The tab preview shows the whole memory value: CPU and memory are one under
  the other.
- A faster start, the same protection: the window comes about 50 ms sooner
  and the first page 38–76 ms sooner; a filter engine is built in 175 ms
  instead of 235. Every protection is in place before the first page, and what
  a page sees is unchanged (docs/review/tests-and-performance.md, "1.1.22,
  start and speed").

## 1.1.21

Fingerprinting: the points left by the independent audit of 1.1.20, each with
a test that failed before the fix (docs/SECURITY.md has the table):

- Fonts at Strict and Maximum: the engine itself sees only the font families
  most Linux computers have (DejaVu, Liberation, Noto, Cantarell, Source Han,
  WenQuanYi), so a style sheet (`src: local()`) or a worker can no longer find
  a font the user installed. A change of level applies after a restart;
  I.K.E.'s own interface uses the same fonts at these levels.
- Processors: the number shown is 4 or 8 (2 was rare enough to single the
  browser out).
- Screen size at Strict: `matchMedia` answers the shown screen size too.
- The noise's site follows the Public Suffix List: two unrelated sites on one
  hosting service no longer share their noise.
- `window.name` is emptied when the tab moves to another site.

Interface (no menu, setting or shortcut changed):

- The tab preview is a card of I.K.E.'s own: opaque, rounded, its picture the
  card's whole width, with the tab's CPU and memory, read once a second while
  shown.
- An ⓘ instead of the grey line under each option: the explanation shows on
  hover, on click, Space or Enter, and to screen readers.
- Texts never touch or cross a border, and everything fits the screen. A new
  test (tests/test_text_fit.py) opens every window, menu and Settings page in
  every language pack and fails on any cut text: 101 problems in 58 languages
  before, none now. Menus longer than the screen scroll.
- Switches instead of check boxes everywhere (the owner's request), in
  windows, lists and menus; a choice among several keeps its dot. Same
  settings, same signals (tests/test_switches.py).
- Dark Reader closer to its own version: of I.K.E.'s 53 changes to Dark
  Reader, only the 32 that measurably make pages faster are kept.

## 1.1.20

An independent review of 1.1.19 (security and privacy) found 18 points; each
is fixed with a test that failed before the fix (tests/test_review_fixes.py).

- A key press never grants a permission: in the camera, microphone, location,
  "open with another program" and many-downloads questions, Enter and Esc
  block, and "Allow" can be clicked only a moment later.
- Fingerprinting noise can no longer be peeled off: the canvas noise depends
  on the picture too, the audio noise touches only what the engine rendered,
  every sample by its own tiny factor, and text widths change per text and
  font (an empty text measures 0).
- The protected values behave as the engine's own: the replaced properties
  throw as the originals do on a wrong object; Strict keeps WebGPU with no
  adapter and a battery on mains power instead of removing them, and sends the
  one language it shows in the Accept-Language header too; Maximum's dates and
  numbers use en-US like its navigator.language.
- A page can no longer switch the fingerprinting protection off from inside:
  a page that replaced one of its own built-in functions (for example
  `WeakSet.prototype.has` or `Promise.prototype.then`) was handed the real
  values. Everything the protection uses is now taken before the page runs.
- An independent audit of the fingerprinting protection, each fix with a test:
  no built-in function of the page's is used any more; an inline worker can no
  longer read its own prelude and the site's noise key; fonts at Strict and
  Maximum no longer tell which are installed, and every installed font is
  masked; WebGL2 pixel buffers, `readPixels`, `VideoFrame`, audio analysers and
  16-bit float canvas reads get the noise too; the noise can no longer be
  removed by a majority vote or by rendering known samples; sites are told the
  same storage space (10 GiB) on every computer; an error a page provokes no
  longer names I.K.E. in its stack. A second pass tried 13 more ways around
  these fixes; each is closed, and what a page's world cannot close is listed
  in docs/SECURITY.md.
- The default fonts are the common Times New Roman, Arial and Monospace: a
  page could read the desktop's own font names from them.
- Maximum protection: the web engine speaks English too when it is the global
  level (form messages, the PDF viewer, dates, workers); I.K.E.'s own menus
  keep the user's language. It applies after a restart.
- Encrypted DNS also for I.K.E.'s own requests (home-network checks, dark
  mode's style sheets, user scripts, site icons, updates, filter lists); when
  the engine refuses the setting, I.K.E. says so.
- I.K.E.'s own requests no longer name I.K.E.: they send the pages'
  User-Agent; at the first start only the search engine in use is asked for
  its icon.
- User scripts: a page can no longer make I.K.E. download a `.user.js` by
  itself; each script with GM functions runs in a world of its own; an update
  that moves a script into the page's world asks first; an answer that arrives
  after the tab changed site is dropped.
- Dark mode's style sheets follow the page's rules: never in clear for an
  encrypted page, never what the filter lists block, with the browser's
  User-Agent.
- The logins' channel is the password helper's alone.
- Updates: a second start within 20 seconds of an update no longer rolls a
  healthy update back for good; each channel's manifest names its channel; a
  version stopped by the owner is withdrawn even when already staged.
- Smaller fixes: extension packages from the store must carry the extension's
  own signature (CRX3); site icons are decoded only as PNG or ICO; the
  password generated from the page menu stays out of clipboard history and is
  cleared after 45 seconds; unknown arguments are not passed to Qt; the site
  of a name follows the system's Public Suffix List (new dependency:
  publicsuffix-list).
- The automatic click that skips an ad in an embedded video lands only on the
  video: only when the page really holds a video frame, only if the point is
  still on it, at most once every 3 seconds. The skip on the video site itself
  is unchanged (the owner's decision).
- The canvas noise no longer undoes itself when pixels are written back and
  read again.
- Ctrl+Shift+A opens the extensions ("Search open tabs…" keeps its menu entry
  without a shortcut).
- Faster where an independent performance review found time: visits and icons
  written to disk together, history queries with indexes (at 100,000 visits
  10-17 ms → under 0.2 ms), the session's ad-blocking engine built in its own
  thread, less code loaded at start-up, a parsed Public Suffix List copy, the
  canvas noise computed four bytes at a time, one encrypted DNS connection.
- Dark mode with Dark Reader: no full restyle when the page starts, and less
  work on pages built from components (found by running Speedometer 3 inside
  I.K.E.; the dark result is the same, byte for byte).
- Forty more languages (the owner's request), among them Arabic, Hebrew,
  Persian and Urdu written from right to left, for which the whole interface
  turns. Corrections by native speakers are welcome.
- Menus and Settings, grouped so that everyone finds their way (the owner's
  plan): the ☰ menu holds the everyday entries, each with an icon and a short
  explanation, with "Check for I.K.E. updates" (new) and About I.K.E. (with
  each component's version); every other command is under More. The menu bar
  reads File, Edit, View, History, Bookmarks, Protection, Extensions, Tools,
  Help. The Settings have eleven pages, each with one sentence saying what it
  holds and an explanation under every option. Nothing was removed; every
  setting keeps its name, default and meaning, and every shortcut is the
  same.
- I.K.E. extensions: the features that come with I.K.E., each with an on/off
  switch in the menu and in the Settings (user scripts, dark mode, skip ads in
  videos, cookie banners, password manager, page watcher, split view, floating
  video, translation, containers, site resources, weather, command bar and
  Plasma integration), all on as before. Two new ones, off until chosen:
  automatic scrolling with the middle button, and opening the selected text
  with the middle button (as an address or a search; never run as code)
  (tests/test_menus_extensions.py).
- `docs/platforms` left `main`; it is kept, identical, on the archive branch
  `docs/multiplatform-plan`.

## 1.1.19

- The home network, also through public names: the web engine's own
  protection (Local Network Access) is on for every site. A public page can no
  longer reach this computer, the router or other devices at home, even
  through a public name that points there (DNS rebinding): pictures, scripts,
  frames, fetch, workers, redirects, WebRTC, links and forms. There are no
  per-site exceptions (the engine's only way to make one opens the device to
  every site), and the window says what was stopped. Still open: a WebSocket
  to a public name that points home, and behind a proxy (docs/SECURITY.md).
- Page dark mode with Dark Reader is faster with the same result, on pages
  with many components, adopted style sheets, icons and large style sheets;
  an empty page is now dark too.
- A separator line for the vertical tabs when their panel slides in over the
  page.
- Startpage is the default search engine: whoever was on DuckDuckGo, the
  previous default, moves to Startpage once; another engine chosen stays.
- `tests/measure_smooth.py` measures how smoothly pages appear and scroll.
- Automation (docs/MAINTENANCE.md): Z.AI's free models are a reserve of the
  automatic fix (after Groq, before OpenRouter), and the weekly check asks
  every reserve one tiny question; every scheduled check is kept on and
  watched; the AdBlock engine's other crates are followed and updated; pytest
  and ruff are pinned; one provider can no longer end the chain alone. Two
  gaps in the security tests were closed (a popup or a form of a page with no
  origin of its own).

## 1.1.18

Speed, measured before and after on the same computer (the numbers are in
docs/review/tests-and-performance.md, "1.1.18, before and after"); no
protection was removed or weakened:

- Pages that change a lot run faster with the shield on: the fingerprinting
  protection watches for new frames while the page is being built and guards
  the later ways directly (an independent review found that a frame removed
  and another added escaped the first version; fixed, with tests).
- Page dark mode with Dark Reader is lighter: no more needless restyles and
  relayouts, shared dark copies of identical style elements, less work per
  shadow root; pages look exactly the same.
- Less work in the window while a page loads: the shield, its "+N" and its
  ring are drawn once and reused, and blocked adverts are reported to the
  windows at most once per site every 16 ms.
- Request checks never wait for other work: the AdBlock engine keeps Python's
  lock for each check, so a rebuild in the background no longer delays the
  page's requests.

Protection:

- Frames added through a Range, a shadow root or execCommand get the
  protection at once (in 1.1.17 the Range and execCommand ones showed the real
  canvas).
- The graphics card named to sites is a common one: at Balanced each site gets
  one of eight Intel and NVIDIA models of the same maker as the real card,
  written as Chrome reports them on Linux; AMD names, which on Linux carry
  rare driver versions, are no longer used; WebGPU names the same card. At
  Strict and Maximum no card is named at all (WEBGL_debug_renderer_info hidden
  in every frame and worker; WebGPU off). Not reachable: a worker a site starts
  from a file of its own (Qt WebEngine gives no way to add a script to it).
- No page can read anything shared across sites (found by an independent
  review; present since the first versions): a page that replaced
  `Function.prototype.toString` could read the session's secret key, the same
  on every site, and the per-site noise came from a hash a page could undo.
  The key now stays inside I.K.E.: each site gets its own values derived with
  SHA-256, and nothing a page can call ever receives a secret.
- One Chrome version at Strict and Maximum (the owner's decision): the client
  hints now say 140.0.0.0 too, as JavaScript does; Balanced still gives the
  engine's full version everywhere.
- Workers of every kind get the protection: blob workers of any type or size,
  workers started by workers, workers from a blob made inside a worker.
- Pictures and scripts of other sites load on pages that send no referrer
  (the shield added a Referer and the engine cancelled the request); only a
  Referer the request carries is cut to its origin.
- Two request rules: an http address of a sensitive service (Google account,
  PayPal, Stripe's checkout) is still made secure; a service worker's own
  request is checked against the filter lists at Balanced too.
- Hostile frames: 23 ways a page can make or reach a new frame and use it at
  once were played against the protection; every one gives the protected
  values.
- YouTube: less of I.K.E.'s own on top of the filter lists (YouTube showed its
  "ad blockers violate YouTube's Terms of Service" wall with 1.1.17; approved
  by the owner on 2026-11-20). I.K.E. did three things on YouTube that neither
  uBlock Origin nor the lists do, two of them against choices the lists'
  maintainers made on purpose because YouTube refuses playback otherwise: its
  own rules blocked some of YouTube's own requests the lists leave open
  (api/stats/atr, which uBlock un-blocked for that reason, every api/stats/qoe
  request where the lists block one narrow form, delayplay, get_midroll_ and
  error_204); its video-ad fallback hid #player-ads and other boxes the lists
  keep visible on purpose; and an ad that could not be sought was sent to its
  end over and over (about 1,200 jumps in three seconds in a local
  simulation; now one a second). Those requests and boxes are now left to the
  lists; other companies' ad and tracking hosts and YouTube's ad reports stay
  blocked, ads are still muted and hidden while they play, and nothing is done
  to hide the blocker from YouTube. Tested on local pages shaped like
  YouTube's player only (youtube.com cannot be reached from the test machine).

Tabs:

- A tab counts as idle from the moment the user leaves it; a tab of another
  workspace that plays sound or is loading is not suspended.
- When memory runs short (less than a tenth available), tabs not looked at for
  five minutes or more are suspended a few at a time, oldest first (about 50
  MB each).

Security audit of 2026-11-20 (an independent, read-only review of the whole
browser; what is left is in docs/SECURITY.md):

- Every site in its own process (the owner's decision): Qt WebEngine leaves
  Chromium's Site Isolation off; I.K.E. turns it on (`--site-per-process`).
  Turning it off takes `IKE_ALLOW_UNSAFE_ENGINE=1`. Cost: about 13 % more
  memory with many frames of other sites.
- The home network is protected from every kind of request (fetch, pictures,
  scripts, beacons, WebSockets, not only pages and frames); a stopped part
  shows the usual notice with "Allow for this site", and local names count too
  (`router`, `fritz.box`, `*.lan`, `*.home.arpa`, `*.internal`...).
- No page can read I.K.E.'s secrets on media sites: the media-command secret
  was a piece of the fingerprinting key; it is now a random value of its own,
  the page cannot see the events any more, and the hidden part of workers
  never reaches a function the page replaced.
- An independent adversarial review of this work found seven more ways around
  it, all fixed with a test: frames with no origin of their own reached the
  router; switches written in quotes or with one dash, and
  `QTWEBENGINE_DISABLE_SANDBOX=0`, still turned the sandbox off; the media
  secret leaked through a getter on Object.prototype; a replayed manifest
  could undo a halt; refusing to start as root counted a pending update as
  failed; workers at Strict and Maximum read the full Chrome version.
- No browser without its sandbox by accident: inherited engine switches that
  take a protection away (sandbox, site isolation, web security, certificate
  checks, remote debugging, `QTWEBENGINE_DISABLE_SANDBOX`,
  `QTWEBENGINE_REMOTE_DEBUGGING`) are dropped and the window says which;
  graphics and video switches are never touched. Started as root I.K.E. does
  not start, and says why. Both only with `IKE_ALLOW_UNSAFE_ENGINE=1`, and
  then the window and Help → About say which protections are off. About also
  shows whether site isolation is on.
- Websites are asked for the system's language: every new profile asked for
  Italian whatever the system's language, a rare, identifying combination.
  Now the system's languages are asked for; old defaults follow the system, a
  list the user typed stays. Maximum still sends a common "en-US,en".
- User scripts cannot be impersonated: a message on the user-script bridge is
  taken only from a page the script really runs on.
- The web engine's age: the notice that the engine is behind with its
  security fixes comes at three Chrome versions (it was five).
- Signed updates that expire, arrive in stages and can be stopped: every
  manifest expires after 180 days, a release is offered over 24 hours
  (`publish.py --urgente` for a security fix), the owner can stop a release
  with a signed "halt" manifest, and a replayed older manifest cannot undo it.
- Rust advisories checked every day: the RustSec database against every crate
  of the AdBlock engine, on every pull request and daily (`security.yml`).
- The sandbox proven in CI: a job runs the security tests with the engine's
  sandbox really on, as a normal user (`test_sandbox.py`).
- Not solved, said plainly (docs/SECURITY.md): DNS rebinding, WebRTC and
  WebTransport to the home network were not stopped here (the engine's own
  protection is turned on in 1.1.19). A site's own worker can read its own
  noise seed. A page that frames one of a user script's sites and has stolen
  the script's token can still act as that frame.

Automatic maintenance and fixes (pull request #59; nothing of the browser):

- An old "Automatic fix needs you" issue no longer stops every later fix of
  `main`. A daily maintenance that cannot reach an upstream source, or whose
  new AdBlock engine does not build, becomes an issue instead of a fix of
  `main`.
- The AI agent cannot write the repository's `.git`, the runner runs git on
  its work without any configuration the agent could have written, without
  the reserves' keys and without DNS. Half-done work is always thrown away.
- Reserves: two models must agree that something is "not fixable"; a malformed
  answer moves to the next model; nothing a model writes can command the
  workflow.
- Checks: tests can no longer be weakened (a removed or renamed test,
  `assert True`, an early `return`, a changed reference file); YouTube's ad
  blocking, the test packages and the build tools are never changed by an
  automatic fix; Groq and OpenRouter keys are caught; a patch must apply.
- The weekly health check also reports failed automatic fixes, missing reserve
  keys, items waiting more than a week, and `main` without branch protection.

Licences (pull request #67):

- Every licence shipped with the package: LICENSE is the complete GNU GPL v3
  text (the I.K.E. notice moved to COPYRIGHT); the package and the self-update
  carry the licence and notice files of every Rust library in the AdBlock
  engine (licenses/RUST-CRATES.txt), of the uBlock Origin scriptlets
  (licenses/NOTICE.ubo-scriptlets) and of the Rust standard library, with
  docs/THIRD-PARTY.md. The tests refuse a library under a licence not approved
  in ike-adblock/deny.toml or from outside crates.io (cargo-deny).
- Peter Lowe's list removed: its author states no licence for it. Settings of
  earlier versions lose it once, with its downloaded copy.

## 1.1.17

Security review (each point has a test that plays the attack):

- Saved passwords are offered, never filled by themselves: clicking into a
  login form opens a small menu of I.K.E. under the field ("Fill in: name" for
  each saved login, and "Not now"); only the login chosen reaches the page.
  Until now a script of the page could build a tiny invisible form and read
  the filled password. Clicks, focus or keys made by the page's own scripts
  open nothing; the page never sees the menu.
- Warning for passwords on unencrypted pages (plain http, not this computer or
  the home network).
- Permission questions of background tabs wait until their tab is shown, so a
  question never appears over another site's page.
- A burst of downloads asks first: the first file comes, the rest wait for one
  question; downloads right after the user's own click never ask.
- Stronger password vault: the key is derived with four times the work (scrypt
  N = 2^17); an existing vault is sealed again with the new strength at once,
  and a vault file naming other key settings is refused before any work.
- Dark mode never fetches style sheets from this computer or the home network
  for a web site, also after a redirect or through a name that points there.
- User scripts update themselves only over https, and an update that asks for
  more than the installed version is shown to the user first.
- Code in the address bar is not run: a "javascript:" address typed or pasted
  there is refused (the "paste this to get a gift" scam); bookmarklets still
  work.
- No silent fallback to an unprotected connection: when a site's https address
  does not answer, the page stops and a bar offers "Continue without
  protection" for this session.
- Sites that spread malware are blocked: the Malicious URL Blocklist (abuse.ch
  URLhaus, CC0 / MIT) is on for new and existing users; a blocked page shows a
  bar with "Continue anyway" for this session.
- Warning when the web engine misses security fixes (five or more Chrome
  versions behind), once per session and in Help → About.
- The Passwords window asks for the master password before it shows, copies
  or exports a saved password (once every five minutes).
- GitHub actions pinned by their commit; Dependabot keeps them current.
- Full audit of the browser (docs/review/security-audit.md, "Full audit of 1.1.17"):
  user scripts never fetch @require and @resource from this computer or the
  home network unless installed from there; one click of the user is worth one
  download; the new tab page's own links that change something carry a key of
  the session; a public page that opens an address of this computer or the
  home network is stopped, with "Allow for this site"; an unresolvable name is
  no longer taken as "not local"; the clicks I.K.E. makes to skip a video ad no
  longer count as the user's; an error while checking a request is counted and
  a file of the computer stays refused; two profiles never install an update
  at the same time; user scripts are downloaded from the very address that was
  checked (DNS rebinding).
- Faster where it was measured, with the same protection
  (docs/review/tests-and-performance.md): the AdBlock engine is rebuilt in the
  background after a list update; the shield's number is redrawn at most ten
  times a second; the registrable domain is remembered; the settings file is
  written only when something changed; at Strict and Maximum the font
  protection masks only the fonts the engine can find (a page with 30 frames
  opens about twice as fast).
- The browser's own requests keep no cookies (search suggestions, site icons,
  weather, downloads of extensions and languages); user scripts keep theirs.

## 1.1.16

- Vertical tabs with only their icons: a button at the top of the panel
  narrows it to the icons and back; the choice is kept.
- New hover shape: a rounded rectangle with a faint outline behind a toolbar
  button, also for the short messages over the page.
- Video decoding with the graphics card (Settings → General): Automatic (the
  default: the engine decides), On (experimental, e.g. with NVIDIA's driver
  and libva-nvidia-driver) or Off. If I.K.E. does not close normally while it
  is on, the next start goes back to Automatic and says so.
- The menu button is fixed right before Minimize, with the window buttons; it
  can no longer be moved.
- Email links: a "mailto:" link is written with the service the user chooses
  (Gmail, Outlook.com, Proton Mail, Yahoo Mail in a new tab, filled in, or the
  computer's mail program); I.K.E. asks until a choice is remembered
  (Settings → General → Email links), and can be the system's program for
  email links.
- Site colour only as a thin outline around the address bar (the tinted
  toolbar of 1.1.14 was too much).
- Peter Lowe's list off by default: its author states no licence for it (once:
  whoever turns it on again keeps it on).
- Licences and credits checked against their sources: EasyList Italy under
  EasyList's licence, the EasyList Cookie List under CC BY 3.0; every filter
  list listed with maintainer, licence and default in docs/THIRD-PARTY.md,
  with the origins of the other shipped assets.

## 1.1.15

- Same site, free way (faster pages, fewer broken sites): at Balanced and
  Compatibility, what a site asks of itself is no longer checked against the
  filter lists. The ads and trackers of other companies stay blocked, the
  hiding of ad boxes stays on, Strict and Maximum check every request, and the
  video sites (YouTube, whose ads come from YouTube itself) are always checked
  at every level.
- Speech voices hidden: at Balanced a site sees only the voices of the page's
  languages and English, at Strict and Maximum only the default voice.

## 1.1.14

- Google's sensitive services work with the shield on: on AI Studio, the Cloud
  Console, the Google account and Google's payment pages, Google's own
  requests go through untouched (no filter list, header change, address
  clean-up or page change), so creating an API key no longer ends in
  "permission denied". The trackers of other companies stay blocked, YouTube
  is not touched, and a level the user chose is respected.
- Payments with PayPal and Stripe: PayPal's sign-in and Stripe's checkout get
  the same treatment, and in every shop PayPal's and Stripe's own parts are
  left alone; the rest of the shop keeps its protections.
- Sosia, the lookalike warning (on by default; Settings → Privacy): when a
  page's address imitates a famous site, a bar says so ("Careful: paypa1.com
  looks like PayPal, but it is not PayPal"). It recognises look-alike digits
  and letters, other alphabets, a real name in front of a false one, swapped
  or doubled letters. Nothing is blocked; "This site is fine" remembers the
  site. The check runs on this computer only and flags none of more than
  10,000 real sites with close names.
- Site tint: the navigation bar takes a light tint of the site's own colour,
  read in I.K.E.'s isolated world (on by default; Settings → Appearance).
- Credits: Help → About and the README list the projects I.K.E. is built on
  with their licences, and the daily maintenance keeps docs/THIRD-PARTY.md in
  step with the AdBlock engine.
- Honest version number: I.K.E. tells sites the Chrome version of its own
  engine (for example 140) instead of the newest Chrome, the same everywhere
  (requests, client hints, JavaScript), following the engine when Arch
  updates it.

## 1.1.13

- Updates install by themselves for everyone: "Install automatically" is the
  default (once a day at most, used at the next start); whoever had "Ask
  before installing" moves to automatic once; "Do not check" stays the user's
  choice.
- Faster pages: a lighter cookie-banner handler; I.K.E.'s own rules block
  YouTube's and Google's telemetry the lists let through (quality and ad
  reports, event logs, performance pings), never the watch history or the
  video servers; a quicker request check; a 512 MB disk cache; the login helper
  stops watching a page once its login is filled.
- Runs on old processors too: the AdBlock engine and the launcher are built
  for every x86_64 processor ("illegal instruction" elsewhere before).

## 1.1.12

- Every release reaches every user by itself, the AdBlock engine included: the
  engine travels inside the signed self-update (`ike/_engine`) and is used
  first; the installed one stays as the fallback. The minimum system goes back
  to 1.0.1, and 1.1.10 and 1.1.11 update by themselves.
- Pages can no longer see I.K.E. where nothing was asked: the desktop's media
  commands touch only media sites (setting `media_sites`); they changed every
  page before, which anti-abuse checks noticed.
- Google's sensitive services (AI Studio, Cloud console, account, payments,
  admin) get "Compatibility" by themselves, like the sign-in pages.
- Lighter fingerprinting protection: the frame guard looks only at insertions
  that can bring a frame (its cost on a busy page from about 60 % to about 15
  % of the page's own work).

## 1.1.11

- adblock-rust (AdBlock engine): 0.13.5 -> 0.13.6 (system part: raise __min_system__ and adapt ike-adblock/src/lib.rs if the API changed)
- Qt WebEngine / PyQt6 (tests): Qt 6.12.0, WebEngine wheel 6.140.0 -> Qt 6.12.0, WebEngine wheel 6.140.0 (PyQt6 6.12.0 -> 6.12.1, PyQt6-WebEngine 6.140.0 -> 6.140.1; Arch Linux qt6-webengine 6.140.0)
- AdBlock engine system component updated; minimum compatible system package is now 1.1.11.

## 1.1.10

- The shield is inside the address bar, at its right end, with its number;
  the address bar gets the room it had in the toolbar.
- The search engine right after the lock in the address bar and in the new
  tab page's search box: a click lists the installed engines with their own
  icons and the one chosen becomes the default. Only I.K.E. and its own pages
  can choose the engine, never a website.
- The shield's panel stays on the screen, with a scroll bar when it does not
  fit.

Package 1.1.10-3. From this release on, every new release raises the last
number of the version; the package number after the dash changes only when
the same version is built again.

## 1.1.9

Plasma integration, made complete (all through D-Bus, nothing to install,
nothing running while unused):

- Downloads: Plasma's notification offers "Open" and "Open Containing Folder",
  which now works (I.K.E. reports a download as one file with its folder).
- Task manager: I.K.E.'s icon shows the downloads' progress and count.
- Media: the media keys and Plasma's media widget go to the next or previous
  track or video where the site offers it, also in embedded players; only
  I.K.E. can send the commands. Off with "Media controls", never in private
  windows.
- KRunner: "Mute tab", "Unmute tab" and "Close tab" for the tabs it finds,
  found at once after the first start.

Graphic touches (with "Interface effects" on): the bookmark star pops, the
shield fades between levels, a dot on a tab that finished loading in the
background, closed vertical tabs fade out, a soft round hover on toolbar
buttons, the shield panel's bars grow, the new tab page's tiles come in one
after the other, and the address bar stays centred when the shield's number
appears.

Toolbar (the owner's arrangement as the default; package 1.1.9-2):

- The shield has a fixed place before the address bar, and Reload joins Back,
  Forward and Home at the start; none of them can be dragged.
- The default arrangement for a new installation and for "Reset to default
  layout"; a toolbar already arranged by the user keeps its arrangement.
- The menu bar is off for a new installation (Settings → Appearance switches
  it on).
- In a very narrow window the fixed buttons come first and the address bar
  takes what is left, down to 80 px.

Start-up, idle processor time and memory are unchanged against 1.1.8.

## 1.1.8

- New tab page: I.K.E.'s own picture (the Earth with its network of lights) is
  the background photo unless the user chooses another; Settings → New tab
  page has a "Default" button. On a light interface the page takes the I.K.E.
  theme's colours while it is shown. The picture ships with the program (167
  KB) and a website cannot load it.
- The veil over a background photo is a layer of the page's background (about
  15-20 MB less memory).
- Shield: the rising "+N" is drawn beside the number, bold, and stays a moment.
- Settings → General: the "load restored tabs" line wraps in long languages.
- Package 1.1.8-2.

## 1.1.7

- The address bar takes half of the window (a setting left at 60 % becomes 50
  once).
- Short messages in a rounded pill at the bottom of the page instead of the
  status bar line.
- Find bar: "3 of 12", a soft red tint when nothing is found, Shift+Enter for
  the previous match.
- Shield: a small "+N" rises when its number grows.
- The site's icon beside its name in the shield and site panels.
- Settings pages change with a short fade.
- New tab page: a Settings button and a "Background photo" button, the clock
  and the weather at the bottom right, the logo always shown; a website cannot
  use the buttons.

## 1.1.6

- The address field is the system's own again (suggestions with icons and the
  zoom sign stay).
- Toolbar icons 24 px instead of 20.
- Phosphor Bold, a set of thicker icons, ships with I.K.E.
- Translate page is a sign in the address bar; Bookmark this page takes its
  place on the toolbar.
- Maximize button: Plasma's "restore" diamond while maximized; minimize and
  maximize show a soft circle under the mouse.
- The Downloads arrow moves gently while files arrive; a thin line between
  the bars and the page.
- Smooth scrolling, on by default (Settings → General).

## 1.1.5

- The shield pulses: a ring opens once around it when it blocks something on
  the page in view (with "Interface effects" only).
- Shield panel: what was blocked on the site, as bars by kind.
- Downloads window: each file's kind icon and a slim progress bar.
- Search suggestions show the search engine's own icon.
- Reader mode: light, sepia or dark and the text size, remembered; the site
  and the reading time under the title.

## 1.1.4

- Page dark mode with Dark Reader works as its extension does. Four causes of
  wrong pages were fixed: the first site opened in a tab was not darkened
  (Dark Reader's scripts now belong to the profile); its style-sheet proxy was
  blocked by strict Content-Security-Policies (it now runs in the page's own
  world, started with a session token); its site fixes, list of dark sites and
  detector hints were missing (now in `ike/resources/darkreader-data.json`);
  its detector of a site's own dark theme was missing. The daily maintenance
  follows Dark Reader like the other components (`tools/build-darkreader.py`).
- Zoom kept for each site (not in private windows).
- Videos and sounds that start by themselves can be blocked (Settings →
  General; off by default), for all sites or one.
- Site panel: a click on the lock shows the connection, permissions, cookies
  (with "Clear this site's data"), protection level, zoom and autoplay.
- Command bar (F2): reach a menu command, a tab, a bookmark, a history page
  or a Settings page with a few letters (not Ctrl+K: many sites use it).
- Pages for sites that cannot be reached, in I.K.E.'s look, with "Try again";
  certificate warnings stay the engine's own.
- Mouse gestures, off by default: hold the right button and draw ← back, →
  forward, ↑ reload, ↓→ close the tab.
- The daily maintenance tool accepts a README naming any package release.

## 1.1.3

A more modern finish in the colours of the theme in use; nothing moves while
the browser is still, the moving parts follow "Interface effects" and the
desktop's "no animations", and each touch can be switched off on its own in
`ike/polish.py`.

- Tabs: a gliding line under the current tab, long titles fading out, icon
  changes with a short fade, soft hover and fade-in for vertical tabs, a
  pulsing speaker while a tab plays sound.
- Address bar and toolbar: a rounded address field that lights up while
  typing, taller suggestions with the site's icon, a zoom sign when the page
  is not at its usual zoom, Reload and Stop fading into each other.
- The find bar, the repair bar, the full-screen notice and the tab preview
  fade in; the loading line starts soft; a finished download shows a tick.
- New tab page: up to 32 site tiles, sixteen per row on a wide window, lifting
  a little under the mouse.

## 1.1.2

- The "I.K.E. Cyber" theme is gone (the owner's choice): whoever used it
  starts with "Follow the system"; its settings and everything only it drew
  are removed; the other interface themes, the interface effects, the site
  tiles and the monthly counter stay.
- Twelve Slavic languages: Russian, Ukrainian, Belarusian, Bulgarian, Polish,
  Czech, Slovak, Slovenian, Croatian, Serbian (Cyrillic), Bosnian and
  Macedonian (made with AI; corrections welcome).
- "Engine" in Help → About is translated as the browser engine in German and
  Spanish.
- Updates itself from 1.1.1 and 1.1.0. Package `ike-browser-1.1.2-2`.

## 1.1.1

- Help → About tells which video and audio formats the system's engine can
  play (H.264, AAC, HEVC, VP9, AV1, Opus, MP3), asked once per session in a
  blank private page; I.K.E. ships no codec of its own.
- Help → About shows how many Chrome versions the engine is behind.
- Updates itself from 1.1.0.

## 1.1.0

- The "I.K.E. Cyber" theme (removed in 1.1.2): dark, one accent colour, cut
  corners, thin luminous lines, three tab shapes, suggested once on the new
  tab page and never imposed. "Follow the system" stays the default.
- Counter per month: the new tab page shows the trackers and ads blocked this
  month and last month; the total since installation can be shown instead.
- Site tiles on the new tab page: bookmarks, most visited sites (worked out on
  this computer) or none; a tile can be hidden without deleting the bookmark.
- Settings → New tab page: a page of its own for tiles, counter, clock,
  weather and background photo.
- Security: titles and addresses on the new tab page are escaped, only web
  addresses become tiles, and the page's answers are refused when they come
  from a website (with attack tests).

## 1.0.3

A review of the whole code and a security audit ([docs/review/](docs/review/README.md)).
No feature was removed and no setting changed its meaning.

Security:

- A page opened from a file can no longer read other files with scripts;
  pictures, video, style sheets, scripts and fonts next to it still load, and
  frames only from the page's own folder.
- Web pages cannot load I.K.E.'s own addresses (`ike:logo`, `ike:newtab`).
- A link that starts another application asks first, showing the exact
  address; a background tab starts nothing.
- "Cookies and site data" also removes local storage, databases and service
  workers (the rest of the data at the next start; the dialog says so).
- A second start hands its addresses over through a socket in the user's own
  runtime folder.
- A page's title can no longer add options or markup to a desktop
  notification.
- A copied password is marked secret for the clipboard manager and cleared
  after 45 seconds; exported passwords and the vault are readable only by
  the user from the first byte.
- The update channel, the self-update state and the version folder name are
  checked before use; test switches work only inside the test harness.
- Filter-list conditions are read by a small parser instead of `eval`.
- Help → About shows the engine's Chromium security patch level and warns when
  the sandbox is off.

Stability:

- An error in an interface handler is logged to `errors.log`, counted in
  Help → About, and the browser goes on.
- Closing I.K.E. during a background download no longer aborts.
- A fault inside the ad-blocking engine becomes a handled error (that request
  is not filtered by the engine; the other protections still apply).
- Settings of the wrong kind in `settings.json` fall back to the default.

Other:

- pyo3 0.23 → 0.30, which closes two published advisories (neither affected
  code I.K.E. uses).
- Applying the settings no longer reloads an unchanged filter engine.
- Unused code removed; every interface message is checked for a translation
  (`tools/check-lang.py`).

## 1.0.2

- Toolbar buttons can be moved reliably: a long press and drag, or the
  "Customise toolbar" mode, with a marker where the button lands; the
  arrangement is saved in every window, and "Reset to default layout" brings
  back the original.
- In a narrow window the buttons that do not fit are listed under a » button.
- Back, Forward and Home can really be hidden from "Toolbar buttons".
- New tab page: the user's own photo as background, with a veil to keep text
  readable; a copy is kept in I.K.E.'s data folder, never sent anywhere, and
  web pages cannot load it.
- Interface effects, all light (fading panels and menus, a gliding red on
  close buttons, a smooth loading line, a turning mark for slow tabs), off when
  the desktop asks for no animations and switchable in Settings → Appearance.
- Tooltips also show the keyboard shortcut; two English-only messages are
  translated.

## 1.0.1

- The logo, the application icon and the new tab page show "I.K.E"; the
  lettering is drawn as shapes from the Orbitron typeface (SIL Open Font
  License), so no font needs to be installed.
- The shield in the toolbar is about 18 % larger and sharp at every scale.
- Hovering a link no longer shows its address in a bar at the bottom, so the
  page no longer moves.
- The one-time import of the earlier installation is removed. A password vault
  never opened with I.K.E. 1.0.0 must be opened once with 1.0.0 before
  updating.
- Installed as a package (`sudo pacman -U …`), because it changes the icons;
  I.K.E. 1.0.0 announces it instead of updating itself.

## 1.0.0

First release of I.K.E. — Internet Kontrol Experience, for Arch Linux and
CachyOS.

- Privacy shield with five levels (Off, Compatibility, Balanced, Strict,
  Maximum), per-site levels and "Repair this site".
- I.K.E. AdBlock Engine (adblock-rust) with EasyList, EasyPrivacy, uBlock
  filters and regional lists, cosmetic filtering, uBlock Origin scriptlets and
  YouTube video-ad removal.
- Fingerprinting protection that changes per site and per session, including a
  common graphics-card model instead of the real one; the presented Chrome
  version follows the current stable release automatically.
- Password vault (AES-256-GCM), passkeys and security keys, user scripts with
  per-script permissions, containers, workspaces, tab groups, split view,
  vertical tabs, watched pages, site resources, Widevine installed on request.
- KDE Plasma integration: media controls, downloads, KRunner, KDE Connect.
- Interface themes, icon sets and eight languages.
- Signed self-update from GitHub releases with automatic roll-back.
- Daily automatic check of the bundled components, with a tested candidate
  release prepared on GitHub Actions for the owner to approve.
- At the first start, the settings, bookmarks, history, passwords, cookies and
  user scripts of the earlier installation are imported; the old folders are
  removed once I.K.E. has started correctly.
