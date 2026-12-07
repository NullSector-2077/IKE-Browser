# How AUTOMAT prepares a round once

A round of AUTOMAT's simple chain (`automat-fix.yml`) asks every free provider at once, then judges each answer.
Until 2026-12-07 each provider's job set up the tests' environment and ran the failing tests again, and then each
answer's check did both once more. With seven providers, the same work was done fourteen times. It was also done in
the job that holds the AI keys. This page says what changed, what it saves and what was left as it was. It holds for
every branch the chain repairs: an update of a component, a repair of `main`, a repair of AUTOMAT, and the drills.
How the answers are judged, chosen and reviewed is unchanged (docs/automat/JUDGE.md).

## What was measured

Two real rounds of 2026-12-07. Machine time is the sum of the jobs' durations.

| Round | Providers | Answers | Machine time | Of which the AIs answering | Wall time |
|---|---|---|---|---|---|
| Translation runtime's build (run 47886449462) | 7 | 5 | 5128 s | 2263 s | 37 min |
| Drill "sistema" (run 47838465007) | 7 | 3 | 3066 s | 1618 s | 18 min |

Where the rest went:

- **The tests' environment**, set up 14 times a round. It took 2078 s in the asks of the first round. One machine
  took 1445 s, because Ubuntu's mirror was slow. All checks waited for that machine, though five answers had been
  ready for more than 20 minutes. With today's caches (docs/review/ci-cache-audit-2026-12-07.md) the environment
  takes 31 to 47 s. It still moves 222 MB of pip's cache and 98 MB of apt's cache each time.
- **The failure, run again** (`prepare`): about 33 to 43 s for failing tests (the failing tests on main's code,
  then on the branch's), about 3 s for a build. It ran in every ask and again in every check, on the same commit
  and with the same inputs.
- **The same answer judged twice.** In the drill's round Groq and Cloudflare wrote the same 219 lines, byte for
  byte, and two machines judged them.

## What changed

### The job base: the failure reproduced once

`base` runs once a round, after `prep` and before the asks. It holds no key and runs no AI. It sets up the tests'
environment and runs `tools/automat-fix.py prepare --keep`. Its result goes into the artifact `fix-base`
(80 kB for the drill's round):

- the copy's `.autofix/` as the preparation left it: the failure, the code shown, the errors, the tests that fail
  and what is normal;
- `prepare.json`;
- `basis.json`: what the preparation was made from (`tools/automat-bench.py basis`):
  - code: the branch's commit, the round's tools (the run's own commit of `main`: `base`, `ask` and `check`
    all check it out), the failure, the list beside it, AUTOMAT's memory, the branch and the round's width;
  - machine: Python's version, the digest of every installed Python package, the digest of every system package,
    the runner's image and the AdBlock engine built.

A failure that passes when run again (flaky) is now found once, by `base`. No provider's job starts for it, and
`decide` reads `base`'s `prepare.json` to start the failed run again.

### The asks: no tests' environment, no branch code

The asks set up only Python, ruff at the tests' version (for the AI's own checks) and OpenCode's program for
OpenCode. They take `base`'s preparation (`prepare --reuse --shown`) when its code basis is the same: the same
commit, tools and inputs. They never prepare anything themselves. The `.autofix/` they show the AI is byte for byte
the one `base` made.

This also closes a hole. The branch's code, which holds the AIs' earlier fixes, used to run its tests in the job
that then received the keys. Now nothing of the branch runs where the keys are. The test
`test_the_keys_never_meet_the_ais_code_and_main_is_never_pushed` checks it.

An ask job may run for at most 20 minutes (it was 45): the AI's step has 15 minutes, and setting up now takes
seconds. Measured on every ask of `automat-fix.yml` from 2026-12-04 to 2026-12-07 (463 answers): the slowest AI's
step took 630 s (Antigravity; Kilo 610 s, OpenCode 610 s, Z.AI 611 s, Cloudflare 536 s), held by the reserve's own
600 s (`--total-timeout`), and none reached the step's 15 minutes. The rest of those jobs, which this change
removes, took 132 to 380 s in the median and up to 1458 s. The step's limit is unchanged, and the job keeps more
than 4 minutes over it. A slow, failed or exhausted provider is still `not-asked`, and the memory never counts that against the
model (unchanged since docs/automat/JUDGE.md).

### The checks: the baseline reused only on the same machine

Each check still sets up the tests' environment, because it runs the answer's tests. It still runs on its own
copy, on its own machine. It takes `base`'s preparation (`prepare --reuse`) only when the whole basis is the same,
machine included. Otherwise it prepares the copy again, as before. So an answer is never judged against a baseline
from other code, other inputs, other packages or another image. The test
`test_a_round_prepares_once_and_its_result_is_taken_only_where_made_the_same_way` changes each part of the basis in
turn and shows the preparation done again each time.

The check now prepares with the memory and the round, as the ask did. Before, it prepared without them, so a later
round's check read a narrower list of the files involved (`related.txt`) than the AI was shown. That list decides
what AUTOMAT's rules allow (`found_in`). The check now judges against what the AI saw.

### The same answer judged once

A check whose answer is byte for byte the answer of a provider asked before it does not judge it again
(`tools/automat-fix.py same`). `decide` gives that provider's verdict to the others (`fill`) before anything is
recorded or chosen. The patch is the same and the copy is the same commit, so the verdict is the same. Their
agreement still counts when the answer is chosen. If the first check did not finish, the others get no verdict,
as their own checks would have given none. Nothing an AI wrote can claim another provider's verdict: only an
identical patch gets it.

## The chain, run locally

Both rounds were replayed in this repository's own environment, with today's tools and the round's real patches,
first the old way and then the new way:

- every verdict was the same both ways;
- every ask's `.autofix/` was byte for byte `base`'s;
- the drill's preparation took 33 s once instead of 33 s fourteen times;
- each later take took 0.2 s;
- Groq's answer was judged once, by Cloudflare's check, and got the same verdict;
- the answer chosen was the same.

The workflow's own new shell steps (`base`, the ask's preparation, `check`'s answer, `decide`'s `fill`) were run
the same way, each "job" with its own temporary folder.

## What it saves

These are estimates. They combine the measured parts above: the same AI times, today's environment of about 40 s,
the measured preparations, and about 10 s for each light ask's setup.

| Round | Machine time before | After | Work besides the AIs, before | After |
|---|---|---|---|---|
| Translation runtime's build | 5128 s | about 3160 s | about 2870 s | about 900 s |
| Drill "sistema" | 3066 s | about 2170 s | about 1450 s | about 560 s |

The network traffic falls in the same way. Seven asks no longer download 320 MB of caches each. The cost of
sharing is one artifact of tens of kB, uploaded once and downloaded by each job, which takes about a second.

No runner is added at any moment. `base` runs alone, between `prep` and the asks. The free quotas are spent as
before: the same providers, asked once each. The wall time stays about the same when every machine is fast. When
a mirror is slow, only `base` can meet it before the AIs answer, instead of any one of seven asks.

## What was not done, and why

- **No sharing of the installed environment.** Sending `base`'s installed packages to the checks would save 15 to
  25 s per check against today's caches. But `base` has run the branch's code, which an AI wrote, so its machine is
  not a clean source. The checks keep building their own environment from GitHub's caches. Only text results
  cross between jobs, and only when their basis matches.
- **No per-provider chain from ask to check.** Each check still starts when every ask has ended, because GitHub
  starts a job of a matrix only after the whole matrix before it. Chaining each provider's check to its own ask
  needs a second workflow file, called once per provider. After this change that would save at most the gap
  between two checks, about a minute. What made answers wait 20 minutes in PR #540's round was a slow tests'
  environment in an ask, and that is gone. `decide` still needs every answer before it chooses, so that every
  usable answer reaches the judge.
- **The bench (`automat-bench.yml`) is unchanged.** Its preparation runs only main's own code, with no key at
  risk. Its copy's state is more than `.autofix/` (a drill's marker and a real fault's commit), so the same sharing
  would need more than this.
- **No sharing of an AdBlock engine built for a branch.** A branch that changes `ike-adblock/` builds it in each
  check (`tools/automat-bench.py engine`). That is rare (an update of the engine), and an answer may change it
  again.
