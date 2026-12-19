# BeatAPI, AUTOMAT's ninth free provider

Added on 2026-12-19 by the owner's decision (the secret `BEATAPI_API_KEY` was put in the repository by the
owner). This is the dated record of what was read. What AUTOMAT runs on is `tools/ai-providers.py` (`RESERVES`,
`BEATAPI_MODELS`, `CATALOGS`, `CLOSED`, `FREE_SUFFIX`), `tools/ai-quota.json` ("BeatAPI") and
`tools/autofix-reserve.py` (`beatapi_free`, `free_catalog`, `refreshed`).

## What the service says (read on 2026-12-19)

- **Endpoint**: `https://direct.beatapi.io/v1/chat/completions`, OpenAI-compatible; the key is the repository's
  secret `BEATAPI_API_KEY`, sent as `Authorization: Bearer` (docs.beatapi.io/text-api). Its docs give two
  hosts: "Use `https://direct.beatapi.io` as the base URL for text requests: it is not subject to Cloudflare's
  100-second limit, so a long non-streaming request is not cut off"; `https://api.beatapi.io` is the fallback
  and the only one that serves the catalogue. AUTOMAT asks on the first and reads the catalogue on the second.
- **Free models** (docs.beatapi.io/free-models): "A model ID that ends in `-free` is free: it has no per-token
  price. Every free model is a separate ID from its paid sibling"; "Sending the paid sibling's ID is a
  separate, billable request". "Any valid key whose group can reach the free group" may call them, "with a
  zero balance and before the first top-up".
- **The list**: `GET https://api.beatapi.io/v1/text/models`, "public and anonymous", gives one entry per model
  in `data.data`. A sold model has `input_usd_per_million` and `output_usd_per_million`; a free one is
  `{"id": "glm-5.3-flash-free", "family": "free", "endpoints": ["openai"]}`: "Free entries in the catalogue omit
  the context window, the output limit and the prices". AUTOMAT asks a BeatAPI model only when the catalogue
  **of that run** shows the `-free` id in the family `free`, served in the OpenAI format, with no price of any
  kind (`beatapi_free`). No catalogue, or a model that is not there this way: not asked (`CLOSED`). A name
  without `-free` is refused before any list is read (`FREE_SUFFIX`).
- **Limits**: "Each account is limited to 1 successful request per minute before the first top-up and up to
  10 per minute after"; "A failed request, or a stream that fails, gives its slot back"; "A daily cap on
  successful free requests may also apply. It is not published and can change". The account never tops up,
  so AUTOMAT counts one request a minute. A limit answers 429 `rate_limit_exceeded` with `Retry-After` and
  `retry_after_seconds`; the day's cap says "successful requests per day" with a wait of 3600 seconds, which
  is read as the day's (`day_wait_seconds`). The same code can mean one model is at capacity ("This model is
  receiving too many requests"): then the next model is asked.
- **Errors** (docs.beatapi.io/errors): 401 key refused, 402 `insufficient_credits`, 403 `forbidden` (a model
  the account may not call), 404 unknown model, 410 `model_retired`, 429, 503. They are read as every other
  provider's; a 402 stops BeatAPI and marks it "not free".
- **How steady they are**: "Free models can be rate limited or withdrawn at any time"; one family of free ids
  was retired on 2026-11-05.
- **Data**: AUTOMAT sends only what is public already (code of this public repository, the logs of its public
  runs, published advisories), no key and no personal data, as to every other provider.

## The free models of 2026-12-19

Three, of 58 models in the catalogue: `glm-5.3-flash-free`, `deepseek-v4.1-flash-free` and
`hy4-flash-free`. No context window is published for them ("The paid sibling's context window and output
limit are not promised for the free ID"), so a request is 60,000 characters at most and the answer 12,000
tokens. All three reason before they answer and "the reasoning counts toward `max_tokens`"; its docs name no
switch that turns it off on a free id ("Paid-only options such as `thinking` and `reasoning_effort` may not
behave as they do on the paid model") and say to "raise the value when you see `length`", under the 32,000 a
balance check may refuse. With 6,000 the three answers of the first real round (2026-12-19) were all cut off
before their text (JAMS.md 44). For the same reason a free model the catalogue gains is not asked by itself
(BeatAPI is not in `ALL_FREE`): it is admitted here, as Kilo's are. AUTOMAT's real work shows whether they
are worth keeping (fixes merged and refused), as for every provider.

## What is not proven

- That the account can never be charged: "free" rests on the model, proven at every run, never on the
  account. BeatAPI also gives new accounts a free credit that the sold models of its "free-tier list"
  (`GET /v1/free-tier`) would spend: AUTOMAT never reads that list and never sends a sold id (refused by its
  name and by the catalogue), and an answer that asks for money or reports a cost stops BeatAPI (`BILLING`,
  `cost_of`).
- Whether the limit of one request a minute is the account's or each free model's (the page says the first,
  the 429's own text "this model ... per account"): taken as the account's.
- The context of the free models, JSON mode and the reasoning switches on them ("Reasoning is not
  guaranteed"): none is asked for.
- No request was made before the first real run: this session holds no key.
