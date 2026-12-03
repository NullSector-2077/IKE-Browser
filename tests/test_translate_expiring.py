"""The Translation Engine's files of a version not signed yet are kept only as GitHub's artifacts (90 days at most):
AUTOMAT builds them again before they expire (the owner's request of 2026-12-03, tools/translate-update.py
expiring); a rebuild that does not give the same files is said, never looped."""

import datetime as dt
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("translate_expiring", ROOT / "tools" / "translate-update.py")
tu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tu)

BASE = "https://github.com/NullSector-2077/IKE-Browser/releases/download/"
CATALOG = {"runtime": {"cp314": {"url": BASE + "v1.1.42/rt-cp314.zip", "sha256": "a" * 64, "size": 10}},
           "models": [{"files": [{"url": BASE + "v1.1.41/m-en-it.zip", "sha256": "b" * 64, "size": 20},
                                 {"url": BASE + "v1.1.42/m-en-de.zip", "sha256": "c" * 64, "size": 30}]}]}


def test_only_the_files_of_a_version_not_signed_yet_are_watched():
    wanted = tu.pending_files(CATALOG, {"v1.1.42"})
    assert sorted(wanted) == ["m-en-de.zip", "rt-cp314.zip"]


def test_a_file_whose_newest_artifact_expires_soon_or_is_gone_is_built_again():
    now = dt.datetime(2026, 12, 3, tzinfo=dt.timezone.utc)
    wanted = tu.pending_files(CATALOG, {"v1.1.42"})
    kept = [("2026-12-10T00:00:00Z", {"rt-cp314.zip": ("a" * 64, 10), "m-en-de.zip": ("c" * 64, 30)}),
            ("2027-02-20T00:00:00Z", {"m-en-de.zip": ("c" * 64, 30)}),
            ("2027-02-20T00:00:00Z", {"rt-cp314.zip": ("x" * 64, 10)})]          # another build: not the same file
    assert tu.expiring(wanted, kept, now) == {"rt-cp314.zip": "2026-12-10"}
    assert tu.expiring(wanted, [], now) == {"m-en-de.zip": "none", "rt-cp314.zip": "none"}
    assert tu.expiring(wanted, kept, now, days=1) == {}


def test_the_daily_check_asks_and_never_publishes():
    daily = (ROOT / ".github" / "workflows" / "daily-check.yml").read_text()
    assert "translate-update.py expiring --rebuild" in daily
    text = (ROOT / "tools" / "translate-update.py").read_text()
    assert "REBUILD_EVERY_DAYS" in text and "not byte-identical" in text
    assert "release upload" not in text and "release delete" not in text and "release create" not in text
