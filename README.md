# I.K.E. — Internet Kontrol Experience

<img src="data/icons/ike-browser.svg" width="112" height="112" alt="I.K.E.">

A light, independent web browser for Arch Linux focused on privacy: no
telemetry, no accounts, no sponsored content, with ad blocking and
fingerprinting protection built in.

The interface, protections, password manager and updater are I.K.E.'s own code
(Python + Qt). Pages are rendered by Qt WebEngine, the Chromium engine,
provided and kept up to date by Arch Linux. I.K.E. is made for KDE Plasma on
Arch Linux and CachyOS and works on the other Arch-based desktops.

**Version 1.1.33** - see [CHANGELOG.md](CHANGELOG.md).

What is marked *(1.1.33)* below is already in this repository and comes
with the next release.

## Install (Arch Linux, CachyOS)

Install a ready-made package from the
[releases page](https://github.com/NullSector-2077/IKE-Browser/releases):

```bash
sudo pacman -U ike-browser-1.1.33-1-x86_64.pkg.tar.zst
```

or build it from a clone of this repository:

```bash
git clone https://github.com/NullSector-2077/IKE-Browser.git
cd IKE-Browser
makepkg -si
```

Pacman installs the dependencies, Qt WebEngine included, and keeps them updated
with the rest of the system. Start I.K.E. from the application menu or with
`ike-browser`. To remove it: `sudo pacman -R ike-browser`.

Personal data lives in `~/.config/ike-browser`, `~/.local/share/ike-browser`
and `~/.cache/ike-browser`, and is kept when the package is removed. Extra
profiles: `ike-browser --profile NAME`.

## Features

**Protection**
- **The shield**, inside the address bar at its end: an octagon with the
  letter of the level in its own colour (C yellow, B green, K the light blue of
  the logo's K, M pink; a white X when protection is off for the site), and
  before it the number of ads and scripts blocked on the page, in the logo's
  lettering (from 1000 on "1k", "2k"...), with a "+N" that rises when more are
  blocked; the octagon never moves as the number grows (1.1.33). Five levels — Off,
  Compatibility, Balanced (the default), Kontrol (called Strict up to 1.1.28),
  Maximum — for every site or for one site. A click opens its panel:
  - the site, a button that turns every protection on or off for it, and how
    many trackers and ads were blocked on the page, kind by kind (ads and
    trackers, scripts, cross-site cookies, HTTPS upgrades, tracking parameters
    removed);
  - the level for this site, with what it does, and the default for all sites;
  - "Repair this site…" (and "Undo the repair");
  - "Advanced controls": ads and trackers blocked or allowed, cookies (as the
    level sets them, cross-site blocked, all blocked, all allowed), and
    switches for fingerprinting protection, HTTPS, blocking the site's scripts
    and dark mode on this site; the site's permissions, with a button that
    resets them;
  - the switches "Protected time zone" and "Common English language", each
    explained by its ⓘ;
  - "Protection settings…".
- Content blocking with EasyList, EasyPrivacy, uBlock filters, the Malicious
  URL Blocklist, the Phishing URL Blocklist (pages that imitate a bank, a shop
  or a mail service to steal passwords; *1.1.33*) and EasyList Italy (any other list by its address), network
  and cosmetic filters, your own filters. Lists update daily. YouTube video ads
  are removed by the lists' scriptlets; an ad that still starts is muted,
  hidden and skipped.
- **Same site, free way**: at Compatibility and Balanced (the default), a
  site's own requests are not checked against the filter lists: fewer broken sites, while other companies' ads and trackers
  stay blocked; ads served from the site's own domain are only hidden. Kontrol
  and Maximum check every request; YouTube is always checked.
- Cookie banners refused and hidden automatically.
- Fingerprinting protection (from Balanced, the default): canvas, WebGL, audio
  and the number of CPU cores change from site to site and from session to
  session, so that Cover Your Tracks reports "a randomized fingerprint"; a
  common network speed, and `window.chrome` and the permission answers shaped
  as Chrome's. At Balanced also the plugins, the WebGL extensions and the
  graphics card (a common model of the same maker chosen per site instead of
  the exact one). Kontrol and Maximum give everyone the same values instead:
  one WebGL identity (no card name, a fixed list of extensions, fixed limits
  never above the real ones), Chrome's own PDF plugins in an order of the
  site's own, a common screen, fonts, memory and voices, generic Client Hints
  and no WebGPU; their canvas noise is only where a drawing has edges (never
  in plain colours); a worker a page's script makes gets the same
  protection. The site's own background workers (service workers, shared
  workers, workers from its files: WhatsApp and Telegram need them) run at
  Kontrol and Maximum, and the shield counts them and says so in one quiet
  line, with "Block them on this site"; they stay out on a page of one of
  I.K.E.'s safety warnings (a page of the malware and phishing lists opened
  anyway, a lookalike site...). Maximum also tells sites English only, with
  dates and numbers written the American way.
- The shield's octagon says what I.K.E. found on the page in front (1.1.32):
  a short green run when the page loaded well with nothing to say (it does
  not prove the site is safe), slow yellow pulses when a protection may stop
  a feature of the site, orange ones when it may stop something essential
  ("Repair this site" in the shield turns off only the probable cause, for
  that site), red ones while one of I.K.E.'s safety warnings is in effect.
  The words are in its tooltip and in the shield panel; nothing is turned
  off by itself.
- The engine's advertising measurement (Attribution Reporting, Topics) is
  off; WebRTC does not show your local IP addresses (Settings → Privacy);
  HTTP/3 is on, as in Chrome, and connections are kept apart for each site.
- **Protected time zone** (the shield, off by default): every site sees the
  time zone UTC, in pages, frames and every kind of worker alike; I.K.E.'s
  own menus and its new tab clock keep yours. Some sites will show wrong
  times; it applies after a restart.
- **Skip the tracker's stop** (from Balanced, with "Remove tracking parameters from links" on): a link that only passes
  through a tracker with the real address written inside it (newsletters, shops' affiliate links, some ad
  networks) opens that address at once, so the tracker never sees the click; Google's AMP copies of
  articles open on the publisher's own site. The links are those of Brave's public list (MPL-2.0, kept up to
  date by the daily maintenance); only web addresses, never one of this computer or the home network,
  never a sign-in or payment service, and never the stops that also check the destination for safety
  (Facebook, Instagram, Steam, Google's and YouTube's own redirects). "Repair this site" turns it off for
  a site together with its tracking parameter cleaning.
- **Bounce tracking** (on by default): a site you only pass through, because
  a link redirected you there and on at once, loses its cookies and stored
  data half a minute later. Sites you used in the last 45 days, have open or
  bookmarked, sign-in and payment services and sites you allowed in the
  shield are never touched.
- Sites see Chrome on Linux with the version of I.K.E.'s own engine: header,
  client hints and JavaScript agree (at Kontrol and Maximum only its major
  number, today 140.0.0.0, in pages, workers and request headers), with the
  engine's own brand list (Chromium) and no kernel version, the same in every
  kind of worker. One
  exception, on by default: Google's sites (and a Google sign-in inside another
  site) see a current Firefox, because Google refuses sign-in from Qt
  WebEngine's Chromium; the protections stay on there (Settings → Protection).
- Automatic HTTPS, optional encrypted DNS (DNS over HTTPS, off by default),
  third-party cookies blocked from Balanced up, reduced referrer, Global
  Privacy Control.
- Every site in its own sandboxed process; public pages kept away from the
  router and the home network (also through public names that point there,
  checked by the engine on the real address; WebSockets excepted); signed updates that expire after 180 days and arrive in
  stages. What is protected and what is not: [docs/SECURITY.md](docs/SECURITY.md).
- **Sosia (lookalike warning)**: when an address imitates a famous site
  ("paypa1.com", a Cyrillic letter in "pаypal", "paypal.com.login.xyz"), a bar
  above the page says so. Checked on this computer only, never blocking; the
  famous sites themselves are never flagged (tested against more than 10,000
  real addresses without a false alarm), and any site can be marked as fine.
- **Repair this site**: when a page does not work, the shield finds the
  protection that breaks it and turns off only that one, for that site only.
- **Safer downloads**: a program or a script (AppImage, `.run`, `.sh`, `.exe`,
  `.msi`, `.deb`, `.rpm`, `.jar`, `.py`, `.bat`, `.cmd`, `.ps1`, `.desktop`)
  from a site on the protection lists or from a site you never visited before
  asks first; a file over plain http from an https page is stopped. "Cancel"
  is the default, "Download anyway" is at your own risk. Nothing is asked of
  the network.
- **The broom** ("Clear this site's data") shows what the site keeps before
  anything goes: its cookies, the data it stored, its cache, the cookies of the
  other sites its page loaded, the permissions you gave it, each with a switch
  and its count; "Clear" deletes what is on and says what went. A switch cleans
  the site by itself when its last tab is closed.
- **Common English language** (the shield, off by default): sites are told
  American English, the most common language, at every level; I.K.E.'s own
  menus keep yours. Fully after a restart.
- Bars above the page when something is not safe, each with its own way on: a
  site that could not be reached over HTTPS ("Continue without protection"),
  a public page that asks for the home network ("Allow for this site"), a page
  on the protection lists ("Continue anyway").

**Browsing**
- Horizontal or vertical tabs (vertical ones also with only their icons), tab groups, workspaces, containers with separate
  cookies, split view, suspension of inactive tabs, private windows, profiles.
- Bookmarks bar; bookmarks that do not fit are listed under a double-arrow
  button at its end.
- Password vault (AES-256-GCM, scrypt key), offered in a menu when you click
  into a form of the page (not inside embedded frames), generator, CSV import
  and export; passkeys on FIDO2 security keys. The vault locks itself after
  15 minutes without using I.K.E. (or 5, 30, 60, never) and when the screen
  locks or the computer sleeps *(1.1.33)*.
- Spell checking while typing, with Hunspell's dictionaries on this computer
  (install the `hunspell-*` package of your language, e.g. `hunspell-it`)
  *(1.1.33)*.
- The history kept always (the default) or only for 1, 3, 6 months, 1 or 2
  years (Settings → Privacy). Print preview before printing *(1.1.33)*:
  the sheets exactly as they come out, with the paper, orientation, margins,
  pages and copies beside them (QtPdf, Arch's `python-pyqt6-pdf`, which the
  package brings).
- User scripts (Greasemonkey / Tampermonkey / Violentmonkey style), installed
  from a file, an address or by opening a `.user.js` link, updated daily. Each
  script gets only the functions its `@grant` lines ask for and reaches only
  the sites its `@connect` lines allow (any public site when it has none);
  your home network only when named.
- Import of bookmarks and history from Firefox and Chromium-based browsers
  (passwords through CSV), local backup and restore,
  download manager, PDF viewer, reader mode, picture-in-picture, translation
  through an external service (the Translate button beside the address bar:
  whole pages through Google Translate, Yandex Translate or an address you
  choose, a selected text through DeepL, Google or Lingva, sites always
  translated if you want), site permissions.
- Email links written with the web mail you choose (Gmail, Outlook.com, Proton
  Mail, Yahoo Mail) or with the computer's mail program; I.K.E. can also take
  the email links of other programs.
- Page dark mode with the I.K.E. Dark Engine (I.K.E.'s own, since 1.1.28; the
  only one since 1.1.30: Dark Reader's colours at about half its cost, sites
  that are dark already left alone, Dark Reader's lists for single sites), or
  with the engine's own dark mode, which is much lighter
  ([docs/review/tests-and-performance.md](docs/review/tests-and-performance.md)).
  The toolbar's Dark mode button (a moon when on, a sun when off) opens the
  "I.K.E. Dark Engine" panel: on or off, on or off for this site, four styles
  (Graphite, Midnight, Warm, Nordic), background depth, text brightness and
  dimmed pictures (seen on the page while the slider moves), finding sites
  that are dark already, and Reset.
- The toolbar's Zoom button opens a panel (− and +, a slider, actual size,
  the default zoom); the Downloads button (Ctrl+J) a list of the downloads
  with pause and resume, speed and time left, retry, the downloads stopped
  by I.K.E.'s checks and why; the last 50 are kept across restarts (never a
  private window's), and clearing the history clears them.
- "Bookmark this page" sits right after the address bar, filled when the
  page is bookmarked.
- Zoom kept for each site; videos and sounds that may not start by themselves
  (all sites, or one); the lock in the address bar opens the site's panel
  (connection, permissions, cookies, protection, zoom, autoplay).
- Command bar (F2): menu commands, open tabs, bookmarks, history and settings in
  one search. Optional mouse gestures (off by default; for the touchpad see
  Appearance).
- **I.K.E. extensions** (☰ → I.K.E. extensions, or Settings → I.K.E.
  extensions): the features that come with I.K.E., each with its own on/off
  switch (user scripts, page dark mode, skipping video ads, cookie banners,
  passwords, page watcher, split view, floating video, translation,
  containers, site resources, weather, command bar, Plasma integration), and
  two that are off until you choose them: automatic scrolling with the middle
  button, and opening the selected text with the middle button. They are
  listed under five headings: Privacy and security, Browsing and appearance,
  Audio and video, Productivity, System and resources.
- I.K.E.'s own pages for sites that cannot be reached, with "Try again".
- A short welcome at the first start, shown once: the language, how much
  I.K.E. blocks, the search engine and, if you want, I.K.E. as the default
  browser ("Skip" keeps everything as it is).
- DRM video (Widevine) installed on request into I.K.E.'s own folder
  (Settings); Help → About shows which video and audio formats the engine
  plays.
- Quiet permission questions (on by default; Settings → Site permissions): a site
  asking for notifications, the location, the camera or the microphone shows
  a small sign in the address bar; a click answers. Notifications asked for
  without a click on the page are refused at once (not remembered).
- An optional check of saved passwords against known data breaches (Have I
  Been Pwned, off by default; the Passwords window): only the first 5
  characters of the password's SHA-1 fingerprint leave the computer.
- Battery saver (off by default; Settings → System): on battery, background
  tabs pause after a minute and the interface's animations and tab pictures
  stop. It listens to UPower, nothing is polled.
- Reader mode with light, sepia or dark and the text size of your choice.
- Free choice of search engines (Startpage by default since 1.1.19: the old default, DuckDuckGo, becomes Startpage once; another engine chosen is kept), suggestions, keywords; the
  engine in use right after the lock and in the new tab page, a click to change it.
- New tab page with a clock and, for a city you choose, the weather (with a
  discreet row of details: felt temperature, wind, humidity, pressure, chance
  of precipitation; units of your choice: °C or °F, wind in km/h, mph, m/s or
  knots, pressure in hPa, mbar, inHg or mmHg); tiles of
  your bookmarks or of the sites you visit most (up to 32, sixteen per row on
  a wide window), an "Add" tile for a site of your choice and tiles you can
  hide; the trackers and ads blocked this month, its figures in the logo's
  lettering; I.K.E.'s own photo of the Earth as its background, or your own
  photo (kept on the computer, never uploaded), or none.
- A greeting and short friendly messages on the new tab page (I.K.E.'s own
  "thoughts", written letter by letter, tips and curious facts), worked out in the
  page itself; to avoid repeating itself, I.K.E. keeps in its own settings only
  the dates of the first and last visit of the new tab page, the days of use, the
  streak, the usual hour, the version last seen and the messages shown lately
  (never a site, an address or your history), nothing leaves your computer, and
  all of it is off with the switch in Settings → New tab page. Holidays are
  greeted only for the traditions you choose there (none at first).
- Toolbar buttons shown, hidden and moved to either side of the address bar
  ("Customise toolbar", or a long press on a button); Back, Forward, Reload and
  Home keep their place at the start, the shield its place inside the address
  bar, at its end, and "Bookmark this page" right after it. At first the
  toolbar has Dark mode, Private window, the broom ("Clear this site's
  data"), Screenshot (the visible part, Ctrl+Shift+S, the whole page or a
  selected area), Split view, Downloads and Reader mode. In a narrow window the
  buttons that do not fit are listed under a double-arrow button. Buttons you
  can add (off at first): Floating video, Zoom, Manage bookmarks, Print or
  save as PDF, Send to device (KDE Connect) and Site resources. Held Ctrl or
  Alt shows each button's key.
- The ☰ menu: new tab, window and private window, then eleven categories (Tabs
  and windows, Web page, Edit, File and downloads, Audio and video, Bookmarks
  and history, Privacy and security, Browser appearance, I.K.E. extensions,
  Performance and tools, Backup and restore), Settings, Help, About and Quit;
  never more than two levels. The menu bar: File, Edit, Tabs, Page, View,
  History, Bookmarks, Privacy, Extensions, Tools, Help; both are described in
  one place (`ike/menus.py`). Settings: 14 pages in four areas (Basics,
  Appearance and browsing, Privacy and security, System and extensions), with
  a search field that finds an option by its name or its explanation, in any
  language.
- One look for every menu: Breeze's on Plasma; with another widget style
  I.K.E. draws them in the same way (rounded, a light shadow, the icons, texts
  and shortcuts each on one line). History lists the last pages under Today,
  Yesterday, This week and Earlier with their site, and "Clear recent
  history…" deletes only the pages of the last hour, of today or all of them.
- **Site resources** (Shift+Esc): memory, CPU and network of each open site,
  with optional limits that suspend or freeze greedy background tabs.
- **Watched pages**: right-click a page, or a part of it such as a price, to be
  notified when it changes.

**Desktop integration** (through D-Bus; nothing to install)
- Media controls: the tab playing sound appears in Plasma's media widget and on
  the lock screen and answers the media keys, next and previous included where
  the site offers them; players embedded in a page (a video inside an article)
  too (also on GNOME and other desktops).
- Downloads in Plasma's notifications ("Open" and "Open Containing Folder"
  when done) and as progress on I.K.E.'s icon in the task manager; open tabs
  and bookmarks in KRunner, with "Mute", "Unmute" and "Close tab"; "Send to
  device" to a phone paired with KDE Connect.
- Files, folders and links go to the desktop through the XDG desktop portal
  (xdg-utils is not used): a download opens with the app the desktop chose
  for it, "Show in folder" selects it in Dolphin or the file manager. With no
  portal running, the desktop's own opener does it when it is there
  (kioclient, gio, exo-open). Only where the desktop has the app: "Open with
  Okular" for a PDF, "Open image in Gwenview", archives in Ark, "Add to
  calendar" for `.ics` files, the page's code in Kate (on other desktops their
  PDF reader, image viewer, archive manager, calendar and text editor).
- Settings → "Make I.K.E. the default browser" writes `~/.config/mimeapps.list`
  as the XDG specification says, keeping every other entry.

**Appearance and languages**
- Follows the system theme by default; icon themes installed on the computer or
  the bundled I.K.E., Lucide, Phosphor, Phosphor Bold and Breeze (KDE's own
  icons, there even where KDE's icon theme is not installed) sets; light or
  dark interface.
- Other interface themes: five ready-made ones (I.K.E., Night, Paper, Forest,
  High contrast) and your own, with your choice of background, text, accent,
  toolbar and tab colours and of the font family and size.
- A modern finish in the theme's own colours: a line under the current tab
  that glides to the next one, long tab titles that fade out instead of
  ending in "…", suggestions with the sites' icons, a zoom sign in the
  address field, a light tint of the site's colour on the toolbar, a dot on
  background tabs not seen yet, a picture of a tab when the mouse rests on it.
- The address of the link under the mouse in a small box at the page's
  corner (the page never moves); short messages in Plasma's style; a file that
  starts downloading flies to the Downloads button, which shows a ring while
  it downloads; no white flash between pages *(1.1.33)*.
- Touchpad: two fingers swipe back and forward, with an arrow that shows the
  swipe coming, and a pinch zooms.
- Light interface effects (short fades, a loading mark on tabs, icons and bars
  that fade in, a speaker that pulses while a tab plays sound) that follow the
  desktop's reduced-motion setting and can be switched off.
- English, Italian, Spanish, French, German, Portuguese, Chinese (Simplified),
  Japanese, Russian, Ukrainian, Belarusian, Bulgarian, Polish, Czech, Slovak,
  Slovenian, Croatian, Serbian (Cyrillic), Bosnian and Macedonian included,
  and since 1.1.20 forty more: Dutch, Swedish, Danish, Norwegian (Bokmål),
  Finnish, Icelandic, Greek, Hungarian, Romanian, Turkish, Estonian,
  Lithuanian, Latvian, Catalan, Galician, Basque, Albanian, Afrikaans,
  Swahili, Filipino, Korean, Indonesian, Malay, Vietnamese, Thai, Hindi,
  Bengali, Marathi, Nepali, Tamil, Telugu, Georgian, Armenian, Azerbaijani,
  Kazakh, Uzbek, Arabic, Hebrew, Persian and Urdu (these four from right to
  left: the whole interface turns). Chinese, Japanese and Korean need a CJK
  font such as `noto-fonts-cjk`; the other scripts need `noto-fonts` (on most
  desktops already). The translations after Italian were made with AI and
  checked automatically (every text, placeholders, shortcuts, the right
  script), not yet by native speakers: corrections are welcome.

## External services

I.K.E. has no servers of its own and sends no telemetry. It contacts only:

| Service | When | What is sent |
|---|---|---|
| Filter list sites (easylist.to, ublockorigin.github.io, malware-filter.gitlab.io, …) | once a day; urgent-fix lists every few hours | a plain download of the list |
| Dark Reader's lists on GitHub (raw.githubusercontent.com/darkreader/darkreader) | once a day, if automatic updates are on (since 1.1.27) | a plain download of its three list files (site fixes, sites dark already, dark theme hints), checked before use; nothing about you |
| Google's Chrome version list (versionhistory.googleapis.com) | about once a day, also when I.K.E. updates are off | a plain request (User-Agent "I.K.E. version check"), no personal data; used only to show in Help → About how far behind the system's engine is and to warn when its security fixes are three Chrome versions behind; never for what sites are told |
| The search engine you chose | when you search; suggestions while typing, if on | what you type in the address bar |
| The sites of the installed search engines | once per engine, until its icon is known | a plain request for the site's icon (favicon.ico), nothing else |
| Encrypted DNS provider | only if you turn DNS over HTTPS on | the names of the sites you visit |
| Google Translate, Yandex Translate or the address you set (the Translate panel's service) | only when you translate a page, or open a page of a site you chose to have always translated (never in a private window) | the address of the page |
| DeepL, Google Translate or Lingva (lingva.ml) | only when you choose one of them for a selected text | the text you selected (at most 3000 characters), in a new tab |
| Google's update service for Chrome components (update.googleapis.com), then Google's download servers (dl.google.com, *.gvt1.com) | only if you ask I.K.E. to install Widevine or to check for a newer one | one request that says only "a Chromium on x64 Linux, engine version N, wants the Widevine component" (as if none were installed; no cookies, no user or installation id, no other component), then a plain download of the package it names; the old dl.google.com/widevine-cdm/ folder only if that offers nothing |
| Open-Meteo (open-meteo.com), free, no account, no key | weather on the new tab page, only after you choose a city | finding the city: its name, once; then only the city's coordinates (rounded) asking for the current temperature, weather, wind (speed and direction), felt temperature, humidity, pressure and chance of precipitation (one request), at most every 30 minutes and only when a new tab is open. Your location is never asked. Can be switched off in Settings → New tab page |
| The pages you chose to watch | at the interval you chose, only while I.K.E. is open | a normal page load, like a private window: without your cookies |
| The sites of your user scripts | once a day, if automatic updates are on | a plain download of each script |
| GitHub (github.com and its download servers) | once a day, unless I.K.E. updates are off | a plain download of the latest release's signed manifest, and of the update when you install it |
| Chrome Web Store (chromewebstore.google.com, clients2.google.com) | only if you install an experimental Chrome extension | the extension's id; the package is downloaded |
| Have I Been Pwned's password range service (api.pwnedpasswords.com), free, no account | only if you turn the breach check on (Passwords window), when a password is saved or filled in, once per password and session | the first 5 hexadecimal characters of the password's SHA-1 fingerprint, with the padding header (every answer about the same size); the comparison is made on your computer |

The project's own checks run in GitHub Actions only, never in the browser
and never with anything about its users ([docs/MAINTENANCE.md](docs/MAINTENANCE.md)):

| Service | When | What is sent |
|---|---|---|
| crates.io, PyPI, registry.npmjs.org, github.com, archlinux.org | the daily component check and candidate | plain requests for the newest versions of the components (no account, no key) |
| The OSV vulnerability database (api.osv.dev), free, no account | the daily component check | the name and version of each Python test package, npm package and GitHub Action the project uses, to read their known vulnerabilities |
| Arch Linux's security tracker (security.archlinux.org) | the daily component check | a plain download of its list of advisories (`/issues/all.json`), compared with the Arch packages I.K.E. depends on |
| RustSec's advisory database (github.com/rustsec) | every day and on every pull request (cargo-deny) | a plain download of the database |
| Arch Linux's package mirror (geo.mirror.pkgbuild.com) | the daily component check | a plain download of the core and extra package databases, to compare every package of I.K.E.'s Arch dependency closure with what arch.yml tested |
| The release lists of the tools the workflows pin (github.com tags, raw.githubusercontent.com/actions/python-versions, nodejs.org/dist, static.rust-lang.org) | the daily maintenance (tools/ci-pins.py) | plain requests for the newest release of each pinned action and tool (no account, no key) |
| The automatic fix's free AI providers (Google Gemini, Groq, Z.AI, OpenRouter) | only when a check fails | the failure and the code around it (the repository is public) |

## Updates

- Filter lists update themselves daily; the presented Chrome version is the
  web engine's own, so it changes when the system's `qt6-webengine` does.
- The web engine updates with the system (`sudo pacman -Syu`). When a
  security problem of the engine is published and fixed in a newer version,
  the signed update information I.K.E. already reads once a day can say so,
  and I.K.E. shows "Update the system" with that command (no other request).
- I.K.E. itself updates by itself from the latest GitHub release, signed with
  the project's key and checked before use, the AdBlock engine included
  (Settings → Updates: automatic by default, or ask, or off at your own risk);
  see [docs/UPDATES.md](docs/UPDATES.md).
- Dark Reader's lists (its fixes for single sites, the sites that are dark
  already, the hints of a site's own dark theme) are fetched by the browser
  itself once a day, like the filter lists, and checked before use (1.1.27):
  a change of the lists no longer makes a new version of I.K.E.
- The components inside I.K.E. — the AdBlock engine, the uBlock Origin
  scriptlets, Brave's debounce list and KDE's Breeze icons — are checked for
  new versions every day by GitHub Actions (and the engine's Rust crates
  against known vulnerabilities), which prepares a tested candidate release;
  it is merged once its tests are green, then signed and published by the
  owner (Dark Reader's lists are checked too, but the browser fetches them
  itself)
  ([docs/MAINTENANCE.md](docs/MAINTENANCE.md)).

## Repository layout

| Path | Contents |
|---|---|
| `ike/` | the browser (Python package) and its resources |
| `ike_boot.py` | start-up script |
| `ike-adblock/` | I.K.E. AdBlock Engine: Rust module around adblock-rust |
| `vendor/adblock/` | loader for the engine module |
| `launcher/` | the `/usr/bin/ike-browser` launcher (C) |
| `data/` | desktop entry, icons, update channel configuration |
| `docs/` | building, updates, maintenance, security, translating, testing, third-party components, the Dark Engine (`DARK-ENGINE.md`), reviews (`review/`) and the automatic maintenance (`automat/`) |
| `licenses/` | licences of bundled third-party components |
| `tools/` | release and maintenance scripts |
| `tests/` | automatic tests (pytest) |

See [docs/BUILDING.md](docs/BUILDING.md) to build or run from source, and
[ROADMAP.md](ROADMAP.md) for planned work.

## Built with

I.K.E. stands on the work of these projects, each under its own licence:

| Project | What it does in I.K.E. | Licence |
|---|---|---|
| [adblock-rust](https://github.com/brave/adblock-rust) by Brave Software | the filter engine of the content blocker | MPL-2.0 |
| [Brave's debounce list](https://github.com/brave/adblock-lists) by Brave Software | the links whose tracker's stop I.K.E. skips, and Google's AMP copies | MPL-2.0 |
| Rust libraries of the AdBlock engine (listed in [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md)) | compiled into the engine | MIT / Apache-2.0 / MPL-2.0 / Unicode-3.0 / Unlicense |
| [uBlock Origin](https://github.com/gorhill/uBlock) by Raymond Hill and contributors | scriptlets and filter lists | GPL-3.0 |
| [EasyList, EasyPrivacy, EasyList Italy](https://easylist.to/) by The EasyList authors | filter lists | GPL-3.0 / CC BY-SA 3.0 |
| EasyList Cookie List (Fanboy's Cookiemonster) | filter list | CC BY 3.0 |
| [Malicious URL Blocklist](https://gitlab.com/malware-filter/urlhaus-filter) by curben, from abuse.ch URLhaus | filter list | CC0 1.0 / MIT |
| [Phishing URL Blocklist](https://gitlab.com/malware-filter/phishing-filter) by curben, from OpenPhish, IPThreat and PhishTank | filter list | CC BY-SA 4.0 |
| [Dark Reader](https://github.com/darkreader/darkreader) | its lists (fixes for single sites, sites dark already, dark theme hints), read by the I.K.E. Dark Engine | MIT |
| Qt, Qt WebEngine (Chromium), PyQt6 | the window and the web engine, from the system | LGPL-3.0 / BSD / GPL-3.0 |
| Lucide, Phosphor Icons | icon sets | ISC / MIT |
| [Breeze icons](https://invent.kde.org/frameworks/breeze-icons) by KDE | icon set (the icons I.K.E. uses) | LGPL-3.0 |
| Orbitron | the lettering of the logo, the number beside the shield and the new tab page's figures | SIL OFL 1.1 |

The filter lists are not shipped: the browser downloads them from their
maintainers. The same list is in Help -> About; the complete one, with every
Rust library of the engine, the new tab picture and the icons, is
[docs/THIRD-PARTY.md](docs/THIRD-PARTY.md), kept up to date by the daily
maintenance.

## Licence

GPL-3.0-or-later: [LICENSE](LICENSE) is the full text of the GNU General Public
License version 3, [COPYRIGHT](COPYRIGHT) the notice. Bundled third-party
components keep their own licences, listed in
[docs/THIRD-PARTY.md](docs/THIRD-PARTY.md); the package installs every licence
text in `/usr/share/licenses/ike-browser/`.
