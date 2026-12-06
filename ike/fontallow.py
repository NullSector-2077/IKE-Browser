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

1.1.34 (I.K.E. Native Protection Layer review of 2026-11-29, owner's decision):
- The families are accepted only from the system's font folders
  (SYSTEM_FONTS). 1.1.33 accepted "/*/Noto*" and the like anywhere, and a
  "*" of fontconfig also crosses "/": a private font of the user's in
  ~/.local/share/fonts/NotoCorp/, ~/.fonts/LiberationCorp-Regular.ttf or a
  patched "DejaVuSansM Nerd Font" in the user's folder was found by pages
  (measured: a style sheet's local() loaded them at Kontrol).
- 1.1.35 (the owner, after the measurements in docs/review/npl-review.md,
  section 8): the families pages name in full (CORE_FILES: DejaVu,
  Liberation, Cantarell, Source Han, WenQuanYi, Noto Sans/Serif/Sans Mono,
  Noto Color Emoji and the CJK ones) keep every file; the other Noto families,
  one or two per script, only their Regular and Bold files. Every script is
  drawn as before and I.K.E.'s interface is unchanged (the 59 languages and
  the scripts without one, measured), but their many weights (Light, Medium,
  Thin, Condensed...) are no longer names a page can find: 321 names instead
  of 584 on Arch with noto-fonts, so fingerprint.js makes 45 % fewer masks
  in every document and frame (30 frames at Kontrol: -28 % time and CPU).
  A page asking such a weight of a script's fallback font gets Regular or
  Bold.
- Tried and not adopted (docs/review/npl-review.md): giving the families
  outside the common ones one common name, which cut the masks of
  fingerprint.js from 588 to 96 per document and kept every script in pages,
  broke I.K.E.'s own interface, drawn by Qt in the same process: Qt chooses
  its fallback fonts by family name, so Thai and Ethiopic showed empty boxes
  in tabs and menus and Tamil, Hindi and Telugu came in a wider font.

1.1.40 (the owner, after docs/review/fontmask-names/README.md): every font keeps
only its first family name. fontconfig gives a font all the family names it
carries: "Noto Sans CJK JP" and "Noto Sans CJK JP Light", "Noto Sans" and "Noto
Sans Black", "Noto Sans Egyptian Hieroglyphs" and "Noto Sans EgyptHiero". Each
was a name a page could ask for, so fingerprint.js made a mask for it in every
document and frame (Qt lists the first names only: the four second names of
noto-fonts' scripts were findable at Kontrol and Maximum and had no mask). A
weight is still reached by its weight (font-weight), the script by its first
name. 322 masks -> 255 on Arch with noto-fonts, -cjk and -emoji; 30 frames at
Kontrol: -10 % time, -9 % CPU; I.K.E.'s interface draws every script as before.
The rule acts when fontconfig reads the font files, so these fonts get a cache
of their own (cache_dir, about 1.5 MB, made once: about 0.3 s more at the first
start at these levels, and again after the installed fonts change); the system
folders are named again with a salt, so the system's caches, made without the
rule, are not used.

1.1.44 (docs/review/fp-resources-1.1.44/README.md): no page can ask for an
installed family by its name. Each was a name a page could ask for, so it had
a mask in every document and frame, and the masks were most of what the
protection cost at these levels (255 of them: about 9 ms and 1.3 MB for each
document); and a mask never hid a family asked for in bold or italic, nor from
a style sheet's local() or a worker without I.K.E.'s script. Two rules:
- Hidden names (_hide_rules): the scan rule adds a key to the family name of
  the Noto families of a single script, and to the full and PostScript names of
  every font: 128 random bits made once on this computer and kept in the
  configuration file itself, so a page cannot guess the name, while Qt and the
  engine still tell each family from the others and choose a script's font by
  its characters, as before. The families the system's own fontconfig rules
  ask for by name keep theirs (NAMED: Noto Sans, Serif and Sans Mono, the
  emoji, the CJK and the "UI" families; DejaVu, Liberation and the others are
  not Noto).
- Refused requests (_refuse_rules): a page's request for any allowed family
  by its name (a word of REFUSED in it) is turned into one for a name no font
  has, before the system's rules are read. The engine's generic families
  (Arial, Times New Roman, Courier New, Monospace) and its choice of a font by
  the characters of a text do not name a family and work as before; so do Qt's
  requests and the PDF viewer's.
A name nobody can ask for needs no mask: fontcheck.py leaves out the hidden
names, and masks a refused one only if its own measure finds it (2 masks are
left on Arch, the system's alias names "Serif" and "Sans Serif"). A style
sheet's local() loads none of these fonts, and a worker finds none. The key
never reaches a page: it is in no mask, and the list of the local fonts is
refused to every site while names are hidden (webview.py). I.K.E.'s own
interface still finds the hidden families by their plain names, through Qt's
own substitutions (keep_for_interface), which the engine does not read. Not
kept: a rule of the user's own fontconfig file that asks for a hidden family
by name (the script is then drawn by the font fontconfig chooses by its
characters). Without one of the LANDING families installed (no noto-fonts) a
refused request can still be answered by the system's default font when that
is the family asked for: the measure finds it and it keeps its mask.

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
import secrets
import shutil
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
# the start of the file names whose every file is kept (1.1.35)
CORE_FILES = ("DejaVu", "Liberation", "Cantarell", "SourceHan", "wqy-", "NotoSans-", "NotoSerif-", "NotoSansMono-",
              "NotoColorEmoji", "NotoSansCJK", "NotoSerifCJK", "NotoSansMonoCJK")
# the scan rule's salt: a change of the rule needs a new one (the cache is made again)
SALT = "ike-first-name-2"
# 1.1.44: the Noto families that keep their names (the rest are hidden, _hide_rules): by their
# whole name, or by a part of it
NAMED = ("Noto Sans", "Noto Serif", "Noto Sans Mono")
NAMED_PARTS = (" CJK ", " UI", "Emoji")
# 1.1.44: a page's request that holds one of these words is refused (_refuse_rules): a word of
# the name of every allowed family (ALLOWED is the start of their files' names), and the other
# names the engine takes for Liberation (its own list of fonts of the same measures; Arial,
# Times New Roman and Courier New, the engine's generic families, stay)
REFUSED = ("DejaVu", "Liberation", "Noto", "Cantarell", "Source Han", "WenQuanYi", "Arimo", "Cousine", "Tinos")
NO_FONT = "ike-no-such-font"
# the hidden families a refused request goes on to (the first that is installed answers)
LANDING = ("Noto Sans Ethiopic", "Noto Sans Thai", "Noto Sans Devanagari", "Noto Sans Arabic")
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


def _add_key(name, key):
    return ('<edit name="%s" mode="assign_replace"><plus><name>%s</name><string> %s</string></plus></edit>'
            % (name, name, key))


def _hide_rules(key):
    """The scan rules that put `key` in every font's full and PostScript names, and in the
    family name of the Noto families of a single script."""
    tests = ['<test name="family" compare="contains"><string>Noto </string></test>']
    tests += ['<test name="family" compare="not_eq"><string>%s</string></test>' % _xml(n) for n in NAMED]
    tests += ['<test name="family" compare="not_contains"><string>%s</string></test>' % _xml(n) for n in NAMED_PARTS]
    return (['  <match target="scan">%s%s</match>' % (_add_key("fullname", key), _add_key("postscriptname", key)),
             '  <match target="scan">'] + ["    " + line for line in tests + [_add_key("family", key)]] + ["  </match>"])


def _refuse_rules(key):
    """The rules, read before the system's own, that turn a page's request for an allowed family
    by its name into one for a name no font has. The engine takes a font for a name only when
    the font carries that name (or is the first the configuration asks for): the refused request
    goes on to a hidden family, whose name nobody can ask, so fontconfig never answers with the
    family asked for. Only the engine's requests for a page's text are touched, which always say
    "scalable" and a width: Qt's (the interface and its fallback fonts) say neither, and the PDF
    viewer's, which takes whatever font answers for a font a document names without carrying
    it, no width. The system's rules come after and still name these families."""
    landing = "".join("<string>%s</string>" % _xml(name)
                      for name in (NO_FONT,) + tuple("%s %s" % (family, key) for family in LANDING))
    return ['  <match target="pattern"><test name="scalable"><bool>true</bool></test>'
            '<test name="width" compare="more_eq"><int>0</int></test>'
            '<test qual="any" name="family" compare="contains"><string>%s</string></test>'
            '<edit name="family" mode="assign" binding="same">%s</edit></match>' % (_xml(word), landing)
            for word in REFUSED]


def config_text(include, cache_dir, key):
    lines = ['<?xml version="1.0"?>',
             '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">',
             "<!-- Written by I.K.E. at every start at the levels Strict and Maximum",
             "     (ike/fontallow.py): the system's configuration, and only the most common",
             "     font families for the engine. Not read at the other levels. -->",
             "<fontconfig>",
             # I.K.E.'s own cache first (1.1.40): the scan rule below changes what is cached
             "  <cachedir>%s</cachedir>" % _xml(str(cache_dir))]
    lines += _refuse_rules(key)
    lines += ['  <include ignore_missing="no">%s</include>' % _xml(str(include)),
              "  <selectfont>",
              "    <rejectfont>"]
    lines += ["      <glob>/*.%s</glob>" % e for e in EXTENSIONS]
    lines += ["    </rejectfont>", "    <acceptfont>"]
    # only from the system's folders (1.1.34): "*" crosses "/" in fontconfig. The families pages
    # name in full (CORE_FILES); the other Noto families (one per script) only in Regular and Bold
    lines += ["      <glob>%s/*/%s*</glob>" % (_xml(d), _xml(a)) for d in SYSTEM_FONTS for a in CORE_FILES]
    lines += ["      <glob>%s/%s*</glob>" % (_xml(d), _xml(a)) for d in SYSTEM_FONTS for a in CORE_FILES]
    lines += ["      <glob>%s/*/Noto*-%s.*</glob>" % (_xml(d), w) for d in SYSTEM_FONTS for w in ("Regular", "Bold")]
    lines += ["    </acceptfont>", "  </selectfont>"]
    # 1.1.40: each font only under its first family name (FIRST_NAME_ONLY). The system's folders
    # again, with a salt: their caches made without the rule are not used, I.K.E.'s are
    # the key in the salt (1.1.44): the caches made with another key are not used
    lines += ['  <dir salt="%s-%s">%s</dir>' % (SALT, key, _xml(d)) for d in SYSTEM_FONTS]
    lines += ['  <match target="scan"><edit name="family" mode="assign_replace"><name>family</name></edit></match>']
    lines += _hide_rules(key) + ["</fontconfig>", ""]
    return "\n".join(lines)


_KEY_IN_FILE = re.compile(r'<dir salt="%s-([0-9a-f]{32})">' % re.escape(SALT))
_key = ""                 # the key of the names hidden in this process ("" none)


def _key_of(path):
    """The key of the configuration already written at `path`, or a new one."""
    try:
        found = _KEY_IN_FILE.search(Path(path).read_text("utf-8"))
    except (OSError, ValueError):
        found = None
    return found.group(1) if found else secrets.token_bytes(16).hex()


def hiding():
    """True while this process's fonts have hidden names."""
    return bool(_key)


def hidden(family):
    """Is `family` a name with the key, which no page can ask for?"""
    return bool(_key) and str(family).endswith(" " + _key)


def refused(family):
    """Do the rules refuse a page's request for `family` (_refuse_rules)?"""
    name = str(family).lower()
    return bool(_key) and any(word.lower() in name for word in REFUSED)


def plain(family):
    """A hidden family's name without the key (any other name as it is)."""
    return family[:-len(_key) - 1] if hidden(family) else family


def keep_for_interface():
    """I.K.E.'s own interface still reaches a hidden family by its plain name
    (the desktop's interface font, one chosen in "Customize the interface"):
    a substitution inside Qt, which the engine and its pages never read."""
    if not _key:
        return
    from PyQt6.QtGui import QFont, QFontDatabase
    for family in QFontDatabase.families():
        if hidden(family):
            QFont.insertSubstitution(plain(family), family)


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


def apply(level, config_dir, environ=None, dirs=SYSTEM_FONTS, cache_dir=None):
    """At the global levels Strict and Maximum, point fontconfig at I.K.E.'s
    configuration (before Qt or the engine reads it). Returns its path, or
    None when the fonts stay as they are. cache_dir: fontconfig's cache of
    these fonts (I.K.E.'s cache folder; config_dir/fontconfig-cache if not given)."""
    global _key
    environ = os.environ if environ is None else environ
    restore(environ)
    _key = ""
    if level not in ON_LEVELS:
        return None
    include = system_config(environ)
    if include is None or not any_allowed(dirs):
        return None
    path = Path(config_dir) / "fonts-allowed.conf"
    cache = Path(cache_dir) if cache_dir is not None else Path(config_dir) / "fontconfig-cache"
    key = _key_of(path)
    text = config_text(include, cache, key)
    try:
        if not path.is_file() or path.read_text("utf-8") != text:
            shutil.rmtree(cache, ignore_errors=True)      # the caches made under another rule or key
            tmp = path.with_suffix(".tmp")
            tmp.write_text(text, "utf-8")
            os.replace(tmp, path)
        cache.mkdir(parents=True, exist_ok=True)
    except OSError:
        return None
    environ[FROM] = environ.get(ENV, "")
    environ[ENV] = str(path)
    _key = key
    return path
