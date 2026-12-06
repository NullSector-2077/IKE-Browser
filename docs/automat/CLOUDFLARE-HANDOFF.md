# Handoff: Cloudflare Workers AI for AUTOMAT (2026-12-06)

For the conversation that develops AUTOMAT. A side session prepared Cloudflare Workers AI as a seventh free
provider, at the owner's request, on its own branch, without touching `main`. Read this file, then
`docs/automat/CLOUDFLARE.md` (the dated record) only if a detail is needed. Delete this file once the work is
on `main`.

## Where it is

- Branch: `claude/magical-galileo-c5n0ng` (it contains `main` up to `a7e9771`, PR #487; no pull request opened).
- Commits:
  - `fe632d7`, `fed376f`: the throw-away probe (`.github/workflows/cloudflare-probe.yml`), for the record only.
  - `6d22086`: the first integration, with the probe's bench part.
  - `4220626`: the final state (GLM 4.7 Flash first, the tests, the record). The probe files are gone in it.
- The integration is the branch's diff with `main` at `4220626`: 20 files, a new test module and a new
  document among them. This file is not part of it.

## Verified (on GitHub Actions, with the repository's two secrets)

- **The credentials work.** `CLOUDFLARE_API_TOKEN` verifies at `/user/tokens/verify`, and the chat endpoint of
  `CLOUDFLARE_ACCOUNT_ID` answers. The account-scoped token check answers 401; that is normal for this kind of
  token, so it is not used.
- **The account is on Workers Free, and that is proven at no cost.** A model marked `require_workers_paid`,
  asked with `"messages": []`, answers 403 with code 5035 ("not available on the Workers Free plan"). The plan is
  checked before anything runs. On Workers Free nothing can be bought: past 10,000 neurons a day the requests
  fail with 429 code 3036. The token cannot read the account's plan itself (the subscriptions and GraphQL
  answers are "not authorized"), so this proof is the only one available.
- **Quotas:** 10,000 neurons a day for all models together, reset at 00:00 UTC. Text generation allows 300
  requests a minute per account. There are no rate-limit headers; each answer reports `usage.neurons` and
  `cf-ai-neurons`. Ten requests at once to one model all returned 200 (no concurrency limit was reached).
- **Errors seen live:**

  | HTTP | Code | Meaning | How AUTOMAT reads it |
  |---|---|---|---|
  | 429 | 3036 | the day's allocation is used up | day quota |
  | 429 | 3040 | one model is out of capacity | model busy, next model |
  | 403 | 5035 | a model of the paid plan | billing, refused |
  | 410 | 5028 | the model was withdrawn | configuration |
  | 400 | 5007 | no such model | configuration |
  | 413 | 5021 | over the context window | too large |
  | 401 | 10000 | the token was refused | authentication |

- **Models.** The account's list of that day had 25 text models; 8 are free, priced, and have at least 32K of
  context. AUTOMAT reads that list at every run; the documentation's list is behind (6 of its models are
  withdrawn).
- **Bench** (`tools/automat-bench.py`'s own prepare, ask and check steps, Cloudflare alone, run 47647194274):

  | Model | python-p2 | sistema-s2 | qt-b3 |
  |---|---|---|---|
  | `glm-4.7-flash` | **solved** | **solved** | **solved** |
  | `gpt-oss-120b` | **solved** | its tests fail | its tests fail |
  | `qwen3.8-27b` | **solved** | – | – |
  | `gemma-4-26b-a4b-it` | its tests fail | its tests fail | **solved** |
  | `gpt-oss-20b` | – | – | its tests fail |
  | `llama-4-scout-17b-16e-instruct` | – | I.K.E.'s tests fail | – |
  | `mistral-small-3.1-24b-instruct` | – | lint (an undefined name) | – |

  The default order therefore puts GLM 4.7 Flash first (`CLOUDFLARE_MODELS`). Every request answered, with no
  429, no 5xx and no timeout. Five answers were cut off by reasoning, and each was recovered by the existing
  "thinking off" retry.

## What the code does (in AUTOMAT's existing places, nothing new in structure)

- **`tools/ai-providers.py`**
  - One `RESERVES` entry: key `CLOUDFLARE_API_TOKEN`, variable `AUTOFIX_CLOUDFLARE_MODELS`, a 60,000-character
    budget and 6,000 tokens.
  - `ACCOUNTS` names the account secret. `endpoint()` puts the account into the URL, and gives "" when the
    account is missing or not 32 hex characters, so Cloudflare is then skipped.
  - `CATALOGS` and `CLOSED` make the catalogue fail-closed: no proof means Cloudflare is not asked.
- **`tools/autofix-reserve.py`**
  - `cloudflare_catalog` reads the list and requires the plan proof (`cloudflare_free_plan`). It admits only
    the free text models with prices and at least `CLOUDFLARE_FIT` (32K) of context.
  - `classify` and `BILLING` handle Cloudflare's error codes (the table above). `cloudflare_errors` puts the
    code first in the log line.
  - The answer body is redacted of the token and the account id before it is cut short.
  - `reasoning_params`: `reasoning_effort` "low" for gpt-oss and qwen3, and
    `chat_template_kwargs.enable_thinking=false` for the others. gpt-oss cannot turn its thinking off.
  - `JSON_MODE` and `POOLS` cover Cloudflare, so a 429 with 3040 moves on to the next model.
- **Quota:** `tools/ai-quota.json` and `tools/ai-quota.py` define the "Cloudflare" pool: a day pool, a
  per-model capacity pool and a conservative 30 requests a minute.
- **The reviewer and the weekly check:**
  - `tools/ai-review.py`: Cloudflare can review, and is never the reviewer of its own fix.
  - `tools/provider-check.py`: the weekly check goes through the same proof and redacts the account.
- **Health:** `tools/automation-health.py` adds `HAS_CLOUDFLARE_KEY`.
- **Workflows:** `automat-fix.yml`, `automat-bench.yml`, `health.yml` and `ai-review.yml` pass the two
  secrets and the model variable only to the steps that ask. Cloudflare joins the provider list only when both
  secrets exist. `ai-review.yml` scrubs both secrets.
- **Tests:** `tests/test_cloudflare_provider.py` has 12 tests with a fake Cloudflare: the registry, the plan
  proof, fail-closed, every error code, redaction, the reasoning switches, the weekly check, the reviewer and
  the workflows' env lines. Five existing tests changed only to add "Cloudflare" to their lists of provider
  names: `test_automat_part2`, `test_automat_priority`, `test_full_auto`, `test_automat_deadlock` and
  `test_opencode_provider`.
- **Docs:** `docs/automat/CLOUDFLARE.md` (new), `docs/MAINTENANCE.md` and `README.md`.

Locally, on this branch, these test modules all pass: `test_cloudflare_provider`, `test_code_order`,
`test_automation`, `test_automat_drill`, the five above, and the provider and review tests. The container first
needed `libegl1` to run them.

## Limits and open points

- **The budget is small.** 10,000 neurons a day is about 60 full-size requests with GLM 4.7 Flash and about 16
  with gpt-oss-120b (a fix attempt can take several requests). The bench and the probes used about 7,000 to 8,000 in one day. The neurons used are not
  logged yet, and the API gives no remaining-neurons figure.
- **The proof relies on Cloudflare's list.** It needs the list to keep at least one paid model. If none
  remains, Cloudflare is simply not asked (fail-closed), and the weekly check says so.
- **Some models are left out.** Models without prices in the list, and the list's second page (it holds 100
  per page; 25 models today), are not read.
- **Reasoning cutoffs:** with reasoning on, GLM and Gemma often run out of the 6,000 answer tokens. The retry
  with thinking off fixes this, but it costs one request more.
- **Not changed, on purpose:**
  - `CLAUDE.md` (the free-providers line) and `CHANGELOG.md`: the owner's text, to be updated with the owner's
    OK.
  - `TAKE_TURNS`: Cloudflare's order is measured, not on trial.

## How to integrate (on the current AUTOMAT)

1. Bring the branch's diff with `main` into a pull request of yours, **without this file**. Either merge
   `claude/magical-galileo-c5n0ng` and then delete this file in the same pull request, or check out its
   files:

   ```bash
   git checkout origin/claude/magical-galileo-c5n0ng -- tools tests .github/workflows README.md docs/MAINTENANCE.md docs/automat/CLOUDFLARE.md
   ```

   If `main` moved meanwhile, the likely conflicts are in the provider name lists of the 5 tests and in the
   `names=` lines of `automat-fix.yml` and `automat-bench.yml`. In each, add Cloudflare after OpenCode.
2. Add to `CLAUDE.md`'s free-providers sentence (with the owner's OK): "Cloudflare Workers AI's free daily
   allocation since 2026-12-06, on the Workers Free plan proven at every run". Add a `CHANGELOG.md` line.
3. Optional: the repository variable `AUTOFIX_CLOUDFLARE_MODELS` overrides the order. Without it, the order of
   `CLOUDFLARE_MODELS` is used, then whatever the list adds.
4. After the merge, run `automat-bench.yml` with `provider: Cloudflare` for the scoreboard, and the weekly
   check (`health.yml`) once to see Cloudflare marked free.
5. Delete this file.
