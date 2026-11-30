"""The ways pages draw buttons (and what looks like one: links made buttons, chips, tabs,
pagination, icon buttons, the buttons of cookie banners and sign-in), the third part of the
technique catalogue (techniques.py): what makes a button's shape and its label visible (the
owner, 2026-11-30: "buttons that may be hard to see after the rendering").

Kind, besides techniques.py's:
  button  each .v is a button: its label against its own fill, and its edge (its fill or the
          ring of its border and shadow) against the page around it, each at least as well as
          without dark mode (or 4.5:1 for the label, 1.5:1 for the edge)
"""

ROW = "#c .row{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:10px}"
BTN = (".v{display:inline-flex;align-items:center;justify-content:center;font:600 14px sans-serif;"
       "padding:8px 14px;cursor:pointer;line-height:1.2}")
T = '<p class="t">The quick brown fox reads well here</p>'
PHOTO = "/assets/photo.jpg"


def row(*items):
    return T + '<div class="row">' + "".join(items) + "</div>"


def b(text="Button", cls="", tag="button", extra=""):
    return '<%s class="v %s"%s>%s</%s>' % (tag, cls, extra, text, tag)


_CASES = [
    # --- fills -----------------------------------------------------------------------------------
    ("btn-solid", "buttons", "button", BTN + ".v{background:#0d6efd;color:#fff;border:0;border-radius:6px}", row(b())),
    ("btn-subtle", "buttons", "button", BTN + ".v{background:#f1f3f4;color:#202124;border:0;border-radius:6px}", row(b())),
    ("btn-subtle-alpha", "buttons", "button", BTN + ".v{background:rgba(0,0,0,.06);color:#111;border:0;border-radius:6px}", row(b())),
    ("btn-white-on-grey", "buttons", "button", "#c{background:#f0f2f5}" + BTN + ".v{background:#fff;color:#050505;border:0;border-radius:6px}",
     row(b())),
    ("btn-yellow", "buttons", "button", BTN + ".v{background:#ffd814;color:#0f1111;border:1px solid #fcd200;border-radius:20px}", row(b("Add to cart"))),
    ("btn-gradient", "buttons", "button", BTN + ".v{background:linear-gradient(#f7f8fa,#e7e9ec);color:#111;border:1px solid #adb1b8;border-radius:3px}",
     row(b())),
    ("btn-gloss", "buttons", "button", BTN + ".v{position:relative;background:#2e7d32;color:#fff;border:0;border-radius:8px;overflow:hidden}"
     ".v::after{content:'';position:absolute;inset:0 0 50% 0;background:linear-gradient(rgba(255,255,255,.35),rgba(255,255,255,0))}", row(b())),
    # --- borders and outlines ------------------------------------------------------------------------
    ("btn-outline", "buttons", "button", BTN + ".v{background:transparent;color:#0d6efd;border:1px solid #0d6efd;border-radius:6px}", row(b())),
    ("btn-outline-grey", "buttons", "button", BTN + ".v{background:#fff;color:#24292f;border:1px solid #d0d7de;border-radius:6px}", row(b())),
    ("btn-outline-light", "buttons", "button", BTN + ".v{background:transparent;color:#333;border:1px solid #e5e5e5;border-radius:6px}", row(b())),
    ("btn-outline-current", "buttons", "button", BTN + ".v{background:none;color:#444;border:2px solid currentColor;border-radius:999px}", row(b())),
    ("btn-outline-alpha", "buttons", "button", BTN + ".v{background:none;color:#111;border:1px solid rgba(0,0,0,.15);border-radius:6px}", row(b())),
    ("btn-ghost", "buttons", "button", BTN + ".v{background:none;color:#0969da;border:0}", row(b("Ghost"))),
    ("btn-underline-tab", "buttons", "button", BTN + ".v{background:none;color:#555;border:0;border-bottom:2px solid transparent}"
     ".v.on{color:#111;border-bottom-color:#fd8c73}", row(b("Tab", "on"), b("Other"))),
    # --- shadows -----------------------------------------------------------------------------------
    ("btn-shadow-ring", "buttons", "button", BTN + ".v{background:#fff;color:#111;border:0;border-radius:8px;box-shadow:0 0 0 1px rgba(0,0,0,.12)}", row(b())),
    ("btn-elevation", "buttons", "button", BTN + ".v{background:#fff;color:#1a73e8;border:0;border-radius:4px;"
     "box-shadow:0 1px 2px rgba(60,64,67,.3),0 1px 3px 1px rgba(60,64,67,.15)}", row(b())),
    ("btn-shadow-only", "buttons", "button", BTN + ".v{background:#fff;color:#222;border:0;border-radius:10px;box-shadow:0 4px 14px rgba(0,0,0,.12)}",
     row(b())),
    ("btn-inset", "buttons", "button", BTN + ".v{background:#f6f8fa;color:#24292f;border:0;border-radius:6px;box-shadow:inset 0 0 0 1px rgba(31,35,40,.15)}",
     row(b())),
    ("btn-ring-vars", "buttons", "button", BTN + ".v{--tw-ring-color:rgb(209 213 219);--tw-ring-shadow:0 0 0 1px var(--tw-ring-color);"
     "background:#fff;color:#111827;border:0;border-radius:6px;box-shadow:var(--tw-ring-shadow)}", row(b())),
    # --- layers and effects --------------------------------------------------------------------------
    ("btn-state-layer", "buttons", "button", BTN + ".v{position:relative;background:#6750a4;color:#fff;border:0;border-radius:20px}"
     ".v::before{content:'';position:absolute;inset:0;border-radius:inherit;background:#fff;opacity:.08}", row(b())),
    ("btn-before-fill", "buttons", "button", BTN + ".v{position:relative;z-index:0;background:none;color:#fff;border:0}"
     ".v::before{content:'';position:absolute;inset:0;z-index:-1;border-radius:6px;background:#e91e63}", row(b())),
    ("btn-glass", "buttons", "button", "#c{background:url(" + PHOTO + ") center/cover}" + BTN +
     ".v{background:rgba(255,255,255,.25);backdrop-filter:blur(8px);color:#fff;border:1px solid rgba(255,255,255,.4);border-radius:10px}",
     row(b())),
    ("btn-on-photo", "buttons", "button", "#c{background:url(" + PHOTO + ") center/cover}" + BTN +
     ".v{background:transparent;color:#fff;border:2px solid #fff;border-radius:4px;text-shadow:0 1px 2px rgba(0,0,0,.5)}", row(b())),
    ("btn-filter-hover", "buttons", "button", BTN + ".v{background:#0d6efd;color:#fff;border:0;border-radius:6px;filter:brightness(.95)}", row(b())),
    ("btn-color-mix", "buttons", "button", BTN + ":root{--accent:#2563eb}.v{background:color-mix(in srgb,var(--accent) 12%,white);"
     "color:var(--accent);border:1px solid color-mix(in srgb,var(--accent) 30%,white);border-radius:6px}", row(b())),
    ("btn-image", "buttons", "button", BTN + ".v{background:#ffd814 url(/assets/dot-dark.svg) 10px center no-repeat;padding-left:26px;color:#111;"
     "border:0;border-radius:4px}", row(b())),
    ("btn-disabled", "buttons", "button", BTN + ".v{background:#0d6efd;color:#fff;border:0;border-radius:6px;opacity:.65}", row(b("Disabled", extra=" disabled"))),
    # --- native and tokens -------------------------------------------------------------------------
    ("btn-native", "buttons", "button", BTN.replace(".v{", ".nv{"), row(b("Native", extra=""), '<input class="v" type="submit" value="Submit">')),
    ("btn-input-styled", "buttons", "button", ".v{background:#e9e9ed;border:1px solid #8f8f9d;border-radius:4px;padding:6px 12px;color:#000}",
     row('<input class="v" type="button" value="Input">')),
    ("btn-bs-vars", "buttons", "button", BTN + ".v{--bs-btn-bg:#6c757d;--bs-btn-color:#fff;--bs-btn-border-color:#6c757d;"
     "background-color:var(--bs-btn-bg);color:var(--bs-btn-color);border:1px solid var(--bs-btn-border-color);border-radius:6px}", row(b())),
    ("btn-bs-light", "buttons", "button", BTN + ".v{--bs-btn-bg:#f8f9fa;--bs-btn-color:#000;--bs-btn-border-color:#f8f9fa;"
     "background-color:var(--bs-btn-bg);color:var(--bs-btn-color);border:1px solid var(--bs-btn-border-color);border-radius:6px}", row(b())),
    ("btn-shadcn", "buttons", "button", BTN + ":root{--primary:222.2 47.4% 11.2%;--primary-foreground:210 40% 98%;--input:214.3 31.8% 91.4%}"
     ".v{background:hsl(var(--primary));color:hsl(var(--primary-foreground));border:0;border-radius:6px}"
     ".v.o{background:transparent;color:hsl(var(--primary));border:1px solid hsl(var(--input))}", row(b(), b("Outline", "o"))),
    ("btn-mui-text", "buttons", "button", BTN + ".v{background:transparent;color:#1976d2;border:0;text-transform:uppercase;letter-spacing:.03em}",
     row(b("Text"))),
    ("btn-link-as-button", "buttons", "button", BTN + ".v{background:#24292f;color:#fff;text-decoration:none;border-radius:6px}",
     row(b("Link", tag="a", extra=' href="#"'))),
    # --- kinds of buttons ---------------------------------------------------------------------------
    ("chips", "buttons", "button", BTN + ".v{background:#fff;color:#3c4043;border:1px solid #dadce0;border-radius:16px;padding:4px 12px}"
     ".v.on{background:#e8f0fe;color:#1967d2;border-color:#e8f0fe}", row(b("Chip", "on"), b("Chip"))),
    ("segmented", "buttons", "button", "#c .seg{display:inline-flex;background:#f1f1f1;border-radius:8px;padding:2px}" + BTN +
     ".v{background:transparent;color:#555;border:0;border-radius:6px}.v.on{background:#fff;color:#111;box-shadow:0 1px 2px rgba(0,0,0,.15)}",
     T + '<div class="row"><span class="seg">' + b("Day", "on") + b("Week") + "</span></div>"),
    ("pagination", "buttons", "button", BTN + ".v{background:#fff;color:#0d6efd;border:1px solid #dee2e6;padding:6px 12px}"
     ".v.on{background:#0d6efd;color:#fff;border-color:#0d6efd}", row(b("1", "on", "a", ' href="#"'), b("2", tag="a", extra=' href="#"'))),
    ("icon-button", "buttons", "button", ".v{width:36px;height:36px;border-radius:50%;border:0;background:transparent;display:inline-flex;"
     "align-items:center;justify-content:center}.v:hover,.v.h{background:rgba(60,64,67,.08)}",
     row('<button class="v h"><svg width="20" height="20" viewBox="0 0 24 24"><path fill="#5f6368" d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg></button>')),
    ("fab", "buttons", "button", ".v{width:56px;height:56px;border-radius:16px;border:0;background:#d3e3fd;color:#041e49;font-size:28px;"
     "box-shadow:0 1px 3px rgba(0,0,0,.3)}", row(b("+"))),
    ("cookie-buttons", "buttons", "button", "#c{background:#fff}" + BTN + ".v{border-radius:4px;border:1px solid #1a73e8}"
     ".v.a{background:#1a73e8;color:#fff}.v.r{background:#fff;color:#1a73e8}", row(b("Accept", "a"), b("Reject", "r"))),
    ("signin-google", "buttons", "button", BTN + ".v{background:#fff;color:#1f1f1f;border:1px solid #747775;border-radius:4px;font-family:Roboto,sans-serif}",
     row(b("Sign in with Google"))),
    ("signin-apple", "buttons", "button", BTN + ".v{background:#000;color:#fff;border:0;border-radius:6px}", row(b("Sign in with Apple"))),
    ("search-button", "buttons", "button", "#c form{display:flex}#c input{border:1px solid #ccc;border-right:0;padding:8px;border-radius:4px 0 0 4px}" + BTN +
     ".v{background:#f8f8f8;color:#333;border:1px solid #ccc;border-radius:0 4px 4px 0}",
     T + '<div class="row"><form><input value="query">' + b("Search") + "</form></div>"),
    ("load-more", "buttons", "button", BTN + ".v{background:#fafafa;color:#333;border:1px solid #eee;border-radius:4px;width:300px}", row(b("Load more"))),

    # --- from the study of the libraries ------------------------------------------------------------
    ("btn-pseudo-hairline", "buttons", "button", BTN + ".v{position:relative;background:#fff;color:#111;border:0;border-radius:8px}"
     ".v::after{content:'';position:absolute;inset:0;border:1px solid rgba(0,0,0,.1);border-radius:inherit}", row(b())),
    ("tabs-classic", "buttons", "button", "#c .strip{display:inline-flex;background:#f0f0f0;padding:4px 4px 0}" + BTN +
     ".v{background:transparent;color:#555;border:0;border-radius:6px 6px 0 0}.v.on{background:#fff;color:#111}",
     T + '<div class="row"><span class="strip">' + b("Active", "on") + b("Other") + "</span></div>"),
    ("btn-neumorphic", "buttons", "button", "#c{background:#e0e5ec}" + BTN + ".v{background:#e0e5ec;color:#44476a;border:0;border-radius:12px;"
     "box-shadow:6px 6px 12px #a3b1c6,-6px -6px 12px #fff}", row(b())),
    ("btn-native-colour", "buttons", "button", "", row('<input class="v" type="submit" value="Send" style="color:#333">')),
    ("btn-disabled-alpha", "buttons", "button", BTN + ".v{background:rgba(0,0,0,.04);color:rgba(0,0,0,.25);border:1px solid #d9d9d9;border-radius:6px}",
     row(b("Disabled"))),
    ("btn-hover-overlay", "buttons", "button", BTN + ".v{background-color:#0d6efd;background-image:linear-gradient(rgba(0,0,0,.1),rgba(0,0,0,.1));"
     "color:#fff;border:0;border-radius:6px}", row(b())),
    ("btn-black-alpha-mix", "buttons", "button", BTN + ".v{background:color-mix(in oklab,#000 5%,transparent);color:#111;border:0;border-radius:6px}",
     row(b())),
    ("btn-soft-tint", "buttons", "button", BTN + ".v{background:#e7f5ff;color:#1c7ed6;border:0;border-radius:6px}", row(b())),
    ("btn-gradient-alpha-border", "buttons", "button", BTN + ".v{background-image:linear-gradient(#fafbfc,#eff3f6);color:#24292e;"
     "border:1px solid rgba(27,31,35,.2);border-radius:6px}", row(b())),
    ("btn-ring-offset", "buttons", "button", BTN + ".v{--tw-ring-offset-color:#fff;background:#4f46e5;color:#fff;border:0;border-radius:6px;"
     "box-shadow:0 0 0 2px var(--tw-ring-offset-color),0 0 0 4px #6366f1}", row(b())),
    ("vote-arrow", "buttons", "button", ".v{width:0;height:0;border:10px solid transparent;border-bottom-color:#bbc0c4;padding:0;background:none}",
     row('<span class="v" style="display:inline-block"></span>')),
    ("link-button-grey", "buttons", "button", BTN + ".v{background:#eee;color:#00e;text-decoration:none}", row(b("More", tag="a", extra=' href="#"'))),
]

CASES = [(c[0], c[1], c[2], ROW + c[3], c[4]) for c in _CASES]
