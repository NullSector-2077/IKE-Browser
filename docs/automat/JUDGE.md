# How AUTOMAT judges, chooses and reviews a fix

"The AIs propose. The proofs decide. The reviewers check. AUTOMAT coordinates. Only the signature is left to the
owner." This page says how that holds for every fix AUTOMAT makes: an update of I.K.E.'s, a repair of `main`, and
a repair of AUTOMAT itself. Nothing here is about one component or one fault. It was written on 2026-12-07 after
the audit of PR #540's round.

## What the audit of PR #540 found

PR #540's round asked the free providers for a fix of the translation runtime's build in the daily maintenance.
That build failed with CMake 4 and an old `cmake_minimum_required`. Five answers came back and the judge called all
five `untested`, because no test names a build error. Two of them changed both CMake calls (Antigravity,
OpenCode), two changed one (Kilo, Cloudflare), and one changed only a comment (Groq). Four faults followed:

1. **The memory closed the round's own answers.** Each note of a round closed the component's earlier
   `published` record as `tests-failed`. So the fix that was pushed was recorded as failed by the four answers
   noted after it. Its patch then went into the fingerprints "already failed", and a later round would have
   refused the same correct fix. The row of failures counted five, and the merge would have credited the last
   answer noted, not the one pushed.
2. **The choice was by provider order.** The first answer in the registry's order won, whatever it proved. A
   comment-only change could be chosen.
3. **Nothing proved an untested fix before the merge.** Such a fix of a failed daily-maintenance candidate would
   merge on Tests alone. Tests never build the candidate.
4. **One reviewer decided alone, and always the same one first.** The first reject refused the fix, whether or
   not it named anything in the change. The reviewers' order was fixed.

A provider's own error (its service failed, or its time ran out, with no reason given) was also recorded as the
model's failure.

## The chain now

### Judge (`tools/automat-fix.py judge`, no AI, no key)

Each answer gets one verdict:

- `solved`: the failing tests pass.
- `progress`: fewer tests or build errors fail, and none is new. The detail gives the count (`_gone`).
- `untested`: no test names the failure. The failed job itself is the proof (see "Proof at the merge").
- `no-effect`: only comments, blank lines or documents changed. Nothing that runs changed (`no_effect`, which
  compares the Python syntax tree without docstrings, or the lines without whole-line comments). It is recorded
  `ineffective` and never chosen.
- `build`, `patch-refused`, `lint`, `tests-new`, `tests-today`, `start` and `no-patch` stay as before.

For each answer the judge also writes its `effect` (a fingerprint of what it adds and removes, comments aside)
and its `size` into `verdict.json`.

### Choose (`choose`)

The answer is chosen by what was proved, never by who answered first. The order is:

1. The verdict: `solved` before `progress` before `untested`.
2. For `progress`, the number of tests or errors gone.
3. Agreement: how many other answers have the same effect. Two free models that reach the same change on their
   own count as evidence.
4. The smaller change.

The provider order only breaks a full tie.

### Record (`tools/automat-bench.py record_round`, `tools/automat-memory.py`)

The round's answers are noted with the chosen one last, so that no answer of a round closes another. Each record
keeps:

- `outcome`:
  - `published`: the answer that was chosen and pushed.
  - `candidate`: it passed the judge, but another answer was chosen. The model's ability is kept, and nothing of
    it is counted as failed.
  - `ineffective`: it changed nothing that runs.
  - The other failures keep their own outcomes, as before.
- `proof`: the verdict.
- For the pushed fix of a real branch, `verify`: its failed jobs, as `workflow.yml|job`
  (`tools/automat-rules.py failed_jobs`).

A provider that could not answer leaves no record: its quota, a missing key, an error of its service or its time
running out are never the model's failure. When no reason was given, an error is "not asked".

### Proof at the merge (`tools/automat-rules.py proof_lines`, `tools/automerge.py`)

For an untested fix, `automat-fix.yml` writes into its commit, written by the workflow and never by an AI:

    Proof: the failed job must pass on this commit: .github/workflows/<file>, job <job>

It does so only for a workflow whose run on an automation branch publishes nothing (`REPLAYABLE`). For example,
`daily-maintenance.yml` run on a branch is a rehearsal: it builds the candidates from that branch and pushes
nothing. The verified merge treats these lines the way it treats rule 10's lines:

- it starts the job on the fix's commit (`ensure_runs`);
- it waits while that run is not complete (`replaying`, the verdict "wait");
- it merges only when the job passed there (`failed_job_unproven`).

If the run on the fix's commit ended without that job (the work is no longer planned there), the merge does not
wait for ever. It goes on when main's newest run has the job passed or no longer has it (`gone`), and the proof
moves to main (see below). While the job still fails on main, a fix that only left the job out proves nothing and
does not merge.

A commit without such a line is judged as before, so PR #540 is neither blocked nor changed by this.

### Verification after the merge (`tools/automat-memory.py merged`, `settle`, `automerge.yml`)

When a fix merges, its record gets `merged_at` and `verified`:

- `proven`: the judge saw the failure go (`solved` or `progress`).
- `pending`, still to be verified: the failed job is known. The merge may have waited for it on the fix's
  commit, but that commit is not `main`, so the record only says proven once the job passes on `main`. Every run of
  `automerge.yml`'s memory step calls `settle`. It reads main's newest completed run of each pending job (GET
  calls only) and marks the fix `proven` once the job passed in a run that began after the merge. If that job
  never runs again, the fix stays `pending`. It is never assumed proven.
- `failed`: the same error was attempted again, on any real branch, before any proof. The fix did not hold. Its
  patch joins the fingerprints "already failed", the next round's prompt lists it, and the normal plan repairs
  `main` again. An exercise (bench or drill) only replays an error, so it never marks a real fix failed.
- `unverified`: nothing names a job that could prove it (older records).

Proven and unverified never mix. This holds for every fix: updates of I.K.E., repairs of `main`, and AUTOMAT's
own repairs.

### Reviewers (`tools/ai-review.py review`)

No single reviewer decides alone, and the review is no vote:

- **Unfounded reject.** A reject that names nothing in the change (no changed file, and no quote of 16
  characters of a changed line: `grounded`) is set aside, and the next reviewer is asked.
- **Objection.** The first grounded reject is an objection. The next reviewer, of another provider, reads it as
  data (`OBJECTION_NOTE`).
- **Upheld.** A second grounded reject upholds it. The fix is refused, and both reasons go to the next attempt.
- **Overruled.** Approves that answer it point by point (`Objection: ...`) overrule it. One is enough, or two of
  two other providers when the objection says yes on a safety item (Q2, Q3, Q4, Q6, Q7) or the change is to a
  workflow or a reserved part.
- **Ignored objection.** An approve that ignores the objection does not count.
- **No answer.** An objection nobody could answer yet leaves the review unanswered: it is asked again later,
  never approved.
- **No bypass.** The deterministic checks ran before the review, and the merge still requires them. A reviewer
  only adds a condition; it never replaces one.
- **Order.** The reviewers' order turns with the commit reviewed (`reviewers_for`, seed = the commit), so no
  reviewer is always first.

The stricter rules for workflows and reserved parts (`WORKFLOW_REVIEWS`) are unchanged.

### An equal start

- **Models.** Inside each provider the models take turns as the first one asked, round by round
  (`tools/autofix-reserve.py _in_turn`). Before, this held for Kilo and OpenCode only. Now it holds for every
  provider, Antigravity's Gemini models included. No order taken from an older bench decides who is asked
  first.
- **Reviewers.** They take turns as above.

### Reset of the old evaluations

The old judge's evaluations are wrong in a known way: same-round answers were recorded as failed, the credit went
to the wrong answer, and provider errors were counted as failures. Once this change is merged, one commit on
`automat/memory` (made by Claude by hand, not by code in the repository) resets them:

- **Removed:** the exercises' records and rows (`automation/bench/`, `automation/update/drill-`). The bench and
  the drills start again from nothing.
- **Re-judged:** PR #540's round, with the new judge's verdicts. The pushed fix (Antigravity's) becomes
  `published` with proof `untested` and `verify` `daily-maintenance.yml|candidate (translate-runtime)`. Groq's
  comment-only answer becomes `ineffective`. Kilo, OpenCode and Cloudflare become `candidate`. The row of
  failures goes back from five to one.
- **Kept:**
  - the real branches' records from other rounds (their failures across rounds are real);
  - the closed rows;
  - the solved hints of real fixes;
  - `quota.json` (quotas, limits, availability).
- **Archive:** the branch's history before that commit holds the original data. It is never read by the judge.

No other part of AUTOMAT reads an evaluation. `tools/automat-bench.py provider` reads only the exercises'
records, and those are removed. `tools/ai-quota.py long_retried` reads the rows of real failures. The weekly
scoreboard counts requests, not merits.

## Integration with the main conversation

The main conversation agreed to keep away from these files until this change is merged:
`tools/automat-memory.py`, `tools/automat-bench.py`, `judge` and `choose` in `tools/automat-fix.py`, `review` in
`tools/ai-review.py`, and the proof requirement in `tools/automerge.py`. This change also touches:

- `tools/autofix-reserve.py`: `chain`, `_in_turn`, `TAKE_TURNS` removed;
- the comments on model orders in `tools/ai-providers.py`;
- the decide step of `automat-fix.yml`;
- the memory step of `automerge.yml`.

## Not done here (proposals)

- **Prepare once.** Done on 2026-12-07 (docs/automat/PREPARE.md): the job `base` prepares the copy once, the asks
  take it, and a check takes it only on the same machine.
- **Don't wait for slow providers.** Partly done (docs/automat/PREPARE.md): the asks no longer set up the tests'
  environment, an ask job lasts at most 20 minutes, and the same answer is judged once. `decide` still waits for
  every check, so that every usable answer reaches the judge.
- **A re-review that remembers.** A re-review of a later commit on the same branch could read the earlier
  objections. Today it starts fresh.
- **Faster proof.** A rehearsal could start `automerge.yml` when it ends, instead of waiting for the next
  trigger.
