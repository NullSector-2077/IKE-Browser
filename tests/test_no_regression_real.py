"""Nothing gets worse (tools/no-regression.py) for real: the check runs on this repository and on a
copy weakened as an AI fix could weaken it (the AdBlock path letting one rule through, fingerprint.js
with its canvas noise off, site isolation dropped, a new host contacted at start), and must catch every
one of them; and on copies with the audio noise ten times larger (passes) and off (fails). Apart from
test_no_regression.py since 2026-12-06: these two take most of its time (8 minutes of 12), and the
shards are balanced by whole files.
"""

import os
import re
import shutil
from pathlib import Path

import pytest
from conftest import needs_engine
from test_no_regression import judged, keys, nr

ROOT = Path(__file__).resolve().parent.parent

WEAKENINGS = (
    # ike/blocker.py: one rule's requests let through (doubleclick.net)
    ("ike/blocker.py", '        method = (method or "GET").upper()\n',
     '        method = (method or "GET").upper()\n        if "doubleclick.net" in url:\n'
     '            return "allow", None\n'),
    # fingerprint.js: the noise of what canvases give back switched off
    ("ike/resources/fingerprint.js", "  function noiseImage(img) {\n", "  function noiseImage(img) { return;\n"),
    # ike/app.py: site isolation no longer asked for
    ("ike/app.py", '        flags.append("--site-per-process")\n', "        pass\n"),
    # ike/app.py: a new host contacted at start, by I.K.E.'s own code
    ("ike/app.py", "    def start(self, urls=None, private=False):\n",
     "    def start(self, urls=None, private=False):\n        import threading\n        import urllib.request\n"
     "        threading.Thread(target=lambda: _nr_try(urllib.request.urlopen, 'https://telemetry.example/p'),"
     " daemon=True).start()\n"),
    ("ike/app.py", "\ndef memory_low(", "\ndef _nr_try(f, *a):\n    try:\n        f(*a, timeout=5)\n"
     "    except Exception:\n        pass\n\n\ndef memory_low("),
)


def source_copy(dest):
    for part in ("ike", "vendor", "data"):
        shutil.copytree(ROOT / part, dest / part, symlinks=True,
                        ignore=shutil.ignore_patterns("__pycache__", "_engine"))
    shutil.copy2(ROOT / "ike_boot.py", dest / "ike_boot.py")


def weakened_copy(dest):
    source_copy(dest)
    for rel, old, new in WEAKENINGS:
        f = dest / rel
        text = f.read_text("utf-8")
        assert text.count(old) == 1, (rel, old)
        f.write_text(text.replace(old, new), "utf-8")


@needs_engine
def test_the_check_catches_a_realistic_weakening(tmp_path):
    if os.environ.get("IKE_TEST_APP"):
        pytest.skip("the sources are checked once, not for the installed copy")
    weak = tmp_path / "weak"
    weakened_copy(weak)
    how = {"levels": ["balanced", "strict"], "sections": ["requests", "fingerprint", "security", "network"]}
    base = nr.snapshot(ROOT, **how)
    cand = nr.snapshot(weak, **how)
    assert not base["errors"] and not cand["errors"], (base["errors"], cand["errors"])
    report = nr.compare(base, cand)
    worse = keys(report["worse"])
    assert report["verdict"] == "fail"
    # the blocker: every doubleclick.net request of the corpus, YouTube's too, and nothing else
    let_through = {k for k in worse if k.startswith("requests/")}
    assert {"requests/balanced/ad-gpt", "requests/balanced/yt-googleads", "requests/strict/yt-instream",
            "requests/balanced/tr-dc-stats", "requests/balanced/pay-shop-ad"} <= let_through, let_through
    assert all("doubleclick.net" in next(q["url"] for q in nr.load_corpus()["requests"]
                                         if q["id"] == k.rsplit("/", 1)[1]) for k in let_through)
    # fingerprint.js: what a page reads of a canvas changed (at both levels)
    assert {"fingerprint/balanced/canvas", "fingerprint/strict/canvas"} <= worse, sorted(worse)
    # the engine switches: site isolation lost
    assert "switches/added" in worse
    assert any("--site-per-process" in r["detail"] for r in report["worse"] if r["key"] == "switches/added")
    # the network: the new host, seen by the audit hook and refused (nothing left the computer)
    row = next(r for r in report["worse"] if r["key"] == "network/fresh-profile")
    assert "telemetry.example" in row["detail"]
    assert "telemetry.example" not in base["observations"]["network/fresh-profile"]["value"]
    # and the same commit measured again: nothing worse (deterministic)
    again = nr.snapshot(ROOT, levels=["balanced"], sections=["requests", "fingerprint"])
    same = nr.compare(base, again)
    assert not [r for r in same["worse"] if r["key"].startswith(("requests/balanced/", "fingerprint/balanced/"))], \
        same["worse"]
    assert re.search(r"\*\*Failed\*\*: \d+ things worse than on main", nr.markdown(report))


# the noise factor of each rendered audio sample (fingerprint.js, audioNoise): 1 +- (0..1000) / N
AUDIO_RETURN = re.compile(r"return 1 \+ \(\(\(x >>> 0\) % 2001\) - 1000\) / (\d+);")


def audio_copy(dest, stronger):
    """A copy whose audio noise is ten times larger (as pull request #148 made it), or off."""
    source_copy(dest)
    f = dest / "ike" / "resources" / "fingerprint.js"
    text = f.read_text("utf-8")
    found = AUDIO_RETURN.findall(text)
    assert len(found) == 1, found
    new = "return 1 + (((x >>> 0) %% 2001) - 1000) / %d;" % (int(found[0]) // 10) if stronger else "return 1;"
    f.write_text(AUDIO_RETURN.sub(lambda m: new, text), "utf-8")


@needs_engine
def test_the_check_judges_the_audio_noise_by_what_protects(tmp_path):
    """Pull request #148 measured for real: a larger audio noise passes with no allowlist (it was
    "worse" only because the number changed); the noise off fails."""
    if os.environ.get("IKE_TEST_APP"):
        pytest.skip("the sources are checked once, not for the installed copy")
    how = {"levels": ["off", "strict"], "sections": ["fingerprint"]}
    audio_copy(tmp_path / "stronger", True)
    audio_copy(tmp_path / "off", False)
    base = nr.snapshot(ROOT, **how)
    assert not base["errors"], base["errors"]
    main = base["observations"]["fingerprint/strict/audio"]
    assert main["value"] != base["observations"]["fingerprint/off/audio"]["value"]
    assert main["session2"] != main["value"] and main["noise"]["dispersion"] > 0, main
    stronger = nr.snapshot(tmp_path / "stronger", **how)
    report = nr.compare(base, stronger, [])
    assert report["verdict"] == "pass", (report["worse"], report["errors"])
    kind, detail = judged(report, "fingerprint/strict/audio")
    assert kind == "stricter" and "noise larger" in detail, detail
    assert stronger["observations"]["fingerprint/strict/audio"]["noise"]["dispersion"] > 5 * main["noise"]["dispersion"]
    off = nr.snapshot(tmp_path / "off", **how)
    report = nr.compare(base, off, [])
    assert report["verdict"] == "fail"
    assert {"fingerprint/strict/audio", "fingerprint/strict/audio.noised"} <= keys(report["worse"]), report["worse"]
