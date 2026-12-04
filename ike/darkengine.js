// I.K.E. Dark Engine (the page dark mode since 1.1.30; loaded by ike/darkengine.py). I.K.E.'s own
// dark mode for pages: one pass over the page's style sheets and inline styles,
// one generated override style sheet per source sheet, then only the nodes and
// sheets added later, in batches. No re-analysis of the whole page.
// Also: style sheets of other sites (fetched through I.K.E.'s page bridge),
// rules added by script (insertRule, adopted
// sheets: the known sheets' lengths are compared with each batch), open shadow
// roots, CSS variables (one mapping per use: background, text, border), shadows,
// light background pictures (made dark; photos kept).
// The colour curves were measured on Dark Reader's output (black-box swatch
// pages, tests/dark_engine/), its per-site fixes come from its lists (MIT,
// resources/darkreader-data.json); no Dark Reader code is used.
// Runs in an isolated world at document creation. Placeholders: __IKE_DE_COMMON__.
(function () {
  'use strict';
  if (window.__ikeDE) return;
  window.__ikeDE = true;
  // Installed for the whole profile, it does nothing on its own: a small script
  // per dark site (darkengine.py) registers that site's fix in
  // window.__ikeDECfg, and only a frame whose top site is registered is made
  // dark.
  var reg = window.__ikeDECfg || (window.__ikeDECfg = {});
  var topHost = '';
  try {
    if (window.top === window) topHost = location.hostname || location.protocol;
    else if (location.ancestorOrigins && location.ancestorOrigins.length) {
      var topUrl = new URL(location.ancestorOrigins[location.ancestorOrigins.length - 1]);
      topHost = topUrl.hostname || topUrl.protocol;
    }
  } catch (e) {}
  if (!topHost) return;
  if (reg[topHost]) { engine(reg[topHost]); return; }
  window.__ikeDEGo = function (host) {
    if (host === topHost && reg[host]) { window.__ikeDEGo = null; engine(reg[host]); }
  };

  // The document's own methods and properties, taken from their prototypes when
  // the script starts: a page's named elements (<img name="querySelector">,
  // <form name="head">) override document properties of the same name in every
  // world, and must not be able to stop or mislead the engine.
  var DP = Document.prototype, SRP = window.ShadowRoot && ShadowRoot.prototype;
  function nativeOf(proto, name) {
    var d = Object.getOwnPropertyDescriptor(proto, name);
    return d && (d.get || d.value);
  }
  var _head = nativeOf(DP, 'head'), _body = nativeOf(DP, 'body'), _root = nativeOf(DP, 'documentElement');
  var _qs = DP.querySelector, _qsa = DP.querySelectorAll, _efp = DP.elementFromPoint;
  var _ready = nativeOf(DP, 'readyState'), _base = nativeOf(Node.prototype, 'baseURI'), _create = DP.createElement;
  var _listen = EventTarget.prototype.addEventListener, _design = nativeOf(DP, 'designMode');
  var _adoptDoc = Object.getOwnPropertyDescriptor(DP, 'adoptedStyleSheets');
  var _adoptSr = SRP && Object.getOwnPropertyDescriptor(SRP, 'adoptedStyleSheets');
  function dHead() { return _head.call(document); }
  function dBody() { return _body.call(document); }
  function dRoot() { return _root.call(document); }
  function dq(sel) { return _qs.call(document, sel); }
  function dqa(sel) { return _qsa.call(document, sel); }
  function dBase() { return _base.call(document); }
  function adoptedOf(root) {
    var d = root === document ? _adoptDoc : _adoptSr;
    return d ? d.get.call(root) : [];
  }
  function setAdopted(root, list) {
    var d = root === document ? _adoptDoc : _adoptSr;
    if (d) d.set.call(root, list);
  }
  function engine(siteFix) {
  // a frame of another site gets the common fix only, as in Dark Reader
  var sameSite = false;
  try { sameSite = window.top === window || (location.hostname || location.protocol) === topHost; } catch (e) {}
  var fix = (sameSite && siteFix) || __IKE_DE_COMMON__;
  function readable(sel) {
    if (!sel) return '';
    try { _qs.call(document, sel); return sel; } catch (e) {}
    return sel.split(',').filter(function (one) {
      try { _qs.call(document, one); return true; } catch (e) { return false; }
    }).join(',');
  }
  var ignoreInline = readable(fix.ignoreInline);

  function matchesPattern(value, pattern, substring) {
    if (pattern[0] === '^') return value.startsWith(pattern.slice(1));
    if (pattern.endsWith('$')) return value.endsWith(pattern.slice(0, -1));
    return substring ? value.includes(pattern) : value === pattern;
  }
  function skipRuleImage(selector) {
    var ignored = fix.ignoreImage;
    if (!ignored.length) return false;
    var selectors = selector.split(/,\s*/);
    return ignored.some(function (p) {
      return p === '*' || selectors.some(function (s) { return matchesPattern(s, p, false); });
    });
  }
  function skipElementImage(el) {
    return fix.ignoreImage.some(function (s) {
      try { return el.matches(s); } catch (e) { return false; }
    });
  }

  // --- colours ---------------------------------------------------------------
  var BG = [200, 0.06, 0.1], FG = [36, 0.098, 0.9];       // hsl poles: #181a1b, #e8e6e3
  // --- the look chosen in the Dark Engine's panel (darkengine.py LOOK) ----------
  // style: the hues of the dark background and of the light text; depth: how dark
  // the backgrounds are; text: how bright the text is; pictures: how much photos
  // and videos are dimmed (0: as they are); detect: sites dark already left alone
  var STYLES = {
    // dark: how dark the style's background is against the others (depth scales it)
    graphite: { bg: [200, 0.06], fg: [36, 0.098], link: [212, 1, 0.6], sel: [214, 1, 0.34], dark: 1 },
    midnight: { bg: [225, 0.12], fg: [220, 0.12], link: [210, 1, 0.66], sel: [222, 0.9, 0.36], dark: 0.6 },
    warm: { bg: [30, 0.14], fg: [38, 0.32], link: [32, 0.85, 0.62], sel: [28, 0.7, 0.32], dark: 1.05 },
    nordic: { bg: [220, 0.17], fg: [218, 0.27], link: [193, 0.43, 0.67], sel: [213, 0.32, 0.4], dark: 1.5 }
  };
  var LOOK = { style: 'graphite', depth: 50, text: 50, pictures: 0, detect: true };
  var K_BG = 1, K_FG = 1, LINK = '#3391ff', SELECTION = '#004daf', BGHEX = '#181a1b', FGHEX = '#e8e6e3', LB = 0.1, LF = 0.9;
  function hex(h, s, l) {
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
    function ch(t) {
      t = ((t % 360) + 360) % 360 / 360;
      var v = t < 1 / 6 ? p + (q - p) * 6 * t : t < 1 / 2 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p;
      return ('0' + Math.round(Math.max(0, Math.min(1, v)) * 255).toString(16)).slice(-2);
    }
    return '#' + ch(h + 120) + ch(h) + ch(h - 120);
  }
  function setLook(look) {
    look = look || {};
    var st = STYLES[look.style] ? look.style : 'graphite', num = function (v, d, lo, hi) {
      v = +v;
      return isFinite(v) ? Math.max(lo, Math.min(hi, v)) : d;
    };
    LOOK = { style: st, depth: num(look.depth, 50, 0, 100), text: num(look.text, 50, 0, 100),
      pictures: num(look.pictures, 0, 0, 60), detect: look.detect !== false };
    var S = STYLES[st];
    BG = [S.bg[0], S.bg[1], 0.1]; FG = [S.fg[0], S.fg[1], 0.9];
    // depth 0..100: the background pole from 17 % to 4 % lightness (50: 10 %, as Dark Reader)
    var lb = (LOOK.depth <= 50 ? 0.17 - LOOK.depth / 50 * 0.07 : 0.1 - (LOOK.depth - 50) / 50 * 0.06) * S.dark;
    // text 0..100: the text pole from 78 % to 98 % (50: 90 %)
    var lf = LOOK.text <= 50 ? 0.78 + LOOK.text / 50 * 0.12 : 0.9 + (LOOK.text - 50) / 50 * 0.08;
    K_BG = lb / 0.1; K_FG = lf / 0.9; LB = lb; LF = lf;
    BGHEX = hex(BG[0], BG[1], lb); FGHEX = hex(FG[0], FG[1], lf);
    LINK = hex(S.link[0], S.link[1], S.link[2]); SELECTION = hex(S.sel[0], S.sel[1], S.sel[2]);
    // the colours mapped with the previous look (not there yet at the start)
    if (cache) cache.clear();
    if (mapped) { mapped.bg.clear(); mapped.fg.clear(); mapped.border.clear(); }
    if (listMapped) { listMapped.bg.clear(); listMapped.fg.clear(); listMapped.border.clear(); }
  }
  setLook(siteFix && siteFix.look);
  var ctx = null;
  var cache = new Map();
  var RGB = /^rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*([\d.]+)\s*)?\)$/i, HEX = /^#([0-9a-f]{6}|[0-9a-f]{3})$/i;
  function parse(v) {                       // -> [r, g, b, a] or null
    var c = cache.get(v);
    if (c !== undefined) return c;
    c = null;
    var f = RGB.exec(v), h;
    if (f) c = [Math.min(255, +f[1]), Math.min(255, +f[2]), Math.min(255, +f[3]), f[4] === undefined ? 1 : Math.min(1, +f[4])];
    else if ((h = HEX.exec(v))) {
      h = h[1];
      if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
      c = [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16), 1];
    } else if (!/^(inherit|initial|unset|revert|transparent)/i.test(v) &&
               !/\b(?:currentcolor\b|var\(|light-dark\()/i.test(v)) {
      if (!ctx) ctx = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
      ctx.fillStyle = '#010203';
      ctx.fillStyle = v;
      var s = ctx.fillStyle;
      if (s !== '#010203' || /^#010203$/i.test(v)) {
        if (s[0] === '#') c = [parseInt(s.substr(1, 2), 16), parseInt(s.substr(3, 2), 16), parseInt(s.substr(5, 2), 16), 1];
        else if ((f = RGB.exec(s))) c = [+f[1], +f[2], +f[3], f[4] === undefined ? 1 : +f[4]];
        else {
          // Chromium can keep wide-gamut and perceptual CSS syntax in fillStyle.
          // Read the converted sRGB pixel instead of interpreting its components as RGB.
          ctx.clearRect(0, 0, 1, 1);
          ctx.fillRect(0, 0, 1, 1);
          var pixel = ctx.getImageData(0, 0, 1, 1).data;
          c = [pixel[0], pixel[1], pixel[2], pixel[3] / 255];
        }
      }
    }
    if (cache.size > 8000) cache.clear();
    cache.set(v, c);
    return c;
  }
  function toHsl(r, g, b) {
    r /= 255; g /= 255; b /= 255;
    var mx = Math.max(r, g, b), mn = Math.min(r, g, b), l = (mx + mn) / 2, h = 0, s = 0, d = mx - mn;
    if (d) {
      s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
      h = mx === r ? (g - b) / d + (g < b ? 6 : 0) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4;
      h *= 60;
    }
    return [h, s, l];
  }
  // relative luminance of an hsl colour (h in degrees, s and l from 0 to 1)
  function hslLum(h, s, l) {
    var q = l < 0.5 ? l * (1 + s) : l + s - l * s, p = 2 * l - q;
    function ch(t) {
      t = ((t % 360) + 360) % 360 / 360;
      var v = t < 1 / 6 ? p + (q - p) * 6 * t : t < 1 / 2 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p;
      return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * ch(h + 120) + 0.7152 * ch(h) + 0.0722 * ch(h - 120);
  }
  function css(h, s, l, a) {
    return 'hsla(' + h.toFixed(1) + ',' + (s * 100).toFixed(1) + '%,' + (l * 100).toFixed(1) + '%,' + a + ')';
  }
  // kind: 'bg' | 'fg' | 'border'
  function mapColor(c, kind) {
    var out = mapColor0(c, kind);
    if (kind !== 'border') remember(c, kind, out);
    return out;
  }
  function mapColor0(c, kind) {
    var hsl = toHsl(c[0], c[1], c[2]), h = hsl[0], s = hsl[1], l = hsl[2], a = c[3];
    // Low-opacity light strokes and washes already act as highlights over
    // dark surfaces. Darkening the RGB channels would erase them.
    if (kind !== 'fg' && a < 0.2 && l >= 0.6) return css(h, s, l, a);
    // Dark translucent controls and scrims already dim their backdrop.
    if (kind === 'bg' && a < 1 && l <= 0.25) return css(h, s, l, a);
    var blue = h >= 195 && h <= 260;
    if (kind === 'bg') {
      var yellow = Math.abs(h - 60) < 15 && s > 0.12;
      if (l <= 0.5) l = l * (yellow ? 0.6 + 0.4 * (0.5 - l) / 0.3 : 0.8);
      else l = 0.1 + (1 - l) * (yellow ? 0.4 : 0.6);
      if (s > 0.12 && hsl[2] >= 0.5 && h > 90 && h < 150) h -= 15 * (1 - Math.abs(h - 120) / 30);
      if (s <= 0.12 || (h >= 200 && h <= 260 && hsl[2] >= 0.5 && s * (1 - hsl[2]) < 0.15)) { h = BG[0]; s = BG[1]; }
      // a bright colour (orange, green, cyan) stays too light at that lightness for
      // the light text drawn on it (a news site's bar: 2.1:1 with Dark Reader):
      // darker until light text reads on it
      l = Math.min(1, l * K_BG);
      if (a >= 0.5 && s > 0.3) while (l > 0.05 && hslLum(h, s, l) > 0.1) l -= 0.02;
      return css(h, s, l, a);
    }
    if (kind === 'fg') {
      var lo = hsl[2] <= 0.5;
      l = lo ? 0.9 - (blue && s > 0.12 ? 0.6 : 0.7) * l : 0.9 - 0.7 * (1 - l);
      if (blue && s > 0.12) h = h <= 210 ? h - 3 : Math.min(222, 207 + (h - 210) * 0.37);
      if (s <= 0.12 || (hsl[2] < 0.25 && s < 0.6)) { h = FG[0]; s = FG[1]; }
      return css(h, s, Math.min(1, l * K_FG), a);
    }
    var light = l >= 0.5;
    l = 0.2 + (1 - l) * 0.3;
    // a faint dark line (rgba(0,0,0,.2)) would vanish on a dark page: it keeps standing out
    if (!light && a < 0.5) a = +(0.45 + a * 0.6).toFixed(2);
    if (s <= 0.12) { h = light ? BG[0] : FG[0]; s = light ? BG[1] : FG[1]; }
    return css(h, s, Math.min(1, l * (0.5 + K_BG / 2)), a);
  }
  var PROPS = [['background-color', 'bg'], ['color', 'fg'], ['border-top-color', 'border'],
    ['border-right-color', 'border'], ['border-bottom-color', 'border'], ['border-left-color', 'border'],
    ['outline-color', 'border'], ['fill', 'fg'], ['stroke', 'fg'], ['text-decoration-color', 'fg'],
    ['column-rule-color', 'border'], ['caret-color', 'fg'], ['-webkit-text-fill-color', 'fg'],
    ['border-block-start-color', 'border'], ['border-block-end-color', 'border'],
    ['border-inline-start-color', 'border'], ['border-inline-end-color', 'border'],
    ['-webkit-text-stroke-color', 'fg'], ['text-emphasis-color', 'fg'], ['stop-color', 'bg'], ['flood-color', 'bg']];
  // shorthands whose longhands read empty while they hold a var()
  var SHORT = [['background', 'bg'], ['border', 'border'], ['border-top', 'border'], ['border-right', 'border'],
    ['border-bottom', 'border'], ['border-left', 'border'], ['border-color', 'border'], ['outline', 'border'],
    ['border-block', 'border'], ['border-inline', 'border'], ['border-block-end', 'border'],
    ['border-block-start', 'border'], ['border-inline-start', 'border'], ['border-inline-end', 'border']];
  // the CSS colour names: in lists, gradients, shadows and fallbacks (never inside
  // a custom property's name, a file name or a function name)
  var NAMES = ('aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet ' +
    'brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan ' +
    'darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred ' +
    'darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink ' +
    'deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold ' +
    'goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush ' +
    'lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey ' +
    'lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime ' +
    'limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen ' +
    'mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin ' +
    'navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise ' +
    'palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue ' +
    'saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow ' +
    'springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen').split(' ');
  var COLRE = new RegExp('#[0-9a-f]{3,8}\\b|rgba?\\([^)]*\\)|hsla?\\([^)]*\\)|(?:ok)?l(?:ab|ch)\\([^)]*\\)|hwb\\([^)]*\\)|(?<![\\w\\-./#])(?:' +
    NAMES.join('|') + ')(?![\\w\\-.(])', 'gi');
  var COLTEST = new RegExp(COLRE.source, 'i');
  var PRE = /color|background|border|outline|shadow|fill|stroke|--|caret|filter|mix-blend|(?:^|[;\s])content\s*:/;
  var TRIPLE = /^\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*[, ]\s*(\d{1,3})\s*$/;
  // hue, saturation and lightness, by spaces (shadcn/ui: 0 0% 100%) or by commas (a design
  // system's: 0, 0%, 100%, used as hsla(var(--x), 1): a page's background stayed white)
  var HSL_TRIPLE = /^\s*(-?[\d.]+)(?:deg)?(\s*,\s*|\s+)([\d.]+)%\2([\d.]+)%\s*$/;
  var COLOR_NAME = /colou?r|bg|background|foreground|text|border|fill|stroke|rgb|accent|primary|secondary|surface|muted|ring|shadow|link/i;
  // the mappings of a value, kept by kind and text (pages repeat a few colours thousands of times)
  var mapped = { bg: new Map(), fg: new Map(), border: new Map() };
  var listMapped = { bg: new Map(), fg: new Map(), border: new Map() };
  function mapValue(v, kind) {
    var m = mapped[kind], r = m.get(v);
    if (r !== undefined) return r;
    var c = parse(v);
    r = c ? mapColor(c, kind) : null;
    if (m.size > 4000) m.clear();
    m.set(v, r);
    return r;
  }
  function mapColors(v, kind) {
    var m = listMapped[kind], r = m.get(v);
    if (r !== undefined) return r;
    r = v.replace(COLRE, function (x) { var c = parse(x); return c ? mapColor(c, kind) : x; });
    if (m.size > 4000) m.clear();
    m.set(v, r);
    return r;
  }
  // "hsla(...)" -> "r, g, b" (or "r g b": sep) for a variable used inside rgb()
  function rgbTriple(c, sep) {
    if (!ctx) ctx = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
    ctx.fillStyle = c;
    var s = ctx.fillStyle, m;
    if (s[0] === '#') m = [parseInt(s.substr(1, 2), 16), parseInt(s.substr(3, 2), 16), parseInt(s.substr(5, 2), 16)];
    else m = s.match(/[\d.]+/g);
    return m[0] + (sep || ', ') + m[1] + (sep || ', ') + m[2];
  }
  // "hsla(h,s%,l%,a)" as written by css() -> "h s% l%" for a variable used inside hsl()
  function hslTriple(c, sep) {
    var m = /hsla\(([\d.]+),([\d.]+)%,([\d.]+)%/.exec(c);
    sep = sep || ' ';
    return m ? m[1] + sep + m[2] + '%' + sep + m[3] + '%' : null;
  }
  // a colour whose alpha is a variable (Tailwind: rgb(255 255 255 / var(--tw-bg-opacity))):
  // its channels mapped, the alpha kept as written
  var ALPHA_VAR = /\b(rgba?|hsla?)\(\s*([^()\/,]+?(?:\s*,\s*[^()\/,]+?){0,2})\s*(?:\/|,)\s*(var\((?:[^()]|\([^()]*\))*\))\s*\)/gi;
  function alphaVars(v, kind) {
    return v.replace(ALPHA_VAR, function (m, fn, chans, alpha) {
      var c = parse(fn.replace(/a$/i, '') + '(' + chans + ')');
      if (!c) return m;
      return 'rgb(' + rgbTriple(mapColor([c[0], c[1], c[2], 1], kind), ' ') + ' / ' + alpha + ')';
    });
  }

  // --- custom properties: one definition per use (background, text, border) ---
  // --x keeps the background mapping; --ike-fg-x and --ike-bd-x hold the text
  // and border mappings, and a use in a text or border property is rewritten
  // to them (with --x as the fallback for a variable defined where we cannot read).
  var VK = { fg: 'fg', border: 'bd' };
  function useVars(v, kind) {
    if (v.indexOf('var(') < 0) return mapColors(v, kind);
    if (/(rgb|hsl)a?\(/i.test(v)) {
      var a = alphaVars(v, kind);
      if (a !== v) { v = a; if (v.indexOf('var(') < 0) return v; }
    }
    var k = VK[kind], out = '', i = 0;
    for (;;) {
      var j = v.indexOf('var(', i);
      if (j < 0) { out += mapColors(v.slice(i), kind); break; }
      out += mapColors(v.slice(i, j), kind);
      var depth = 0, e = j + 3;
      for (; e < v.length; e++) { if (v[e] === '(') depth++; else if (v[e] === ')' && !--depth) break; }
      var inner = v.slice(j + 4, e), c = inner.indexOf(','), name = (c < 0 ? inner : inner.slice(0, c)).trim();
      var fb = c < 0 ? '' : ',' + useVars(inner.slice(c + 1), kind);
      if (!k || name.indexOf('--ike-') === 0) out += 'var(' + name + fb + ')';
      else out += 'var(--ike-' + k + '-' + name.slice(2) + ',var(' + name + fb + '))';
      i = e + 1;
    }
    return out;
  }
  function defineVar(n, v) {              // -> declarations text, '' when not a colour
    v = v.trim();
    if (!v || n.indexOf('--ike-') === 0) return '';
    var c = parse(v), name = n.slice(2);
    if (c) return n + ':' + mapColor(c, 'bg') + ';--ike-fg-' + name + ':' + mapColor(c, 'fg') + ';--ike-bd-' + name + ':' + mapColor(c, 'border') + ';';
    var t = v.match(TRIPLE);
    // channels of a colour (59 130 246, used as rgb(var(--c) / .5)); not 1 1 1 or 0 0 0
    // of a scale or a translation, unless the name says colour
    if (t && (+t[1] > 1 || +t[2] > 1 || +t[3] > 1 || COLOR_NAME.test(name))) {
      var cc = [+t[1], +t[2], +t[3], 1], sep = v.indexOf(',') >= 0 ? ', ' : ' ';
      return n + ':' + rgbTriple(mapColor(cc, 'bg'), sep) + ';--ike-fg-' + name + ':' + rgbTriple(mapColor(cc, 'fg'), sep) +
        ';--ike-bd-' + name + ':' + rgbTriple(mapColor(cc, 'border'), sep) + ';';
    }
    // hue, saturation and lightness (shadcn/ui: --background: 0 0% 100%, used as hsl(var(--background)))
    var hl = v.match(HSL_TRIPLE);
    if (hl) {
      var hc = parse('hsl(' + hl[1] + ',' + hl[3] + '%,' + hl[4] + '%)'), hs = hl[2].indexOf(',') >= 0 ? ', ' : ' ';
      if (hc) {
        var hb = hslTriple(mapColor([hc[0], hc[1], hc[2], 1], 'bg'), hs),
          hf = hslTriple(mapColor([hc[0], hc[1], hc[2], 1], 'fg'), hs),
          hd = hslTriple(mapColor([hc[0], hc[1], hc[2], 1], 'border'), hs);
        if (hb && hf && hd) return n + ':' + hb + ';--ike-fg-' + name + ':' + hf + ';--ike-bd-' + name + ':' + hd + ';';
      }
    }
    // another variable, with a colour to use when that one is not defined
    // (--background-color: var(--theme-bg, #fff), a shop's widgets): the fallback
    // is mapped in all three, else an undefined theme leaves the light colour
    if (v.indexOf('var(') >= 0 && !/[;{}]/.test(v)) {
      var vb = useVars(v, 'bg');
      return (vb !== v ? n + ':' + vb + ';' : '') + '--ike-fg-' + name + ':' + useVars(v, 'fg') + ';--ike-bd-' + name + ':' + useVars(v, 'border') + ';';
    }
    if (v.indexOf('gradient') >= 0) return n + ':' + mapColors(v, 'bg') + ';';
    if (COLTEST.test(v) && (/shadow|-bg|background/i.test(n) || /px/.test(v))) return n + ':' + mapColors(v, 'bg') + ';';
    return '';
  }

  // --- background pictures: light ones are made dark, photos kept -----------------
  var pics = new Map();                     // absolute url -> {state, data, waiting: [fn]}
  var pictureLimit = 256, pictureCharLimit = 4 * 1024 * 1024;
  var pictureChars = 0, pendingPictures = 0, pictureTrim = 0;
  var work = null;
  function trimPicturesLater() {
    if (pendingPictures || pictureTrim || (pics.size <= pictureLimit && pictureChars <= pictureCharLimit)) return;
    pictureTrim = setTimeout(function () {
      pictureTrim = 0;
      // Give declarations waiting for the next frame their completed layers.
      // The frame will request a trim again after it consumes them.
      if (pendingPictures || frame) return;
      // over the size in characters only the pictures that hold some are let go;
      // a picture left as it is keeps its verdict (kept), so that the page's next
      // pass does not load it again (a page with a few large darkened pictures and
      // many small icons made room, asked for the icons again, made room again...)
      for (var entry of pics) {
        var overCount = pics.size > pictureLimit, overChars = pictureChars > pictureCharLimit;
        if (!overCount && !overChars) break;
        if (!overCount && !entry[1].data) continue;
        if (entry[1].state === 'keep') remember(entry[0]);
        pics.delete(entry[0]);
        if (entry[1].data) pictureChars -= entry[1].data.length;
      }
      stats.pictureCacheEntries = pics.size;
      stats.pictureCacheChars = pictureChars;
    }, 0);
  }
  var kept = new Set(), KEPT = { state: 'keep', data: null, waiting: [] };
  function remember(url) {
    if (kept.size >= 20000) kept.clear();
    kept.add(url);
  }
  // The engine's own downloads (the pictures it judges and their first bytes, other sites'
  // style sheets, icon files): at most NET_MAX at a time, each at a low priority, the rest
  // waiting their turn. The speed study of 1.1.37: on a site's first visit (an empty cache)
  // the engine asked at once for every picture its rules name, about 230 on Speedometer 3.1,
  // competing with the page's own requests (the run half as long again, and a page's own
  // requests could fail). They come from the cache as before when the page has loaded them;
  // a slot is given back after 10 s whatever the answer, so one that never answers stops nothing.
  var NET_MAX = 4, netBusy = 0, netQueue = [];
  function netFetch(url, opts, read) {
    return new Promise(function (ok, no) {
      netQueue.push(function () {
        var o = { priority: 'low' }, freed = false;
        for (var k in opts) o[k] = opts[k];
        var free = function () { if (freed) return; freed = true; netBusy--; netNext(); };
        netBusy++;
        setTimeout(free, 10000);
        fetch(url, o).then(read).then(function (v) { free(); ok(v); }, function (e) { free(); no(e); });
      });
      netNext();
    });
  }
  function netNext() {
    while (netBusy < NET_MAX && netQueue.length) netQueue.shift()();
  }
  // "logo" as a word in a name (a file, an id, a class): lookAt, picture
  var LOGO_WORD = /(^|[^a-z])(logo|logotype|wordmark|brand)([^a-z]|$)/i;
  function picture(url, done) {
    var p = pics.get(url);
    if (!p && kept.has(url)) return KEPT;
    if (p) {
      if (p.state === 'wait') {
        if (done) p.waiting.push(done);
      } else {
        pics.delete(url);
        pics.set(url, p);
      }
      return p;
    }
    p = { state: 'wait', data: null, waiting: done ? [done] : [] };
    pics.set(url, p);
    stats.pictures++;
    pendingPictures++;
    stats.pictureCacheEntries = pics.size;
    var end = function (data) {
      if (p.state !== 'wait') return;
      p.state = data ? 'dark' : 'keep';
      p.data = data;
      pendingPictures--;
      changed = true;
      if (!data) seenLater();
      if (data) pictureChars += data.length;
      stats.pictureCacheChars = pictureChars;
      var w = p.waiting;
      p.waiting = [];
      for (var i = 0; i < w.length; i++) w[i]();
      trimPicturesLater();
    };
    // the picture, decoded (src: an ImageBitmap, or an <img>), is judged; bytes: its
    // file when it was read (a Blob), so that a moving one is told without reading it again
    var judge = function (src, w, h, bytes) {
      var release = function () { if (src.close) src.close(); };
      try {
        if (!work) work = new OffscreenCanvas(32, 32).getContext('2d', { willReadFrequently: true });
        work.clearRect(0, 0, 32, 32);
        work.drawImage(src, 0, 0, 32, 32);
        var d = work.getImageData(0, 0, 32, 32).data, clear = 0, n = 0, sum = 0, sq = 0, ink = 0, bright = 0;
        for (var i = 0; i < d.length; i += 4) {
          if (d[i + 3] < 30) { clear++; continue; }
          var y = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
          n++; sum += y; sq += y * y;
          if (y > 0.7) bright++;
          else if (y < 0.3 && Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]) < 40) ink++;
        }
        if (!n) { release(); end(null); return; }
        // a drawing (SVG) is small whatever it says: one with no size of its own reads 300 x 150
        // (a select's dark arrow, a close button's cross stayed dark on the dark field)
        var drawn = /^data:image\/svg|\.svg(?:[?#]|$)/i.test(url);
        var avg = sum / n, sd = Math.sqrt(Math.max(0, sq / n - avg * avg)), small = drawn || (w <= 256 && h <= 256);
        var darkIcon = clear > 256 && ((avg < 0.3 && sd < 0.15 && small) || // a flat dark drawing on transparency
          // the site's logo as a background: only by its file name ("logo" in it),
          // as for a logo picture (lookAt), never another dark picture
          (logoInk(ink, bright, n) && LOGO_WORD.test(url.split(/[?#]/)[0].split('/').pop())));
        var lightPanel = clear < 50 && avg > 0.75 && (small || sd < 0.08); // light texture or plain light area
        // a large light backdrop (text is drawn on it): Dark Reader hides it, here
        // it is made dark and keeps its details: a drawing inverted, a photo dimmed
        var drawing = /^data:image\/svg|\.svg(?:[?#]|$)/i.test(url);
        var lightBackdrop = !(w <= 256 && h <= 256) && clear < 50 && avg > 0.7;
        if (!(darkIcon || lightPanel || lightBackdrop) || w > 2048 || h > 2048) { release(); end(null); return; }
        var convert = function () {
          try {
            var cv = new OffscreenCanvas(w, h), c2 = cv.getContext('2d');
            c2.filter = lightBackdrop && !lightPanel && !drawing ? 'brightness(32%)' : 'invert(100%) hue-rotate(180deg)';
            c2.drawImage(src, 0, 0, w, h);
            release();
            cv.convertToBlob().then(function (blob) {
              var r = new FileReader();
              r.onload = function () { end(r.result); };
              r.onerror = function () { end(null); };
              r.readAsDataURL(blob);
            }, function () { end(null); });
          } catch (e) { release(); end(null); }
        };
        // a large light backdrop that moves is kept moving, as the page has it (its
        // captions get the halo: seenNow). A small light texture or a dark icon is
        // still made dark or light, its first frame (kept light, the words drawn on
        // it read 1.2 to 3:1: the review of 1.1.34)
        if (!lightBackdrop || lightPanel || darkIcon || drawing) convert();
        else moving(url, bytes).then(function (m) {
          if (m) { stats.moving++; release(); end(null); } else convert();
        });
      } catch (e) { release(); end(null); }   // a picture of another site without permission
    };
    var viaImage = function () {
      var img = new Image();
      img.crossOrigin = 'anonymous';        // no cross-origin credentials; non-CORS pictures stay as they are
      img.onerror = function () { end(null); };
      img.onload = function () { judge(img, img.naturalWidth || 64, img.naturalHeight || 64, null); };
      img.src = url;
    };
    // Its bytes read from the browser's cache (the page has just loaded the picture),
    // decoded away from the page's thread: an <img> of the engine's held up the page's
    // load event and was decoded on the page's thread when it was first drawn (the
    // review of 1.1.34: 21 backgrounds, 30 ms of the page's thread, a load event later
    // than Dark Reader's). A drawing (SVG), or a page whose policy forbids the engine
    // to read it: an <img>, as before.
    if (typeof createImageBitmap !== 'function' || /^data:image\/svg|\.svg(?:[?#]|$)/i.test(url)) viaImage();
    else {
      netFetch(url, { credentials: 'omit', cache: 'force-cache' }, function (r) {
        if (!r.ok || (r.headers.get('content-type') || '').toLowerCase().indexOf('svg') >= 0) throw new Error('img');
        return r.blob();
      }).then(function (blob) {
        return createImageBitmap(blob).then(function (bmp) { judge(bmp, bmp.width, bmp.height, blob); });
      }).catch(function () { if (p.state === 'wait') viaImage(); });
    }
    return p;
  }
  // --- a large animated backdrop is not made a still one -----------------------------
  // A GIF, an APNG, an animated WebP or AVIF dimmed through the canvas became its
  // first frame (GIF and APNG were left alone by their name, still ones too). Told by
  // its first bytes (an address or a server's type does not say it: a .png can move,
  // a .gif can be still), read again from the browser's cache (the picture was just
  // loaded: no download where the server lets it be kept), not decoded again. A page
  // whose policy forbids the engine to read it: by the name, as before.
  function moving(url, bytes) {
    if (/^(?:blob:|data:image\/(?:svg|jpe?g))|\.(?:svg|jpe?g)(?:[?#]|$)/i.test(url)) return Promise.resolve(false);
    stats.sniffs++;
    if (bytes) {
      return bytes.arrayBuffer().then(function (b) { return animatedBytes(new Uint8Array(b)); }, function () { return false; });
    }
    return netFetch(url, { credentials: 'omit', cache: 'force-cache' }, function (r) {
      var type = (r.headers.get('content-type') || '').toLowerCase();
      if (!r.ok || /^(?:image\/(?:jpeg|svg)|text\/)/.test(type)) return false;
      return r.arrayBuffer().then(function (b) { return animatedBytes(new Uint8Array(b)); });
    }).catch(function () { return /\.(?:gif|apng)(?:[?#]|$)/i.test(url); });
  }
  function animatedBytes(b) {
    var n = b.length;
    function str(i, l) { return i + l > n ? '' : String.fromCharCode.apply(null, b.subarray(i, i + l)); }
    function u32(i) { return ((b[i] << 24) | (b[i + 1] << 16) | (b[i + 2] << 8) | b[i + 3]) >>> 0; }
    if (str(0, 4) === 'GIF8') return gifFrames(b) > 1;
    if (b[0] === 0x89 && str(1, 3) === 'PNG') {        // APNG: an animation chunk before the picture's data
      for (var i = 8; i + 12 <= n; i += 12 + u32(i)) {
        var t = str(i + 4, 4);
        if (t === 'acTL') return u32(i + 8) > 1;
        if (t === 'IDAT') return false;
      }
      return false;
    }
    if (str(0, 4) === 'RIFF' && str(8, 4) === 'WEBP') return str(12, 4) === 'VP8X' && !!(b[20] & 2);
    if (str(4, 4) === 'ftyp') {                         // AVIF: an image sequence among its brands
      for (var j = 8, e = Math.min(u32(0), n); j + 4 <= e; j += 4) if (str(j, 4) === 'avis') return true;
    }
    return false;
  }
  function gifFrames(b) {
    var n = b.length, i = 13, frames = 0;
    if (b[10] & 0x80) i += 3 << ((b[10] & 7) + 1);
    function blocks() { while (i < n && b[i]) i += b[i] + 1; i++; }
    while (i < n && frames < 2) {
      if (b[i] === 0x2c) {
        frames++;
        var packed = b[i + 9];
        i += 10;
        if (packed & 0x80) i += 3 << ((packed & 7) + 1);
        i++;
        blocks();
      } else if (b[i] === 0x21) { i += 2; blocks(); }
      else break;
    }
    return frames;
  }
  var URL_RE = /url\(\s*(?:"((?:[^"\\]|\\.)*)"|'((?:[^'\\]|\\.)*)'|([^"')\s]+))\s*\)/g;
  function mapImage(v, base, again, skipPicture, gradKind) {
    gradKind = gradKind || 'bg';
    if (v.indexOf('url(') < 0) {
      return { value: v.indexOf('gradient') >= 0 ? mapColors(v, gradKind) : null, pending: false };
    }
    var changed = v.indexOf('gradient') >= 0, pending = false;
    var out = v.replace(URL_RE, function (m, dq, sq, bare) {
      var u = (dq !== undefined ? dq : sq !== undefined ? sq : bare).replace(/\\(.)/g, '$1');
      if (/^data:image\/svg|^data:/.test(u) && u.length > 4000) return m;
      var abs;
      try { abs = new URL(u, base || dBase()).href; } catch (e) { return m; }
      if (skipPicture) return 'url("' + abs.replace(/["\\]/g, '\\$&') + '")';
      // One pending layer is enough to trigger the next pass for this value.
      var p = picture(abs, pending ? null : again);
      if (p.state === 'wait') pending = true;
      if (p.state === 'dark') { changed = true; return 'url("' + p.data + '")'; }
      return 'url("' + abs.replace(/["\\]/g, '\\$&') + '")';
    });
    return { pending: pending, value: changed ? out.replace(
      /(linear|radial|conic|repeating-linear|repeating-radial)-gradient\((?:[^()]|\([^()]*\))*\)/g,
      function (g) { return mapColors(g, gradKind); }) : null };
  }

  var imageSources = new WeakMap();
  function clipsText(st) {
    return st.getPropertyValue('background-clip') === 'text' || st.getPropertyValue('-webkit-background-clip') === 'text';
  }
  // the gradients of a value, each mapped with its variables per use (the rest,
  // pictures and the variables between the layers, left as written)
  function mapGradients(v, kind) {
    var out = '', i = 0;
    for (;;) {
      var j = v.indexOf('gradient(', i);
      if (j < 0) return out + v.slice(i);
      var depth = 0, e = j + 8;
      for (; e < v.length; e++) { if (v[e] === '(') depth++; else if (v[e] === ')' && !--depth) break; }
      out += v.slice(i, j) + useVars(v.slice(j, e + 1), kind);
      i = e + 1;
    }
  }
  // a layer with no picture reads "initial" in a list (background: a gradient,
  // a colour): written back so, the whole declaration is not valid and the page's
  // light one stays. Such a layer is "none".
  function layerList(v) {
    return v && v.indexOf('initial') >= 0 ? v.replace(/(^|,)(\s*)initial(?=\s*(,|$))/g, '$1$2none') : v;
  }
  function background(st, value, mine, base, again, skipPicture, kind) {
    var ours = mine && mine['background-image'] === value;
    kind = kind || (clipsText(st) ? 'fg' : 'bg');
    var source = ours ? imageSources.get(st) : value;
    if (source && source.indexOf('var(') >= 0 && source.indexOf('gradient(') >= 0) {
      // a gradient next to a variable (linear-gradient(#fff, #fff), var(--picture)):
      // its colours are mapped, the variable left to its own definition
      imageSources.delete(st);
      var g = layerList(mapGradients(source, kind));
      return g !== value ? g : null;
    }
    if (!source || source === 'none' || source.indexOf('var(') >= 0) {
      imageSources.delete(st);
      return null;
    }
    var mapped = mapImage(source, base, again, skipPicture, kind);
    // Retain the author value only while asynchronous layers can still change
    // our output. A new value written by the page takes precedence.
    if (mine && mapped.pending) imageSources.set(st, source);
    else imageSources.delete(st);
    var mv = layerList(mapped.value);
    return mv !== value ? mv : null;
  }

  // --- one style declaration -> the override text ------------------------------
  function onPicture(st) { return st.getPropertyValue('background-image').indexOf('url(') >= 0; }
  // light text drawn on a picture keeps its own colour (Dark Reader dims it: less contrast on photos)
  function keepLight(p, v, st) {
    if (p !== 'color' || !onPicture(st)) return false;
    var c = parse(v);
    return !!c && toHsl(c[0], c[1], c[2])[2] >= 0.5;
  }
  // --- icons drawn through a mask ---------------------------------------------------
  // A small element whose picture is a mask (mask-image: url(icon.svg)) shows its
  // background colour only through the icon's shape: that colour is the icon's, and
  // is mapped as text is (a dark icon on a light button stayed dark on the button
  // made dark: 1.02:1). Only what is plainly an icon: a mask of pictures (no
  // gradient, no variable), a size of at most 64 px given in the same declaration,
  // no text, no picture of its own; and the page's other rules for the same element
  // (:hover, :focus-visible, :disabled, a toolbar's own colour), known by the last
  // part of their selectors.
  var iconKeys = new Set();
  var STATE = /:(?:hover|focus-visible|focus-within|focus|active|disabled|enabled|checked|indeterminate|visited|any-link|link|target)(?![\w-])/g;
  function keysOf(sel) {
    return sel.split(',').map(function (one) {
      var parts = one.replace(STATE, '').trim().split(/\s*[\s>+~]\s*/);
      return parts[parts.length - 1];
    });
  }
  // null: not given; NaN: not a length we can judge. A size written as a formula of
  // lengths (an encyclopedia's icons: calc(var(--font-size-medium, 1rem) + 4px)) is judged by
  // its variables' own fallbacks and the sum of its lengths, never less than it can be
  function cssPx(v) {
    if (!v) return null;
    v = v.trim();
    var m = /^(\d*\.?\d+)(px|r?em)$/.exec(v);
    if (m) return +m[1] * (m[2] === 'px' ? 1 : 16);
    if (!/^(?:calc|min|max|clamp|var)\(/.test(v) || v.length > 200) return NaN;
    for (var i = 0; i < 5 && v.indexOf('var(') >= 0; i++) v = v.replace(/var\(\s*--[\w-]+\s*,\s*([^()]*(?:\([^()]*\))?[^()]*)\)/g, '$1');
    if (v.indexOf('var(') >= 0 || /\d(?:%|v[whib]|vmin|vmax|ch|ex|cq\w*)/.test(v) || /[*\/]/.test(v)) return NaN;
    var sum = 0, any = false, re = /(\d*\.?\d+)(px|r?em)\b/g, t;
    while ((t = re.exec(v))) { sum += +t[1] * (t[2] === 'px' ? 1 : 16); any = true; }
    return any ? sum : NaN;
  }
  function smallBox(st) {
    var w = cssPx(st.getPropertyValue('width')), h = cssPx(st.getPropertyValue('height'));
    if (w === null && h === null) return false;
    return (w === null || w <= 64) && (h === null || h <= 64);
  }
  // A mark drawn as a small or thin box of colour with nothing in it (a menu's three bars, the
  // two bars of a close cross, a slider's dots, a status dot, a stepper's line): its colour is
  // the mark's, not a background's. Mapped as a background it was dark on the dark page
  // (invisible): mapped as text is (a dark bar made light, a white knob kept light, a green
  // status dot kept green; the active dot stays the brighter one).
  // An element of such a rule that holds words after all (a counter) is looked at as the page
  // arrives and its background mapped as a background again (checkIcons).
  // (a rule of the same element's class that gives only another colour - the active dot,
  // .dot.on - is the same mark's)
  var markKeys = new Set();
  function bare(st) {
    return !(st.getPropertyValue('background-image').indexOf('url(') >= 0 || words(st.getPropertyValue('content')) ||
      st.getPropertyValue('color') || st.getPropertyValue('padding') || st.getPropertyValue('padding-left') ||
      TYPE.some(function (t) { return st.getPropertyValue(t); }));
  }
  function classes(k) { return k.match(/[.#][\w-]+/g) || []; }
  function markRule(st, selector) {
    var sel = (typeof selector === 'function' ? selector() : selector) || '';
    if (markBox(st)) {
      if (sel && !/::?(?:before|after)/i.test(sel) && markKeys.size < 2000) {
        keysOf(sel).forEach(function (k) { classes(k).forEach(function (t) { markKeys.add(t); }); });
      }
      return true;
    }
    if (!markKeys.size || !sel || st.getPropertyValue('width') || st.getPropertyValue('height') || !bare(st)) return false;
    return keysOf(sel).every(function (k) { return classes(k).some(function (t) { return markKeys.has(t); }); });
  }
  function markBox(st) {
    if (!bare(st)) return false;
    var w = cssPx(st.getPropertyValue('width')), h = cssPx(st.getPropertyValue('height'));
    if (!(w > 0) || !(h > 0)) return false;
    return (w <= 24 && h <= 24) || (Math.min(w, h) <= 4 && Math.max(w, h) <= 400);
  }
  function masked(st) {
    var m = st.getPropertyValue('mask-image');
    if (m && m !== 'none') return m.indexOf('url(') >= 0 && !/gradient\(|var\(/.test(m);
    return !!(st.getPropertyValue('mask-size') || st.getPropertyValue('mask-repeat'));
  }
  // what is set only for an element that holds words (an avatar's initials)
  var TYPE = ['font-size', 'font-weight', 'font-family', 'line-height', 'text-align', 'text-transform', 'letter-spacing',
    'justify-content'];
  function words(c) { return !!c && c !== 'none' && c !== 'normal' && !/^(?:""|'')$/.test(c); }
  function iconRule(st, selector) {
    if (st.getPropertyValue('background-image').indexOf('url(') >= 0) return false;
    var sel = (typeof selector === 'function' ? selector() : selector) || '';
    if (masked(st)) {
      // a mask whose size another rule gives (a site's search field): its elements are
      // looked at as they are drawn (iconColours), never taken for an icon here
      // (with its size too: a utility class of another rule may give its colour, bg-dark)
      if (sel && sel.indexOf(':') < 0 && iconSelectors.size < 100) iconSelectors.add(sel);
      if (!smallBox(st) || st.getPropertyValue('color') || words(st.getPropertyValue('content')) || TYPE.some(function (t) {
        return st.getPropertyValue(t);
      })) return false;
      if (sel && iconKeys.size < 4000) keysOf(sel).forEach(function (k) { if (/[.#[]/.test(k)) iconKeys.add(k); });
      return true;
    }
    if (!iconKeys.size || !sel) return false;
    var keys = keysOf(sel);
    for (var i = 0; i < keys.length; i++) if (!iconKeys.has(keys[i])) return false;
    return true;
  }
  function iconElement(el, st) {
    if (st.getPropertyValue('background-image').indexOf('url(') >= 0 || el.firstElementChild) return false;
    var icon = false;
    if (masked(st) && (st.getPropertyValue('width') || st.getPropertyValue('height'))) icon = smallBox(st);
    else if (iconKeys.size) {
      for (var i = 0; i < el.classList.length && !icon; i++) icon = iconKeys.has('.' + CSS.escape(el.classList[i]));
    }
    return icon && !(el.textContent || '').trim();
  }
  // --- other techniques of the pages (the review of 1.1.34, tests/dark_engine/techniques.py) ---
  // n, v: a property and its value as written; -> the value to write, or null
  //  mix-blend-mode multiply: a product photographed on white "cut out" of a light grey
  //    page (shops) turned nearly black on the dark one: drawn as it is
  //  filter: brightness(0): a logo made black for a light page was black on black: made light
  //  text-shadow 0 0 0 with a transparent text colour: the shadow is the text's colour
  //  scrollbar-color, border-image-source, content: url(): colours and pictures as elsewhere
  var BLEND = /^\s*(?:multiply|darken|color-burn|plus-darker)\s*$/i, BLACKEN = /brightness\(\s*0*(?:\.0*)?%?\s*\)/i;
  // a box's shadow that is a thin ring (0 0 0 1px: a button's or a card's edge drawn as a
  // shadow, as design systems do) is a border, mapped as borders are; other shadows as
  // backgrounds (the ring was dark on the dark page: the button lost its edge)
  var ringsMapped = new Map();
  function shadows(v) {
    var r = ringsMapped.get(v);
    if (r !== undefined) return r;
    r = v.split(/,(?![^(]*\))/).map(function (layer) {
      var rest = layer.replace(COLRE, ' ').replace(/\binset\b/, ' ').trim().split(/\s+/);
      var px = rest.map(cssPx);
      var ring = px.length === 4 && px[0] === 0 && px[1] === 0 && px[2] === 0 && px[3] > 0 && px[3] <= 4;
      return mapColors(layer, ring ? 'border' : 'bg');
    }).join(',');
    if (ringsMapped.size > 2000) ringsMapped.clear();
    ringsMapped.set(v, r);
    return r;
  }
  function zeroShadow(v) {
    var layers = v.split(/,(?![^(]*\))/);
    for (var i = 0; i < layers.length; i++) {
      var rest = layers[i].replace(COLRE, ' ').trim().split(/\s+/);
      for (var j = 0; j < rest.length; j++) if (rest[j] && !/^0(?:px|r?em)?$/.test(rest[j])) return false;
    }
    return true;
  }
  function technique(n, v, base, again) {
    if (!v || v.indexOf('var(') >= 0) return null;
    if (n === 'mix-blend-mode') return BLEND.test(v) ? 'normal' : null;
    if (n === 'filter') return BLACKEN.test(v) && !/invert\(/i.test(v.slice(v.search(BLACKEN))) ? v + ' invert(0.88)' : null;
    if (n === 'scrollbar-color') return v === 'auto' ? null : mapColors(v, 'bg');
    if (n === 'border-image-source' || n === 'content') {
      if (n === 'content' && v.indexOf('url(') < 0 && v.indexOf('gradient(') < 0) return null;
      var m = mapImage(v, base, again, false, 'bg');
      return m.value && m.value !== v ? m.value : null;
    }
    return null;
  }
  var TECHNIQUES = { 'mix-blend-mode': 1, filter: 1, 'scrollbar-color': 1, 'border-image-source': 1, content: 1 };
  var KIND = {}, KEYWORD = /^(transparent|inherit|currentcolor|initial|unset|none|revert)$/i;
  PROPS.forEach(function (p) { KIND[p[0]] = p[1]; });
  function imp(st, n) { return st.getPropertyPriority(n) ? ' !important' : ''; }
  // A block of thousands of colour variables (a site's whole palette in one rule): the
  // engine finds a custom property by going through the block, so reading each in turn
  // costs with the square of their number (3,000 variables: 100 ms a reading, and the
  // rule is read again whenever one of its pictures comes back). From LARGE declarations
  // on they are read once, from the block's own text.
  var LARGE = 200;
  // The custom properties of a declaration block read in one pass from its text:
  // name -> [value, priority], or null when the text is not what was expected.
  function customsOf(st) {
    var text = st.cssText, n = text.length, out = new Map(), i = 0, names = [];
    while (i < n) {
      while (i < n && text.charCodeAt(i) === 32) i++;
      if (i >= n) break;
      var c0 = i, colon = -1, depth = 0, ch;
      for (; i < n; i++) {
        ch = text.charCodeAt(i);
        if (ch === 92) { i++; continue; }                                 // an escape
        if (ch === 34 || ch === 39) {                                     // a string
          for (i++; i < n && text.charCodeAt(i) !== ch; i++) if (text.charCodeAt(i) === 92) i++;
          continue;
        }
        if (ch === 47 && text.charCodeAt(i + 1) === 42) {                 // a comment
          i = text.indexOf('*/', i + 2);
          if (i < 0) return null;
          i++;
          continue;
        }
        if (ch === 40 || ch === 91 || ch === 123) depth++;
        else if (ch === 41 || ch === 93 || ch === 125) depth--;
        else if (ch === 58 && colon < 0 && !depth) colon = i;
        else if (ch === 59 && !depth) break;
      }
      if (colon < 0 || depth || i >= n) return null;                      // every declaration ends with ";"
      var name = text.slice(c0, colon);
      if (name.charCodeAt(0) === 45 && name.charCodeAt(1) === 45) {
        var v = text.slice(colon + 1, i), prio = '';
        if (v.charCodeAt(0) === 32) v = v.slice(1);
        if (v.length >= 11 && v.slice(-11) === ' !important') { v = v.slice(0, -11); prio = 'important'; }
        out.set(name, [v, prio]);
        names.push(name);
      }
      i++;
    }
    // the same names in the same order as the block gives them, and the block's own
    // answer for the first and the last of them
    var k = 0;
    for (var j = 0; j < st.length; j++) {
      var nm = st[j];
      if (nm.charCodeAt(0) === 45 && nm.charCodeAt(1) === 45 && nm !== names[k++]) return null;
    }
    if (k !== names.length) return null;
    for (var s = 0; s < 2 && names.length; s++) {
      var pick = names[s ? names.length - 1 : 0], got = out.get(pick);
      if (st.getPropertyValue(pick) !== got[0] || st.getPropertyPriority(pick) !== got[1]) return null;
    }
    return out;
  }
  // one pass over the properties the declaration holds (longhands): a colour
  // property is mapped, a shorthand holding a var() (its longhands read empty)
  // is written again with its variables per use. -> [[name, value, priority], ...]
  // keep: also the values that do not change (an override sheet keeps the
  // page's cascade order with them); mine: the values written into this
  // declaration before (never mapped twice)
  function items(st, base, again, keep, mine, selector) {
    var out = [], shorts = false, v, icon;
    out.was = {};
    function isIcon() { if (icon === undefined) icon = iconRule(st, selector); return icon; }
    var mark;
    function isMark() { if (mark === undefined) mark = markRule(st, selector); return mark; }
    var customs = st.length >= LARGE ? customsOf(st) : null, own;
    out.customs = customs;
    function add(n, val) { out.push([n, val, st.getPropertyPriority(n)]); }
    function addText(t, priority) {
      if (!t) return;
      t.split(';').forEach(function (pair) {
        var c = pair.indexOf(':');
        if (c > 0) out.push([pair.slice(0, c), pair.slice(c + 1), priority]);
      });
    }
    for (var j = 0; j < st.length; j++) {
      var n = st[j], k = KIND[n];
      if (n === 'mask-image') isIcon();                 // a mask with no colour of its own: its elements looked at
      if (n.charCodeAt(0) === 45 && n.charCodeAt(1) === 45) {
        own = customs && customs.get(n);
        v = own ? own[0] : st.getPropertyValue(n);
        if (!mine || mine[n] !== v) {
          if (v.indexOf('url(') >= 0) {
            var pic = mapImage(v.trim(), base, again);
            if (pic.value) out.push([n, pic.value, own ? own[1] : st.getPropertyPriority(n)]);
          } else {
            out.was[n] = v;                             // the page's own value (inRule's single write)
            addText(defineVar(n, v), own ? own[1] : st.getPropertyPriority(n));
          }
        }
        continue;
      }
      if (k) {
        v = st.getPropertyValue(n);
        if (!v) { shorts = true; continue; }
        if (mine && mine[n] === v) continue;
        if (n === 'background-color' && /^currentcolor$/i.test(v) && !isIcon()) {
          // a background of the text's own colour (background: currentColor on a box): the
          // text is made light, its box must not be
          var cc = parse(st.getPropertyValue('color'));
          if (cc) { add(n, mapColor(cc, 'bg')); continue; }
        }
        if (n === 'background-color' && !KEYWORD.test(v) && isIcon()) k = 'fg';
        else if (n === 'background-color' && !KEYWORD.test(v) && isMark()) k = 'fg';
        if (v.indexOf('var(') >= 0) {
          var uv = useVars(v, k);
          if (uv !== v || keep) add(n, uv);                 // nothing to write when nothing changes
          continue;
        }
        var m = keepLight(n, v, st) ? null : mapValue(v, k);
        // other values are kept in an override sheet so that the cascade order stays
        // the page's, except the keywords that cannot lose a colour
        if (m) add(n, m);
        else if (keep && !KEYWORD.test(v)) add(n, v);
      } else if (n === 'background-image') {
        v = st.getPropertyValue(n);
        if (!v) { shorts = true; continue; }
        var nb = background(st, v, mine, base, again,
          fix.ignoreImage.length ? skipRuleImage(typeof selector === 'function' ? selector() : selector) : false,
          v.indexOf('gradient(') >= 0 && (isIcon() || isMark()) ? 'fg' : null);
        if (nb) add(n, nb);
      } else if (n === 'box-shadow' || n === 'text-shadow') {
        v = st.getPropertyValue(n);
        if (mine && mine[n] === v) continue;
        if (v && v !== 'none') {
          if (v.indexOf('var(') < 0) add(n, n === 'text-shadow' ? mapColors(v, zeroShadow(v) ? 'fg' : 'bg') : shadows(v));
          else if (keep) add(n, v);
        }
      } else if (TECHNIQUES[n]) {
        v = st.getPropertyValue(n);
        if (mine && mine[n] === v) continue;
        var tv = technique(n, v, base, again);
        if (tv) add(n, tv);
        else if (keep && v && n !== 'content') add(n, v);
      }
    }
    if (shorts) {
      for (var i = 0; i < SHORT.length; i++) {
        var sn = SHORT[i][0];
        v = st.getPropertyValue(sn);
        if (v && v.indexOf('var(') >= 0 && (!mine || mine[sn] !== v)) {
          var us = useVars(v, sn === 'background' && isIcon() ? 'fg' : SHORT[i][1]);
          if (us !== v || keep) add(sn, us);
        }
      }
    }
    if (!icon && (!mine || (mine.color === undefined && mine['background-color'] === undefined))) guard(st, out);
    out.icon = !!icon;
    out.mark = !!mark;
    return out;
  }
  function decl(st, base, again, selector) {
    var l = items(st, base, again, true, null, selector), t = '';
    for (var i = 0; i < l.length; i++) t += l[i][0] + ':' + l[i][1] + (l[i][2] ? ' !important' : '') + ';';
    return t;
  }
  // a rule that gives both a text and a background colour (buttons, tabs, badges):
  // the text keeps at least 4.5:1 against that background once both are mapped
  function lum(c) {
    var f = function (v) { v /= 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  }
  function contrast(fg, bg, bgLuminance) {
    var fgLuminance = lum(fg[3] === 1 ? fg : [
      fg[0] * fg[3] + bg[0] * (1 - fg[3]),
      fg[1] * fg[3] + bg[1] * (1 - fg[3]),
      fg[2] * fg[3] + bg[2] * (1 - fg[3])
    ]);
    return (Math.max(bgLuminance, fgLuminance) + 0.05) / (Math.min(bgLuminance, fgLuminance) + 0.05);
  }
  function guard(st, out) {
    var fv = st.getPropertyValue('color'), bv = st.getPropertyValue('background-color');
    var fc = fv && parse(fv), bc = bv && parse(bv);
    if (!fc || !bc || bc[3] < 0.5 || onPicture(st)) return;
    var fm = parse(mapColor(fc, 'fg')), bm = parse(mapColor(bc, 'bg'));
    if (!fm || !bm) return;
    var lb = lum(bm);
    if (contrast(fm, bm, lb) >= 4.5) return;
    var alpha = fm[3];
    var onWhite = contrast([255, 255, 255, alpha], bm, lb);
    var onBlack = contrast([0, 0, 0, alpha], bm, lb);
    // An intentionally faint color may never reach the target at its opacity.
    if (Math.max(onWhite, onBlack) < 4.5) return;
    var hsl = toHsl(fm[0], fm[1], fm[2]), up = onWhite >= onBlack, l = hsl[2];
    for (var i = 0; i < 20; i++) {
      l = up ? Math.min(1, l + 0.04) : Math.max(0, l - 0.04);
      var c = parse(css(hsl[0], hsl[1], l, alpha));
      if (contrast(c, bm, lb) >= 4.5) break;
    }
    out.push(['color', css(hsl[0], hsl[1], l, fm[3]), st.getPropertyPriority('color')]);
  }
  // the page's own rules, changed where they are (sheets the page can read: its
  // own site's, its <style> elements, the sheets it builds in script): no copy of
  // any selector, the cascade exactly the page's, nothing for the engine to match
  // twice. A rule is done once; the values written are remembered per rule.
  var ruleWrote = new WeakMap();
  // the text the engine wrote for each name of a rule, as it gave it (the block gives it back
  // as the engine keeps it): a rule read again for a picture's sake writes most of them again
  var ruleTexts = new WeakMap();
  function textsOf(mine) {
    var t = ruleTexts.get(mine);
    if (!t) ruleTexts.set(mine, t = {});
    return t;
  }
  // The same text with the same priority was written before, and the block still holds what
  // came of it: writing it once more would change nothing (in a block of thousands each write
  // goes through the whole block three times).
  function standing(now, text, undo, wrote, value, prio) {
    return !!now && !!text && !!undo && text[0] === value && text[1] === prio &&
      now[0] === wrote && now[1] === prio && undo[2] === wrote;
  }
  function inRule(r, base) {
    if (off) return;
    var mine = ruleWrote.get(r);
    if (!mine) { mine = {}; ruleWrote.set(r, mine); }
    var again = function () { if (calm(r)) quiet(function () { inRule(r, base); }); };
    var l = items(r.style, base, again, false, mine, function () { return r.selectorText || ''; });
    if (!l.length) return;
    var many = l.length >= BULK ? together(r, l, mine) : null;
    if (many) r = many.rule;               // the page's rule, now with its colour variables
    var st = r.style, texts = textsOf(mine), customs = many ? null : l.customs, undone = customs && undoMap.get(st);
    for (var i = 0; i < l.length; i++) {
      if (many && many.done.has(i)) continue;
      var n = l[i][0], prio = l[i][2] || '';
      if (undone && standing(customs.get(n), texts[n], undone.props.get(n), mine[n], l[i][1], prio)) continue;
      if (customs) customs.delete(n);                  // read before this write
      try { mine[n] = writeProp(r, st, n, l[i][1], l[i][2]); texts[n] = [l[i][1], prio]; } catch (e) {}
    }
    if ((l.icon || l.mark) && mine['background-color'] !== undefined && iconChecks.length < 500 &&
        (r.selectorText || ':').indexOf(':') < 0) iconChecks.push([r, mine, 0]);
    if (l.icon && iconSelectors.size < 100 && (r.selectorText || ':').indexOf(':') < 0) iconSelectors.add(r.selectorText);
    layered(r, mine);
    stats.rules++;
  }
  // --- an icon drawn in two layers of an icon font -----------------------------------
  // a shape (::before: a hexagon, a shield, in its colour) under a sign (::after: a
  // number, a tick, white or dark): both were made light as text is, and the sign could
  // no longer be told from its shape (a dark tick on a yellow badge turned light on
  // yellow). The two layers of one element keep their own colours, as a picture does.
  var layers = new Map();
  function glyph(st) {
    var c = st.getPropertyValue('content'), m = /^["'](.)["']$/.exec(c || '');
    if (!m) return false;
    var k = m[1].charCodeAt(0);
    return k >= 0xe000 && k <= 0xf8ff;                 // the private use area of icon fonts
  }
  function layered(r, mine) {
    var sel = r.selectorText || '', m = /^(.*?)::?(before|after)$/.exec(sel);
    if (!m || m[1].indexOf(',') >= 0 || !r.style.getPropertyValue('color') || !glyph(r.style)) return;
    var rec = layers.get(m[1]);
    if (!rec) {
      if (layers.size >= 2000) return;
      layers.set(m[1], rec = {});
    }
    rec[m[2]] = [r, mine];
    if (!rec.before || !rec.after || rec.done) return;
    rec.done = true;
    [rec.before, rec.after].forEach(function (x) {
      var st = x[0].style, u = undoMap.get(st), p = u && u.props.get('color');
      if (!p || !p[0] || st.getPropertyValue('color') !== p[2]) return;
      try { x[1].color = writeProp(x[0], st, 'color', p[0], p[1]); } catch (e) {}
    });
    stats.layered = (stats.layered || 0) + 1;
  }
  // a rule taken for an icon's whose element holds words after all (an avatar's
  // initials drawn on a shape cut by a mask): its background is mapped as a
  // background again. The page's first element of the rule is looked at a few
  // times while the page arrives, never again after.
  var iconChecks = [];
  function checkIcons() {
    var left = [];
    for (var i = 0; i < iconChecks.length; i++) {
      var c = iconChecks[i], el = null;
      try { el = _qs.call(document, c[0].selectorText); } catch (e) {}
      if (!el) { if (++c[2] < 4) left.push(c); continue; }
      if (!el.firstElementChild && !(el.textContent || '').trim()) continue;
      var st = c[0].style, rec = undoMap.get(st), p = rec && rec.props.get('background-color');
      if (!p || st.getPropertyValue('background-color') !== p[2]) continue;
      var m = p[0] && (p[0].indexOf('var(') >= 0 ? useVars(p[0], 'bg') : mapValue(p[0], 'bg'));
      if (m) try { c[1]['background-color'] = writeProp(c[0], st, 'background-color', m, p[1]); } catch (e) {}
    }
    iconChecks = left;
    iconColours(null);
    plates(null);
    edges(null);
  }
  // --- a dark button on the light page ------------------------------------------------------
  // A button drawn dark on the light page (a black sign-in button, a design system's navy
  // one, a dark link made a button) stood out by its fill; on the page made dark it was as
  // dark as the page (1.1:1): only its words were left. Such a button is given a faint light
  // edge (an outline inside it, never while it is focused: the page's own ring then), its
  // colours left to the page (its hover and its pressed state stay the page's).
  var BUTTONS = 'button,[role="button"],input[type="submit"],input[type="button"],input[type="reset"],' +
    'a[class*="btn"],a[class*="button"],a[class*="Button"]';
  var edgesDone = new WeakSet();
  function edges(added) {
    var list = [], n = 0;
    var add = function (r) {
      if (r.matches && r.matches(BUTTONS)) list.push(r);
      if (r.querySelectorAll) list.push.apply(list, r.querySelectorAll(BUTTONS));
    };
    if (added) added.forEach(add); else add(document);
    for (var i = 0; i < list.length && n < 300; i++) {
      var el = list[i];
      if (edgesDone.has(el) || !el.isConnected) continue;
      edgesDone.add(el);
      n++;
      var c = parse(getComputedStyle(el).backgroundColor);
      if (!c || c[3] < 0.9 || lum(c) > 0.08) continue;
      var g = groundOf(el.parentElement), cw = before(c, 'bg'), gw = before(g, 'bg');
      // (the engine's own page colour: a page with no background of its own, the browser's white)
      if (gw === g && colourKey(g) === colourKey(parse(BGHEX))) gw = [255, 255, 255, 1];
      if (contrast(c, g, lum(g)) >= 1.3 || gw === g || lum(gw) < 0.5) continue;  // the page was light
      if (contrast(cw, gw, lum(gw)) < 2) continue;                              // and the button stood out
      el.classList.add('ike-de-edge');
      stats.edges = (stats.edges || 0) + 1;
    }
  }
  // --- a mark drawn on a shape of the same drawing --------------------------------------
  // A badge drawn as one SVG (a level's number on a gold hexagon, a glyph on a disc, a tick
  // on a circle): the shape and the mark are both mapped as foregrounds, the shape kept
  // bright and the white number softened (unreadable), or a light disc kept light under a
  // dark glyph made light. A mark that lies on an opaque shape drawn before it in the same
  // small drawing and reads worse against it than the page drew it gets the page's own
  // colours back, the shape too: the badge is shown as the page drew it, as a picture is.
  // What a colour was before it was mapped is known from the mappings themselves.
  var unmapped = { fg: new Map(), bg: new Map() };
  function colourKey(c) {
    return Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ',' + Math.round(c[3] * 100);
  }
  // (many greys are mapped to the same light grey: a colour two colours were mapped to tells
  // nothing, and is not used)
  function remember(c, kind, out) {
    var m = unmapped[kind], p = m && parse(out);
    if (!p) return;
    if (m.size > 4000) m.clear();
    var k = colourKey(p), had = m.get(k);
    m.set(k, had && colourKey(had) !== colourKey(c) ? AMBIGUOUS : c);
  }
  var AMBIGUOUS = [];
  function before(c, kind) {
    var b = c && unmapped[kind].get(colourKey(c));
    return b && b !== AMBIGUOUS ? b : c;
  }
  // the colour a part was drawn in before it was mapped: its own attribute or inline style
  // when that is what it shows, else what the mappings tell
  function wasOf(el, n, now) {
    var u = undoMap.get(el.style), p = u && u.props.get(n), a = el.getAttribute(n);
    if (p && p[0] && parse(p[0])) return parse(p[0]);
    if (a && !el.style.getPropertyValue(n)) {
      var c = parse(a), m = c && parse(mapValue(a, 'fg'));
      if (c && m && colourKey(m) === colourKey(now)) return c;
    }
    return before(now, 'fg');
  }
  var PAINTED = 'path,circle,ellipse,rect,polygon,polyline,text,use';
  var platesDone = new WeakMap();
  function rgba(c) { return 'rgba(' + Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ',' + c[3] + ')'; }
  function paintOf(el, svg) {
    var st = getComputedStyle(el), f = st.fill, op = parseFloat(st.fillOpacity) * parseFloat(st.opacity);
    if (!f || f === 'none' || !(op >= 0.6)) return null;
    var m = /^url\("?#([^")]+)"?\)/.exec(f);
    if (!m) { var c = parse(f); return c && c[3] >= 0.6 ? { now: c, was: wasOf(el, 'fill', c), el: el, n: 'fill' } : null; }
    var home = svg.getRootNode(), g = home.getElementById ? home.getElementById(m[1]) : null;
    if (!g || !/gradient$/i.test(g.localName)) return null;
    var now = [0, 0, 0, 1], was = [0, 0, 0, 1], n = 0;
    g.querySelectorAll('stop').forEach(function (s) {
      var c = parse(getComputedStyle(s).stopColor);
      if (!c) return;
      var w = before(c, 'bg');
      for (var i = 0; i < 3; i++) { now[i] += c[i]; was[i] += w[i]; }
      n++;
    });
    if (!n) return null;
    for (var i = 0; i < 3; i++) { now[i] /= n; was[i] /= n; }
    return { now: now, was: was, el: el, gradient: true };
  }
  var platesGiven = new WeakSet();
  function giveBack(p) {
    if (p.gradient || colourKey(p.now) === colourKey(p.was)) return;
    platesGiven.add(p.el);
    var dn = wrote.get(p.el) || {};
    wrote.set(p.el, dn);
    dn[p.n] = writeProp(p.el, p.el.style, p.n, rgba(p.was), 'important');
  }
  // a badge drawn once in a symbol and shown by <use href="#badge">: its parts are not
  // drawn where they are written, so not measured; its first shape is taken for the shape
  // the others are drawn on
  var symbolsDone = new WeakSet();
  function symbolPlate(use, svg) {
    var href = use.getAttribute('href') || use.getAttribute('xlink:href') || '';
    if (href[0] !== '#') return 1;
    var home = svg.getRootNode(), sym = home.getElementById ? home.getElementById(href.slice(1)) : null;
    if (!sym || symbolsDone.has(sym)) return 1;
    symbolsDone.add(sym);
    var parts = sym.querySelectorAll(PAINTED), on = null;
    if (parts.length < 2 || parts.length > 12) return 1;
    for (var j = 0; j < parts.length; j++) {
      var p = paintOf(parts[j], svg);
      if (!p) continue;
      if (!on) { if (parts[j].localName !== 'text') on = p; continue; }
      if (p.gradient) continue;
      var cNow = contrast(p.now, on.now, lum(on.now)), cWas = contrast(p.was, on.was, lum(on.was));
      if (cNow < 4.5 && cNow < cWas * 0.85) { giveBack(p); giveBack(on); stats.plates = (stats.plates || 0) + 1; }
    }
    return parts.length;
  }
  function plates(added) {
    var svgs = [], budget = 800;
    var add = function (r) {
      if (r.localName === 'svg') svgs.push(r);
      else if (r.querySelectorAll) svgs.push.apply(svgs, r.querySelectorAll('svg'));
    };
    if (added) added.forEach(add);
    else { add(document); roots.forEach(function (r) { if (r.host && r.host.isConnected) add(r); }); }
    for (var i = 0; i < svgs.length && budget > 0; i++) {
      var svg = svgs[i];
      if (!svg.isConnected || svg.ownerSVGElement) continue;
      var parts = svg.querySelectorAll(PAINTED);
      if (parts.length === 1 && parts[0].localName === 'use') { budget -= symbolPlate(parts[0], svg); continue; }
      if (parts.length < 2 || parts.length > 40 || platesDone.get(svg) === parts.length) continue;
      var box = svg.getBoundingClientRect();
      if (!box.width || box.width > 320 || box.height > 320) continue;
      budget -= parts.length;
      // looked at again later while its colours are not mapped yet (the page arriving)
      var shapes = [], early = false;
      for (var j = 0; j < parts.length; j++) {
        var el = parts[j], r = el.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        var cx = r.left + r.width / 2, cy = r.top + r.height / 2, on = null;
        for (var k = shapes.length - 1; k >= 0 && !on; k--) {
          var sr = shapes[k].r;
          if (cx > sr.left && cx < sr.right && cy > sr.top && cy < sr.bottom &&
              r.width * r.height < sr.width * sr.height * 0.8) on = shapes[k].p;
        }
        var mine = paintOf(el, svg);
        if (on) {
          var mark = mine;
          if (!mark && el.localName !== 'text') {        // a line drawn as a stroke (a tick)
            var sc = parse(getComputedStyle(el).stroke);
            if (sc && sc[3] >= 0.6) mark = { now: sc, was: wasOf(el, 'stroke', sc), el: el, n: 'stroke' };
          }
          if (mark && !mark.gradient && colourKey(mark.now) === colourKey(mark.was) &&
              (on.gradient || colourKey(on.now) === colourKey(on.was))) early = true;
          else if (mark && !mark.gradient) {
            var cNow = contrast(mark.now, on.now, lum(on.now)), cWas = contrast(mark.was, on.was, lum(on.was));
            if (cNow < 4.5 && cNow < cWas * 0.85) {
              giveBack(mark);
              giveBack(on);
              stats.plates = (stats.plates || 0) + 1;
            }
          }
        }
        if (mine && el.localName !== 'text' && el.localName !== 'use') shapes.push({ r: r, p: mine });
      }
      if (!early) platesDone.set(svg, parts.length);
    }
  }
  // An icon whose colour another rule gives (an encyclopedia: .vector-icon is the
  // icon, .cdx-button .cdx-button__icon its colour, a button's own) stayed dark on the
  // dark button (1.4:1): the elements of the icons' rules are looked at, once each, and
  // one that cannot be told from what is behind it while the text around reads is
  // drawn in that text's colour (as most icon sets draw theirs: currentColor)
  var iconSelectors = new Set(), iconsSeen = new WeakSet();
  // Colours animated by a page's script (element.animate: Web Animations) are in no
  // style sheet: a box animated white stayed white under its text made light (1.5:1).
  // Their keyframes are mapped as the sheets' are, once per animation, on the page's
  // few checks (CSS animations and transitions come from the sheets, mapped there)
  var animsDone = new WeakSet();
  var ANIM_KIND = { backgroundColor: 'bg', color: 'fg', borderColor: 'border', borderTopColor: 'border',
    borderRightColor: 'border', borderBottomColor: 'border', borderLeftColor: 'border', outlineColor: 'border',
    fill: 'fg', stroke: 'fg', textDecorationColor: 'fg', caretColor: 'fg' };
  function animations() {
    if (typeof document.getAnimations !== 'function') return;
    var list = document.getAnimations();
    for (var i = 0; i < list.length && i < 500; i++) {
      var a = list[i];
      if (animsDone.has(a)) continue;
      animsDone.add(a);
      if ((window.CSSAnimation && a instanceof CSSAnimation) || (window.CSSTransition && a instanceof CSSTransition)) continue;
      var fx = a.effect;
      if (!fx || typeof fx.getKeyframes !== 'function' || typeof fx.setKeyframes !== 'function') continue;
      try {
        var kfs = fx.getKeyframes(), changed = false;
        kfs.forEach(function (kf) {
          for (var p in kf) {
            var kind = ANIM_KIND[p], v = kf[p];
            if (typeof v !== 'string') continue;
            var m = kind ? (v.indexOf('var(') >= 0 ? useVars(v, kind) : mapValue(v, kind)) :
              (p === 'boxShadow' || p === 'backgroundImage') && v.indexOf('url(') < 0 ? mapColors(v, 'bg') : null;
            if (m && m !== v) { kf[p] = m; changed = true; }
          }
        });
        if (changed) { fx.setKeyframes(kfs); stats.animations = (stats.animations || 0) + 1; }
      } catch (e) {}
    }
  }
  function groundOf(el) {
    for (var x = el; x && x.nodeType === 1; x = x.parentElement) {
      var c = parse(getComputedStyle(x).backgroundColor);
      if (c && c[3] >= 0.5) return c;
    }
    return parse(BGHEX);
  }
  // roots: the elements a page has just added (only they and what they hold are looked
  // at); none: the whole page, on its few checks
  function iconColours(roots) {
    var looked = 0;
    iconSelectors.forEach(function (sel) {
      var els = [];
      try {
        if (!roots) els = dqa(sel);
        else {
          for (var r = 0; r < roots.length && els.length < 200; r++) {
            var root = roots[r];
            if (!root.isConnected) continue;
            if (root.matches(sel)) els.push(root);
            if (root.firstElementChild) Array.prototype.push.apply(els, root.querySelectorAll(sel));
          }
        }
      } catch (e) { return; }
      for (var i = 0; i < els.length && i < 200 && looked < 1000; i++) {
        var el = els[i];
        if (iconsSeen.has(el)) continue;
        looked++;
        var box = el.getBoundingClientRect();
        if (el.firstElementChild || (el.textContent || '').trim() || box.width > 64 || box.height > 64) {
          iconsSeen.add(el);
          continue;
        }
        var cs = getComputedStyle(el), bg = parse(cs.backgroundColor), fc = parse(cs.color);
        // judged once its mask and colours are there and the text around reads (a sheet of
        // the page may still be on its way, or not made dark yet): looked at again until then
        if (!bg || bg[3] < 0.5 || !fc || fc[3] < 0.5 || cs.maskImage.indexOf('url(') < 0) continue;
        var g = groundOf(el.parentElement), lg = lum(g);
        if (contrast(bg, g, lg) >= 2) { iconsSeen.add(el); continue; }
        if (contrast(fc, g, lg) < 3) continue;
        iconsSeen.add(el);
        try { writeProp(el, el.style, 'background-color', 'currentcolor', 'important'); } catch (e) {}
        stats.iconColours = (stats.iconColours || 0) + 1;
      }
    });
  }
  // a registered custom property (@property) gives its initial value where
  // nothing sets it: a page's light default would stay light (a band of a
  // shop's home page drawn with background: var(--background-color), the
  // colour only in @property's initial-value). Its mapped value is set with no
  // specificity at the root (inherited) or on every element (not inherited), so
  // any value the page sets itself, mapped where it is, still wins.
  var registeredDone = new WeakMap();
  function isPropertyRule(r) { return typeof r.inherits === 'boolean' && 'initialValue' in r && typeof r.name === 'string'; }
  function registered(r) {
    var sheet = baseSheet || (baseEl && baseEl.sheet);
    if (!sheet || !r.initialValue || r.name.indexOf('--') !== 0) return;
    var done = registeredDone.get(sheet);
    if (!done) registeredDone.set(sheet, done = new Set());
    if (done.has(r.name)) return;
    done.add(r.name);
    var d = defineVar(r.name, r.initialValue);
    if (d) try { sheet.insertRule((r.inherits ? ':where(:root)' : ':where(*)') + '{' + d + '}', sheet.cssRules.length); } catch (e) {}
  }
  function inPlace(list, base, from) {
    for (var i = from || 0; i < list.length; i++) {
      var r = list[i];
      if (r.style) {                                  // style, keyframe and nested declaration rules
        if (!ruleWrote.has(r)) inRule(r, base);
        if (r.cssRules && r.cssRules.length) inPlace(r.cssRules, base, 0);
      } else if (r.cssRules) {
        inPlace(r.cssRules, base, 0);
      } else if (r.styleSheet) {                     // @import
        try { inPlace(r.styleSheet.cssRules, r.styleSheet.href || base, 0); } catch (e) {}
      } else if (isPropertyRule(r)) {
        registered(r);
      }
    }
  }
  function rules(list, out, base, again) {
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      if (r.style && r.selectorText !== undefined) {
        var d = decl(r.style, base, again, r.selectorText);
        var sub = [];
        if (r.cssRules && r.cssRules.length) rules(r.cssRules, sub, base, again);
        if (d || sub.length) out.push(r.selectorText + '{' + d + sub.join('') + '}');
      } else if (r.cssRules) {
        var inner = [];
        rules(r.cssRules, inner, base, again);
        if (!inner.length) continue;
        var cn = r.constructor.name;
        if (r.media) out.push('@media ' + r.media.mediaText + '{' + inner.join('\n') + '}');
        else if (cn === 'CSSSupportsRule') out.push('@supports ' + r.conditionText + '{' + inner.join('\n') + '}');
        else if (cn === 'CSSContainerRule') out.push('@container ' + r.conditionText + '{' + inner.join('\n') + '}');
        else if (cn === 'CSSLayerBlockRule') out.push('@layer ' + r.name + '{' + inner.join('\n') + '}');
        else if (cn === 'CSSScopeRule') out.push('@scope (' + r.start + ')' + (r.end ? ' to (' + r.end + ')' : '') + '{' + inner.join('\n') + '}');
        else out.push(inner.join('\n'));
      } else if (r.styleSheet) {                     // @import
        try { rules(r.styleSheet.cssRules, out, r.styleSheet.href || base, again); } catch (e) {}
      } else if (isPropertyRule(r)) {
        registered(r);
      }
    }
  }

  // --- style sheets: one override sheet right after each source ----------------
  // Owner nodes are scanned for changes. Constructed sheets are looked up only
  // while adopted, so their records must not keep replaced sheets alive.
  var recs = new Map(), adoptedRecords = new WeakMap(), generatedStyles = new WeakSet();
  var stats = { sheets: 0, fetched: 0, rules: 0, ms: 0, batches: 0, looks: 0, looksMs: 0, pictures: 0,
    pictureCacheEntries: 0, pictureCacheChars: 0, sniffs: 0, moving: 0, seen: 0, seenMs: 0,
    shadowRoots: 0 };
  function own(el) { return generatedStyles.has(el); }
  // The first value of every property written into the page's own rules and
  // inline styles, so that it can be given back (a page that asks later not to be
  // darkened, a site that switches to its own dark theme): declaration ->
  // {owner, props: name -> [original value, its priority, value written last]}.
  // Declarations whose owner left the page are dropped when the map has grown.
  var undoMap = new Map(), pruneAt = 4000;
  function writeProp(owner, st, n, v, prio) {
    var rec = undoMap.get(st);
    if (!rec) {
      rec = { owner: owner, props: new Map() };
      undoMap.set(st, rec);
      if (undoMap.size > pruneAt) pruneUndo();
    }
    var p = rec.props.get(n), cur;
    if (!p) {
      cur = st.getPropertyValue(n);
      rec.props.set(n, p = [cur, cur ? prio || '' : '', null]);   // written with the original's priority
    } else if ((cur = st.getPropertyValue(n)) !== p[2]) {
      p[0] = cur;                               // the page wrote it since: that is the original now
      p[1] = cur ? prio || '' : '';
    }
    st.setProperty(n, v, prio || '');
    return (p[2] = st.getPropertyValue(n));
  }
  // A rule that defines many colour variables (a site's whole palette, repeated in
  // dozens of its components' rules: the speed study of 1.1.37, The Guardian, about 560
  // colours in each of 60 rules) had each written with its own setProperty, three
  // times over (background, text, border): the engine looks a custom property up
  // through the whole declaration block, which grows with each write, so the cost grew
  // with the square (114,644 writes, 10 s before the page could paint; adding them with
  // one cssText is no better, the engine adds them one by one). Such a rule is now made
  // again once, at its place in its sheet, from its own text with the variables
  // appended (the last declaration of a name wins, as in the page's own text; the
  // parser builds it in one pass: 1.3 ms instead of 40 for 1,700 declarations). Only
  // large blocks (BULK_DECLS), only a plain rule with no rules nested in it; the
  // undo records are the same as the single writes'.
  var BULK = 8, BULK_DECLS = 300;
  function together(r, l, mine) {
    var st = r.style, parent = r.parentRule || r.parentStyleSheet;
    if (!parent || !parent.insertRule || (r.cssRules && r.cssRules.length) || r.constructor.name !== 'CSSStyleRule' ||
        undoMap.has(st)) return null;
    var idx = [], add = '';
    for (var i = 0; i < l.length; i++) {
      var n = l[i][0];
      if (n.charCodeAt(0) !== 45 || n.charCodeAt(1) !== 45) continue;
      // the page's own variable (its value read just now) or one of ours, never there before
      if (n.indexOf('--ike-') !== 0 && l.was[n] === undefined) continue;
      if (/[;{}!]/.test(l[i][1])) continue;
      idx.push(i);
      add += n + ':' + l[i][1] + (l[i][2] ? ' !important' : '') + ';';
    }
    if (idx.length < BULK || st.length + idx.length < BULK_DECLS) return null;
    var list = parent.cssRules, at = -1, fresh;
    for (var k = 0; k < list.length; k++) if (list[k] === r) { at = k; break; }
    if (at < 0) return null;
    try {
      var text = st.cssText;
      parent.insertRule(r.selectorText + '{' + text + (text && !/;\s*$/.test(text) ? ';' : '') + add + '}', at);
      fresh = list[at];
      if (!fresh || fresh.selectorText !== r.selectorText) throw new Error('bulk');
      parent.deleteRule(at + 1);
    } catch (e) {
      if (fresh && list[at] === fresh && list[at + 1] === r) try { parent.deleteRule(at); } catch (e2) {}
      return null;
    }
    ruleWrote.set(fresh, mine);
    var rec = { owner: fresh, props: new Map() }, done = new Set(), texts = textsOf(mine);
    undoMap.set(fresh.style, rec);
    if (undoMap.size > pruneAt) pruneUndo();
    for (var j = 0; j < idx.length; j++) {
      var w = l[idx[j]], name = w[0], was = l.was[name] || '', now = w[1].trim();
      rec.props.set(name, [was, was ? w[2] || '' : '', now]);
      mine[name] = now;
      texts[name] = [w[1], w[2] || ''];
      done.add(idx[j]);
    }
    stats.bulk = (stats.bulk || 0) + 1;
    return { rule: fresh, done: done };
  }
  function gone(owner) {
    if (owner.nodeType === 1) return !owner.isConnected;
    var sheet = owner.parentStyleSheet;
    while (sheet && sheet.ownerRule) sheet = sheet.ownerRule.parentStyleSheet;
    return !sheet || (sheet.ownerNode ? !sheet.ownerNode.isConnected : false);
  }
  function pruneUndo() {
    undoMap.forEach(function (rec, st) { if (gone(rec.owner)) undoMap.delete(st); });
    pruneAt = Math.max(4000, undoMap.size * 2);
  }
  function undo() {
    undoMap.forEach(function (rec, st) {
      rec.props.forEach(function (p, n) {
        try {
          if (st.getPropertyValue(n) !== p[2]) return;         // the page has changed it since
          if (p[0]) st.setProperty(n, p[0], p[1]);
          else st.removeProperty(n);
        } catch (e) {}
      });
    });
    undoMap = new Map();
    iconChecks = [];
    iconsSeen = new WeakSet();
    // what was done is forgotten: a later start maps everything again
    ruleWrote = new WeakMap(); applied = new WeakMap(); wrote = new WeakMap();
    presentationSheets = new WeakMap(); editRules = {};
    recs.forEach(function (rec) { rec.n = -1; rec.last = null; });
    [document].concat(Array.from(roots)).forEach(function (root) {
      try {
        root.querySelectorAll('style.ike-de').forEach(function (el) { if (own(el)) el.remove(); });
        if (adoptedOf(root).some(function (x) { return x.__ikeDE; })) {
          setAdopted(root, adoptedOf(root).filter(function (x) { return !x.__ikeDE; }));
        }
      } catch (e) {}
    });
    dqa('.ike-de-lift').forEach(function (el) { el.classList.remove('ike-de-lift'); });
    dqa('.ike-de-shot').forEach(function (el) { el.classList.remove('ike-de-shot'); });
    dqa('.ike-de-halo').forEach(function (el) { el.classList.remove('ike-de-halo'); });
    dqa('.ike-de-edge').forEach(function (el) { el.classList.remove('ike-de-edge'); });
    dqa('.ike-de-noinv').forEach(function (el) { el.classList.remove('ike-de-noinv'); });
    invChecked = new WeakSet();
    haloDone = new WeakSet();
  }
  // --- text laid over a photo --------------------------------------------------
  // Photos are kept as they are, the text of the page is made light: a caption a
  // designer drew dark over a light photo (a shop's banner, a card) became light
  // on light. Text drawn over a large picture of the page gets a dark halo.
  var haloDone = new WeakSet(), haloTimer = 0;
  function halosLater() {
    if (haloTimer || off) return;
    haloTimer = setTimeout(function () { haloTimer = 0; if (ready.done) quiet(halos); }, 300);
  }
  // the window's points are looked at once the page is still: 400 ms after the
  // last scroll, press or picture (not while it scrolls: 25 hit tests each time)
  var seenTimer = 0;
  function seenLater() {
    if (off) return;
    clearTimeout(seenTimer);
    seenTimer = setTimeout(function () {
      seenTimer = 0;
      if (ready.done) quiet(function () { var marks = []; animations(); seenNow(marks); halo(marks); });
    }, 400);
  }
  function halo(marks) { for (var m = 0; m < marks.length; m++) marks[m].classList.add('ike-de-halo'); }
  // only the pictures near the window (the rest when the page is scrolled to
  // them), everything read first and the marks written once at the end, so
  // that the page is laid out once
  function halos(all) {
    if (off || !ready.done) return;
    var imgs = dqa('img'), far = innerHeight, marks = [];
    for (var i = 0; i < imgs.length; i++) {
      var img = imgs[i];
      if (haloDone.has(img) || !img.complete || !img.naturalWidth || img.naturalWidth < 100) continue;
      var r = img.getBoundingClientRect();
      if (r.bottom < -far || r.top > innerHeight + far) continue;
      haloDone.add(img);
      if (r.width < 120 || r.height < 80) continue;
      var box = img.parentElement;
      for (var up = 0; box && up < 4; up++, box = box.parentElement) {
        var br = box.getBoundingClientRect();
        if (br.width * br.height > r.width * r.height * 2.5) break;
        textsOver(box, img, r, marks);
      }
    }
    if (all === true) seenNow(marks);
    halo(marks);
  }
  addEventListener('scroll', function () { halosLater(); seenLater(); }, { passive: true, capture: true });
  // what the page shows when it is used (a panel opened by a click or a touch)
  var tapped = null;
  addEventListener('pointerdown', function (e) { tapped = e.target; seenLater(); }, { passive: true, capture: true });
  // --- what the window shows, looked at in a few points ------------------------------
  // The elements at 25 points of the window and their ancestors, when the page has
  // settled, is scrolled or used (no scan of the whole page, no timer of its own): a
  // photo kept as an element's background picture (its captions get the halo, as on
  // an <img>), a shadow root attached since (on any element: no change of the
  // document tells of it), a chart drawn dark on a transparent canvas. Each element
  // is judged once.
  var looked = new WeakSet(), canvasTries = new WeakMap(), chartProbe = null;
  function seenNow(marks) {
    var t0 = performance.now();
    try { seenAt(marks); } finally { stats.seen++; stats.seenMs += performance.now() - t0; }
  }
  function seenAt(marks) {
    var w = innerWidth, h = innerHeight, body = dBody(), root = dRoot(), at = new Set();
    hosts.forEach(function (x) { if (!x.isConnected) hosts.delete(x); else if (x.shadowRoot) shadow(x); });
    // what the reader last pressed on (a widget that drew itself in a shadow root since)
    for (var t = tapped, up0 = 0; t && t.nodeType === 1 && up0 < 6; up0++, t = t.parentElement) {
      if (t.shadowRoot && !roots.has(t.shadowRoot)) shadow(t);
    }
    tapped = null;
    for (var iy = 0; iy < 5; iy++) {
      for (var ix = 0; ix < 5; ix++) {
        var el = _efp.call(document, (ix + 0.5) * w / 5, (iy + 0.5) * h / 5);
        for (var up = 0; el && up < 6 && el !== body && el !== root && !at.has(el); up++, el = el.parentElement) {
          at.add(el);
          if (el.shadowRoot && !roots.has(el.shadowRoot)) shadow(el);
          if (looked.has(el)) continue;
          if (el.localName === 'canvas') { if (chart(el)) looked.add(el); continue; }
          var bi = getComputedStyle(el).backgroundImage, state = bi.indexOf('url(') < 0 ? 'none' : keptPicture(bi);
          if (state === 'wait') continue;
          looked.add(el);
          if (state !== 'keep') continue;
          var r = el.getBoundingClientRect();
          if (r.width >= 120 && r.height >= 40) textsOver(el, null, r, marks);
        }
      }
    }
  }
  // 'keep': one of the value's pictures is shown as it is (a photo, a picture of
  // another site, a moving one); 'wait': not judged yet
  function keptPicture(bi) {
    var state = 'other';
    bi.replace(URL_RE, function (m, dq, sq, bare) {
      var u = (dq !== undefined ? dq : sq !== undefined ? sq : bare).replace(/\\(.)/g, '$1'), p = pics.get(u);
      if (kept.has(u) || (p && p.state === 'keep')) state = 'keep';
      else if (p && p.state === 'wait' && state !== 'keep') state = 'wait';
      return m;
    });
    return state;
  }
  // a chart drawn dark on a transparent canvas (its labels and axes in dark grey, on
  // the page's white): made light as a dark logo is. The canvas's own pixels (not
  // averaged: thin text and lines would fade into the transparency): mostly
  // transparent, some dark grey ink, hardly anything light. True once judged; a
  // canvas with nothing drawn yet is looked at again, three times at most (a 3D
  // canvas can read empty)
  function chart(cv) {
    var r = cv.getBoundingClientRect(), tries = (canvasTries.get(cv) || 0) + 1;
    if (r.width < 120 || r.height < 60 || tries > 3) return true;
    canvasTries.set(cv, tries);
    var d;
    try {
      if (!chartProbe) {
        chartProbe = new OffscreenCanvas(64, 64).getContext('2d', { willReadFrequently: true });
        chartProbe.imageSmoothingEnabled = false;
      }
      chartProbe.clearRect(0, 0, 64, 64);
      chartProbe.drawImage(cv, 0, 0, 64, 64);
      d = chartProbe.getImageData(0, 0, 64, 64).data;
    } catch (e) {
      chartProbe = null;                   // a canvas holding another site's picture cannot be read
      return true;
    }
    var clear = 0, n = 0, ink = 0, bright = 0, white = 0, colours = new Set(), rest = 0;
    for (var i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 30) { clear++; continue; }
      n++;
      var y = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      var chroma = Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]);
      if (y > 0.7) bright++;
      else if (y < 0.35 && chroma < 40) ink++;
      if (y > 0.86 && chroma < 24) white++;
      else { rest++; colours.add((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]); }
    }
    if (!n) return false;
    if (clear >= 0.5 * 4096 && ink >= 0.03 * n && bright <= 0.1 * n) cv.classList.add('ike-de-lift');
    // a chart drawn on white (an opaque canvas, nearly all white, its marks in a few colours;
    // not a photo, a map or a game filling the window): made dark as a light screenshot is
    else if (clear < 0.05 * 4096 && white >= 0.6 * n && (!rest || colours.size <= 0.5 * rest) &&
             r.width * r.height < 0.6 * innerWidth * innerHeight) cv.classList.add('ike-de-shot');
    return true;
  }
  function textsOver(box, img, r, marks) {
    var els = box.querySelectorAll('*'), k = 0;
    for (var j = -1; j < els.length && k < 60; j++) {
      var e = j < 0 ? box : els[j];
      if (e === img || (img && e.contains(img)) || e.classList.contains('ike-de-halo')) continue;
      var words = false;
      for (var c = e.firstChild; c; c = c.nextSibling) if (c.nodeType === 3 && c.data.trim()) { words = true; break; }
      if (!words) continue;
      k++;
      var tr = e.getBoundingClientRect();
      var ox = Math.min(tr.right, r.right) - Math.max(tr.left, r.left), oy = Math.min(tr.bottom, r.bottom) - Math.max(tr.top, r.top);
      if (!tr.width || ox <= 0 || oy <= 0 || ox * oy < 0.5 * tr.width * tr.height) continue;
      var tc = parse(getComputedStyle(e).color);
      if (tc && lum(tc) >= 0.3 && marks.indexOf(e) < 0) marks.push(e);
    }
  }
  function makeStyle() {
    var style = _create.call(document, 'style');
    style.className = 'ike-de';
    generatedStyles.add(style);
    return style;
  }
  // a safety net: a sheet or a rule written again because a picture came back is
  // written again at most 40 times in 10 s (a page that keeps asking for the same
  // pictures cannot keep the engine busy; the next change of the page writes it)
  var calmCounts = new WeakMap();
  function calm(key) {
    var now = performance.now(), c = calmCounts.get(key);
    if (!c || now - c[0] > 10000) calmCounts.set(key, c = [now, 0]);
    return ++c[1] <= 40;
  }
  function write(rec, list, base) {
    var t0 = performance.now(), n = list.length, out = [];
    var again = function () { if (calm(rec)) { rec.n = -1; schedule(); } };
    // a sheet that only grew at its end (CSS-in-JS): only the new rules
    var target = rec.el ? rec.el.sheet : rec.sheet;
    if (target && rec.n > 0 && n > rec.n && list[rec.n - 1] === rec.last) {
      var tail = [];
      for (var i = rec.n; i < n; i++) tail.push(list[i]);
      rules(tail, out, base, again);
      for (var j = 0; j < out.length; j++) {
        try { target.insertRule(out[j], target.cssRules.length); } catch (e) {}
      }
    } else {
      rules(list, out, base, again);
      if (rec.el) rec.el.textContent = out.join('\n');
      else rec.sheet.replaceSync(out.join('\n'));
    }
    rec.n = n;
    rec.last = n ? list[n - 1] : null;
    stats.rules += out.length;
    stats.ms += performance.now() - t0;
  }
  function sheetOf(node) {
    if (own(node)) return;
    changed = true;
    var sh = node.sheet, href = node.href || '', rec = recs.get(node);
    if (!node.isConnected || !sh ||
        (sh.href && fix.ignoreSheet.some(function (p) { return matchesPattern(sh.href, p, true); }))) {
      if (rec) { detachOverride(rec); recs.delete(node); }
      return;
    }
    if (rec && (rec.sh !== sh || rec.href !== href)) {
      detachOverride(rec);
      // While a replacement link is loading Chrome can still expose the old sheet.
      if (rec.sh === sh) return;
      rec = null;
    }
    if (!rec) {
      rec = { n: -1, sh: sh, href: href };
      recs.set(node, rec);
      stats.sheets++;
    }
    var list;
    try { list = sh.cssRules; } catch (e) {
      // a sheet of another site: an override sheet made from its text
      if (!rec.el && !rec.sheet) {
        if (csp) rec.sheet = new CSSStyleSheet();
        else rec.el = makeStyle();
      }
      if (!rec.cs) { other(node, rec); return; }
      if (rec.n === -1) write(rec, rec.cs.cssRules, rec.base);
      put(node, rec);
      return;
    }
    grow(rec, list, sh.href || dBase());
  }
  // rules added at the end (CSS-in-JS): only those; any other change: every rule not done yet
  function grow(rec, list, base) {
    var n = list.length;
    if (rec.n === n && (!n || list[n - 1] === rec.last)) {
      if (rec.groups) intoGroups(rec.groups, base);
      return;
    }
    var from = rec.n > 0 && n > rec.n && list[rec.n - 1] === rec.last ? rec.n : 0;
    inPlace(list, base, from);
    rec.n = n;
    rec.last = n ? list[n - 1] : null;
    rec.groups = groupsOf(list);
  }
  // a page can put its rules into groups it made at the start (CSS-in-JS that
  // keeps one @media{} block per kind of rule and inserts into those): the
  // sheet's own length never changes, and a text colour written with the page's
  // palette was left with its background mapping (dark text on a dark page).
  // The first groups' lengths are looked at too. -> [[group, length, last], ...]
  var GROUPS = 16;
  function groupsOf(list) {
    var g = [];
    for (var i = 0; i < list.length && g.length < GROUPS; i++) {
      var r = list[i], l;
      if (!r.cssRules || r.style) continue;
      try { l = r.cssRules; } catch (e) { continue; }
      g.push([r, l.length, l.length ? l[l.length - 1] : null]);
    }
    return g.length ? g : null;
  }
  function groupsGrew(groups) {
    for (var i = 0; i < groups.length; i++) {
      var l = groups[i][0].cssRules, n = l.length;
      if (n !== groups[i][1] || (n && l[n - 1] !== groups[i][2])) return true;
    }
    return false;
  }
  function intoGroups(groups, base) {
    for (var i = 0; i < groups.length; i++) {
      var g = groups[i], l = g[0].cssRules, n = l.length;
      if (n === g[1] && (!n || l[n - 1] === g[2])) continue;
      inPlace(l, base, g[1] > 0 && n > g[1] && l[g[1] - 1] === g[2] ? g[1] : 0);
      g[1] = n;
      g[2] = n ? l[n - 1] : null;
    }
  }
  function put(node, rec) {
    var root = node.getRootNode();
    var media = rec.sh.media.mediaText;
    if (rec.el) {
      if (rec.el.media !== media) rec.el.media = media;
      if (node.nextSibling !== rec.el) node.parentNode.insertBefore(rec.el, node.nextSibling);
      if (rec.el.sheet) rec.el.sheet.disabled = rec.sh.disabled;
    } else {
      if (rec.root && rec.root !== root) detachOverride(rec);
      rec.sheet.media.mediaText = media;
      rec.sheet.disabled = rec.sh.disabled;
      adopt(root, rec.sheet);
      rec.root = root;
    }
  }
  function detachOverride(rec) {
    if (rec.el) rec.el.remove();
    if (rec.root) {
      setAdopted(rec.root, adoptedOf(rec.root).filter(function (sheet) {
        return sheet !== rec.sheet;
      }));
      rec.root = null;
    }
  }
  // a style sheet of another site: its text comes by a plain fetch without cookies, else the
  // browser's own fetch (passwords.py PageBridge.fetchCss: the same address the
  // page loaded, style sheets only, checked by the filter lists)
  var bridgeWait = null, asks = {}, seq = 0;
  function bridge() {
    if (!bridgeWait) bridgeWait = new Promise(function (ok, no) {
      var tries = 0;
      (function look() {
        var b = window.__ikeBridge;
        if (b && typeof b.fetchCss === 'function' && b.cssFetched) {
          b.cssFetched.connect(function (id, good, text) {
            var a = asks[id];
            if (!a) return;
            delete asks[id];
            if (good) a[0](text); else a[1](new Error('no'));
          });
          ok(b);
          return;
        }
        if (++tries > 60) { no(new Error('no bridge')); return; }
        setTimeout(look, 100);
      })();
    });
    return bridgeWait;
  }
  function viaBrowser(url) {
    return bridge().then(function (b) {
      return new Promise(function (ok, no) {
        var id = 'de' + (++seq);
        asks[id] = [ok, no];
        b.fetchCss(id, url);
        setTimeout(function () { if (asks[id]) { delete asks[id]; no(new Error('timeout')); } }, 15000);
      });
    });
  }
  function other(node, rec) {
    if (rec.fetching || !node.href) return;
    rec.fetching = true;
    var url = node.href;
    netFetch(url, { credentials: 'omit' }, function (r) {
      if (!r.ok) throw new Error('status');
      return r.text();
    }).catch(function () { return viaBrowser(url); }).then(function (text) {
      if (off || !node.isConnected || recs.get(node) !== rec || node.href !== url ||
          node.sheet !== rec.sh) return;
      var cs = new CSSStyleSheet();
      cs.replaceSync(text.replace(/@import[^;]+;/g, ''));
      rec.n = -1;
      rec.cs = cs;
      rec.base = url;
      stats.fetched++;
      write(rec, cs.cssRules, url);
      put(node, rec);
    }, function () {});
  }
  // sheets built in script (adoptedStyleSheets): changed in place too (one
  // sheet shared by many shadow roots is done once)
  function adopted(root) {
    var list = adoptedOf(root);
    if (!list || !list.length) return;
    for (var i = 0; i < list.length; i++) {
      var s = list[i];
      // I.K.E.'s own sheets: the engine's, and the search theme's (searchtheme.py, in its colours already)
      if (s.__ikeDE || s.__ikeKeep) continue;
      var rec = adoptedRecords.get(s);
      if (!rec) { rec = { n: -1, last: null }; adoptedRecords.set(s, rec); stats.sheets++; }
      grow(rec, s.cssRules, dBase());
    }
  }
  // rules added through insertRule leave no trace in the document: the sheets
  // already known are looked at again (one length per sheet) with every batch
  // (shadow roots' adopted sheets only on the timers: components adopt theirs
  // before they are seen, and a page can hold thousands of roots)
  function grown(all) {
    recs.forEach(function (rec, owner) {
      var sh = owner.sheet, l;
      if (!owner.isConnected || sh !== rec.sh || (owner.href || '') !== rec.href || rec.cs) {
        sheetOf(owner);
        return;
      }
      if (rec.fetching) return;
      try { l = sh.cssRules; } catch (e) { return; }
      if (l.length !== rec.n || (l.length && l[l.length - 1] !== rec.last) || (rec.groups && groupsGrew(rec.groups))) sheetOf(owner);
    });
    adopted(document);
    if (all) roots.forEach(function (r) { if (r.host.isConnected) adopted(r); });
  }
  var trackedLinks = new WeakSet();
  function trackLink(node) {
    if (trackedLinks.has(node) || !node.relList || !node.relList.contains('stylesheet')) return;
    trackedLinks.add(node);
    node.addEventListener('load', function () { quiet(sheetOf.bind(null, this)); });
  }

  // --- inline styles and colour attributes -----------------------------------
  // what was last seen of each element (its style and bgcolor attributes once
  // we had written), and the values we wrote per property: a change of the page
  // that touches no colour costs one string comparison and one test, and a value
  // we wrote is never mapped twice (a light text would drift darker each time)
  var applied = new WeakMap(), wrote = new WeakMap();
  var presentationSheets = new WeakMap();
  function svgPresentation(el) {
    if (!el.isConnected || platesGiven.has(el)) return;
    var root = el.getRootNode();
    // a filter's colour (feFlood: an icon tinted dark by its filter stayed dark): as text
    var flood = el.getAttribute('flood-color');
    if (flood) {
      var fc = flood.indexOf('var(') >= 0 ? useVars(flood, 'fg') : mapValue(flood, 'fg');
      if (fc) {
        var df = wrote.get(el) || {};
        wrote.set(el, df);
        df['flood-color'] = writeProp(el, el.style, 'flood-color', fc, '');
      }
    }
    ['fill', 'stroke'].forEach(function (p) {
      var value = el.getAttribute(p);
      if (!value) return;
      // a large filled rectangle is the background of a chart or a drawing: mapped
      // as a background (its labels as text), written on the element itself; so is
      // the tile of a pattern (a chart's hatched area: a bright white field on the dark page),
      // its lines as lines
      var tile = el.closest && el.closest('pattern');
      if ((p === 'fill' && (largeShape(el) || labelBox(el, value))) || tile) {
        var kind = p === 'fill' ? 'bg' : 'border';
        var bg = value.indexOf('var(') >= 0 ? useVars(value, kind) : mapValue(value, kind);
        // (what it shows is its attribute, or the attribute as mapped for the other parts that
        // carry the same colour: no rule of the page's own paints it otherwise)
        var c0 = parse(getComputedStyle(el)[p]), c1 = parse(value), c2 = parse(mapValue(value, 'fg') || '');
        var same = function (x) { return x && c0[0] === x[0] && c0[1] === x[1] && c0[2] === x[2]; };
        if (bg && c0 && c1 && (same(c1) || same(c2))) {
          var dn = wrote.get(el) || {};
          wrote.set(el, dn);
          dn[p] = writeProp(el, el.style, p, bg, '');
        }
        return;
      }
      var color = value.indexOf('var(') >= 0 ? useVars(value, 'fg') : mapValue(value, 'fg');
      if (!color) return;
      var record = presentationSheets.get(root);
      if (!record) {
        var sheet = root === document && (baseSheet || baseEl.sheet);
        if (!sheet) {
          var style = makeStyle();
          root.insertBefore(style, root.firstChild);
          sheet = style.sheet;
          if (!sheet) {
            style.remove();
            sheet = new CSSStyleSheet();
            adopt(root, sheet);
          }
        }
        record = { sheet: sheet, keys: new Set() };
        presentationSheets.set(root, record);
      }
      var key = p + ':' + value;
      // a page that animates its colours would add rules without end: past a few
      // hundred colours the element gets its colour itself
      if (!record.keys.has(key) && record.keys.size >= 400) {
        var dk = wrote.get(el) || {};
        wrote.set(el, dk);
        dk[p] = writeProp(el, el.style, p, color, '');
        return;
      }
      if (!record.keys.has(key)) {
        var selector = '[' + p + '="' + CSS.escape(value) + '"]';
        var rule = ':where(svg' + selector + ',svg ' + selector + '){' + p + ':' + color + '}';
        // Keep presentation attributes at zero specificity, below author rules.
        record.sheet.insertRule(rule, record.sheet.cssRules.length);
        record.keys.add(key);
      }
    });
  }
  function largeShape(el) {
    if (el.localName !== 'rect') return false;
    var w = el.getAttribute('width') || '', h = el.getAttribute('height') || '';
    if (/%$/.test(w) || /%$/.test(h)) return true;
    return parseFloat(w) >= 120 && parseFloat(h) >= 40;
  }
  // the box of a chart's label (a tooltip shown as the mouse moves, a data label with a
  // background: a path or a rect drawn just before its <text>, as chart libraries draw
  // them): its fill is the label's background. Mapped as a mark's colour, a dark tooltip
  // turned light under its text made light (unreadable), a white one stayed white.
  // Only in a large drawing (a chart): a badge's shape in a small one is plates()'.
  // (measured only for a box of colour followed by a text; a chart's size once)
  var chartSize = new WeakMap();
  function labelBox(el, value) {
    if (!/^(?:path|rect|polygon)$/.test(el.localName) || /^\s*(?:none|transparent|url\()/i.test(value)) return false;
    var t = el.nextElementSibling;
    while (t && t.localName !== 'text') t = t.nextElementSibling;
    if (!t) return false;
    var svg = el.ownerSVGElement;
    while (svg && svg.ownerSVGElement) svg = svg.ownerSVGElement;
    if (!svg) return false;
    var large = chartSize.get(svg);
    if (large === undefined) {
      var s = svg.getBoundingClientRect();
      large = s.width > 320 || s.height > 320;
      if (s.width || s.height) chartSize.set(svg, large);
    }
    if (!large) return false;
    var b = el.getBoundingClientRect(), r = t.getBoundingClientRect();
    if (!r.width || !r.height) return false;
    var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    return cx > b.left && cx < b.right && cy > b.top && cy < b.bottom && b.width * b.height > r.width * r.height;
  }
  var editRules = {};
  function editRule(n) {
    if (editRules[n]) return;
    var sheet = baseSheet || (baseEl && baseEl.sheet);
    if (!sheet) return;
    try {
      sheet.insertRule('[style*="--ike-i-' + n + ':"]{' + n + ':var(--ike-i-' + n + ')!important}', sheet.cssRules.length);
      editRules[n] = true;
    } catch (e) {}
  }
  function seen(el) { return (el.getAttribute('style') || '') + '\u0001' + (el.getAttribute('bgcolor') || ''); }
  function inline(el) {
    if (off) return;
    var now = seen(el);
    if (ignoreInline && el.matches(ignoreInline)) { applied.set(el, now); return; }
    if (el.namespaceURI === SVGNS) svgPresentation(el);
    if (applied.get(el) === now) return;
    var st = el.style, attr = el.getAttribute('style');
    var done = wrote.get(el);
    if (!done) { done = {}; wrote.set(el, done); }
    // what the user writes (a mail being composed, an editor) keeps its own colours
    // in its markup: the dark colour goes into a property of ours, which a rule of
    // ours applies; the text sent or saved is the user's
    var editable = el.isContentEditable || _design.call(document) === 'on';
    var set = function (n, v, prio) {
      if (editable) { done['--ike-i-' + n] = writeProp(el, st, '--ike-i-' + n, v, ''); editRule(n); return; }
      done[n] = writeProp(el, st, n, v, prio);
    };
    if (attr && PRE.test(attr)) {
      var again = function () { if (calm(el)) { applied.delete(el); quiet(function () { inline(el); }); } };
      var names = [], shorts = false, icon;
      for (var i = 0; i < st.length; i++) names.push(st[i]);
      for (var q = 0; q < names.length; q++) {
        var n = names[q], k = KIND[n], v = st.getPropertyValue(n);
        if (v && done[n] === v && n !== 'background-image') continue;
        if (k) {
          if (!v) { shorts = true; continue; }
          if (keepLight(n, v, st)) continue;
          if (n === 'background-color' && !KEYWORD.test(v) && (icon === undefined ? (icon = iconElement(el, st)) : icon)) k = 'fg';
          else if (n === 'background-color' && !KEYWORD.test(v) && !el.firstElementChild && !(el.textContent || '').trim() &&
                   markBox(st)) k = 'fg';
          var m = v.indexOf('var(') >= 0 ? useVars(v, k) : mapValue(v, k);
          if (m && m !== v) set(n, m, st.getPropertyPriority(n));
        } else if (n === 'background-image') {
          if (!v) { shorts = true; continue; }
          var nb = background(st, v, done, dBase(), again, skipElementImage(el),
            v.indexOf('gradient(') >= 0 && (icon === undefined ? (icon = iconElement(el, st)) : icon) ? 'fg' : null);
          if (nb) set(n, nb);
        } else if ((n === 'box-shadow' || n === 'text-shadow') && v && v !== 'none' && v.indexOf('var(') < 0) {
          set(n, n === 'text-shadow' ? mapColors(v, zeroShadow(v) ? 'fg' : 'bg') : shadows(v));
        } else if (TECHNIQUES[n]) {
          var tv = technique(n, v, dBase(), again);
          if (tv) set(n, tv);
        } else if (n.charCodeAt(0) === 45 && n.charCodeAt(1) === 45 && n.indexOf('--ike-') !== 0 &&
                   v.indexOf('url(') >= 0) {
          var pic = mapImage(v.trim(), dBase(), again, skipElementImage(el));
          if (pic.value) set(n, pic.value, st.getPropertyPriority(n));
        } else if (n.charCodeAt(0) === 45 && n.charCodeAt(1) === 45 && n.indexOf('--ike-') !== 0) {
          var d = defineVar(n, v);
          var priority = st.getPropertyPriority(n);
          if (d) d.split(';').forEach(function (pair) {
            var c = pair.indexOf(':');
            if (c > 0) set(pair.slice(0, c), pair.slice(c + 1), priority);
          });
        }
      }
      if (shorts) {
        for (var k2 = 0; k2 < SHORT.length; k2++) {
          var sn = SHORT[k2][0], sv = st.getPropertyValue(sn);
          if (sv && sv.indexOf('var(') >= 0 && done[sn] !== sv) { var nv = useVars(sv, SHORT[k2][1]); if (nv !== sv) set(sn, nv); }
        }
      }
    }
    var a = el.getAttribute('bgcolor');
    if (a) { var c = parse(a); if (c) set('background-color', mapColor(c, 'bg')); }
    if (el.localName === 'font' && el.getAttribute('color')) {
      var fc = parse(el.getAttribute('color'));
      if (fc) set('color', mapColor(fc, 'fg'));
    }
    applied.set(el, seen(el));
  }

  // --- pictures: recheck only when the element loads a different source ------
  var probe = null, imageSource = new WeakMap(), imageListeners = new WeakSet();
  function lookAt(img) {
    var src = img.currentSrc;
    if (!img.complete || !img.naturalWidth || !src || imageSource.get(img) === src) return;
    imageSource.set(img, src);
    img.classList.remove('ike-de-lift');
    img.classList.remove('ike-de-shot');
    if (skipElementImage(img) || /\.jpe?g($|\?)/i.test(src)) return;
    // a large picture of a light screen (an app's window, a dashboard, a document):
    // made dark as the page is (the owner: a white screenshot glared in the middle of
    // a page made dark). Photos are left as they are: JPEG (above), many tones, colour
    if (lightScreen(img)) { img.classList.add('ike-de-shot'); return; }
    // a large picture is a photo, unless the page says it is its logo (a sharp
    // logo for fine screens is drawn several times its size)
    var logo = null;
    if (img.naturalWidth * img.naturalHeight > 512 * 512 &&
        (img.naturalWidth > 2048 || img.naturalHeight > 2048 || !(logo = siteLogo(img)))) return;
    if (measure(img, img, logo)) return;
    // a picture of another site cannot be read here: the site's logo is asked
    // once more as the backgrounds are, without credentials; without the site's
    // permission (CORS) it stays as it is
    if (logo === null) logo = siteLogo(img);
    if (!logo || /^(data|blob):/.test(src)) return;
    var copy = new Image();
    copy.crossOrigin = 'anonymous';
    copy.onload = function () { if (img.currentSrc === src) measure(img, copy, true); };
    copy.src = src;
  }
  // false when the picture cannot be read
  function measure(img, from, logo) {
    var d;
    try {
      if (!probe) probe = new OffscreenCanvas(24, 24).getContext('2d', { willReadFrequently: true });
      probe.clearRect(0, 0, 24, 24);
      probe.drawImage(from, 0, 0, 24, 24);
      d = probe.getImageData(0, 0, 24, 24).data;
    } catch (e) {
      // Clearing pixels does not restore origin cleanliness after a foreign image.
      probe = null;
      return false;
    }
    var clear = 0, n = 0, lum = 0, sq = 0, ink = 0, bright = 0;
    for (var i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 30) { clear++; continue; }
      n++;
      var y = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      lum += y; sq += y * y;
      if (y > 0.7) bright++;
      else if (y < 0.3 && Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]) < 40) ink++;
    }
    // a flat dark drawing on transparency (a logo, an icon); a round avatar or a
    // cut-out photo has corners as clear but many tones, and is left as it is
    var mean = n ? lum / n : 1, sdev = n ? Math.sqrt(Math.max(0, sq / n - mean * mean)) : 1;
    if (clear > 0.3 * 576 && n && ((mean < 0.3 && sdev < 0.15) ||
        // the site's own logo of dark grey letters beside a small coloured mark:
        // its tones vary, so only a picture the page itself marks as
        // its logo is taken, never another dark picture (a product, a portrait)
        (logoInk(ink, bright, n) && (logo === null ? siteLogo(img) : logo)))) {
      img.classList.add('ike-de-lift');
    }
    return true;
  }
  // A picture of a light screen: drawn at least 240 x 120, nearly all of it white or
  // light grey with little colour (the window's own ground), and what is not light
  // mostly grey (text, lines) with a few coloured marks; a photo has its tones
  // spread and its colours everywhere. A picture of another site cannot be read
  // here (the engine's own canvas) and is left as it is.
  var shotProbe = null;
  function lightScreen(img) {
    var r = img.getBoundingClientRect();
    if (r.width < 240 || r.height < 120) return false;
    var d;
    try {
      if (!shotProbe) shotProbe = new OffscreenCanvas(48, 48).getContext('2d', { willReadFrequently: true });
      shotProbe.clearRect(0, 0, 48, 48);
      shotProbe.drawImage(img, 0, 0, 48, 48);
      d = shotProbe.getImageData(0, 0, 48, 48).data;
    } catch (e) {
      shotProbe = null;
      return false;
    }
    var n = 0, light = 0, rest = 0, grey = 0, lum = 0;
    for (var i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 200) continue;
      n++;
      var y = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      var chroma = Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]);
      lum += y;
      if (y > 0.86 && chroma < 24) light++;
      else { rest++; if (chroma < 40) grey++; }
    }
    return n >= 0.9 * 2304 && lum / n > 0.8 && light >= 0.6 * n && (!rest || grey >= 0.55 * rest) && !grain(img);
  }
  // A light photo saved as PNG (a silver product on white, snow) passed for a screen
  // and was shown as its negative. What is not light in a screen is drawn in a few
  // colours (its text, lines and controls); in a photo nearly every point has its
  // own (light, shade, the camera's grain). The picture's own pixels are looked at
  // (not averaged as above): at least 40 points not light, and over 80 % of them of
  // a colour of their own, and it is a photo.
  function grain(img) {
    var d;
    try {
      shotProbe.imageSmoothingEnabled = false;
      shotProbe.clearRect(0, 0, 48, 48);
      shotProbe.drawImage(img, 0, 0, 48, 48);
      d = shotProbe.getImageData(0, 0, 48, 48).data;
    } catch (e) {
      return false;
    } finally {
      shotProbe.imageSmoothingEnabled = true;
    }
    var colours = new Set(), rest = 0;
    for (var i = 0; i < d.length; i += 4) {
      if (d[i + 3] < 200) continue;
      var y = (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      if (y > 0.86 && Math.max(d[i], d[i + 1], d[i + 2]) - Math.min(d[i], d[i + 1], d[i + 2]) < 24) continue;
      rest++;
      colours.add((d[i] << 16) | (d[i + 1] << 8) | d[i + 2]);
    }
    return rest >= 40 && colours.size > 0.8 * rest;
  }
  function logoInk(ink, bright, n) { return ink >= 0.7 * n && bright <= 0.1 * n; }
  // the page says the picture is its logo: "logo" in its name or in its link's or
  // holder's, the link back to the site's home, or the site's name as its text
  function siteLogo(img) {
    var file = (img.currentSrc || '').split(/[?#]/)[0].split('/').pop();
    if (LOGO_WORD.test(file)) return true;
    var el = img;
    for (var up = 0; el && up < 3; up++, el = el.parentElement) {
      if (LOGO_WORD.test(el.id || '') || LOGO_WORD.test(typeof el.className === 'string' ? el.className : '')) return true;
    }
    var link = img.closest('a[href]');
    if (link && link.origin === location.origin && (link.pathname === '/' || link.pathname === '') &&
        !link.search && !link.hash) return true;
    var alt = (img.getAttribute('alt') || '').trim().toLowerCase();
    if (alt.length < 2) return false;
    var site = location.hostname.replace(/^www\./, '').split('.')[0];
    return alt.replace(/[^a-z0-9]/g, '') === site.replace(/[^a-z0-9]/g, '') ||
      (document.querySelector('meta[property="og:site_name"]') || { content: '' }).content.trim().toLowerCase() === alt;
  }

  // --- shadow roots (open ones) are treated as small documents -------------------
  var roots = new Set(), hosts = new Set();
  var shadowRootsMayBeDetached = false;
  function pruneShadowRoots() {
    if (!shadowRootsMayBeDetached) return;
    shadowRootsMayBeDetached = false;
    var previous = roots.size;
    roots.forEach(function (root) { if (!root.host.isConnected) roots.delete(root); });
    if (roots.size === previous) return;
    stats.shadowRoots = roots.size;
    // An observer can only disconnect all targets. The surrounding quiet()
    // call has already delivered pending author records.
    mo.disconnect();
    mo.observe(document, OBS);
    roots.forEach(function (root) { mo.observe(root, OBS); });
  }
  function shadow(el) {
    var sr = el.shadowRoot;
    if (!sr) { hosts.add(el); return; }
    hosts.delete(el);
    if (roots.has(sr)) return;
    roots.add(sr);
    changed = true;
    stats.shadowRoots = roots.size;
    mo.observe(sr, OBS);
    adopted(sr);
    tree(sr);
  }
  var SEL = '[style],[bgcolor],font[color],svg[fill],svg[stroke],svg [fill],svg [stroke],svg [flood-color]';
  var SVGNS = 'http://www.w3.org/2000/svg';
  function needsInline(e) {
    return e.hasAttribute('style') || (e.namespaceURI === SVGNS ? e.hasAttribute('fill') || e.hasAttribute('stroke') ||
      e.hasAttribute('flood-color')
      : e.hasAttribute('bgcolor') || (e.tagName === 'FONT' && e.hasAttribute('color')));
  }
  function visit(e) {
    if (e.localName === 'style') sheetOf(e);
    else if (e.localName === 'link') { trackLink(e); sheetOf(e); }
    else if (e.tagName === 'IMG') look(e);
    else if (e.localName === 'use') sprite(e);
    else if (e.shadowRoot || e.localName.indexOf('-') > 0) shadow(e);
  }
  // --- an icon of a sprite file (<use href="/icons.svg#search">) ----------------------
  // drawn from another document, out of the engine's reach: a dark icon stayed dark on the
  // dark page. The file is read once (from the browser's cache) and the icon's own colours
  // looked at: drawn dark and not in the text's colour (currentColor), it is made light as a
  // dark logo is. A file of another site without its permission (CORS) is left as it is.
  var sprites = new Map();
  function sprite(use) {
    var href = use.getAttribute('href') || use.getAttribute('xlink:href') || '', svg = use.ownerSVGElement;
    if (!href || href[0] === '#' || href.indexOf('#') < 0 || !svg) return;
    var abs;
    try { abs = new URL(href, dBase()).href; } catch (e) { return; }
    var file = abs.split('#')[0], id = abs.split('#')[1], rec = sprites.get(file);
    var judge = function () {
      if (rec.doc === null) return;
      var sym = rec.doc.getElementById(id);
      if (!sym || !svg.isConnected) return;
      var dark = 0, other = 0;
      [sym].concat(Array.prototype.slice.call(sym.querySelectorAll('*'))).forEach(function (n) {
        ['fill', 'stroke'].forEach(function (a) {
          var v = n.getAttribute(a) || (n.style && n.style.getPropertyValue(a));
          if (!v || v === 'none') return;
          var c = parse(v);
          if (!c) { other++; return; }                 // currentColor, a gradient: the page's own
          if (c[3] > 0.3) { if (lum(c) < 0.15) dark++; else other++; }
        });
      });
      if (dark && !other) svg.classList.add('ike-de-lift');
    };
    if (rec) { if (rec.doc !== undefined) judge(); else rec.waiting.push(judge); return; }
    if (sprites.size >= 50) return;
    rec = { doc: undefined, waiting: [judge] };
    sprites.set(file, rec);
    netFetch(file, { credentials: 'omit', cache: 'force-cache' }, function (r) {
      if (!r.ok) throw new Error('sprite');
      return r.text();
    }).then(function (text) {
      rec.doc = new DOMParser().parseFromString(text, 'image/svg+xml');
    }, function () { rec.doc = null; }).then(function () {
      var w = rec.waiting;
      rec.waiting = [];
      quiet(function () { w.forEach(function (f) { try { f(); } catch (e) {} }); });
    });
  }
  function tree(root) {
    var l, i;
    if (root.nodeType === 1) {
      if (needsInline(root)) inline(root);
      visit(root);
      if (!root.firstElementChild) return;              // most added nodes: nothing below
    }
    l = root.querySelectorAll(SEL);
    for (i = 0; i < l.length; i++) { try { inline(l[i]); } catch (e) {} }
    l = root.querySelectorAll('*');
    for (i = 0; i < l.length; i++) { try { visit(l[i]); } catch (e) {} }
  }
  function look(img) {
    if (!imageListeners.has(img)) {
      imageListeners.add(img);
      img.addEventListener('load', function () { lookAt(this); });
    }
    lookAt(img);
  }

  // --- what the lists invert, when it is a light mark already --------------------
  // Dark Reader's lists invert some sites' logos and icons, written for the site as it
  // was drawn then (a dark logo on a light bar). A site that draws the same element light
  // on its own dark bar got it inverted to black on the dark page (a shop's logo cut from a
  // sprite: white letters on a navy bar, black with the engine; the speed study of 1.1.37).
  // An element an invert rule reaches is looked at once (a picture, or the part of a sprite
  // its box shows): a light drawing on transparency keeps its own colours; anything else
  // (a dark mark, a light photo or panel) is inverted as the list says. At most 40 a page.
  var invPlain = '', invChecked = new WeakSet(), invProbe = null;
  function invertedMarks() {
    if (!invPlain || off) return;
    var els;
    try { els = dqa(invPlain); } catch (e) { return; }
    for (var i = 0, n = 0; i < els.length && n < 40; i++) {
      var el = els[i];
      if (invChecked.has(el)) continue;
      var r = el.getBoundingClientRect();
      if (r.width < 4 || r.height < 4) continue;          // not shown yet: looked at again later
      invChecked.add(el);
      n++;
      lightMark(el, r);
    }
  }
  function lightMark(el, r) {
    var src, sx = 0, sy = 0, w = 0, h = 0;
    if (el.localName === 'img') src = el.currentSrc || el.src;
    else {
      var cs = getComputedStyle(el), m = /^url\("?([^")]+)"?\)$/.exec(cs.backgroundImage);
      if (!m || !/^auto(?: auto)?$/.test(cs.backgroundSize)) return;
      var pos = cs.backgroundPosition.split(' ');
      if (!/^-?[\d.]+px$/.test(pos[0]) || !/^-?[\d.]+px$/.test(pos[1] || '0px')) return;
      src = m[1];
      sx = -parseFloat(pos[0]); sy = -parseFloat(pos[1] || '0');
      w = el.clientWidth || r.width; h = el.clientHeight || r.height;
    }
    if (!src || /^data:image\/svg|\.svg(?:[?#]|$)/i.test(src)) return;
    netFetch(src, { credentials: 'omit', cache: 'force-cache' }, function (resp) {
      if (!resp.ok) throw new Error('img');
      return resp.blob();
    }).then(function (blob) { return createImageBitmap(blob); }).then(function (bmp) {
      if (off || !el.isConnected) { bmp.close(); return; }
      if (!w) { w = bmp.width; h = bmp.height; sx = sy = 0; }
      var cw = Math.max(1, Math.min(64, Math.round(w))), ch = Math.max(1, Math.min(64, Math.round(h * cw / w)));
      if (!invProbe) invProbe = new OffscreenCanvas(64, 64).getContext('2d', { willReadFrequently: true });
      invProbe.clearRect(0, 0, 64, 64);
      invProbe.drawImage(bmp, sx, sy, w, h, 0, 0, cw, ch);
      bmp.close();
      var d = invProbe.getImageData(0, 0, cw, ch).data, clear = 0, n = 0, sum = 0;
      for (var i = 0; i < d.length; i += 4) {
        if (d[i + 3] < 30) { clear++; continue; }
        n++;
        sum += (0.2126 * d[i] + 0.7152 * d[i + 1] + 0.0722 * d[i + 2]) / 255;
      }
      // a light drawing (letters, a mark) on transparency: light enough on the dark page as it is
      if (n >= 0.03 * cw * ch && clear >= 0.15 * cw * ch && sum / n >= 0.6) {
        el.classList.add('ike-de-noinv');
        stats.noinv = (stats.noinv || 0) + 1;
      }
    }).catch(function () {});
  }

  // --- the base sheet and the site's fix (Dark Reader's list) -----------------
  var csp = false, baseSheet = null;
  function adopt(root, sheet) {
    sheet.__ikeDE = true;
    var l = adoptedOf(root);
    if (l.indexOf(sheet) < 0) setAdopted(root, l.concat([sheet]));
  }
  function base() {
    var t = ':root{color-scheme:dark!important}' +
      (window === window.top ? 'html{background-color:' + BGHEX + '!important}' : '') +
      ':where(html,body){color:' + FGHEX + ';border-color:' + hex(FG[0], FG[1], 0.41) + '}' +
      ':where(input,textarea,select,button){color:' + FGHEX + '}:where(a:any-link){color:' + LINK + '}' +
      '::selection{background-color:' + SELECTION + '!important;color:' + FGHEX + '!important}' +
      // an SVG drawn with no colour at all is black (the browser's default: sites'
      // icons, black on the dark page): the text's colour, below any the page gives.
      // Given to the root and inherited (as the keyword: each part takes its own text's
      // colour), never to the svg itself: a fill the page gives the svg's box (a level's
      // badge: span{color:<the level's colour>;fill:#fff}, a white number on a hexagon of
      // that colour) still reaches the drawing; on the svg the number took the
      // hexagon's colour and could not be read
      ':where(:root:not([fill])){fill:currentColor}' +
      '.ike-de-edge:not(:focus-visible){outline:1px solid rgba(255,255,255,.28)!important;outline-offset:-1px!important}' +
      (LOOK.pictures ? ':where(img,video):not(.ike-de-lift){filter:brightness(' + (100 - LOOK.pictures) + '%)}' : '');
    // one selector the engine cannot read would void the whole list: each is checked
    var invList = (fix.invert || []).filter(function (sel) {
      try { dq(sel); return true; } catch (e) { return false; }
    }), inv = invList.join(',');
    if (inv) t += inv + '{filter:invert(100%) hue-rotate(180deg)!important}';
    // what an invert rule reaches that is a light mark already: kept as it is (invertedMarks)
    invPlain = invList.filter(function (sel) { return sel.indexOf('::') < 0 && !/:(?:before|after)\b/.test(sel); }).join(',');
    if (invPlain) t += ':is(' + invPlain + ').ike-de-noinv{filter:none!important}';
    if (fix.css) {
      t += fix.css.replace(/var\(--darkreader-neutral-background\)/g, BGHEX)
        .replace(/var\(--darkreader-neutral-text\)/g, FGHEX)
        .replace(/var\(--darkreader-selection-background\)/g, SELECTION)
        .replace(/var\(--darkreader-selection-text\)/g, FGHEX)
        .replace(/([\w-]+)\s*:\s*\$\{([^}]+)\}/g, function (m, prop, col) {
          var c = parse(col.trim());
          var kind = /background|shadow/.test(prop) ? 'bg' : /border|outline/.test(prop) ? 'border' : 'fg';
          return prop + ':' + (c ? mapColor(c, kind) : col);
        });
    }
    // placeholders: Dark Reader's common fix halves their opacity, below 3:1 on dark fields
    t += '::placeholder{opacity:1!important;color:' + hex(FG[0], FG[1], LF * 0.72) + '}';
    // the engine's own dark controls draw a disabled button's text at about 2:1
    t += ':where(button,input,select,textarea):disabled{color:' + hex(FG[0], FG[1], LF * 0.78) + '}';
    // the engine's own dark button face is mid-grey: a page's grey button text on it is unreadable
    t += ':where(button,select,input[type=button],input[type=submit],input[type=reset]){background-color:' +
      hex(BG[0], BG[1], LB + 0.07) + '}';
    t += '.ike-de-lift{filter:invert(100%) hue-rotate(180deg)!important}';
    // a light screen's picture: its white made the page's dark (not quite black), its colours kept
    t += '.ike-de-shot{filter:invert(90%) hue-rotate(180deg)!important}';
    // text made light over a photo the engine keeps as it is: a dark halo keeps it readable
    t += '.ike-de-halo{text-shadow:0 0 2px rgba(0,0,0,.95),0 0 6px rgba(0,0,0,.7)!important}';
    var s = makeStyle();
    s.textContent = t;
    return s;
  }

  // --- a page that is dark already is left alone --------------------------------
  // Only by Dark Reader's lists (the sites dark already, the hints of a site's own
  // dark theme), its lock and a page's colour scheme "dark": any other page is made
  // dark, and a site dark by itself is shown in its colours by turning the Dark
  // Engine off for it (the owner, 2026-11-29). Before, the engine guessed: a dark
  // data-theme checked against the page's colours, 25 points of the window looked at
  // with the engine's sheet turned off (the page matched and laid out twice more, 23 ms
  // on 1,300 elements: the review of 1.1.34), and a site's own dark theme with white
  // parts left in it was left as it was.
  function isDarkAlready() {
    // the page's own scheme is judged, not the dark one given to a page left as it is
    if (!schemeSheet) return judgeDarkAlready();
    schemeSheet.disabled = true;
    try { return judgeDarkAlready(); } finally { schemeSheet.disabled = false; }
  }
  function judgeDarkAlready() {
    if (dq('meta[name="darkreader-lock"]')) return true;
    if (!LOOK.detect) return false;
    if (siteFix.chosen) return false;
    var m = dq('meta[name="color-scheme"]');
    if (m && /^\s*(?:only\s+dark|dark(?:\s+only)?)\s*$/i.test(m.content)) return true;
    var hint = fix.hint;
    if (!hint) return false;
    if (hint.noDarkTheme || (window !== window.top && !hint.iframe)) return false;
    if (hint.systemTheme && matchMedia('(prefers-color-scheme: dark)').matches) return true;
    if (!hint.target || !hint.match || !hint.match.length) return false;
    try {
      var target = dq(hint.target);
      if (!target || !target.matches(hint.match.join(','))) return false;
      // Some sites advertise both palettes with data-theme="light dark".
      // A substring hint alone cannot distinguish the palette being shown.
      var themes = (target.getAttribute('data-theme') || '').toLowerCase().split(/\s+/);
      if (themes.includes('light') && themes.includes('dark')) {
        return matchMedia('(prefers-color-scheme: dark)').matches;
      }
      return true;
    } catch (e) { return false; }
  }

  // --- start, then only what is added ----------------------------------------
  var baseEl = null, coverSheet = null, coverRule = null;
  var off = false, pending = [], queued = false, wait = null;
  // characterData: the text of a <style> changed in place (a framework that
  // rewrites its style element's text node): the sheet is a new one
  var OBS = { childList: true, subtree: true, attributes: true, characterData: true,
    attributeFilter: ['style', 'bgcolor', 'fill', 'stroke', 'flood-color', 'href', 'rel', 'media', 'disabled'] };
  function stop() {
    off = true;
    queue = [];
    undo();
    darkScheme(false);
    coverSheet = coverRule = null;
    if (wait) wait.disconnect();
    mo.disconnect();
    if (baseEl) baseEl.remove();
    if (baseSheet) {
      setAdopted(document, adoptedOf(document).filter(function (sheet) {
        return sheet !== baseSheet;
      }));
    }
  }
  // A page left alone because it is dark already still gets the dark scheme for what
  // the engine itself draws there, its scrollbars and its controls (the owner: light
  // scrollbars on dark sites that do not say color-scheme: dark). Nothing else of the
  // page changes; it goes when the page turns light and the engine starts again.
  var schemeSheet = null;
  function darkScheme(on) {
    if (on && !schemeSheet) {
      try {
        schemeSheet = new CSSStyleSheet();
        schemeSheet.replaceSync(':root{color-scheme:dark}');
        adopt(document, schemeSheet);
      } catch (e) { schemeSheet = null; }
    } else if (!on && schemeSheet) {
      var gone = schemeSheet;
      schemeSheet = null;
      setAdopted(document, adoptedOf(document).filter(function (sheet) { return sheet !== gone; }));
    }
  }
  function waitForLightTheme() {
    stop();
    darkScheme(true);
    var preference = matchMedia('(prefers-color-scheme: dark)');
    var observer = new MutationObserver(check);

    function watch() {
      observer.disconnect();
      var root = dRoot();
      var meta = dq('meta[name="color-scheme"]');
      observer.observe(document, { childList: true });
      if (root) observer.observe(root, { childList: true, attributes: true, attributeFilter: ['data-theme', 'class', 'style'] });
      if (dBody()) observer.observe(dBody(), { attributes: true, attributeFilter: ['class', 'style', 'data-theme'] });
      if (dHead()) observer.observe(dHead(), { childList: true });
      if (meta) observer.observe(meta, { attributes: true, attributeFilter: ['content', 'name'] });
      if (!fix.hint || !fix.hint.target) return;
      var target;
      try { target = dq(fix.hint.target); } catch (e) { return; }
      if (target) {
        observer.observe(target, { attributes: true, childList: target === root || target === dHead() });
        for (var parent = target.parentElement; parent && parent !== root && parent !== dHead();
             parent = parent.parentElement) {
          observer.observe(parent, { childList: true });
        }
      }
    }

    function check() {
      if (!dRoot() || isDarkAlready()) { watch(); return; }
      observer.disconnect();
      preference.removeEventListener('change', check);
      darkScheme(false);
      // No author declarations were changed while the site used its theme.
      baseEl = baseSheet = null;
      csp = off = false;
      ready();
    }

    preference.addEventListener('change', check);
    watch();
  }
  function restart() {
    if (!off) return;
    baseEl = baseSheet = null;
    csp = off = false;
    ready.done = false;
    readyWait = 99;
    ready();
  }
  window.__ikeDELook = function (look) {
    if (!look || typeof look !== 'object' || printing) return false;
    setLook(look);
    if (!off) stop();
    restart();
    return true;
  };
  var printing = false;
  addEventListener('beforeprint', function () {
    if (off || !ready.done) return;
    printing = true;
    stop();
  });
  addEventListener('afterprint', function () {
    if (!printing) return;
    printing = false;
    restart();
  });
  // the sheets' lengths, the hosts still without a shadow root and the
  // pictures that came back are looked at once a frame (before it is drawn),
  // not with every batch of changes
  var frame = 0;
  function schedule() {
    if (frame || off) return;
    frame = requestAnimationFrame(function () {
      frame = 0;
      if (off) return;
      inFrame = true;
      setTimeout(function () { inFrame = false; }, 0);   // the next task comes after the frame is drawn
      quiet(function () {
        hosts.forEach(function (h) { if (!h.isConnected) hosts.delete(h); else if (h.shadowRoot) shadow(h); });
        pruneShadowRoots();
        if (ready.done && baseEl && !csp && !baseEl.isConnected && dHead()) dHead().insertBefore(baseEl, dHead().firstChild);
        if (ready.done && baseSheet && adoptedOf(document).indexOf(baseSheet) < 0) adopt(document, baseSheet);
        if (ready.done) grown();
      });
      trimPicturesLater();
      later();
    });
  }
  // rules a page inserts with insertRule change no node, so nothing tells us:
  // after a burst of changes the sheets' lengths are looked at again a few
  // times (0.3, 1.5, 5 and 15 s later), then not until the page changes again
  var LATER = [300, 1500, 5000, 15000], laterStep = 0, laterTimer = 0;
  function later() {
    if (laterTimer || off || laterStep >= LATER.length) return;
    laterTimer = setTimeout(function () { laterTimer = 0; laterStep++; schedule(); }, LATER[laterStep]);
  }
  // work done outside the observer: the page's changes still waiting are
  // handled first, the records of our own writes are dropped after
  function quiet(fn) {
    if (off) return;
    var t0 = performance.now();
    var waiting = mo.takeRecords();
    if (queue.length) { waiting = queue.concat(waiting); queue = []; }
    if (waiting.length) handle(waiting);
    if (off) return;                     // the page asked to be left alone meanwhile
    fn();
    mo.takeRecords();
    stats.ms += performance.now() - t0;
  }
  var touched = new Set();
  // something the page changed since the engine's last timed check (begin's timers)
  var changed = true;
  function handle(list) {
    stats.batches++;
    changed = true;
    for (var i = 0; i < list.length; i++) {
      var m = list[i], t = m.target;
      if (!t.isConnected) continue;
      if (m.type === 'characterData') {
        var sp = t.parentNode;
        if (sp && sp.localName === 'style' && !own(sp)) { try { sheetOf(sp); } catch (e) {} }
        continue;
      }
      if (m.type === 'attributes') {
        if (t.localName === 'link') { trackLink(t); sheetOf(t); }
        else if (!own(t) && needsInline(t)) touched.add(t);
        continue;
      }
      {
        for (var k = 0; !shadowRootsMayBeDetached && roots.size && k < m.removedNodes.length; k++) {
          if (m.removedNodes[k].nodeType === 1 && !own(m.removedNodes[k])) shadowRootsMayBeDetached = true;
        }
        for (var j = 0; j < m.addedNodes.length; j++) {
          var n = m.addedNodes[j];
          if (n.nodeType !== 1 || !n.isConnected || own(n)) continue;
          // a page that asks later not to be darkened (Dark Reader's lock) gets its colours back
          if (n.localName === 'meta' && n.getAttribute('name') === 'darkreader-lock') { stop(); return; }
          try { tree(n); } catch (e) {}
          if (iconSelectors.size) iconsLater(n);
          if (n.localName === 'svg' || n.firstElementChild) platesLater(n);
        }
      }
      if (t && t.localName === 'style' && !own(t)) { try { sheetOf(t); } catch (e) {} }
    }
    if (touched.size) {
      touched.forEach(function (el) { try { if (el.isConnected) inline(el); } catch (e) {} });
      touched.clear();
    }
    schedule();
  }
  // the drawings of elements a page adds later (comments that arrive as the page is
  // scrolled, with their badges): only those elements, together, half a second after
  var platesTimer = 0, plateRoots = [];
  function platesLater(n) {
    if (off || !ready.done || plateRoots.length >= 300) return;
    plateRoots.push(n);
    if (platesTimer) return;
    platesTimer = setTimeout(function () {
      platesTimer = 0;
      var list = plateRoots;
      plateRoots = [];
      quiet(function () { plates(list); edges(list); });
    }, 500);
  }
  // the icons of elements a page adds later (a search field its script draws again):
  // only those elements, together, half a second after
  var iconsTimer = 0, iconRoots = [];
  function iconsLater(n) {
    if (off || !ready.done || iconRoots.length >= 300) return;
    iconRoots.push(n);
    if (iconsTimer) return;
    iconsTimer = setTimeout(function () {
      iconsTimer = 0;
      var roots = iconRoots;
      iconRoots = [];
      quiet(function () { iconColours(roots); });
    }, 500);
  }
  // The page's changes wait for the next frame and are handled then, before it
  // is drawn: a node added and taken away again in between costs nothing, and
  // many small changes are handled together. Changes made by the page's own
  // frame callbacks after ours (inFrame) are handled at once.
  var queue = [], inFrame = false;
  var mo = new MutationObserver(function (ms) {
    if (off) return;
    if (inFrame) {
      var t0 = performance.now();
      handle(ms);
      mo.takeRecords();                  // what we wrote ourselves (inline styles, our sheets)
      stats.ms += performance.now() - t0;
      return;
    }
    if (laterStep) { laterStep = 0; clearTimeout(laterTimer); laterTimer = 0; }
    for (var i = 0; i < ms.length; i++) queue.push(ms[i]);
    if (queue.length > 20000) quiet(function () {});
    else schedule();
  });
  function start() {
    if (baseEl || off) return true;
    var root = dRoot();
    if (!root) return false;
    baseEl = base();
    (dHead() || root).insertBefore(baseEl, (dHead() || root).firstChild);
    if (!baseEl.sheet) {                          // refused by the page's policy
      csp = true;
      baseSheet = new CSSStyleSheet();
      baseSheet.replaceSync(baseEl.textContent);
      baseEl.remove();
      adopt(document, baseSheet);
    }
    // The body can paint while a parser-blocking resource is pending.
    // Cover its canvas background until the author declarations are mapped. In a
    // frame too (a page in a frame painted its own white until mapped: Speedometer's
    // pages, a shop's embedded parts); the cover goes as soon as the mapping starts,
    // and a frame meant to be transparent is transparent again from then on.
    coverSheet = baseSheet || baseEl.sheet;
    coverRule = coverSheet.cssRules[coverSheet.insertRule(window === window.top
      ? ':root:root > body{background-color:' + BGHEX + '!important;color:' + FGHEX + '}'
      : ':root:root, :root:root > body{background-color:' + BGHEX + '!important;color:' + FGHEX + '}', 0)];
    return true;
  }
  if (!start()) {
    wait = new MutationObserver(function () { if (start()) wait.disconnect(); });
    wait.observe(document, { childList: true });
  }
  // style sheets of the page still loading: the page is judged once they are
  // there (at most 1.5 s; the dark cover stays meanwhile)
  function sheetsPending() {
    var links = dqa('link[rel~="stylesheet"]');
    for (var i = 0; i < links.length; i++) {
      var l = links[i];
      if (!l.sheet && !l.disabled && (!l.media || matchMedia(l.media).matches) && !l.__ikeDEFailed) return l;
    }
    return null;
  }
  var readyWait = 0;
  _listen.call(document, 'error', function (e) {
    var t = e.target;
    if (t && t.localName === 'link') t.__ikeDEFailed = true;
  }, true);
  // begun while the page arrived: shadow roots attached by its scripts meanwhile
  // (on any element: no change of the document tells of them) are found now
  function lateRoots() { quiet(scanRoots); }
  function scanRoots() {
    var all = dqa('*');
    for (var i = 0; i < all.length; i++) {
      var sr = all[i].shadowRoot;
      if (sr && !roots.has(sr)) { try { shadow(all[i]); } catch (e) {} }
    }
  }
  function ready() {
    if (ready.done && earlyDone && !lateRoots.done) { lateRoots.done = true; lateRoots(); }
    if (off || ready.done) return;
    var pend = sheetsPending();
    if (pend && readyWait < 15) {
      readyWait++;
      pend.addEventListener('error', function () { this.__ikeDEFailed = true; }, { once: true });
      setTimeout(ready, 100);
      return;
    }
    if (wait) wait.disconnect();
    start();
    if (isDarkAlready()) { waitForLightTheme(); return; }
    begin();
  }
  // The mapping of the page, from now on (at DOMContentLoaded, or earlier: see early())
  function begin() {
    if (off || ready.done) return;
    if (earlyWatch) { earlyWatch.disconnect(); earlyWatch = null; }
    ready.done = true;
    // Wait for the page's color-scheme metadata before rewriting author styles.
    mo.observe(document, OBS);
    var t0 = performance.now();
    // first in <head>: the page's own rules come after the defaults
    if (!csp && baseEl && baseEl.parentNode !== dHead() && dHead()) dHead().insertBefore(baseEl, dHead().firstChild);
    mo.takeRecords();
    queue = [];                          // the whole page is looked at now
    try {
      adopted(document);
      tree(dRoot());
    } finally {                          // the cover never stays, whatever the page holds
      try { if (coverSheet && coverSheet.cssRules[0] === coverRule) coverSheet.deleteRule(0); } catch (e) {}
      coverSheet = coverRule = null;
    }
    checkIcons();
    invertedMarks();
    mo.takeRecords();
    stats.ms += performance.now() - t0;
    // CSS-in-JS and components that start late: looked at again a few times
    // (at 1.5 s once more every element: a page's script that attaches its shadow roots
    // just after the page arrived; later ones are found where the window shows them)
    // (the icons' and the window's looks only when something changed since the last check -
    // a batch of the page's changes, a sheet, a picture, a shadow root - and always at the
    // last one: the performance audit of 1.1.35 found them run on pages left as they were;
    // the cheap looks for what no change reports - rules added by insertRule, shadow roots,
    // scripted animations - every time)
    [500, 1500, 4000, 10000].forEach(function (t) { setTimeout(function () { quiet(function () {
      var full = changed || t === 10000;
      changed = false;
      hosts.forEach(function (h) { if (h.shadowRoot) shadow(h); });
      if (t === 1500) scanRoots();
      grown(true);
      animations();
      if (full) { checkIcons(); halos(true); invertedMarks(); } else stats.checksSkipped = (stats.checksSkipped || 0) + 1;
    }); }, t); });
    // pictures that arrive later (as the page is scrolled): their captions too
    _listen.call(document, 'load', function (e) { if (e.target && e.target.localName === 'img') halosLater(); }, true);
  }
  // --- an early start: the page is darkened while it arrives -----------------------
  // A page that comes slowly (a big shop) was drawn with its own light panels until
  // DOMContentLoaded: seconds of white. As soon as its <body> exists and its style
  // sheets are there, the page is darkened at once, and what arrives after is
  // handled as it comes. Anything that says "dark already" (Dark Reader's lock, a
  // dark colour scheme, a hint of the lists) leaves the judgement to
  // DOMContentLoaded, as before.
  var earlyWatch = null, earlyDone = false;
  function earlyLight() {
    if (dq('meta[name="darkreader-lock"]')) return false;
    var m = dq('meta[name="color-scheme"]');
    if (m && /dark/i.test(m.content || '')) return false;
    if (!LOOK.detect || siteFix.chosen) return true;
    return !(fix.hint && !fix.hint.noDarkTheme);   // a hint of the lists is judged at DOMContentLoaded
  }
  function early() {
    if (off || ready.done || earlyDone || !dBody() || sheetsPending()) return;
    earlyDone = true;
    if (earlyWatch) { earlyWatch.disconnect(); earlyWatch = null; }
    if (earlyLight()) begin();
  }
  if (_ready.call(document) !== 'loading' && dBody()) ready();
  else {
    _listen.call(document, 'DOMContentLoaded', ready, { once: true });
    earlyWatch = new MutationObserver(early);
    earlyWatch.observe(document, { childList: true, subtree: true });
    _listen.call(document, 'load', function (e) {
      var t = e.target;
      if (t && t.localName === 'link' && !earlyDone) early();
    }, true);
  }
  window.addEventListener('load', function () { quiet(function () { grown(true); }); }, { once: true });
  window.__ikeDEStats = stats;           // isolated world only: for tests/dark_engine
  }
})();
