"""uBlock Origin and Dark Reader only from a published release (the owner's security plan, point 4,
2026-11-30): tools/check-components.py clones their newest tag like 1.2.3 or v1.2.3, never the head of
a branch; a beta, a release candidate or an npm_ tag is no release; with no release nothing is taken."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_components", ROOT / "tools" / "check-components.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)

REMOTE = """\
aaa\trefs/tags/1.9.8
bbb\trefs/tags/1.62.0
ccc\trefs/tags/1.77.4
ddd\trefs/tags/1.78.0b3
eee\trefs/tags/1.78.0rc1
fff\trefs/tags/npm_0.1.11
ggg\trefs/tags/v4.9.135
"""


def test_the_newest_release_is_the_highest_stable_tag(monkeypatch):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return REMOTE if cmd[:2] == ["git", "ls-remote"] else ""
    monkeypatch.setattr(cc, "run", run)
    assert cc.newest_tag(cc.UBO_GIT) == "v4.9.135"          # v4.9.135 > 1.77.4; never 1.78.0b3 or an rc
    monkeypatch.setattr(cc, "run", lambda cmd, **kw: REMOTE.replace("ggg\trefs/tags/v4.9.135\n", "")
                        if cmd[:2] == ["git", "ls-remote"] else calls.append(cmd) or "")
    cc.clone(cc.UBO_GIT, Path("/tmp/x"))
    assert calls[-1][:7] == ["git", "clone", "--quiet", "--depth", "1", "--branch", "1.77.4"]
    cc.clone("https://github.com/someone/else", Path("/tmp/y"))        # another component: as before
    assert "--branch" not in calls[-1]


def test_no_release_means_nothing_is_taken(monkeypatch):
    monkeypatch.setattr(cc, "run", lambda cmd, **kw: "aaa\trefs/tags/1.78.0b3\nbbb\trefs/tags/nightly\n")
    with pytest.raises(cc.SourceUnreachable, match="no published release"):
        cc.clone(cc.DARKREADER_GIT, Path("/tmp/z"))
    assert set(cc.RELEASES_ONLY) == {cc.UBO_GIT, cc.DARKREADER_GIT}
