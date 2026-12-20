#!/usr/bin/env python3
"""AUTOMAT's own candidates for the I.K.E. Translation Engine: no AI, no person.

    tools/translate-update.py check [--json FILE]             what is newer upstream (reads only)
    tools/translate-update.py build --id ID --out DIR         the candidate's files, tried (daily-maintenance)
    tools/translate-update.py published [--json FILE]         every file the catalog names is on its release
    tools/translate-update.py report REPORT                   the build's report as Markdown (the candidate's PR)
    tools/translate-update.py expiring [--days 14] [--json FILE] [--rebuild]
                                                              the files of a version not signed yet whose kept
                                                              artifacts expire soon; --rebuild: build them again

tools/check-components.py runs check_runtime (its check "translate-runtime", every day) and
check_models ("translate-models", every day too), and apply_runtime
/ apply_models for the candidate it makes: only the pins change. daily-maintenance.yml then runs
"build" on the candidate's branch (automation/update/<id>): it builds only what changed, tries it,
writes ike/resources/translate-catalog.json and leaves the new files in DIR, kept as the run's
artifacts (translate-catalog, translate-engine) for tools/publish.py, which publishes them with the
next signed version.

The runtime (tools/build-translate-runtime.sh): CTranslate2 (its GitHub tags), the libraries it is built
with (LIBRARIES: oneDNN, pybind11, and its git submodules spdlog and cpu_features; their GitHub tags), each at
its newest release of the major version CTranslate2 names at that tag (its own build script,
python/install_requirements.txt and the commits of its submodules: a library of the same major version is
compatible, as a crate's semver-compatible release is, and the build and the tries below prove it; a newer
major waits until CTranslate2 names it, and is said), SentencePiece (PyPI, a wheel for every Python ABI the runtime is built
for, with PyPI's sha256), and Arch Linux's Python (a new ABI is taken as soon as SentencePiece has its
wheel). A newer runtime is built, then run by the real worker in its sandbox on
models already published (every kind the catalog has: a shared vocabulary, separate vocabularies, a
target token), forced to the SSE4.1, AVX and AVX2 code paths (forced on GitHub's processor: the
paths are those of an old processor, the processor is not), against the published runtime. On the
AVX2 path a worse translation stops the candidate; the old processors' paths are tried and reported, never
a reason to stop (the owner, 2026-12-07). Speed and memory are measured and reported, never a reason to
stop either (the owner, 2026-12-07: an update is never held back because it is slower or heavier). The
models are not converted again: a model the new runtime cannot read stops the candidate, and the
published runtime stays.

The models (tools/translate-models.py): the files that make a model (weights, tokenizer, vocabulary,
configuration) at the pinned revision against Hugging Face's newest; a change of the model card or
other documentation only is no update. The licence the card declares must stay the pinned one. A
changed model: its revision raised, only it downloaded, converted and tried on sample sentences
(tools/translate-models.py), then against the published model on the same sentences: quality
(chrF) must not get worse; speed and memory are measured and reported. Every other model keeps its address, version and hash.

What fails stays as it is: no candidate, or a candidate whose build or tests fail (AUTOMAT's chain
takes it, autofix.yml); the published files keep working.
"""

import argparse
import hashlib
import importlib.util
import json
import os
import re
import resource
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = "tools/build-translate-runtime.sh"
MODELS_TOOL = "tools/translate-models.py"
CATALOG = "ike/resources/translate-catalog.json"
REPOSITORY = "NullSector-2077/IKE-Browser"
CT2_GIT = "https://github.com/OpenNMT/CTranslate2"
CT2_BUILD_SCRIPT = "https://raw.githubusercontent.com/OpenNMT/CTranslate2/v%s/python/tools/prepare_build_environment_linux.sh"
CT2_REQUIREMENTS = "https://raw.githubusercontent.com/OpenNMT/CTranslate2/v%s/python/install_requirements.txt"
CT2_SUBMODULE = "https://api.github.com/repos/OpenNMT/CTranslate2/contents/third_party/%s?ref=v%s"
# the libraries CTranslate2 is built with: the pin NAME_VERSION of the build script -> (name, its git repository,
# whether it is one of CTranslate2's git submodules, under third_party/)
LIBRARIES = {
    "onednn": ("oneDNN", "https://github.com/oneapi-src/oneDNN", False),
    "pybind11": ("pybind11", "https://github.com/pybind/pybind11", False),
    "spdlog": ("spdlog", "https://github.com/gabime/spdlog", True),
    "cpu_features": ("cpu_features", "https://github.com/google/cpu_features", True),
}
PYPI = "https://pypi.org/pypi/sentencepiece/json"
ARCH_PYTHON = "https://archlinux.org/packages/search/json/?name=python"
HW_MODULE = "ike/translatehw.py"                 # PYTHON_TAGS: the Pythons a runtime archive is for
HF_API = "https://huggingface.co/api/models/Helsinki-NLP/%s/revision/%s?blobs=true"
GITHUB_RELEASE = "https://api.github.com/repos/%s/releases/tags/%s"
STABLE = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
RELEASE = re.compile(r"^v?\d+\.\d+(?:\.\d+)?$")    # a release of a library (v3.14, v3.14.2), never a candidate
# what makes a model, as tools/translate-models.py reads it (README.md and the other files are documentation)
MODEL_FILES = {
    "convert_tiny": {"final.model.npz.best-perplexity.npz", "vocab.spm"},
    "convert_base": {"pytorch_model.bin", "model.safetensors", "config.json", "generation_config.json",
                     "source.spm", "target.spm", "vocab.json", "tokenizer_config.json", "special_tokens_map.json"},
}
# the code paths of old and new processors, forced on GitHub's one (CTranslate2's and oneDNN's own switches)
ISAS = (("SSE4.1", {"CT2_FORCE_CPU_ISA": "GENERIC", "DNNL_MAX_CPU_ISA": "SSE41"}),
        ("AVX", {"CT2_FORCE_CPU_ISA": "AVX", "DNNL_MAX_CPU_ISA": "AVX"}),
        ("AVX2", {"CT2_FORCE_CPU_ISA": "AVX2", "DNNL_MAX_CPU_ISA": "AVX2"}))
SLOWER, HEAVIER, QUALITY = 1.30, 1.25, 5.0       # against the published file; only QUALITY stops a candidate


def fetch(url, timeout=60, headers=None):
    request = urllib.request.Request(url, headers={"User-Agent": "ike-maintenance", **(headers or {})})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return reply.read()


def fetch_json(url):
    return json.loads(fetch(url))


def ls_remote_tags(url):
    out = subprocess.run(["git", "ls-remote", "--tags", url], capture_output=True, text=True, check=True,
                         timeout=120).stdout
    tags = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/")
        if name.endswith("^{}"):                 # an annotated tag: the commit it points to
            tags[name[:-3]] = sha
        else:
            tags.setdefault(name, sha)
    return tags


def vkey(version):
    return tuple(int(x) for x in re.findall(r"\d+", version))


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def models_tool(root=ROOT):
    return _module("translate_models", Path(root) / MODELS_TOOL)


# --- the runtime ----------------------------------------------------------------

def runtime_pins(root=ROOT):
    text = (Path(root) / SCRIPT).read_text("utf-8")

    def one(name):
        found = re.search(r"^%s=([0-9A-Za-z._-]+)" % name, text, re.M)
        if not found:
            raise ValueError("%s: no %s" % (SCRIPT, name))
        return found.group(1)
    hashes = dict(re.findall(r"^\s*\[(cp\d+)\]=([0-9a-f]{64})$", text, re.M))
    return dict({key: one(key.upper() + "_VERSION") for key in LIBRARIES}, ct2=one("CT2_VERSION"),
                ct2_commit=one("CT2_COMMIT"), spm=one("SPM_VERSION"), spm_sha256=hashes)


def runtime_names(pins):
    """{name: version} of everything the runtime is made of, in the order it is said."""
    return dict([("CTranslate2", pins["ct2"])] + [(LIBRARIES[k][0], pins[k]) for k in LIBRARIES] +
                [("SentencePiece", pins["spm"])])


def runtime_text(pins):
    return ", ".join("%s %s" % kv for kv in runtime_names(pins).items())


def spm_wheels(data, version, tags):
    """PyPI's sha256 of the x86-64 Linux wheel of every Python ABI, or None when one is missing."""
    found = {}
    for item in data.get("releases", {}).get(version, []):
        name = item.get("filename", "")
        for tag in tags:
            if re.fullmatch(r"sentencepiece-%s-%s-%s-manylinux.*x86_64.*\.whl" % (re.escape(version), tag, tag),
                            name):
                found.setdefault(tag, item["digests"]["sha256"])
    return found if set(found) == set(tags) else None


def named_by_ct2(version, text, get, released):
    """{key of LIBRARIES: version}: the versions CTranslate2 names at its tag (its own build script, its Python
    requirements, the release tag of each submodule's commit; released: each library's tags), or ValueError:
    never a silent wait (2026-12-07), this tool no longer reads the new release, so AUTOMAT's chain repairs it
    (tools/check-components.py: an error of AUTOMAT's own tool)."""
    found = {"onednn": re.search(r'build_onednn\.sh"?\s+([0-9][0-9.]*)', text(CT2_BUILD_SCRIPT % version)),
             "pybind11": re.search(r"^pybind11==([0-9][0-9.]*)\s*$", text(CT2_REQUIREMENTS % version), re.M)}
    named = {k: m.group(1) for k, m in found.items() if m}
    for key, (_, _, submodule) in LIBRARIES.items():
        if submodule:
            commit = get(CT2_SUBMODULE % (key, version)).get("sha")
            tag = next((t for t, sha in sorted(released[key].items()) if sha == commit and RELEASE.match(t)), "")
            if tag:
                named[key] = tag.lstrip("v")
    missing = [LIBRARIES[k][0] for k in LIBRARIES if k not in named]
    if missing:
        raise ValueError("CTranslate2 %s: no version of %s this tool can read (its build script, "
                         "install_requirements.txt, or a submodule's commit at a release tag)"
                         % (version, ", ".join(missing)))
    return named


def newest_of_major(name, releases, named, pinned, notes):
    """A library CTranslate2 is built with, at its newest release of the major version CTranslate2 names, never
    older than the pin of that major; a newer major is said in notes (it waits until CTranslate2 names it)."""
    floor = max(named, pinned, key=vkey) if vkey(named)[:1] == vkey(pinned)[:1] else named
    same = [v for v in releases if vkey(v)[:1] == vkey(floor)[:1] and vkey(v) >= vkey(floor)]
    chosen = max(same + [floor], key=vkey)
    top = max(releases, key=vkey, default=chosen)
    if vkey(top)[:1] > vkey(chosen)[:1]:
        notes.append("%s %s waits until CTranslate2 is built with it (it names %s)" % (name, top, named))
    return chosen


def check_runtime(root=ROOT, get=fetch_json, text=lambda url: fetch(url).decode("utf-8"), tags=ls_remote_tags):
    pins = runtime_pins(root)
    current = runtime_text(pins)
    new = dict(pins, spm_sha256=dict(pins["spm_sha256"]))
    notes = []
    stable = {t: sha for t, sha in tags(CT2_GIT).items() if STABLE.match(t)}
    newest = max(stable, key=vkey)[1:] if stable else pins["ct2"]
    released = {key: tags(git) for key, (_, git, _) in LIBRARIES.items()}
    named = {key: pins[key] for key in LIBRARIES}
    if vkey(newest) > vkey(pins["ct2"]):
        named = named_by_ct2(newest, text, get, released)
        new.update(ct2=newest, ct2_commit=stable["v" + newest])
    for key, (name, _, _) in LIBRARIES.items():
        releases = [t.lstrip("v") for t in released[key] if RELEASE.match(t)]
        new[key] = newest_of_major(name, releases, named[key], pins[key], notes)
    abi = arch_abi(get, notes)
    data = get(PYPI)
    spm = data["info"]["version"]
    if not (vkey(spm) > vkey(pins["spm"]) and re.fullmatch(r"[0-9.]+", spm)):
        spm = pins["spm"]
    old_tags = sorted(pins["spm_sha256"])
    wanted = sorted(set(old_tags) | ({abi} if abi else set()))
    # Arch's new Python is taken as soon as SentencePiece has its wheel (the owner, 2026-12-07: the translation
    # must not stop working for the users), with the newest SentencePiece that has them all
    for version, abis in ((spm, wanted), (pins["spm"], wanted), (spm, old_tags)):
        wheels = spm_wheels(data, version, abis)
        if wheels and (version, abis) != (pins["spm"], old_tags):
            new.update(spm=version, spm_sha256=wheels)
            break
    missing = [t for t in wanted if t not in new["spm_sha256"]]
    if spm != new["spm"] or missing:
        notes.append("SentencePiece %s has no wheel yet for every Python of the runtime (%s): tried again every day"
                     % (spm, ", ".join(missing or wanted)))
    latest = runtime_text(new)
    added = sorted(set(new["spm_sha256"]) - set(pins["spm_sha256"]))
    if added:
        latest += ", for Python %s too" % ", ".join(added)
    return {"current": current, "latest": latest, "update": latest != current, "note": "; ".join(notes),
            "_pins": new}


def arch_abi(get, notes):
    """The ABI tag of Arch Linux's Python (cp314...), or "" when it cannot be read today (said in notes)."""
    try:
        arch = [r for r in get(ARCH_PYTHON)["results"] if r.get("pkgname") == "python" and r.get("repo") == "core"]
        return "cp%s%s" % tuple(arch[0]["pkgver"].split(".")[:2]) if arch else ""
    except (OSError, ValueError, KeyError, IndexError):
        notes.append("Arch Linux's Python version could not be read today")
        return ""


def apply_runtime(root, info):
    """The new pins in the build script (and the versions the catalog's licence line names)."""
    pins = info["_pins"]
    path = Path(root) / SCRIPT
    text = path.read_text("utf-8")
    for name, value in [("CT2_VERSION", pins["ct2"]), ("CT2_COMMIT", pins["ct2_commit"]), ("SPM_VERSION", pins["spm"])] + \
            [(key.upper() + "_VERSION", pins[key]) for key in LIBRARIES]:
        text = re.sub(r"^%s=[0-9A-Za-z._-]+" % name, "%s=%s" % (name, value), text, count=1, flags=re.M)
    block = "declare -A SPM_SHA256=(\n%s)" % "".join("  [%s]=%s\n" % (tag, sha)
                                                    for tag, sha in sorted(pins["spm_sha256"].items()))
    text = re.sub(r"declare -A SPM_SHA256=\(\n(?:.*\n)*?\)", lambda _: block, text, count=1)
    path.write_text(text, "utf-8")
    # the catalog's licence line names every version (a runtime built on an earlier day is reused only when it
    # is the same: build_runtime)
    tool = Path(root) / MODELS_TOOL
    source = tool.read_text("utf-8")
    start = source.index("RUNTIME_LICENCE = (")
    end = source.index(")\n", start)
    line = source[start:end]
    for name, version in runtime_names(pins).items():
        line = re.sub(r"\b%s [0-9][0-9.]*(?= \()" % re.escape(name), "%s %s" % (name, version), line, count=1)
    tool.write_text(source[:start] + line + source[end:], "utf-8")
    # the Pythons the browser takes a runtime for: the ones the archives are built for
    hw = Path(root) / HW_MODULE
    hw.write_text(re.sub(r"^PYTHON_TAGS = frozenset\(\{[^}]*\}\)$",
                         "PYTHON_TAGS = frozenset({%s})" % ", ".join('"%s"' % t for t in sorted(pins["spm_sha256"])),
                         hw.read_text("utf-8"), count=1, flags=re.M), "utf-8")


# --- the models -----------------------------------------------------------------

def hf_units(root=ROOT):
    """(repo, pinned revision, licence, converter) of every model read from Hugging Face (the models made
    from a Marian archive are pinned by its sha256: the archive never changes)."""
    out = []
    for unit in models_tool(root).units():
        convert, *source = unit["convert"]
        if convert.__name__ in MODEL_FILES:
            out.append((source[0], source[1], unit["licence"], convert.__name__))
    return out


def model_files(data, convert):
    """{file: its content's id} of what makes a model (Hugging Face's sha256 of a large file, the git
    blob of a small one)."""
    return {s["rfilename"]: (s.get("lfs") or {}).get("sha256") or s.get("blobId")
            for s in data.get("siblings", []) if s["rfilename"] in MODEL_FILES[convert]}


def card_licence(data):
    declared = (data.get("cardData") or {}).get("license") or ""
    return ",".join(sorted(declared)) if isinstance(declared, list) else str(declared)


def check_models(root=ROOT, get=fetch_json):
    changes, docs, refused, unread = {}, [], [], []
    units = hf_units(root)
    for repo, revision, licence, convert in units:
        try:
            newest = get(HF_API % (repo, "main"))
            if newest["sha"] == revision:
                continue
            pinned = get(HF_API % (repo, revision))
        except (OSError, ValueError, KeyError):
            unread.append(repo)
            continue
        if model_files(newest, convert) == model_files(pinned, convert):
            docs.append(repo)                    # the card or other documentation only
            continue
        declared = card_licence(newest).lower()
        if declared != licence.lower():
            refused.append("%s (licence %s, pinned %s)" % (repo, declared or "none", licence))
            continue
        changes[repo] = newest["sha"]
    notes = []
    if docs:
        notes.append("documentation only, no update: " + ", ".join(sorted(docs)))
    if refused:
        notes.append("kept, the licence changed (a person decides): " + ", ".join(sorted(refused)))
    if unread:
        notes.append("not read today: " + ", ".join(sorted(unread)))
    current = "%d models at their pinned revisions" % len(units)
    latest = ("%d changed: %s" % (len(changes), ", ".join(sorted(changes)))) if changes else current
    return {"current": current, "latest": latest, "update": bool(changes), "note": "; ".join(notes),
            "_changes": changes}


def apply_models(root, info):
    """The new revision of every changed model in tools/translate-models.py, nothing else."""
    path = Path(root) / MODELS_TOOL
    text = path.read_text("utf-8")
    for repo, revision in sorted(info["_changes"].items()):
        if not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError("%s: not a revision: %r" % (repo, revision))
        text, count = re.subn(r'("%s": \(")[0-9a-f]{40}' % re.escape(repo), r"\g<1>" + revision, text)
        if not count:
            text, count = re.subn(r'(\("%s", ")[0-9a-f]{40}' % re.escape(repo), r"\g<1>" + revision, text)
        if count != 1:
            raise ValueError("%s: not found once in %s" % (repo, MODELS_TOOL))
    path.write_text(text, "utf-8")


# --- trying a model: quality, speed, memory --------------------------------------

def chrf(hypotheses, references, order=6, beta=2.0):
    """chrF (character n-gram F-score, n = 1..6, beta 2), 0-100: a model's sentences against the
    samples of the same meaning (ike/langdetect.py SAMPLES)."""
    def grams(text, n):
        text = re.sub(r"\s+", "", text)
        out = {}
        for i in range(len(text) - n + 1):
            out[text[i:i + n]] = out.get(text[i:i + n], 0) + 1
        return out
    hyp, ref = " ".join(hypotheses), " ".join(references)
    precision = recall = 0.0
    used = 0
    for n in range(1, order + 1):
        h, r = grams(hyp, n), grams(ref, n)
        if not h or not r:
            continue
        common = sum(min(c, r.get(g, 0)) for g, c in h.items())
        precision += common / sum(h.values())
        recall += common / sum(r.values())
        used += 1
    if not used:
        return 0.0
    precision, recall = precision / used, recall / used
    if not precision or not recall:
        return 0.0
    return 100 * (1 + beta ** 2) * precision * recall / (beta ** 2 * precision + recall)


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?。।։۔])\s*", text) if s.strip()]


def measure(folder, source, target, token, root=ROOT, rounds=8):
    """Runs in its own process (its memory alone): {"seconds", "rss_mb", "chrf", "output"}."""
    import ctranslate2
    import sentencepiece
    sys.path.insert(0, str(root))
    from ike.langdetect import SAMPLES
    folder = Path(folder)
    shared = folder / "vocab.spm"
    reader = sentencepiece.SentencePieceProcessor(model_file=str(shared if shared.exists() else folder / "source.spm"))
    writer = sentencepiece.SentencePieceProcessor(model_file=str(shared if shared.exists() else folder / "target.spm"))
    texts = sentences(SAMPLES[source])
    rows = [([token] if token else []) + reader.encode(t, out_type=str) for t in texts]
    translator = ctranslate2.Translator(str(folder), device="cpu", compute_type="int8", intra_threads=1)
    output = [writer.decode(r.hypotheses[0]) for r in translator.translate_batch(rows, beam_size=2)]
    times = []
    for _ in range(rounds):                      # the fastest round: the least disturbed by the machine
        start = time.perf_counter()
        translator.translate_batch(rows * 4, beam_size=2)
        times.append(time.perf_counter() - start)
    seconds = min(times)
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return {"seconds": round(seconds, 4), "rss_mb": round(rss, 1), "output": output,
            "chrf": round(chrf(output, sentences(SAMPLES[target])), 1)}


def measured(folder, source, target, token, env=None, python=sys.executable, runtime=None):
    """measure() in a process of its own (its own memory; the runtime and code paths it is given)."""
    command = [python, str(Path(__file__).resolve()), "measure", str(folder), source, target, token or ""]
    environ = dict(os.environ, **(env or {}))
    if runtime:
        environ["PYTHONPATH"] = str(runtime)
    done = subprocess.run(command, capture_output=True, text=True, env=environ, timeout=900)
    if done.returncode:
        raise RuntimeError("the model did not run: %s" % done.stderr.strip()[-600:])
    return json.loads(done.stdout.strip().splitlines()[-1])


def worse(new, old):
    """Why the new file translates worse than the published one, or "": the one reason to stop a candidate."""
    if new["chrf"] < old["chrf"] - QUALITY:
        return "quality %.1f, published %.1f (chrF)" % (new["chrf"], old["chrf"])
    return ""


def slower(new, old):
    """How much slower or heavier the new file is than the published one, or "": reported, never a reason to
    stop a candidate (the owner, 2026-12-07)."""
    notes = []
    if new["seconds"] > old["seconds"] * SLOWER:
        notes.append("%.3f s, published %.3f s" % (new["seconds"], old["seconds"]))
    if new["rss_mb"] > old["rss_mb"] * HEAVIER:
        notes.append("%.0f MB of memory, published %.0f MB" % (new["rss_mb"], old["rss_mb"]))
    return ", ".join(notes)


def judge(report, what, now, before, blocking):
    """One measure against the published one: a worse translation stops the candidate when ``blocking``, else
    it is reported; slower or heavier is always only reported."""
    why = worse(now, before)
    if why and blocking:
        raise SystemExit("%s: worse than the published one: %s" % (what, why))
    for note in filter(None, (why, slower(now, before))):
        report["measured"].append("%s: %s" % (what, note))


def download(item, target):
    """A published file, checked against the catalog's sha256 and size."""
    data = fetch(item["url"], timeout=600)
    if len(data) != item["size"] or hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise ValueError("%s is not the file of the catalog" % item["url"])
    Path(target).write_bytes(data)


def published_model(entry, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for item in entry["files"]:
        download(item, folder / item["name"])
    return folder


# --- the candidate's build -------------------------------------------------------

def release_tag(root=ROOT):
    """The version the candidate ships in, as daily-maintenance.yml decides it (tools/prepare-maintenance.py):
    main's, while it is not published yet, else the next one."""
    version = re.search(r'^__version__ = "(\d+)\.(\d+)\.(\d+)"', (Path(root) / "ike" / "__init__.py").read_text("utf-8"),
                        re.M)
    major, minor, patch = map(int, version.groups())
    tagged = subprocess.run(["git", "tag", "-l", "v%d.%d.%d" % (major, minor, patch)], cwd=root,
                            capture_output=True, text=True).stdout.strip()
    return "v%d.%d.%d" % (major, minor, patch + (1 if tagged else 0))


def sample_models(catalog):
    """One model of every kind the catalog has, for a new runtime: a shared vocabulary, separate
    vocabularies, a target token, a pair through English."""
    kinds = {}
    for entry in catalog["models"]:
        names = {f["name"] for f in entry["files"]}
        kind = ("token" if entry.get("target_token") else
                "separate vocabularies" if "target_vocabulary.json" in names else
                "shared vocabulary (%s)" % entry["id"].split("/")[1].split("@")[0])
        kinds.setdefault(kind, entry)
    return kinds


def build_runtime(root, out, release, keep, python_versions=("python3.14", "python3.15")):
    """The new runtime, tried on published models of every kind against the published runtime; the
    models are not converted again."""
    report = {"verified": [], "not verified": [], "measured": []}
    catalog = json.loads(Path(keep).read_text("utf-8"))
    licence = models_tool(root).RUNTIME_LICENCE
    if all(item.get("licence") == licence and "/%s/" % release in item["url"] for item in catalog["runtime"].values()):
        # the candidate made on an earlier day: built and tried then, its files kept as that run's artifacts
        subprocess.run([sys.executable, str(Path(root) / MODELS_TOOL), str(out / "files"), "--release", release,
                        "--keep", str(keep)], check=True)
        report["verified"].append("the runtime of the candidate already made (%s): built and tried by that run"
                                  % ", ".join(sorted(catalog["runtime"])))
        return report
    published_catalog = json.loads((Path(root) / CATALOG).read_text("utf-8"))
    runtime = out / "runtime"
    result = subprocess.run(["bash", str(Path(root) / SCRIPT), str(runtime), *python_versions], capture_output=True)
    if result.returncode != 0:
        raise SystemExit(f"build-translate-runtime.sh failed with exit code {result.returncode}\n{result.stdout.decode()}\n{result.stderr.decode()}")
    tag = "cp%d%d" % sys.version_info[:2]
    archive = next(runtime.glob("ike-translate-runtime-*-%s.zip" % tag), None)
    old = published_catalog["runtime"].get(tag)
    if archive is None or old is None:
        raise SystemExit("no runtime archive for this Python (%s)" % tag)
    work = Path(tempfile.mkdtemp(prefix="ike-runtime-"))
    for name, source in (("new", archive), ("published", None)):
        if source is None:
            source = work / "published.zip"
            download(old, source)
        with zipfile.ZipFile(source) as zipped:
            zipped.extractall(work / name)
    samples = sample_models(published_catalog)
    for kind, entry in samples.items():
        try:
            folder = published_model(entry, work / "models" / entry["id"].replace("/", "_"))
        except (OSError, ValueError) as e:
            report["not verified"].append("%s (%s): not published yet (%s)" % (kind, entry["id"], e))
            continue
        before = measured(folder, entry["source"], entry["target"], entry.get("target_token"),
                          runtime=work / "published")
        for isa, env in ISAS:
            now = measured(folder, entry["source"], entry["target"], entry.get("target_token"), env=env,
                           runtime=work / "new")
            judge(report, "the new runtime, %s on %s (%s)" % (kind, isa, entry["id"]), now, before, isa == "AVX2")
            report["verified"].append("%s (%s) on the %s code path (forced on GitHub's processor)"
                                      % (kind, entry["id"], isa))
    # the worker itself, in its sandbox, with the new runtime (tests/test_local_translate_worker.py)
    first = next(iter(samples.values()))
    try:
        folder = published_model(first, work / "worker" / "model")
    except (OSError, ValueError) as e:
        report["not verified"].append("the worker in its sandbox: no published model (%s)" % e)
    else:
        for python in python_versions:
            minor = python.removeprefix("python3.")
            zipped = next(runtime.glob("ike-translate-runtime-*-cp3%s.zip" % minor), None)
            if zipped is None or not shutil.which(python):
                report["not verified"].append("the worker in its sandbox with %s: no %s here" % (python, python))
                continue
            env = dict(os.environ, IKE_TEST_CT2_RUNTIME=str(zipped), IKE_TEST_CT2_MODEL=str(folder),
                       IKE_TEST_CT2_PYTHON=shutil.which(python))
            done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", "-o",
                                   "addopts=", "tests/test_local_translate_worker.py::test_published_runtime_without_mkl"],
                                  cwd=root, env=env, capture_output=True, text=True)
            if done.returncode or "1 passed" not in done.stdout:
                raise SystemExit("the worker did not run with the new runtime (%s): %s"
                                 % (python, (done.stdout + done.stderr)[-800:]))
            report["verified"].append("the worker in its sandbox with the new runtime, %s (%s)" % (python, first["id"]))
    subprocess.run([sys.executable, str(Path(root) / MODELS_TOOL), str(out / "files"), "--release", release,
                    "--keep", str(keep), "--runtime", str(runtime)], check=True)
    shutil.rmtree(work, ignore_errors=True)
    return report


def build_models(root, out, release, keep):
    """Only the models whose revision changed, each against its published self."""
    report = {"verified": [], "not verified": [], "measured": []}
    before = json.loads((Path(root) / CATALOG).read_text("utf-8"))
    subprocess.run([sys.executable, str(Path(root) / MODELS_TOOL), str(out / "files"), "--release", release,
                    "--keep", str(keep)], check=True)
    after = json.loads((out / "files" / "translate-catalog.json").read_text("utf-8"))
    old = {e["id"]: e for e in before["models"]}
    work = Path(tempfile.mkdtemp(prefix="ike-models-"))
    for entry in after["models"]:
        names = [item["url"].rsplit("/", 1)[1] for item in entry["files"]]
        if not all((out / "files" / name).is_file() for name in names):
            if entry["files"][0]["url"].split("/")[-2] == release:
                report["verified"].append("%s: the model of the candidate already made, tried by that run"
                                          % entry["id"])
            continue                             # kept as it is
        folder = work / "new" / entry["id"].replace("/", "_")
        folder.mkdir(parents=True, exist_ok=True)
        for item, name in zip(entry["files"], names):
            shutil.copy(out / "files" / name, folder / item["name"])
        now = measured(folder, entry["source"], entry["target"], entry.get("target_token"))
        if entry["id"] in old:
            try:
                published = published_model(old[entry["id"]], work / "old" / entry["id"].replace("/", "_"))
            except (OSError, ValueError) as e:
                report["not verified"].append("%s against the published model: %s" % (entry["id"], e))
                continue
            then = measured(published, entry["source"], entry["target"], entry.get("target_token"))
            judge(report, "%s, the new revision" % entry["id"], now, then, True)
            report["verified"].append("%s: chrF %.1f (published %.1f), %.3f s, %.0f MB"
                                      % (entry["id"], now["chrf"], then["chrf"], now["seconds"], now["rss_mb"]))
        else:
            report["verified"].append("%s (new): chrF %.1f, %.3f s, %.0f MB"
                                      % (entry["id"], now["chrf"], now["seconds"], now["rss_mb"]))
    shutil.rmtree(work, ignore_errors=True)
    return report


def reusable(previous, root, release):
    """The catalog of the candidate already made on an earlier day (its branch), when every file it adds
    to main's is on this very release: then what it built and tried is kept, not built again (the same
    candidate is not pushed and tested again every day)."""
    if not previous or not Path(previous).is_file():
        return False
    try:
        earlier = json.loads(Path(previous).read_text("utf-8"))
        main = json.loads((Path(root) / CATALOG).read_text("utf-8"))
    except ValueError:
        return False
    known = {item["url"] for item in list(main["runtime"].values()) + [f for m in main["models"] for f in m["files"]]}
    added = [item["url"] for item in list(earlier["runtime"].values()) + [f for m in earlier["models"]
                                                                          for f in m["files"]]
             if item["url"] not in known]
    return all("/releases/download/%s/" % release in url for url in added)


def build(root, cid, out, release=None, previous=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    release = release or release_tag(root)
    keep = Path(previous) if reusable(previous, root, release) else Path(root) / CATALOG
    report = (build_runtime if cid == "translate-runtime" else build_models)(root, out, release, keep)
    shutil.copy(out / "files" / "translate-catalog.json", Path(root) / CATALOG)
    shutil.copy(out / "files" / "translate-catalog.json", out / "translate-catalog.json")
    report["release"] = release
    (out / "report.json").write_text(json.dumps(report, indent=1) + "\n", "utf-8")
    return report


# --- the files of the published releases ----------------------------------------

def published(root=ROOT, get=None):
    """Every file the catalog names on a published release is there, with its size; a release not
    published yet is "pending" (its files go with the signature, tools/publish.py)."""
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {"Authorization": "Bearer " + token} if token else {}
    get = get or (lambda url: json.loads(fetch(url, headers=headers)))
    catalog = json.loads((Path(root) / CATALOG).read_text("utf-8"))
    wanted = {}
    items = list(catalog["runtime"].values()) + [f for m in catalog["models"] for f in m["files"]]
    for item in items:
        tag, name = item["url"].split("/releases/download/")[1].split("/", 1)
        wanted.setdefault(tag, {})[name] = item["size"]
    report = {"present": 0, "missing": [], "pending": [], "unread": []}
    for tag, files in sorted(wanted.items(), key=lambda kv: vkey(kv[0])):
        try:
            assets = {a["name"]: a["size"] for a in get(GITHUB_RELEASE % (REPOSITORY, tag))["assets"]}
        except urllib.error.HTTPError as e:
            if e.code != 404:
                report["unread"].append("%s (HTTP %d)" % (tag, e.code))   # a limit of GitHub's: said, tried tomorrow
                continue
            report["pending"].append(tag)
            continue
        except (OSError, ValueError, KeyError) as e:
            report["unread"].append("%s (%s)" % (tag, type(e).__name__))
            continue
        for name, size in sorted(files.items()):
            if assets.get(name) == size:
                report["present"] += 1
            else:
                report["missing"].append("%s/%s" % (tag, name))
    return report


EXPIRE_DAYS = 14            # a file of a version not signed yet is built again this long before its artifact expires
ENGINE_WORKFLOWS = ("translate-engine.yml", "daily-maintenance.yml")     # tools/publish.py takes them from these
REBUILD_EVERY_DAYS = 2      # at most one rebuild in this many days: a rebuild that gives other files is said, not looped


def pending_files(catalog, pending):
    """{name: (sha256, size, tag)} of the files the catalog places on releases not published yet."""
    out = {}
    items = list(catalog["runtime"].values()) + [f for m in catalog["models"] for f in m["files"]]
    for item in items:
        tag, name = item["url"].split("/releases/download/")[1].split("/", 1)
        if tag in pending:
            out[name] = (item["sha256"], item["size"], tag)
    return out


def expiring(wanted, kept, now, days=EXPIRE_DAYS):
    """The files (of pending_files) whose newest kept artifact holding them with the same hash and size expires
    within `days`, or that none holds: {name: "YYYY-MM-DD" or "none"}. kept: [(expires_at ISO, {name: (sha256,
    size)})] of the artifacts translate-engine with their run's catalog, not expired (tools/publish.py takes the
    files from the same runs)."""
    import datetime as dt
    limit = now + dt.timedelta(days=days)
    out = {}
    for name, (sha256, size, _tag) in sorted(wanted.items()):
        ends = [dt.datetime.fromisoformat(exp.replace("Z", "+00:00")) for exp, files in kept
                if files.get(name) == (sha256, size)]
        best = max(ends) if ends else None
        if best is None or best <= limit:
            out[name] = best.strftime("%Y-%m-%d") if best else "none"
    return out


def _gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=False)


def kept_artifacts(work):
    """[(expires_at, {name: (sha256, size)})] of this repository's runs of ENGINE_WORKFLOWS (never a pull request's
    or a fork's) that kept the engine's files, with the catalog each kept (downloaded: read, never run)."""
    listing = _gh("api", "repos/%s/actions/artifacts?name=translate-engine&per_page=100" % REPOSITORY)
    out = []
    for art in json.loads(listing.stdout or "{}").get("artifacts", []):
        wr = art.get("workflow_run") or {}
        if art.get("expired") or not wr.get("id") or wr.get("head_repository_id") != wr.get("repository_id"):
            continue
        info = json.loads(_gh("api", "repos/%s/actions/runs/%d" % (REPOSITORY, wr["id"])).stdout or "{}")
        if info.get("path", "").rsplit("/", 1)[-1] not in ENGINE_WORKFLOWS or info.get("event") == "pull_request":
            continue
        own = Path(work) / ("catalog-%d" % wr["id"])
        if _gh("run", "download", str(wr["id"]), "--repo", REPOSITORY, "--name", "translate-catalog",
               "--dir", str(own)).returncode:
            continue
        try:
            theirs = json.loads((own / "translate-catalog.json").read_text("utf-8"))
        except (OSError, ValueError):
            continue
        files = {name: (sha, size) for name, (sha, size, _t) in pending_files(theirs, {
            i["url"].split("/releases/download/")[1].split("/", 1)[0]
            for i in list(theirs["runtime"].values()) + [f for m in theirs["models"] for f in m["files"]]}).items()}
        out.append((art.get("expires_at") or "", files))
    return out


def rebuild(runtime, now):
    """Starts translate-engine.yml on main (it builds what the published catalog does not hold, for main's
    version), at most once in REBUILD_EVERY_DAYS. Returns what it did, in words."""
    import datetime as dt
    runs = json.loads(_gh("api", "repos/%s/actions/workflows/translate-engine.yml/runs?branch=main&per_page=5"
                          % REPOSITORY).stdout or "{}").get("workflow_runs", [])
    since = now - dt.timedelta(days=REBUILD_EVERY_DAYS)
    recent = [r for r in runs if dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")) > since]
    if recent:
        return ("rebuilt already on %s and the files still expire: the new build is not byte-identical, a new "
                "candidate with its own tests is needed" % recent[0]["created_at"][:10]
                if all(r.get("status") == "completed" for r in recent) else "a rebuild is running")
    done = _gh("workflow", "run", "translate-engine.yml", "--repo", REPOSITORY, "--ref", "main",
               "-f", "runtime=%s" % ("true" if runtime else "false"))
    return "rebuild started" if done.returncode == 0 else "the rebuild could not start: " + done.stderr[-200:]


def markdown(report):
    """What the candidate's build really checked, and what it could not: for its pull request."""
    out = ["", "### What the Translation Engine's build checked (tools/translate-update.py)", "",
           "For the release `%s`. Checked for real on GitHub's runner:" % report.get("release", "?"), ""]
    out += ["- %s" % line for line in report.get("verified") or ["nothing"]]
    if report.get("not verified"):
        out += ["", "Not verified (said plainly, not counted as passed):", ""]
        out += ["- %s" % line for line in report["not verified"]]
    if report.get("measured"):
        out += ["", "Slower, heavier or worse on an old processor's path (measured and reported, never a reason "
                "to hold the update back):", ""]
        out += ["- %s" % line for line in report["measured"]]
    out += ["", "The SSE4.1 and AVX code paths are forced on GitHub's processor (CTranslate2's and oneDNN's own "
            "switches): the code of an old processor, not an old processor. The files are this run's artifacts "
            "(`translate-engine`, `translate-catalog`, 90 days); they reach users only with the next signed "
            "version.", ""]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("--json", type=Path)
    make = sub.add_parser("build")
    make.add_argument("--id", required=True, choices=("translate-runtime", "translate-models"))
    make.add_argument("--out", type=Path, required=True)
    make.add_argument("--release")
    make.add_argument("--previous", type=Path, help="the catalog of the candidate's branch, when it is open")
    pub = sub.add_parser("published")
    pub.add_argument("--json", type=Path)
    exp = sub.add_parser("expiring")
    exp.add_argument("--days", type=int, default=EXPIRE_DAYS)
    exp.add_argument("--json", type=Path)
    exp.add_argument("--rebuild", action="store_true")
    rep = sub.add_parser("report")
    rep.add_argument("file", type=Path)
    one = sub.add_parser("measure")
    one.add_argument("folder")
    one.add_argument("source")
    one.add_argument("target")
    one.add_argument("token")
    args = parser.parse_args(argv)
    if args.command == "measure":
        print(json.dumps(measure(args.folder, args.source, args.target, args.token or None)))
        return 0
    if args.command == "report":
        print(markdown(json.loads(args.file.read_text("utf-8"))))
        return 0
    if args.command == "check":
        result = {"translate-runtime": check_runtime(), "translate-models": check_models()}
        public = {k: {n: v for n, v in r.items() if not n.startswith("_")} for k, r in result.items()}
        text = json.dumps(public, indent=1)
        (args.json.write_text(text + "\n", "utf-8") if args.json else print(text))
        return 0
    if args.command == "expiring":
        import datetime as dt
        now = dt.datetime.now(dt.timezone.utc)
        catalog = json.loads((ROOT / CATALOG).read_text("utf-8"))
        wanted = pending_files(catalog, set(published()["pending"]))
        with tempfile.TemporaryDirectory() as work:
            soon = expiring(wanted, kept_artifacts(work), now, args.days) if wanted else {}
        result = {"pending_files": len(wanted), "expiring": soon, "action": ""}
        if soon and args.rebuild:
            runtime_files = {i["url"].rsplit("/", 1)[-1] for i in catalog["runtime"].values()}
            result["action"] = rebuild(any(name in runtime_files for name in soon), now)
        text = json.dumps(result, indent=1)
        (args.json.write_text(text + "\n", "utf-8") if args.json else print(text))
        if "not byte-identical" in result["action"]:
            print("::warning::%s" % result["action"], file=sys.stderr)
        return 0
    if args.command == "build":
        report = build(ROOT, args.id, args.out, args.release, args.previous)
        print(json.dumps(report, indent=1))
        return 0
    report = published()
    text = json.dumps(report, indent=1)
    (args.json.write_text(text + "\n", "utf-8") if args.json else print(text))
    if report["unread"]:
        print("::warning::releases of the translation catalog not read today: %s" % ", ".join(report["unread"]),
              file=sys.stderr)
    if report["missing"]:
        print("::error::files of the translation catalog missing from their release: %s"
              % ", ".join(report["missing"][:20]), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
