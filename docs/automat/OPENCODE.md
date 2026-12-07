# OpenCode, AUTOMAT's sixth free provider

Added on 2026-12-05 by the owner's decision: more free quota and other families of models, every free model
fit for programming, the strongest first; AUTOMAT's own work and the drills show which ones are worth keeping.
This is the dated record of what was read and measured. What AUTOMAT runs on is `tools/opencode-cli.py`,
`tools/ai-providers.py` (`RESERVES`, `OPENCODE_CLI`, `CATALOGS`, `ALL_FREE`), `tools/ai-quota.json`
("OpenCode") and `.github/actions/opencode-cli`.

## What the service says (read on 2026-12-05)

- **Its own program only.** "Free-tier chat models require OpenCode; use paid models or Go from other
  clients" (opencode.ai/docs). AUTOMAT therefore sends OpenCode no request of its own: it runs OpenCode's
  official program (npm `@opencode/cli`, the command `opencode run`, made for scripts) once for each
  question. No header is imitated and no other client pretends to be OpenCode.
- **Free models.** The public list `https://opencode.ai/zen/v1/models` (no key) gives each model its type and
  its prices. A model is asked only while the list of that run shows it as a chat model with a price of zero
  for what goes in and for what comes out, no other price above zero, tools supported and an answer of 16,000
  tokens at least (`tools/opencode-cli.py is_free`). No list, no OpenCode. The free models are offered "for a
  limited time": one that is gone or sold simply leaves the list, one that is added is asked by itself.
- **The key.** The repository's secret `OPENCODE_API_KEY`, which the program reads from its environment. The
  account holds no credit and no subscription: a paid model cannot be paid for. An answer that reports a cost
  is refused and marks the provider "not free".
- **Limits.** No number is published. The limit of the free use answers HTTP 429 `FreeUsageLimitError` ("Free
  usage limit reached"), the program's error `provider.free-limit`, with a wait of hours. OpenCode is then left
  alone and asked again with one request after `SPENT_RECHECK` (tools/ai-quota.py), as the other providers.
  Nothing goes around a limit: one account, one key, no other address, no retry in a loop.
- **Data.** Free models may log and learn from what they are sent. AUTOMAT sends only what is public already
  (code of this public repository, the logs of its public runs), no key and no personal data.

## The two traps, and how each was found

Both were found on 2026-12-05, before anything was added to the chain.

1. **"Free usage limit reached" with nothing used.** A configuration that refuses every action
   (`"effect": "deny"`) makes the program send a request that declares no tools at all, and the service
   answers such a request with the free limit's error, whatever was used (anomalyco/opencode issue 59387).
   With the actions set to "ask" the request declares its tools and is accepted (seen on a local stand-in
   for the service, which recorded the requests, and then on GitHub's machines with the real one).
2. **Two requests for one question.** The program also asks a model for the conversation's title: with a
   key, first a paid model. With `--title` given, exactly one request leaves, to the chosen model only
   (the requests were recorded on a local stand-in for the service).

## How the program is held

The program is an agent: left to itself it runs commands and writes files. A local stand-in for the model that
asked for a shell command and for a file showed what each setting does:

| Setting | The shell command and the file |
|---|---|
| no configuration | **run and written**: never used |
| every action "deny" | not run, but the service refuses the request (trap 1) |
| every action "ask", run not interactive, no `--auto` | **refused by the program itself** ("This non-interactive run cannot ask the user for permission"): used |

So `tools/opencode-cli.py` starts it:

- with every action set to "ask" and never `--auto`;
- in an empty directory and with a home of its own, both thrown away after the answer: nothing of the
  repository is there to read or to change (the question carries the code, as for every other provider);
- with an environment of `PATH`, `HOME` and its own key: the other providers' keys of the same step are not
  there (the program would take them as providers of its own);
- with `--title`, automatic compaction off and its self-update off;
- for the time of one request at most, then it is stopped with everything it started.

This is the program's own refusal plus a clean room, not a sandbox of the operating system. The steps that
ask are given no token of GitHub, as before.

The program is installed by `.github/actions/opencode-cli` at one exact version, with the checksum of every
package fixed in `package-lock.json` (`npm ci`), and only its own install script is run. Since 2026-12-07 a
new version comes like every other component's: the daily inventory finds it on npm (`tools/inventory.py`
`action_packages`; an OSV advisory too), and `tools/ci-pins.py` makes its candidate
`automation/update/ci-opencode-cli`, no AI: the version in `package.json`, and `package-lock.json` written
again by `npm install --package-lock-only --ignore-scripts`. Its tests run on it like on every candidate
(`tests/test_opencode_provider.py`: the actions refused, one request for a question, the tools declared, every
package by its checksum), and the verified merge takes it when it accepts exactly that change: the version
line, and a lock of the program alone from npm's registry by its sha512 checksums.

## The free models of 2026-12-05

All eleven answered a tiny question on GitHub with the key, at cost zero. The order is a first guess (the
largest and the reasoning ones first); they take turns as the first asked (`TAKE_TURNS`), so each is really
tried, and AUTOMAT's memory keeps what each one solves.

| Model | Context | Answer |
|---|---|---|
| `big-pickle` | 200K | 32K |
| `deepseek-v4.1-flash-free` | 200K | 32K |
| `nemotron-3.5-super-vl-free` | 1M | 131K |
| `flint-40b-free` | 262K | 65K |
| `seaglass-alpha-free` | 1M | 131K |
| `iceman-free` | 262K | 131K |
| `hy4-flash-free` | 1M | 65K |
| `mimo-v2.6-flash-free` | 200K | 32K |
| `subq-savant-1.4-free` | 4M | 4M |
| `tinsel-alpha-free` | 1M | 524K |
| `nemotron-3.5-lightning-free` | 262K | 262K |

`jev-1.13-free` is in the list at price zero but is no chat model: never asked.

## Questions of a real size (2026-12-05)

The first round of the bench with OpenCode: one model answered ("cannot be fixed"), two gave no answer in
150 s, each was asked twice, and the round's time was gone before the other eight were asked. A question as
the chain asks it (its instructions and 100,000 characters of code) was then put to three models on GitHub's
machines, with 240 s each:

| Model | What happened |
|---|---|
| `hy4-flash-free` | an answer in the right format in 133 s, after 6 actions asked for and refused |
| `big-pickle` | an answer in the right format in 186 s, in one step |
| `mimo-v2.6-flash-free` | nothing in 240 s |

All at cost zero. What changed after it:

- the chain's instructions are the program's system message (`agents.build.system`), in place of the
  program's own, which tells the model to work with its tools; one true line is added: no action can be run
  here (`NO_ACTIONS`);
- one request to OpenCode may take 300 s (`SLOW_TIMEOUT`, as Gemini's), never past the round's own time: a
  round asks two to four of its models, and the turns (`TAKE_TURNS`) bring the others in the next rounds;
- a model that gives no answer in time is not asked again at once (the stop "timeout"): the next one is.

## What is not known yet

- How large the free limit is, and whether it is one for every free model or each model's own (taken as the
  provider's: after its error no other model of OpenCode is asked in that run).
- Which models write fixes that pass: none is removed or preferred before AUTOMAT's own results say so.
- A model that keeps asking for actions makes one request for each refusal, within the time of one question.
  The program's cap of steps is not used: by its documentation the last step declares no tools, which the
  service would refuse as in trap 1 (not tried).
