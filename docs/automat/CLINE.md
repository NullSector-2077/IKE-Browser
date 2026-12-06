# Cline, AUTOMAT's seventh free provider

Prepared on 2026-12-06, before any request with a key. This is the dated record of what was read, how each
fact is known, and what is **not verified yet**: everything that needs a key. What AUTOMAT runs on is
`tools/ai-providers.py` (`RESERVES`, `CATALOGS`, `FREE_SUFFIX`, `CLINE_NEVER`, `CLINE_CANDIDATES`,
`ENDPOINT_NEEDS`), `tools/ai-quota.json` ("Cline") and `tools/autofix-reserve.py` (`cline_free`, `refreshed`,
`ask`).

## The conditions

The owner's conditions for a provider, which this integration is held to: strictly zero cost; no
subscription; no paid fallback; no local inference; no falsified HTTP headers; no working around quotas or
blocks; no weakening of the sandbox or of the protections; no exposure of credentials, cookies or personal
data; no needless complication of AUTOMAT; the existing balance and priorities of the providers respected;
the key (`CLINE_API_KEY`, a secret of GitHub Actions) never in code, logs, artifacts or prompts sent to the
AIs; the presence of the key is never permission to spend money.

## What is known, and how

| Fact | How it is known | Verified here |
|---|---|---|
| The list of models with prices is public: `GET https://api.cline.bot/api/v1/ai/cline/models` | read on 2026-12-06 without a key, one plain request | **yes** |
| The list has the shape of OpenRouter's: `{"data": [...]}`, each model with `id`, `context_length`, `pricing` (`prompt`, `completion`, sometimes `input_cache_read`, `web_search`; strings of dollars), `architecture` (`output_modalities`, `tokenizer`), `top_provider.max_completion_tokens`, `supported_parameters`. No field says "free" | the same reading: HTTP 200, `application/json`, 525,405 bytes, 447 models, every one with those fields | **yes** |
| 16 models at price zero; 12 names end in `:free`, every one of them at price zero | the same reading | **yes** |
| The endpoint is OpenAI-compatible: `POST https://api.cline.bot/api/v1/chat/completions`, the key as `Authorization: Bearer` | Cline's API documentation, read on 2026-12-06 | no (needs a key) |
| `"stream"` is true unless the request says false | the same documentation | no |
| An answer in one piece has the OpenAI shape only with the header `X-Response-Format: openai`; without it the completion is inside `"data"`, next to a field `"success"` | the same documentation | no |
| The errors: 401, 402 ("Insufficient credits"), 403, 404, 429, 5xx | the same documentation | no |
| An answer's cost is in `usage.cost` | the same documentation; whether an answer that is not a stream carries it is not said | no |

The pages of Cline's documentation were read by the session that prepared this work; their addresses are not
recorded here (`tools/ai-quota.json` names the site only). Who reads them again adds them.

**The contradiction to settle with the first real request.** One page of Cline's documentation says "Free
model usage is not supported through the Cline API. Free models are only available in the Cline IDE Extension
and CLI"; its API's first steps show a request with a key to a "free" model. So a key may be answered 402 or
403 for the very models the list shows free. Nothing here goes around that: no header is imitated and no
other client pretends to be Cline's extension. If the free models are refused, Cline stays out by itself (see
"Money") and the weekly check says so.

## The list of 2026-12-06

The 16 models at price zero, and what AUTOMAT's rule makes of each:

| Model | Context | Largest answer | Rule |
|---|---|---|---|
| `recursive/flint-v1.1:free` | 262,144 | 235,929 | candidate (also one of Kilo's) |
| `baidu/ernie-5.5-flash-preview:free` | 1,024,000 | 921,600 | candidate (also one of Kilo's) |
| `particle-ai/particle-1:free` | 1,048,576 | 943,718 | candidate (also one of OpenRouter's) |
| `nvidia/nemotron-3.5-super-vl:free` | 1,000,000 | 131,072 | candidate (also one of Kilo's) |
| `nvidia/nemotron-3.5-lightning:free` | 1,000,000 | 65,536 | candidate (KILO.md left it out of Kilo's: 3B active, for throughput) |
| `nvidia/nemotron-3-ultra-550b-a55b:free` | 1,000,000 | 65,536 | candidate (also OpenRouter's and Kilo's) |
| `nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free` | 256,000 | 65,536 | candidate (KILO.md left it out of Kilo's: a perception sub-agent) |
| `google/gemma-4-26b-a4b-it:free` | 262,144 | 32,768 | candidate (asked nowhere yet) |
| `google/gemma-4-31b-it:free` | 262,144 | 32,768 | candidate (also one of OpenRouter's) |
| `scaledown/toolcall:free` | 1,000,000 | 900,000 | left out: neither `reasoning` nor `response_format` (it only calls tools) |
| `liquid/lfm-3-1.7b:free` | 262,144 | 8,192 | left out: no room for a fix (16,000 tokens at least) |
| `~recursive/flint-latest:free` | 262,144 | 235,929 | never: an alias that changes model (`~`, tokenizer `Router`) |
| `stealth/tinsel-alpha` | 1,048,576 | 943,718 | never: anonymous, and at price zero without `:free` |
| `google/lyria-3-pro-preview`, `google/lyria-3-clip-preview` | 1,048,576 | 65,536 | never: music (they give `text` and `audio`), no `:free` |
| `openrouter/free` | 200,000 | - | never: a router, it picks the model itself |

The candidates are every model the rule lets through, in the order of Cline's list, which is no ranking: the
bench decides. Six of the nine are models AUTOMAT already asks through OpenRouter or Kilo, under the same
names: what Cline would mostly add is another account's free quota, not another family of models. Other traps
in the list: 33 models have the tokenizer `Router` (25 `~` aliases, six of `openrouter/`, and
`typesafe/jev-router` and `nvidia/switchyard`), and seven of them a price of `-1`, not known beforehand. None
of those ends in `:free` but the one alias above; each is refused three times over (the name, the tokenizer,
a price that is not exactly zero).

## How AUTOMAT asks it

- **Free by its own list of the run, and by its name.** A Cline model is asked only while Cline's list of
  that run shows it with both prices of a request there and every price exactly zero, **and** its name ends
  in `:free` (`cline_free`; also text alone out, no router, a model that reasons or answers in a format, an
  answer of 16,000 tokens at least). A name alone proves nothing, and a price alone neither
  (`stealth/tinsel-alpha`). No list, no Cline (`CLOSED`): the reviewer and the weekly check read the same
  list.
- **Never, by name** (`CLINE_NEVER`, also when the variable names them): `openrouter/*` (routers),
  `stealth/*` (anonymous), `~*` (aliases), `google/lyria-*` (music).
- **The list without the key.** The list is public, so the key is not sent to it (`KEYLESS`): the key goes to
  the chat endpoint only, in its header.
- **One whole OpenAI answer.** `"stream": false` and `X-Response-Format: openai` are sent to Cline alone,
  from one table (`ENDPOINT_NEEDS`), by the reserves and by the weekly check. A stream of events, or an
  answer wrapped in `"data"`, is not an answer: it is never taken, and its text is never used.
- **Nothing Cline was not shown to take.** No parameter for reasoning and no JSON mode are sent (the answer
  is read as a JSON object anyway, as for OpenRouter). After an answer cut off by its own reasoning a Cline
  model is therefore not asked again with its reasoning off: the next model is asked.
- **No model admitted yet.** `RESERVES` holds no Cline model, so the automatic fix and the bench start no
  runner for Cline and the reviewer finds no model of it. The candidates are tried by a bench run started by
  hand (`provider: Cline`, `cline_models: <id>`), one run each, on the same cases as the other providers.
  Only a model that solves cases there is moved into `RESERVES`.
- **Its place.** The last of the reserves, after OpenCode: the order and the models of the others are not
  changed.

## Money

- A 402, billing words in any error ("Insufficient credits") or a cost above zero in an answer
  (`usage.cost`, `cost_of`) stop Cline for that run and mark it "not free" in the record of the quotas, which
  is never checked again by itself that day.
- A 403 to a model its own list shows free is read as "the free models are not served to a key"
  (`ENDPOINT_NEEDS`, `free_refused`): the same stop and the same mark, one request, never a retry. A refused
  key is 401: that one asks for a new key.
- The weekly check (`tools/provider-check.py`) reads the list and asks the first free model (the next
  one when it gives no answer now, three at most) one tiny
  question. On a 402 or a 403 Cline is marked **unavailable** and the report says why ("its free models are
  not served to a key (HTTP 403)..."); the automatic fix then does not ask it until a weekly check finds it
  served.
- No paid model can be reached: a model without `:free`, or with a price, never enters the chain, also from
  the variable; there is no fallback to another model of Cline's.

## Limits

No number of requests or tokens is published for the free models, and none is written as Cline's
(`tools/ai-quota.json`: 3 requests a minute is AUTOMAT's own conservative pace, as for Kilo and OpenCode).
What an answer says is believed: a 429 that says nothing is waited out as a minute's, at most twice a model;
one that names a day or an hour, or asks to wait longer, leaves Cline alone until `SPENT_RECHECK`
(tools/ai-quota.py). Nothing goes around a limit: one account, one key, no other address.

## Data

AUTOMAT sends only what is public already: code of this public repository, the logs of its public runs and
published advisories. It sends no key (in the header only, never in a prompt, a log or a file: the tests
check it) and no personal data. What Cline's free models do with what they are sent was not read.

## Not verified yet

Nothing below can be known without a key. No request with a key was made, and none was imitated.

1. Whether a key is served the free models at all, or answered 402 or 403 (the contradiction above).
2. Whether `"stream": false` and `X-Response-Format: openai` give the OpenAI shape, as documented.
3. Whether an answer that is not a stream carries `usage.cost`. If it does not, the check of the answer's
   cost sees nothing for Cline, and what remains is the list (price zero and `:free`), the 402, and an
   account that holds no credit, which only the owner can see to.
4. What a 403 means there besides the free models (its text is shown in the log, never the key).
5. The limits: their numbers, any header of a limit, the text of the 429, any Retry-After.
6. Which parameters its models take through Cline (reasoning off, JSON mode): none is sent.
7. Whether the price of the public list is the price a key's account is charged (the list is read without
   the key; an answer's cost and the 402 are the guard).
8. Whether the list answers GitHub's machines and the tools' own `User-Agent` as it answered here (one
   request, from one machine, with a generic client name).
9. Whether its free models, the same as OpenRouter's by name, answer OpenRouter's words when one of them is
   busy upstream: nothing is assumed, such a 429 is waited out as a minute's.

## When the key is there

1. The weekly check reports Cline in the issue "Automation health": answered and free by its list, or
   unavailable with the reason. Until `CLINE_API_KEY` is set the same issue says the secret is missing.
2. A bench run started by hand for one candidate at a time shows whether it writes fixes.
3. The results are recorded here. A model that proves useful is moved into `RESERVES`; if the free models
   are refused to a key, Cline is removed again.
