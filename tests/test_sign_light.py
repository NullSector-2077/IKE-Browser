"""The traffic light of the signing notice (the owner's security plan, point 1, 2026-11-30;
tools/sign-light.py): red for a new host, a new download, key, password or signing code touched and a
protection weaker; yellow for reserved files with who asked, and for what could not be measured;
green otherwise. Programs decide, never an AI; the title (the mail's subject) says it."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / ".github" / "workflows"


def load(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sl = load("sign-light")
notice = load("release-notice")
CLEAN = {"verdict": "pass", "errors": [], "worse": [], "evidence": [], "accepted": []}


def _git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True,
                   capture_output=True)


def _repo(tmp_path, files):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _write(repo, files)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "release")
    _git(repo, "tag", "v1.0.0")
    return repo


def _write(repo, files):
    for path, text in files.items():
        f = repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)


def _merge(repo, number, files):
    """A change merged as GitHub merges a pull request (a merge commit on the first parent)."""
    _git(repo, "checkout", "-q", "-b", "pr%d" % number)
    _write(repo, files)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "change")
    _git(repo, "checkout", "-q", "-")
    _git(repo, "merge", "-q", "--no-ff", "-m", "Merge pull request #%d from o/pr%d" % (number, number),
         "pr%d" % number)


BASE = {
    "ike/app.py": 'HOME = "https://ike.example.com/"\nUPDATES = "https://github.com/o/r/releases"\n',
    "ike/menus.py": "MENU = 1\n",
    "ike/updater.py": "def verify_signature():\n    return True\n",
    "PKGBUILD": "pkgver=1.0.0\npkgrel=1\nbuild() {\n  true\n}\n",
    "ike/__init__.py": '__version__ = "1.0.0"\n__min_system__ = "6.8"\n',
    "components.json": json.dumps({"components": {"lists": {"upstream": {"git": "https://github.com/a/b"}}}}),
    "ike-adblock/Cargo.lock": 'name = "adblock"\nversion = "1"\n',
    "docs/README.md": "x\n",
}


def _levels(found):
    return sorted({f["level"] for f in found})


def test_an_ordinary_release_is_green(tmp_path):
    repo = _repo(tmp_path, BASE)
    _merge(repo, 5, {"ike/menus.py": "MENU = 2\n", "PKGBUILD": BASE["PKGBUILD"].replace("1.0.0", "1.0.1"),
                     "ike/__init__.py": BASE["ike/__init__.py"].replace('"1.0.0"', '"1.0.1"'),
                     # a host the release already had, and a page that is not remote, are no news
                     "ike/newtab.py": 'A = "https://github.com/o/r"\nB = "http://localhost:8080/"\n'})
    found = sl.static_findings(repo, "v1.0.0", "HEAD") + sl.report_findings(CLEAN)
    assert found == []
    assert sl.light(found) == "green"
    assert sl.title("1.0.1", found).startswith("🟢 LA RELEASE E' PRONTA DA FIRMARE: I.K.E. 1.0.1")
    assert any("[!TIP]" in line for line in sl.banner(found))


@pytest.mark.parametrize("files, words", [
    ({"ike/menus.py": 'URL = "https://collect.tracker.net/hit"\n'}, "collect.tracker.net"),       # a new host
    ({"ike/resources/page.js": 'fetch("wss://feed.other.org/x")\n'}, "feed.other.org"),            # page script
    ({"ike/updater.py": "def verify_signature():\n    return False\n"}, "ike/updater.py"),         # signing code
    ({"data/release.pub": "key\n"}, "un file di chiave"),                                          # a key
    ({"ike/passwords.py": "VAULT = 1\n"}, "password"),                                             # passwords
    ({"tools/publish.py": "x = 1\n"}, "firma e pubblica"),                                         # the signing tool
    ({"components.json": json.dumps({"components": {"lists": {"upstream": {"git": "https://github.com/a/b"}},
                                                    "new": {"upstream": {"git": "https://evil.org/x"}}}})},
     "componente nuovo"),                                                                          # a new download
    ({"components.json": json.dumps({"components": {"lists": {"upstream": {"git": "https://github.com/z/b"}}}})},
     "posto diverso"),                                                                             # moved upstream
    ({"PKGBUILD": BASE["PKGBUILD"] + "source=('https://github.com/o/r/archive/x.tar.gz')\n"}, "PKGBUILD"),
    ({"ike-adblock/Cargo.lock": 'name = "adblock"\nversion = "1"\nname = "sneaky"\nversion = "1"\n'}, "sneaky"),
])
def test_what_makes_the_light_red(tmp_path, files, words):
    repo = _repo(tmp_path, BASE)
    _merge(repo, 9, files)
    found = sl.static_findings(repo, "v1.0.0", "HEAD")
    assert sl.light(found) == "red", found
    assert any(words in f["text"] for f in found if f["level"] == "red"), found
    title = sl.title("1.0.1", found)
    assert title.startswith("🔴 NON FIRMARE LA 1.0.1: ") and title == title.upper()        # capitals, red dot first
    banner = "\n".join(sl.banner(found))
    assert banner.startswith("> [!CAUTION]") and "NON FIRMARE" in banner                    # GitHub's red box


def test_the_recipe_beyond_its_version_is_yellow_with_its_pull_request(tmp_path):
    repo = _repo(tmp_path, BASE)
    _merge(repo, 12, {"PKGBUILD": BASE["PKGBUILD"].replace("1.0.0", "1.0.1").replace(
        "  true\n", "  python -m compileall -q .\n")})
    _merge(repo, 13, {"ike/__init__.py": '__version__ = "1.0.1"\n__min_system__ = "6.9"\n'})
    found = sl.static_findings(repo, "v1.0.0", "HEAD")
    assert _levels(found) == ["yellow"]
    assert any("`PKGBUILD`" in f["text"] and "#12" in f["text"] for f in found), found
    assert any("`ike/__init__.py`" in f["text"] and "#13" in f["text"] for f in found), found


def test_what_nothing_gets_worse_found_against_the_release():
    rows = dict(CLEAN, verdict="fail", worse=[{"key": "fingerprint/canvas", "detail": "the real value"}],
                evidence=[{"key": "network/hosts", "section": "network", "passed_by": "registry",
                           "detail": "new.example.org"}],
                accepted=[{"key": "blocking/x", "why": "the owner's choice"}])
    found = sl.report_findings(rows)
    texts = " ".join(f["text"] for f in found)
    assert "fingerprint/canvas" in texts and "contatta da solo" in texts and "accettata da una persona" in texts
    assert [f["level"] for f in found] == ["red", "red", "yellow"]
    # not measured, or not complete: never green
    assert _levels(sl.report_findings(None)) == ["yellow"]
    assert _levels(sl.report_findings(dict(CLEAN, errors=["main, network: timeout"]))) == ["yellow"]
    assert sl.read_report("/nonexistent/report.json") is None


def test_reserved_files_say_who_asked_and_when():
    change = {"n": 288, "title": "1.1.37", "tier_b": [".github/workflows/arch.yml"], "asked": "il proprietario",
              "opened_by": "someone", "merged_at": "2026-11-30T23:00:00Z"}
    found = sl.change_findings([change, {"n": 3, "tier_b": []}])
    assert len(found) == 1 and found[0]["level"] == "yellow"
    assert "Chi l'ha chiesta: il proprietario" in found[0]["text"] and "2026-11-30" in found[0]["text"]
    assert "non scritto nella PR" in sl.change_findings([dict(change, asked="")])[0]["text"]
    assert notice.ASKED.search("Testo\n\n**Chiesto da:** il proprietario, 30-11-2026\n").group(1) == \
        "il proprietario, 30-11-2026"


def test_a_part_that_cannot_be_read_is_yellow(tmp_path):
    repo = _repo(tmp_path, BASE)
    assert _levels(sl.decide(repo, "", "HEAD", None)) == ["yellow"]                 # no published release
    assert _levels(sl.decide(repo, "v9.9.9", "HEAD", None)) == ["yellow"]           # a tag git does not have


def test_the_notice_starts_with_the_light(tmp_path):
    found = [sl.finding("red", "Toccato `tools/publish.py`: il programma che firma e pubblica.")]
    text = notice.body("1.1.38", "o/r", "o", {"changes": [], "pending": [], "unread": []}, found)
    lines = text.splitlines()
    assert lines[0] == "**🔴 NON FIRMARE LA 1.1.38: TOCCATO TOOLS/PUBLISH.PY: IL PROGRAMMA CHE FIRMA E PUBBLICA**"
    assert lines[2] == "> [!CAUTION]" and sl.RULE in text
    assert text.rstrip().endswith("<!-- release-ready: 1.1.38 -->")
    # without a light the notice is as before
    assert notice.body("1.1.38", "o/r", "o", {}).startswith( "**LA RELEASE E' PRONTA DA FIRMARE: I.K.E. 1.1.38**")


def test_the_workflows_carry_the_light():
    rr = (WORKFLOWS / "release-ready.yml").read_text()
    # the measure: main's tool, the release as the base, main as the candidate, before the notice
    assert "tools/no-regression.py check --base-repo \"$where\" --candidate-repo ." in rr
    assert rr.index("\n  measure:\n") < rr.index("\n  tell:\n") and "needs: measure" in rr
    assert '--repo-dir . --report "$RUNNER_TEMP/sign-light/report.json"' in rr and "--title-out" in rr
    assert 'contains(\\"FIRMARE\\")' in rr                     # a notice whose title has a dot is still found
    af = (WORKFLOWS / "autofix.yml").read_text()
    assert 'title="🔴 SICUREZZA: UN PROBLEMA SENZA UNA CORREZIONE SICURA ($WORKFLOW)"' in af
    assert 'echo "> [!CAUTION]"' in af
