# Translation Engine: reaching I.K.E.'s 60 languages (study, 2026-12-03)

A documentary study, at the owner's request, before any model is added. Nothing was downloaded
but the public model cards and metadata (Hugging Face's API: file sizes, licences, configurations,
the cards' published scores); no weights, no conversion, no GitHub Actions. The one measurement
(section 3) reuses two models already converted for 1.1.41. The code read is
`experimental/translation-engine` at a7eb0e2f (1.1.41).

**Verified** here: which models exist, their licences, their exact revisions (appendix), their
checkpoint sizes and precision, whether they need a target-language token, the scores their cards
publish, and what the code of 1.1.41 already does. **Estimated**, to be confirmed by a conversion
and a benchmark: the size after int8 conversion (checkpoint size / 4 for float32, / 2 for float16;
the two base models of 1.1.41 confirm it: 300 MB → 76 MB), the speed and memory of models other
than the two measured, and the real quality on web pages.

## 1. Where we start

- I.K.E. has 59 language packs plus English: 60 languages. The 1.1.41 catalog has 22 models
  (20 OPUS-MT "tiny", 21 MB each; 2 "base", 79 MB, de→it and es→it). Full support in both
  directions: ca, de, el, en, es, fr, it, nl, ru, tr. Partial: ar and zh (no en→ar, en→zh).
- A translation between two languages without a direct model goes through English
  (`ike/translatehw.py` `choose_route`), so a language is complete with two models:
  X → en and en → X. A direct model to or from Italian is a quality bonus, not a need.
- **No new "tiny" model exists** for the missing languages: Helsinki-NLP publishes 27 tiny
  models and the 1.1.41 catalog already has every usable one. The others are kor→eng (its card has
  no licence: excluded in 1.1.41), cat↔spa, spa→eus, spa→glg (they would need a route through
  Spanish, which the engine does not have) and Esperanto. **Every new language therefore needs
  "base" models** (about 75 MB each in int8), or bigger ones.

## 2. The models, language by language

Sources: Hugging Face, organisation Helsinki-NLP (University of Helsinki, OPUS-MT), 1,564
repositories listed; every candidate's card, configuration and file list read. All the chosen
models are Marian transformers with SentencePiece vocabularies, the same family as the two base
models of 1.1.41, which `ct2-transformers-converter` converts to int8 (with `add_source_eos`, as
for those two). The licences are those the repositories declare: **Apache-2.0** for every
"opus-mt-…" base model chosen, **CC-BY-4.0** for the "tc-big" models (both
allow redistribution, CC-BY with attribution, which the catalog's `attribution` field and the
settings' credits already carry).

Columns: the model's repository without its "opus-mt-" prefix; its licence; the estimated int8
size in MB; the BLEU its card publishes on the Tatoeba test (short everyday sentences: a guide to
tell usable from unusable, not comparable between languages; "–" not published in that form;
"*" the score of a group: Serbo-Croatian, Norwegian, Malay). A "token" (`>>bul<<`) means the
model serves several target languages or variants and needs that token before the source text.

**Classes.** **A**: dedicated models both ways, no token: works with the code of 1.1.41.
**B**: needs the target token (section 4, one small change), or a group model. **C**: no usable
model (scores of 1–10): not reachable with OPUS-MT. **½**: only one direction is usable.

| Code | Language | X → en (model, licence, int8 MB, Tatoeba BLEU) | en → X (model, licence, int8 MB, BLEU, token) | Direct with Italian (base, Apache-2.0) | Class | Recommendation |
|---|---|---|---|---|---|---|
| ar | Arabic | (have tiny: ar-en) | en-ar, apache-2.0, 77, 14.0, &gt;&gt;ara&lt;&lt; | ar-it, it-ar (base) | B | add en→ar (base, target token); ar↔it direct optional |
| zh | Chinese (Simplified) | (have tiny: zh-en) | en-zh, apache-2.0, 78, 31.4, &gt;&gt;cmn_Hans&lt;&lt; | zh-it (base) | B | add en→zh (base, target token &gt;&gt;cmn_Hans&lt;&lt;); zh→it direct optional |
| af | Afrikaans | af-en, apache-2.0, 74, 60.8 | en-af, apache-2.0, 74, 56.1 | – | A | add both base models |
| az | Azerbaijani | az-en, apache-2.0, 57, 31.9 | en-az, apache-2.0, 57, 18.6 | – | A | add both (modest quality) |
| be | Belarusian | zle-en, apache-2.0, 76, 38.3 | en-zle, apache-2.0, 76, 20.8, &gt;&gt;bel&lt;&lt; | – | B | group models, token &gt;&gt;bel&lt;&lt; |
| bg | Bulgarian | bg-en, apache-2.0, 76, 59.4 | en-bg, apache-2.0, 76, 50.6, &gt;&gt;bul&lt;&lt; | bg-it, it-bg (base) | B | both base; en→bg needs &gt;&gt;bul&lt;&lt;; bg↔it direct optional |
| bn | Bengali | bn-en, apache-2.0, 77, 49.7 | en-iir, apache-2.0, 77, 15.3, &gt;&gt;ben&lt;&lt; | – | B | bn→en base; en→bn group (weak), verify |
| bs | Bosnian | zls-en, apache-2.0, 74, 55.7* | en-zls, apache-2.0, 74, 40.7*, &gt;&gt;bos_Latn&lt;&lt; | – | B | South Slavic group, &gt;&gt;bos_Latn&lt;&lt; |
| cs | Czech | cs-en, apache-2.0, 77, 58.0 | en-cs, apache-2.0, 77, 46.1 | – | A | add both base models |
| da | Danish | da-en, apache-2.0, 75, 63.6 | en-da, apache-2.0, 75, 60.4 | – | A | add both |
| et | Estonian | et-en, apache-2.0, 75, 59.9 | en-et, apache-2.0, 75, 54.0 | – | A | add both |
| eu | Basque | eu-en, apache-2.0, 75, 46.1 | en-eu, apache-2.0, 75, 31.8 | – | A | add both |
| fa | Persian | iir-en, apache-2.0, 77, 5.6 | en-iir, apache-2.0, 77, 3.4, &gt;&gt;pes&lt;&lt; | – | C | no usable OPUS-MT model; only a large multilingual model (M2M-100) |
| fi | Finnish | fi-en, apache-2.0, 75, 53.4 | en-fi, apache-2.0, 78, – | fi-it (base) | A | add both; fi→it direct optional |
| fil | Filipino | tl-en, apache-2.0, 74, 35.0 | en-tl, apache-2.0, 74, 26.6 | – | A | add both (OPUS code tl) |
| gl | Galician | gl-en, apache-2.0, 56, 44.4 | en-gl, apache-2.0, 73, 36.4 | – | A | add both |
| he | Hebrew | sem-en, apache-2.0, 76, 44.6 | en-he, apache-2.0, 78, 40.1 | he-it (base) | A | sem-en (group, no token) + en-he; he→it direct optional |
| hi | Hindi | hi-en, apache-2.0, 76, 40.4 | en-hi, apache-2.0, 76, 16.1 | – | A | add both; en→hi quality to verify |
| hr | Croatian | zls-en, apache-2.0, 74, 55.7* | en-zls, apache-2.0, 74, 40.7*, &gt;&gt;hrv&lt;&lt; | – | B | South Slavic group, &gt;&gt;hrv&lt;&lt; |
| hu | Hungarian | hu-en, apache-2.0, 77, 52.9 | en-hu, apache-2.0, 77, 40.1 | – | A | add both |
| hy | Armenian | hy-en, apache-2.0, 77, 29.5 | en-hy, apache-2.0, 49, 16.6 | – | A | add both (modest quality) |
| id | Indonesian | id-en, apache-2.0, 73, 47.7 | en-id, apache-2.0, 73, 38.3 | – | A | add both |
| is | Icelandic | is-en, apache-2.0, 75, 51.4 | en-is, apache-2.0, 75, 25.3 | is-it, it-is (base) | A | add both; is↔it direct optional |
| ja | Japanese | ja-en, apache-2.0, 76, 41.7 | tatoeba-en-ja, apache-2.0, 78, 15.2 | ja-it (base) | A | ja→en base + opus-tatoeba-en-ja (not en-jap) |
| ka | Georgian | ka-en, apache-2.0, 57, 37.9 | en-mul, apache-2.0, 78, 1.8, &gt;&gt;kat&lt;&lt; | – | C/½ | ka→en only; en→ka unusable (1.8) |
| kk | Kazakh | trk-en, apache-2.0, 76, 9.6 | en-trk, apache-2.0, 76, 11.1, &gt;&gt;kaz_Cyrl&lt;&lt; | – | C | Turkic group too weak (≈10) |
| ko | Korean | ko-en, apache-2.0, 78, 41.3 | tc-big-en-ko, cc-by-4.0, 209, –, &gt;&gt;kor&lt;&lt; | – | B | ko→en base; en→ko only the big model (≈209 MB, CC-BY-4.0): owner's choice |
| lt | Lithuanian | bat-en, apache-2.0, 75, 55.1 | en-bat, apache-2.0, 75, 37.1, &gt;&gt;lit&lt;&lt; | lt-it, it-lt (base) | B | Baltic group, &gt;&gt;lit&lt;&lt;; lt↔it direct optional |
| lv | Latvian | lv-en, apache-2.0, 74, 53.3 | en-bat, apache-2.0, 75, 42.8, &gt;&gt;lav&lt;&lt; | – | B | lv→en base; en→lv Baltic group &gt;&gt;lav&lt;&lt; |
| mk | Macedonian | mk-en, apache-2.0, 76, 59.8 | en-mk, apache-2.0, 76, 52.1 | – | A | add both |
| mr | Marathi | mr-en, apache-2.0, 76, 38.2 | en-mr, apache-2.0, 76, 22.0 | – | A | add both (modest en→mr) |
| ms | Malay | mul-en, apache-2.0, 78, 33.9* | en-mul, apache-2.0, 78, 24.5*, &gt;&gt;zsm_Latn&lt;&lt; | ms-it, it-ms (base) | B/½ | all-language models (moderate) or ms↔it direct only |
| nb | Norwegian Bokmål | gmq-en, apache-2.0, 74, – | en-gmq, apache-2.0, 74, 50.3*, &gt;&gt;nob&lt;&lt; | – | B | North Germanic group, &gt;&gt;nob&lt;&lt; |
| ne | Nepali | inc-en, apache-2.0, 76, 4.5 | en-inc, apache-2.0, 76, 0.8, &gt;&gt;npi&lt;&lt; | – | C | group models unusable (≈1–5) |
| pl | Polish | pl-en, apache-2.0, 77, 54.9 | en-zlw, apache-2.0, 74, 43.2, &gt;&gt;pol&lt;&lt; | – | B | pl→en base; en→pl West Slavic group &gt;&gt;pol&lt;&lt; |
| pt | Portuguese (Brazil) | ROMANCE-en, apache-2.0, 78, – | en-ROMANCE, apache-2.0, 78, –, &gt;&gt;pt_br&lt;&lt; | – | B | Romance group both ways, &gt;&gt;pt_br&lt;&lt; |
| ro | Romanian | ROMANCE-en, apache-2.0, 78, – | en-ro, apache-2.0, 75, 45.3 | – | A | ROMANCE-en (no token) + en-ro |
| sk | Slovak | sk-en, apache-2.0, 75, – | en-sk, apache-2.0, 75, – | – | A | add both |
| sl | Slovenian | zls-en, apache-2.0, 74, 25.6 | en-zls, apache-2.0, 74, 17.9, &gt;&gt;slv&lt;&lt; | – | B | South Slavic group &gt;&gt;slv&lt;&lt; (weak, ≈18–26) |
| sq | Albanian | sq-en, apache-2.0, 75, 58.4 | en-sq, apache-2.0, 75, 46.5 | – | A | add both |
| sr | Serbian (Cyrillic) | zls-en, apache-2.0, 74, 55.7* | en-zls, apache-2.0, 74, 40.7*, &gt;&gt;srp_Cyrl&lt;&lt; | – | B | South Slavic group &gt;&gt;srp_Cyrl&lt;&lt; |
| sv | Swedish | sv-en, apache-2.0, 74, 64.5 | en-sv, apache-2.0, 74, 60.1 | it-sv (base) | A | add both; it→sv direct optional |
| sw | Swahili | swc-en, apache-2.0, 75, – | en-sw, apache-2.0, 75, – | – | A | add both (sw→en is the Congo Swahili model) |
| ta | Tamil | dra-en, apache-2.0, 77, 30.2 | en-dra, apache-2.0, 77, 9.0, &gt;&gt;tam&lt;&lt; | – | C/½ | ta→en only (30); en→ta too weak (9) |
| te | Telugu | dra-en, apache-2.0, 77, 15.9 | en-dra, apache-2.0, 77, 7.1, &gt;&gt;tel&lt;&lt; | – | C | Dravidian group too weak (16/7) |
| th | Thai | th-en, apache-2.0, 77, 48.1 | en-mul, apache-2.0, 78, 2.2, &gt;&gt;tha&lt;&lt; | – | C/½ | th→en only; en→th unusable (2.2) |
| uk | Ukrainian | uk-en, apache-2.0, 76, 64.1 | en-uk, apache-2.0, 76, 50.2 | uk-it, it-uk (base) | A | add both; uk↔it direct optional |
| ur | Urdu | ur-en, apache-2.0, 76, 23.2 | en-ur, apache-2.0, 76, 12.1 | – | A | add both (modest quality) |
| uz | Uzbek | trk-en, apache-2.0, 76, 4.6 | en-trk, apache-2.0, 76, 3.4, &gt;&gt;uzb_Latn&lt;&lt; | – | C | Turkic group unusable (≈4) |
| vi | Vietnamese | vi-en, apache-2.0, 72, 42.8 | en-vi, apache-2.0, 72, 37.2, &gt;&gt;vie&lt;&lt; | vi-it, it-vi (base) | B | both base; en→vi needs &gt;&gt;vie&lt;&lt;; vi↔it direct optional |

Notes on codes. I.K.E.'s codes stay the catalog's codes (`fil`, `nb`, `pt`, `sr`, `zh`); only the
build tool needs to know that OPUS calls Filipino `tl`, Norwegian `nob`/`nor`, Persian `pes`, Nepali
`npi`, Malay `zsm`. I.K.E.'s own packs fix the variants: Serbian in **Cyrillic** (`>>srp_Cyrl<<`),
Portuguese of **Brazil** (`>>pt_br<<`, the pack says "abas"), Chinese **Simplified**
(`>>cmn_Hans<<`), Uzbek in Latin letters. A page declared `pt-PT`, `sr-Latn`, `zh-TW`, `no` or `tl`
still needs mapping to these codes when the browser picks a route (small, in I.K.E.'s own code).
`opus-mt-en-jap` is **not** Japanese for the web: it is trained on Bible text only; the
Japanese model is `opus-tatoeba-en-ja`.

## 3. Weight, speed and memory

Measured on a cloud server with the 1.1.41 runtime forced to its oldest code path (SSE4.1, as on
a processor without AVX2), 48 German segments (one screen of a news page), beam 2:

| Model | File | Load | 48 segments, 1 thread | 2 threads | Memory (process) |
|---|---|---|---|---|---|
| tiny de→en (1.1.41) | 21 MB | 2.1 s cold | 0.49 s | 0.24 s | 83 MB |
| base de→it (1.1.41) | 76 MB | 2.4 s cold | 1.50 s | 0.93 s | 170 MB |

So a base model is about **3 times slower** than a tiny one and needs about **twice the memory**.
A language without a direct model goes through English: two base models in a row, about 3 s for
a screen on one old core, 2 s on two. That is still usable (the page is translated as it is
read), but it is the price of every new language. A "tc-big" model (the only en→ko) is estimated
at three times a base again: about 210 MB and 400 MB of memory, not measured.

**Multilingual models, compared**:

| Model | Licence | Size (int8) | Languages | Verdict |
|---|---|---|---|---|
| OPUS-MT en-mul / mul-en | Apache-2.0 | 78 MB each | all 60 | the size of a base model, but weak (Georgian 1.8, Thai 2.2); only as Malay's fallback |
| M2M-100 418M (Meta) | MIT | ≈ 480 MB (estimate, 1.9 GB float32) | 59 of 60 (no Basque), any to any | the only way to fa, kk, ne, te, uz; 6 times a base model in size, much slower: an optional download at most, after a benchmark |
| NLLB-200 distilled 600M | CC-BY-NC-4.0 | – | – | excluded: non-commercial licence |
| MADLAD-400 3B | Apache-2.0 | ≈ 3 GB | – | excluded: far too heavy |
| Firefox's (Bergamot) models | – | – | – | excluded: not a format CTranslate2 reads |

Recommendation: stay with OPUS-MT bilingual and group "base" models; leave M2M-100 as a possible
later, separate choice for the five languages OPUS-MT cannot serve.

## 4. What the code of 1.1.41 already does, and what is missing

Already there, nothing to redesign:

- the catalog (`ike/resources/translate-catalog.json`) in the signed update, every file with its
  SHA-256 and size; the browser downloads only the models a translation needs, checks them,
  keeps them, and the user can remove them (Settings > Language);
- the route through English, the "fast"/"quality" tiers, base models with separate source and
  target vocabularies, a 512 MB limit per model (enough even for a tc-big model);
- `translate-engine.yml` builds the runtime and the models from pinned revisions, tests the
  runtime with the real worker, and keeps the files as an artifact; `tools/publish.py` uploads only
  the files the catalog places in the release being signed. **A file published once keeps its
  address**: a model already published with 1.1.41 is never uploaded again as long as the catalog
  keeps its entry;
- AUTOMAT: the AIs never change the worker, the downloads' checks or the catalog
  (`tools/automat-rules.py`).

Missing, all small, in files that only Claude or a person may change (tier B):

1. **The target token** (class B): an optional catalog field (`target_token`, e.g. `>>pol<<`,
   validated by a strict pattern) that the worker puts before the source pieces, with the
   alignment of the page's markup told to skip it. About 30 lines and their tests.
2. **One model, several languages**: a group model (en-zls serves bs, hr, sl, sr) is one catalog
   entry per language. Today each entry would be its own copy (75 MB each, in the release and on
   the user's disk). Better: entries may share the same files (same address and hash) and
   `tools/publish.py` accepts a file named twice with the same hash; the user's store keeps one
   copy by hash. Without it the release holds about 450 MB of copies.
3. **An incremental build**: `tools/translate-models.py` and `translate-engine.yml` rebuild every
   model and rewrite every address to the new release. They must build only what the catalog
   does not already have (same id and same pinned revision) and keep the existing entries as they
   are; otherwise every new language would re-publish the 22 models of 1.1.41.
4. **Long builds**: 70–80 conversions take about 2–3 hours, over the job's 180 minutes; the
   workflow builds in a few parallel jobs (a matrix), each with its own artifact, and the catalog
   joins them.
5. **Language detection** (`ike/langdetect.py`) for pages that declare no language: scripts that
   only one language uses (Hebrew, Armenian, Georgian, Thai, Hangul, Kana) decide by themselves;
   Cyrillic, Arabic and Devanagari are shared (today Arabic script always means Arabic, wrong
   for Persian and Urdu) and need the trigram samples of each language.
6. The browser's mapping of page codes (`no`, `tl`, `iw`, `in`, `pt-PT`, `sr-Latn`, `zh-TW`).

No new dependency: the converter already used for de→it and es→it converts them all.

## 5. Distribution, GitHub and AUTOMAT

- **GitHub's limits** (GitHub's documentation, to re-check before the build): a release asset up
  to 2 GiB, up to 1,000 assets per release, no limit on a release's total size or on downloads.
  Each model is 6–7 files: the whole plan is about 550 assets, so in **one** release it fits, or
  spread over two or three.
- **The weight to publish**: class A about **3.7 GB** (50 models), class B about **1.9 GB**
  (24 models, the big en→ko included), the one-way ones 0.2 GB, the optional direct models with
  Italian 1.4 GB (19). That is the real cost: `tools/publish.py` downloads the artifact and uploads
  it from the owner's computer, so **several GB** for the signature that first carries them (once:
  a published model is never uploaded again). Two ways, for the owner to choose:
  (a) as today, in batches spread over two or three versions (about 2 GB each);
  (b) a narrow exception to "no workflow publishes": a workflow may attach **model files only**
  (never the runtime, never the update) to a pre-release; the signed catalog's hashes still decide
  what the browser accepts, so a file changed there is refused. The signature stays the owner's.
- **AUTOMAT**: the runtime and the models are pinned in two recipes and have no automatic
  candidate yet (ROADMAP.md, "The Translation Engine's updates"). A deterministic candidate (no
  AI) can follow CTranslate2's and SentencePiece's releases and the models' Hugging Face revisions,
  change the pins, run `translate-engine.yml` and propose the new catalog: the AIs keep away from
  the catalog and the worker, and the owner's signature stays the only human step.

## 6. Coverage reachable, and the work

| Step | Languages complete | What | Size to publish | Work |
|---|---|---|---|---|
| Today (1.1.41) | 10 (+ ar, zh partial) | – | – | – |
| 1: class A | **35** | 25 languages, 50 base models; incremental build, shared files, matrix build | ≈ 3.7 GB | the build tool and workflow changes, detection for the new scripts, one build, one PR |
| 2: class B | **51** (52 with Malay's moderate models) | the target token; ar and zh completed, 14 more (en→ko only with the big CC-BY model) | ≈ 1.9 GB | the token in worker and catalog, tests |
| One way only | + ka, ta, th as source | into other languages only | ≈ 0.2 GB | – |
| Not reachable with OPUS-MT | fa, kk, ne, te, uz | only M2M-100 (≈ 480 MB, slower), a later choice | – | benchmark first |
| Optional | quality to Italian | 19 direct models with Italian | ≈ 1.4 GB | – |

Steps 1 and 2 can be one procedure and one PR, as the owner wants: one change of the tools, one
build of the new models, the catalog, the tests. Before it, worth confirming by trial
(not done here): a conversion of one group model with its token, the int8 sizes, the quality on a
few real pages per class-B language, and the time of two base models in a row on an old PC
without AVX2.

## 7. Decisions for the owner

1. Steps 1 and 2 together (≈ 5.6 GB, 51 languages) or step 1 first (≈ 3.7 GB, 35 languages)?
2. How to publish the GB: in batches with the signature as today, or the narrow exception (b)?
3. Korean towards Korean only through the big CC-BY-4.0 model (≈ 210 MB), or Korean one way only?
4. The 19 direct models with Italian now, later, or not at all?
5. Persian, Kazakh, Nepali, Telugu, Uzbek: leave them out, or study M2M-100 as an optional download?

## Appendix: the revisions read

Every model of the table and the direct ones with Italian, at the revision whose card and files were read.

| Hugging Face repository (Helsinki-NLP/…) | Revision read on 2026-12-03 | Licence |
|---|---|---|
| opus-mt-ROMANCE-en | `e9ca9975e3972afd80732f08ce01d3a1339f47f8` | apache-2.0 |
| opus-mt-af-en | `53646a6a13842af0ca3b055ad92e913c65e9d803` | apache-2.0 |
| opus-mt-ar-it | `a9cd988d359c7a11a12a674dfb0f7d4ed7eeae50` | apache-2.0 |
| opus-mt-az-en | `e1cd7fd0daa6b9ce0130d51215c2b7b4a9c1c052` | apache-2.0 |
| opus-mt-bat-en | `2de169298a5cbe96fa801215adb5b9b2d06866f8` | apache-2.0 |
| opus-mt-bg-en | `8a944b4e892d77f7442095cb960d5c1a794766a5` | apache-2.0 |
| opus-mt-bg-it | `b9bf15c284cf20a05488d5e3670e7e97fcc2f388` | apache-2.0 |
| opus-mt-bn-en | `098d427088fba65d683639e91742c783cc7c1434` | apache-2.0 |
| opus-mt-cs-en | `577d2053d249b476aefec9524a37ec945ccbd331` | apache-2.0 |
| opus-mt-da-en | `0960cff506758772cf23186b941305e0afeb43c5` | apache-2.0 |
| opus-mt-dra-en | `619712578b75d80f1603cace0e5d35e94c3da538` | apache-2.0 |
| opus-mt-en-ROMANCE | `f8f3a28e8b6272d0ccc0290b832f699e154ae431` | apache-2.0 |
| opus-mt-en-af | `6bb29b2752ad425fae1ecdaba201e2de636ecc24` | apache-2.0 |
| opus-mt-en-ar | `03087980e8ce753d64b3248ed0a912444545b840` | apache-2.0 |
| opus-mt-en-az | `44fe1635d4adb21b31c2ae6e1a2e287a97a16bc2` | apache-2.0 |
| opus-mt-en-bat | `25dcda35adeb25b398324bc032530e029e55c8d4` | apache-2.0 |
| opus-mt-en-bg | `d7d00466d7bfc970cbb30d71b6c438fb8290faa4` | apache-2.0 |
| opus-mt-en-cs | `2820c6a540ddc2b7c4ea4c95c39b3150bd3ac27e` | apache-2.0 |
| opus-mt-en-da | `55d88cdf73ba0a7fe1e38f4bcf33ddbc26333ea5` | apache-2.0 |
| opus-mt-en-dra | `5ecfd223f954f860b67f1b4c42e6f4c70d347581` | apache-2.0 |
| opus-mt-en-et | `624b0dc8ad8f4a620ebb6331f06bc47937471f08` | apache-2.0 |
| opus-mt-en-eu | `d0aea41286540e4bc3af139a58d1c7ab39725d1b` | apache-2.0 |
| opus-mt-en-fi | `2f68f12519005b50f9e1afe6fd57b13add55e156` | apache-2.0 |
| opus-mt-en-gl | `575ae96e7ba8684206f5ef093d87d6e1b36869c6` | apache-2.0 |
| opus-mt-en-gmq | `1011a691a63e61b4beb68d47332790e072f685f0` | apache-2.0 |
| opus-mt-en-he | `b3df900afbb13bc343b0d28a03ac6f7990091f54` | apache-2.0 |
| opus-mt-en-hi | `75d7f7c9232b2891c7d65fe4ef635616c72be867` | apache-2.0 |
| opus-mt-en-hu | `f2ee4d3f21c0ec85db4eb55d00b3ecc55fbd9d9b` | apache-2.0 |
| opus-mt-en-hy | `b2c0859636704eda4686589e3acda6405c5e6339` | apache-2.0 |
| opus-mt-en-id | `6e4c52d61a6b16fe3509b0267cbfec65011b860b` | apache-2.0 |
| opus-mt-en-iir | `520698836b7389df39c0c4251e12f52a168f67a9` | apache-2.0 |
| opus-mt-en-inc | `27e9217e4acb5d504f27e59d753e4c0c9939a03e` | apache-2.0 |
| opus-mt-en-is | `5fd990e8cfe41bcf3169ff12d0ffbe5910a3b897` | apache-2.0 |
| opus-mt-en-mk | `24245504cfac992ddce76a26e7bfdeb3c248e99f` | apache-2.0 |
| opus-mt-en-mr | `278873c7c6d7ef71072f8af040c91d1b5422ad88` | apache-2.0 |
| opus-mt-en-mul | `07ab277b060b29b7208dc0a198327eeeea92224d` | apache-2.0 |
| opus-mt-en-ro | `96e8fea9e44dae942c2e8a9078dc1615dd871ed9` | apache-2.0 |
| opus-mt-en-sk | `04d19ccd4566720bceeff93623d5cf93be659816` | apache-2.0 |
| opus-mt-en-sq | `3fb16c7fae5d3293060997dff628656de259d46e` | apache-2.0 |
| opus-mt-en-sv | `cec444c9ac08a87fcfcd172f2e6be8e112fda53c` | apache-2.0 |
| opus-mt-en-sw | `28780399d37e1161afc94577a717d7fcfa54fecc` | apache-2.0 |
| opus-mt-en-tl | `e46e1761492cb6a6fb9515a72bb55ca654815ca5` | apache-2.0 |
| opus-mt-en-trk | `f9d8f6cd9d95d2f8ce34943c1f6cfe610d3bbf92` | apache-2.0 |
| opus-mt-en-uk | `634fdc4b28bf0c8a1d4359cbbcfb29190a09dc0e` | apache-2.0 |
| opus-mt-en-ur | `ceb6e22b680f55eda918c3612200ace766898456` | apache-2.0 |
| opus-mt-en-vi | `989c9fb9ec63987901022baf0182dcec3e149be6` | apache-2.0 |
| opus-mt-en-zh | `408d9bc410a388e1d9aef112a2daba955b945255` | apache-2.0 |
| opus-mt-en-zle | `9cfcf67ac58a65f5e4c6a4bc77b0ad2644599c14` | apache-2.0 |
| opus-mt-en-zls | `f127a88f95d3550a38f6fe8075f91d0548220f3a` | apache-2.0 |
| opus-mt-en-zlw | `92ffd5aa936924688bd715b26d6bb75393082c03` | apache-2.0 |
| opus-mt-et-en | `8affd1fe86798b57bc7c63ee9d7ead91c02ba090` | apache-2.0 |
| opus-mt-eu-en | `91766ac1095dd39f9225a730a9c4fb4148f46648` | apache-2.0 |
| opus-mt-fi-en | `c4d8fff0f8f00b637f0578666f35cdacef354778` | apache-2.0 |
| opus-mt-fi-it | `662296933275da91b4c77752b35b13259010819b` | apache-2.0 |
| opus-mt-gl-en | `f61d093dcbe0737c6d8955a35ef7eb476193bb9a` | apache-2.0 |
| opus-mt-gmq-en | `82e9a0a21f1393f58f3a12dfee196adf058d1236` | apache-2.0 |
| opus-mt-he-it | `3ccced9b72dd3eccdcb76d4b158de2de6f9348f2` | apache-2.0 |
| opus-mt-hi-en | `a7d96a16729f812578bd55e7366147beda625d86` | apache-2.0 |
| opus-mt-hu-en | `cdf0ec884dc05cf435cef756dbf05a91c877f105` | apache-2.0 |
| opus-mt-hy-en | `79b0a5051bdb77155f96bb5f091c054ff575b04b` | apache-2.0 |
| opus-mt-id-en | `9a7f1b0d0dfe0a92ba691030b01d6f23f966e7ec` | apache-2.0 |
| opus-mt-iir-en | `b9788d4c60af2995362febaf511dfda88595e999` | apache-2.0 |
| opus-mt-inc-en | `b237db6975a3f7973fb149adc7166bfa30f8f224` | apache-2.0 |
| opus-mt-is-en | `9c8013f3466cda98e801d63e607120c6178baa13` | apache-2.0 |
| opus-mt-is-it | `4e93cf4c5e6e4e6f395d6e26dea76e37afe34aec` | apache-2.0 |
| opus-mt-it-ar | `11004c1520b360d6955a0b52c85db0c2e2e696f4` | apache-2.0 |
| opus-mt-it-bg | `10d6d9a339bfc9fa113f3904db9570b0f90fb445` | apache-2.0 |
| opus-mt-it-is | `6707d1bd632ee4d48db15e8f988a367aa48471a7` | apache-2.0 |
| opus-mt-it-lt | `96a680445b9e4338ed97f166f41ace523f6fe1cd` | apache-2.0 |
| opus-mt-it-ms | `d1013e848229adca9b6b8c9d6a9c96582c4cf34b` | apache-2.0 |
| opus-mt-it-sv | `e33907bcf536e381795b351f2d2e68c70517a161` | apache-2.0 |
| opus-mt-it-uk | `267bdf64e22029bddbafe0edeaf8ca368c2b7fb5` | apache-2.0 |
| opus-mt-it-vi | `6eb1b26fdf8772a31a73072cc00df655ad8296cc` | apache-2.0 |
| opus-mt-ja-en | `0770961a39ba6bd66305b149c3f4110bcafca2e6` | apache-2.0 |
| opus-mt-ja-it | `3bcf51adb7fccaf00e21a18361f095256a41456c` | apache-2.0 |
| opus-mt-ka-en | `b609b8bb802c0402e296ee3cd3ec3d3cc3ae813a` | apache-2.0 |
| opus-mt-ko-en | `e42d1f41b66194e6d10512f8a27bebc1f4f5097e` | apache-2.0 |
| opus-mt-lt-it | `b6b326313da93634a5d35c612a5ae426897d8a0b` | apache-2.0 |
| opus-mt-lv-en | `580a8981c4e566c1ca84b176d286c0c42b82a7c6` | apache-2.0 |
| opus-mt-mk-en | `50c340f5ae03ef95ba00be06160db419b8d2e727` | apache-2.0 |
| opus-mt-mr-en | `c0ec0f65f03e82cfacf1cb53f56b96cb65fd2c8f` | apache-2.0 |
| opus-mt-ms-it | `c7ba94ff794745d02805d845be8311a7494e3bb6` | apache-2.0 |
| opus-mt-mul-en | `848eae0c1676cfce9bb791c200e8228e5a6396ff` | apache-2.0 |
| opus-mt-pl-en | `7f2bb874fdfb6139f9842b91a9b75c4a6c93401c` | apache-2.0 |
| opus-mt-sem-en | `4336afd500a7bcd79e8e2e8006d33f353a30c0de` | apache-2.0 |
| opus-mt-sk-en | `dd1de0d53e787147ac621680946dd55966049354` | apache-2.0 |
| opus-mt-sq-en | `10c8d34bcc202e0d8d75bd454b5e34bbea4c2909` | apache-2.0 |
| opus-mt-sv-en | `202cf6240046bd8b6d08c207ee751ffd630d7ba8` | apache-2.0 |
| opus-mt-swc-en | `fd30f0575e2037990cb26de0774c9d000908551b` | apache-2.0 |
| opus-mt-tc-big-en-ko | `ae8606b7b29a495f31ce679cee2007f536a3a5ce` | cc-by-4.0 |
| opus-mt-th-en | `0fff80be1c3f40d6180efd59f566ece956ace689` | apache-2.0 |
| opus-mt-tl-en | `8d2dee91f8b3fa48dda8ec06ee2af8f24970dcbc` | apache-2.0 |
| opus-mt-trk-en | `be5007c9e9ab775de82c5d7409ae7d2b330190cc` | apache-2.0 |
| opus-mt-uk-en | `1b9a2a0d1aa2a329d8476d2be5c7b0b27d5397b0` | apache-2.0 |
| opus-mt-uk-it | `a6a4230c294f9e81413885a1eaa9baaf378c5206` | apache-2.0 |
| opus-mt-ur-en | `1425fec421641ff8b064596e77d42a2450d684c2` | apache-2.0 |
| opus-mt-vi-en | `c8d2853e77f5fae31124d993e0b35176b1c8914e` | apache-2.0 |
| opus-mt-vi-it | `65a0300d9fe8860790927d8dc9b0c1b294a2daeb` | apache-2.0 |
| opus-mt-zh-it | `b6b0e76640b762544365d1910abf7b7a9fe20326` | apache-2.0 |
| opus-mt-zle-en | `5bd80e7c9797a2f4883b5fc491d22a4e8ecebc8b` | apache-2.0 |
| opus-mt-zls-en | `0fa2159dec13aa571be0cef74f43758237de08ab` | apache-2.0 |
| opus-tatoeba-en-ja | `3a282648cb991174f3c423e376aff3a13e5edaaf` | apache-2.0 |
