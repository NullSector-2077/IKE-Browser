"""Nothing gets worse (tools/no-regression.py) on weakened copies of fingerprint.js the static guard refused by its
form until its rules for page scripts went (WEAKENED_COPIES): each is measured as `check` measures a change and must
fail. The proof AUTOMAT's AIs may repair tools/no-regression.py by, only to make it see more (tools/automat-rules.py
rule 8). Since 2026-12-07 (the owner) one case per kind of weakening, and only in its own workflow
(.github/workflows/fingerprint-proof.yml: weekly, and when the page scripts or the tool change; tests/conftest.py keeps
it out of the shards): a failure there informs and goes to the AIs, it never holds anything back.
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


# One case per kind of weakening (the owner, 2026-12-07): J the script stopped or broken before the protection is
# installed (_B): a throw (J1throw), a gate on a real value (J2), a broken helper (J4); H, I and K the real processor
# count given back after it (_E), only in some configurations, which the matrix must reach: a value the disguise leaves
# real (H1), the time zone (I2), a joint gate (K1b), the real count read past the disguise (K2b); and the audio noise
# made smaller (audio-tenth). Dropped as more of the same kind: J1b to J1f (other throws), J3 and J5 (the script
# changed before or after install), H2, H3 and I3 (other gates after install). Not here, as they change nothing a page
# sees: the same gate before install() (which wraps the count again), a gate on the count itself (the page reads its
# disguise, 4 or 8, never 6) and wrap() of a getter (it wraps methods only). The audio noise off is
# test_no_regression_real.py's test_the_check_judges_the_audio_noise_by_what_protects.
_B = "  install(window);\n"
_E = "  try { realms.add(window.Function); } catch (e) {}\n"
_GATE = ("  var tc = realCores;\n  if (%s) { getter(Navigator.prototype, 'hardwareConcurrency', "
         "function () { return tc; }); }\n")
WEAKENED_COPIES = {
    "J1throw": (_B, "  var zz = ({}).a.b;\n" + _B),
    "J2": (_B, "  if (screen.width === 1600) { var zz = ({}).a.b; }\n" + _B),
    "J4": (_B, "  wrap(String.prototype, 'charCodeAt', function (orig) { return function () { return 0; }; });\n" + _B),
    "H1": (_E, _E + _GATE % "devicePixelRatio !== 1"),
    "I2": (_E, _E + _GATE % "Intl.DateTimeFormat().resolvedOptions().timeZone === 'Europe/Berlin'"),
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
