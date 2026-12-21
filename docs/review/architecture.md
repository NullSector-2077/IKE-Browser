# Architecture

How I.K.E. 1.1.33 is built: its processes, its parts and the places where
outside data enters the browser. Checked against the code of 1.1.33
(`launcher/`, `ike_boot.py`, `ike/`, `ike-adblock/`, `PKGBUILD`).

## Processes

```
ike-browser (C launcher, /usr/bin)
  └─ python3 ike_boot.py           chooses the copy to run (package or a verified self-update)
       └─ ike.app.main()           one Qt application: windows, settings, protections,
            │                      and Qt WebEngine's network service
            ├─ QtWebEngineProcess  one renderer per site (Chromium, sandboxed, site isolation)
            ├─ QtWebEngineProcess  GPU process
            └─ QtWebEngineProcess  other utility processes of the engine (audio and the like)
```

- The launcher (`launcher/ike-browser.c`) only starts the system's `python3`
  with `ike_boot.py` from `/usr/lib/ike-browser` (or `IKE_LIBDIR`).
- `ike_boot.py` picks the newest copy of the program whose signature and
  hashes were verified (the user's data folder) or the packaged one, and
  rolls back an update that fails to start. A self-update never replaces
  `ike_boot.py` itself: changes to it reach users with the next package.
- The browser process is Python (PyQt6). Web content never runs in it:
  pages run in Chromium's renderer processes, inside Chromium's sandbox
  (namespaces and seccomp-bpf), one site per process (`--site-per-process`,
  which Qt leaves off and I.K.E. turns on). Qt WebEngine runs the network
  service inside the browser process; that is Qt's design and I.K.E. cannot
  change it (docs/SECURITY.md, F9).
- I.K.E. does not switch the sandbox off. It refuses to start as
  administrator (root), where Chromium cannot use the sandbox, unless the user
  asks for it at their own risk; Help → About says when the sandbox is off.
- The web engine is the system's `qt6-webengine` (Chromium 140 with backported
  security fixes), updated by Arch Linux, not shipped by I.K.E. The engine
  chooses its own graphics path; I.K.E. forces no GPU switch.

## Parts of the program

| Part | Files | Role |
|---|---|---|
| Start | `launcher/ike-browser.c`, `ike_boot.py`, `ike/app.py` | Start Python, choose the copy, build the engine's command line (site isolation, `--lang`, the privacy switches), one instance per user and profile, keep running after an error in a handler |
| Settings and profiles | `ike/config.py`, `ike/i18n.py`, `ike/osinfo.py`, `ike/background.py`, `ike/sitedata.py` | Settings (JSON, kinds checked on reading), profiles, translations, folders, background threads, removal of site data at the next start |
| Windows | `ike/window.py` and its parts (`ike/window*.py`), `ike/features.py`, `ike/menus.py`, `ike/toolbar.py`, `ike/tabs.py`, `ike/urlbar.py`, `ike/dialogs.py`, Settings (`ike/settings*.py`), `ike/polish.py`, `ike/uistyle.py`, `ike/cyberstyle.py`, `ike/effects.py`, `ike/motion.py`, `ike/cardlight.py`, `ike/themes.py`, `ike/icons.py`, the panels (`shieldpanel.py`, `downloadpanel.py`, `zoompanel.py`, `darkenginepanel.py`, `translatepanel.py`, `cleanpanel.py`, `siteinfo.py`) and the smaller widgets | The interface: Qt Widgets with the system's style and colours; menus described in one place (`menus.py`); the toolbar layout stored once for every window (`toolbar.py`) |
| Pages | `ike/webview.py`, `ike/contextmenu.py`, `ike/errorpage.py`, `ike/newtab.py`, `ike/newtabbg.py`, `ike/printpreview.py`, `ike/screenshot.py` | `QWebEnginePage` / `QWebEngineView`: navigation rules, permissions, certificate errors, new windows, I.K.E.'s own pages |
| Protection | `ike/shields.py`, `ike/blocker.py`, `ike/scriptlets.py`, `ike/debounce.py`, `ike/bounce.py`, `ike/doh.py`, `ike/chromever.py`, `ike/fontallow.py`, `ike/fontcheck.py`, `ike/timezone.py`, `ike/lookalike.py`, `ike/securebar.py`, `ike/safedownload.py`, `ike/quietperms.py`, `ike/repair.py`, `ike/incompat.py`, `ike/interference.py`, `ike/advisory.py` | The request interceptor and cookie filter, the protection levels, the identity presented to sites, encrypted DNS for I.K.E.'s own requests, the `ike:` scheme, "Repair this site" and its diagnosis, warnings |
| Page scripts | `ike/resources/fingerprint.js`, `consent.js`, `mediahook.js`, `videoads.js`, `videorelay.js`, `passwords.js`, `userscript.js`, `reader.js`, `ubo-scriptlets.json` | Scripts I.K.E. puts into pages: anti-fingerprinting (pages, frames and the workers it can reach), cookie banners, media controls, video ads, the login menu's bridge, user scripts, reader mode, uBlock Origin's scriptlets |
| Filter engine | `ike-adblock/src/lib.rs` → `vendor/adblock/ike_adblock.abi3.so` | adblock-rust behind a PyO3 module (stable ABI), built by the PKGBUILD; `vendor/adblock/__init__.py` falls back to basic domain blocking if the module cannot be loaded |
| Dark mode for pages | `ike/darkengine.py`, `ike/darkfixes.py`, `ike/darklists.py` | The I.K.E. Dark Engine with Dark Reader's site lists, kept up to date by I.K.E. itself (docs/DARK-ENGINE.md) |
| Data | `ike/storage.py`, `ike/passwords.py`, `ike/vaultlock.py`, `ike/breach.py`, `ike/favicons.py`, `ike/importer.py` | History, bookmarks and downloads (SQLite), the encrypted vault and its lock, the optional breach check, import and backup |
| Extras | `ike/userscripts.py`, `ike/extensions.py`, `ike/ikeextensions.py`, `ike/watcher.py`, `ike/resources.py`, `ike/weather.py`, `ike/drm.py`, `ike/translate.py`, `ike/spelling.py`, `ike/mediacheck.py`, `ike/battery.py` | User scripts, Chrome extensions, I.K.E. extensions, page watcher, per-site resources, weather, Widevine, translation, spelling, battery saver |
| Desktop | `ike/plasma.py`, `ike/desktopbus.py`, `ike/handoff.py`, `ike/mailto.py`, `ike/desktopicons.py`, `ike/gestures.py` | Media controls, KRunner, notifications, KDE Connect over D-Bus, files and links handed to desktop apps, touchpad gestures |
| Update | `ike/updater.py`, `tools/make-release.py`, `tools/publish.py` | Daily check, Ed25519 signature of the manifest, SHA-256 of what it names, staged install, roll-back; signing happens only on the owner's PC (docs/UPDATES.md) |

## Trust boundaries

1. **Web content → browser process.** The ways in: the request interceptor
   and cookie filter (addresses, headers, request types), the `ike:` scheme
   handler (it serves only requests I.K.E. itself started; internal actions
   need a per-session key), console messages used by user scripts and reader
   mode (each guarded by a secret token), QWebChannel in an isolated world
   for the login menu, titles and addresses shown in the interface and handed
   to the desktop (notifications, media controls), downloads, and permission
   requests.
2. **Remote lists → browser process.** Filter lists, scriptlet rules and Dark
   Reader's site lists are remote text. Filter lists are parsed by
   adblock-rust (Rust, memory safe) and by `ike/scriptlets.py`; selectors and
   scriptlet arguments are checked and escaped before they reach a page; list
   conditions (`!#if`) are read by a small parser, never by `eval`.
3. **Update server → program.** Only files whose manifest is signed with the
   owner's Ed25519 key (public key in the package) and whose SHA-256 matches
   are run; an older version, a manifest of another channel or an expired one
   is refused. The private key is never in the repository, in a package or on
   GitHub Actions.
4. **Local files and other local users.** The profile lives in the user's own
   folders; the vault is encrypted (scrypt and AES-GCM) and locks itself;
   the socket of the running instance is in the user's runtime folder with
   owner-only access; pages opened from files cannot read other files.
5. **Python ↔ Rust.** The module takes strings and returns strings and small
   objects. No pointers cross the boundary, the module has no `unsafe` code
   of its own, and a panic is caught at every entry (`catch_unwind`,
   `panic = "unwind"`) and becomes a Python error: a fault of the engine
   never ends the browser.

## Notes for later work

- `ike/window.py` and `ike/dialogs.py` were split by area in 1.2.1 (the
  window's parts in `ike/window*.py`, Settings' pages in `ike/settings*.py`;
  docs/review/code-order.md). `ike/polish.py` (2,600 lines), `ike/app.py`
  (2,550) and `ike/shields.py` (2,350) still carry a lot; if one is split,
  one pull request per file, no change of behaviour, the existing tests as
  the safety net.
- New code is written as small modules with a narrow surface and their own
  tests (the panels, `menus.py`, `toolbar.py`, `background.py`).
- The toolbar moves a button only once, when the mouse is released:
  `QToolBar` creates a new widget each time an action is inserted, so
  rearranging during the drag destroys the widget that receives the mouse
  events (the cause of the unreliable drag of 1.0.0).
- Background work uses `QThread` objects started through `ike/background.py`,
  which lets them finish or detaches them when the browser closes.
