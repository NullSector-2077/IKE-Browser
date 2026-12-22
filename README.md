# I.K.E. — Internet Kontrol Experience

<img src="data/icons/ike-browser.svg" width="112" height="112" alt="I.K.E.">

I.K.E. is a light, independent web browser for Arch Linux and CachyOS, made
for people who want to browse privately without setting anything up. Ads,
trackers and fingerprinting are blocked from the first start; there is no
telemetry, no account and no sponsored content. It is made for KDE Plasma and
works on the other Arch-based desktops too.

The interface, the protections, the password manager and the updater are
I.K.E.'s own code (Python and Qt). Pages are drawn by Qt WebEngine, the
Chromium engine, which Arch Linux provides and keeps up to date.

**Version 1.2.5** - see [CHANGELOG.md](CHANGELOG.md).

## What makes I.K.E. special

### One shield, five levels, every site under your control

At the end of the address bar sits the shield: an octagon with the letter of
the protection level, and before it the number of ads and scripts blocked on
the page. There are five levels: Off, Compatibility, Balanced (the default),
Kontrol and Maximum. The level can be set for all sites or for one site only,
and a click on the shield opens its panel: what was blocked on the page, kind
by kind, the level for this site, and advanced controls for ads, cookies,
fingerprinting, HTTPS, the site's scripts and dark mode on that site.

The octagon also tells you how the page went. A short green glow means the
page loaded well and I.K.E. has nothing to report (it does not prove the
site is safe). Slow yellow or orange pulses mean a protection may be stopping
a feature of the site; red means one of I.K.E.'s safety warnings is in
effect. Nothing is ever switched off by itself: "Repair this site" turns off
one protection at a time, the probable cause first, every other staying on,
until the page works; only that one stays off, for that site only, and
"Undo the repair" brings it back.

### Same site, free way

At Compatibility and Balanced, a site's requests to its own domain are not
checked against the filter lists, while the ads and trackers of other
companies stay blocked. Fewer sites break, and the protection that matters
stays on. Ads served from the site's own domain are only hidden. Kontrol and
Maximum check every request, and video sites such as YouTube are always
checked.

### I.K.E. Native Protection Layer (experimental)

Since 1.1.34 part of the protection happens inside the web engine itself,
before any page script runs: the **I.K.E. Native Protection Layer (NPL)**.
At Kontrol and Maximum the engine itself keeps the fonts the user installed
private (sites see only the common families from the system's own font
folders), and tells sites the same memory as I.K.E.'s page scripts; those
scripts, the Engine Privacy Layer, keep doing what only they can do, such as
the noise that differs for every site. Each step is measured before it goes
in, so that the engine takes over work only where it gives at least the
same protection; it is experimental and grows one step at a time
([docs/review/npl-review.md](docs/review/npl-review.md)).

### Fingerprinting noise for each site

Sites can recognise a computer by small details: how it draws a picture, how
it plays a sound, how many processor cores it has. From Balanced up, I.K.E.
adds a tiny noise to these details that is different for every site and
changes every time I.K.E. starts, so the same computer looks different to
each site and from one session to the next. The noise also follows into the workers a page starts
for its scripts, and into two places where a page could read the real values
back: a video encoder fed with a canvas drawing, and the sound samples an
audio worklet reads.

At Kontrol and Maximum I.K.E. goes further and gives everyone the same
common values: one graphics identity without the card's name, a common
screen, fonts, memory and voices, generic Client Hints, and Chrome's major
version only. A site's own background workers (service workers, shared
workers) cannot carry this protection. At Kontrol they run, because sites
such as web chat apps need them; the shield says plainly that they can show
the computer's real details and offers "Block them on this site". At Maximum
they are always refused; where a site waits for them, the shield explains it
and offers "Use Kontrol on this site", which stays your own choice.

### The I.K.E. Dark Engine

I.K.E. has its own dark mode for web pages. It turns light pages dark with
care: text, backgrounds, gradients, shadows and the colours sites keep in
their style variables are mapped to dark tones, pictures are kept as they
are, and sites that are already dark are recognised and left alone. It uses
Dark Reader's public lists of fixes for single sites, and it is light on the
processor. A panel under the toolbar's Dark mode button offers four styles
(Graphite, Midnight, Warm, Nordic), the background depth, the text
brightness and dimmed pictures, for all sites or for one. Details in
[docs/DARK-ENGINE.md](docs/DARK-ENGINE.md).

### I.K.E. Translation Engine

Use the Translate button beside the address bar to translate a whole page
in place or show the original again. To translate selected text, open its
right-click menu. The engine is powered by CTranslate2 and runs on a
processor with SSE4.1. I.K.E. downloads the engine and language models only
when you ask. Once installed, translation works offline. Page addresses,
page text and selected text stay on your computer.

The Translate panel lets you always translate a language or site, or stop
being offered translations for a site. Automatic translation is off in
private windows, where translation choices are kept for the window only.
It translates 51 languages, each to and from every other through English,
and Georgian, Tamil and Thai pages into them. The engine (11 MB, built
without Intel MKL) and each language model (21 MB for the first eleven
languages, about 75 MB for the others, 210 MB for English to Korean) come
from I.K.E.'s own release and are checked against the hashes the signed
update carries.

### Updates that arrive by themselves, maintained by AUTOMAT

Every new version of I.K.E., the ad blocking engine included, reaches every
user by itself: I.K.E. checks once a day, downloads the update, checks its
signature and installs it for the next start. Updates are signed with the
project's key, expire after 180 days and are released in stages. The web
engine itself updates with the system, and I.K.E. says when a security fix of
the engine is waiting for `sudo pacman -Syu`.

Behind the updates there is AUTOMAT, the project's automatic maintenance on
GitHub. Every day it looks for new versions of the components inside I.K.E.,
builds a candidate and tests it. When something fails, free AI services
propose a fix on a separate branch; it reaches the main code only when every
test passes, nothing gets worse, AUTOMAT's own safety rules accept it and an
AI reviewer of another provider approves it. Nothing is given up: what does
not pass is tried again until it does. The one human step is the signature:
the owner signs and publishes each release. See [docs/MAINTENANCE.md](docs/MAINTENANCE.md).

### Any graphics card

I.K.E. is made to run on
any graphics card, NVIDIA, AMD or Intel, old or new. By default the web engine
chooses how to use the graphics card and I.K.E. forces nothing on it; one
switch, off by default, asks for the card wherever it can help (see
[The graphics card](#the-graphics-card-switch-it-on-and-check-it)). Inactive tabs
can be suspended, a battery saver pauses background tabs, and the Site
resources window shows what each open site costs.

### No telemetry, no accounts, no servers

I.K.E. has no servers of its own and sends nothing about you to anyone. It
contacts only the services listed under [External services](#external-services),
each for a stated reason. Passwords, bookmarks, history and settings stay on
your computer.

## Install

Install a ready-made package from the
[releases page](https://github.com/NullSector-2077/IKE-Browser/releases):

```bash
sudo pacman -U ike-browser-1.2.5-1-x86_64.pkg.tar.zst
```

or build it from a clone of this repository:

```bash
git clone https://github.com/NullSector-2077/IKE-Browser.git
cd IKE-Browser
makepkg -si
```

Pacman installs the dependencies, Qt WebEngine included, and keeps them
updated with the rest of the system. Start I.K.E. from the application menu
or with `ike-browser`.

To remove it: `sudo pacman -R ike-browser`. Your personal data lives in
`~/.config/ike-browser`, `~/.local/share/ike-browser` and
`~/.cache/ike-browser`, and is kept when the package is removed.

Extra profiles, each with its own data: `ike-browser --profile NAME`.

### The graphics card: switch it on and check it

Settings → Appearance → "Use the graphics card for everything possible",
then restart I.K.E. It asks the web engine to use the card where it would not
by itself: with a driver its own list does not trust, to draw the pages, to
decode videos, for the new tab page's lights; and the bars' lights are put on
the card in every window. On a computer that shows no graphics card nothing
is asked. If I.K.E. then does not close normally (a crash, a freeze), the
switch turns itself off at the next start and a notice says so.

With an NVIDIA card a second switch appears under it: "Videos decoded by the
NVIDIA card (experimental)", on with the first. NVIDIA's cards decode videos
for the web engine through a translator (`libva-nvidia-driver`) the engine
does not officially support, and with many videos open for a long time it can
make I.K.E. close by itself (the card's work runs in I.K.E.'s own process). So
while the card decodes, the check lasts the whole run, not only the first half
hour: after a bad end only this second switch turns off (the processor then
decodes the videos, the rest stays on the card) and a notice says so; it can be
turned on again in Settings.

Under the switch, a line for the bars' lights, the new tab page (logo, name
and planet), videos and web pages says "Graphics card" or "Processor" and why.
To check them yourself:

```bash
lspci -k | grep -EA3 'VGA|3D|Display'
```

names the card and its driver. The packages for the checks below:

```bash
sudo pacman -S --needed libva-utils mesa-utils nvtop
```

and the card's video driver (VA-API), one of: Intel from about 2014 on
`intel-media-driver`, older Intel `libva-intel-driver`, AMD and nouveau
`libva-mesa-driver` (part of Mesa), NVIDIA's own driver `libva-nvidia-driver`;
for example, for a recent Intel:

```bash
sudo pacman -S --needed intel-media-driver
```

- `ike-browser 2>&1 | grep 'I.K.E.:'` started from a terminal prints what was
  asked of the engine and who draws the bars' lights.
- `eglinfo -B` (or `glxinfo -B`) names what draws OpenGL: the card's name, or
  `llvmpipe` when the processor does.
- `vainfo` lists the video formats the card decodes (`VAEntrypointVLD`); with
  NVIDIA's driver, if it is not found by itself: `LIBVA_DRIVER_NAME=nvidia vainfo`.
  With an NVIDIA card the switch also asks Qt WebEngine for GBM
  (`QTWEBENGINE_FORCE_USE_GBM=1`, shown in the line above), without which
  the frames the card decodes never reach the screen; with a driver without
  NVIDIA's GBM piece (`/usr/lib/gbm/nvidia-drm_gbm.so`, older than 495) videos
  are not asked of the card and stay with the processor.
- In I.K.E., the address `chrome://gpu` is the web engine's own report:
  "Compositing", "Rasterization", "WebGL" and "Video Decode" say "Hardware
  accelerated" when the card does them, and its `GL_RENDERER` must name the
  card, not `llvmpipe` or `SwiftShader`.
- While a video plays, `chrome://media-internals` shows its decoder:
  `kIsPlatformVideoDecoder: true` means the card; and `nvtop` in a terminal
  shows the card's decoder at work (DEC).

## Features

### Protection

- Content blocking with EasyList, EasyPrivacy, uBlock filters, EasyList
  Italy, the Malicious URL Blocklist and the Phishing URL Blocklist (pages
  that imitate a bank, a shop or a mail service to steal passwords), plus any
  list by its address and your own filters. The lists update every day.
- YouTube video ads are removed by the lists' scriptlets; an ad that still
  starts is muted, hidden and skipped.
- Cookie banners are refused and hidden automatically.
- Skip the tracker's stop: a link that only passes through a tracker, with the
  real address written inside it, opens that address at once, so the tracker
  never sees the click; Google's AMP copies of articles open on the
  publisher's own site. It uses Brave's public debounce list, and never
  touches sign-in or payment services or the redirects that check a
  destination for safety.
- Bounce tracking protection: a site you only passed through on a redirect
  loses its cookies and stored data half a minute later. Sites you used in
  the last 45 days, open or bookmarked sites, sign-in and payment services
  and sites you allowed are never touched.
- Automatic HTTPS, third-party cookies blocked from Balanced up, a reduced
  referrer, Global Privacy Control, and optional encrypted DNS (DNS over
  HTTPS, off by default).
- Sosia, the lookalike warning: when an address imitates a famous site
  ("paypa1.com", a Cyrillic letter in "pаypal", "paypal.com.login.xyz"), a bar
  above the page says so. It is checked on your computer only, never blocks,
  never flags the famous sites themselves, and any site can be marked as fine.
- Safer downloads: a program or script (AppImage, `.run`, `.sh`, `.exe`,
  `.deb`, `.jar`, `.py`, `.desktop` and similar) from a site on the
  protection lists or from a site you never visited asks first; a file over
  plain http from an https page is stopped. Received files wait in private
  storage while I.K.E. checks the actual format, filename and supported
  archives locally. The Downloads panel explains any finding and lets you
  cancel or keep that file. It can also check an expected SHA-256 copied to
  the clipboard. [How the checks work](docs/review/download-protection.md).
- Bars above the page when something is not safe, each with its own way on:
  a site that could not be reached over HTTPS, a public page that asks for
  the home network, a page on the protection lists, a site whose certificate
  was revoked.
- Revoked certificates: the web engine checks none, so I.K.E. checks them
  itself with Mozilla's CRLite lists, the ones Firefox uses, fetched once a
  day and checked against Mozilla's signature. The page opens at once and
  is never slowed down; when its site's certificate was revoked (a stolen
  key, a certificate issued by mistake), a red bar says so, with "Go back"
  and "Continue anyway". The check is made on your computer.
- Every site runs in its own sandboxed process, and public pages are kept
  away from your router and home network. What is protected and what is not:
  [docs/SECURITY.md](docs/SECURITY.md).

### Privacy

- Fingerprinting protection per site, as described above, in pages, frames
  and the workers a page starts.
- Sites see Chrome on Linux with the version of I.K.E.'s own engine, the
  same in headers, Client Hints and JavaScript, without the kernel version.
  Google's sites see a current Firefox, because Google refuses sign-in from
  Qt WebEngine's Chromium; the protections stay on there (Settings →
  Protection).
- Protected time zone (in the shield, off by default): every site sees the
  time zone UTC, while I.K.E.'s own menus and clock keep yours.
- Common English language (in the shield, off by default): sites are told
  American English, while I.K.E.'s menus keep your language. Maximum always
  does this.
- The engine's advertising measurement (Attribution Reporting, Topics) is
  off, WebRTC does not reveal your local IP addresses, and connections are
  kept apart for each site.
- The broom ("Clear this site's data") shows what a site keeps, its cookies,
  stored data, cache and permissions, each with a switch and a count, before
  anything is deleted; it can also clean a site by itself when its last tab
  closes.
- History kept always or only for 1, 3, 6 months, 1 or 2 years; private
  windows; containers with separate cookies.
- Quiet permission questions: a site asking for notifications, the
  location, the camera or the microphone shows a small sign in the address
  bar instead of a popup; notifications asked for without a click are
  refused.

### Passwords

- A password vault encrypted with AES-256-GCM and a scrypt key, offered in a
  menu when you click into a form, with a password generator and CSV import
  and export.
- The vault locks itself after 15 minutes without use (or 5, 30, 60, never)
  and when the screen locks or the computer sleeps.
- Passkeys on FIDO2 security keys.
- An optional check against known data breaches (Have I Been Pwned, off by
  default): only the first 5 characters of the password's SHA-1 fingerprint
  leave the computer.

### Browsing

- Horizontal or vertical tabs (vertical ones also with icons only), tab
  groups, workspaces, split view, suspension of inactive tabs, profiles.
- Bookmarks bar, import of bookmarks and history from Firefox and
  Chromium-based browsers (passwords through CSV), local backup and restore.
- Synchronization between your computers through one encrypted file
  (Settings, Privacy and data): bookmarks, passwords, settings and history,
  by itself, in a folder the computers share (Nextcloud, Syncthing, a USB
  stick...). No server and no account: I.K.E. sends nothing anywhere.
- Command bar (F2): menu commands, open tabs, bookmarks, history and settings
  in one search. Optional mouse gestures; touchpad swipes for back and
  forward and a pinch to zoom.
- Spell checking while typing, with the Hunspell dictionaries on your
  computer (install the `hunspell-*` package of your language, for example
  `hunspell-it`). Nothing you type is sent anywhere.
- A print window that shows the sheets exactly as they will come out, with
  the printer or "Save as PDF", pages, copies, orientation, paper and margins
  beside them.
- Download manager with pause and resume, speed and time left, and the
  downloads stopped by I.K.E.'s checks with the reason.
- Reader mode (light, sepia or dark, your text size), PDF viewer,
  picture-in-picture, zoom kept for each site, autoplay control.
- User scripts in the Greasemonkey / Tampermonkey / Violentmonkey style,
  updated daily; each script gets only the functions and sites it declares.
- Watched pages: right-click a page, or a part of it such as a price, to be
  told when it changes.
- Site resources (Shift+Esc): memory, CPU and network of each open site, with
  optional limits for greedy background tabs. Battery saver (off by default).
- Free choice of search engines (Startpage by default), with suggestions and
  keywords.
- Email links opened in the web mail you choose (Gmail, Outlook.com, Proton
  Mail, Yahoo Mail) or in your mail program.
- DRM video (Widevine): the system package `chromium-widevine`, installed from
  Settings with the package manager after a notice and the user's consent;
  I.K.E. neither ships nor downloads it (docs/THIRD-PARTY.md).
- I.K.E. extensions (☰ → I.K.E. extensions): the features that come with
  I.K.E., each with its own on/off switch, grouped under Privacy and
  security, Browsing and appearance, Audio and video, Productivity, and
  System and resources. In Settings each switch is in one place, on the page
  where the feature is used (split view in Tabs and windows, the ads in
  videos in Protection → Ads and trackers, the command bar in General...);
  Settings → Extensions holds only the real extensions: dark mode for pages
  (the I.K.E. Dark Engine), cookie banners, user scripts and the
  experimental extensions in Chrome format.

### Interface

- Follows the system theme; light or dark interface; seven ready-made
  interface themes (I.K.E. Cyber, Cyber graphite, Neon city, Carbon, Aurora, Porcelain,
  High contrast), most with a picture painted once in their bars (circuit
  traces, a neon floor grid, carbon fibre, northern lights, a dot grid);
  your own colours and font, or a theme of your own made from a picture
  (its colours suggested from it, a veil that keeps the text readable,
  I.K.E.'s own copy of the picture without the file's other data); the
  address bar's corners cut as the logo's octagon in every theme; icon sets (I.K.E., I.K.E. Cyber Icons, Lucide, Phosphor,
  Phosphor Bold, Breeze) or the icon theme of your system, and a theme's own colour for the icons' lines.
- The ten default search engines as clean KDE Breeze pages, light or dark
  like the page (Settings > Appearance, off until you turn it on): KDE's
  shapes and colours, results in cards, the engine's name instead of its
  logo, no pop-ups, sponsored results or self-promotion, from a small local
  style sheet; the results themselves stay as they are.
- A new tab page with a clock, the weather for a city you choose (from
  Open-Meteo, named under it), tiles of
  your bookmarks or most visited sites, the trackers and ads blocked this
  month, short friendly messages worked out in the page itself, and I.K.E.'s
  photo of the Earth or your own picture as background.
- A toolbar you can arrange: buttons shown, hidden and moved to either side
  of the address bar; the buttons that do not fit a narrow window are listed
  under a double-arrow button.
- The ☰ menu, the menu bar and Settings (12 pages in four areas, Protection's
  five parts as tabs of one page, with a search field that finds an option by
  its name or its explanation).
- A modern finish in the theme's colours: a gliding line under the current
  tab, tab previews, a light tint of the site's colour on the toolbar, no
  white flash between pages, and light effects that follow the desktop's
  reduced-motion setting.
- I.K.E. Cyber Effects (experimental, Settings > Appearance): 19 short
  effects of light for real browser events (a frozen tab reopened, the
  password vault unlocked, a bookmark saved, a download started, a tracker
  blocked...), each with a preview, a line saying what it shows and its own
  switch, all off until you turn them on, with their own speed. The graphics
  card draws them: without one they do not play. They follow the interface
  effects setting, the desktop's reduced motion and the battery saver.
- Cyber QML (experimental, Settings > Appearance, off until you choose it, after a restart): the tabs
  drawn by Qt Quick in three shapes (facet, line, chip), across the top or down the side, with the same
  tab list and features as the classic tabs; if a run with it does not close normally, the classic
  interface comes back by itself (docs/cyber-qml/).
- A short welcome at the first start: the language, how much I.K.E. blocks,
  the search engine and, if you want, I.K.E. as the default browser.

### Desktop integration

Through D-Bus and the XDG desktop portal, with nothing to install:

- Media controls in Plasma's media widget and on the lock screen, with the
  media keys.
- Downloads in Plasma's notifications and as progress on I.K.E.'s icon in the
  task manager; open tabs and bookmarks in KRunner; "Send to device" to a
  phone paired with KDE Connect.
- Files open with the app the desktop chose ("Open with Okular", "Open image
  in Gwenview", archives in Ark, `.ics` files in the calendar, where those
  apps are installed).
- "Make I.K.E. the default browser" in Settings.

### Languages

The interface comes in 60 languages: English, Italian, Spanish, French,
German, Portuguese, Chinese (Simplified), Japanese, Russian, Ukrainian,
Belarusian, Bulgarian, Polish, Czech, Slovak, Slovenian, Croatian, Serbian
(Cyrillic), Bosnian, Macedonian, Dutch, Swedish, Danish, Norwegian (Bokmål),
Finnish, Icelandic, Greek, Hungarian, Romanian, Turkish, Estonian,
Lithuanian, Latvian, Catalan, Galician, Basque, Albanian, Afrikaans, Swahili,
Filipino, Korean, Indonesian, Malay, Vietnamese, Thai, Hindi, Bengali,
Marathi, Nepali, Tamil, Telugu, Georgian, Armenian, Azerbaijani, Kazakh,
Uzbek, Arabic, Hebrew, Persian and Urdu (the last four from right to left:
the whole interface turns). Chinese, Japanese and Korean need a CJK font such
as `noto-fonts-cjk`; the other scripts need `noto-fonts`, already there on
most desktops. The translations after Italian were made with AI and checked
automatically, not yet by native speakers: corrections are welcome
([docs/TRANSLATING.md](docs/TRANSLATING.md)).

## Updates

- Filter lists, Dark Reader's site lists, Brave's debounce list and Mozilla's
  revocation lists update themselves once a day and are checked before use.
- I.K.E. itself, the AdBlock engine included, updates from the latest signed
  GitHub release (Settings → Updates: automatic by default, or ask, or off at
  your own risk); see [docs/UPDATES.md](docs/UPDATES.md).
- The web engine updates with the system (`sudo pacman -Syu`); the Chrome
  version I.K.E. presents to sites is the engine's own, so it changes with
  the system's `qt6-webengine`.
- The components inside I.K.E. (the AdBlock engine and its Rust libraries,
  the uBlock Origin scriptlets, Dark Reader's lists, Brave's debounce list,
  KDE's Breeze icons) and those of the I.K.E. Translation Engine (CTranslate2,
  its libraries, the models) are checked every day by the automatic
  maintenance, which prepares and tests a candidate release
  ([docs/MAINTENANCE.md](docs/MAINTENANCE.md)).

## External services

I.K.E. has no servers of its own and sends no telemetry. It contacts only:

| Service | When | What is sent |
|---|---|---|
| Filter list sites (easylist.to, ublockorigin.github.io, malware-filter.gitlab.io, …) | once a day; urgent-fix lists every few hours | a plain download of the list |
| Dark Reader's lists on GitHub (raw.githubusercontent.com/darkreader/darkreader) | once a day, if automatic updates are on | a plain download of its version number (package.json), then, when Dark Reader published a new release, its three list files of that release (site fixes, sites dark already, dark theme hints), checked before use; nothing about you |
| Brave's debounce list on GitHub (raw.githubusercontent.com/brave/adblock-lists) | once a day, if automatic updates are on | a plain download of the list of links whose tracker's stop I.K.E. skips, checked before use; nothing about you |
| Mozilla's revocation lists, CRLite (firefox.settings.services.mozilla.com, firefox-settings-attachments.cdn.mozilla.net, content-signature-2.cdn.mozilla.net) | once a day, if automatic updates are on | plain downloads (User-Agent "Mozilla/5.0") of the signed record list, its signature's certificates and the filter files not kept yet (about 7 MB every few weeks, about 250 kB a day): the same files for everyone, nothing about you or the sites you visit; the check is made on your computer |
| The https sites you open | once per site a day, in the background | one encrypted connection of I.K.E.'s own, through the same proxy and encrypted DNS as the page, to read the site's certificate for the revocation check; nothing is sent and it is closed at once |
| Google's Chrome version list (versionhistory.googleapis.com) | about once a day, also when I.K.E. updates are off | a plain request (User-Agent "I.K.E. version check"), no personal data; used only to show in Help → About how far behind the system's engine is and to warn when its security fixes are three Chrome versions behind; never for what sites are told |
| The search engine you chose | when you search; suggestions while typing, if on | what you type in the address bar |
| The sites of the installed search engines | once per engine, until its icon is known | a plain request for the site's icon (favicon.ico), nothing else |
| Encrypted DNS provider | only if you turn DNS over HTTPS on | the names of the sites you visit |
| The project's GitHub releases (github.com and its download servers) | only when you ask to download a translation model or the engine | a plain download, checked against the SHA-256 hash in the signed update |
| Open-Meteo (open-meteo.com), free, no account, no key | weather on the new tab page, only after you choose a city | finding the city: its name, once; then only the city's rounded coordinates, asking for the current weather (one request), at most every 30 minutes and only when a new tab is open. Your location is never asked. Its name under the weather is a link to its site: nothing is sent unless you click it. Can be switched off in Settings → New tab page |
| The pages you chose to watch | at the interval you chose, only while I.K.E. is open | a normal page load, like a private window: without your cookies |
| The sites of your user scripts | once a day, if automatic updates are on | a plain download of each script |
| GitHub (github.com and its download servers) | once a day, unless I.K.E. updates are off | a plain download of the latest release's signed manifest, and of the update when you install it |
| Chrome Web Store (chromewebstore.google.com, clients2.google.com) | only if you install an experimental Chrome extension | the extension's id; the package is downloaded |
| Have I Been Pwned's password range service (api.pwnedpasswords.com), free, no account | only if you turn the breach check on (Settings → Protection → Passwords), when a password is saved or filled in, once per password and session | the first 5 hexadecimal characters of the password's SHA-1 fingerprint, with the padding header (every answer about the same size); the comparison is made on your computer |

The project's own checks run in GitHub Actions only, never in the browser
and never with anything about its users ([docs/MAINTENANCE.md](docs/MAINTENANCE.md)):

| Service | When | What is sent |
|---|---|---|
| crates.io, PyPI, registry.npmjs.org, github.com, archlinux.org | the daily component check and candidate | plain requests for the newest versions of the components (no account, no key) |
| The OSV vulnerability database (api.osv.dev), free, no account | the daily component check | the name and version of each Python test package, npm package and GitHub Action the project uses, to read their known vulnerabilities |
| Arch Linux's security tracker (security.archlinux.org) | the daily component check | a plain download of its list of advisories (`/issues/all.json`), compared with the Arch packages I.K.E. depends on |
| RustSec's advisory database (github.com/rustsec) | every day and on every pull request (cargo-deny) | a plain download of the database |
| Arch Linux's package mirror (geo.mirror.pkgbuild.com) | the daily component check | a plain download of the core and extra package databases, to compare every package of I.K.E.'s Arch dependency closure with what arch.yml tested |
| The release lists of the tools the workflows pin (github.com tags, raw.githubusercontent.com/actions/python-versions, nodejs.org/dist, static.rust-lang.org, registry.npmjs.org) | the daily maintenance (tools/ci-pins.py) | plain requests for the newest release of each pinned action and tool (no account, no key) |
| The automatic fix's free AI providers (Google Gemini and Antigravity, Groq, Z.AI, OpenRouter, Kilo Gateway, OpenCode, Cloudflare Workers AI, Routeway, BeatAPI; free models only) | only when a check fails | the failure and the code around it (the repository is public) |

## How it is built

I.K.E. is a Python program on PyQt6. Pages are drawn by Qt WebEngine from the
system; ad blocking runs in I.K.E.'s AdBlock engine, a small Rust module
around adblock-rust; the protections inside pages are I.K.E.'s own scripts,
run where the page cannot reach them. A small C launcher starts it.

| Path | Contents |
|---|---|
| `ike/` | the browser (Python package) and its resources |
| `ike_boot.py` | start-up script |
| `ike-adblock/` | I.K.E. AdBlock Engine: Rust module around adblock-rust |
| `vendor/adblock/` | loader for the engine module |
| `launcher/` | the `/usr/bin/ike-browser` launcher (C) |
| `data/` | desktop entry, icons, update channel configuration |
| `docs/` | the documentation listed below |
| `licenses/` | licences of bundled third-party components |
| `tools/` | release and maintenance scripts (AUTOMAT included) |
| `study/` | design studies with their prototypes (the Cyber Effects) |
| `tests/` | automatic tests (pytest) |

## Documentation

- [docs/BUILDING.md](docs/BUILDING.md): building and running from source.
- [docs/UPDATES.md](docs/UPDATES.md): the signed update channel.
- [docs/SECURITY.md](docs/SECURITY.md): what is protected and what is not.
- [docs/DARK-ENGINE.md](docs/DARK-ENGINE.md): the I.K.E. Dark Engine.
- [docs/MAINTENANCE.md](docs/MAINTENANCE.md): the automatic maintenance (AUTOMAT).
- [docs/TESTING.md](docs/TESTING.md): the automatic tests.
- [docs/TRANSLATING.md](docs/TRANSLATING.md): translating the interface.
- [docs/THIRD-PARTY.md](docs/THIRD-PARTY.md): third-party components and their licences.
- [docs/automat/](docs/automat/): AUTOMAT's scenarios and the research on its AI providers.
- [docs/cyber-qml/](docs/cyber-qml/README.md): Cyber QML, the experimental interface, and the I.K.E. Cyber Icons.
- [study/cyber-effects/](study/cyber-effects/REPORT.md): the Cyber Effects study (in Italian).
- [docs/review/](docs/review/README.md): reviews, audits and studies.
- [ROADMAP.md](ROADMAP.md): working rules, decisions and planned work.
- [CHANGELOG.md](CHANGELOG.md): what changed in each version.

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
| [CTranslate2](https://github.com/OpenNMT/CTranslate2) by SYSTRAN and the OpenNMT authors, with [oneDNN](https://github.com/uxlfoundation/oneDNN) and [SentencePiece](https://github.com/google/sentencepiece) | the I.K.E. Translation Engine, downloaded only when you ask | MIT / Apache-2.0 |
| [OPUS-MT](https://github.com/Helsinki-NLP/Opus-MT) models by Helsinki-NLP, University of Helsinki | the translation models, downloaded only when you ask | Apache-2.0 / CC BY 4.0 |
| [Dark Reader](https://github.com/darkreader/darkreader) | its lists (fixes for single sites, sites dark already, dark theme hints), read by the I.K.E. Dark Engine | MIT |
| Qt, Qt WebEngine (Chromium), PyQt6 | the window and the web engine, from the system | LGPL-3.0 / BSD / GPL-3.0 |
| Lucide, Phosphor Icons | icon sets | ISC / MIT |
| [Breeze icons](https://invent.kde.org/frameworks/breeze-icons) by KDE | icon set (the icons I.K.E. uses) | LGPL-3.0 |
| Orbitron | the lettering of the logo, the number beside the shield and the new tab page's figures | SIL OFL 1.1 |

The filter lists are not shipped: the browser downloads them from their
maintainers. The translation engine and its models are not in the package
either: I.K.E. downloads them from its own release only when you ask, checked
against the hashes of the signed update. Help → About lists the components
of the package and the filter lists; Settings → Language and translation
lists each installed translation model with its licence and its credit. The
complete list, with every Rust library of the engine, the new tab picture
and the icons, is
[docs/THIRD-PARTY.md](docs/THIRD-PARTY.md), kept up to date by the daily
maintenance.

## Licence

GPL-3.0-or-later: [LICENSE](LICENSE) is the full text of the GNU General Public
License version 3, [COPYRIGHT](COPYRIGHT) the notice. Bundled third-party
components keep their own licences, listed in
[docs/THIRD-PARTY.md](docs/THIRD-PARTY.md); the package installs every licence
text in `/usr/share/licenses/ike-browser/`.
