"""The fonts the engine may use at the global levels Strict and Maximum (1.1.21).

fingerprint.js hides the computer's fonts from a page's scripts (maskFonts,
fontcheck.py), but two ways around it were out of a script's reach: a style
sheet's own `@font-face { src: local("Some Font") }` and the workers loaded
from an address, where no script of I.K.E.'s runs (fingerprinting audit,
"Known limits"; owner's decision: in 1.1.21). Only the engine can close
them, so at Strict and Maximum the engine sees only the font families most
Linux computers have: DejaVu, Liberation (which answer for Arial, Times New
Roman and Courier New), Noto (with emoji and CJK), Cantarell, and the usual
CJK families of Arch (Source Han, WenQuanYi). A font installed by the user,
or any other package's font, cannot be found or measured by a page.

How: fontconfig, the library that finds fonts for both the engine and Qt,
reads its configuration from FONTCONFIG_FILE. I.K.E. writes a file that
includes the system's own configuration and adds a <selectfont> rule:
every font file is rejected by its extension, the families above accepted
by their file name (fontconfig's globs must start with "/", and a rule that
matched directories would keep fontconfig from even scanning them).

1.1.34 (Native Privacy Layer review of 2026-11-29, owner's decision):
- The families are accepted only from the system's font folders
  (SYSTEM_FONTS). 1.1.33 accepted "/*/Noto*" and the like anywhere, and a
  "*" of fontconfig also crosses "/": a private font of the user's in
  ~/.local/share/fonts/NotoCorp/, ~/.fonts/LiberationCorp-Regular.ttf or a
  patched "DejaVuSansM Nerd Font" in the user's folder was found by pages
  (measured: a style sheet's local() loaded them at Kontrol).
- Only the families pages commonly name keep their name (CORE). The other
  accepted families (the many "Noto Sans <script>" of noto-fonts, a Nerd
  Font installed as a package...) stay installed for the characters they
  draw, under one common name (FALLBACK), with no full name and no
  PostScript name, so `local()` cannot find them either. Thai, Devanagari,
  Ethiopic... are drawn by the same files as before (fontconfig's fallback
  chooses by the characters a font has, not by its name), while the names a
  page can find drop from about 250 to about 26 on a usual Arch computer.
  fingerprint.js makes one mask per findable name in every document and
  frame: measured with 30 frames, 588 masks cost about 1.1 s and 370 MB,
  96 masks about 0.2 s and 100 MB.
  A rule that renames fonts acts only when fontconfig reads the font files,
  so this needs a cache of its own (CACHE_DIR/fontconfig): the system's
  configuration is copied without its cache folders (fonts-system.conf). The
  first start at Kontrol or Maximum reads the font files once (about 0.3 s,
  about 1.5 MB on disk), and again only when the installed fonts change.
  When the copy cannot be made, or the configuration has something it could
  not keep as it is, the file is written as the plain filter above.

What it changes:
- Read at start, like the engine's language at Maximum: a change of level
  applies after a restart.
- I.K.E.'s own interface also sees only these fonts (one process). A desktop
  whose interface font is one of them (Noto Sans on KDE, Cantarell on GNOME)
  sees no change.
- When none of these families is installed the rule is not written: the
  pages would have no font at all.
- The programs I.K.E. starts itself (another profile, the restart) get the
  user's own configuration back (child_env), the desktop's own opener too
  (handoff.py); a file handed to the desktop portal is opened by the
  desktop, outside I.K.E.
- A copy of Noto or DejaVu only in the user's own font folder (no system
  package) is not used by the browser at these levels.
"""

import os
import re
from pathlib import Path

ON_LEVELS = ("strict", "maximum")
SYSTEM_FONTS = ("/usr/share/fonts", "/usr/local/share/fonts")
# the families: the start of their file names (fonts of the Arch packages
# ttf-dejavu, ttf-liberation, noto-fonts*, cantarell-fonts,
# adobe-source-han-*, wqy-*)
ALLOWED = ("DejaVu", "Liberation", "Noto", "Cantarell", "SourceHan", "wqy-")
# the font files fontconfig reads, by extension (a file with any other
# extension, if fontconfig reads it, is not rejected)
EXTENSIONS = ("ttf", "otf", "ttc", "otc", "pfa", "pfb", "pcf", "pcf.gz", "pcf.Z", "bdf", "bdf.gz",
              "pfr", "t42", "dfont", "woff", "woff2", "snf", "TTF", "OTF", "TTC", "OTC", "PFA", "PFB",
              "Ttf", "Otf")
# the families that keep their own name (1.1.34): the ones pages, style
# sheets and desktops name, and the CJK ones, whose language rules choose
# between Japanese, Chinese and Korean shapes by name
CJK_REGIONS = ("JP", "KR", "SC", "TC", "HK")
CORE = (("DejaVu Sans", "DejaVu Serif", "DejaVu Sans Mono",
         "Liberation Sans", "Liberation Serif", "Liberation Mono", "Liberation Sans Narrow",
         "Noto Sans", "Noto Serif", "Noto Sans Mono", "Noto Color Emoji",
         "Cantarell",
         "Source Han Sans", "Source Han Serif", "Source Han Mono",
         "WenQuanYi Zen Hei", "WenQuanYi Zen Hei Sharp", "WenQuanYi Zen Hei Mono",
         "WenQuanYi Micro Hei", "WenQuanYi Micro Hei Mono")
        + tuple("Noto %s CJK %s" % (k, r) for k in ("Sans", "Serif", "Sans Mono") for r in CJK_REGIONS)
        + tuple("Source Han %s %s" % (k, r) for k in ("Sans", "Serif")
                for r in ("J", "K", "SC", "TC", "HC", "JP", "KR", "CN", "TW", "HK")))
# the one name of every other accepted family (no brand: a worker of a site
# at Kontrol, where no mask runs, could otherwise tell I.K.E. by it)
FALLBACK = "Fallback Sans"
ENV = "FONTCONFIG_FILE"
FROM = "IKE_FONTCONFIG_FROM"      # the user's own FONTCONFIG_FILE ("" none) while I.K.E.'s is set


def _xml(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def system_config(environ=None):
    """The configuration fontconfig would read without I.K.E.'s, or None."""
    environ = os.environ if environ is None else environ
    own = environ.get(ENV)
    if own:
        return own if os.path.isfile(own) else None
    for d in [p for p in environ.get("FONTCONFIG_PATH", "").split(":") if p] + ["/etc/fonts"]:
        path = os.path.join(d, "fonts.conf")
        if os.path.isfile(path):
            return path
    return None


def any_allowed(dirs=SYSTEM_FONTS):
    """True when at least one font file of the allowed families is installed."""
    for top in dirs:
        for _root, _dirs, files in os.walk(top):
            if any(f.startswith(ALLOWED) for f in files):
                return True
    return False


_CACHEDIR = re.compile(r"<cachedir\b[^>]*?(?:/>|>.*?</cachedir>)", re.S)


def system_copy(text):
    """The system's configuration without its cache folders, or None when it
    has something a copy elsewhere could not keep as it is (a folder named
    relative to the file itself)."""
    if 'prefix="relative"' in text or "prefix='relative'" in text:
        return None
    if "<fontconfig" not in text:
        return None
    return _CACHEDIR.sub("", text)


def config_text(include, cache_dir=None):
    """The file of I.K.E.'s. With cache_dir: `include` is the copy of the
    system's configuration without its cache folders, and the families
    outside CORE get the common name (see the module's text)."""
    lines = ['<?xml version="1.0"?>',
             '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">',
             "<!-- Written by I.K.E. at every start at the levels Strict and Maximum",
             "     (ike/fontallow.py): the system's configuration, and only the most common",
             "     font families for the engine. Not read at the other levels. -->",
             "<fontconfig>"]
    if cache_dir is not None:
        # first: the cache written and read is this one only (the copy has none)
        lines += ["  <cachedir>%s</cachedir>" % _xml(str(cache_dir))]
    lines += ['  <include ignore_missing="no">%s</include>' % _xml(str(include)),
              "  <selectfont>",
              "    <rejectfont>"]
    lines += ["      <glob>/*.%s</glob>" % e for e in EXTENSIONS]
    lines += ["    </rejectfont>", "    <acceptfont>"]
    # only from the system's folders (1.1.34): "*" crosses "/" in fontconfig
    lines += ["      <glob>%s/*/%s*</glob>" % (_xml(d), _xml(a)) for d in SYSTEM_FONTS for a in ALLOWED]
    lines += ["      <glob>%s/%s*</glob>" % (_xml(d), _xml(a)) for d in SYSTEM_FONTS for a in ALLOWED]
    lines += ["    </acceptfont>", "  </selectfont>"]
    if cache_dir is not None:
        lines += ['  <match target="scan">']
        lines += ['    <test qual="all" name="family" compare="not_eq"><string>%s</string></test>'
                  % _xml(c) for c in CORE]
        lines += ['    <edit name="family" mode="assign_replace"><string>%s</string></edit>' % FALLBACK,
                  '    <edit name="familylang" mode="assign_replace"><string>en</string></edit>',
                  '    <edit name="fullname" mode="delete_all"/>',
                  '    <edit name="fullnamelang" mode="delete_all"/>',
                  '    <edit name="postscriptname" mode="delete_all"/>',
                  "  </match>"]
    lines += ["</fontconfig>", ""]
    return "\n".join(lines)


def restore(environ=None):
    """Give back the user's own FONTCONFIG_FILE (I.K.E.'s may have come from
    the I.K.E. that started this one)."""
    environ = os.environ if environ is None else environ
    if FROM in environ:
        orig = environ.pop(FROM)
        if orig:
            environ[ENV] = orig
        else:
            environ.pop(ENV, None)


def child_env(environ):
    """A copy of `environ` for a program I.K.E. starts: the user's fonts."""
    env = dict(environ)
    restore(env)
    return env


def _write(path, text):
    if not path.is_file() or path.read_text("utf-8") != text:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(text, "utf-8")
        os.replace(tmp, path)


def apply(level, config_dir, environ=None, dirs=SYSTEM_FONTS, cache_dir=None):
    """At the global levels Strict and Maximum, point fontconfig at I.K.E.'s
    configuration (before Qt or the engine reads it). Returns its path, or
    None when the fonts stay as they are."""
    environ = os.environ if environ is None else environ
    restore(environ)
    if level not in ON_LEVELS:
        return None
    include = system_config(environ)
    if include is None or not any_allowed(dirs):
        return None
    if cache_dir is None:
        from .config import CACHE_DIR
        cache_dir = CACHE_DIR / "fontconfig"
    path = Path(config_dir) / "fonts-allowed.conf"
    text = None
    try:
        copy = system_copy(Path(include).read_text("utf-8"))
        if copy is not None:
            Path(cache_dir).mkdir(parents=True, exist_ok=True)
            sys_path = Path(config_dir) / "fonts-system.conf"
            _write(sys_path, copy)
            text = config_text(sys_path, cache_dir)
    except (OSError, UnicodeDecodeError):
        text = None
    if text is None:
        text = config_text(include)           # the plain filter (no common name)
    try:
        _write(path, text)
    except OSError:
        return None
    environ[FROM] = environ.get(ENV, "")
    environ[ENV] = str(path)
    return path
