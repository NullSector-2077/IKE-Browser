"""I.K.E. Search Theme (1.1.40): the ten default search engines in KDE Breeze's
colours, light or dark as the page is in I.K.E. (the dark mode for pages and its
per-site choices), one switch in Settings > Search, off by default.

Local CSS only: no I/O, network, timer, observer or new process. A page sees no
new element: the style is a constructed style sheet adopted from I.K.E.'s own
isolated world (as the Dark Engine's), held only there. It changes colours,
backgrounds, borders, corners and the focus ring, never what is shown, hidden,
moved or in which order. A site can still read the colours it computes, as with
any dark mode: this is a look, not a protection.

How it reaches a page: one profile script per engine and palette, matched by the
engine's exact hosts (Qt WebEngine's @match: nothing is read or run on any other
site), at DocumentCreation in the main frame only, so the page paints in the
theme's colours from its first frame. The page's own address is checked again in
the document (exact host, exact path; Wikipedia's and YouTube's search pages
only). webview.py syncs the open page when its address changes in place (a
single-page app such as YouTube) and when the switch or the look changes.
Neither the shields nor the Dark Engine are touched: on a page made dark, the
engine leaves this sheet as it is, as it leaves its own (darkengine.js
`__ikeKeep`), and darkens what the theme does not colour.
"""
import json
import re
from urllib.parse import parse_qs, urlsplit

STYLE_KEY = "__ikeSearchTheme"          # the sheet, a property of I.K.E.'s isolated world only
SCRIPT_NAME = "ike-search-theme"
SETTING = "search_theme"

# Colours: $bg page, $surface cards and fields, $raised menus and hovered rows,
# $text, $muted secondary text, $border, $accent links and the selected tab,
# $visited, $hover, $scheme (color-scheme). KDE Breeze's own (Breeze Light and
# Breeze Dark, the links darkened in light for contrast on white: 7.2:1).
PALETTES = {
    False: {
        "bg": "#eff0f1", "surface": "#fcfcfc", "raised": "#ffffff", "text": "#1b1e20",
        "muted": "#454e57", "border": "#bfc5cb", "accent": "#17608f", "hover": "#dbeaf5",
        "visited": "#6b3f9c", "scheme": "light", "focus": "#17608f",
    },
    True: {
        "bg": "#1b1e20", "surface": "#232629", "raised": "#2a2e32", "text": "#eff0f1",
        "muted": "#a3adb5", "border": "#3e464c", "accent": "#3daee9", "hover": "#2c3e4c",
        "visited": "#c4a7e7", "scheme": "dark", "focus": "#3daee9",
    },
}

# What every page of an engine gets (not YouTube's, scoped to its results): the
# page, its text, the selection and the keyboard's focus ring.
# Light: the page, its text, the selection and the focus ring in Breeze's colours.
# Dark (the owner, after the previews): the colours stay those of I.K.E.'s dark
# mode (the Dark Engine or the engine's own); the theme gives the shapes only.
COMMON_COLOURS = """
html:root { color-scheme: $scheme; }
html:root, html:root > body { background-color: $bg !important; color: $text !important; }
html:root ::selection { background-color: $accent; color: $bg; }
html:root :is(a, button, select, [role='button'], [role='tab']):focus-visible {
  outline: 2px solid $accent !important; outline-offset: 1px; }
html:root :is(input, textarea)::placeholder { color: $muted !important; }
"""
# KDE's shapes for what every engine has (both palettes): buttons, chips, tabs and
# options 5 px, fields 6 px, menus and dialogs 5 px; switches, radio buttons and
# pictures (avatars) keep their round shape, as in KDE.
NOT_ROUND = (":not([role='switch'], [class*='switch' i], [class*='avatar' i], [class*='spinner' i],"
             " [class*='loader' i], [role='progressbar'], img, svg, video, picture, canvas, iframe,"
             # the browser's own controls: given a corner they would lose their own look (a black frame)
             " input, select, textarea, option, progress, meter)")
COMMON_SHAPES = (
    # one shape for everything that is still round (KDE has no pills), and what a button is drawn
    # with (a ripple, an outline drawn by ::before or ::after); :where: below every engine's own rules.
    # Subject-only selectors: nothing that makes the engine restyle a whole page when a class changes
    # (the cost measured in 1.1.40: up to 70 ms a change on DuckDuckGo's images, the jerks in dark mode).
    "%(s)s :where(*" + NOT_ROUND + ") { border-radius: 5px !important; }\n"
    "%(s)s :where(*" + NOT_ROUND + ")::before, %(s)s :where(*" + NOT_ROUND + ")::after { border-radius: inherit; }\n"
    "%(s)s :where([role='search'], [role='searchbox'], [role='combobox']):not(input, select, textarea)"
    " { border-radius: 6px !important; }")
FOCUSED = "box-shadow: inset 0 0 0 1px $focus !important; border-color: $focus !important;"

# What a role looks like, in colours (light only) and in shape (both); an engine
# lists its own selectors for each role. No size, space, position, display or order.
FRAME = "box-shadow: inset 0 0 0 1px $border !important;"     # Breeze's 1 px frame, drawn inside: no size change
ROLES = {
    "page": ("background-color: $bg !important; color: $text !important;", ""),
    "clear": ("background-color: transparent !important;", ""),
    "bar": ("background-color: $surface !important; color: $text !important; border-color: $border !important;",
            "border-radius: 0 !important; box-shadow: none !important;"),
    "field": ("background-color: $raised !important; color: $text !important; border-color: $border !important;",
              "border-radius: 6px !important; " + FRAME),
    "card": ("background-color: $surface !important; color: $text !important; border-color: $border !important;",
             "border-radius: 8px !important; " + FRAME),
    "menu": ("background-color: $raised !important; color: $text !important; border-color: $border !important;",
             "border-radius: 5px !important; " + FRAME),
    "button": ("background-color: $surface !important; color: $text !important; border-color: $border !important;",
               "border-radius: 5px !important; " + FRAME),
    # each result as a sober KDE card (the owner's mock-up of 2026-12-02): its own space inside and
    # between cards, nothing else of the page moves
    "result": ("background-color: $surface !important;",
               "border-radius: 8px !important; " + FRAME + " padding: 14px 18px !important;"
               " margin: 0 0 12px 0 !important;"),
    "hover": ("background-color: $hover !important;", ""),
    # a page's big photo or pattern behind the search (Bing's, Brave's): the plain page instead
    "nobg": ("", "background-image: none !important; background-size: 0 0 !important;"),
    "text": ("color: $text !important;", ""),
    "muted": ("color: $muted !important;", ""),
    "line": ("border-color: $border !important;", ""),
    "tab": ("color: $muted !important;", "border-radius: 5px !important;"),
    "tab_on": ("color: $accent !important; border-color: $accent !important;", ""),
    "url": ("color: $muted !important;", ""),
    "link": ("color: $accent !important;", ""),
    "icon": ("fill: $muted !important; color: $muted !important;", ""),
}
ORDER = ("nobg", "page", "clear", "bar", "field", "card", "result", "menu", "button", "hover", "line", "text",
         "muted", "url", "icon", "tab", "tab_on", "link")


# dark: the dark mode's colours everywhere but these (the owner's mock-up): the results' cards,
# their titles and the chosen tab
DARK_TINTED = ("result", "link", "tab_on")


def _rules(roles, scope, variables=None, colours=True, name=""):
    out = [COMMON_SHAPES % {"s": scope}]
    if variables and colours:
        out.append("html:root { %s }" % " ".join("%s: $%s !important;" % kv for kv in variables.items()))
    if roles.get("self") and colours:
        out.append("%s { %s }" % (scope, roles["self"]))
    if roles.get("logo_hide"):
        # no room for the name: the logo goes, nothing in its place
        out.append("%s :where(%s) > :is(svg, img, picture, span, div, i, h1) { display: none !important; }" % (scope, " ".join(roles["logo_hide"].split())))
    if name and (roles.get("logo") or roles.get("logo_home") or roles.get("logo_small")):
        # the engine's logo gives way to its name, in KDE's way (the owner's mock-up of 2026-12-02)
        for key, size in (("logo_small", 13), ("logo", 22), ("logo_home", 30)):
            if roles.get(key):
                sel = " ".join(roles[key].split())
                out.append("%s :where(%s) > :is(svg, img, picture, span, div, i, h1) { display: none !important; }" % (scope, sel))
                out.append("%s :where(%s) { width: max-content !important; max-width: none !important;"
                           " overflow: visible !important; }" % (scope, sel))
                out.append("%s :where(%s)::after { content: %s; font: 700 %dpx/1.25 'Noto Sans', sans-serif;"
                           " color: $accent !important; white-space: nowrap; }" % (scope, sel, json.dumps(name), size))
    if roles.get("promo"):
        # the engine's advertising of its own products (the owner: clean pages)
        out.append("%s :where(%s) { display: none !important; }" % (scope, " ".join(roles["promo"].split())))
    for role in ORDER:
        sel = roles.get(role)
        if not sel:
            continue
        sel = " ".join(sel.split())
        colour, shape = ROLES[role]
        tinted = colours or role in DARK_TINTED
        decl = " ".join(d for d in ((colour if tinted else ""), shape) if d)
        if role == "link":
            if not tinted:
                continue
            # a link and what its title is written in (not the text under a title in the same link);
            # a visited one in its own colour
            for state, d in (("", colour), (":visited", "color: $visited !important;")):
                a = "%s :where(%s)%s" % (scope, sel, state)
                out.append("%s, %s :where(h2, h3, h2 span, h3 span), %s > span { %s }" % (a, a, a, d))
            continue
        if not decl:
            continue
        if role == "hover":
            out.append("%s :where(%s):hover { %s }" % (scope, sel, decl))
            continue
        out.append("%s :where(%s) { %s }" % (scope, sel, decl))
        if role == "field":
            out.append("%s :where(%s):focus-within { %s }" % (scope, sel, FOCUSED))
    return "\n".join(out)


# Each engine: exact hosts (never a suffix), exact paths, and its selectors for
# each role (and, where the site draws itself from colour variables, those).
# Read from the live pages in December 2026 (tests/searchtheme/README.md says
# which pages could be seen from where); a selector that finds nothing does nothing.
ENGINES = {
    "Startpage": {
        "hosts": ("startpage.com", "www.startpage.com"),
        "paths": ("/", "/do/search", "/sp/search", "/do/dsearch", "/sp/dsearch",
                  "/do/settings", "/sp/settings", "/settings"),
        "roles": {
            # the logo's button in every language (its title is translated)
            "logo": ".home-btn-logo button[role='link'], .page-header-logo button[role='link']",
            "logo_home": ".home-redesign-logo button[role='link']",
            "promo": ".go-ad-free-button-wrapper, .ad-free-promo-card, .home-redesign-install-promo, .holiday-deal-card,"
                     " [class*='pa-amp'],"
                     " .feedback-widget",
            "result": ".w-gl > .result, .w-gl > div > .result, .vo-bg .result, article.news-article",
            "page": "main#home, header#home-redesign-header, #root",
            "bar": "header, .page-header, .settings-nav, nav.mobile-nav",
            "field": ".search-form-container, select.form-select",
            "menu": "[data-testid='hamburger-menu-drawer'], .dropdown-menu, [role='listbox'], [role='menu']",
            "card": "#sidebar .result, .ad-free-promo-card, .holiday-deal-card, .home-redesign-install-promo,"
                    " .section-options, .image-result, .wiki-qi-container",
            "button": ".see-more-btn, .login-button-wrapper button, .feedback-button, button.expander,"
                      " .private-search-dropdown button, .dropdown-button",
            "line": ".search-section, .products-section, .resources-section, label.field-label",
            "text": ".description, .section-title, .field-title, .image-quick-details, .headline,"
                    " .hamburger-drawer-content, .link-text",
            "muted": ".w-gl-attribution, .hamburger-subsection-title, .field-subtitle, .header-nav-item-text,"
                     " .settings-nav .nav-item a, .w-gl-attribution",
            "url": ".wgl-display-url, .wgl-site-title, .wgl-display-url .link-text, .wgl-site-title .link-text",
            "tab_on": ".settings-nav .nav-item.active a, .vertical-link-container.active .header-nav-item-text,"
                      " .header-nav-item.active .header-nav-item-text, [aria-current='page'] .header-nav-item-text",
            "link": "a.result-title, a.result-link, a.wiki-attr, .field-subtitle a,"
                    " a[data-testid='vid-link'], a.news-article-title-link",
        },
    },
    "DuckDuckGo": {
        "hosts": ("duckduckgo.com", "www.duckduckgo.com", "html.duckduckgo.com", "lite.duckduckgo.com"),
        "paths": ("/", "/html", "/html/", "/lite", "/lite/", "/settings", "/settings/"),
        "vars": {
            "--theme-col-bg-page": "bg", "--ds-surface-canvas": "bg", "--theme-col-bg-header": "surface",
            "--theme-col-bg-ui": "surface", "--result-item-bg": "bg", "--theme-col-bg-card": "surface",
            "--theme-col-bg-card-header": "raised", "--theme-col-bg-search": "raised",
            "--theme-col-bg-textarea": "raised", "--theme-col-bg-modal": "raised",
            "--theme-col-bg-header-modal": "surface", "--theme-col-bg-ui-active": "hover",
            "--theme-col-txt-title": "accent", "--theme-col-txt-title-visited": "visited",
            "--theme-col-txt-snippet": "text", "--theme-col-txt-url": "muted",
            "--theme-col-txt-url-domain": "muted", "--theme-col-txt-url-path": "muted",
            "--theme-col-txt-card": "text", "--theme-col-txt-card-title": "text",
            "--theme-col-txt-card-subtitle": "text", "--theme-col-txt-card-body": "text",
            "--theme-col-txt-card-body-light": "muted", "--theme-col-txt-card-aside": "muted",
            "--theme-col-txt-tertiary": "muted", "--theme-col-txt-msg": "text",
            "--theme-col-txt-header-link": "muted", "--theme-col-txt-search-input": "text",
            "--theme-col-txt-textarea": "text", "--theme-col-border-ui": "border",
            "--theme-col-separator": "border", "--theme-col-header-divider": "border",
            "--theme-col-card-inner-border": "border", "--theme-col-border-card-nested": "border",
            "--theme-col-bg-result-item-divider": "border", "--theme-col-txt-large-tab": "text",
            "--theme-col-border-large-tab-selected": "accent", "--theme-col-bg-expandcollapse": "surface",
            "--theme-col-txt-expandcollapse": "text", "--theme-col-border-expandcollapse": "border",
            "--theme-col-bg-button-expandcollapse": "raised", "--theme-col-txt-qna-answer": "text",
            "--theme-col-bg-pill": "surface", "--col-new-blue-dark": "accent",
        },
        "roles": {
            "logo_small": "a#header-logo-wrapper, a.header__logo-wrap",
            "promo": "ul[class*='cta-cards'], h1[class*='desktop-headline'], [data-testid='social-proof'],"
                     " [data-testid^='home-desktop-custom'], section[data-testid='below-the-fold'],"
                     " [data-testid^='floating-feedback'], .set-browser-promo,"
                     " [data-testid='duckai-drawer-promotion'] > [class*='__drawer'], li[data-layout='ad']",
            # the results' bar has room for the duck only: it stays
            "logo_home": "a[href='/about']:has(> span > svg[aria-label='DuckDuckGo'])",
            "result": "li[data-layout='organic'] > article, [data-testid='result'], ol > li > article",
            "page": "#__next > main, main[data-testid='home-desktop'], #home-below-the-fold,"
                    " body#pg-settings, .site-wrapper, #react-layout, #web_content_wrapper",
            "bar": "#header_wrapper, [data-testid='header'], .header-wrap",
            "field": "[data-testid='search-form-input-wrapper'], body#pg-settings form#search_form,"
                     " #search_form_input_homepage,"
                     " .search-wrap--home, [class*='search-toggle-box'][class*='__wrap'], select.frm__select,"
                     " .frm__select",
            "menu": "[role='menu'], nav[data-testid='sidemenu'], .nav-menu--slideout, [role='listbox'],"
                    " .modal__box, .dropdown__box",
            "card": "[data-testid='about'], [data-testid='collapsed'], [class*='duckai-drawer-promotion'][class*='__drawer'],"
                    " .set-main, .set-side .frm",
            "button": "button[data-testid='react-carousel-next'], button[data-testid='react-carousel-prev'],"
                      " [data-testid='cta-setdefault-button'], [data-testid='home-customize-trigger']",
            "text": "[data-result='snippet'], [data-testid='result-snippet'], .set-main, .frm__label",
            "url": "[data-testid='result-extras-url-link'], [data-testid='result-extras-url-link'] span",
            "muted": ".nav-menu__heading, .frm__label__sub",
            "line": "#header_wrapper, .set-main .frm__row",
            "link": "a[data-testid='result-title-a'], [data-testid='result'] ul li a, figcaption a,"
                    " [data-testid='about'] a, a.result__a, a.result-link, li > article > a",
        },
    },
    "Brave Search": {
        "hosts": ("search.brave.com",),
        "paths": ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "roles": {
            "logo_hide": "a.nav-logo",
            "promo": ".download-cta, #usage-metrics-notice",
            # the results' bar has room for the lion only: it stays; the settings' bar has room for the name
            "logo": "a#nav-logo",
            "logo_home": "a.ntp-logo",
            "result": "#mixed-main > .snippet[data-type='web'], #mixed-main > .snippet[data-type='news']",
            "page": "#main, main, .layout-main, body > div",
            "bar": "header#site-header, header, div#nav-tabs, footer",
            "field": "form#searchform, select",
            "menu": "[role='menu'], [role='listbox'], .dropdown-menu, .popover, dialog",
            "card": "section#infobox, article, .infobox-card, .enrichment-card-item, .video-cluster-grid a,"
                    " .sidebar-lip, .card, .settings-card, .site-name-wrapper .favicon-wrapper",
            "button": "#submit-llm-button, .deep-link, button#map-picker, #search-elsewhere-providers a,"
                      " .video-cluster-grid-view-all a, button[data-testid='buttonShowMore']",
            "line": "div#nav-tabs, header#site-header, #search-elsewhere-providers a, section#infobox,"
                    " .infobox-profiles-body a",
            "text": ".t-primary, .snippet .description, .generic-snippet .content",
            "muted": ".t-secondary, .t-tertiary",
            "url": "cite.snippet-url, cite.snippet-url span",
            "tab": "ul#primary-tabs a, ul#primary-tabs button",
            "tab_on": "ul#primary-tabs [aria-current='page'], ul#primary-tabs .active, ul#primary-tabs .selected",
            "link": ".snippet a.title, a.svelte-14r20fy .title, .search-snippet-title, .t-interactive,"
                    " a.heading-serpresult, .result-header, a.l1 .title",
        },
    },
    "Qwant": {
        "hosts": ("qwant.com", "www.qwant.com"),
        "paths": ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "roles": {
            "promo": "[data-testid='heroTiles'], ._1zwSB, .iKLGI, [data-testid='adResult']",
            "logo": "a[href='/']:has(> svg[aria-label='Qwant'])",
            "logo_home": "div:has(> svg[aria-label='Qwant'])",
            "result": "[data-testid='webResult'], [data-testid='newsResult']",
            # its page wrappers have only build names (December 2026); a name gone does nothing
            "page": "main#main-content, main#main-content > section, main, .uc0Fb, ._12tmI, .FKS1j",
            "bar": "header, [data-testid='header']",
            "field": "form[data-testid='mainSearchBar'], select",
            "menu": "[role='menu'], [role='listbox'], [role='dialog'], [data-testid='settingsPanel']",
            "card": "[data-testid='tileItem'] > div, [data-testid='webResult'] [data-testid='thumbnail'],"
                    " [data-testid='sidebar'], aside",
            "button": "button[data-testid='buttonShowMore'], button[data-testid='toggleFiltersButton']",
            "tab": "a[data-testid$='NavItem']",
            "tab_on": "a[data-testid$='NavItem'][aria-current='page']",
            "line": "a[data-testid$='NavItem']",
            "text": "[data-testid='webResult'] p, [data-testid='webResult'] [data-testid='desc']",
            "muted": "[data-testid='webResult'] [data-testid='domain'], [data-testid='TileTitle']",
            "link": "[data-testid='webResult'] a[data-testid='serTitle'], [data-testid='webResult'] h2 a,"
                    " a[data-testid='serTitle'], [data-testid='newsResult'] a, [data-testid='videoResult'] a",
        },
    },
    "Ecosia": {
        "hosts": ("ecosia.org", "www.ecosia.org"),
        "paths": ("/", "/search", "/images", "/videos", "/news", "/settings"),
        "roles": {
            "promo": "[data-test-id='ad-result'], .ad-result",
            "logo": "a.logo, a[data-test-id='logo']",
            "result": "[data-test-id='mainline-result-web'], .mainline__result-wrapper",
            "page": "#__nuxt, #__layout, main, .layout, .layout__content",
            "bar": "header, .main-header, .search-navigation, .navigation",
            "field": "form[role='search'], select",
            "menu": "[role='menu'], [role='listbox'], .dropdown__content, .modal__content, .main-nav__dropdown",
            "card": ".entity-card, .card, aside .sidebar-card, .settings-section, .settings-item",
            "button": ".button--secondary, .button--tertiary",
            "line": ".search-navigation, .settings-item",
            "text": ".result__description, .result-snippet, .web-result__description",
            "url": ".result__link, .result-url, .web-result__url, .result__url",
            "tab": ".search-navigation__item a, .search-navigation a",
            "tab_on": ".search-navigation__item--active a, .search-navigation [aria-current='page']",
            "link": "a.result__title, .result__title a, .result-title, a[data-test-id='result-link'],"
                    " .mainline__result-wrapper h2 a",
        },
    },
    "Mojeek": {
        "hosts": ("mojeek.com", "www.mojeek.com"),
        "paths": ("/", "/search", "/images", "/news", "/preferences"),
        "roles": {
            "promo": ".pop-in, .hmpg-ad",
            "logo": "a:has(> img[alt='Mojeek'])",
            "result": "ul.results-standard > li",
            "page": ".container, main, #page, .wrapper",
            "bar": ".header, header, .search-header, footer, .footer",
            "field": "form[name='sf1'] input[name='q'], form[role='search'] input[name='q'], select",
            "menu": "[role='menu'], .dropdown-menu, .menu, .nav-drop",
            "card": ".info-box, .box, .preferences .tab-content, .sidebar .card, .homepage-info .tile, .tile",
            "button": "button.btn-secondary, .btn-default, .tab",
            "line": ".results-standard li, .tabs, .tab",
            "text": ".results-standard p.s, ul.results-standard li p, .s",
            "url": ".results-standard p.i, .results-standard .url, p.i, .i",
            "tab": ".search-nav a, .header-nav a, .nav a",
            "tab_on": ".search-nav a.active, .nav a.active, .tab.active, [aria-current='page']",
            "link": ".results-standard h2 a, a.title, a.ob, .news-results h2 a",
        },
    },
    "Google": {
        "hosts": ("google.com", "www.google.com", "google.it", "www.google.it",
                  "google.de", "www.google.de", "google.fr", "www.google.fr",
                  "google.co.uk", "www.google.co.uk", "google.es", "www.google.es"),
        "paths": ("/", "/search", "/webhp", "/preferences", "/imghp"),
        "roles": {
            "promo": "#tads, #bottomads, #tvcap",
            "logo": "a#logo, a:has(> svg[aria-label='Google'])",
            "logo_home": "div:has(> svg[aria-label='Google'][role='img'])",
            "result": "#rso > .MjjYud > div > .g, #rso > .g",
            "page": "#main, #rcnt, #cnt, .L3eUgb, #center_col, #search, #botstuff, #appbar, #fbar, .sfbg,"
                    " #searchform .sfbg, c-wiz",
            "bar": "#searchform, .minidiv .sfbg, #top_nav, #hdtb, .Ehjrsb, #sfooter, #fbar",
            "field": ".RNNXgb",
            "menu": "[role='menu'], [role='listbox'], g-menu, .tF2Cxc g-menu, .aajZCb, .UUbT9, .erkvQe",
            "card": ".kp-wholepage, .kp-blk, .ULSxyf, .TzHB6b, .liYKde, .xpdopen .ifM9O, g-section-with-header",
            "button": ".FPdoLc input[type='submit'], .gNO89b, .RNmpXc, .lJ9FBc input",
            "line": "#appbar, #top_nav, .RNNXgb, .kp-wholepage, .ULSxyf",
            "text": ".VwiC3b, .VwiC3b span, .IsZvec, .s3v9rd, .MUxGbd, .yXK7lf",
            "muted": ".LEwnzc, .YrbPuc, .MUxGbd.lyLwlc, .B6fmyf .VuuXrf",
            "url": "cite, cite span, .qLRx3b, .tjvcx, .VuuXrf",
            "tab": "#hdtb a, .crJ18e a, [role='navigation'] [role='listitem'] a",
            "tab_on": "#hdtb [aria-current='page'], .crJ18e [aria-current='page'], [role='navigation'] [selected],"
                      " #hdtb [aria-selected='true']",
            "link": "#search a h3, #rso a h3, #rso .yuRUbf a, #botstuff a h3, .LC20lb, .fl a, a.fl",
        },
    },
    "Bing": {
        "hosts": ("bing.com", "www.bing.com"),
        "paths": ("/", "/search", "/images/search", "/videos/search", "/news/search",
                  "/account/general"),
        "roles": {
            "promo": "#id_rh_w, #sb_feedback_floating, #fbpgbt, .msnpeek, #img_cont, li.b_ad, .b_ad,"
                     " .hp_top_cover_dim, .hp_media_container_gradient, #hp_container .topLeft,"
                     " #hp_container .topRight, #hp_container .bottom",
            "nobg": "#hp_top_cover, #img_cont",
            "logo": "a.b_logoArea",
            "result": "#b_results > li.b_algo, #b_results > li.b_ans:not(.b_top)",
            "page": "#b_content, #b_results, .b_respl, #vm_c, #mmComponent_images_1, .dg_b, .me_content,"
                    " #algocore, .news-main, #main",
            "bar": "header#b_header, #b_header, #rfPane, .b_scopebar, #b_scopeBar, footer#b_footer, #b_footer",
            "field": "div[role='search'], .b_searchboxForm, #sb_form .b_searchboxForm, input#id_a",
            "menu": "[role='menu'], [role='listbox'], #id_d, .b_dropdown, .sa_as, #sw_as, .ftrPane, .flyout",
            "card": "#b_context .b_ans, .b_entityTP, #b_context li.b_ans, .me_sectioncontent, .regionItem,"
                    " a[role='option'], .news-card, .newsitem, .b_algoSlug + .b_vlist2col, li.b_ans .b_focusTextLarge",
            "button": "li#imgcrtr_key, li#imgsaves_key, span#fltIdtCon, a[role='switch'], .b_toggle",
            "line": "header#b_header, #b_results > li, .me_section, .b_scopebar",
            "text": ".b_caption p, .b_lineclamp2, .b_lineclamp3, .b_lineclamp4, .snippet, .me_content",
            "muted": ".b_attribution, .news_dt, .source, .b_factrow",
            "url": "cite, .b_attribution cite, .tptt, .tpmeta",
            "tab": ".b_scopebar li a, #b-scopeListItem-web a, ul#b_primary_nav a",
            "tab_on": ".b_scopebar li.b_active a, .b_scopebar [aria-current='page'], ul#b_primary_nav .b_active a",
            "link": "#b_results h2 a, .b_algo h2 a, .b_title a, a.title, .news-card a.title, .mc_vtvc_title,"
                    " .b_ans h2 a",
        },
    },
    "Wikipedia": {
        "hosts": ("it.wikipedia.org", "en.wikipedia.org", "de.wikipedia.org",
                  "fr.wikipedia.org", "es.wikipedia.org", "www.wikipedia.org"),
        "paths": ("/", "/w/index.php", "/wiki/Special:Search", "/wiki/Speciale:Ricerca",
                  "/wiki/Spezial:Suche", "/wiki/Sp%C3%A9cial:Recherche", "/wiki/Especial:Buscar"),
        "roles": {
            "promo": "[id^='portalBanner'], .banner-overlay, .app-badges",
            "logo": "a.mw-logo",
            "logo_home": ".central-textlogo",
            "result": ".mw-search-result",
            "page": ".mw-page-container, .mw-body, .vector-body, body#www-wikipedia-org, .central-featured,"
                    " .mw-page-container-inner, #content",
            "bar": ".vector-header-container, .mw-header, .vector-sticky-header, .mw-footer-container,"
                   " .footer, .vector-page-toolbar",
            "field": "#searchInput, .cdx-text-input__input, .search-input input, .oo-ui-inputWidget-input, select",
            "menu": ".vector-menu-content, .vector-dropdown-content, .cdx-menu, .suggestions-results,"
                    " .oo-ui-menuSelectWidget, .vector-pinnable-element",
            "card": ".mw-search-profile-tabs, .lang-list-content, #js-lang-list-button, .search-types,"
                    " .mw-search-results-info, .mw-search-interwiki-results, #mw-interwiki-results",
            "button": ".cdx-button:not(.cdx-button--action-progressive), .lang-list-button, .pure-button:not(.pure-button-primary-progressive)",
            "line": ".mw-search-result, .mw-search-formheader, .vector-header-container, .mw-footer",
            "text": ".searchresult, .mw-search-result-data, .central-textlogo__image, .mw-search-formheader",
            "muted": ".mw-search-result-data, .mw-search-createlink, .localized-slogan, .central-featured-lang small",
            "tab": ".search-types a",
            "tab_on": ".search-types .current a",
            "link": ".mw-search-result-heading a, .mw-search-results a, .central-featured-lang a,"
                    " .mw-search-createlink a, .mw-search-interwiki-results a, .mw-search-pager a, #mw-search-top-table a",
        },
    },
    "YouTube": {
        "hosts": ("youtube.com", "www.youtube.com"),
        "paths": ("/results",),
        # a single-page app: its search results and the bar above them, only while the results are shown
        # (webview.py takes the sheet away as the address leaves them: never a video's page)
        "scope": ":is(ytd-search, ytd-masthead)",
        "roles": {
            "result": "ytd-video-renderer, ytd-channel-renderer, ytd-playlist-renderer",
            "self": "background-color: $bg !important;",
            "page": "#container, #contents, ytd-section-list-renderer, ytd-two-column-search-results-renderer,"
                    " ytd-item-section-renderer",
            "bar": "ytd-search-header-renderer, #header, ytd-search-sub-menu-renderer",
            "menu": "tp-yt-paper-dialog, ytd-search-filter-group-renderer",
            "card": "ytd-shelf-renderer, ytd-horizontal-card-list-renderer, ytd-universal-watch-card-renderer",
            "button": "yt-chip-cloud-chip-renderer:not([selected]), chip-shape button:not([aria-selected='true'])",
            "tab_on": "yt-chip-cloud-chip-renderer[selected], chip-shape button[aria-selected='true']",
            "text": "#video-title, #description-text, .metadata-snippet-text, yt-formatted-string#title,"
                    " #channel-title, h3",
            "muted": "#metadata-line span, #channel-name, ytd-channel-name a, .inline-metadata-item,"
                     " #byline-container, ytd-badge-supported-renderer",
            "link": "a#video-title, #video-title-link, a#channel-name, ytd-channel-name a",
        },
    },
}


def _parts(url):
    try:
        parts = urlsplit(url)
        if (parts.scheme != "https" or not parts.hostname
                or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443)):
            return None
        return parts
    except (TypeError, ValueError):
        return None


def engine_for(url):
    """The engine whose search pages this address is, or None for any other page."""
    parts = _parts(url)
    if parts is None:
        return None
    for name, eng in ENGINES.items():
        if parts.hostname not in eng["hosts"] or (parts.path or "/") not in eng["paths"]:
            continue
        if name == "Wikipedia" and parts.path == "/w/index.php":
            params = parse_qs(parts.query, keep_blank_values=True)
            if "search" not in params or any(k in params for k in ("action", "diff", "oldid", "title")):
                return None
        if name == "YouTube" and not parse_qs(parts.query).get("search_query"):
            return None
        return name
    return None


def engine_of_host(host):
    """The engine whose host this is (any path), or None."""
    host = (host or "").lower()
    for name, eng in ENGINES.items():
        if host in eng["hosts"]:
            return name
    return None


def _palette(dark, overrides):
    colours = dict(PALETTES[bool(dark)])
    for key, value in (overrides or {}).items():
        if key not in colours or key == "scheme" or not isinstance(value, str) \
                or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
            raise ValueError("Invalid search theme colour")
        colours[key] = value
    return colours


def _palette_css(name, dark, overrides=None):
    """The whole sheet of one engine in one palette, before the two are put together."""
    eng = ENGINES[name]
    c = _palette(dark, overrides)
    scope = eng.get("scope") or "html:root"
    text = ("" if eng.get("scope") or dark else COMMON_COLOURS) + _rules(eng["roles"], scope, eng.get("vars"),
                                                                       not dark, name)
    if dark and not eng.get("scope"):
        text = "html:root { color-scheme: dark; }\n" + text
    return re.sub(r"\$([a-z]+)", lambda m: c[m.group(1)], text).strip()


def _split(css):
    """The rules of a sheet, one string each (a rule may span lines)."""
    rules, cur = [], ""
    for line in css.splitlines():
        cur += line + "\n"
        if "{" in cur and cur.count("{") == cur.count("}"):
            rules.append(cur.strip())
            cur = ""
    return rules


def css_for(name, dark=False, overrides=None):
    """The style sheet of one engine; unknown names are refused.

    dark: the page is made dark by I.K.E. (its dark mode for pages, the Dark Engine or the
    engine's own): the dark palette. Otherwise the light palette, but only while the system is
    light: on a dark desktop an engine that follows it (Startpage, Google, YouTube...) is dark by
    itself, and light colours over it gave light text on a white field (the owner, 2026-12-03,
    Startpage's search field); there the sheet follows the site and gives the dark palette."""
    if dark:
        return _palette_css(name, True, overrides)
    light = _split(_palette_css(name, False, overrides))
    darkr = _split(_palette_css(name, True, overrides))
    both = [r for r in light if r in darkr]
    only_light = [r for r in light if r not in both]
    only_dark = [r for r in darkr if r not in both]
    out = list(both)
    if only_light:
        out.append("@media not (prefers-color-scheme: dark) {\n%s\n}" % "\n".join(only_light))
    if only_dark:
        out.append("@media (prefers-color-scheme: dark) {\n%s\n}" % "\n".join(only_dark))
    return "\n".join(out)


_JS = """(function (cfg) {
  if (window.top !== window) return false;
  var D = Object.getOwnPropertyDescriptor(Document.prototype, 'adoptedStyleSheets');
  if (!D || !D.get || !D.set) return false;
  var sheet = window.%(key)s || null;
  var loc = window.location, q = new URLSearchParams(loc.search);
  var allowed = !!cfg && loc.protocol === 'https:' && !loc.username && !loc.password
    && (!loc.port || loc.port === '443')
    && cfg.hosts.indexOf(loc.hostname) >= 0 && cfg.paths.indexOf(loc.pathname) >= 0
    && (cfg.name !== 'Wikipedia' || loc.pathname !== '/w/index.php'
      || (q.has('search') && !['action', 'diff', 'oldid', 'title'].some(function (k) { return q.has(k); })))
    && (cfg.name !== 'YouTube' || !!q.get('search_query'));
  var list = D.get.call(document);
  if (!allowed) {
    if (sheet && list.indexOf(sheet) >= 0) D.set.call(document, list.filter(function (s) { return s !== sheet; }));
    return false;
  }
  if (!sheet) {
    sheet = window.%(key)s = new CSSStyleSheet();
    sheet.__ikeKeep = true;
  }
  if (sheet.__ikeCss !== cfg.css) { sheet.replaceSync(cfg.css); sheet.__ikeCss = cfg.css; }
  if (list.indexOf(sheet) < 0) D.set.call(document, list.concat([sheet]));
  return true;
})(%(cfg)s);"""


def script_for(url, dark=False, overrides=None):
    """Apply (or take away) the theme in the document shown now; run in ApplicationWorld.
    Any address outside the engines' search pages gives the removal."""
    name = engine_for(url)
    if name is None:
        return removal_script()
    return _script(name, dark, overrides)


def _script(name, dark, overrides=None):
    eng = ENGINES[name]
    cfg = json.dumps({"name": name, "hosts": list(eng["hosts"]), "paths": list(eng["paths"]),
                      "css": css_for(name, dark, overrides)}, ensure_ascii=True)
    return _JS % {"key": STYLE_KEY, "cfg": cfg}


def removal_script():
    return _JS % {"key": STYLE_KEY, "cfg": "null"}


def profile_source(name, hosts, dark):
    """The profile script of one engine for some of its hosts: Qt WebEngine runs it
    only on those hosts (@match), the document checks its address again."""
    meta = "\n".join("// @match https://%s/*" % h for h in hosts)
    return "// ==UserScript==\n%s\n// ==/UserScript==\n%s" % (meta, _script(name, dark))


_state = {}            # id(profile): {script name: source}
_memo = {}             # the last palettes' scripts (wanted_scripts)
used = False           # turned on in this run: a page may hold the sheet (webview.py takes it away)


def wanted_scripts(dark_for):
    """{script name: source} for the profiles: one script per engine and palette,
    each host in the palette its page has (dark_for(host): dark or not)."""
    marks = tuple(bool(dark_for(host)) for eng in ENGINES.values() for host in eng["hosts"])
    if _memo.get("marks") == marks:
        return _memo["out"]
    out, it = {}, iter(marks)
    for name, eng in ENGINES.items():
        groups = {}
        for host in eng["hosts"]:
            groups.setdefault(next(it), []).append(host)
        for dark, hosts in groups.items():
            key = "%s:%s:%s" % (SCRIPT_NAME, name, "dark" if dark else "light")
            out[key] = profile_source(name, hosts, dark)
    _memo.update(marks=marks, out=out)
    return out


def sync(profile, dark_for, enabled):
    """Keep a profile's scripts as the switch and the palettes say; cheap when nothing changed."""
    global used
    have = _state.get(id(profile), {})
    if not enabled and not have:
        return False                    # off, as it is: nothing computed
    used = used or bool(enabled)
    want = wanted_scripts(dark_for) if enabled else {}
    if want == have:
        return False
    from PyQt6.QtWebEngineCore import QWebEngineScript
    scripts = profile.scripts()
    for s in list(scripts.toList()):
        n = s.name()
        if (n == SCRIPT_NAME or n.startswith(SCRIPT_NAME + ":")) and want.get(n) != have.get(n):
            scripts.remove(s)
    for key, source in want.items():
        if have.get(key) == source:
            continue
        s = QWebEngineScript()
        s.setName(key)
        s.setSourceCode(source)          # reads the @match lines
        try:
            s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
        except AttributeError:
            s.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        s.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
        s.setRunsOnSubFrames(False)
        scripts.insert(s)
    _state[id(profile)] = want
    return True
