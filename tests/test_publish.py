"""tools/publish.py, the owner's one command to sign and publish (no network).

The versions read from ike/__init__.py and the PKGBUILD, the package name with
its pkgrel (1.1.10-3, not always -1), the release notes taken from CHANGELOG.md,
the state of the "tests" check on GitHub, and the read-back of the published
files with a real Ed25519 key: a wrong signature, version or hash stops it.
"""

import base64
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
cryptography = pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat  # noqa: E402


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


publish = load("publish", ROOT / "tools" / "publish.py")
make_release = load("make_release", ROOT / "tools" / "make-release.py")


def test_versions_of_this_repository_agree():
    version, pkgver, pkgrel = publish.versions(ROOT)
    assert version == pkgver and pkgrel.isdigit()


def test_package_name_keeps_the_pkgrel():
    assert publish.package_name("1.1.10", "3") == "ike-browser-1.1.10-3-x86_64.pkg.tar.zst"


def test_release_notes_are_the_version_section():
    log = "# Changelog\n\n## 1.1.11\n\n- Fix A.\n- Fix B.\n\n## 1.1.10\n\n- Old.\n"
    assert publish.release_notes(log, "1.1.11") == "- Fix A.\n- Fix B.\n"
    assert publish.release_notes(log, "1.1.10") == "- Old.\n"
    with pytest.raises(publish.Stop):
        publish.release_notes(log, "1.1.12")
    with pytest.raises(publish.Stop):
        publish.release_notes("# Changelog\n\n## 1.1.12\n\n## 1.1.11\n- x\n", "1.1.12")
    # the real CHANGELOG has a section for the current version
    version = publish.versions(ROOT)[0]
    assert publish.release_notes((ROOT / "CHANGELOG.md").read_text("utf-8"), version).strip()


@pytest.mark.parametrize("runs,state", [
    ([{"name": "tests", "status": "completed", "conclusion": "success"}], "ok"),
    ([{"name": "tests", "status": "completed", "conclusion": "failure", "completed_at": "2026-11-29T10:00:00Z"},
      {"name": "tests", "status": "completed", "conclusion": "success", "completed_at": "2026-11-29T11:00:00Z"}], "ok"),
    ([{"name": "tests", "status": "in_progress", "conclusion": None}], "running"),
    ([{"name": "tests", "status": "completed", "conclusion": "failure"}], "failed"),
    ([{"name": "tests", "status": "completed", "conclusion": "cancelled"}], "failed"),
    ([{"name": "build", "status": "completed", "conclusion": "success"}], "missing"),
    ([], "missing"),
])
def test_state_of_the_tests_on_github(runs, state):
    assert publish.tests_passed(runs) == state


def test_published_files_are_read_back(tmp_path):
    key = Ed25519PrivateKey.generate()
    pub = base64.b64encode(key.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)).decode()
    payload = b"the ike folder"
    manifest = (json.dumps({"version": "1.1.11", "payload": "ike-1.1.11.tar.gz",
                            "sha256": hashlib.sha256(payload).hexdigest()}) + "\n").encode()
    sig = base64.b64encode(key.sign(manifest)).decode()
    publish.check_published(manifest, sig + "\n", payload, "1.1.11", pub, make_release.verify)

    with pytest.raises(publish.Stop, match="firma"):
        publish.check_published(manifest.replace(b"1.1.11", b"1.1.12"), sig, payload, "1.1.11",
                                pub, make_release.verify)
    with pytest.raises(publish.Stop, match="versione"):
        publish.check_published(manifest, sig, payload, "1.1.12", pub, make_release.verify)
    with pytest.raises(publish.Stop, match="hash"):
        publish.check_published(manifest, sig, b"something else", "1.1.11", pub, make_release.verify)
    other = base64.b64encode(Ed25519PrivateKey.generate().public_key().public_bytes(
        Encoding.Raw, PublicFormat.Raw)).decode()
    with pytest.raises(publish.Stop, match="firma"):
        publish.check_published(manifest, sig, payload, "1.1.11", other, make_release.verify)


def test_nothing_secret_and_no_force():
    text = (ROOT / "tools" / "publish.py").read_text("utf-8")
    assert "--force" not in text and "push" not in text       # it never writes to the repository
    assert "--target" in text and "--dry-run" in text
    # the private key is only handed to make-release.py, never read here
    assert "load_key" not in text and "read_bytes" not in text


def test_each_check_is_asked_by_its_name():
    """1.1.23: a commit of main carried 112 checks; the first 100 held no "tests", and the
    publication stopped with "not started" although the tests had passed. Each check is now
    asked by its own name."""
    path = publish.check_runs_path("a" * 40, "tests")
    assert "check_name=tests" in path and "/commits/" + "a" * 40 + "/check-runs" in path
    assert "check_name=sandbox" in publish.check_runs_path("a" * 40, "sandbox")
    src = (publish.ROOT / "tools" / "publish.py").read_text("utf-8")
    assert "check-runs?per_page=100\" % (REPO, sha)" not in src


def _engine_catalog(tag):
    base = "https://github.com/NullSector-2077/IKE-Browser/releases/download/"
    return {
        "runtime": {"cp314": {"url": base + tag + "/runtime.zip", "sha256": "a" * 64, "size": 3}},
        "models": [{"files": [{"url": base + tag + "/en-it.model.bin", "sha256": "b" * 64, "size": 4},
                              {"url": base + "v1.1.0/old.model.bin", "sha256": "c" * 64, "size": 5}]}],
    }


def test_translation_engine_files_of_this_release_only():
    """Only the files the catalog places in this release are taken and published; the ones of an
    earlier release stay where they are."""
    wanted = publish.engine_items(_engine_catalog("v1.1.41"), "v1.1.41")
    assert wanted == {"runtime.zip": ("a" * 64, 3), "en-it.model.bin": ("b" * 64, 4)}
    assert publish.engine_items(_engine_catalog("v1.1.41"), "v1.1.42") == {}
    bad = _engine_catalog("v1.1.41")
    bad["runtime"]["cp314"]["url"] += "/../x"
    with pytest.raises(publish.Stop, match="non valido"):
        publish.engine_items(bad, "v1.1.41")
    # one model serving several languages (en-zls: Bosnian, Croatian...): each entry names its files
    shared = _engine_catalog("v1.1.41")
    shared["models"].append({"files": [dict(shared["models"][0]["files"][0])]})
    assert publish.engine_items(shared, "v1.1.41") == wanted
    shared["models"][1]["files"][0]["sha256"] = "d" * 64          # the same name, another file
    with pytest.raises(publish.Stop, match="non valido"):
        publish.engine_items(shared, "v1.1.41")


def test_translation_engine_files_are_checked(tmp_path):
    good = tmp_path / "en-it.model.bin"
    good.write_bytes(b"data")
    wanted = {"en-it.model.bin": (hashlib.sha256(b"data").hexdigest(), 4)}
    assert publish.check_engine_files(tmp_path, wanted) == [good]
    good.write_bytes(b"dat4")                                     # same size, other content
    with pytest.raises(publish.Stop, match="en-it.model.bin"):
        publish.check_engine_files(tmp_path, wanted)
    with pytest.raises(publish.Stop, match="runtime.zip"):
        publish.check_engine_files(tmp_path, {"runtime.zip": ("a" * 64, 3)})
    publish.check_engine_published({"en-it.model.bin": 4, "stable.json": 9}, wanted)
    with pytest.raises(publish.Stop, match="en-it.model.bin"):
        publish.check_engine_published({"en-it.model.bin": 3}, wanted)


def test_the_bundled_translation_catalog_is_published_with_a_version():
    """Every file the bundled catalog names is in a version's own release (vX.Y.Z): publish.py
    uploads it with the version that first names it."""
    catalog = json.loads((ROOT / "ike" / "resources" / "translate-catalog.json").read_text("utf-8"))
    version = publish.versions(ROOT)[0]
    urls = [i["url"] for i in catalog["runtime"].values()] + [
        f["url"] for m in catalog["models"] for f in m["files"]]
    assert urls and all("/releases/download/v" in url for url in urls)
    tags = {url.split("/releases/download/")[1].split("/")[0] for url in urls}
    assert all(tuple(map(int, t[1:].split("."))) <= tuple(map(int, version.split("."))) for t in tags)
    if "v" + version in tags:
        assert publish.engine_items(catalog, "v" + version)


def test_translation_engine_files_do_not_stay_on_the_owners_computer():
    """The engine's files (hundreds of MB) only pass through the owner's computer: removed when the
    publication ends, published, dry run or stopped."""
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert "    finally:\n        shutil.rmtree(engine_work, ignore_errors=True)" in body
    assert body.index("try:") < body.index("translator = engine_files(") < body.index("finally:")


def test_nothing_of_a_signature_stays_on_the_owners_computer(tmp_path):
    """The owner's request of 2026-12-03: makepkg's folders, every package, the signed files, the notes, the
    translation engine's files and the build's Rust downloads go, of this version and of earlier ones; what
    these tools do not make stays."""
    made = ["src/target/release/libike_adblock.so", "pkg/ike-browser/usr/bin/ike-browser",
            "ike-browser-1.1.41-1-x86_64.pkg.tar.zst", "ike-browser-1.1.42-1-x86_64.pkg.tar.zst",
            "dist/release-1.1.41/stable.json", "dist/release-1.1.42/stable.json.sig", "dist/notes-1.1.42.md",
            "dist/translate-engine-1.1.42/files/en-it-base-1.model.bin", "dist/build-1.1.42/cargo/registry/x"]
    kept = ["ike/__init__.py", "PKGBUILD", "tools/publish.py"]
    for name in made + kept:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    publish.tidy(tmp_path)
    assert not any((tmp_path / name).exists() for name in made)
    assert not (tmp_path / "dist").exists()
    assert all((tmp_path / name).exists() for name in kept)
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "mine.txt").write_text("x")             # not the tools': it stays, and its folder
    publish.tidy(tmp_path)
    assert (tmp_path / "dist" / "mine.txt").exists()
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert body.index("finally:") < body.index("        tidy()")
    assert '"CARGO_HOME": str(ROOT / "dist" / ("build-" + version) / "cargo")' in body


def test_translation_engine_files_come_from_several_runs_each_checked():
    """AUTOMAT builds only what changed (tools/translate-update.py): one release's files may come from the first
    build and from later candidates; a file is taken from a run only when that run's catalog names it with the
    hash and size of the catalog of this commit."""
    missing = {"a.bin": ("a" * 64, 1), "b.bin": ("b" * 64, 2)}
    assert publish.engine_useful(missing, {"a.bin": ("a" * 64, 1), "b.bin": ("c" * 64, 2)}) == ["a.bin"]
    assert publish.engine_useful(missing, {}) == []
    assert set(publish.ENGINE_WORKFLOWS) == {"translate-engine.yml", "daily-maintenance.yml"}


def test_the_catalogs_older_files_must_be_on_their_releases():
    """A file the catalog keeps from an earlier version is looked for on that version's release before
    anything is published."""
    catalog = _engine_catalog("v1.1.41")
    catalog["models"].append({"files": [{"url": "https://github.com/%s/releases/download/v1.1.42/x.bin"
                                                % publish.REPO, "sha256": "e" * 64, "size": 5}]})
    old = {"v1.1.0": {"old.model.bin": ("c" * 64, 5)}}
    assert publish.engine_older(catalog, "v1.1.42") == dict(old, **{"v1.1.41": publish.engine_items(catalog, "v1.1.41")})
    assert publish.engine_older(catalog, "v1.1.41") == dict(old, **{"v1.1.42": {"x.bin": ("e" * 64, 5)}})
    with pytest.raises(publish.Stop, match="v1.1.41 mancano"):
        publish.check_engine_published({}, publish.engine_items(catalog, "v1.1.41"), "v1.1.41")
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert body.index("engine_older(catalog, tag)") < body.index('"gh", "release", "create"')


RESERVED_TOOL, RESERVED_FLOW = "tools/automerge.py", ".github/workflows/daily-check.yml"


def _github(ready_reviewers=("Z.AI", "OpenRouter"), part=RESERVED_TOOL):
    """GitHub as tools/publish.py reads it with the owner's gh: four open reserved repairs (rule 11) of this part, #5
    ready, #6 with one reviewer, #7 without the label, #8 with a check failed; a workflow's repair kept as data (its
    proposal: the file with one line more); every call recorded, with what it sent."""
    rv = load("ai_review_for_publish", ROOT / "tools" / "ai-review.py")
    rules = load("rules_for_publish", ROOT / "tools" / "automat-rules.py")
    branch = rules.reserved_branch(part)
    message = 'autofix: attempt 1 after a failure of "x"\n\nChain: AUTOMAT\'s simple chain (round 1)\n%s\nAuthor: Groq / m\n'
    prs = [{"number": n, "title": "Reserved repair", "draft": n == 5, "labels": [] if n == 7 else [
        {"name": "automat-reserved"}], "head": {"ref": branch, "sha": str(n) * 40, "repo": {"full_name": publish.REPO}}}
        for n in (5, 6, 7, 8)]
    checks = [{"name": c, "status": "completed", "conclusion": "success"} for c in ("tests", "sandbox",
                                                                                     "rust-advisories", "Arch Linux")]

    def review(n, who):
        return {"user": {"login": rv.BOT}, "body": rv.comment_text({
            "sha": str(n) * 40, "pr": n, "verdict": "approve", "author": "Groq", "why": "", "reviews": [
                {"provider": p, "model": "m", "verdict": "approve", "reasons": []} for p in who]})}
    proposed = (ROOT / part).read_text("utf-8") + "# repaired\n"
    answers = {"pulls?state=open": prs, "contents/%s?ref=%s" % (rules.reserved_proposal(part), "5" * 40): {
        "content": base64.encodebytes(proposed.encode()).decode()}, "git/commits/" + "5" * 40: {"tree": {"sha": "t" * 40}}}
    for n in (5, 6, 7, 8):
        answers["commits/%s/check-runs" % (str(n) * 40)] = {"check_runs": checks if n != 8 else [
            dict(checks[0], conclusion="failure")] + checks[1:]}
        answers["pulls/%d/commits" % n] = [{"commit": {"message": message % rules.reserved_line(part, "it failed")}}]
        answers["issues/%d/comments" % n] = [review(n, ready_reviewers if n != 6 else ("Z.AI",))]
        answers["pulls/%d/files" % n] = [{"filename": rules.reserved_file(part), "additions": 2, "deletions": 1}]
    calls = []

    def run(cmd, capture=True, check=True, cwd=None, stdin=None):
        calls.append(cmd + ([json.loads(stdin)] if stdin else []))
        if cmd[:2] == ["gh", "api"] and len(cmd) == 3:
            return json.dumps(next(v for k, v in answers.items() if k in cmd[2]))
        if "--input" in cmd:
            return json.dumps({"sha": "e" * 40 if cmd[4].endswith("/trees") else "f" * 40})
        return "diff --git a/%s b/%s" % (part, part) if cmd[:3] == ["gh", "pr", "diff"] else ""
    return run, calls


@pytest.mark.parametrize("answer, dry_run, merged, part", [
    ("s", False, [5], RESERVED_TOOL), ("sì", False, [5], RESERVED_TOOL), ("N", False, [], RESERVED_TOOL),
    ("", False, [], RESERVED_TOOL), ("s", True, [], RESERVED_TOOL),
    ("s", False, [5], RESERVED_FLOW), ("N", False, [], RESERVED_FLOW), ("s", True, [], RESERVED_FLOW)])
def test_a_ready_reserved_repair_is_merged_only_on_the_owners_yes(monkeypatch, capsys, answer, dry_run, merged, part):
    """Rule 11 (the owner, 2026-12-07): before signing, only the reserved repairs that are ready (every check green,
    two reviewers) are shown, their diffstat and diff, and merged through GitHub's API on a yes, at exactly the
    commit shown; a no, or a dry run, leaves them open. A workflow's repair, kept as data on its branch, is shown as
    the change of its file and, on a yes, put in that file's place in one commit on exactly the commit shown (the
    proposal removed), the merge pinned to that commit."""
    run, calls = _github(part=part)
    monkeypatch.setattr(publish, "run", run)
    asked = []
    assert publish.reserved_repairs(dry_run, ask=lambda q: asked.append(q) or answer) == merged
    out = capsys.readouterr().out
    assert len(asked) == 1 and "#5" in asked[0] and "+2 -1" in out
    flow = part == RESERVED_FLOW
    # in capitals, what an AI changed (the owner, 2026-12-07: "avvisi chiari scritti in stampatello")
    assert "UN'AI HA CAMBIATO %s RISERVATO: #5 ASPETTA IL TUO SÌ" % ("UN WORKFLOW" if flow else "UNO STRUMENTO") in out
    assert [c[3] for c in calls if c[:3] == ["gh", "pr", "diff"]] == ([] if flow else ["5"])
    assert ("+++ b/%s" % part in out and "+# repaired" in out) == flow                  # its file's change
    sent = [c for c in calls if "--input" in c]
    if flow and merged:
        data = "%s/.github__workflows__daily-check.yml" % ".automat/reserved/workflow-daily-check"
        assert sent[0][-1]["base_tree"] == "t" * 40 and sent[0][-1]["tree"] == [
            {"path": part, "mode": "100644", "type": "blob", "content": (ROOT / part).read_text() + "# repaired\n"},
            {"path": data, "mode": "100644", "type": "blob", "sha": None}]
        assert sent[1][-1]["parents"] == ["5" * 40] and sent[1][-1]["tree"] == "e" * 40
        assert sent[2][:4] == ["gh", "api", "-X", "PATCH"] and sent[2][4].endswith("/git/refs/heads/" + "automation/"
                                                                                  "reserved/workflow-daily-check")
        assert sent[2][-1] == {"sha": "f" * 40, "force": False}               # only if the branch did not move
    else:
        assert sent == []
    put = [c for c in calls if "PUT" in c]
    pinned = ("f" if flow else "5") * 40
    assert put == ([["gh", "api", "-X", "PUT", "repos/%s/pulls/5/merge" % publish.REPO, "-f", "merge_method=merge",
                     "-f", "sha=" + pinned, "-f", put[0][-1]]] if merged else []), put
    assert (["gh", "pr", "ready", "5", "--repo", publish.REPO] in calls) == bool(merged)     # a draft made ready first


def test_reserved_repairs_never_stop_the_signature(monkeypatch):
    """GitHub not answering, a refused merge or no answer at the prompt: said, and the signing goes on; a workflow's
    repair put in place and then refused is put back as it was shown."""
    def down(cmd, **kw):
        raise publish.Stop("gh api non è riuscito")
    monkeypatch.setattr(publish, "run", down)
    assert publish.reserved_repairs(False, ask=lambda q: "s") == []
    for part in (RESERVED_TOOL, RESERVED_FLOW):
        run, calls = _github(part=part)

        def refused(cmd, **kw):
            if "PUT" in cmd:
                raise publish.Stop("gh api -X non è riuscito: HTTP 409 Head branch was modified")
            return run(cmd, **kw)
        monkeypatch.setattr(publish, "run", refused)
        assert publish.reserved_repairs(False, ask=lambda q: "s") == []
        back = [c for c in calls if "PATCH" in c][1:]
        assert back == ([[*back[0][:5], "--input", "-", {"sha": "5" * 40, "force": True}]] if part == RESERVED_FLOW
                        else []), back

    def closed(q):
        raise EOFError
    monkeypatch.setattr(publish, "run", run)
    assert publish.reserved_repairs(False, ask=closed) == [] and not any("PUT" in c for c in calls)
    src = (ROOT / "tools" / "publish.py").read_text("utf-8")
    body = src[src.index("def publish(a):"):]
    assert body.index("check_tests(sha)") < body.index("reserved_repairs(a.dry_run)") < body.index('["makepkg", "-Csf"]')
