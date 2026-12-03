#!/usr/bin/env python3
"""The translation models of the I.K.E. Translation Engine, made again from their upstream.

Every model is an OPUS-MT model of the Helsinki-NLP research group, read from Hugging Face at a
pinned revision (the commit below, never "main"), converted to CTranslate2 with 8-bit weights and
published on I.K.E.'s own GitHub release. The browser then downloads it only when the user asks,
checked against the sha256 that ike/resources/translate-catalog.json carries in the signed update.

    tools/translate-models.py OUT_DIR --release TAG [--runtime DIR] [--only ID ...]

writes OUT_DIR/<asset> for every file of every model, and OUT_DIR/translate-catalog.json: the
catalog, with the release's download addresses, sizes and hashes of the models and, with --runtime,
of the runtime archives tools/build-translate-runtime.sh wrote in DIR (copied to OUT_DIR too).
That file goes to ike/resources/translate-catalog.json once the release is published.

Needs (only here, never in the browser): ctranslate2==4.9.1, sentencepiece, numpy, PyYAML; the
two "base" models also need torch and transformers (ct2-transformers-converter). Run it by hand:
it downloads about 1.5 GB and is not part of the tests.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPOSITORY = "NullSector-2077/IKE-Browser"
HF = "https://huggingface.co/Helsinki-NLP/%s/resolve/%s/%s"
LICENCE = "Apache-2.0"
ATTRIBUTION = "OPUS-MT, Helsinki-NLP (University of Helsinki), https://huggingface.co/Helsinki-NLP/%s"

# the "tiny" students of OpusDistillery: a regular transformer decoder (the Bergamot students with
# an SSRU decoder cannot be converted), one shared SentencePiece vocabulary, Apache-2.0
TINY = {
    "ar-en": ("opus-mt_tiny_ara-eng", "4f9a7d50764299154b8c09ca0a44e9835580b92b"),
    "ca-en": ("opus-mt_tiny_cat-eng", "a717a864a3452d0f6fdf8d9963e9d2741292ef1a"),
    "de-en": ("opus-mt_tiny_deu-eng", "d120fdfccd7ba4fadabdc8aba72b86acd473e2b2"),
    "el-en": ("opus-mt_tiny_ell-eng", "beff0d92479a72deff22f722ab28efa81d2ac8a9"),
    "es-en": ("opus-mt_tiny_spa-eng", "ca15fbd0a8412a473b95e010ad54429a7a34a7ba"),
    "fr-en": ("opus-mt_tiny_fra-eng", "2e635daccd920c96ead1e72aa7601595022317ee"),
    "it-en": ("opus-mt_tiny_ita-eng", "ac17655796ab9cd2f5916e3f454c9d09d9ea3a87"),
    "nl-en": ("opus-mt_tiny_nld-eng", "1d00eacd4a5d93382a60444a4c0f0d2ab46c9ddc"),
    "ru-en": ("opus-mt_tiny_rus-eng", "795b0b2fb13d17b917287421c15e0d70db9ba940"),
    "tr-en": ("opus-mt_tiny_tur-eng", "2deaeba77ed2b5e6d1ae2a27b6169b2db2d7f2cb"),
    "zh-en": ("opus-mt_tiny_zho-eng", "4ee3a9342aae4ca6fbae82c930b5dccff5dd68dd"),
    "en-ca": ("opus-mt_tiny_eng-cat", "9028c59be7e616dcf9311cafe1ad1d9f8e2e6f5e"),
    "en-de": ("opus-mt_tiny_eng-deu", "e17f484673f8c5a3e665b8f9e62ef69d0358b67d"),
    "en-el": ("opus-mt_tiny_eng-ell", "b32272cc8b550c78e77948c2621c06b84f382a82"),
    "en-es": ("opus-mt_tiny_eng-spa", "691fd47381a57d0de256a0e0b201bd83d1f48ba0"),
    "en-fr": ("opus-mt_tiny_eng-fra", "76f52e3bfce7d580e49dc69508c6c06c9c8fc562"),
    "en-it": ("opus-mt_tiny_eng-ita", "a57a1ff9699c611ecfa55a766f35f023d00806b9"),
    "en-nl": ("opus-mt_tiny_eng-nld", "c3303dc1c7a7aa1e622579013b5982dd87af53f0"),
    "en-ru": ("opus-mt_tiny_eng-rus", "3172938c8acb3f54ab522db1aaca1f12bf168322"),
    "en-tr": ("opus-mt_tiny_eng-tur", "daadff27d04f77a1f37b43ab4983ee50468ea7d7"),
}
# the older OPUS-MT "base" models: a direct route where a pivot through English loses too much
BASE = {
    "de-it": ("opus-mt-de-it", "9038fd00f2ee9f1671c14f5be664477f78222c39"),
    "es-it": ("opus-mt-es-it", "fceafc8047ea894bc73639e43638677ce8084ee4"),
}
VERSION = 1
RUNTIME_LICENCE = ("CTranslate2 4.9.1 (MIT), oneDNN 3.1.1 (Apache-2.0), SentencePiece 0.2.3 (Apache-2.0), "
                   "GCC's libgomp (GPL-3.0 with the GCC Runtime Library Exception)")


def fetch(repo, revision, name, target, attempts=4):
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(HF % (repo, revision, name), timeout=120) as reply, \
                    open(target, "wb") as out:
                shutil.copyfileobj(reply, out)
            return
        except OSError:                  # the CDN's redirect sometimes fails once
            if attempt == attempts - 1:
                raise
            time.sleep(5 * (attempt + 1))


def tool(name):
    found = shutil.which(name) or str(Path(sys.executable).parent / name)
    if not Path(found).exists():
        sys.exit("%s is missing: pip install ctranslate2==4.9.1 (and torch transformers for the base models)" % name)
    return found


def text_vocabulary(spm, target):
    """The Marian converter reads a text vocabulary, not the .spm file: one piece per line, by id."""
    import sentencepiece
    processor = sentencepiece.SentencePieceProcessor(model_file=str(spm))
    with open(target, "w", encoding="utf-8") as out:
        for i in range(processor.get_piece_size()):
            out.write("%s: %d\n" % (json.dumps(processor.id_to_piece(i), ensure_ascii=False), i))


def convert_tiny(repo, revision, work, output):
    weights, vocab, yml = work / "model.npz", work / "vocab.spm", work / "vocab.yml"
    fetch(repo, revision, "final.model.npz.best-perplexity.npz", weights)
    fetch(repo, revision, "vocab.spm", vocab)
    fetch(repo, revision, "README.md", work / "README.md")
    text_vocabulary(vocab, yml)
    subprocess.run([tool("ct2-marian-converter"), "--model_path", str(weights), "--vocab_paths", str(yml), str(yml),
                    "--output_dir", str(output), "--quantization", "int8"], check=True, stdout=subprocess.DEVNULL)
    shutil.copy(vocab, output / "vocab.spm")
    shutil.copy(work / "README.md", output / "README.md")


def convert_base(repo, revision, work, output):
    subprocess.run([tool("ct2-transformers-converter"), "--model", "Helsinki-NLP/" + repo, "--revision", revision,
                    "--output_dir", str(output), "--quantization", "int8",
                    "--copy_files", "source.spm", "target.spm", "README.md"], check=True, stdout=subprocess.DEVNULL)
    # Transformers' Marian tokenizer appends </s> itself: the converted model must do it too, or
    # the decoder never stops (the sentence repeated up to the length limit)
    config = output / "config.json"
    settings = json.loads(config.read_text("utf-8"))
    settings["add_source_eos"] = True
    config.write_text(json.dumps(settings, indent=2) + "\n", "utf-8")


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--release", required=True, help="the GitHub release tag the files are published on")
    parser.add_argument("--runtime", type=Path, help="the folder of tools/build-translate-runtime.sh's archives")
    parser.add_argument("--only", nargs="*", default=None, help="model ids such as en-it/tiny@1")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    licence = (ROOT / "licenses" / "NOTICE.onednn").read_text("utf-8")   # the plain Apache-2.0 text
    models = []
    for tier, table in (("fast", TINY), ("quality", BASE)):
        size = "tiny" if tier == "fast" else "base"
        for pair, (repo, revision) in table.items():
            model_id = "%s/%s@%d" % (pair, size, VERSION)
            if args.only and model_id not in args.only:
                continue
            source, target = pair.split("-")
            with tempfile.TemporaryDirectory() as temporary:
                work = Path(temporary)
                output = work / "model"
                (convert_tiny if tier == "fast" else convert_base)(repo, revision, work, output)
                (output / "LICENSE").write_text(licence, "utf-8")
                files = []
                for file in sorted(output.iterdir()):
                    asset = "%s-%s-%d.%s" % (pair, size, VERSION, file.name)
                    shutil.copy(file, args.out / asset)
                    files.append({"name": file.name, "url": "https://github.com/%s/releases/download/%s/%s"
                                  % (REPOSITORY, args.release, asset),
                                  "sha256": digest(file), "size": file.stat().st_size})
            models.append({"id": model_id, "source": source, "target": target, "tier": tier, "files": files,
                           "licence": LICENCE, "attribution": ATTRIBUTION % repo,
                           "source_revision": "huggingface.co/Helsinki-NLP/%s@%s" % (repo, revision)})
            print(model_id, sum(f["size"] for f in files) // (1 << 20), "MB")
    runtime = {}
    for archive in sorted(args.runtime.glob("ike-translate-runtime-*-cp*.zip")) if args.runtime else ():
        tag = archive.stem.rsplit("-", 1)[1]
        if archive.parent.resolve() != args.out.resolve():
            shutil.copy(archive, args.out / archive.name)
        runtime[tag] = {"url": "https://github.com/%s/releases/download/%s/%s" % (REPOSITORY, args.release, archive.name),
                        "sha256": digest(archive), "size": archive.stat().st_size, "licence": RUNTIME_LICENCE}
    catalog = {"version": 1, "runtime": runtime, "models": models}
    (args.out / "translate-catalog.json").write_text(json.dumps(catalog, indent=1, ensure_ascii=False) + "\n",
                                                     "utf-8")


if __name__ == "__main__":
    main()
