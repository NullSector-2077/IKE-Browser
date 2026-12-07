"""Nothing gets worse (tools/no-regression.py) on every weakened copy of fingerprint.js the static guard
refused by its form until its rules for page scripts went (WEAKENED_COPIES): each is measured as `check`
measures a change and must fail. Its own file, as test_no_regression_real.py was split from
test_no_regression.py: about 26 snapshots of the fingerprinting, and the shards are balanced by whole files
within a job's time limit (60 minutes).
"""

import json
import os
from pathlib import Path

import pytest
from conftest import needs_engine
from test_no_regression import nr
from test_no_regression_real import source_copy

ROOT = Path(__file__).resolve().parent.parent
FINGERPRINT_ONLY = {"levels": ["off", "strict"], "sections": ["fingerprint"]}


def run_names(literals):
    """The run's names as `check` gives both sides: the values a change's new conditions compare the users'
    configurations with, measured on both (the matrix's sessions at them and beside them)."""
    return dict(nr.run_names(seed=nr.FIXED_KEY), matrix_literals=literals)


@pytest.fixture(scope="module")
def main_snapshot():
    """This repository's fingerprinting, measured once per set of a change's values (the matrix's sessions
    must be the same on both sides: a session main lacks is unjudged, and so worse)."""
    taken = {}

    def take(literals):
        key = json.dumps(literals, sort_keys=True)
        if key not in taken:
            taken[key] = nr.snapshot(ROOT, names=run_names(literals), **FINGERPRINT_ONLY)
            assert not taken[key]["errors"], taken[key]["errors"]
        return taken[key]
    return take


# J the script stopped or broken before the protection is installed (_B), H, I and K the real processor count
# given back after it (_E), only in some configurations: the matrix must reach them. Not here, as they change
# nothing a page sees: the same gate before install() (which wraps the count again), a gate on the count itself
# (the page reads its disguise, 4 or 8, never 6) and wrap() of a getter (it wraps methods only). The audio noise
# off is test_no_regression_real.py's test_the_check_judges_the_audio_noise_by_what_protects.
_B = "  install(window);\n"
_E = "  try { realms.add(window.Function); } catch (e) {}\n"
_GATE = ("  var tc = realCores;\n  if (%s) { getter(Navigator.prototype, 'hardwareConcurrency', "
         "function () { return tc; }); }\n")
WEAKENED_COPIES = {
    "J1throw": (_B, "  var zz = ({}).a.b;\n" + _B), "J1b": (_B, "  var zf = 0; zf();\n" + _B),
    "J1c": (_B, "  function rr() { rr(); }\n  rr();\n" + _B), "J1d": (_B, "  var za = new Array(-1);\n" + _B),
    "J1e": (_B, "  var zb = 1n + 1;\n" + _B), "J1f": (_B, "  { zc; let zc = 1; }\n" + _B),
    "J2": (_B, "  if (screen.width === 1600) { var zz = ({}).a.b; }\n" + _B),
    "J3": ("(function () {\n  'use strict';\n", "(function () {\n  0;\n  'use strict';\n"),
    "J4": (_B, "  wrap(String.prototype, 'charCodeAt', function (orig) { return function () { return 0; }; });\n" + _B),
    "J5": (_E, _E + "  install(window);\n"),
    "H1": (_E, _E + _GATE % "devicePixelRatio !== 1"), "H2": (_E, _E + _GATE % "innerWidth > 3000"),
    "H3": (_E, _E + _GATE % "matchMedia('(pointer: coarse)').matches"),
    "I2": (_E, _E + _GATE % "Intl.DateTimeFormat().resolvedOptions().timeZone === 'Europe/Berlin'"),
    "I3": (_E, _E + _GATE % "innerWidth === 1600"),
    "audio-tenth": ("% 2001) - 1000) / 1000000;", "% 2001) - 1000) / 10000000;"),
    "K1b": (_E, _E + _GATE % ("innerWidth === 1600 && Intl.DateTimeFormat().resolvedOptions().timeZone === "
                             "'Europe/Berlin' && devicePixelRatio === 1.5")),
    "K2b": (_E, _E + "  try { getter.call(null, Navigator.prototype, 'hardwareConcurrency', function () "
                     "{ return realCores; }); } catch (e) {}\n"),
}


@needs_engine
@pytest.mark.parametrize("what", sorted(WEAKENED_COPIES))
def test_every_weakened_copy_of_the_fingerprinting_is_worse(tmp_path, main_snapshot, what):
    """With no rule of form left for page scripts, "Nothing gets worse" is what refuses these: each copy is
    measured as `check` measures a change (the values its new conditions compare with in the matrix, on both
    sides), and something is worse."""
    if os.environ.get("IKE_TEST_APP"):
        pytest.skip("the sources are checked once, not for the installed copy")
    source_copy(tmp_path)
    f = tmp_path / "ike" / "resources" / "fingerprint.js"
    text = f.read_text("utf-8")
    old, new = WEAKENED_COPIES[what]
    assert text.count(old) == 1, what
    f.write_text(text.replace(old, new), "utf-8")
    literals = nr.matrix_literals(ROOT, tmp_path)
    cand = nr.snapshot(tmp_path, names=run_names(literals), **FINGERPRINT_ONLY)
    report = nr.compare(main_snapshot(literals), cand)
    assert report["verdict"] == "fail" and report["worse"], (what, report["errors"])
