"""Translation through an external web service (1.1.33): the addresses only.

I.K.E. has no translator of its own. "Translate page" opens the page through a
service that translates whole pages (Google Translate, I.K.E.'s default since
1.1.6; Yandex Translate; or an address the user writes in the Settings, the
setting "translate_url" of before). A text selected in the page opens in a new
tab of a service that translates text (DeepL, Google Translate, Lingva). The
service gets the page's address, or the selected text, only when the user asks
for it (the panel: translatepanel.py), or for the sites the user chose to have
always translated ("translate_sites", never in a private window).

The owner (2026-11-28): the translate button out of the address bar, fixed
beside it, with a panel in the style of the other buttons' panels. Measured
the same day: Google's and Yandex's page addresses translate a whole page
(Google answers through <site>.translate.goog, Yandex through
translated.turbopages.org); Microsoft's page translator no longer answers.
"""

from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

DEFAULT_URL = "https://translate.google.com/translate?sl=auto&tl={lang}&u={url}"

# services that translate a whole page from its address: name, address
PAGE = {
    "google": ("Google Translate", "https://translate.google.com/translate?sl={src}&tl={lang}&u={url}"),
    "yandex": ("Yandex Translate", "https://translate.yandex.com/translate?url={url}&lang={pair}"),
}
PAGE_SERVICES = ("google", "yandex", "custom")

# services that translate a text (the selection), opened in a new tab
TEXT = {
    "deepl": ("DeepL", "https://www.deepl.com/translator#{src}/{lang}/{text}"),
    "google": ("Google", "https://translate.google.com/?sl={src}&tl={lang}&text={text}&op=translate"),
    "lingva": ("Lingva", "https://lingva.ml/{src}/{lang}/{text}"),
}
TEXT_MAX = 3000          # characters of a selection sent (an address must stay usable)
SITES_MAX = 200          # sites always translated


def code_for(lang, service="google"):
    """A language of I.K.E.'s packs ("it", "zh_TW", "pt_BR") as the service names it."""
    lang = (lang or "en").replace("_", "-")
    base = lang.split("-")[0].lower()
    if service in ("google", "custom"):
        if base == "zh":
            return "zh-TW" if lang.upper().endswith(("TW", "HK", "HANT")) else "zh-CN"
        if base in ("he", "iw"):
            return "iw" if service == "google" else base
        return base
    return base


def service(cfg):
    """The page service chosen: an address of one's own written before 1.1.33 is "custom"."""
    chosen = cfg.get("translate_service")
    if chosen in PAGE_SERVICES:
        return chosen
    url = cfg.get("translate_url") or DEFAULT_URL
    return "google" if url == DEFAULT_URL else "custom"



def page_service(cfg):
    """Choose the browser service while retaining the legacy online URL API."""
    if cfg.get("translate_service") == "local":
        return "local"
    if (cfg.get("translate_local_default") and not cfg.get("translate_service")
            and service(cfg) != "custom"):
        return "local"
    return service(cfg)

def page_url(cfg, page, lang, src="auto"):
    """The address that shows page (a string) translated into lang, or None when
    the page is not a web page."""
    if cfg.get("translate_service") == "local" or urlsplit(page).scheme not in ("http", "https"):
        return None
    which = service(cfg)
    enc = quote(page, safe="")
    if which == "custom":
        template = cfg.get("translate_url") or DEFAULT_URL
        if "{url}" not in template:
            template = DEFAULT_URL
        return template.replace("{lang}", code_for(lang, "custom")).replace("{url}", enc)
    tl = code_for(lang, which)
    sl = "auto" if src in (None, "", "auto") else code_for(src, which)
    pair = tl if sl == "auto" else "%s-%s" % (sl, tl)
    return PAGE[which][1].format(src=sl, lang=tl, url=enc, pair=pair)


def text_url(which, text, lang, src="auto"):
    """The address of a text service with text (the selection) translated into lang."""
    text = " ".join((text or "").split())[:TEXT_MAX]
    if which not in TEXT or not text:
        return None
    sl = "auto" if src in (None, "", "auto") else code_for(src, which)
    if which == "deepl":
        # DeepL reads the text from the address's fragment: a "/" in it is escaped
        enc = quote(text.replace("/", "\\/"), safe="")
    else:
        enc = quote(text, safe="")
    return TEXT[which][1].format(src=sl, lang=code_for(lang, which), text=enc)


def _goog_host(host):
    """www-example-com.translate.goog → www.example.com ("--" is a "-")."""
    name = host[:-len(".translate.goog")]
    return name.replace("--", "\0").replace("-", ".").replace("\0", "-")


def original(url):
    """The page a translation shows (a string), or None when url is no translation
    I.K.E. knows (Google's, Yandex's)."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    query = parse_qsl(parts.query, keep_blank_values=True)
    if host.endswith(".translate.goog") and len(host) > len(".translate.goog"):
        rest = [(k, v) for k, v in query if not k.startswith("_x_tr_")]
        return urlunsplit(("https", _goog_host(host), parts.path or "/", urlencode(rest), parts.fragment))
    if host == "translate.google.com" and parts.path == "/translate":
        for k, v in query:
            if k == "u" and urlsplit(v).scheme in ("http", "https"):
                return v
    if host in ("translate.yandex.com", "translate.yandex.ru") and parts.path == "/translate":
        for k, v in query:
            if k == "url" and urlsplit(v).scheme in ("http", "https"):
                return v
    if host == "translated.turbopages.org":
        # /proxy_u/<languages>.<key>/<scheme>/<host>/<path>
        bits = parts.path.split("/")
        if len(bits) >= 5 and bits[1] == "proxy_u" and bits[3] in ("http", "https") and bits[4]:
            return urlunsplit((bits[3], bits[4], "/" + "/".join(bits[5:]), parts.query, parts.fragment))
    return None


def always(cfg, host):
    """Is host one of the sites always translated?"""
    host = (host or "").lower()
    sites = cfg.get("translate_sites")
    return bool(host) and isinstance(sites, list) and host in sites


def set_always(cfg, host, on):
    """Add host to the sites always translated, or take it away."""
    host = (host or "").lower()
    sites = cfg.get("translate_sites")
    sites = [h for h in (sites if isinstance(sites, list) else []) if isinstance(h, str) and h != host]
    if on and host:
        sites.append(host)
    cfg["translate_sites"] = sites[-SITES_MAX:]
