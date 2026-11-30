"""The ways pages draw a mark on a shape of its own (icons, badges, counters, pills, levels,
ticks, rings, stars...): the second part of the technique catalogue (techniques.py), from a
study of the icon libraries' documentation, of how other dark modes treat them and of the
problems their users reported (the owner, 2026-11-30: "every way of drawing icons and layers").

Kinds, besides techniques.py's:
  mark   each .v is a badge: its mark must stand out from its own shape (the shape is the
         badge's most common colour) at least as well as without dark mode, or 3:1
"""

HEX = "M17 0L34 9.5V28.5L17 38L0 28.5V9.5Z"
POLY = "clip-path:polygon(50% 0,100% 25%,100% 75%,50% 100%,0 75%,0 25%)"
ROW = "#c .row{display:flex;gap:16px;align-items:center;flex-wrap:wrap;margin-top:8px}"
B = ".v{position:relative;display:inline-flex;align-items:center;justify-content:center;font-weight:700}"
T = '<p class="t">The quick brown fox reads well here</p>'
CHECK = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill='none' "
         "stroke='%23fff' stroke-width='3' d='M3 8l3 3 7-7'/%3E%3C/svg%3E")
CHEVRON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath fill='none' "
           "stroke='%23343a40' stroke-width='2' d='M2 5l6 6 6-6'/%3E%3C/svg%3E")
XMARK = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Cpath stroke='%23000' "
         "stroke-width='2' d='M2 2l12 12M14 2L2 14'/%3E%3C/svg%3E")
HEXBG = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 34 38'%3E%3Cpath fill='%23f4bb2e' "
         "d='" + HEX + "'/%3E%3C/svg%3E")
GRAD = ('<linearGradient id="%s" x2="0" y2="1"><stop offset="0" stop-color="#ffd76a"/>'
        '<stop offset="1" stop-color="#e09a00"/></linearGradient>')


def css(c):
    return ROW + c


def svg(inner, w=34, h=38, vb="0 0 34 38", extra=""):
    return '<svg class="v" width="%d" height="%d" viewBox="%s"%s>%s</svg>' % (w, h, vb, extra, inner)


def row(*items):
    return T + '<div class="row">' + "".join(items) + "</div>"


NUM = '<text x="17" y="24" text-anchor="middle" font-weight="700" font-size="15" fill="#fff">%s</text>'

_CASES = [
    # --- icon fonts: a glyph as the shape, another glyph or a number on it --------------------
    ("font-stack", "layers", "mark", B + ".st{width:40px;height:40px}.st .p{position:absolute;font-size:46px;line-height:40px;"
     "color:#f4bb2e}.st .m{position:absolute;color:#fff;font-size:18px}",
     row('<span class="v st"><i class="p">●</i><i class="m">★</i></span>')),
    ("font-layers-text", "layers", "mark", B + ".st{width:40px;height:40px}.st .p{position:absolute;font-size:46px;line-height:40px;"
     "color:#f4bb2e}.st .m{position:absolute;color:var(--inverse,#fff);font-size:15px}",
     row('<span class="v st"><i class="p">⬢</i><span class="m">27</span></span>')),
    ("font-counter", "layers", "mark", B + ".cn{background-color:var(--counter-bg,#ff253a);color:var(--inverse,#fff);"
     "border-radius:10px;padding:2px 8px;font-size:14px}", row('<span class="v cn">1,419</span>')),
    ("font-duotone", "layers", "vis", ".du{position:relative;font-size:34px;color:#1d4ed8}.du::before{content:'●'}"
     ".du::after{content:'★';position:absolute;left:4px;top:2px;font-size:24px;color:#93c5fd;opacity:.9}",
     row('<span class="v du"></span>')),
    ("font-two-spans", "layers", "mark", B + ".md{width:40px;height:40px;font-size:40px}.md .a::before{content:'●';"
     "color:#f4bb2e}.md .b::before{content:'★';color:#fff;font-size:20px;position:absolute;left:10px;top:9px}",
     row('<span class="v md"><span class="a"></span><span class="b"></span></span>')),
    # --- inline SVG -------------------------------------------------------------------------------
    ("svg-gradient-text", "layers", "mark", "", row(svg("<defs>" + GRAD % "g1" + "</defs><path fill='url(#g1)' d='" + HEX + "'/>" + NUM % "38"))),
    ("svg-attr-text", "layers", "mark", "", row(svg("<path fill='#f4bb2e' d='" + HEX + "'/>" + NUM % "20"))),
    ("svg-class-fill", "layers", "mark", ".pl{fill:#f4bb2e}.nm{fill:#fff}",
     row(svg("<path class='pl' d='" + HEX + "'/><text class='nm' x='17' y='24' text-anchor='middle' font-weight='700' font-size='15'>23</text>"))),
    ("svg-color-attr", "layers", "mark", "", row(svg("<circle cx='17' cy='19' r='17' fill='currentColor'/>" + NUM % "3", extra=' color="#f4bb2e"'))),
    ("svg-small-check", "layers", "mark", "",
     row(svg("<circle cx='10' cy='10' r='10' fill='#1d9bf0'/><path fill='#fff' d='M8.5 13.5L5 10l1.4-1.4 2.1 2.1 5.1-5.1L15 7z'/>", 20, 20, "0 0 20 20"))),
    ("svg-evenodd", "layers", "vis", "",
     row(svg("<path fill-rule='evenodd' fill='#1d9bf0' d='M0 0H24V24H0ZM5 12l2-2 3 3 7-7 2 2-9 9z'/>", 24, 24, "0 0 24 24"))),
    ("svg-group-fill", "layers", "mark", "", row(svg("<g fill='#f4bb2e'><circle cx='17' cy='19' r='17'/>" + NUM % "9" + "</g>"))),
    ("svg-mask-cutout", "layers", "vis", "",
     row(svg("<defs><mask id='mk'><rect width='40' height='40' fill='white'/><circle cx='33' cy='33' r='8' fill='black'/></mask></defs>"
             "<rect width='40' height='40' fill='#8a6d5a' mask='url(#mk)'/><circle cx='33' cy='33' r='5' fill='#23a55a'/>", 40, 40, "0 0 40 40"))),
    ("svg-symbol", "layers", "mark", "",
     row('<svg style="position:absolute;width:0;height:0"><symbol id="lv" viewBox="0 0 34 38"><path fill="#f4bb2e" d="' + HEX + '"/>'
         + NUM % "5" + '</symbol></svg>' + svg("<use href='#lv'/>"))),
    ("svg-symbol-vars", "layers", "mark", "",
     row('<svg style="position:absolute;width:0;height:0"><symbol id="lw" viewBox="0 0 34 38"><path fill="var(--c1)" d="' + HEX + '"/>'
         '<text x="17" y="24" text-anchor="middle" font-weight="700" font-size="15" fill="var(--c2)">6</text></symbol></svg>'
         + svg("<use href='#lw' style='--c1:#f4bb2e;--c2:#fff'/>"))),
    ("svg-style-element", "layers", "mark", "",
     row(svg("<style>.cls-1{fill:#f4bb2e}.cls-2{fill:#fff}</style><path class='cls-1' d='" + HEX + "'/>"
             "<text class='cls-2' x='17' y='24' text-anchor='middle' font-weight='700' font-size='15'>7</text>"))),
    ("svg-style-beats-attr", "layers", "mark", "", row(svg("<path fill='#000' style='fill:#f4bb2e' d='" + HEX + "'/>" + NUM % "8"))),
    ("svg-chart-bar", "layers", "mark", "",
     row(svg("<rect width='60' height='120' fill='#4285f4'/><text x='30' y='64' text-anchor='middle' font-size='16' font-weight='700' fill='#fff'>42%</text>",
             60, 120, "0 0 60 120"))),
    ("svg-text-halo", "layers", "vis", "",
     row(svg("<text x='4' y='26' font-size='22' font-weight='700' fill='#000' stroke='#fff' stroke-width='4' paint-order='stroke'>Label</text>",
             90, 34, "0 0 90 34"))),
    ("svg-foreignobject", "layers", "mark", "",
     row(svg("<rect width='120' height='40' rx='6' fill='#dae8fc' stroke='#6c8ebf'/><foreignObject width='120' height='40'>"
             "<div xmlns='http://www.w3.org/1999/xhtml' style='color:#000;font:700 15px sans-serif;padding:10px'>Label</div></foreignObject>",
             120, 40, "0 0 120 40"))),
    ("svg-flood-tint", "layers", "vis", "",
     row(svg("<defs><filter id='ft'><feFlood flood-color='#333'/><feComposite in2='SourceAlpha' operator='in'/></filter></defs>"
             "<path filter='url(#ft)' fill='#fff' d='M4 4H20V20H4Z'/>", 24, 24, "0 0 24 24"))),
    ("svg-pattern", "layers", "dark", "",
     '<svg width="400" height="70" style="position:absolute;left:12px;top:56px"><defs><pattern id="ht" width="6" height="6" '
     'patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#fff"/><path stroke="#ccc" d="M0 6L6 0"/></pattern></defs>'
     '<rect width="400" height="70" fill="url(#ht)"/></svg>' + T),
    ("svg-stop-css", "layers", "mark", ".s1{stop-color:#ffd76a}.s2{stop-color:#e09a00}",
     row(svg("<defs><linearGradient id='g2' x2='0' y2='1'><stop offset='0' class='s1'/><stop offset='1' class='s2'/></linearGradient></defs>"
             "<path fill='url(#g2)' d='" + HEX + "'/>" + NUM % "24"))),
    ("svg-shared-defs", "layers", "mark", "",
     row('<svg width="0" height="0" style="position:absolute"><defs>' + GRAD % "g3" + '<linearGradient id="g4" href="#g3"/></defs></svg>'
         + svg("<path fill='url(#g4)' d='" + HEX + "'/>" + NUM % "25"))),
    ("svg-gradient-text-mark", "layers", "vis", "",
     row(svg("<defs><linearGradient id='g5'><stop offset='0' stop-color='#b8860b'/><stop offset='1' stop-color='#8b5a00'/></linearGradient></defs>"
             "<text x='2' y='28' font-size='26' font-weight='700' fill='url(#g5)'>LEVEL 5</text>", 140, 36, "0 0 140 36"))),
    ("svg-duotone-opacity", "layers", "vis", ".du2{color:#333}",
     row(svg("<path fill='currentColor' opacity='.2' d='M2 2H22V22H2Z'/><path fill='currentColor' d='M7 7H17V17H7Z'/>", 24, 24, "0 0 24 24", ' class="du2"'))),
    ("svg-progress-ring", "layers", "vis", "",
     row(svg("<circle cx='20' cy='20' r='16' fill='none' stroke='#e6e6e6' stroke-width='5'/><circle cx='20' cy='20' r='16' fill='none' "
             "stroke='#f4bb2e' stroke-width='5' stroke-dasharray='72 100'/>", 40, 40, "0 0 40 40"))),
    ("svg-own-white-tile", "layers", "mark", "",
     row(svg("<rect width='48' height='48' rx='10' fill='#fff' stroke='#ddd'/><path fill='#202124' d='M14 14H34V34H14Z'/>", 48, 48, "0 0 48 48"))),
    ("svg-calendar", "layers", "mark", "",
     row(svg("<rect width='40' height='10' fill='#ea4335'/><rect y='10' width='40' height='30' fill='#fff' stroke='#ddd'/>"
             "<text x='20' y='34' text-anchor='middle' font-size='18' font-weight='700' fill='#3c4043'>30</text>", 40, 40, "0 0 40 40"))),
    ("svg-light-disc", "layers", "mark", "",
     row(svg("<circle cx='12' cy='12' r='12' fill='#eee'/><path d='M7 7h10v10H7z' fill='#333'/>", 34, 34, "0 0 24 24"))),
    ("svg-red-count", "layers", "mark", "",
     row(svg("<circle cx='12' cy='12' r='12' fill='#e53935'/><text x='12' y='17' text-anchor='middle' fill='#fff' font-size='13' font-weight='700'>3</text>",
             34, 34, "0 0 24 24"))),
    ("svg-tick-stroke", "layers", "mark", "",
     row(svg("<circle cx='12' cy='12' r='12' fill='#2e9e44'/><path d='M6 12l4 4 8-8' fill='none' stroke='#fff' stroke-width='2.5'/>", 34, 34, "0 0 24 24"))),
    ("svg-grey-retired", "layers", "mark", "", row(svg("<path fill='#555' d='" + HEX + "'/>" + (NUM % "21").replace("#fff", "#bbb")))),
    # --- pictures and masks -------------------------------------------------------------------------
    ("bg-svg-badge", "layers", "mark", B + ".bb{width:34px;height:38px;background:url(\"" + HEXBG + "\") center/100% 100%;color:#fff}",
     row('<span class="v bb">17</span>')),
    ("datauri-chevron", "layers", "vis", ".sel{width:200px;height:34px;border:1px solid #ced4da;background:#fff url(\"" + CHEVRON + "\") "
     "no-repeat right 10px center/16px}", row('<span class="v sel"></span>')),
    ("datauri-checked", "layers", "mark", ".ck{width:24px;height:24px;border-radius:4px;background:#0d6efd url(\"" + CHECK + "\") center/16px no-repeat}",
     row('<span class="v ck"></span>')),
    ("close-filter", "layers", "vis", ".bc{width:20px;height:20px;background:url(\"" + XMARK + "\") center/14px no-repeat;opacity:.5}",
     row('<span class="v bc"></span>')),
    ("mask-split", "layers", "vis", ".ic{width:24px;height:24px;-webkit-mask:url(\"" + CHECK.replace("%23fff", "%23000") + "\") center/contain no-repeat}"
     ".bg-dark{background-color:#222}", row('<span class="v ic bg-dark"></span>')),
    ("mask-on-plate", "layers", "mark", B + ".bt{width:36px;height:36px;border-radius:6px;background:#f4bb2e}.bt::before{content:'';width:20px;height:20px;"
     "background:#fff;-webkit-mask:url(\"" + CHECK.replace("%23fff", "%23000") + "\") center/contain no-repeat}",
     row('<span class="v bt"></span>')),
    # --- shapes made of CSS -----------------------------------------------------------------------
    ("pill-yellow", "layers", "mark", B + ".pw{background:#ffc107;color:#000;border-radius:999px;padding:3px 10px}", row('<span class="v pw">Beta</span>')),
    ("counter-ring", "layers", "mark", B + ".cr{min-width:22px;height:22px;background:#e41e3f;color:#fff;border:2px solid #fff;border-radius:12px;font-size:12px}",
     row('<span class="v cr">5</span>')),
    ("clip-hexagon", "layers", "mark", B + ".hx{width:34px;height:38px;" + POLY + ";background:#f4bb2e;color:#fff}", row('<span class="v hx">49</span>')),
    ("clip-hexagon-gradient", "layers", "mark", B + ".hx{width:34px;height:38px;" + POLY + ";background:linear-gradient(#ffd76a,#e09a00);color:#fff}",
     row('<span class="v hx">44</span>')),
    ("clip-hexagon-layer", "layers", "mark", B + ".hx{width:34px;height:38px}.hx .s{position:absolute;inset:0;" + POLY + ";background:#f4bb2e}"
     ".hx b{position:relative;color:#fff}", row('<span class="v hx"><span class="s"></span><b>10</b></span>')),
    ("clip-hexagon-before", "layers", "mark", B + ".hx{width:34px;height:38px}.hx::before{content:'';position:absolute;inset:0;" + POLY +
     ";background:linear-gradient(#f7c948,#e8890c)}.hx b{position:relative;color:#fff}", row('<span class="v hx"><b>9</b></span>')),
    ("diamond", "layers", "mark", B + ".dm{width:30px;height:30px;transform:rotate(45deg);background:#f4bb2e;margin:6px}.dm b{transform:rotate(-45deg);color:#fff}",
     row('<span class="v dm"><b>4</b></span>')),
    ("tooltip-arrow", "layers", "mark", B + ".tp{background:#333;color:#fff;padding:6px 10px;border-radius:4px}.tp::after{content:'';position:absolute;"
     "top:100%;left:50%;border:6px solid transparent;border-top-color:#333}", row('<span class="v tp">Tooltip</span>')),
    ("css-gg-check", "layers", "vis", ".gg{position:relative;width:22px;height:22px;color:#333;border:2px solid;border-radius:50%}.gg::after{content:'';"
     "position:absolute;left:5px;top:1px;width:6px;height:10px;border-color:currentColor;border-style:solid;border-width:0 2px 2px 0;"
     "transform:rotate(45deg)}", row('<span class="v gg"></span>')),
    ("hamburger", "layers", "vis", ".hb{position:relative;width:24px;height:18px}.hb i,.hb::before,.hb::after{content:'';position:absolute;left:0;"
     "width:24px;height:3px;background:#333}.hb::before{top:0}.hb i{top:7px}.hb::after{bottom:0}", row('<span class="v hb"><i></i></span>')),
    ("close-bars", "layers", "vis", ".xb{position:relative;width:20px;height:20px}.xb::before,.xb::after{content:'';position:absolute;left:0;top:9px;"
     "width:20px;height:2px;background:#000;transform:rotate(45deg)}.xb::after{transform:rotate(-45deg)}", row('<span class="v xb"></span>')),
    ("dots", "layers", "vis", ".dt{width:10px;height:10px;border-radius:50%;background:#ccc;display:inline-block}.dt.on{background:#000}",
     row('<span class="v dt on"></span>', '<span class="v dt"></span>', '<span class="v dt"></span>')),
    ("toggle", "layers", "mark", ".tg{position:relative;width:44px;height:24px;border-radius:12px;background:#34c759}.tg i{position:absolute;right:2px;top:2px;"
     "width:20px;height:20px;border-radius:50%;background:#fff;box-shadow:0 1px 3px rgba(0,0,0,.3)}", row('<span class="v tg"><i></i></span>')),
    ("css-checkmark", "layers", "mark", ".cb{position:relative;width:24px;height:24px;border-radius:4px;background:#0d6efd}.cb::after{content:'';"
     "position:absolute;left:8px;top:3px;width:6px;height:12px;border:solid #fff;border-width:0 3px 3px 0;transform:rotate(45deg)}",
     row('<span class="v cb"></span>')),
    ("radio-gradient", "layers", "mark", ".rd{width:24px;height:24px;border-radius:50%;background:radial-gradient(circle,#fff 0 35%,#0d6efd 40%)}",
     row('<span class="v rd"></span>')),
    ("conic-ring", "layers", "vis", ".cg{position:relative;width:44px;height:44px;border-radius:50%;background:conic-gradient(#f4bb2e 0 72%,#e9ecef 0)}"
     ".cg::after{content:'';position:absolute;inset:7px;border-radius:50%;background:#fff}", row('<span class="v cg"></span>')),
    ("pixel-art", "layers", "vis", ".px{width:4px;height:4px;margin:0 20px 20px 0;box-shadow:4px 0 #000,8px 0 #000,4px 4px #000,8px 4px #000,"
     "12px 8px #000,0 8px #000}", row('<span class="v px" style="display:inline-block;width:20px;height:16px;box-shadow:none;position:relative">'
                                      '<i class="px" style="position:absolute;left:0;top:0"></i></span>')),
    ("multi-background", "layers", "mark", ".mb{width:36px;height:36px;border-radius:6px;background:url(\"" + CHECK + "\") center/20px no-repeat,"
     "linear-gradient(#0d6efd,#0b5ed7)}", row('<span class="v mb"></span>')),
    ("flag-gradient", "layers", "keep", ".fl{width:60px;height:40px;background:linear-gradient(90deg,#009246 0 33%,#fff 0 66%,#ce2b37 0)}",
     row('<span class="v fl"></span>')),
    ("avatar-initials", "layers", "mark", "", row('<span class="v" style="width:36px;height:36px;border-radius:50%;background:#7e57c2;color:#fff">AB</span>')),
    ("avatar-pastel", "layers", "mark", "", row('<span class="v" style="width:36px;height:36px;border-radius:50%;background:#ffe0b2;color:#e65100">CD</span>')),
    ("status-dot", "layers", "vis", ".sd{width:12px;height:12px;border-radius:50%;background:#31a24c;border:2px solid #fff}", row('<span class="v sd"></span>')),
    ("css-counter", "layers", "mark", B + "ol{counter-reset:s;list-style:none;display:flex;gap:16px;padding:0}li{counter-increment:s}"
     "li::before{content:counter(s);display:inline-flex;width:28px;height:28px;border-radius:50%;background:#f4bb2e;color:#fff;"
     "align-items:center;justify-content:center;font-weight:700}", T + '<ol><li class="v"></li><li class="v"></li></ol>'),
    ("stepper-line", "layers", "vis", ".sl{width:120px;height:3px;background:#dee2e6;display:inline-block}.sl.done{background:#198754}",
     row('<span class="v sl done"></span>', '<span class="v sl"></span>')),
    ("stars-overlay", "layers", "vis", ".sr{position:relative;font-size:26px;color:#ddd}.sr::before{content:'★★★★★';"
     "position:absolute;left:0;width:60%;overflow:hidden;color:#f4bb2e;white-space:nowrap}",
     row('<span class="v sr">★★★★★</span>')),
    ("stars-clip-text", "layers", "vis", ".sc{font-size:26px;background:linear-gradient(90deg,#f4bb2e 60%,#ccc 0);-webkit-background-clip:text;"
     "-webkit-text-fill-color:transparent}", row('<span class="v sc">★★★★★</span>')),
    ("stars-svg-stops", "layers", "vis", "",
     row(svg("<defs><linearGradient id='g6'><stop offset='60%' stop-color='#f4bb2e'/><stop offset='60%' stop-color='#ccc'/></linearGradient></defs>"
             "<path fill='url(#g6)' d='M12 2l3 7h7l-5.5 4.5L18.5 21 12 16.5 5.5 21l2-7.5L2 9h7z'/>", 30, 30, "0 0 24 24"))),
    ("clip-text-heading", "layers", "vis", ".gt{font:800 30px sans-serif;background:linear-gradient(90deg,#f4bb2e,#ff6a00);-webkit-background-clip:text;"
     "background-clip:text;color:transparent}", row('<span class="v gt">Big title</span>')),
    ("text-stroke", "layers", "vis", ".ts{font:800 30px sans-serif;color:transparent;-webkit-text-stroke:1px #111}", row('<span class="v ts">Outline</span>')),
    ("text-fill-override", "layers", "dark", "#c{background:#fff}#c .t{color:#fff;-webkit-text-fill-color:#333}", T),
    ("blend-difference", "layers", "vis", ".bd{font:800 26px sans-serif;color:#fff;mix-blend-mode:difference}", row('<span class="v bd">Diff</span>')),
    ("dot-shadow-ring", "layers", "vis", ".nd{width:10px;height:10px;border-radius:50%;background:#e41e3f;box-shadow:0 0 0 2px #fff}", row('<span class="v nd"></span>')),
    ("subtle-pill", "layers", "mark", B + ".sp{background:rgba(244,187,46,.18);color:#8a5a00;border:1px solid rgba(244,187,46,.5);border-radius:6px;padding:3px 10px}",
     row('<span class="v sp">Pending</span>')),
    ("kbd", "layers", "mark", B + "kbd{background:#f7f7f7;border:1px solid #ccc;box-shadow:inset 0 -1px 0 #bbb;border-radius:3px;padding:2px 8px;color:#333;"
     "font:13px monospace}", row('<kbd class="v">Ctrl</kbd>')),
    ("sheen-overlay", "layers", "mark", B + ".sh{background:#0d6efd;color:#fff;padding:6px 12px;border-radius:6px}.sh::before{content:'';position:absolute;inset:0;"
     "background:rgba(255,255,255,.2);border-radius:6px}", row('<span class="v sh">Button</span>')),
    ("token-pairs", "layers", "mark", B + ":root{--base:#ffc409;--contrast:#000}.ion{background:var(--base);color:var(--contrast);padding:3px 10px;border-radius:4px}",
     row('<span class="v ion">Warning</span>')),
    ("rgb-channels", "layers", "mark", B + ":root{--w-rgb:255,193,7}.bw{background-color:rgba(var(--w-rgb),1);color:#000;padding:3px 10px;border-radius:4px}",
     row('<span class="v bw">Warning</span>')),
    ("label-computed", "layers", "mark", B + ".lb{--r:244;--g:187;--b:46;--l:calc((var(--r)*.2126 + var(--g)*.7152 + var(--b)*.0722)/255);"
     "background:rgb(var(--r),var(--g),var(--b));color:hsl(0 0% calc((.6 - var(--l)) * -100000%));padding:3px 10px;border-radius:12px}",
     row('<span class="v lb">bug</span>')),
    ("js-contrast", "layers", "mark", B + ".js{padding:3px 10px;border-radius:4px}",
     row('<span class="v js" id="jsb">tag</span>') +
     "<script>var e=document.getElementById('jsb');e.style.background='#a5d6a7';e.style.color='#000'</script>"),
    ("token-dual", "layers", "mark", B + ":root{--brand:#f4bb2e}.tb{background:var(--brand);color:#fff;padding:6px 12px;border-radius:6px}a{color:var(--brand)}",
     row('<span class="v tb">Join</span>', '<a href="#">link</a>')),
    ("bg-image-hexagon-text", "layers", "mark", B + ".bi{width:34px;height:38px;background-image:url(\"" + HEXBG + "\");background-size:100% 100%;color:#fff}",
     row('<span class="v bi">12</span>')),
]

CASES = [(c[0], c[1], c[2], css(c[3]), c[4]) for c in _CASES]
