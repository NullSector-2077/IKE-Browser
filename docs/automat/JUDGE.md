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
- `untested`: no test names the failure, or the tests that name it did not run here (skipped, or none found).
  The failed job itself is the proof (see "Proof at the merge"). A skipped test never proves anything: the
  judge reads pytest's own lines (`tools/autofix-inner.py ran`: failed, not run, partial or passed), not its
  exit code, which is 0 when every test was skipped. Only the documented environment skips
  (`tools/test-categories.py EXPECTED_SKIPS`) leave a run whole.
- `no-effect`: only comments or documents changed, and no test can judge the answer. Nothing that runs changed
  (`no_effect`, which compares the Python syntax tree without docstrings but with the linters' directives, or
  the other files' lines without the whole-line comments sure to be ones). When in doubt a line counts:
  indentation, blank lines, a filter list's `##` rule, a CSS selector and a linter's directive all do. It is
  recorded `ineffective` and never chosen.
- `build`, `patch-refused`, `lint`, `tests-new`, `start` and `no-patch` stay as before.

For each answer the judge also writes its `effect` (a fingerprint of what it adds and removes, comments aside)
and its `size` into `verdict.json`.

### Choose (`choose`)

The answer is chosen by what was proved, never by who answered first. The order is:

1. The verdict: `solved` before `progress` before `untested`.
2. For `progress`, the number of tests or errors gone.
3. Agreement: how many other models wrote the same effect. Two free models that reach the same change on their
   own count as evidence. One model served by two providers counts once (`model_identity` in
   `tools/ai-providers.py`: the id without "Provider / ", its publisher's path and a free mark, so
   "@cf/openai/gpt-oss-120b" and "openai/gpt-oss-120b" are one model). An id that says nothing more stays its
   own model: no catalogue.
4. The smaller change.

The provider order only breaks a full tie.

### Record (`tools/automat-fix.py record_round`, `tools/automat-memory.py`)

The round's answers are noted with the chosen one last, so that no answer of a round closes another. Each record
keeps:

- `outcome`:
  - `published`: the answer that was chosen and pushed.
  - `candidate`: it passed the judge, but another answer was chosen. The model's ability is kept, and nothing of
    it is counted as failed.
  - `ineffective`: it changed nothing that runs.
  - `partial`: the published fix took a part of the failure away, and the next round went on from it. It is no
    failure, and its patch is not refused.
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

- it starts the job on the fix's commit (`owed_runs`, `start_owed`). On a fix round's own push that is all that starts,
  when the job's workflow is not one of Tests, Security and Arch Linux themselves (`first_runs`, 2026-12-20):
  they start on that commit once the job's run has ended and not badly, so a fix whose proof fails costs the
  proof alone (JAMS.md 52). A job that passed, was skipped or is no longer in the run holds nothing back: the
  rules below judge it;
- it waits while that run is not complete (`replaying`, the verdict "wait");
- it merges only when the job passed there (`failed_job_unproven`).

If the run on the fix's commit ended without that job (the work is no longer planned there), the merge does not
wait for ever. It goes on when main's newest run has the job passed or no longer has it (`gone`), and the proof
moves to main (see below). While the job still fails on main, a fix that only left the job out proves nothing and
does not merge.

A run that ended well without the job because a component's source could not be read (GitHub refusing the runner,
the network: the daily check's notice on the run) is neither: no proof was given and nothing was planned away. On
the fix's commit it is "unread" (`proof_runs`): the judge starts nothing else for it, the run goes once more, at
once the first time, then half an hour after its last try (`owed_runs`, by any pass of the judge), and
meanwhile the pull request is not judged (`judge_pr`: the job is not "gone", no person and no AI round is asked); after
a day it is read as any run without the job. When GitHub cannot be read about the proof at all, the pull request
is judged on a later pass, never as if the job were gone. On main such a run tells nothing of the jobs it lacks (`_main_runs`),
so `gone` does not answer from it (JAMS.md 58).

A commit without such a line is judged as before, so PR #540 is neither blocked nor changed by this.

### Verification after the merge (`tools/automat-memory.py merged`, `settle`, `automerge.yml`)

When a fix merges, its record gets `merged_at` and `verified`:

- `pending`, still to be verified: the failed job is known (for failing tests, their workflow's whole run: the
  shards move tests between jobs from run to run). Whatever the judge saw on its copy, the failure was `main`'s:
  the merge may have waited for the job on the fix's commit, but that commit is not `main`, so the record only
  says proven once the job passes on `main`. Every run of
  `automerge.yml`'s memory step calls `settle`. It reads main's newest completed run of each pending job (GET
  calls only) and marks the fix `proven` once the job passed in a run that began after the merge. If that job
  never runs again, the fix stays `pending`. It is never assumed proven. Only then is it a "SOLVED BEFORE" hint
  for the next rounds: a pending fix is never shown to the AIs as a solution.
- `proven`: a fix after `settle`. Nothing else proves one (since 2026-12-19 there are no exercises: every record
  is of real maintenance).
- `failed`: the same error was attempted again before any proof, on the fix's component or in one of its jobs
  (the same words in another build's job are a like error, not this one). The fix did not hold. Its
  patch joins the fingerprints "already failed", the next round's prompt lists it, and the normal plan repairs
  `main` again.
- `unverified`: nothing names a job that could prove it (older records).

Proven and unverified never mix. This holds for every fix: updates of I.K.E., repairs of `main`, and AUTOMAT's
own repairs.

### Reviewers (`tools/ai-review.py review`)

No single reviewer decides alone, and the review is no vote:

- **Unfounded reject.** A reject that names nothing in the change (no changed file, and no quote of 16
  characters of a changed line: `grounded`) is set aside, and the next reviewer is asked.
- **Objection.** A grounded reject is an objection. The next reviewers, of other providers, read it as data
  (`OBJECTION_NOTE`).
- **Upheld.** A reject of the same point upholds it (`same_point`: a changed line both quote; in one file, when
  either quotes no line of it or both say yes on the same item). The fix is refused, and both reasons go to the
  next attempt. A reject of another point does not uphold it: it is one more objection.
- **Overruled.** Approves that answer each objection on its point (`Objection: ...`, naming what it names)
  overrule it. One is enough, or two of two other providers when the objection says yes on a safety item (Q2,
  Q3, Q4, Q6, Q7) or the change is to a workflow or a reserved part. An overruled objection is shown at the
  signature (`tools/release-notice.py`).
- **Ignored objection.** An approve that leaves an objection unanswered, or answers it without naming its point,
  does not count.
- **Independence.** Never the author's provider, and never the author's model through another provider
  (`model_identity`).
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
  provider, Antigravity's Gemini models included. No order taken from an older ranking decides who is
  asked first.
- **Reviewers.** They take turns as above.

### Reset of the old evaluations

The old judge's evaluations are wrong in a known way: same-round answers were recorded as failed, the credit went
to the wrong answer, and provider errors were counted as failures. Once this change is merged, one commit on
`automat/memory` (made by Claude by hand, not by code in the repository) resets them:

- **Removed:** the exercises' records and rows (`automation/bench/`, `automation/update/drill-`). The
  exercises themselves were deleted on 2026-12-19 (ROADMAP.md), with what was left of their records.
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

No other part of AUTOMAT reads an evaluation. `tools/ai-quota.py long_retried` reads the rows of real failures. The weekly
scoreboard reads no evaluation either: since 2026-12-20 it counts the records of AUTOMAT's memory themselves
(`tools/automat-scoreboard.py` `ai_merit`: each record's `proof`, `outcome` and `verified`), per provider: the patches
of the week that reached the judge, those it proved (`solved`, `progress`), those it could not test (`untested`),
those it refused, those put on a branch, the fixes merged and what `main` then showed. Counts only, next to the
provider's availability and machine minutes: no score is made of them, and nothing that asks or chooses an AI reads
the scoreboard.

## The consolidation of 2026-12-07

An independent audit of `main` at 50981d6 checked each point on the code. What it found, reproduced and fixed:

- **A skipped test proved a fix.** pytest ends with 0 when every test was skipped. `prepare` then called the
  failure flaky, the judge called an answer `solved`, and `progress` counted a skipped test as now passing.
  Fixed with `ran` (above). The same flaw sat in `tools/autofix-inner.py try_verdict`, which nothing used any
  more: removed.
- **`no_effect` dropped lines that run**: YAML indentation, blank lines, filter rules (`##` in a `.txt`), CSS
  selectors and linter directives. It also ran when tests could judge the answer. Fixed (above).
- **The memory gave pending fixes as solutions.** `merged` added a hint at the merge, and `progress` counted as
  proven. Fixed: only `settle` proves, and a hint follows only a proof. A failed fix is marked by its component
  or job, never by its signature alone. `bound()` keeps every key that holds a published or pending fix.
- **One model, two providers.** Agreement and reviewer independence now use the model's identity (above).
- **A reject of another point upheld an objection**, and an approve that named nothing of it overruled it.
  Fixed (`same_point`).
- **`tools/same-tree.py` took an older passed run over a newer failed one.** Only the newest run of the head
  counts now, and it must have finished. The other readers were checked: `tools/maintenance-ledger.py run_info`,
  `tools/ai-quota.py`, `tools/automerge.py` and `tools/release-gate.py` read the newest run. The release gate's
  fallback with no finishing times took any success; now every run must have passed.
- **The signature did not require RustSec's advisories**, which the verified merge requires. The release gate's
  `REQUIRED` are now the merge's `VERIFIED_CHECKS` (a test keeps them equal). The signing notice also lists the
  merged fixes nothing proved yet, and the overruled objections.

What remains uncertain:

- A proven fix whose error later comes back keeps its hint: it was proven once, and the new attempt is recorded.
- `model_identity` reads only what an id says. Two ids of one model that share no name (a provider's own alias)
  still count as two models. No catalogue is kept on purpose.
- `same_point` judges by what the reasons quote. Two reviewers who describe one problem by quoting different
  lines of different files count as two points: the fix then waits ("no-answer") for a third reviewer, it is
  never approved by that.
- A pending fix whose job never runs again on `main` stays pending and is listed at every signature until it
  does.

## Integration with the main conversation

The main conversation agreed to keep away from these files until this change is merged:
`tools/automat-memory.py`, the round's record (then in a tool deleted on 2026-12-19, now
`tools/automat-fix.py record_round`), `judge` and `choose` in `tools/automat-fix.py`, `review` in
`tools/ai-review.py`, and the proof requirement in `tools/automerge.py`. This change also touches:

- `tools/autofix-reserve.py`: `chain`, `_in_turn`, `TAKE_TURNS` removed;
- the comments on model orders in `tools/ai-providers.py`;
- the decide step of `automat-fix.yml`;
- the memory step of `automerge.yml`.

The consolidation of 2026-12-07 touches, besides those: `model_identity` in `tools/ai-providers.py`,
`tools/same-tree.py`, `REQUIRED` in `tools/release-gate.py` (and its names in `tools/publish.py` and
`tools/mutation-check.py`), the signing notice's lists in `tools/release-notice.py`, the record step of
`automat-fix.yml` (`--failure`), and `tools/autofix-inner.py` (`try_verdict` removed). It changes nothing of the
translator's own fix, of the providers' order or of their quotas.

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
