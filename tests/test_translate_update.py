"""AUTOMAT's own candidates for the Translation Engine (tools/translate-update.py): what is newer
upstream, only the pins changed, documentation alone is no update, a changed licence is refused, a
worse file is refused, and the catalog's files are checked on their releases. No network: every
source is a fixture."""

import importlib.util
import io
import re
import shutil
import subprocess
import sys
import urllib.error
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SHA = "0123456789abcdef0123456789abcdef01234567"


def tu():
    spec = importlib.util.spec_from_file_location("translate_update", ROOT / "tools" / "translate-update.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def root(tmp_path):
    for name in ("tools/build-translate-runtime.sh", "tools/translate-models.py", "ike/resources/translate-catalog.json",
                 "ike/translatehw.py"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


def pypi(version, tags):
    files = [{"filename": "sentencepiece-%s-%s-%s-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl" % (version, t, t),
              "digests": {"sha256": "%064x" % i}} for i, t in enumerate(tags, 1)]
    return {"info": {"version": version}, "releases": {version: files}}


# the release of each of CTranslate2's submodules whose commit its new tag names
SUBMODULES = {"spdlog": "1.12.0", "cpu_features": "0.9.0"}


def sources(m, ct2_tags, spm, arch="3.14.2-1", released=None):
    """The upstream answers: CTranslate2's tags (its build script names oneDNN 3.4.0, its requirements pybind11
    2.13.6, its submodules the commits of SUBMODULES), each library's releases (released: its key in LIBRARIES ->
    versions; none by default), SentencePiece's and Arch's."""
    released = released or {}

    def get(url):
        if url == m.PYPI:
            return spm
        if url == m.ARCH_PYTHON:
            return {"results": [{"pkgname": "python", "repo": "core", "pkgver": arch}]}
        key = next((k for k in SUBMODULES if url == m.CT2_SUBMODULE % (k, url.rsplit("=v", 1)[-1])), None)
        if key:
            return {"type": "submodule", "sha": "%s-%s" % (key, SUBMODULES[key])}
        raise AssertionError(url)

    def tags(url):
        if url == m.CT2_GIT:
            return ct2_tags
        key = next(k for k, library in m.LIBRARIES.items() if library[1] == url)
        return {"v" + v: "%s-%s" % (key, v) for v in released.get(key, ())}
    texts = {m.CT2_BUILD_SCRIPT: 'bash "$ROOT/python/tools/build_onednn.sh" 3.4.0\n',
             m.CT2_REQUIREMENTS: "pybind11==2.13.6\nsetuptools\n"}
    return {"get": get, "text": lambda url: next(v for k, v in texts.items() if url == k % url.split("/v")[1].split("/")[0]),
            "tags": tags}


def test_nothing_newer_is_no_candidate(root):
    m = tu()
    pins = m.runtime_pins(root)
    found = m.check_runtime(root, **sources(m, {"v" + pins["ct2"]: pins["ct2_commit"], "v9.0.0rc1": SHA},
                                            pypi(pins["spm"], ["cp314", "cp315"])))
    assert not found["update"] and found["current"] == found["latest"] and not found["note"]


def test_a_new_runtime_takes_the_newest_libraries_of_the_majors_its_build_names_and_only_the_pins_change(root):
    """oneDNN, pybind11 and CTranslate2's submodules (spdlog, cpu_features) follow their own releases within the
    major version CTranslate2 names (never left at the old release CTranslate2's own wheels use); a newer major
    waits for CTranslate2 and is said."""
    m = tu()
    before = (root / m.SCRIPT).read_text("utf-8")
    released = {"onednn": ("3.4.0", "3.9", "3.14.2", "3.15-rc", "4.0"), "pybind11": ("2.13.6", "3.1.0"),
                "spdlog": ("1.10.0", "1.12.0", "1.17.0", "2.0.0"), "cpu_features": ("0.7.0", "0.9.0", "0.11.0")}
    found = m.check_runtime(root, **sources(m, {"v4.9.1": "a" * 40, "v5.0.0": SHA}, pypi("0.2.4", ["cp314", "cp315"]),
                                            released=released))
    assert found["update"] and found["latest"] == ("CTranslate2 5.0.0, oneDNN 3.14.2, pybind11 2.13.6, spdlog 1.17.0, "
                                                   "cpu_features 0.11.0, SentencePiece 0.2.4")
    assert all("%s waits until CTranslate2" % said in found["note"]
               for said in ("oneDNN 4.0", "pybind11 3.1.0", "spdlog 2.0.0"))
    m.apply_runtime(root, found)
    pins = m.runtime_pins(root)
    assert (pins["ct2"], pins["ct2_commit"], pins["onednn"], pins["spdlog"], pins["cpu_features"], pins["spm"]) == (
        "5.0.0", SHA, "3.14.2", "1.17.0", "0.11.0", "0.2.4")
    assert pins["spm_sha256"] == {"cp314": "%064x" % 1, "cp315": "%064x" % 2}
    after = (root / m.SCRIPT).read_text("utf-8")
    changed = [a for a, b in zip(after.splitlines(), before.splitlines()) if a != b]
    assert len(after.splitlines()) == len(before.splitlines()) and len(changed) == 8
    licence = m.models_tool(root).RUNTIME_LICENCE
    assert licence.startswith("CTranslate2 5.0.0 (MIT), oneDNN 3.14.2 (Apache-2.0), pybind11 2.13.6 (BSD-3-Clause), "
                              "spdlog 1.17.0 (MIT), cpu_features 0.11.0 (Apache-2.0), SentencePiece 0.2.4 (Apache-2.0)")
    # nothing the update writes still names a version it replaced: a number is written once, by the tool that
    # moves it (CLAUDE.md, "What describes a component is current with it")
    was, now = m.runtime_names(m.runtime_pins(ROOT)), m.runtime_names(pins)
    assert not [(name, path) for path in (m.SCRIPT, m.MODELS_TOOL) for name, old in was.items() if now[name] != old
                and re.search(r"(?<![\d.])%s(?![\d.])" % re.escape(old), (root / path).read_text("utf-8"))]
    # the same CTranslate2: a newer oneDNN of its major alone is the candidate, never an older one
    same = {"v5.0.0": SHA}
    newer = m.check_runtime(root, **sources(m, same, pypi("0.2.4", ["cp314", "cp315"]),
                                            released={"onednn": ("3.1.1", "3.16")}))
    assert newer["update"] and ", oneDNN 3.16," in newer["latest"]
    assert not m.check_runtime(root, **sources(m, same, pypi("0.2.4", ["cp314", "cp315"]),
                                               released={"onednn": ("3.1.1",)}))["update"]
    # a release whose libraries this tool cannot read is AUTOMAT's tool to repair, never a silent wait
    named = {k: (v,) for k, v in SUBMODULES.items()}
    for said, tags_of, match in (("cmake ..\n", named, "no version of oneDNN, pybind11 this"),
                                 ("bash build_onednn.sh 3.4.0\n", named, "no version of pybind11 this"),
                                 ("bash build_onednn.sh 3.4.0\npybind11==2.13.6\n", {}, "spdlog, cpu_features")):
        blind = dict(sources(m, {"v6.0.0": SHA}, pypi("0.2.4", ["cp314", "cp315"]), released=tags_of),
                     text=lambda url, said=said: said)
        with pytest.raises(ValueError, match=match):
            m.check_runtime(root, **blind)


def test_a_sentencepiece_without_a_wheel_for_every_python_waits(root):
    m = tu()
    pins = m.runtime_pins(root)
    found = m.check_runtime(root, **sources(m, {"v" + pins["ct2"]: pins["ct2_commit"]}, pypi("0.2.4", ["cp314"])))
    assert not found["update"] and "0.2.4 has no wheel yet" in found["note"]


def test_a_new_python_on_arch_is_taken_when_sentencepiece_has_its_wheel(root):
    """The owner, 2026-12-07: a new Python on Arch must not stop the translation; the runtime candidate takes it
    as soon as SentencePiece has its wheel, and the browser takes a runtime for it (ike/translatehw.py)."""
    m = tu()
    pins = m.runtime_pins(root)
    same = {"v" + pins["ct2"]: pins["ct2_commit"]}
    found = m.check_runtime(root, **sources(m, same, pypi(pins["spm"], ["cp314", "cp315"]), arch="3.16.0-1"))
    assert not found["update"] and "no wheel yet" in found["note"] and "cp316" in found["note"]
    found = m.check_runtime(root, **sources(m, same, pypi(pins["spm"], ["cp314", "cp315", "cp316"]), arch="3.16.0-1"))
    assert found["update"] and found["latest"].endswith(", for Python cp316 too") and not found["note"]
    m.apply_runtime(root, found)
    assert set(m.runtime_pins(root)["spm_sha256"]) == {"cp314", "cp315", "cp316"}
    assert 'PYTHON_TAGS = frozenset({"cp314", "cp315", "cp316"})' in (root / m.HW_MODULE).read_text("utf-8")


def hf(sha, weights="w1", card="c1", licence="apache-2.0"):
    return {"sha": sha, "cardData": {"license": licence}, "siblings": [
        {"rfilename": "README.md", "blobId": card},
        {"rfilename": "pytorch_model.bin", "lfs": {"sha256": weights}},
        {"rfilename": "source.spm", "blobId": "s"}, {"rfilename": "config.json", "blobId": "c"}]}


@pytest.mark.parametrize("newest, update, note", [
    (hf("b" * 40, card="c2"), False, "documentation only"),
    (hf("b" * 40, weights="w2"), True, ""),
    (hf("b" * 40, weights="w2", licence="cc-by-nc-4.0"), False, "the licence changed"),
    (None, False, "not read today"),
])
def test_only_a_change_of_what_makes_the_model_is_an_update(monkeypatch, newest, update, note):
    m = tu()
    monkeypatch.setattr(m, "hf_units", lambda root: [("opus-mt-en-it", "a" * 40, "Apache-2.0", "convert_base")])

    def get(url):
        if newest is None:
            raise OSError("offline")
        return newest if "/revision/main" in url else hf("a" * 40)
    found = m.check_models(get=get)
    assert found["update"] is update and note in found["note"]
    assert found["_changes"] == ({"opus-mt-en-it": "b" * 40} if update else {})


def test_a_pinned_model_is_not_read_twice():
    m = tu()
    calls = []
    units = m.hf_units()
    found = m.check_models(get=lambda url: calls.append(url) or {"sha": next(r for p, r, _, _ in units if p in url)})
    assert not found["update"] and len(calls) == len(units) and all("/revision/main" in c for c in calls)
    assert len(units) > 90 and {c for _, _, _, c in units} == {"convert_tiny", "convert_base"}


def test_only_the_changed_models_revision_is_raised(root):
    m = tu()
    before = (root / m.MODELS_TOOL).read_text("utf-8")
    m.apply_models(root, {"_changes": {"opus-mt-en-zls": SHA, "opus-mt_tiny_eng-ita": "c" * 40}})
    after = (root / m.MODELS_TOOL).read_text("utf-8")
    changed = [(a, b) for a, b in zip(after.splitlines(), before.splitlines()) if a != b]
    assert len(changed) == 2 and all("opus-mt-en-zls" in a or "opus-mt_tiny_eng-ita" in a for a, _ in changed)
    tool = m.models_tool(root)
    assert tool.BASE["opus-mt-en-zls"][0] == SHA and tool.TINY["en-it"][1] == "c" * 40
    with pytest.raises(ValueError):
        m.apply_models(root, {"_changes": {"opus-mt-xx-yy": SHA}})
    with pytest.raises(ValueError):
        m.apply_models(root, {"_changes": {"opus-mt-en-zls": "main"}})


def test_chrf_and_the_limits_against_the_published_file():
    m = tu()
    assert m.chrf(["Il gatto dorme."], ["Il gatto dorme."]) == pytest.approx(100)
    assert m.chrf(["Xyz qwk."], ["Il gatto dorme."]) < 20
    old = {"chrf": 60.0, "seconds": 1.0, "rss_mb": 200.0}
    assert m.worse(dict(old), old) == "" and m.slower(dict(old), old) == ""
    assert "quality" in m.worse(dict(old, chrf=50.0), old)
    # slower or heavier is reported, never a reason to stop the candidate (the owner, 2026-12-07)
    heavy = dict(old, seconds=1.5, rss_mb=300.0)
    assert m.worse(heavy, old) == ""
    assert " s, published" in m.slower(heavy, old) and "memory" in m.slower(heavy, old)
    report = {"measured": []}
    m.judge(report, "slow", heavy, old, True)
    m.judge(report, "an old path", dict(old, chrf=50.0), old, False)
    assert [line.split(":")[0] for line in report["measured"]] == ["slow", "an old path"]
    with pytest.raises(SystemExit, match="quality"):
        m.judge(report, "worse", dict(old, chrf=50.0), old, True)
    assert "never a reason" in m.markdown(dict(report, verified=["x"]))


def test_a_new_runtime_is_tried_on_every_kind_of_published_model():
    m = tu()
    import json
    kinds = m.sample_models(json.loads((ROOT / m.CATALOG).read_text("utf-8")))
    assert "token" in kinds and any(k.startswith("shared vocabulary") for k in kinds)
    assert [isa for isa, _ in m.ISAS] == ["SSE4.1", "AVX", "AVX2"]


def test_the_catalogs_files_are_checked_on_their_releases(root):
    m = tu()
    import json
    catalog = json.loads((root / m.CATALOG).read_text("utf-8"))
    items = list(catalog["runtime"].values()) + [f for e in catalog["models"] for f in e["files"]]
    tags = {i["url"].split("/releases/download/")[1].split("/")[0] for i in items}
    first, *rest = sorted(tags)

    def get(url, missing=None):
        tag = url.rsplit("/", 1)[1]
        if tag != first:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO())
        assets = [{"name": i["url"].rsplit("/", 1)[1], "size": i["size"]} for i in items if "/%s/" % tag in i["url"]]
        return {"assets": [a for a in assets if a["name"] != missing]}
    report = m.published(root, get=get)
    assert report["present"] and not report["missing"] and report["pending"] == rest
    gone = next(i["url"].rsplit("/", 1)[1] for i in items if "/%s/" % first in i["url"])
    report = m.published(root, get=lambda url: get(url, missing=gone))
    assert report["missing"] == ["%s/%s" % (first, gone)]

    def limited(url):
        raise urllib.error.HTTPError(url, 403, "rate limit", {}, io.BytesIO())
    report = m.published(root, get=limited)
    assert not report["missing"] and len(report["unread"]) == len(tags)


def tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), ROOT / "tools" / ("%s.py" % name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_automat_checks_the_runtime_and_the_models_daily(monkeypatch):
    cc = tool("check-components")
    assert {"translate-runtime", "translate-models"} <= set(cc.FAMILIES)
    assert cc.family_of("translate-runtime") == "translate-runtime"
    assert cc.family_of("translate-models") == "translate-models"
    monkeypatch.setattr(cc, "_translate_update", lambda: (_ for _ in ()).throw(AssertionError("read")))
    with pytest.raises(AssertionError):
        cc.check_translate_models(ROOT)                   # read every day, no weekly wait (2026-12-07)


def test_the_candidates_change_only_their_pins_and_the_catalog():
    uc = tool("update-candidates")
    for cid in ("translate-runtime", "translate-models"):
        s = uc.spec(cid)
        assert s and s["ships"] and not s["wrapper"]
        assert uc.branch_for(cid) == "automation/update/" + cid and uc.id_of_branch("automation/update/" + cid) == cid
        first = uc.message({"id": cid, "from": "a", "to": "b"})
        assert uc.commit_problem(cid, first, ["ike/resources/translate-catalog.json", "tools/translate-models.py",
                                              "ike/__init__.py", "PKGBUILD"]) == ""
        assert uc.commit_problem(cid, first, ["ike/translateworker.py"])
        assert uc.commit_problem(cid, first, [".github/workflows/translate-engine.yml"])
    assert uc.commit_problem("translate-models", uc.message({"id": "translate-models", "from": "a", "to": "b"}),
                             ["tools/build-translate-runtime.sh"])


def test_the_inventory_has_the_runtime_onednn_and_the_models():
    inv = tool("inventory")
    assert {"translation-runtime", "translation-model"} <= set(inv.CANDIDATE_KINDS)
    assert inv.update_path({"kind": "translation-model", "update_mode": inv.UPDATE_MODES["translation-model"]}) == \
        "candidate automation/update/translate-models"
    units = inv.translation_models(ROOT)
    assert len(units) > 90 and sum(len(u["pairs"]) for u in units) > 100


def test_reuse_of_the_candidate_made_on_an_earlier_day(root, tmp_path):
    m = tu()
    import json
    catalog = json.loads((root / m.CATALOG).read_text("utf-8"))
    earlier = json.loads(json.dumps(catalog))
    entry = earlier["models"][0]
    for item in entry["files"]:
        item["url"] = item["url"].rsplit("/", 2)[0] + "/v9.9.9/" + item["url"].rsplit("/", 1)[1]
    previous = tmp_path / "previous.json"
    previous.write_text(json.dumps(earlier), "utf-8")
    assert m.reusable(previous, root, "v9.9.9")
    assert not m.reusable(previous, root, "v9.9.10")          # a version published meanwhile: built again
    assert not m.reusable(tmp_path / "none.json", root, "v9.9.9")


def test_the_runtime_is_asked_about_known_vulnerabilities_and_the_rest_is_said_not_checked():
    vu = tool("vulnerabilities")
    records = {"translation-runtime:%s" % n: {"id": "translation-runtime:%s" % n, "kind": "translation-runtime",
                                               "name": n, "installed": v}
               for n, v in (("ctranslate2", "4.9.1"), ("sentencepiece", "0.2.3"), ("onednn", "3.1.1"),
                            ("pybind11", "2.13.6"), ("spdlog", "1.10.0"))}
    records["translation-model:opus-mt"] = {"id": "translation-model:opus-mt", "kind": "translation-model",
                                            "name": "opus-mt", "installed": "96 models"}
    asked, skipped = vu.osv_targets(records)
    assert sorted((e, n, v) for _, e, n, v in asked) == [("PyPI", "ctranslate2", "4.9.1"), ("PyPI", "pybind11", "2.13.6"),
                                                         ("PyPI", "sentencepiece", "0.2.3")]
    assert set(skipped) == {"translation-runtime:onednn", "translation-runtime:spdlog", "translation-model:opus-mt"}


def test_nothing_deletes_the_files_of_a_published_release():
    """A user on an older version still downloads the files its catalog names: no workflow or tool deletes a
    release's files (the Translation Engine's assets stay while any catalog names them)."""
    import re
    texts = {p: p.read_text("utf-8") for p in sorted((ROOT / ".github" / "workflows").glob("*.yml"))}
    texts.update({p: p.read_text("utf-8") for p in sorted((ROOT / "tools").glob("*.py"))})
    deletes = re.compile(r"release delete|delete-asset|releases/assets/[^\s\"']*[\"']?\s*,?\s*[\"']?-X\s*DELETE"
                         r"|-X\s*DELETE[^\n]*releases|method=[\"']DELETE[\"'][^\n]*releases")
    assert not [str(p) for p, t in texts.items() if deletes.search(t)]


def test_the_candidates_build_is_wired_into_the_daily_maintenance():
    flow = (ROOT / ".github" / "workflows" / "daily-maintenance.yml").read_text("utf-8")
    assert "tools/translate-update.py build --id \"$ID\"" in flow and "--previous" in flow
    assert "name: translate-engine" in flow and "name: translate-catalog" in flow and "retention-days: 90" in flow
    check = (ROOT / ".github" / "workflows" / "daily-check.yml").read_text("utf-8")
    assert "tools/translate-update.py published" in check


TOO_NEW = ["newer than glibc 2.39 of the tag: exp2m1f (GLIBC_2.43)",
           "newer than glibc 2.39 of the tag: pthread_new (GLIBC_2.41)"]


@pytest.mark.parametrize("fails", [True, False])
def test_a_build_prints_its_commands_and_when_it_fails_what_compiled_it(tmp_path, fails):
    """docs/automat/JAMS.md 95: a link's error names the files at fault, not how each was compiled, and the AIs can
    run nothing: every build of the script prints its commands (tools/autofix-plan.py made gives the AIs the ones
    of the files the errors name). JAMS.md 96: a file compiled with no option of its own held what the compiler
    turns on by itself, and no command says that: a build that fails ends with the compiler and its own target."""
    script = (ROOT / "tools" / "build-translate-runtime.sh").read_text("utf-8")
    block = re.search(r"\n(build\(\) \{\n.*?\n\}\n)", script, re.S).group(1)
    assert [ln.strip() for ln in script.splitlines() if "cmake --build" in ln] == [
        'cmake --build "$1" -j "$jobs" --target install --verbose && return']
    assert re.findall(r'^build "\$work/([\w-]+)"$', script, re.M) == ["onednn-build", "ct2-build"]
    tools = tmp_path / "tools"
    tools.mkdir()
    (tools / "cmake").write_text('#!/bin/bash\necho "cmake $*"\nexit %d\n' % fails)
    target = ["  -march=                     \t\tx86-64-v3", "  -mabm                       \t\t[enabled]",
              "  -mavx2                      \t\t[enabled]", "  -mtune=                     \t\tgeneric"]
    (tools / "c++").write_text("#!/bin/bash\nif [ \"$1\" = --version ]; then echo 'c++ (X) 15.2.0'; echo more; exit 0; fi\n"
                               "[ \"$*\" = '-Q --help=target' ] && printf '%%s\\n' %s\n"
                               % " ".join("'%s'" % line for line in target))
    for stub in (tools / "cmake", tools / "c++"):
        stub.chmod(0o755)
    done = subprocess.run(["bash", "-c", "set -euo pipefail\njobs=2\n" + block + 'build "$1"\necho went on\n', "bash",
                           str(tmp_path / "b")], capture_output=True, text=True, env={"PATH": "%s:/usr/bin:/bin" % tools})
    assert done.returncode == int(fails)
    assert done.stdout.splitlines() == ["cmake --build %s -j 2 --target install --verbose" % (tmp_path / "b")] + [
        "went on"] * (not fails)
    assert done.stderr.splitlines()[1:] == (["c++ (X) 15.2.0", target[0], target[2], target[3]] if fails else [])


@pytest.mark.parametrize("repairs, platform, told", [(False, "manylinux_2_39_x86_64", TOO_NEW),
                                                     (True, "manylinux_2_39_x86_64", []),
                                                     (False, "linux_x86_64", [])])
def test_a_refused_packaging_says_which_symbols_are_too_new(tmp_path, repairs, platform, told):
    """auditwheel's refusal names no symbol; the build's log then shows what auditwheel show reads of the wheel
    (JAMS.md 88: five fixes in a row guessed the platform tag from that refusal alone), and the functions of the
    wheel's libraries and CTranslate2's taken from a glibc newer than the tag's (JAMS.md 90: auditwheel named
    libm's GLIBC_2.43, not the function). A tag with no glibc version (an AI tried linux_x86_64) names none:
    every function was "newer", and their lines pushed the error out of the log's end the AIs read."""
    script = (ROOT / "tools" / "build-translate-runtime.sh").read_text("utf-8")
    block = re.search(r"\n(  if ! PATH=.*?auditwheel repair.*?\n  fi\n)", script, re.S).group(1)
    env, tools = tmp_path / "env" / "bin", tmp_path / "tools"
    env.mkdir(parents=True)
    tools.mkdir()
    (env / "python").symlink_to(sys.executable)
    (env / "auditwheel").write_text(
        "#!/bin/bash\nif [ \"$1\" = show ]; then echo 'libstdc++.so.6 with versions GLIBCXX_3.4.34'; exit 0; fi\n"
        + ("exit 0\n" if repairs else "echo 'auditwheel: error: cannot repair' >&2; exit 1\n"))
    # each library's undefined symbols as objdump -T prints them: one too new in the wheel, one in CTranslate2's
    (tools / "objdump").write_text("#!/bin/bash\nfor f in \"${@:2}\"; do case $f in\n"
        "*libctranslate2*) printf '0  DF *UND*\\t0  (GLIBC_2.43) exp2m1f\\n0  DF *UND*\\t0  (GLIBC_2.2.5) memcpy\\n';;\n"
        "*) printf '0  DF *UND*\\t0  (GLIBC_2.41) pthread_new\\n0  DF *UND*\\t0  (GLIBC_2.39) strlcpy\\n';;\n"
        "esac; done\n")
    for stub in (env / "auditwheel", tools / "objdump"):
        stub.chmod(0o755)
    (tmp_path / "raw-cp314").mkdir()
    with zipfile.ZipFile(tmp_path / "raw-cp314" / "ctranslate2-4.9.4-cp314-cp314-linux_x86_64.whl", "w") as wheel:
        wheel.writestr("ctranslate2/_ext.cpython-314-x86_64-linux-gnu.so", b"\x7fELF")
    (tmp_path / "prefix" / "lib").mkdir(parents=True)
    (tmp_path / "prefix" / "lib" / "libctranslate2.so.4").write_bytes(b"\x7fELF")
    done = subprocess.run(["bash", "-c", "set -euo pipefail\n" + block], capture_output=True, text=True, env={
        "PATH": "%s:/usr/bin:/bin" % tools, "env": str(tmp_path / "env"), "work": str(tmp_path), "tag": "cp314",
        "PLATFORM": platform})
    assert done.returncode == (0 if repairs else 1)
    assert ("GLIBCXX_3.4.34" in done.stderr) is not repairs
    assert [line for line in done.stderr.splitlines() if line.startswith("newer than glibc")] == told
