#!/usr/bin/env python3
"""The translation models of the I.K.E. Translation Engine, made again from their upstream.

Every model is an OPUS-MT model of the Helsinki-NLP research group, read from Hugging Face at a
pinned revision (the commit below, never "main"), or from the group's original archive checked
against its sha256, converted to CTranslate2 with 8-bit weights, tried on sample sentences and
published on I.K.E.'s own GitHub release. The browser then downloads it only when the user asks,
checked against the sha256 that ike/resources/translate-catalog.json carries in the signed update.

    tools/translate-models.py OUT_DIR --release TAG [--keep CATALOG] [--runtime DIR] [--only ID ...]
                              [--shard I/N]
    tools/translate-models.py OUT_DIR --release TAG --keep CATALOG --merge PART_DIR ... [--runtime DIR]

writes OUT_DIR/<asset> for every file of every model it builds, and OUT_DIR/translate-catalog.json:
the catalog, with the release's download addresses, sizes and hashes of the models and, with
--runtime, of the runtime archives tools/build-translate-runtime.sh wrote in DIR (copied to OUT_DIR
too). With --keep, the models of the published catalog that are still the same model (same
revision, same target token) and its runtime are kept as they are, never built or published again.
--shard builds one part of the rest (a part's catalog holds only its own models); --merge joins the
parts into the catalog, which goes to ike/resources/translate-catalog.json once the release is
published.

Needs (only here, never in the browser): ctranslate2 at the version tools/build-translate-runtime.sh pins
(CT2_VERSION), sentencepiece, numpy, PyYAML; the "base" models also need torch and transformers
(ct2-transformers-converter). Run by .github/workflows/translate-engine.yml; not part of the tests.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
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
# The OPUS-MT "base" models (opus-mt-..., Apache-2.0): repository: (revision, {pair: target token}).
# A model trained for several languages serves each through its own catalog entry, all naming the
# same files; one that writes several languages is told which by its target token (">>hrv<<").
BASE = {
    # direct routes to Italian, where a pivot through English loses too much (1.1.41)
    "opus-mt-de-it": ("9038fd00f2ee9f1671c14f5be664477f78222c39", {"de-it": None}),
    "opus-mt-es-it": ("fceafc8047ea894bc73639e43638677ce8084ee4", {"es-it": None}),
    # the quality tier of the pairs that have a fast model, where it translates better (1.1.42, COMET
    # on FLORES-200; Catalan and Greek to English keep only their fast model, which was better)
    "opus-mt-ar-en": ("c5b2a50db78d6be98ae207223f8d4f63bc7a0ff1", {"ar-en": None}),
    "opus-mt-de-en": ("1a922f3b32a8e809e17a47d4b32142d8105924e5", {"de-en": None}),
    "opus-mt-es-en": ("c96e2c5399ebfae4fc43d9669556b9afa74bb69d", {"es-en": None}),
    "opus-mt-it-en": ("42556a0848fc726f4d27399f20b19ff6f01afe11", {"it-en": None}),
    "opus-mt-nl-en": ("48af999f2c59b10c05ca6e008dcedc07677a9b15", {"nl-en": None}),
    "opus-mt-ru-en": ("fbd6dc73284f95536648512cc21d57f19191961a", {"ru-en": None}),
    "opus-mt-zh-en": ("cf109095479db38d6df799875e34039d4938aaa6", {"zh-en": None}),
    "opus-mt-en-de": ("6183067f769a302e3861815543b9f312c71b0ca4", {"en-de": None}),
    "opus-mt-en-nl": ("8aad73b34ff36c090e7fc8a2eb7e2e7cca235d31", {"en-nl": None}),
    "opus-mt-en-ru": ("bb09c99d180016eac6819df3dae68edb1690fdee", {"en-ru": None}),
    # into English
    "opus-mt-af-en": ("53646a6a13842af0ca3b055ad92e913c65e9d803", {"af-en": None}),
    "opus-mt-az-en": ("e1cd7fd0daa6b9ce0130d51215c2b7b4a9c1c052", {"az-en": None}),
    "opus-mt-bg-en": ("8a944b4e892d77f7442095cb960d5c1a794766a5", {"bg-en": None}),
    "opus-mt-bn-en": ("098d427088fba65d683639e91742c783cc7c1434", {"bn-en": None}),
    "opus-mt-cs-en": ("577d2053d249b476aefec9524a37ec945ccbd331", {"cs-en": None}),
    "opus-mt-da-en": ("0960cff506758772cf23186b941305e0afeb43c5", {"da-en": None}),
    "opus-mt-et-en": ("8affd1fe86798b57bc7c63ee9d7ead91c02ba090", {"et-en": None}),
    "opus-mt-eu-en": ("91766ac1095dd39f9225a730a9c4fb4148f46648", {"eu-en": None}),
    "opus-mt-fi-en": ("c4d8fff0f8f00b637f0578666f35cdacef354778", {"fi-en": None}),
    "opus-mt-gl-en": ("f61d093dcbe0737c6d8955a35ef7eb476193bb9a", {"gl-en": None}),
    "opus-mt-hi-en": ("a7d96a16729f812578bd55e7366147beda625d86", {"hi-en": None}),
    "opus-mt-hu-en": ("cdf0ec884dc05cf435cef756dbf05a91c877f105", {"hu-en": None}),
    "opus-mt-hy-en": ("79b0a5051bdb77155f96bb5f091c054ff575b04b", {"hy-en": None}),
    "opus-mt-id-en": ("9a7f1b0d0dfe0a92ba691030b01d6f23f966e7ec", {"id-en": None}),
    "opus-mt-is-en": ("9c8013f3466cda98e801d63e607120c6178baa13", {"is-en": None}),
    "opus-mt-ja-en": ("0770961a39ba6bd66305b149c3f4110bcafca2e6", {"ja-en": None}),
    "opus-mt-ka-en": ("b609b8bb802c0402e296ee3cd3ec3d3cc3ae813a", {"ka-en": None}),
    "opus-mt-ko-en": ("e42d1f41b66194e6d10512f8a27bebc1f4f5097e", {"ko-en": None}),
    "opus-mt-lv-en": ("580a8981c4e566c1ca84b176d286c0c42b82a7c6", {"lv-en": None}),
    "opus-mt-mk-en": ("50c340f5ae03ef95ba00be06160db419b8d2e727", {"mk-en": None}),
    "opus-mt-mr-en": ("c0ec0f65f03e82cfacf1cb53f56b96cb65fd2c8f", {"mr-en": None}),
    "opus-mt-pl-en": ("7f2bb874fdfb6139f9842b91a9b75c4a6c93401c", {"pl-en": None}),
    "opus-mt-sk-en": ("dd1de0d53e787147ac621680946dd55966049354", {"sk-en": None}),
    "opus-mt-sq-en": ("10c8d34bcc202e0d8d75bd454b5e34bbea4c2909", {"sq-en": None}),
    "opus-mt-sv-en": ("202cf6240046bd8b6d08c207ee751ffd630d7ba8", {"sv-en": None}),
    "opus-mt-th-en": ("0fff80be1c3f40d6180efd59f566ece956ace689", {"th-en": None}),
    "opus-mt-uk-en": ("1b9a2a0d1aa2a329d8476d2be5c7b0b27d5397b0", {"uk-en": None}),
    "opus-mt-ur-en": ("1425fec421641ff8b064596e77d42a2450d684c2", {"ur-en": None}),
    "opus-mt-vi-en": ("c8d2853e77f5fae31124d993e0b35176b1c8914e", {"vi-en": None}),
    "opus-mt-tl-en": ("8d2dee91f8b3fa48dda8ec06ee2af8f24970dcbc", {"fil-en": None}),
    "opus-mt-swc-en": ("fd30f0575e2037990cb26de0774c9d000908551b", {"sw-en": None}),
    "opus-mt-sem-en": ("4336afd500a7bcd79e8e2e8006d33f353a30c0de", {"he-en": None}),
    "opus-mt-ROMANCE-en": ("e9ca9975e3972afd80732f08ce01d3a1339f47f8", {"pt-en": None, "ro-en": None}),
    "opus-mt-zle-en": ("5bd80e7c9797a2f4883b5fc491d22a4e8ecebc8b", {"be-en": None}),
    "opus-mt-zls-en": ("0fa2159dec13aa571be0cef74f43758237de08ab", {"bs-en": None, "hr-en": None, "sl-en": None, "sr-en": None}),
    "opus-mt-bat-en": ("2de169298a5cbe96fa801215adb5b9b2d06866f8", {"lt-en": None}),
    "opus-mt-gmq-en": ("82e9a0a21f1393f58f3a12dfee196adf058d1236", {"nb-en": None}),
    "opus-mt-dra-en": ("619712578b75d80f1603cace0e5d35e94c3da538", {"ta-en": None}),
    # from English
    "opus-mt-en-af": ("6bb29b2752ad425fae1ecdaba201e2de636ecc24", {"en-af": None}),
    "opus-mt-en-az": ("44fe1635d4adb21b31c2ae6e1a2e287a97a16bc2", {"en-az": None}),
    "opus-mt-en-cs": ("2820c6a540ddc2b7c4ea4c95c39b3150bd3ac27e", {"en-cs": None}),
    "opus-mt-en-da": ("55d88cdf73ba0a7fe1e38f4bcf33ddbc26333ea5", {"en-da": None}),
    "opus-mt-en-et": ("624b0dc8ad8f4a620ebb6331f06bc47937471f08", {"en-et": None}),
    "opus-mt-en-eu": ("d0aea41286540e4bc3af139a58d1c7ab39725d1b", {"en-eu": None}),
    "opus-mt-en-fi": ("2f68f12519005b50f9e1afe6fd57b13add55e156", {"en-fi": None}),
    "opus-mt-en-gl": ("575ae96e7ba8684206f5ef093d87d6e1b36869c6", {"en-gl": None}),
    "opus-mt-en-he": ("b3df900afbb13bc343b0d28a03ac6f7990091f54", {"en-he": None}),
    "opus-mt-en-hi": ("75d7f7c9232b2891c7d65fe4ef635616c72be867", {"en-hi": None}),
    "opus-mt-en-hu": ("f2ee4d3f21c0ec85db4eb55d00b3ecc55fbd9d9b", {"en-hu": None}),
    "opus-mt-en-hy": ("b2c0859636704eda4686589e3acda6405c5e6339", {"en-hy": None}),
    "opus-mt-en-id": ("6e4c52d61a6b16fe3509b0267cbfec65011b860b", {"en-id": None}),
    "opus-mt-en-is": ("5fd990e8cfe41bcf3169ff12d0ffbe5910a3b897", {"en-is": None}),
    "opus-mt-en-mk": ("24245504cfac992ddce76a26e7bfdeb3c248e99f", {"en-mk": None}),
    "opus-mt-en-mr": ("278873c7c6d7ef71072f8af040c91d1b5422ad88", {"en-mr": None}),
    "opus-mt-en-ro": ("96e8fea9e44dae942c2e8a9078dc1615dd871ed9", {"en-ro": None}),
    "opus-mt-en-sk": ("04d19ccd4566720bceeff93623d5cf93be659816", {"en-sk": None}),
    "opus-mt-en-sq": ("3fb16c7fae5d3293060997dff628656de259d46e", {"en-sq": None}),
    "opus-mt-en-sv": ("cec444c9ac08a87fcfcd172f2e6be8e112fda53c", {"en-sv": None}),
    "opus-mt-en-sw": ("28780399d37e1161afc94577a717d7fcfa54fecc", {"en-sw": None}),
    "opus-mt-en-uk": ("634fdc4b28bf0c8a1d4359cbbcfb29190a09dc0e", {"en-uk": None}),
    "opus-mt-en-ur": ("ceb6e22b680f55eda918c3612200ace766898456", {"en-ur": None}),
    "opus-mt-en-tl": ("e46e1761492cb6a6fb9515a72bb55ca654815ca5", {"en-fil": None}),
    "opus-tatoeba-en-ja": ("3a282648cb991174f3c423e376aff3a13e5edaaf", {"en-ja": None}),
    # a model writing several languages, told which one by the token before the text
    "opus-mt-en-ar": ("03087980e8ce753d64b3248ed0a912444545b840", {"en-ar": ">>ara<<"}),
    "opus-mt-en-zh": ("408d9bc410a388e1d9aef112a2daba955b945255", {"en-zh": ">>cmn_Hans<<"}),
    "opus-mt-en-bg": ("d7d00466d7bfc970cbb30d71b6c438fb8290faa4", {"en-bg": ">>bul<<"}),
    "opus-mt-en-vi": ("989c9fb9ec63987901022baf0182dcec3e149be6", {"en-vi": ">>vie<<"}),
    "opus-mt-en-zle": ("9cfcf67ac58a65f5e4c6a4bc77b0ad2644599c14", {"en-be": ">>bel<<"}),
    "opus-mt-en-iir": ("520698836b7389df39c0c4251e12f52a168f67a9", {"en-bn": ">>ben<<"}),
    "opus-mt-en-zls": ("f127a88f95d3550a38f6fe8075f91d0548220f3a", {"en-bs": ">>bos_Latn<<", "en-hr": ">>hrv<<", "en-sl": ">>slv<<", "en-sr": ">>srp_Cyrl<<"}),
    "opus-mt-en-bat": ("25dcda35adeb25b398324bc032530e029e55c8d4", {"en-lt": ">>lit<<", "en-lv": ">>lav<<"}),
    "opus-mt-en-gmq": ("1011a691a63e61b4beb68d47332790e072f685f0", {"en-nb": ">>nob<<"}),
    "opus-mt-en-zlw": ("92ffd5aa936924688bd715b26d6bb75393082c03", {"en-pl": ">>pol<<"}),
    "opus-mt-en-ROMANCE": ("f8f3a28e8b6272d0ccc0290b832f699e154ae431", {"en-pt": ">>pt_br<<"}),
}
# The larger OPUS-MT "tc-big" models (transformer-big, CC BY 4.0 on their model cards): the quality tier
# where they translate clearly better than "base" (1.1.42, COMET on FLORES-200; Hugging Face's copies
# of tc-big Greek, Italian and Arabic to English write nonsense and are not used): repository:
# (revision, {pair: target token}).
BIG = {
    "opus-mt-tc-big-en-it": ("592d2cfb0797867f1dd223e49141de051faa65c7", {"en-it": None}),
    "opus-mt-tc-big-en-fr": ("6e062862ced6f5622a589ab2aadc2a1d4978db78", {"en-fr": None}),
    "opus-mt-tc-big-en-es": ("8f4d4924189681076e9c642b2fd85278d793fd4d", {"en-es": None}),
    "opus-mt-tc-big-en-el": ("bb9aa4d8929451dd2396f399f7aa184c788d565b", {"en-el": None}),
    "opus-mt-tc-big-en-tr": ("e539fc16a8a1a0ea5950eb339b595bfcce990e90", {"en-tr": None}),
    "opus-mt-tc-big-fr-en": ("5fa3b3c9fa3bcd65fbf31206c3ec7419c9d9cd7d", {"fr-en": None}),
    "opus-mt-tc-big-tr-en": ("2261c8fc7b1af59caee87f8ff0ecf3fbccfe8391", {"tr-en": None}),
}
BIG_LICENCE = "CC-BY-4.0"
# The models Hugging Face holds a broken copy of, made from their original Marian archive
# (Tatoeba-MT, University of Helsinki), checked against its sha256: archive: (sha256, {pair: token}).
# en->ko: Hugging Face's opus-mt-tc-big-en-ko lost its separate target vocabulary and writes nonsense.
MARIAN = {
    "eng-kor/opusTCv20210807-sepvoc_transformer-big_2022-07-28.zip": (
        "41f771fa28e864428dd7589992867b2b6dfa402f1191670e818e019dddfceef7", {"en-ko": None}, "CC-BY-4.0"),
}
TATOEBA = "https://object.pouta.csc.fi/Tatoeba-MT-models/"
VERSION = 1
RUNTIME_LICENCE = (
    "CTranslate2 4.9.5 (MIT), oneDNN 3.15 (Apache-2.0), pybind11 2.13.6 (BSD-3-Clause), spdlog 1.17.0 (MIT), "
    "cpu_features 0.11.0 (Apache-2.0), SentencePiece 0.2.3 (Apache-2.0), CTranslate2's headers (MIT, zlib, "
    "BSD-2-Clause), GCC's libgomp (GPL-3.0 with the GCC Runtime Library Exception)")
# the letters a model's output must mostly be written in (Latin for every other language)
SCRIPTS = {
    "ar": "؀-ۿ", "ur": "؀-ۿ", "he": "֐-׿", "hy": "԰-֏",
    "el": "Ͱ-Ͽἀ-῿", "hi": "ऀ-ॿ", "mr": "ऀ-ॿ", "bn": "ঀ-৿",
    "ja": "぀-ヿ一-鿿", "zh": "一-鿿", "ko": "가-힯",
    **dict.fromkeys(("ru", "uk", "bg", "be", "mk", "sr"), "Ѐ-ӿ"),
}
LATIN = "A-Za-zÀ-ɏḀ-ỿ"


def fetch(url, target, attempts=4):
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(url, timeout=120) as reply, open(target, "wb") as out:
                shutil.copyfileobj(reply, out)
            return
        except OSError:                  # the CDN's redirect sometimes fails once
            if attempt == attempts - 1:
                raise
            time.sleep(5 * (attempt + 1))


def tool(name):
    found = shutil.which(name) or str(Path(sys.executable).parent / name)
    if not Path(found).exists():
        sys.exit("%s is missing: pip install ctranslate2 at CT2_VERSION of tools/build-translate-runtime.sh "
                 "(and torch transformers for the base models)" % name)
    return found


def text_vocabulary(pieces, target):
    """The Marian converter reads a text vocabulary: one piece per line, with its id."""
    with open(target, "w", encoding="utf-8") as out:
        for i, piece in enumerate(pieces):
            out.write("%s: %d\n" % (json.dumps(piece, ensure_ascii=False), i))


def convert_tiny(repo, revision, work, output):
    import sentencepiece
    weights, vocab, yml = work / "model.npz", work / "vocab.spm", work / "vocab.yml"
    fetch(HF % (repo, revision, "final.model.npz.best-perplexity.npz"), weights)
    fetch(HF % (repo, revision, "vocab.spm"), vocab)
    fetch(HF % (repo, revision, "README.md"), work / "README.md")
    processor = sentencepiece.SentencePieceProcessor(model_file=str(vocab))
    text_vocabulary([processor.id_to_piece(i) for i in range(processor.get_piece_size())], yml)
    subprocess.run([tool("ct2-marian-converter"), "--model_path", str(weights), "--vocab_paths", str(yml), str(yml),
                    "--output_dir", str(output), "--quantization", "int8"], check=True, stdout=subprocess.DEVNULL)
    shutil.copy(vocab, output / "vocab.spm")
    shutil.copy(work / "README.md", output / "README.md")


def convert_base(repo, revision, work, output):
    # the checkpoint goes to this model's own folder, removed with it: a few GB over a whole build
    subprocess.run([tool("ct2-transformers-converter"), "--model", "Helsinki-NLP/" + repo, "--revision", revision,
                    "--output_dir", str(output), "--quantization", "int8",
                    "--copy_files", "source.spm", "target.spm", "README.md"], check=True, stdout=subprocess.DEVNULL,
                   env={**os.environ, "HF_HOME": str(work / "hf")})
    # Transformers' Marian tokenizer appends </s> itself: the converted model must do it too, or
    # the decoder never stops (the sentence repeated up to the length limit)
    config = output / "config.json"
    settings = json.loads(config.read_text("utf-8"))
    settings["add_source_eos"] = True
    config.write_text(json.dumps(settings, indent=2) + "\n", "utf-8")


def convert_marian(archive, sha256, work, output):
    """An original Marian archive: its weights, its own source and target vocabularies."""
    package = work / "model.zip"
    fetch(TATOEBA + archive, package)
    if digest(package) != sha256:
        sys.exit("%s is not the archive this tool was written for" % archive)
    with zipfile.ZipFile(package) as zipped:
        names = zipped.namelist()
        weights = [n for n in names if n.endswith(".npz.best-perplexity.npz")]
        vocabs = [n for n in names if n.endswith((".src.vocab", ".trg.vocab"))]
        if len(weights) != 1 or len(vocabs) != 2:
            sys.exit("%s: unexpected archive content" % archive)
        for name in [*weights, *sorted(vocabs), "source.spm", "target.spm", "README.md", "LICENSE"]:
            if "/" in name or name.startswith("."):
                sys.exit("%s: unexpected path %s" % (archive, name))
            zipped.extract(name, work)
    package.unlink()
    ymls = []
    for name in sorted(vocabs):                                  # .src.vocab, then .trg.vocab
        pieces = (work / name).read_text("utf-8").split("\n")
        ymls.append(work / (name + ".yml"))
        text_vocabulary(pieces[:-1] if pieces[-1] == "" else pieces, ymls[-1])
    subprocess.run([tool("ct2-marian-converter"), "--model_path", str(work / weights[0]), "--vocab_paths",
                    *map(str, ymls), "--output_dir", str(output), "--quantization", "int8"],
                   check=True, stdout=subprocess.DEVNULL)
    for name in ("source.spm", "target.spm", "README.md", "LICENSE"):
        shutil.copy(work / name, output / name)


def check(output, source, target, token):
    """The converted model translates sample sentences into the right language and script; the
    result goes to the log. A model that needs a target token has one, and it knows it."""
    import ctranslate2
    import sentencepiece
    sys.path.insert(0, str(ROOT))
    from ike.langdetect import SAMPLES
    readme = (output / "README.md").read_text("utf-8")
    if ("language token is required" in readme) != bool(token):
        sys.exit("%s-%s: the target token does not match the model card" % (source, target))
    vocabulary = output / ("shared_vocabulary.json" if (output / "shared_vocabulary.json").exists()
                           else "source_vocabulary.json")
    if token and token not in json.loads(vocabulary.read_text("utf-8")):
        sys.exit("%s-%s: %s is not in the model's vocabulary" % (source, target, token))
    shared = output / "vocab.spm"
    reader = sentencepiece.SentencePieceProcessor(
        model_file=str(shared if shared.exists() else output / "source.spm"))
    writer = sentencepiece.SentencePieceProcessor(
        model_file=str(shared if shared.exists() else output / "target.spm"))
    sentences = [s for s in re.split(r"(?<=[.!?。।։۔])\s*", SAMPLES[source]) if s.strip()]
    translator = ctranslate2.Translator(str(output), device="cpu", compute_type="int8")
    rows = [([token] if token else []) + reader.encode(s, out_type=str) for s in sentences]
    results = [writer.decode(r.hypotheses[0]) for r in translator.translate_batch(rows, beam_size=2)]
    letters = re.compile("[%s]" % SCRIPTS.get(target, LATIN))
    for sentence, result in zip(sentences, results):
        print("   ", sentence, "->", result)
        words = result.split()
        repeated = any(len(set(words[i:i + 4])) == 1 for i in range(len(words) - 3))
        alphabetic = [c for c in result if c.isalpha()]
        if not alphabetic or "⁇" in result or "<unk>" in result or repeated \
                or len(letters.findall(result)) < len(alphabetic) / 2:
            sys.exit("%s-%s: the model does not translate (%r)" % (source, target, result))


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def units():
    """Every model to publish, in the catalog's order: one conversion serving one or more pairs."""
    found = []
    for pair, (repo, revision) in TINY.items():
        found.append({"stem": pair, "size": "tiny", "tier": "fast", "pairs": {pair: None}, "licence": LICENCE,
                      "attribution": ATTRIBUTION % repo,
                      "revision": "huggingface.co/Helsinki-NLP/%s@%s" % (repo, revision),
                      "convert": (convert_tiny, repo, revision)})
    for repo, (revision, pairs) in BASE.items():
        found.append({"stem": repo.removeprefix("opus-mt-").removeprefix("opus-"), "size": "base",
                      "tier": "quality", "pairs": pairs, "licence": LICENCE, "attribution": ATTRIBUTION % repo,
                      "revision": "huggingface.co/Helsinki-NLP/%s@%s" % (repo, revision),
                      "convert": (convert_base, repo, revision)})
    for repo, (revision, pairs) in BIG.items():
        found.append({"stem": repo.removeprefix("opus-mt-"), "size": "base", "tier": "quality", "pairs": pairs,
                      "licence": BIG_LICENCE, "licence_file": "LICENSE.cc-by-4.0",
                      "attribution": ATTRIBUTION % repo,
                      "revision": "huggingface.co/Helsinki-NLP/%s@%s" % (repo, revision),
                      "convert": (convert_base, repo, revision)})
    for archive, (sha256, pairs, licence) in MARIAN.items():
        found.append({"stem": next(iter(pairs)), "size": "base", "tier": "quality", "pairs": pairs,
                      "licence": licence, "attribution": "OPUS-MT, Helsinki-NLP (University of Helsinki), "
                      "Tatoeba-MT models, " + TATOEBA + archive,
                      "revision": "%s%s#sha256=%s" % (TATOEBA.removeprefix("https://"), archive, sha256),
                      "convert": (convert_marian, archive, sha256)})
    for unit in found:
        unit["ids"] = ["%s/%s@%d" % (pair, unit["size"], VERSION) for pair in unit["pairs"]]
    return found


def entries(unit, files):
    made = []
    for pair, model_id in zip(unit["pairs"], unit["ids"]):
        source, target = pair.split("-")
        entry = {"id": model_id, "source": source, "target": target, "tier": unit["tier"], "files": files,
                 "licence": unit["licence"], "attribution": unit["attribution"], "source_revision": unit["revision"]}
        if unit["pairs"][pair]:
            entry["target_token"] = unit["pairs"][pair]
        made.append(entry)
    return made


def build(unit, out, release, licence):
    convert, *source = unit["convert"]
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        output = work / "model"
        convert(*source, work, output)
        if not (output / "LICENSE").exists():         # the model's own licence text (Apache-2.0 or CC BY 4.0)
            text = (ROOT / "licenses" / unit["licence_file"]).read_text("utf-8") if "licence_file" in unit else licence
            (output / "LICENSE").write_text(text, "utf-8")
        for pair, token in unit["pairs"].items():
            check(output, *pair.split("-"), token)
        files = []
        for file in sorted(output.iterdir()):
            asset = "%s-%s-%d.%s" % (unit["stem"], unit["size"], VERSION, file.name)
            shutil.copy(file, out / asset)
            files.append({"name": file.name, "url": "https://github.com/%s/releases/download/%s/%s"
                          % (REPOSITORY, release, asset), "sha256": digest(file), "size": file.stat().st_size})
    print(", ".join(unit["ids"]), sum(f["size"] for f in files) // (1 << 20), "MB", flush=True)
    return entries(unit, files)


def kept(unit, earlier):
    """The unit's entries of the catalog already published, when they are this very model."""
    if not all(model_id in earlier for model_id in unit["ids"]):
        return None
    old = [earlier[model_id] for model_id in unit["ids"]]
    same = all(entry["source_revision"] == unit["revision"] and entry.get("target_token") == unit["pairs"][pair]
               for entry, pair in zip(old, unit["pairs"]))
    return old if same else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--release", required=True, help="the GitHub release tag the new files are published on")
    parser.add_argument("--keep", type=Path, help="the published catalog: its models and runtime stay as they are")
    parser.add_argument("--runtime", type=Path, help="the folder of tools/build-translate-runtime.sh's archives")
    parser.add_argument("--only", nargs="*", default=None, help="model ids such as en-it/tiny@1")
    parser.add_argument("--shard", help="I/N: build only the I-th of N parts of the models to make")
    parser.add_argument("--merge", type=Path, nargs="+", help="join the parts other runs built into one catalog")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    licence = (ROOT / "licenses" / "NOTICE.onednn").read_text("utf-8")   # the plain Apache-2.0 text
    earlier = json.loads(args.keep.read_text("utf-8")) if args.keep else {"runtime": {}, "models": []}
    published = {entry["id"]: entry for entry in earlier["models"]}
    parts = {}
    for folder in args.merge or ():
        for entry in json.loads((folder / "translate-catalog.json").read_text("utf-8"))["models"]:
            if entry["files"][0]["url"].split("/")[-2] == args.release:
                parts[entry["id"]] = (entry, folder)
    todo, models = [], []                # models: published entries, and the units still to build
    for unit in units():
        old = kept(unit, published)
        if old is not None:
            models += old
        elif args.merge:
            if not all(model_id in parts for model_id in unit["ids"]):
                sys.exit("no part built %s" % ", ".join(unit["ids"]))
            for model_id in unit["ids"]:
                entry, folder = parts[model_id]
                for file in entry["files"]:
                    name = file["url"].rsplit("/", 1)[1]
                    if not (args.out / name).exists():
                        try:                     # gigabytes: a link where it can, no second copy
                            os.link(folder / name, args.out / name)
                        except OSError:
                            shutil.copy(folder / name, args.out / name)
                models.append(entry)
        elif not args.only or set(unit["ids"]) & set(args.only):
            todo.append(unit)
            models.append(unit)
    if args.shard:                       # a part holds only what it built
        index, count = map(int, args.shard.split("/"))
        todo = todo[index::count]
        models = todo
    built = {id(unit): build(unit, args.out, args.release, licence) for unit in todo}
    models = [entry for item in models for entry in (built[id(item)] if "convert" in item else [item])]
    runtime = {}
    for archive in sorted(args.runtime.glob("ike-translate-runtime-*-cp*.zip")) if args.runtime else ():
        tag = archive.stem.rsplit("-", 1)[1]
        if archive.parent.resolve() != args.out.resolve():
            shutil.copy(archive, args.out / archive.name)
        runtime[tag] = {"url": "https://github.com/%s/releases/download/%s/%s" % (REPOSITORY, args.release, archive.name),
                        "sha256": digest(archive), "size": archive.stat().st_size, "licence": RUNTIME_LICENCE}
    catalog = {"version": 1, "runtime": runtime or earlier["runtime"], "models": models}
    (args.out / "translate-catalog.json").write_text(json.dumps(catalog, indent=1, ensure_ascii=False) + "\n",
                                                     "utf-8")


if __name__ == "__main__":
    main()
