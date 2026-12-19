"""Persistent settings (JSON) and standard paths."""

import copy
import functools
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from . import osinfo

PROFILE = os.environ.get("IKE_PROFILE", "").strip() or "default"


def _xdg(kind):
    base = osinfo.app_dir(kind)
    # Extra profiles live in their own sub-tree; "default" keeps the base dirs.
    return base if PROFILE == "default" else base / "profiles" / PROFILE


def base_dir(kind="config"):
    return osinfo.app_dir(kind)


def list_profiles():
    out = ["default"]
    d = base_dir() / "profiles"
    if d.is_dir():
        out += sorted(p.name for p in d.iterdir() if p.is_dir())
    return out


CONFIG_DIR = _xdg("config")
DATA_DIR = _xdg("data")
CACHE_DIR = _xdg("cache")
PKG_DIR = Path(__file__).resolve().parent
RES_DIR = PKG_DIR / "resources"

LEVELS = ("off", "compatibility", "balanced", "strict", "maximum")
_RANK = {name: i for i, name in enumerate(LEVELS)}
LEVEL_NAMES = {"off": "Off", "compatibility": "Compatibility", "balanced": "Balanced",
               "strict": "Kontrol", "maximum": "Maximum"}
_LEVEL_ALIASES = {"standard": "balanced"}


def rank(level):
    """0 = off ... 4 = maximum."""
    try:
        return _RANK.get(level, 2)
    except TypeError:                     # not a name at all
        return 2


DEFAULT_CONTAINERS = [
    {"name": "Personale", "color": "#3daee9"},
    {"name": "Lavoro", "color": "#f67400"},
    {"name": "Banca", "color": "#27ae60"},
    {"name": "Acquisti", "color": "#9b59b6"},
]
# Sign-in pages of the big identity providers. They refuse or break under
# fingerprint changes and need their own cookies when embedded in other sites.
LOGIN_HOSTS = ("accounts.google.com", "accounts.youtube.com", "login.live.com",
               "login.microsoftonline.com", "appleid.apple.com", "idmsa.apple.com")
# Services whose anti-abuse checks protect sensitive operations (payments,
# account security): any trace of a changed page can make them refuse
# ("permission denied"). They get "Compatibility" unless the user chose a level
# for them (1.1.12). Google's ones stay listed (other parts of I.K.E. leave
# their storage alone) but since 1.1.27 keep the user's level: Google refused
# the engine, not the protections, and is given a current Firefox instead.
SENSITIVE_HOSTS = ("aistudio.google.com", "console.cloud.google.com", "myaccount.google.com",
                   "pay.google.com", "payments.google.com", "admin.google.com",
                   # payments (1.1.14): PayPal's sign-in and Stripe's checkout page
                   "www.paypal.com", "paypal.com", "checkout.stripe.com")
# Google's own sites. On a sensitive service the shield leaves their requests
# alone (1.1.14): "Compatibility" was not enough, because the filter lists still
# blocked some of Google's own requests and its anti-abuse checks then refused
# the operation. Here the service simply works as with the shield off, while
# the trackers of other companies stay blocked. Ad and analytics domains (doubleclick.net,
# google-analytics.com, googletagmanager.com, ...) are not in this list.
GOOGLE_SITES = ("google.com", "googleapis.com", "gstatic.com", "googleusercontent.com",
                "recaptcha.net")


# The payment services found in shops everywhere (1.1.14). Their anti-fraud
# checks refuse a payment when part of them is blocked or changed, so their own
# requests, frames and cookies are left alone on every site; the rest of the
# shop keeps its protections.
PAYMENT_SITES = ("paypal.com", "paypalobjects.com", "stripe.com", "stripe.network")


def _owned(host, sites):
    """host is one of sites or a name under one of them. `sites` may also be
    the tuple of ".site" endings made by _endings (faster: asked for every
    request of every page)."""
    host = (host or "").lower().rstrip(".")
    if not sites or not sites[0].startswith("."):
        sites = _endings(sites)
    return ("." + host).endswith(sites)


def _endings(sites):
    return tuple("." + s for s in sites)


_GOOGLE_ENDINGS = _endings(GOOGLE_SITES)
_PAYMENT_ENDINGS = _endings(PAYMENT_SITES)


def google_owned(host):
    return _owned(host, _GOOGLE_ENDINGS)


# Google's sites, where I.K.E. presents itself as a current Firefox (1.1.27, the
# owner's decision): Google's sign-in and its anti-abuse checks refuse Qt
# WebEngine's Chromium, an engine some versions behind that they take for an
# embedded program or a bot ("this browser may not be secure"), and accept the
# same request from Firefox. Google's own domains and its search in every
# country (google.it, google.co.uk, google.com.br...); YouTube is not one of them.
_GOOGLE_COUNTRY = re.compile(r"(^|\.)google\.(com?\.)?[a-z]{2,3}$")
# Google's sign-in pages, embedded in any site ("Sign in with Google") or met
# on the way of a sign-in (accounts.youtube.com sets the session's cookies):
# they and what they load present the same Firefox wherever they are.
GOOGLE_SIGNIN_HOSTS = ("accounts.google.com", "accounts.youtube.com")


def google_site(host):
    """host is one of Google's own sites (Firefox identity, protections on)."""
    host = (host or "").lower().rstrip(".")
    return google_owned(host) or bool(_GOOGLE_COUNTRY.search(host)) or host in GOOGLE_SIGNIN_HOSTS


def payment_owned(host):
    return _owned(host, _PAYMENT_ENDINGS)

FIREFOX_UA = osinfo.identity()["firefox_ua"]
PERMISSION_KINDS = ("camera", "microphone", "location", "notifications", "clipboard", "screen", "fonts")

DEFAULT_ENGINES = [
    {"name": "DuckDuckGo", "keyword": "d",
     "url": "https://duckduckgo.com/?q={q}",
     "suggest": "https://duckduckgo.com/ac/?q={q}&type=list"},
    {"name": "Startpage", "keyword": "sp",
     "url": "https://www.startpage.com/do/search?q={q}",
     "suggest": "https://www.startpage.com/osuggestions?q={q}"},
    {"name": "Brave Search", "keyword": "b",
     "url": "https://search.brave.com/search?q={q}",
     "suggest": "https://search.brave.com/api/suggest?q={q}"},
    {"name": "Qwant", "keyword": "q",
     "url": "https://www.qwant.com/?q={q}",
     "suggest": "https://api.qwant.com/v3/suggest?q={q}"},
    {"name": "Ecosia", "keyword": "e",
     "url": "https://www.ecosia.org/search?q={q}",
     "suggest": "https://ac.ecosia.org/autocomplete?q={q}&type=list"},
    {"name": "Mojeek", "keyword": "m",
     "url": "https://www.mojeek.com/search?q={q}", "suggest": ""},
    {"name": "Google", "keyword": "g",
     "url": "https://www.google.com/search?q={q}",
     "suggest": "https://suggestqueries.google.com/complete/search?client=firefox&q={q}"},
    {"name": "Bing", "keyword": "bi",
     "url": "https://www.bing.com/search?q={q}",
     "suggest": "https://api.bing.com/osjson.aspx?query={q}"},
    {"name": "Wikipedia", "keyword": "w",
     "url": "https://it.wikipedia.org/w/index.php?search={q}",
     "suggest": "https://it.wikipedia.org/w/api.php?action=opensearch&search={q}"},
    {"name": "YouTube", "keyword": "yt",
     "url": "https://www.youtube.com/results?search_query={q}",
     "suggest": "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&q={q}"},
]

DEFAULT_LISTS = [
    {"name": "EasyList", "group": "ads", "enabled": True,
     "url": "https://easylist.to/easylist/easylist.txt"},
    {"name": "EasyPrivacy", "group": "ads", "enabled": True,
     "url": "https://easylist.to/easylist/easyprivacy.txt"},
    {"name": "uBlock filters", "group": "ads", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/filters.txt"},
    {"name": "uBlock filters - Quick fixes", "group": "ads", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/quick-fixes.txt"},
    {"name": "uBlock filters - Privacy", "group": "ads", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/privacy.txt"},
    {"name": "uBlock filters - Badware", "group": "ads", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/badware.txt"},
    # sites that spread malware right now (abuse.ch URLhaus), as uBlock Origin
    # has it on by default; CC0 / MIT (1.1.17, docs/THIRD-PARTY.md)
    {"name": "Malicious URL Blocklist", "group": "ads", "enabled": True,
     "url": "https://malware-filter.gitlab.io/malware-filter/urlhaus-filter-online.txt"},
    # pages that imitate a bank, a shop or a mail service to steal passwords,
    # from OpenPhish, IPThreat and PhishTank, updated twice a day; the list
    # CC BY-SA 4.0 (Unreleased, docs/THIRD-PARTY.md). A page it stops can still
    # be opened with "Open anyway", as with every list
    {"name": "Phishing URL Blocklist", "group": "ads", "enabled": True,
     "url": "https://malware-filter.gitlab.io/malware-filter/phishing-filter.txt"},
    {"name": "uBlock filters - Unbreak", "group": "ads", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/unbreak.txt"},
    {"name": "EasyList Italy", "group": "ads", "enabled": True,
     "url": "https://easylist-downloads.adblockplus.org/easylistitaly.txt"},
    {"name": "EasyList Cookie List", "group": "consent", "enabled": True,
     "url": "https://secure.fanboy.co.nz/fanboy-cookiemonster.txt"},
    {"name": "uBlock filters - Cookie notices", "group": "consent", "enabled": True,
     "url": "https://ublockorigin.github.io/uAssets/filters/annoyances-cookies.txt"},
]

DOH_PROVIDERS = {
    "Quad9": "https://dns.quad9.net/dns-query",
    "Mullvad": "https://dns.mullvad.net/dns-query",
    "Cloudflare": "https://cloudflare-dns.com/dns-query",
    "AdGuard": "https://dns.adguard-dns.com/dns-query",
}

DEFAULTS = {
    "language": "auto",                 # auto | it | en
    "accept_language": "",              # "": the system's languages (1.1.18; see accept_language())
    "startup": "restore",               # restore | home | newtab
    "homepage": "ike:newtab",
    "tabs_position": "horizontal",      # horizontal | vertical
    "interface": "classic",             # classic | cyber-qml (experimental, after a restart; qmltabs.py)
    "interface_fell_back": False,       # Cyber QML turned itself off after a bad end: said once
    "cyber_tab_shape": "facet",         # Cyber QML's tabs: facet | line | chip
    "show_menubar": False,              # 1.1.9: off for a new installation (it takes room for little)
    "show_bookmarks_bar": False,        # (before 1.0.3; replaced by bookmarks_bar)
    "bookmarks_bar": "newtab",          # always | newtab | never
    "vtabs_autohide": False,            # vertical tabs appear when the mouse hits the left edge
    "vtabs_width": 240,
    "vtabs_icons_only": False,          # vertical tabs: only their icons, a narrow panel (1.1.16)
    "vtabs_anim_ms": 200,               # slide of the auto-hidden tab panel (0 = none)
    "ui_effects": True,                 # short fades and the loading mark of tabs (see effects.py)
    "cyber_speed": 0.85,                # the Cyber Effects' speed, times the desktop's (CYBER_SPEEDS, cybereffects.py)
    "button_press_s": 1.0,              # toolbar buttons' movement when clicked: 0 (none), 0.5, 1, 2 s (toolpress)
    "toolbar_hidden": [],               # keys of TOOLBAR_ITEMS the user does not want
    "toolbar_known": ["back", "forward", "reload", "home", "downloads"],
    # 1.1.9: the owner's arrangement (Reload is fixed, toolbar.py; the shield is in the address bar;
    # 1.1.25: "Bookmark this page" is fixed right after the address bar, not in the zones)
    "toolbar_order": ["dark", "private", "cleansite", "screenshot", "split", "pip",
                      "downloads", "reader",                 # the menu: fixed before the window buttons (1.1.16)
                      "zoom", "bookmarks", "print", "send", "resources"],    # 1.1.24: hidden until chosen
    "toolbar_left": ["dark", "private", "cleansite", "screenshot", "split", "pip"],
    "urlbar_width": 50,                 # address bar: per cent of the window width (60 until 1.1.6)
    "urlbar_width_117": False,          # the old default of 60 was moved to 50 once (1.1.7)
    "newtab_clock": True,               # clock and date on the new tab page
    "newtab_greeting": True,            # a greeting top left on the new tab page (see greeting.py)
    "newtab_logo_fx": "full",           # the logo's light: full (rim, circuit, grid, letters) | circuits | off (1.1.34)
    "newtab_logo_calm": True,           # the light rests after the page's calm time (1.1.48, newtab.calm_ms)
    "newtab_greeting_tone": "friendly",  # "friendly" (also short friendly lines) or "greetings" (only the greeting)
    "newtab_greeting_every": 120,       # how long a friendly line stays, minutes: 0 (every new tab), 60, 120, 1440
    # 1.1.48: I.K.E.'s robot top left, who says the greeting (ike/resources/robot.html); on where the greeting
    # is on (a profile of before: as its greeting, _robot_settings), a short dance now and then, its loops
    # at rest after the calm time, and the moods (ROBOT_MOODS) the user switched off
    "newtab_robot": True,
    "newtab_robot_dance": True,
    "newtab_robot_calm": True,
    "newtab_robot_off": [],
    # 1.1.34: the page's own layout, set in "Edit page" (made after KDE Plasma's edit mode, newtab.layout):
    # where each element moved sits on the page's grid, the elements removed, their sizes, those without
    # their own background; nothing set: the page as it always was
    "newtab_layout": {},
    "newtab_hidden": [],
    "newtab_size": {},
    "newtab_plain": [],
    "greeting_holidays": [],            # the traditions whose holidays are greeted: none unless chosen (greeting.py)
    "greeting_state": {},               # what the greeting remembers, local only (greeting.py)
    "newtab_weather": True,             # weather on the new tab page (needs a city, see weather.py)
    "newtab_bg": "default",             # photo behind the new tab page: "default" (I.K.E.'s own), "" or the user's copy (see newtabbg.py)
    "newtab_bg_118": False,             # I.K.E.'s own photo was given once to whoever had none (1.1.8)
    "newtab_bg_fit": "fill",            # fill | fit | centre
    "newtab_bg_veil": 35,               # veil in the page's colour over the photo, per cent (0-90)
    "newtab_arcs": "light",             # I.K.E.'s photo: its arcs light up off | light | smooth (1.1.44, newtabbg.earth)
    "newtab_earth_grid": True,          # I.K.E.'s photo: a scanner lights a grid on its planet (1.1.44)
    "weather_city": "",                 # chosen by the user in Settings; never the system location
    "weather_lat": None,
    "weather_lon": None,
    "weather_unit": "celsius",          # celsius | fahrenheit
    "weather_wind_unit": "auto",        # auto (follows weather_unit) | kmh | mph | ms | kn (1.1.25)
    "weather_pressure_unit": "auto",    # auto (follows weather_unit) | hpa | mbar | inhg | mmhg (1.1.25)
    "default_zoom": 1.0,
    "search_engines": DEFAULT_ENGINES,
    "default_engine": "Startpage",      # 1.1.19, the owner's choice (see the change below for older profiles)
    "engine_1119": False,               # the old default engine became Startpage once
    "search_suggestions": True,
    "search_theme": False,              # 1.1.40: the default engines in KDE Breeze's colours (searchtheme.py)
    # protection
    "shield_level": "balanced",
    "site_levels": {},                  # host -> level
    "site_noscript": [],                # hosts with scripts blocked
    "site_opts": {},                    # host -> {"ads","cookies","fp","https","consent","params"}
                                        # overrides; "repaired": keys turned off by Repair this site
    "repair_button": True,              # "Repair this site" in the shield panel (see repair.py)
    "icon_theme": "system",             # system | theme:<installed theme> | set:<shipped set>
    "ui_scheme": "system",              # system | light | dark | theme:<key> | user:<name> (see themes)
    "ui_themes": {},                    # themes saved by the user: name -> colours and font
    "userscripts_enabled": True,        # run the installed user scripts
    "chrome_major": 0,                  # current stable Chrome, for the engine age in About (see chromever)
    "chrome_checked": 0,
    "video_ad_skip": True,              # mute / fast-forward / skip ads in the players below
    "video_ad_skip_hosts": ["youtube.com", "youtube-nocookie.com"],
    "shield_advanced": False,           # advanced controls open in the shield panel
    "login_compat": True,               # gentle handling of Google/Microsoft/Apple sign-in
    "lookalike_warn": True,             # warn about sites imitating well-known ones (1.1.14, lookalike.py)
    "lookalike_ok": [],                 # sites the user marked as fine
    "gpu_all": False,                   # "Use the graphics card for everything possible" (1.1.46, app.py)
    "gpu_all_fell_back": False,         # it was turned off after a bad exit: say so once
    "gpu_nvidia_video": True,           # under it, an NVIDIA card decodes videos (experimental, 1.1.48, app.py)
    "gpu_nvidia_video_fell_back": False,  # that was turned off after a bad exit while it decoded: say so once
    "mail_handler": "ask",              # email links: ask | system | gmail | outlook | proton | yahoo (1.1.16, mailto.py)
    "site_tint": True,                  # the toolbar takes a light tint of the site's colour (1.1.14)
    "https_only": True,
    "strip_tracking_params": True,
    "send_gpc": True,
    "trim_referrer": True,
    "webrtc_hide_ip": True,
    "block_third_party_cookies": True,
    "clear_on_exit": False,
    "history_keep_days": 0,             # history older than this goes (0 = kept always; app.expire_history)
    "doh": "off",                       # off | provider name | custom URL
    # built-in components (removable)
    "comp_adblock": True,
    "comp_consent": True,
    "comp_dark": True,
    "dark_mode": "off",                 # off | on
    # ike: the I.K.E. Dark Engine (1.1.28); engine: Chromium Auto Dark Mode. Both support
    # per-site include/exclude rules and are applied at page navigation. (1.1.30: Dark
    # Reader, "reader", is no longer part of I.K.E.; a profile that chose it gets the engine.)
    "dark_engine": "ike",
    "dark_sites": [],                   # hosts that are dark while dark mode is off
    "dark_exclude": [],                 # hosts that stay light while dark mode is on
    # the I.K.E. Dark Engine's look (1.1.28; darkengine.LOOK), set in its panel and in Settings
    "dark_engine_look": None,
    "restore_once": False,              # reopen the last tabs at the next start (restart)
    "filter_lists": DEFAULT_LISTS,
    "custom_filters": "",
    "last_lists_update": 0,
    "last_fast_update": 0,              # urgent-fix lists (see blocker.FAST_INTERVAL)
    "last_darklists_update": 0,         # Dark Reader's lists fetched by the browser (darklists.py, 1.1.27)
    "last_debounce_update": 0,          # Brave's debounce list fetched by the browser (debounce.py, 1.1.34)
    "last_crlite_update": 0,            # Mozilla's revocation lists fetched by the browser (crlitefetch.py, 1.2.0)
    "lists_version": 6,                 # bumped when the default lists change
    "auto_update": True,
    # downloads
    "download_dir": "",
    "ask_download_location": True,
    # stats / session
    "blocked_total": 0,
    "blocked_month": {},             # {"key": "2026-11", "count": n, "prev_key": "2026-10", "prev": n}
    "blocked_counter": "month",      # what the new tab page shows: "month" | "total"
    # new tab page
    "newtab_tiles": "bookmarks",     # "bookmarks" | "visited" | "none"
    "newtab_tiles_hidden": [],       # addresses of the tiles the user hid
    "newtab_tiles_first": [],        # sites added with the "Add" tile: shown before the other bookmarks
    "session": [],
    "experimental_extensions": False,   # engine extension support is unstable
    "enabled_extensions": [],           # extension ids to re-enable at startup
    "ext_pending": "",                  # set while enabling; survives a crash
    # tabs / performance
    "page_watches": [],                 # pages checked for changes (see watcher.py)
    "page_watch_on": True,              # check them while I.K.E. is open
    # desktop integration through D-Bus (see plasma.py)
    "di_media": True,                   # media widget, lock screen and media keys (MPRIS)
    # sites (and their subdomains) where "next" and "previous" of the desktop's
    # media controls are read from the page (mediahook.js); nowhere else is a
    # page touched for them (1.1.12)
    "media_sites": ["youtube.com", "youtube-nocookie.com", "spotify.com", "soundcloud.com",
                    "twitch.tv", "vimeo.com", "dailymotion.com", "deezer.com", "tidal.com",
                    "bandcamp.com", "mixcloud.com", "music.apple.com", "jamendo.com",
                    "netflix.com", "primevideo.com", "disneyplus.com", "raiplay.it",
                    "raiplaysound.it", "nebula.tv", "odysee.com", "kick.com", "pocketcasts.com"],
    "di_downloads": True,               # downloads in Plasma's notifications
    "di_krunner": True,                 # open tabs and bookmarks in KRunner
    "di_kdeconnect": True,              # "Send to device" with KDE Connect
    "tab_sleep_minutes": 60,            # 1.1.23: was 20 (the owner: background tabs suspended later)
    "tab_sleep_1123": False,            # the old default of 20 was moved to 60 once (1.1.23)
    "autoplay_block": False,            # video and audio do not start by themselves (site_opts "autoplay")
    "mouse_gestures": False,            # right button held and dragged: back, forward, reload, close tab
    "site_zoom": {},
    "reader_theme": "auto",             # reader mode: auto | light | sepia | dark
    "reader_size": 19,                  # reader mode: text size in pixels (14 - 28)
    "welcome_done": False,              # the welcome of the first start was shown (1.1.24, welcome.py)
    "dark_pdf": False,                  # PDFs in the engine's viewer with dark colours (1.1.24)
    "reader_width": "medium",           # reader mode: the column, narrow | medium | wide (1.1.24)
    "reader_font": "serif",             # reader mode: serif | sans (1.1.24)
    "smooth_scrolling": True,           # pages scroll smoothly (an engine switch: after a restart)                    # host: zoom factor chosen for that site (not in private windows)
    "res_mem_limit": 0,                 # MB: suspend background tabs of a site above it (0 = off)
    "res_cpu_limit": 0,                 # % of a core: freeze background tabs above it (0 = off)
    "res_mem_default": 1500,            # values offered when a limit is switched on
    "res_cpu_default": 50,            # 0 = never suspend background tabs
    "lazy_restore": True,               # restored tabs load when first shown
    "containers": DEFAULT_CONTAINERS,
    "perm_block": [],                   # permission kinds that are always refused
    # translation (external service, asked before first use)
    "translate_url": "https://translate.google.com/translate?sl=auto&tl={lang}&u={url}",
    "translate_confirmed": False,
    # 1.1.33, the Translate panel (translatepanel.py, translate.py): the page service
    # ("google", "yandex", "custom": translate_url; "" = from translate_url, as before),
    # the language pages are translated into ("" = I.K.E.'s), the sites always translated
    "translate_service": "",
    "translate_target": "",
    "translate_sites": [],
    # 1.1.42: the models the local engine prefers, "fast" or "quality" (translatehw.chosen_tier);
    # a language without a model of that kind uses the other one
    "translate_tier": "fast",
    # program updates
    # auto | ask | off. "auto" is the default (1.1.13, the owner's rule): users only
    # browse, every signed release installs by itself; "off" is the user's choice
    "app_updates": "auto",
    "app_updates_1113": False,          # an old default "ask" was moved to "auto" once (1.1.13)
    "update_channel": "stable",         # stable | beta
    "last_app_check": 0,
    "passwords_offer_save": True,
    "crx_url": ("https://clients2.google.com/service/update2/crx?response=redirect"
                "&prodversion={version}&acceptformat=crx2,crx3&x=id%3D{id}%26uc"),
    "lang_url": "",                     # where language packs are listed (index.json)
    "system_titlebar": True,            # False: own window buttons, more room for pages
    "start_maximized": True,            # new windows fill the screen
    "dark_env_migrated": False,         # a system-wide forced dark mode was taken over once
    # I.K.E. extensions (1.1.20, ikeextensions.py): the switch of each built-in
    # feature that had none. On by default: nothing changes until the user
    # turns one off. The two new ones start off.
    "ext_passwords": True,
    "ext_split": True,
    "ext_pip": True,
    "ext_translate": True,
    "ext_containers": True,
    "ext_resources": True,
    "ext_command_bar": True,
    "ext_plasma": True,
    "ext_autoscroll": False,            # middle click and move the mouse to scroll
    "ext_middleclick": False,           # middle click opens the selected text
    # privacy package of 1.1.24 (bounce.py, timezone.py, quietperms.py, breach.py,
    # advisory.py, battery.py)
    "bounce_protect": True,             # sites that only bounce the user on lose their data
    "bounce_used": {},                  # site -> day the user last used it (bounce.py)
    "bounce_seeded": False,             # the sites of the history before it counted once
    "protect_timezone": False,          # pages see UTC (after a restart; opt-in)
    # 1.1.30: sites are told the common American English (en-US) at every
    # level instead of the user's languages (the Octagon; after a restart for
    # workers and the engine's own texts). I.K.E.'s interface keeps its language.
    "common_english": False,
    # 1.1.30: the broom's panel (cleanpanel.py): sites whose data goes when
    # their last tab is closed (cookies at once; what the site stored, before
    # its next page can read it: autoclean_pending)
    "autoclean_sites": [],
    "autoclean_pending": [],
    "quiet_permissions": True,          # a sign in the address bar instead of a window
    "pw_breach_check": False,           # Have I Been Pwned, k-anonymity (opt-in)
    "pw_lock_minutes": 15,              # the vault locks after I.K.E. is unused this long (0 = never; vaultlock.py)
    "pw_lock_screen": True,             # ... and when the screen locks or the computer sleeps
    "spellcheck": True,                 # underline misspelled words while typing (spelling.py)
    "spellcheck_langs": [],             # dictionary names to use; empty: the interface's language
    "engine_advisory": {},              # the last verified advisory of the web engine
    "battery_saver": False,             # lighter work while on battery (opt-in)
    "sync_folder": "",                  # the folder of the encrypted sync file ("": off; sync.py, 1.2.0)
}


# Toolbar buttons the user can show or hide: (key, hidden when first seen). "Bookmark this
# page" is not one since 1.1.25: fixed right after the address bar, always shown
TOOLBAR_ITEMS = (("back", False), ("forward", False),
                 ("reader", False), ("screenshot", False), ("pip", True),
                 ("split", False), ("dark", False), ("private", False), ("cleansite", False),
                 ("downloads", False),
                 # 1.1.24: buttons the user can add (Settings → Appearance, or a right
                 # click on the toolbar), off until chosen
                 ("zoom", True), ("bookmarks", True), ("print", True), ("send", True), ("resources", True))


# settings of the Cyber theme, removed in 1.1.2, and of the three Cyber Effects removed in 1.1.48 (the
# new tab's "Network" and "Circuit Rest", Kontrol's "HUD"): dropped from settings.json when it is read
_REMOVED = ("cyber_accent", "cyber_shape", "cyber_glow", "cyber_corners", "cyber_hint", "newtab_grid",
            "video_hw", "video_hw_fell_back", "cyber_H", "cyber_N", "cyber_R")
CYBER_SPEEDS = (0.5, 2.0)        # the Cyber Effects' speed: from half to twice the desktop's


def cyber_speed(value):
    """The Cyber Effects' speed in value, or the default where it is not one of CYBER_SPEEDS."""
    lo, hi = CYBER_SPEEDS
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and lo <= value <= hi
    return float(value) if ok else DEFAULTS["cyber_speed"]


_LISTS_OF_DICTS = ("search_engines", "filter_lists", "containers", "page_watches")


ROBOT_MOODS = ("wave", "alert", "serious", "party", "laugh", "explain", "friendly", "rest")


def _robot_settings(d, stored):
    """1.1.48: the robot comes on a profile of before as its greeting is; only real moods are kept off."""
    if isinstance(stored, dict) and "newtab_robot" not in stored:
        d["newtab_robot"] = bool(d.get("newtab_greeting"))
    d["newtab_robot_off"] = [m for m in ROBOT_MOODS if m in d["newtab_robot_off"]]


WEATHER_CHOICES = {"weather_unit": ("celsius", "fahrenheit"),
                   "weather_wind_unit": ("auto", "kmh", "mph", "ms", "kn"),
                   "weather_pressure_unit": ("auto", "hpa", "mbar", "inhg", "mmhg")}
INTERFACE_CHOICES = {"interface": ("classic", "cyber-qml"), "cyber_tab_shape": ("facet", "line", "chip")}


def sound_settings(stored):
    """The stored settings without the values that are not of the kind the
    program expects (a settings file edited by hand, damaged, or written by
    something else): those fall back to their defaults instead of stopping
    the browser at start. Settings the program does not know are kept."""
    clean = {}
    for key, value in stored.items():
        if not isinstance(key, str):
            continue
        default = DEFAULTS.get(key)
        if key not in DEFAULTS or default is None:
            clean[key] = value
        elif isinstance(default, bool):
            if isinstance(value, bool) or value in (0, 1):
                clean[key] = bool(value)
        elif isinstance(default, (int, float)):
            if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value \
                    and abs(value) != float("inf"):
                clean[key] = value
        elif isinstance(default, str):
            if isinstance(value, str):
                clean[key] = value
        elif isinstance(default, list):
            if isinstance(value, list):
                if key in _LISTS_OF_DICTS:
                    value = [v for v in value if isinstance(v, dict)]
                clean[key] = value
        elif isinstance(default, dict):
            if isinstance(value, dict):
                if key in ("site_levels", "site_opts", "ui_themes"):
                    want = str if key == "site_levels" else dict
                    value = {k: v for k, v in value.items() if isinstance(k, str) and isinstance(v, want)}
                clean[key] = value
    return clean


# 1.1.48: the interface themes that took the place of older ones (the owner's choice)
RENAMED_THEMES = {"theme:night": "theme:carbon", "theme:forest": "theme:aurora", "theme:paper": "theme:porcelain"}


# Filter lists I.K.E. no longer offers because their terms do not allow it to
# use them (1.1.18): the hosts they are downloaded from. Settings of earlier
# versions that name one of them lose it once (see Config.load).
WITHDRAWN_LIST_HOSTS = ("pgl.yoyo.org",)


def _withdrawn_list(url):
    try:
        host = (urlsplit(str(url or "").strip()).hostname or "").rstrip(".")
    except ValueError:
        return False
    return any(host == h or host.endswith("." + h) for h in WITHDRAWN_LIST_HOSTS)


def _list_copy(url):
    """Where blocker.list_path keeps the downloaded copy of a list."""
    return DATA_DIR / "lists" / (hashlib.sha1(url.encode()).hexdigest()[:16] + ".txt")


def _new_defaults_once(d):
    """A default the owner changed becomes the new one once on a profile that still had the old
    default; a value the user chose stays, also when chosen again afterwards (each step's flag)."""
    # 1.1.7: the address bar takes half of the window (the owner's choice); 60 was the old default
    if d.get("urlbar_width") == 60 and not d.get("urlbar_width_117"):
        d["urlbar_width"] = 50
    d["urlbar_width_117"] = True
    # 1.1.13: program updates install by themselves for everyone (the owner's rule);
    # "ask" was the old default, so it becomes "auto" once; "off" stays the user's choice
    if d.get("app_updates") == "ask" and not d.get("app_updates_1113"):
        d["app_updates"] = "auto"
    d["app_updates_1113"] = True
    # 1.1.19: Startpage is the default search engine (the owner's choice);
    # the old default, DuckDuckGo, becomes Startpage once, any other engine
    # chosen stays (and DuckDuckGo chosen again afterwards stays too)
    if d.get("default_engine") == "DuckDuckGo" and not d.get("engine_1119"):
        d["default_engine"] = "Startpage"
    d["engine_1119"] = True
    # 1.1.23: background tabs are suspended after an hour (the owner's choice); 20
    # minutes was the old default, so it becomes 60 once; any other value stays
    if d.get("tab_sleep_minutes") == 20 and not d.get("tab_sleep_1123"):
        d["tab_sleep_minutes"] = 60
    d["tab_sleep_1123"] = True
    # 1.1.8: the new tab page gets I.K.E.'s own photo; whoever had none before gets it once
    if d.get("newtab_bg") == "" and not d.get("newtab_bg_118"):
        d["newtab_bg"] = "default"
    d["newtab_bg_118"] = True


def _toolbar_moves(d):
    """The toolbar's buttons that moved or became fixed, on a profile of before."""
    # 1.1.6: "Translate page" moved into the address bar; "Bookmark this page" takes its place
    for key in ("toolbar_order", "toolbar_left", "toolbar_hidden", "toolbar_known"):
        if isinstance(d.get(key), list) and "translate" in d[key]:
            items = [x for x in d[key] if x != "bookmark"]
            d[key] = ["bookmark" if x == "translate" else x for x in items]
    # These fixed controls are always shown, including on existing profiles.
    for key in ("toolbar_order", "toolbar_left", "toolbar_hidden"):
        if isinstance(d.get(key), list):
            d[key] = [x for x in d[key] if x not in ("bookmark", "reload", "home")]


def _old_choices(d, stored):
    """Choices of a profile of before whose setting changed or went away: what takes their place."""
    # 1.1.18: the old default asked every site for Italian whatever the
    # system's language (a rare, identifying combination for everyone
    # else): it follows the system now; a list the user typed stays
    if d.get("accept_language") == "it-IT,it,en-US,en":
        d["accept_language"] = ""
    # the Cyber theme is gone (1.1.2): whoever used it follows the system again
    if d.get("ui_scheme") == "theme:cyber":
        d["ui_scheme"] = "system"
    # 1.1.48: three themes made anew (themes.py): whoever used one has its successor
    d["ui_scheme"] = RENAMED_THEMES.get(d.get("ui_scheme"), d.get("ui_scheme"))
    # 1.1.46: video decoding "on" (1.1.16) is part of "Use the graphics card for everything possible";
    # "auto" and "off" leave it to the engine, as the switch off does
    if isinstance(stored, dict) and stored.get("video_hw") == "on" and "gpu_all" not in stored:
        d["gpu_all"] = True
    for key in _REMOVED:
        d.pop(key, None)
    if isinstance(stored, dict) and "bookmarks_bar" not in stored \
            and stored.get("show_bookmarks_bar"):
        d["bookmarks_bar"] = "always"       # keep what the user had chosen


class Config:
    def __init__(self, path=None):
        self.path = Path(path) if path else CONFIG_DIR / "settings.json"
        self.data = copy.deepcopy(DEFAULTS)
        self.load()
        # toolbar buttons added by a newer version start shown or hidden as designed
        known, hidden = list(self.data["toolbar_known"]), list(self.data["toolbar_hidden"])
        for key, hide in TOOLBAR_ITEMS:
            if key not in known:
                known.append(key)
                if hide and key not in hidden:
                    hidden.append(key)
        self.data["toolbar_known"], self.data["toolbar_hidden"] = known, hidden

    def load(self):
        """The stored settings over the defaults, each older profile's choices brought up to date."""
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(stored, dict):
            self.data.update(sound_settings(stored))
        d = self.data
        # 1.1.25: the weather's units (and the interface's choices): a value that is not one of the
        # choices is the default
        for key, choices in {**WEATHER_CHOICES, **INTERFACE_CHOICES}.items():
            if d.get(key) not in choices:
                d[key] = DEFAULTS[key]
        _robot_settings(d, stored)
        # 1.1.24: the welcome is for a first start only: a profile that already
        # has settings never sees it
        if isinstance(stored, dict) and "welcome_done" not in stored:
            d["welcome_done"] = True
        _new_defaults_once(d)
        _toolbar_moves(d)
        _old_choices(d, stored)
        self._lists_upgrade(d, stored)
        d.pop("pgl_off_1116", None)             # the flag of 1.1.16, no longer used
        # older level names ("standard" became "balanced")
        d["shield_level"] = _LEVEL_ALIASES.get(d["shield_level"], d["shield_level"])
        if d["shield_level"] not in LEVELS:
            d["shield_level"] = "balanced"
        d["site_levels"] = {h: _LEVEL_ALIASES.get(lv, lv) for h, lv in d["site_levels"].items()
                            if _LEVEL_ALIASES.get(lv, lv) in LEVELS}
        # 1.1.30: Dark Reader's colours have no use any more: they go from the profile
        d.pop("dark_theme", None)
        d.pop("dark_site_themes", None)
        from . import darkengine
        d["dark_engine_look"] = darkengine.clean_look(d.get("dark_engine_look"))
        # the hidden switch of the experiment (1.1.26-27) becomes the choice in Settings (1.1.28)
        d.pop("dark_engine_experiment", None)
        if d.get("dark_engine") not in ("ike", "engine"):
            d["dark_engine"] = "ike"          # Dark Reader (1.1.30: no longer in I.K.E.) or anything unknown
        d["cyber_speed"] = cyber_speed(d.get("cyber_speed"))

    def _lists_upgrade(self, d, stored):
        """The filter lists of a profile of before, brought to this version's once per step
        (lists_version): the lists each step added, and the ones withdrawn."""
        if isinstance(stored, dict) and stored.get("lists_version", 1) < 2:
            # older settings: add the list that carries the fast-moving video-ad rules
            have = {e.get("url") for e in d["filter_lists"]}
            ublock = any("ublockorigin.github.io/uAssets" in (u or "") for u in have)
            for entry in DEFAULT_LISTS:
                if "quick-fixes" in entry["url"] and entry["url"] not in have and ublock:
                    d["filter_lists"].insert(0, dict(entry))
                    d["last_lists_update"] = 0      # fetch it at the next start
            d["lists_version"] = 2
        if isinstance(stored, dict) and stored.get("lists_version", 1) < 3:
            # older settings: the video-ad rules live in these two lists; make sure they
            # are present and enabled, and fetch everything again (the main
            # list now brings its sub-lists with it).
            for entry in DEFAULT_LISTS:
                if entry["name"] not in ("uBlock filters", "uBlock filters - Quick fixes"):
                    continue
                mine = [e for e in d["filter_lists"] if e.get("url") == entry["url"]]
                if mine:
                    mine[0]["enabled"] = True
                else:
                    d["filter_lists"].insert(0, dict(entry))
            d["last_lists_update"] = 0
            d["lists_version"] = 3
        if isinstance(stored, dict) and stored.get("lists_version", 1) < 4:
            # 1.1.17: the list of sites that spread malware, for everybody
            # (once: whoever turns it off later keeps it off)
            entry = next(e for e in DEFAULT_LISTS if "urlhaus-filter" in e["url"])
            if not any(e.get("url") == entry["url"] for e in d["filter_lists"]):
                d["filter_lists"].append(dict(entry))
                d["last_lists_update"] = 0      # fetch it at the next start
            d["lists_version"] = 4
        if isinstance(stored, dict) and stored.get("lists_version", 1) < 5:
            # 1.1.18: a list whose terms do not allow I.K.E. to use it is removed
            # from every profile, on or off, with the copy kept on disk; it is
            # never downloaded or used again (the owner's decision)
            dropped = [e for e in d["filter_lists"] if _withdrawn_list(e.get("url"))]
            d["filter_lists"] = [e for e in d["filter_lists"] if e not in dropped]
            if self.path == CONFIG_DIR / "settings.json":
                for e in dropped:
                    try:
                        _list_copy(e["url"]).unlink(missing_ok=True)
                    except (OSError, TypeError, AttributeError):
                        pass
            d["lists_version"] = 5
        if isinstance(stored, dict) and stored.get("lists_version", 1) < 6:
            # the list of phishing pages, for everybody (once: whoever turns
            # it off later keeps it off), next to the malware list
            entry = next(e for e in DEFAULT_LISTS if "phishing-filter" in e["url"])
            if not any(e.get("url") == entry["url"] for e in d["filter_lists"]):
                at = next((i + 1 for i, e in enumerate(d["filter_lists"])
                           if "urlhaus-filter" in (e.get("url") or "")), len(d["filter_lists"]))
                d["filter_lists"].insert(at, dict(entry))
                d["last_lists_update"] = 0      # fetch it at the next start
            d["lists_version"] = 6

    def save(self):
        """Write the settings, unless the file already holds exactly them: the
        session is saved every minute, and an unchanged minute writes nothing
        (1.1.17)."""
        text = json.dumps(self.data, indent=1, ensure_ascii=False)
        if text == getattr(self, "_written", None) and self.path.exists():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(self.path)
        self._written = text

    def __getitem__(self, key):
        return self.data[key]

    def __setitem__(self, key, value):
        self.data[key] = value

    def get(self, key, default=None):
        return self.data.get(key, default)

    # --- helpers -----------------------------------------------------
    def engine(self, name=None):
        name = name or self.data["default_engine"]
        engines = self.data["search_engines"]
        for e in engines:
            if e["name"] == name:
                return e
        return engines[0] if engines else DEFAULT_ENGINES[0]

    def level_for(self, host):
        full = host = (host or "").lower()
        levels = self.data["site_levels"]
        while levels and host:            # asked for every request: no list, no walk (1.1.18)
            if host in levels:
                return levels[host]
            i = host.find(".")
            if i < 0:
                break
            host = host[i + 1:]
        level = self.data["shield_level"]
        if google_site(full):
            # Google's sites keep the user's level (1.1.27): they are given a
            # current Firefox instead of protections turned down
            return level
        if self.data["login_compat"] and full in LOGIN_HOSTS and LEVELS.index(level) > 1:
            return "compatibility"
        if full in SENSITIVE_HOSTS and LEVELS.index(level) > 1:
            return "compatibility"
        return level

    def sensitive_hands_off(self, site, host=None):
        """True when the page `site` is a sensitive service (PayPal, Stripe's
        checkout) whose level the user did not choose, and `host` (if given)
        belongs to a payment service: the shield then changes nothing, as if
        it were off (1.1.14). Google's services were among them until 1.1.26;
        since 1.1.27 they keep their protections and see a current Firefox."""
        full = (site or "").lower()
        if full not in SENSITIVE_HOSTS or self.data["shield_level"] == "off" or google_site(full):
            return False                          # Google's: protections on, as Firefox (1.1.27)
        h, levels = full, self.data["site_levels"]
        while h:
            if h in levels:
                return False                      # the user's own choice wins
            if "." not in h:
                break
            h = h.split(".", 1)[1]
        return host is None or google_owned(host) or payment_owned(host)

    def site_opt(self, host, key):
        """Per-site override of one protection, or None to follow the level."""
        opts = self.data["site_opts"]
        if not opts:
            return None                   # asked for every request: most users have none (1.1.18)
        host = (host or "").lower()
        while host:
            o = opts.get(host)
            if o is not None and key in o:
                return o[key]
            if "." not in host:
                break
            host = host.split(".", 1)[1]
        return None

    def site_opt_holder(self, host, key):
        """The host (`host` or a parent) whose entry decides site_opt(host, key), or None."""
        opts = self.data["site_opts"]
        host = (host or "").lower()
        while host and opts:
            o = opts.get(host)
            if o is not None and key in o:
                return host
            if "." not in host:
                break
            host = host.split(".", 1)[1]
        return None

    def set_site_opt(self, host, key, value):
        host = (host or "").lower()
        if not host:
            return
        o = self.data["site_opts"].setdefault(host, {})
        if value is None:
            o.pop(key, None)
        else:
            o[key] = value
        if not o:
            self.data["site_opts"].pop(host, None)

    def set_site_level(self, host, level, explicit=False):
        """explicit: kept even when it equals the global level, so a level set on a
        parent domain does not apply to host ("Use Kontrol on this site")."""
        host = (host or "").lower()
        if not host:
            return
        if level is None or (level == self.data["shield_level"] and not explicit):
            self.data["site_levels"].pop(host, None)
        else:
            self.data["site_levels"][host] = level


def ensure_dirs():
    for d in (CONFIG_DIR, DATA_DIR, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)


def system_accept_language(locale_name=None):
    """The languages asked of websites when the user chose none: the
    system's own, as Chrome does ("de_DE" -> "de-DE,de,en-US,en"; English
    or the plain "C" locale -> "en-US,en")."""
    if locale_name is None:
        from PyQt6.QtCore import QLocale
        locale_name = QLocale.system().name()
    name = (locale_name or "").split(".")[0].split("@")[0].replace("_", "-")
    if not name or name in ("C", "POSIX") or not name[:2].isalpha():
        return "en-US,en"
    base = name.split("-")[0].lower()
    tags = [name, base] if name.lower() != base else [base]
    if base != "en":
        tags += ["en-US", "en"]
    elif "en-US" not in tags:
        tags += ["en-US"] if name != "en-US" else []
    out = []
    for t in tags:
        if t not in out:
            out.append(t)
    return ",".join(out)


def engine_language(config):
    """The languages the engine is given: at the global level Maximum,
    en-US for every page and worker (owner's decision for 1.1.20, audit M-7:
    workers and the engine's own texts gave the real language away); at the
    global level Strict the one language Strict shows, as Chrome sends it
    ("it-IT,it;q=0.9"), so a worker started from a site's own file agrees
    with the page and the header (1.1.25); otherwise accept_language()."""
    return _engine_language(config["shield_level"], bool(config["common_english"]), accept_language(config))


@functools.lru_cache(maxsize=32)
def _engine_language(level, common, accept):
    if level == "maximum" or common:
        return "en-US,en;q=0.9"
    if level == "strict":
        return one_language_header(accept)
    return chrome_accept_language(accept)


def chrome_accept_language(header):
    """An Accept-Language list as Chrome writes it (1.1.30, Engine Privacy
    Layer study): the first language bare, then q=0.9, 0.8 ... down to 0.1
    ("de-DE,de,en-US,en" -> "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7"). Qt sends
    the list exactly as given, and a list without q-values is one no
    Chromium sends. Weights the user wrote are replaced, the order kept."""
    tags = []
    for part in (header or "").split(","):
        tag = part.split(";")[0].strip()
        if tag and re.fullmatch(r"[A-Za-z]{1,8}(-[A-Za-z0-9]{1,8})*|\*", tag) and tag not in tags:
            tags.append(tag)
    if not tags:
        return "en-US,en;q=0.9"
    out = [tags[0]]
    for i, tag in enumerate(tags[1:], 1):
        out.append("%s;q=%.1f" % (tag, max(0.1, 1 - i / 10)))
    return ",".join(out)


def one_language_header(header):
    """The first language of an Accept-Language list and its base language
    after it, as Chrome sends one language: "it-IT,it;q=0.9" (only "it" for
    a language with no region); en-US when the first one is not a language."""
    first = (header or "").split(",")[0].split(";")[0].strip() or "en-US"
    if not re.fullmatch(r"[A-Za-z]{1,8}(-[A-Za-z0-9]{1,8})*", first):
        first = "en-US"
    base = first.split("-")[0]
    return first if base == first else "%s,%s;q=0.9" % (first, base)


def accept_language(config):
    """The Accept-Language list in use: the user's own, or the system's."""
    return (config["accept_language"] or "").strip() or system_accept_language()
