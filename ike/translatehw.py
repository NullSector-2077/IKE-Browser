"""Check CPU support and read the signed translation asset catalog."""

import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

CATALOG = Path(__file__).with_name("resources") / "translate-catalog.json"
MAX_FILE_SIZE = 512 * 1024 * 1024
MODEL_FILES = frozenset({
    "model.bin", "config.json", "shared_vocabulary.json", "source.spm",
    "target.spm", "vocab.spm", "source_vocabulary.json", "target_vocabulary.json", "LICENSE", "README.md",
})
PYTHON_TAGS = frozenset({"cp314", "cp315"})
LANGUAGE = r"[a-z]{2,3}(?:-[a-zA-Z0-9]{2,8})*"
MODEL_ID = rf"{LANGUAGE}-{LANGUAGE}/(?:tiny|base)@[1-9][0-9]*"
# the token a model serving several languages reads first to know which one to write (">>pol<<")
TARGET_TOKEN = r">>[a-z]{2,3}(?:_[A-Za-z]{2,4})?<<"
# the kinds of model: the small fast ones and the larger ones that translate better (1.1.42: chosen
# in Settings, Language)
TIERS = ("fast", "quality")


def cpu_flags(path="/proc/cpuinfo"):
    """Return flags common to every logical CPU reported by Linux."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return frozenset()
    flags = []
    for line in lines:
        key, _, value = line.partition(":")
        if key.strip() == "flags":
            flags.append(frozenset(value.split()))
    return frozenset.intersection(*flags) if flags else frozenset()


def cpu_features(path="/proc/cpuinfo"):
    """Report the instruction sets relevant to the engine."""
    flags = cpu_flags(path)
    return {
        "sse4_1": "sse4_1" in flags,
        "avx": "avx" in flags,
        "avx2": "avx2" in flags,
        "avx512": "avx512f" in flags,
    }


def engine_supported(path="/proc/cpuinfo"):
    """Return whether the engine can start and a reason when it cannot."""
    if "sse4_1" not in cpu_flags(path):
        return False, "The translation engine requires a processor with SSE4.1."
    return True, ""


def physical_cores(path="/sys/devices/system/cpu"):
    """Count distinct package/core pairs, with a logical CPU fallback."""
    roots = list(Path(path).glob("cpu[0-9]*/topology"))
    cores = set()
    for root in roots:
        try:
            package = int((root / "physical_package_id").read_text())
            core = int((root / "core_id").read_text())
        except (OSError, ValueError):
            return os.cpu_count() or 1
        if package < 0 or core < 0:
            return os.cpu_count() or 1
        cores.add((package, core))
    return len(cores) or os.cpu_count() or 1


def intra_threads(cores, battery=False):
    if battery or cores <= 2:
        return 1
    return 2 if cores <= 6 else min(4, cores - 1)


def _keys(value, required, optional=()):
    if not isinstance(value, dict) or not set(required) <= value.keys() <= set(required) | set(optional):
        raise ValueError("Invalid catalog fields")


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def validate_artifact(artifact):
    """Check the download fields shared by a runtime and a model file."""
    url = artifact.get("url")
    digest = artifact.get("sha256")
    size = artifact.get("size")
    if not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest):
        raise ValueError("Invalid catalog SHA-256")
    if type(size) is not int or not 0 < size <= MAX_FILE_SIZE:
        raise ValueError("Invalid catalog file size")
    if not isinstance(url, str) or any(c.isspace() or ord(c) < 32 for c in url) or "\\" in url:
        raise ValueError("Invalid catalog download URL")
    address = urlsplit(url)
    if address.scheme != "https" or not address.hostname or address.username is not None or address.fragment:
        raise ValueError("Catalog downloads require HTTPS URLs without credentials or fragments")
    if address.port == 0:
        raise ValueError("Invalid catalog download port")
    return artifact


def validate_model(model):
    _keys(model, {"id", "source", "target", "tier", "files", "licence", "attribution", "source_revision"},
          {"pivot", "target_token"})
    source, target = model["source"], model["target"]
    for language in (source, target):
        if not isinstance(language, str) or not re.fullmatch(LANGUAGE, language):
            raise ValueError("Invalid catalog language")
    model_id = model["id"]
    if source == target or not isinstance(model_id, str) or not re.fullmatch(MODEL_ID, model_id):
        raise ValueError("Invalid catalog model ID")
    if model_id.split("/")[0] != f"{source}-{target}":
        raise ValueError("Model ID must match its language pair")
    if model["tier"] not in TIERS or ("pivot" in model and model["pivot"] != "en"):
        raise ValueError("Invalid model tier or pivot")
    if "target_token" in model and not (isinstance(model["target_token"], str)
                                        and re.fullmatch(TARGET_TOKEN, model["target_token"])):
        raise ValueError("Invalid model target token")
    if not all(_nonempty(model[key]) for key in ("licence", "attribution", "source_revision")):
        raise ValueError("Missing model attribution or revision")
    if not isinstance(model["files"], list) or not model["files"]:
        raise ValueError("Model has no files")
    names = set()
    for artifact in model["files"]:
        _keys(artifact, {"name", "url", "sha256", "size"})
        name = artifact["name"]
        if not isinstance(name, str) or name not in MODEL_FILES or name in names:
            raise ValueError("Unexpected or duplicate model file")
        names.add(name)
        validate_artifact(artifact)
    if sum(artifact["size"] for artifact in model["files"]) > MAX_FILE_SIZE:
        raise ValueError("Model exceeds the total size limit")


def validate_catalog(catalog):
    _keys(catalog, {"version", "runtime", "models"})
    if type(catalog["version"]) is not int or catalog["version"] != 1:
        raise ValueError("Unsupported translation catalog version")
    _keys(catalog["runtime"], (), PYTHON_TAGS)
    for artifact in catalog["runtime"].values():
        _keys(artifact, {"url", "sha256", "size", "licence"})
        validate_artifact(artifact)
        if not _nonempty(artifact["licence"]):
            raise ValueError("Missing runtime licence")
    if not isinstance(catalog["models"], list):
        raise ValueError("Invalid model list")
    ids = set()
    for model in catalog["models"]:
        validate_model(model)
        if model["id"] in ids:
            raise ValueError("Duplicate model ID")
        ids.add(model["id"])
    return catalog


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate catalog key")
        result[key] = value
    return result


def load_catalog(path=CATALOG):
    with open(path, encoding="utf-8") as file:
        return validate_catalog(json.load(file, object_pairs_hook=_unique_pairs))


def chosen_tier(config):
    """The kind of model the user prefers (Settings, Language: "fast" unless "quality"; 1.1.42)."""
    return "quality" if config.get("translate_tier") == "quality" else "fast"


def choose_route(catalog, source, target, tier="fast"):
    """Return model entries in translation order, or an empty tuple. A pair with a model of the
    preferred tier uses it; a pair with none uses the other one (most languages have only one)."""
    def direct(src, dst):
        candidates = [
            model for model in catalog["models"]
            if model["source"] == src and model["target"] == dst
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda model: (
            model["tier"] == tier, int(model["id"].rsplit("@", 1)[1]), model["id"],
        ))

    if source == target:
        return ()
    model = direct(source, target)
    if model is not None:
        return (model,)
    if "en" not in (source, target):
        first, second = direct(source, "en"), direct("en", target)
        if first is not None and second is not None:
            return first, second
    return ()
