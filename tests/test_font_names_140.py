"""1.1.40 (the owner, after docs/review/fontmask-names/README.md): at Kontrol and
Maximum every font keeps only its first family name (ike/fontallow.py).

fontconfig gave a font every family name it carries ("Noto Sans CJK JP" and
"Noto Sans CJK JP Light", "Noto Sans Egyptian Hieroglyphs" and "Noto Sans
EgyptHiero"): each was a name a page could ask for, fingerprint.js made a mask
for each in every document and frame, and the second names of four scripts of
noto-fonts, which Qt does not list, were findable with no mask at all.
"""

import os
import re
import shutil
import subprocess

import pytest


def _have_noto():
    if not shutil.which("fc-list"):
        pytest.skip("fontconfig's tools are not installed")
    if "Noto Sans" not in subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout:
        pytest.skip("noto-fonts is not installed")


def _families(env):
    out = subprocess.run(["fc-list", ":", "family"], env=env, capture_output=True, text=True, timeout=120).stdout
    return [line.strip() for line in out.splitlines() if line.strip()]


def test_the_file_has_its_own_cache_the_salted_folders_and_the_rule(tmp_path):
    from ike import fontallow
    fonts = tmp_path / "fonts" / "TTF"
    fonts.mkdir(parents=True)
    (fonts / "DejaVuSans.ttf").write_bytes(b"x")
    user = tmp_path / "user.conf"
    user.write_text("<fontconfig/>")
    env = {"FONTCONFIG_FILE": str(user)}
    cache = tmp_path / "cache" / "fontconfig"
    path = fontallow.apply("strict", tmp_path, env, dirs=[str(tmp_path / "fonts")], cache_dir=cache)
    text = path.read_text()
    assert cache.is_dir()
    # I.K.E.'s cache before the system's (the first writable one is written)
    assert text.index("<cachedir>%s</cachedir>" % cache) < text.index("<include")
    for d in fontallow.SYSTEM_FONTS:      # the salt ends with the key of the hidden names (1.1.44)
        assert re.search('<dir salt="%s-[0-9a-f]{32}">%s</dir>' % (fontallow.SALT, d), text)
    assert ('<match target="scan"><edit name="family" mode="assign_replace"><name>family</name></edit></match>'
            in text)
    # without a cache folder given: next to the file, never the user's own
    other = tmp_path / "other"
    other.mkdir()
    p2 = fontallow.apply("maximum", other, dict(env), dirs=[str(tmp_path / "fonts")])
    assert "<cachedir>%s</cachedir>" % (other / "fontconfig-cache") in p2.read_text()


def test_every_font_has_one_name_and_keeps_its_weights_and_scripts(tmp_path):
    _have_noto()
    from ike import fontallow
    base = {k: v for k, v in os.environ.items() if not k.startswith(("FONTCONFIG", "XDG_"))}
    env = dict(base)
    (tmp_path / "cfg").mkdir()
    if fontallow.apply("strict", tmp_path / "cfg", env, cache_dir=tmp_path / "cache") is None:
        pytest.skip("none of the allowed families is installed")
    before = _families(dict(base, FONTCONFIG_FILE=_without_rule(env["FONTCONFIG_FILE"], tmp_path)))
    after = _families(env)
    assert any("," in line for line in before)                # fonts with a second name, before
    assert after and not [line for line in after if "," in line], [x for x in after if "," in x][:5]
    names = set(after)
    assert len(names) < len({n for line in before for n in line.split(",")})
    for gone in ("Noto Sans Black", "Noto Sans CJK JP Light", "Noto Sans EgyptHiero", "DejaVu Sans Condensed"):
        assert gone not in names, gone
    assert "Noto Sans" in names
    # a weight is still reached by its weight: Noto Sans Black's file under "Noto Sans"
    black = subprocess.run(["fc-list", "Noto Sans:weight=210", "file"], env=env, capture_output=True,
                           text=True).stdout
    if subprocess.run(["fc-list", "Noto Sans:weight=210", "file"], env=base, capture_output=True, text=True).stdout:
        assert "NotoSans-Black" in black, black
    # every script found before is still found
    for cp in ("0915", "0e01", "1200", "1780", "0d9a", "1000", "0f40", "13a0", "4e2d", "0628", "13000"):
        if subprocess.run(["fc-list", ":charset=" + cp, "family"], env=base, capture_output=True, text=True).stdout.strip():
            assert subprocess.run(["fc-list", ":charset=" + cp, "family"], env=env, capture_output=True,
                                  text=True).stdout.strip(), cp


def _without_rule(path, tmp_path):
    """I.K.E.'s file as it was before 1.1.40 (the filter only), for the comparison."""
    text = open(path).read()
    keep = [line for line in text.splitlines()
            if "<cachedir>" not in line and "salt=" not in line and 'target="scan"' not in line]
    out = tmp_path / "before.conf"
    out.write_text("\n".join(keep) + "\n")
    return str(out)


MASKS = r'''
def steps(ike, qapp, out):
    import os, subprocess
    from ike import fontcheck
    for _ in range(600):
        if fontcheck.findable() is not None:
            break
        yield 100
    found = fontcheck.findable()
    out["masks"] = None if found is None else [str(n) for n in found]
    lines = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True).stdout.splitlines()
    out["engine"] = sorted({n.strip() for line in lines for n in line.split(",") if n.strip()})
    out["config"] = os.environ.get("FONTCONFIG_FILE", "")
    from ike import fontallow
    out["unaskable"] = [n for n in out["engine"] if fontallow.hidden(n) or fontallow.refused(n)]
    yield 10
'''


@pytest.mark.parametrize("level", ["strict", "maximum"])
def test_every_name_a_page_can_ask_for_has_a_mask(run_ike, level):
    """Every family name the engine can find through I.K.E.'s fontconfig file
    has a mask in fingerprint.js (fontcheck.findable), but the ones every
    system answers to (fontcheck.KEPT) and, since 1.1.44, the ones no page
    can ask for: hidden behind this computer's key, or refused by fontconfig
    (tests/test_font_hidden_names.py asks for them as a page would). Before 1.1.40 the second names of four
    of noto-fonts' scripts (Noto Sans EgyptHiero, ImpAramaic, InsPahlavi,
    PsaPahlavi) had none: Qt lists only the first name."""
    _have_noto()
    from ike import fontcheck
    out = run_ike(MASKS, settings={"shield_level": level}, timeout=120)
    assert out["config"].endswith("fonts-allowed.conf"), out["config"]
    assert out["masks"] is not None, "the font check gave no answer"
    masked = {n.lower() for n in out["masks"]}
    missing = [n for n in out["engine"] if n.lower() not in masked and n.lower() not in fontcheck.KEPT
               and n not in out["unaskable"]]
    assert not missing, missing[:10]
