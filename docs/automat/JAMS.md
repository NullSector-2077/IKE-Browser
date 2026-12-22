# AUTOMAT: the manual of jams

A jam is anything that stops a pull request, or AUTOMAT's daily work, for a
reason that has nothing to do with the change it carries. Written on
2026-11-25 from the jams of 2026-11-24 and 2026-11-25, at the owner's request
("AUTOMAT must learn from these simple, banal errors too").

For each jam: **the sign** (what is seen on GitHub), **the cause**, **what
was done**, **the guard** that keeps it from coming back, and **the rule** for
the next time. A jam whose guard is a test is in `tests/test_lessons.py` or
next to the code it guards.
Numbers never change: an entry whose part of AUTOMAT is gone is removed and its number
left free (21, the old recipes, 2026-12-07).

## How to read a red pull request (in this order)

1. **Is the same failure on every open pull request at once?** Then it is
   not their fault: it is a shared step (a mirror, a runner, a workflow, a
   provider). Fix the shared step once, on its own branch, then bring the
   others up to date (jam 8).
2. **Was the run made on an old merge?** A pull request's run tests the merge
   of its branch with `main` *as it was when the run started*. "Re-run failed
   jobs" reuses that same old merge, also after `main` was fixed (jam 4).
   Bring the branch up to date instead.
3. **Does it fail only at some hours, or only in one shard?** Then it is the
   test, not the change (jams 6 and 7).
4. **Did "Nothing gets worse" fail on values that move by a few millionths?**
   Compare the branch's `ike/resources/fingerprint.js` with `main`'s: a
   branch behind `main` measures the old protection (jam 10).
5. Only then read the change itself.

## The jams

### 1. The false alarm of the fonts ("Nothing gets worse", 2026-11-24, #157)

- **Sign**: "Nothing gets worse" said the fonts got worse on a change that
  did not touch them.
- **Cause**: the comparison measured before the font check had settled, so
  `main` and the candidate were read in different states.
- **Done**: the measure is taken after the font check (#157).
- **Guard**: the order is in the check itself (the "Nothing gets worse"
  conversation keeps it).
- **Rule**: a "worse" that the change cannot explain is first a question about
  the measure, never a reason to touch the protection.

### 2. A test imported a module the test machine does not have (yaml, #155)

- **Sign**: three new tests stopped with `ModuleNotFoundError: yaml` before
  checking anything.
- **Cause**: `yaml` is not in `tools/test-requirements.txt`.
- **Done**: the tests read the workflows without a YAML library (b2ad3d7).
- **Guard**: `tests/test_lessons.py`, lesson 2: every module a test imports
  is in the standard library, the repository or the requirements.

### 3. Tests imported I.K.E. from the checkout (ROOT) instead of the copy under test (#155, #174, #176)

- **Sign**: "tests installed k/4" failed with "another copy of I.K.E. is
  imported", on tests that passed everywhere else.
- **Cause**: a test put the checkout first on `sys.path`; in the installed
  package's shards the next test of the same process found the wrong copy.
  `tools/check-components.py` then read the wrong copy too.
- **Done**: tests import from `conftest.APP`; `check-components` takes any
  other copy out of `sys.modules`, imports the given one and puts the other
  back (#174, #176).
- **Guard**: `tests/test_lessons.py`, lesson 1, and
  `tests/test_check_components_import.py`.

### 4. "Re-run failed jobs" reused the old merge

- **Sign**: a fix landed on `main`, the failed jobs of a pull request were run
  again, and they failed in exactly the same way.
- **Cause**: a `pull_request` run is tied to the merge commit made when it
  started. A re-run takes that same commit and the workflows and tools in it.
- **Done**: the pull requests were brought up to date with `main` (GitHub's
  "Update branch", `PUT /repos/{owner}/{repo}/pulls/{n}/update-branch`),
  which makes a new merge and new runs.
- **Rule**: after a fix of a shared step, update the branches, never re-run.
  An update by a person or Claude adds "Merge branch 'main' into …", which
  the verified merge accepts since 2026-11-27 exactly like its own refresh
  (`tools/automerge.py` `UPDATE_BRANCH`, `refresh_problem`: two parents, the
  second in `main`, the very tree git computes again), so the candidate still
  merges by itself. A merge GitHub resolved otherwise is refused, as before,
  and Claude merges it when green.

### 5. Arch Linux does not run on most pull requests

- **Sign**: a pull request merged green, then "Arch Linux" failed on `main`.
- **Cause**: `arch.yml` runs on pull requests only when they touch the
  package or `arch.yml` itself (it is long); it does run on every branch of
  the automation before its merge, and on every push to `main`.
- **Rule**: before merging a person's or Claude's pull request that changes
  what ships (`ike/`, `ike_boot.py`, the engine, the package), start Arch on
  its branch by hand (`gh workflow run arch.yml --ref <branch>`) and wait for
  it.

### 6. Tests that depended on the hour of the day (#166)

- **Sign**: a test of the quotas failed on `main` at 00:50 UTC only (Tests
  and Arch, shard 3), and passed again later.
- **Cause**: the test put every provider on the repository's UTC day, while
  each provider has its own day (Gemini resets at midnight Pacific time).
- **Done**: the test uses `quota.provider_day`, as the tool does.
- **Rule**: a test of time never reads the clock: it passes a fixed `now`,
  and walks the hours that matter (just before and after each provider's
  reset).

### 7. The order of the tests in the shards (#173, #174)

- **Sign**: "tests installed 2/4" failed after a pull request only *added* a
  test file.
- **Cause**: the shard plan balances whole files by their durations; a new
  file moved `test_lists_providers` next to a test that left the checkout
  imported (jam 3). The bug was old; the new order showed it.
- **Rule**: a failure that appears when files move between shards is a test
  that leaves something behind (an import, an environment variable, a file).
  Find the test that ran before it in that shard (the shard's junit file
  lists the order) and fix that one.

### 8. An Arch mirror lost a file of the day's snapshot (zxing-cpp .sig 404, #177)

- **Sign**: every Arch run of every open candidate (#154, #169, #170, #171)
  failed the same way: `failed retrieving file
  'zxing-cpp-3.1.1-1-x86_64.pkg.tar.zst.sig' … 404`, then `failed to commit
  transaction`.
- **Cause**: the runs use one day's snapshot; the mirrors listed first had
  already dropped that version's signature, and pacman stopped instead of
  asking the archive.
- **Done**: the package steps retry once with only the snapshot's Arch Linux
  Archive server, which keeps every version, with a warning (#177).
- **Guard**: `tests/test_shards.py`.
- **Rule**: jam 1 of "How to read": the same failure everywhere is the shared
  step's.

### 9. The free AI providers stalled (#173, #179)

- **Sign**: PR #111 was "retrying" for days, and the "Automatic fix" runs
  said "Reserves: none" or asked nobody.
- **Cause, first stall (#173)**: each provider was skipped for a reason of its
  own: a 429 of concurrency read as the day's quota, the reviewers' reserve,
  a request larger than Groq's minute.
- **Cause, second stall (#179, run 45625320020)**: a wrong "spent today" mark
  of Z.AI, written before #173, stayed for the rest of the day; OpenRouter's
  free models answered 429 because their pool at the upstream provider was
  busy, and the run waited 61 s on each as if the whole account were blocked;
  the reasoning models used all their room for reasoning and gave no text.
  It was not OpenRouter's privacy setting (that is a 404 "No endpoints found
  matching your data policy", reported plainly when it happens).
- **Done**: see docs/MAINTENANCE.md, "No deadlock of the free quotas". A
  "spent today" mark is checked again after three hours; a busy free model
  hands over to the next at once; the provider's own words are in the log.
- **Guard**: `tests/test_automat_deadlock.py`,
  `tests/test_automat_stall_1125.py`; the watchdog (`stuck_text`) says a
  branch that asked nobody for two days.

### 10. A candidate behind `main` measured the old protection ("Nothing gets worse", #171)

- **Sign**: "Nothing gets worse" found 6 rows worse (canvas, fonts, frame at
  Strict and Maximum) on a Dark Reader update that does not touch the
  fingerprint protection.
- **Cause**: the branch was made before #175 changed the width noise; `main`
  had it, the branch did not, so the two measured different protections.
- **Rule**: bring the branch up to date (jam 4), never add allowlist entries
  for it.

### 11. The Arch archive was too slow for every part at once (main 65bb121, #186)

- **Sign**: every Arch part failed on `main` after #177: a mirror had dropped a
  file (404), the fallback asked the archive alone, and the archive "sent
  nothing for 10 s" ("Operation too slow"), then pacman skipped it.
- **Cause**: ten parts asked the archive at once, five files each.
- **Done**: the archive first and the mirrors after it, one file at a time, with
  no limit of slowness, three tries after 30, 120 and 300 s; never another
  database, so every part still tests the same packages (#186).
- **Guard**: `tests/test_shards.py`.

### 12. The free models spent their whole answer on reasoning (run 45983654916, #187)

- **Sign**: after #179 the models were asked, but the log said `cutoff` for
  almost every one.
- **Cause**: reasoning models count their reasoning in the answer's room.
- **Done**: each provider is asked for little reasoning with its own parameter,
  and a model cut off is asked again with its reasoning off (#187).
- **Guard**: `tests/test_automat_reasoning_cutoff.py`.

### 13. An impossible task given to the AIs for five days (PR #111, #190)

- **Sign**: a pull request "retrying" for days; the free models' fix was a
  helper nothing called and a function put inside a class; the guard refused it.
- **Cause**: the finding (an AdBlock engine limit: `csp=` with `$doc`) could not
  be fixed in I.K.E.'s adapter, and I.K.E. applies no `$csp` rule at all; the
  AIs had only the engine's error.
- **Done**: engine limits are no longer given to an AI (`ENGINE_LIMITS`); the AIs
  get AUTOMAT's playbook (`tools/automat-playbook.py`); a test guards the class
  the fix broke; #111 closed at the owner's order (#190).
- **Rule**: before giving a task to the AIs, ask "can this be fixed in the files
  they may change?" If not, it is Claude's work, recorded as a gap.

### 14. A test that failed only in CI hid a real defect (test_handoff, #201, #206, 2026-11-27)

- **Sign**: `test_handoffs_are_shown_only_when_the_desktop_has_the_app` failed
  in "tests shard 4/4" on every run of main after 1.1.28's merge, never
  locally; a missing file changed from run to run. It blocked the signature
  (`tools/publish.py` needs main's tests green).
- **Cause**: longer waits did not help. What helped was making the test say
  everything: the engine's own answer for each download (#206). It showed that
  one hand-off download (the image already shown in the page) started and
  never finished: "Open image in…" could do nothing for a user too.
- **Rule**: when a test fails only sometimes, first make its failure message
  complete (what the program and the engine said), then fix the cause. A
  longer wait is never the fix; re-running is only a stop-gap.

### 15. The tests ran again after AUTOMAT's own attempt (a simulated update, 2026-11-27)

- **Sign**: after "autofix: attempt 1" (a recipe fixed one of six breaks) the
  tests failed on the five left, and the plan chose "rerun" (the rule for a
  test that fails only sometimes): a round of 40 minutes lost per attempt.
- **Done**: a failing commit that the automatic fix itself wrote goes to the
  next attempt at once (`tools/autofix-plan.py`, `own_attempt`).

### 16. A failure of main fixed by a person kept other work paused (2026-11-27)

- **Sign**: a simulated update's second attempt asked nobody: "paused for real updates
  first: ... pending (automation/autofix-main)".
- **Cause**: main's tests had failed that evening (a flaky test); the automatic
  fix opened a row for `automation/autofix-main`; a person's pull request then
  fixed main, so no automatic fix ever ended the row.
- **Done**: that row ends when main's newest finished Tests run passed after it
  (`tools/ai-quota.py` `main_green_since`), whoever fixed main.

### 17. A fix in conflict with main got no tests at all (a simulated update, 2026-11-28, PR #208)

- **Sign**: after "autofix: attempt 1" the simulated update's pull request showed only "ChatGPT fix guard" (skipped);
  no Tests, Security or Arch run started, and nothing happened for an hour.
- **Cause**: the fix's commit adds a CHANGELOG line (main's version was published); main's CHANGELOG had
  changed at the top (1.1.31's notes), so the pull request conflicted with main. GitHub starts no
  `pull_request` run on a pull request in conflict, and the verified merge refreshed a candidate only once
  it was fully verified: nothing would ever judge it.
- **Done**: the automatic fix asks the verified merge at once after its push (`automerge.yml`, `sha`); a
  pull request of the automation in conflict with main is refreshed first, verified or not
  (`tools/automerge.py` `conflicts_with_main`), and its tests start on the refreshed commit.
- **Guard**: `tests/test_merge_and_mail.py`,
  `test_a_candidate_in_conflict_with_main_is_refreshed_before_any_check`.
- **Rule**: a pull request with no checks on its last commit is first a question about GitHub's
  mergeability, never a reason to re-run.

### 18. The reserves could never fix a large file (a simulated update, 2026-11-28, #231)

- **Sign**: "answer not usable: ike/window.py is not one of the files shown", attempt after attempt.
- **Cause**: the reserves get whole files up to 60 000 characters; `ike/window.py` (175 KB) never fits, and
  an edit was accepted only in a file shown whole, although the code at the failure was in the excerpt.
- **Done**: a file whose excerpt at the failure is shown may be edited too; since 2026-12-07 no answer is
  refused for the file it names (49 answers in three days still were): AUTOMAT's rules say which files may
  change, the text to replace must be found in the file, the checks after it are the same.
- **Guard**: `tests/test_reserve_excerpt_edits.py`.

### 19. A limit of one model's answers stopped a whole provider (Groq, 2026-11-28, #234)

- **Sign**: "Groq: not asked: even the smallest request ... is larger than its limit per minute (1000 tokens)".
- **Cause**: one model's 429 said "output tokens per minute (OTPM): Limit 1000"; it was learned as Groq's
  limit of tokens a minute and kept for the next days, and since no request fitted it, Groq was never asked
  again, so its headers could not correct it.
- **Done**: an output limit is not learned; the headers' readings come before a learned value.
- **Guard**: `tests/test_groq_output_limit.py`.
- **Rule**: a learned limit that makes a provider unaskable must be one that a later answer can correct.

### 20. Gemini's agent never ran in the closed room (2026-11-25 to 2026-11-28)

- **Sign**: "Agent stopped: temporary" for every Gemini model (2026-11-25), "Agent stopped: timeout" after 8
  minutes (2026-11-28), and each time "Ricerche di nomi (DNS) dell'agente bloccate: ~150".
- **Cause**: the Antigravity CLI looks up names besides the Gemini API (pinned in /etc/hosts); the closed room
  refuses every lookup, so the CLI never reached its work. Gemini had made no fix at all.
- **Done**: Gemini is asked through its own API by the reserves' step (the host the reviewers already use),
  under Antigravity's name and quota, with a budget that holds whole large files (`tools/autofix-reserve.py`
  `chain`, `tools/ai-providers.py` `GEMINI_OPENAI`); the CLI was removed with the old fix on 2026-12-02.
- **Guard**: `tests/test_gemini_api_first.py`.
- **Rule**: a provider that never produced an answer is first a question about whether it can run at all.

### 22. A correct fix undone because a line "a person must read" was touched (2026-11-30)

- **Sign**: a simulated Qt update on 1.1.35, attempts 2 to 5. Gemini read `recentlyAudible` and `Discarded` from both
  releases in `ike/features.py` (a correct fix). The verified merge kept it for a person: "a line a person must
  read (if audible or view.url().scheme() not in ("http", "https", ...". The next attempts undid the fix.
- **Cause**: the changed line already held "https"; any added or changed line with such words is read by a
  person (`tools/automerge.py` PERSON_LINES, a protection, left as it is). The AI took the refusal as "the change
  was wrong".
- **Done**: when the refusal is "a line a person must read", the next attempt is told to keep that line as it
  was, to make the change in the lines before it, and to keep the fix (`tools/autofix-plan.py` refusal_notes).
- **Guard**: `tests/test_full_auto.py::test_a_refused_fix_is_planned_again_with_the_reasons`.
- **Rule**: a refusal says what to keep as much as what to change; otherwise an AI undoes good work.

### 23. Groq unasked for two days: a learned limit came back as the provider's own (2026-11-28 to 2026-11-30)

- **Sign**: every fix and review of 2026-11-29 and 2026-11-30: "Groq: even the smallest request (... 4325 tokens) is
  larger than its limit per minute (1000 tokens): not asked".
- **Cause**: JAMS 19 stopped learning Groq's *output* limit (1,000 a minute) as its whole limit, but a reading
  learned on 2026-11-28 was already in AUTOMAT's memory, and `quota.merge` dropped its "learned" mark: the next
  days read it as Groq's own header and put it before the data file's 8,000.
- **Done**: the memory keeps "learned" and the model whose answer said a limit (`tools/ai-quota.py` merge, note);
  a minute's reading with neither the mark nor a header's count is not used (`stale_reading`); the log says where a
  limit comes from (`limit_source`).
- **Guard**: `tests/test_groq_output_limit.py`.
- **Rule**: what is stored must keep how it was known; a fix of the learning is not finished until the memory that
  holds the old learning is read with it.

### 24. A repair of main asked no AI: its fix branch was still at a pull request closed long ago (2026-12-07)

- **Sign**: the translation runtime's candidate failed twice the same way on GitHub's new machines; the plan said
  "an AI fix of main" with `tools/build-translate-runtime.sh` at fault, and the AUTOMAT fix round ended at once:
  "the pull request of automation/autofix-main was closed at this commit: that work ended, no AI is asked".
- **Cause**: the check that ends the rounds of work closed by hand (jam of 2026-12-05, a simulated Qt update) also matched
  the fix branch's tip. For a failure of main that tip is only where the fix goes, and it was still the commit of a
  pull request closed on 2026-11-28.
- **Done**: the check applies only to a failure of the branch's own commit; a failure of a commit `main` holds goes
  on (`automat-fix.yml`, "The branch still where the failure was", GitHub's compare of `main` and the commit).
- **Guard**: `tests/test_automat_fix.py`, `test_a_round_on_a_branch_whose_pull_request_was_closed_asks_no_ai`.
- **Rule**: a guard that stops AI work must say whose work it stops; a fix branch's leftovers are never the work.

### 25. A repair of AUTOMAT's own build script raised the browser's version (2026-12-07, #540)

- **Sign**: the AI's repair of `tools/build-translate-runtime.sh` on `automation/autofix-main` got a refresh
  "version raised": `ike/__init__.py`, `PKGBUILD`, `README.md` and `CHANGELOG.md` moved to a new version.
- **Cause**: the merge judge asked a fix of main for a raised version whenever main's version was published, even
  when nothing users receive changed; candidates and reserved repairs already asked it only then.
- **Done**: one rule for every branch, `tools/automerge.py ships`: a published version must be raised only when a
  file outside `tools/`, `tests/`, `docs/`, `.github/` and `.automat/` changes.
- **Guard**: `tests/test_merge_and_mail.py`, `test_a_green_fix_of_interface_code_is_merged`.
- **Rule**: one rule in one place; a branch kind never gets a stricter copy of it.

### 26. A fully checked fix with no verdict: GitHub lost the judge's runs (2026-12-07, #540)

- **Sign**: #540's 40 checks all ended at 19:28 UTC; the two "Merge green fixes" runs they started stayed
  "queued" for good during an outage of GitHub Actions, and no verdict came. The next judge was the daily check,
  the next morning.
- **Cause**: the judge is started only by the end of a check (workflow_run) or by a dispatch; an event GitHub
  loses is never sent again.
- **Done**: every hour `automerge.yml` judges each open pull request of the automation whose checks all ended
  more than half an hour ago with no verdict for its last commit (`tools/automerge.py --unjudged`); it only reads
  and starts the judge.
- **Guard**: `tests/test_full_auto.py`, `test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour`;
  `tests/test_merge_and_mail.py`, `test_the_token_rights_are_the_least_needed`.
- **Rule**: a step that waits for an event also has a slower path that finds the work by itself.

### 27. A merged repair of main waited for the next day to run (2026-12-07, #540)

- **Sign**: #540 repaired the build of the translation runtime that made the daily maintenance fail; the judge
  merged it at 22:08 UTC and started main's Tests, Security and Arch Linux, but not the daily maintenance. The
  failed job, the candidate it held and the proof that the fix worked all waited for the next schedule, 06:17
  UTC the next day.
- **Cause**: after a merge the judge started only the checks every commit runs (`RUNS`), never the workflow
  whose failure the fix answered.
- **Done**: after merging a fix of main (`automation/autofix-main`) the judge also starts on main each workflow
  its commits name ("autofix: attempt N after a failure of "<name>""), other than those it starts anyway
  (`tools/automerge.py failed_on_main`); when they cannot be read nothing more starts and the schedule runs them.
- **Guard**: `tests/test_branch_sweep.py`, `test_merge_it_starts_main_again_and_deletes_the_branch_as_its_last_step`.
- **Rule**: a repair is proven where the failure was, as soon as it is merged.

### 28. Checks cut short by the account's suspension were never run again (2026-12-07 to 2026-12-19, #550)

- **Sign**: #550, AUTOMAT's repair of the translator's link error, was pushed minutes before the account was
  suspended. Its Tests and Arch Linux runs ended "failure" and "cancelled" with no job of their own failed, and
  their check runs stayed "queued". After the account came back the hourly pass skipped it every hour (a check
  still running) and nothing started its checks again.
- **Cause**: the hourly pass judged only commits whose checks had all ended; a run cut short by GitHub (cancelled,
  never started, stale, or "failure" with its jobs never run) was taken as running or failed, never as lost.
- **Done**: every hour, before judging, `tools/automerge.py lost_checks` reads the newest run of each check
  (Tests, Security, Arch Linux) on the pull request's last commit and starts again on its own branch each one that
  was lost: cancelled, never started, stale, queued or running for three hours, or "failure" with no job failed.
  A real failure is left to the fix chain; a run waiting for a person's approval is not counted.
- **Guard**: `tests/test_full_auto.py`, `test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour`.
- **Rule**: a check that never judged the code is run again, not read as a verdict.

### 29. The weekly run with Arch's testing packages never started (2026-12-02 to 2026-12-19)

- **Sign**: every run of "Arch Linux (testing)" (arch-testing.yml) ended in startup_failure, with no job and no
  log, since #448 gave arch.yml's first job `pull-requests: read`. Nothing reported it: a run that never starts
  fails no job, so the fix chain had nothing to plan.
- **Cause**: a called workflow never gets more than its caller's job grants; arch-testing.yml's job granted
  `contents: read` and `actions: write` only.
- **Done**: arch-testing.yml's job grants `pull-requests: read` too (read only).
- **Guard**: `tests/test_shards.py`, `test_a_called_workflow_gets_every_permission_its_jobs_ask`: for every
  workflow that calls another, each permission any job of the called one asks is granted by the caller's job.
- **Rule**: a change to a called workflow's permissions is a change to all its callers.

### 30. An advisory AUTOMAT was already repairing asked the owner to step in (2026-12-19, #552)

- **Sign**: serde 1.0.229 was yanked; the issue "Rust advisories" told the owner "serve il tuo intervento" while
  AUTOMAT had already opened its update (#553, no AI). Nothing ever closed that issue.
- **Cause**: security.yml's notice dated from before AUTOMAT updated a crate by itself, and spoke only on failure.
- **Done**: the notice says it is for information (AUTOMAT repairs it; an advisory with no fixed version is told
  apart, by autofix-plan.py's own issue), and main's next clean run closes it.
- **Guard**: `tests/test_merge_and_mail.py`, `test_every_notice_names_the_owner`.
- **Rule**: a notice asks the owner for something only when AUTOMAT cannot do it, and ends when its cause does.

### 31. AUTOMAT waited 90 minutes behind every pull request while a version waited for its signature (2026-12-19, #553)

- **Sign**: #553 (serde's update, no AI) sat 40 minutes and more in "tests already passed" and "Arch Linux already
  passed": "A release round first" took the Claude sessions' pull requests (#548, #549, #554) for a release.
- **Cause**: `tools/release-round.py` counted main's own version not published yet (1.2.2, waiting for its
  signature) as a release on any pull request that carried it, and every pull request carries main's version.
- **Done**: with main's own version not published yet, only the pull request whose title names that version
  ("1.2.2: ...", as every release's has it) is the release's round; another version than main's still counts on
  any pull request. Its `gh_api` is now `tools/same-tree.py`'s, no longer a copy.
- **Guard**: `tests/test_release_round.py`, `test_a_release_with_mains_own_version_not_published_yet_is_a_release_round`.
- **Rule**: stepping aside for a release is for the release's own round, never for every pull request.

### 32. A second security branch for a crate the first had already moved (2026-12-19, #553)

- **Sign**: serde 1.0.229, serde_core and serde_derive were yanked together. #553 (serde's update) moved all three
  to 1.0.230, but the next Security run on main planned automation/update/security-yanked-serde-core-1.0.229 as
  well: `cargo update -p serde_core` alone could not move it (cargo-deny says so itself) and an AI round started
  for nothing.
- **Cause**: `_main_advisories` took an advisory as waiting only when a branch of its own id was open.
- **Done**: the plan reads the AdBlock engine's Cargo.lock on every waiting security branch
  (`security_locks`); an advisory whose crate one of them has already moved off the reported version gets no
  branch of its own (`_elsewhere`). A lock that cannot be read counts as not moved: nothing is left behind.
- **Guard**: `tests/test_maintenance.py`, `test_a_rustsec_finding_plans_an_isolated_security_fix` and
  `test_the_waiting_security_branches_locks_are_read_and_one_not_read_is_left_out`.
- **Rule**: before a new branch, look whether a waiting one already does the work.

### 33. A security update moved the crates but not their licences (2026-12-19, #553)

- **Sign**: #553 (serde 1.0.229 -> 1.0.230, no AI) failed `tests/test_credits.py`
  `test_rust_libraries_match_cargo_lock`: docs/THIRD-PARTY.md still listed serde 1.0.229.
- **Cause**: the daily maintenance rewrites the licence files whenever it moves the engine's crates
  (`tools/third-party.py`); autofix.yml's security update ran `cargo update` alone and allowed only the Cargo files.
- **Done**: the security update runs `tools/third-party.py` right after `cargo update`; docs/THIRD-PARTY.md and
  licenses/RUST-CRATES.txt are allowed and committed with the Cargo files. When the licence files cannot be
  written the AI fix takes the branch, never a person.
- **Guard**: `tests/test_maintenance.py`, `test_the_security_workflows_are_wired`.
- **Rule**: every path that moves a component moves what follows it, in the same commit.

### 34. An AI "adapted" a test so that it could never fail (2026-12-19, #553)

- **Sign**: on #553 (serde 1.0.230) the licence files were out of date; Cloudflare's answer, pushed as "a test
  adapted to the update" (rule 6), made `tests/test_licences.py` run `tools/third-party.py` before its `--check`:
  the test rewrote the files it checks, so it passed whatever the files were.
- **Cause**: `tools/automat-rules.py weakened` refused skips, removed assertions and tampering, but not a test made
  to act: start a program or write a file.
- **Done**: `ACTING`: an adapted test that starts a program (subprocess, os.system, ...) or writes a file
  (write_text, open for writing, shutil, ...) in its added lines is weakened: an adaptation changes what a test
  expects, never what it does. The verified merge reads the same rules, so the branch cannot merge it.
- **Guard**: `tests/test_automat_rules.py`, `test_a_weakened_test_is_refused` (the writer run first, a file written,
  os.system, open for writing).
- **Rule**: a test adapted to an update keeps checking; it never repairs what it checks.

### 35. AI rounds went on for work another waiting branch already did (2026-12-19, #553)

- **Sign**: 204 of the day's 242 AI requests went to `automation/update/security-yanked-serde-core-1.0.229`,
  while #553 (serde 1.0.230) already moved serde, serde_derive and serde_core together.
- **Cause**: jam 32 stopped new branches for a crate already moved, but a branch made before it kept going: the
  next round ("nobody solved it") and every resumed round asked the AIs again without reading the plan again.
- **Done**: the plan of a security branch (`_own_advisories`) asks no AI when every finding it repairs is already
  moved on main's lock or on another waiting branch's (`_elsewhere`, shared with `_main_advisories`): main counts
  too, for a round on the branch's older commit after the other branch merged; and every round's prep
  asks `tools/autofix-plan.py --needed` first, so a round already started, queued or resumed stops asking as
  soon as the work is done elsewhere. A finding moved nowhere else is still repaired, and so is a crate a lock does
  not hold at all (one only the branch brings); a plan that cannot be read keeps the round going. The same prep
  also stops a round whose branch's pull request was merged at the failure's commit (the branch deleted, the work
  in main, whose own runs say what is left).
- **Guard**: `tests/test_maintenance.py`, `test_a_round_for_work_another_waiting_branch_does_asks_no_ai`;
  `tests/test_automat_fix.py`, `test_a_round_on_a_branch_whose_pull_request_was_closed_asks_no_ai`.
- **Rule**: an AI is asked only for work nobody else is already doing, read again before every round.

### 36. GitHub started no scheduled run after the account was reinstated (2026-12-19)

- **Sign**: no run with the event `schedule` since 2026-12-07 23:10, the day of the suspension; after the account
  was reinstated every schedule was turned off and on again, and still none ran: the daily maintenance of 06:17
  did not start, nor the hourly judge, nor the rounds' resume. Everything an event starts went on.
- **Cause**: the scheduled work had one clock only, GitHub's, and nothing in AUTOMAT noticed when it stopped.
- **Done**: `automat-clock.yml` runs each time one of AUTOMAT's runs ends; `tools/automat-clock.py` lists every
  scheduled workflow whose last time went by 30 minutes ago with no run of that work since, and the workflow
  starts it by dispatch on main. GitHub's own run goes first, a workflow turned off stays off, a workflow that
  cannot be read is not started. `automerge.yml`, `automat-fix.yml` and `health.yml`, whose jobs tell a schedule
  from a dispatch, take the input `schedule` and name the clock's run `<name> (clock)`, the only dispatch that
  counts as their scheduled work. No loop, no runner kept waiting (its own times too since jam 43).
- **Guard**: `tests/test_automat_clock.py` (cron times, the runs that count, what is never started, every
  workflow that tells a schedule apart takes the clock); `tests/test_automerge_trigger.py`.
- **Rule**: work that must happen at a time has a second clock in AUTOMAT itself; GitHub's schedule is never the
  only one.

### 37. Licence files out of step went to the AIs, and one "solved" it in the test (2026-12-19, #553)

- **Sign**: #553 moved serde to 1.0.230 without the licence files (jam 33 writes them with the update since, but
  the branch was made before); every round asked every AI to repair files only `tools/third-party.py` can write,
  none of them may change `licenses/`, and Cloudflare's answer changed the test instead (jam 34). AUTOMAT's memory
  kept that answer as "published: solved".
- **Cause**: a generated file out of step had no repair of its own: after the update's commit only an AI could
  touch the branch, also after a refresh that merges main's crates with the branch's.
- **Done**: `tools/automat-repair.py`, before any AI in every round (job prep, step "What needs no AI", no token):
  main's `tools/third-party.py --root` writes the licence files of the branch's tree again, and a test an AI's
  commit adapted that the rules refuse as they are now (`weakened`) goes back to main's. On a branch behind main
  it reads the refreshed tree, and the refresh is pushed with the repair (`refresh_branch(after=)`). The job
  decide only puts those files in one commit `repair: ... (tools/automat-repair.py, no AI)` (git alone, the
  licence files of that very tree and nothing else) and starts the tests; no provider is asked in that round.
  The verified merge accepts that commit on every branch of the automation when it changes only the licence files
  and tests that are main's again (`repair_problem`), and asks no reviewer when no file of an AI's commit is left
  differing from main. The round's record ends the AI's fix as `merge-refused` with the rule's words
  (`automat-fix.py taken_back`). `third-party.py --root` is the same tool on another copy, nothing else changed.
- **Guard**: `tests/test_automat_repair.py` (the scenario of #553 from the commits to the merge with no AI
  request, another component, a hand-written file, a skipped test, an allowed adaptation left alone, the refresh,
  what apply never takes, the memory); `tests/test_merge_and_mail.py`,
  `test_automats_own_repair_is_judged_by_its_files`.
- **Rule**: what a tool generates is repaired by that tool, before any AI is asked; an AI never guesses it.

### 38. AUTOMAT's clock started a drill (2026-12-19, #560)

- **Sign**: the clock's first tick started every scheduled workflow that was late, the daily maintenance among
  them, and also a new drill (#560): `automat-drill.yml`, turned on again with the other schedules, took the
  clock's dispatch for a start by hand.
- **Cause**: a dispatch with no input takes each input's default, and the drill's `action` defaults to `start`,
  while its scheduled run is the tick. The clock only told apart the workflows that read
  `github.event_name == 'schedule'`.
- **Done**: `tools/automat-clock.py startable`: a workflow whose dispatch has an input with a default that says
  something is started only when it declares the clock's input `schedule`; `daily-maintenance.yml`'s `mode`
  defaults to nothing, as its scheduled run has it. The drill was stopped by its own `stop`, and the drill and
  the bench were deleted the same day (#564).
- **Guard**: `tests/test_automat_clock.py`,
  `test_a_start_by_hand_that_is_another_run_is_never_taken_for_the_scheduled_one` (every real scheduled workflow
  is startable).
- **Rule**: the clock starts only a run that is the scheduled one; a default made for a person is never its.

### 39. The judge refused the security update AUTOMAT itself put on a candidate (2026-12-19, #562, #563)

- **Sign**: every candidate of the day was red on `rust-advisories` for main's yanked serde; AUTOMAT took the
  fixed crate on each candidate's own branch, with no AI, and the judge then said "not merged: a commit the
  automation did not write (security: ...)", next step "judge", for good.
- **Cause**: the planner and `autofix.yml`'s security update write that commit on a candidate's own branch since
  2026-12-07, but the judge's list of the automation's own commits knew it only on `automation/update/security-*`.
- **Done**: `tools/automerge.py` `UPDATE_COMMITS`: the security update is the automation's own commit on a
  candidate's branch too, with the same files (the engine's Cargo files and the licence files) and never the
  version, which a candidate has already.
- **Guard**: `tests/test_merge_and_mail.py`, `test_a_fully_verified_candidate_merges` (the engine's candidate and
  one that ships no crate) and `test_each_missing_piece_keeps_it_from_main_with_a_reason` (more than the crates,
  the version, main's fix branch: refused).
- **Rule**: what one part of AUTOMAT writes on a branch, the judge knows as the automation's own on that branch.

### 40. An untested fix got no proof lines (2026-12-19, found reading #564)

- **Sign**: none: the step that writes "Proof: the failed job must pass on this commit" ended well and wrote
  nothing, so a fix no test could judge would have merged on the other checks alone.
- **Cause**: since 2026-12-07 the rules load `tools/autofix-inner.py` to read a failure, the decide job's copy of
  main's tools did not hold it, and the step dropped the error (`|| : > proof`).
- **Done**: `automat-fix.yml` copies `autofix-inner.py` with the other trusted tools; when the lines cannot be
  written the fix is not pushed and the round waits. Since 2026-12-22 the job copies no tool at all (entry 99).
- **Guard**: `tests/test_automat_fix.py`,
  `test_an_untested_fix_merges_only_when_the_job_that_failed_passed_on_its_commit`: the lines are written by
  main's own tools where they are, before the branch's work tree is made, and the step drops no error.
- **Rule**: a step that writes a protection never drops its own error.

### 41. A commit whose checks ran again was still read by what the cut-off runs left behind (2026-12-19, #550)

- **Sign**: #550's Tests and Arch Linux passed when they ran again (entry 28), and for hours the judge said
  "waiting: a check is still running: tests". No note was written on the pull request, and the hourly pass skipped
  it as "still running". The job its untested fix must make pass (the daily maintenance done again on the branch)
  had been cancelled by the suspension too and never ran again.
- **Cause**: GitHub lists a commit's check runs run by run. The cut-off runs of 2026-12-07 left "tests", "tests
  plan" and others queued for ever and "Arch Linux" cancelled, beside the same checks of the later runs, and the
  judge read every one of them. The hourly pass started again only Tests, Security and Arch Linux, and a cancelled
  run counted as "has run" for the rest.
- **Done**: `tools/automerge.py newest_checks`: each check is read by its newest run on the commit, the bad one
  too (a check that fails or runs when it is started again holds the merge as before). `lost_checks` reads every
  workflow the merge needs on that commit (`runs_of`, the one list `ensure_runs` uses), so a lost proof starts
  again within the hour.
- **Guard**: `tests/test_merge_and_mail.py`, `test_a_fully_verified_candidate_merges` (the leftovers) and
  `test_each_missing_piece_keeps_it_from_main_with_a_reason` (failing or running again);
  `tests/test_full_auto.py`, `test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour`.
- **Rule**: a check is judged by its newest run, and what is started again after an outage is everything the
  merge reads, not a fixed list.

### 42. A failed proof of a fix was seen an hour later, and by the AIs a day later (2026-12-19, #550)

- **Sign**: the proof of #550's untested fix (the daily maintenance done again on its branch) failed at 19:15 UTC
  in "candidate (translate-runtime)". Nothing reacted: no plan, no verdict, no note on the pull request. The
  merge's hourly pass was the first that would look, and its next step for a failed check is "the checks again",
  which the daily check starts the day after.
- **Cause**: the proof is started with the workflow's token, and a run started that way sends no "workflow_run".
  Tests, Arch Linux and Security hand their own result on for that reason; the daily maintenance did not. And the
  plan read a failed "Daily maintenance candidate" as main's on every branch ("its next daily run makes it
  again"), though no daily run makes anything on a fix's branch.
- **Done**: `daily-maintenance.yml` hands its result on with the one rule of `.github/actions/automat-dispatch`
  (`hand-over`: a failure to the plan, on main too when AUTOMAT's clock started the run; `merge-ready`: a passed
  rehearsal to the merge, never on main). `tools/autofix-plan.py _daily_candidates`: on a branch the automation
  fixes the failed rehearsal is the fix's own failure, the next AI round there with the failed step's log; on a
  person's branch the person reads it. `tools/automerge.py ended`: a run whose only job left is the one that
  asks for the verdict is read as ended. The hourly pass is the net (`failed_proof`): a failed proof with no fix
  round since goes to the plan with its run, also when a verdict had left it to the daily check (#550's had,
  at 19:54 UTC), never when the fix's rounds cannot be read.
- **Guard**: `tests/test_automation.py`,
  `test_a_daily_workflow_failing_on_another_branch_is_never_fixed_on_main` (the proof's cases);
  `tests/test_merge_and_mail.py`, the hand-over's wiring of the four workflows; `tests/test_automat_fix.py`,
  `test_an_untested_fix_merges_only_when_the_job_that_failed_passed_on_its_commit`; `tests/test_full_auto.py`,
  `test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour`.
- **Rule**: every run AUTOMAT starts itself must say when it ends, to the part that acts on the result. A pass
  that looks every hour is the net under it, never the way.

### 43. With nothing running, AUTOMAT's clock did not tick (2026-12-19)

- **Sign**: the hourly judge's time of 20:23 UTC went by and GitHub did not start it; main's checks had ended at
  20:41, nothing of AUTOMAT was running, and #550's failed proof (jam 42, a failure older than its fix) waited
  for that pass alone. From 10:00 to 20:30 UTC of that day GitHub started 3 runs of the hourly judge and 10 of
  the resume, which has four times an hour: about one scheduled time in four.
- **Cause**: the clock of jam 36 ticked only when one of AUTOMAT's runs ended. With everything still no run
  ends, so a missed time waited for GitHub's schedule again: the resume's four times an hour were the only
  ticks left, about one an hour.
- **Done**: `automat-clock.yml` has times of its own (minutes 6, 21, 36 and 51, between the resume's): eight
  chances an hour of a tick instead of four. They are only ticks: `tools/automat-clock.py` never lists the
  clock itself (`OWN`), so a missed tick starts nothing. Still GitHub's schedule, which nothing inside GitHub
  replaces when no run ends: more chances, not a certainty.
- **Guard**: `tests/test_automat_clock.py`, `test_what_is_off_early_or_unread_is_never_started` (the clock's own
  file) and `test_the_clock_ticks_after_automat_s_runs_and_at_its_own_times_and_starts_on_main`.
- **Rule**: a net that only events move must also move when nothing happens.

### 44. BeatAPI's three models spent the whole answer on their reasoning (2026-12-19, #550)

- **Sign**: BeatAPI's first real round (run 50543647872): `hy4-flash-free`, `glm-5.3-flash-free` and
  `deepseek-v4.1-flash-free` each "stopped: cutoff (the answer was cut off before its text (its reasoning took
  all the room))", none asked again with its reasoning off, and the provider counted as "did not answer". Its
  check of the same evening had answered: 16 tokens asked, a cutoff read as an answer.
- **Cause**: the registry gave BeatAPI 6,000 tokens of answer, as the providers whose reasoning AUTOMAT can turn
  down. BeatAPI's docs name no such switch for a free id (`reasoning_params` has none for its host), so the
  second try other providers get does not exist there: the room is the only lever.
- **Done**: 12,000 tokens for BeatAPI in `tools/ai-providers.py`, as Kilo's models, whose reasoning has no
  common switch either; under the 32,000 its docs say a balance check may refuse.
- **Guard**: `tests/test_free_list_providers.py`, the registry's test (the room, and that no switch exists).
- **Rule**: a provider whose reasoning cannot be turned down gets the room for it from the first day; a check
  that asks 16 tokens says the provider answers, not that its answers are usable.

### 45. The chosen answer took the earlier fix back: an empty pull request, proven again (2026-12-19, #550)

- **Sign**: the first fix of #550 took `-DCMAKE_CXX_FLAGS="-msse4.1"` out of the translator's build script and
  its proof failed. In the next round (run 50543647872) Antigravity's and OpenCode's answers put the flag back,
  Kilo's, Routeway's and Z.AI's changed the CPU dispatch instead; all were "untested" and the one that put the
  flag back was chosen. The pull request then held no change at all, and its checks and proof ran on main's
  own code, where the work had failed in the first place.
- **Cause**: nothing compared an answer's result with main. The AIs are rightly told that an earlier fix may be
  corrected or taken away; an answer that takes every one of them away and adds nothing was judged as any
  other, and among "untested" equals the agreement of two providers and its size chose it.
- **Done**: `tools/automat-fix.py back_to` (first `back_to_main`): when every file the branch or the answer changes runs as
  main's again, the verdict is "no-effect" (never taken, recorded as ineffective in the memory), whatever a
  test says: on an update's branch it would take the update itself away. A branch that cannot be compared
  with main, or does not differ from it, is never refused by this.
- **Guard**: `tests/test_automat_fix.py`,
  `test_an_answer_that_only_takes_the_branch_back_is_never_taken` and the judge's own test.
- **Rule**: a fix is judged against main too, not only against the branch: main's code is the one state known
  not to be the answer.

### 46. The AIs were told the fix in front of them had been refused, by a note about another commit (2026-12-19, #550)

- **Sign**: the third fix of #550 solved the link error and its proof failed on a new one. The text of the next
  round (run 50550180954) said "The branch's last fix passed its tests but was refused for the reasons below
  ... never repeat the refused part: The verified merge did not take it: no files". "no files" was the judge's
  note of two commits before, when the pull request was empty (jam 45). Routeway's answer took the third fix
  back. One round later the same heading would have carried "the check candidate (translate-runtime) did not
  pass", which is the failure itself, not a refusal.
- **Cause**: `refusal_notes` quoted the judge's one comment whatever commit it was about and whatever it said
  would happen next. The judge edits that comment in place: after a proof handed over at once (jam 42) it is
  always older than the fix. The round's record then wrote the same reason in AUTOMAT's memory as
  "merge-refused" for a fix no rule had refused (`tools/automat-fix.py record`).
- **Done**: `tools/autofix-plan.py refusal_notes` takes the branch's last commit and quotes the judge's note only
  when the judge sent that very commit back to the AI fix (`tools/automerge.py recorded_step`, next step
  "fix"). A note of an older commit, or one that waits for checks, a refresh or the daily maintenance, is left
  out. The reviewers' rejects are quoted as before: each names its commit.
- **Guard**: `tests/test_full_auto.py::test_a_refused_fix_is_planned_again_with_the_reasons` (four notes that are
  no refusal of the fix).
- **Rule**: what is told to the AIs about a fix names that fix's commit, or is not told.

### 47. A failure of the machine's own, and the AIs were not told which machine (2026-12-19, #550)

- **Sign**: the translator's build reached the wheel's repair and stopped: "cannot repair ... to
  manylinux_2_39_x86_64 ... too-recent versioned symbols". The build script names "glibc 2.39 (Ubuntu 24.04,
  the builder)"; the workflows were moved to ubuntu-26.04 by AUTOMAT itself on 2026-12-07
  (`tools/ci-pins.py`, no AI), and nothing had built the runtime since. Of five answers none named the
  builder: one added an unrelated option, one went to an older platform, one linked the C++ library in.
- **Cause**: the failure's text gave the job's name, its failed step and its log, never where it ran. The
  runner's image is in the first lines of a job's log, which the failed step's log does not hold.
- **Done**: `tools/autofix-plan.py ran_on`: each failed job's section says "The machine it ran on: ..." with the
  job's `runs-on` labels as GitHub's jobs give them (plain names only), for every failure.
- **Guard**: `tests/test_automation.py::test_the_failure_of_arch_names_what_changed`.
- **Rule**: a failure is described with where it happened: the machine changes without the code changing.
- **Still open**: an update of the runner's image is proven by the checks that run on every commit, not by
  the builds that run only when their component changes (the translator's runtime). To look at with the
  owner; nothing is changed for it here.

### 48. The danger checks read no QML and no page of I.K.E.'s own (2026-12-19, the review of #573)

- **Sign**: not a jam yet: found while reviewing the experimental Qt Quick interface before it reaches `main`.
  `tools/fix-guard.py danger_problems` judged `.py`, `.sh`, `.js`, `.mjs`, `.rs`, workflows and the protection
  tables, and answered "nothing dangerous" for every other kind. `ike/` is the AIs' to repair, so a line an AI
  added to `ike/qml/*.qml` (an `XMLHttpRequest`, a new module, a new host), or to the script inside
  `ike/resources/*.html`, would have been judged by nothing.
- **Cause**: the kinds were listed where they were judged, for the files that existed when the checks were
  written; a new kind of code arrived by a person's pull request, which the checks do not read.
- **Done**: one table of the kinds of script and what a new line of each may not hold (`SCRIPTS`), judged by
  one function (`script_problems`): pages are read as the page scripts are, QML with QML's own ways to bring
  code or a module in or to hand an address to the system (`QML_RISKY`). A new file stays of the kinds of
  `tools/automat-rules.py NEW_CODE` only.
- **Guard**: `tests/test_automat_rules.py::test_a_scripts_own_names_are_no_host_but_a_new_address_in_a_string_is`.
- **Rule**: when a pull request brings a new kind of code into what the AIs may repair, the danger checks learn
  it in the same days, before the first AI fix can touch it.

### 49. The chosen answer took the last fix away: the code of a commit whose proof had failed (2026-12-20, #550)

- **Sign**: the fourth fix of #550 added an option to the wheel's repair and its proof failed the same way as the
  third's. In the next round (run 50558697257) five answers were "untested": three changed the platform the
  build names, one the compiler's flags, and Antigravity's took the fourth fix's option away again and nothing
  else. All changed one line; the order asked chose Antigravity's. The fifth commit ran the third commit's code,
  and its checks and proof ran for a result already known.
- **Cause**: jam 45's rule compared an answer with main only. An earlier commit of the branch is as known a
  state: the branch moved on from it because the same job failed there.
- **Done**: `back_to` answers "main" or "earlier": over every file the branch or the answer changes, what runs
  after the answer is compared with main's and with each earlier commit of the branch since main (first
  parents, the last 40). Back to main is "no-effect" whatever a test says, as before. Back to an earlier commit
  is "no-effect" when no test names the error (the failed job is then the only proof, and it failed there);
  with tests that name it, they judge the answer, since taking a worse fix away may be progress.
- **Guard**: `tests/test_automat_fix.py::test_an_answer_that_only_takes_the_branch_back_is_never_taken` (four
  more cases) and the judge's own test.
- **Rule**: every state a failure has already been proven in is known not to be the answer, not only main's.
- **Still open**: among "untested" answers of the same size the order asked decides, so the first provider's
  answer was taken in five rounds of five. Closed by jam 51.

### 50. A proof stopped because its source could not be read, and every AI was asked (2026-12-20, #550)

- **Sign**: the proof of the fifth fix of #550 (run 50560517149) failed in 43 seconds: "nothing applied:
  translate-runtime: source unreachable: HTTPError: HTTP Error 403: rate limit exceeded". GitHub had refused the
  runner's reading of the component's releases. The hand-over passed the run to the plan, which answered "fix",
  and a round was started (run 50561282342). It cost no request only because the branch was behind main and the
  round brought it up to date instead.
- **Cause**: on a fix branch the plan took any failed proof as the fix's failure. The daily check itself knows
  the difference (a source that does not answer is "tried again tomorrow"), but its words were read by no one
  once the candidate's job had failed.
- **Done**: `tools/autofix-plan.py source_not_read`, after the logs are read: when every failed job of the
  daily maintenance's candidate says in the tool's own words that the source could not be read
  (`tools/check-components.py NOTHING_APPLIED`, `UNREACHABLE`), no AI is asked and the failed jobs run once
  more: at once the first time, then when the last try ended half an hour ago, as the merge's hourly pass hands
  the run over again. A run that is a day old keeps its plan (the fix may be what stops the source from being
  read).
- **Guard**: `tests/test_maintenance.py::test_a_proof_whose_source_could_not_be_read_asks_no_ai` (the first
  time, a source still down, eight cases that stay the code's).
- **Rule**: what a tool of AUTOMAT's already knows not to be the code's is not handed to the AIs by the next
  tool: the words are shared, not guessed again.

### 51. Six rounds of six took the first provider's answer, and the one that named the cause was never tried (2026-12-20, #550)

- **Sign**: the sixth round of #550 (run 50564631864) had four "untested" answers to the wheel that the newer
  builder's toolchain made too recent for the platform the script names. Three changed one line: Antigravity's
  named an older platform, Routeway's an older one still, Kilo's said in its own comment that the builder is
  newer than the platform allows. No two agreed, all were the same size, and the order asked chose Antigravity's,
  as in each of the five rounds before; each of those proofs had failed.
- **Cause**: when nothing proves the answers and nothing tells them apart, `choose` fell to the order the
  providers are asked in, which is the same in every round. What AUTOMAT's memory knew (whose answers this
  failure had already been given to) was told to the AIs and not used by the choice.
- **Done**: the round's preparation reads in the memory how many earlier rounds of this failure took each
  provider's answer (`tools/automat-memory.py taken`, kept in `prepare.json` beside each verdict), and among
  "untested" answers `choose` prefers, after the agreement of other models and before the smaller change, the
  provider taken least (`taken_before`). A proven answer (solved, progress) is chosen as before: the tests decide.
- **Guard**: `tests/test_automat_fix.py::test_the_answer_is_chosen_by_what_was_proved_never_by_who_answered_first`
  (eight cases), `::test_a_rounds_answers_never_close_each_other_and_the_chosen_one_is_credited` (the count) and
  `::test_a_round_prepares_once_and_its_result_is_taken_only_where_made_the_same_way` (it reaches the choice).
- **Rule**: where nothing proves an answer better, the choice must not be the same every round: what was tried
  and failed counts against trying its author first again.

### 52. Every failed attempt ran the whole checks beside the one proof that decided (2026-12-20, #550)

- **Sign**: seven attempts on #550 in one evening. On each commit Tests, Security and Arch Linux were started at
  once (about 240 machine minutes: 105 of Tests, 130 of Arch Linux, 4 of Security) and passed; the only job that
  could prove the fix, the failed one done again, ran beside them (a run of 20 to 30 minutes, 18 machine minutes
  of the job itself). Each time it failed, and the other checks had decided nothing.
- **Cause**: the round started every check when it pushed, and the judge started the proof beside them
  (`ensure_runs` over everything the merge reads). For a fix no test can judge, the one check that could refuse
  it was not asked first.
- **Done**: `tools/automerge.py first_runs`: on a commit whose fix must make a failed job pass, when that job's
  workflow is not one of Tests, Security and Arch Linux themselves, only that workflow is started while its run
  has not ended or ended badly (`proof_result`); the others the merge reads start when it has ended otherwise
  (passed, skipped, or without the job: the merge's own rules judge that). The round of `automat-fix.yml` no
  longer starts the whole checks itself on a pull request whose branch carries such a proof line. The hourly
  pass starts a proof that never started (`proof_owed`, first `proof_unstarted`). What the merge requires on the commit is
  unchanged.
- **Guard**: `tests/test_full_auto.py::test_an_untested_fixs_proof_runs_first_and_by_itself` (twelve cases: never
  started, running, failed, cancelled, stopped before the job, passed, only the hand-over left, skipped, no such
  job, GitHub unread, a proof that is one of the checks, nothing to prove),
  `::test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour` (the proof that never started) and
  `tests/test_automation.py::test_a_fix_of_an_arch_failure_is_tested_on_arch` (the round's own step).
- **Still open**: a refresh from `main` (`refresh_branch`), a push with the owner's token (rules 10 and 11) and
  the daily check start the whole checks at once, as before. When the proof passes, the whole checks start
  after it and not beside it: the fix that merges waits one proof longer.
- **Rule**: the check that can refuse a change runs before the checks that cannot.

### 53. One slow model took its provider's ten minutes, and the others were never asked (2026-12-20, #550)

- **Sign**: in five rounds of #550 BeatAPI gave no answer at all. One of its models answered HTTP 503 ("The
  generation took too long and was stopped on our side") after 125 seconds, five times out of five; the reserve
  asked it again after 5, 15 and 45 seconds, each try took the same two minutes, and the provider's 600 seconds
  ended there: its other models were asked 3, 3, 3, 2 and 1 times.
- **Cause**: a 503 was read as a busy service whatever time it took to come, and a time-out was asked once more
  of the same model. A service that is busy answers at once; one that gives up after its own time limit will
  give up again on the same request.
- **Done**: a request that took `SLOW_STOP` seconds (60) or more to fail with a server error, a time-out or a
  broken connection is not asked again of the same model (`tools/autofix-reserve.py one_model`, `_after_stop`):
  the next model's turn comes at once. A quick 503 is asked again as before. Nothing else about BeatAPI was
  changed: more room for its answer did not help (12,000 tokens, still cut off), and its own switch for a
  model's reasoning is not documented.
- **Guard**: `tests/test_automat_deadlock.py::test_a_minute_429_is_waited_out_in_the_run_and_a_busy_service_is_asked_again`
  (the third case: a 503 after 125 seconds, the second model asked with no wait).
- **Rule**: a retry is for what may go differently the second time. What failed by taking too long is not that.

### 54. A provider spent for its day was asked again at every round (2026-12-20, #550)

- **Sign**: Cloudflare answered 429 "you have used up your daily free allocation" in four rounds running, one
  request each, though the first of them had marked it spent until its reset.
- **Cause**: every job of a round sends the data branch the marks it started with. The provider's own job wrote
  the mark's new time; a job merged after it carried the old one, and `merge` put the old time over the new.
  The mark then read as old enough to be checked again (`SPENT_RECHECK`) at the next round.
- **Done**: `tools/ai-quota.py merge` keeps the newest mark, its words and its time together: an older one
  never goes over it, in whatever order the jobs are merged.
- **Guard**: `tests/test_automat_stall_1125.py::test_the_time_of_a_mark_survives_the_data_branch` (two jobs of
  one round, merged in both orders; the newer mark is of money asked, which never expires).
- **Still open**: the limits a provider's answers teach (`observed`) are merged the same old way, last one wins.
- **Rule**: what several jobs write about the same thing is merged by what it means (the newest reading), never
  by who wrote last.

### 55. A provider's words showed the account's identifier in a public log (2026-12-20, #550)

- **Sign**: Groq's 429 names the account's organisation ("in organization `org_...`"), and the reserve printed
  the provider's words in the log of the job, which anyone can read.
- **Cause**: the provider's words were cleaned of the key, of addresses and of what could command the log, but
  nothing looked for an identifier of the account in them.
- **Done**: `for_log`, the one door to the log for what a model or a provider wrote, replaces what tells whose
  account it was with "(id)" (`no_ids`: an e-mail address, a UUID, 32 hexadecimal digits, `org-...`, `proj_...`
  and the like, any short word, "_" and a long run of letters and digits, and what follows the words
  organization, project and account when it has a digit). `error_words` does the same before it cuts the
  provider's words short, so a cut identifier never passes. The logs already written are the owner's to delete.
- **Guard**: `tests/test_automation.py::test_what_a_model_writes_cannot_command_the_workflow` (seven shapes of
  an identifier, one of them cut short; a model's name, a file's, a test's and a commit stay).
- **Rule**: a public log shows what the provider said about the request, never whose account it was.

### 56. An answer that only took the last fix away was taken, because main had moved (2026-12-20, #550)

- **Sign**: round 50570849204 took an answer of one line that put the build script back as it was before attempt
  6: the code whose proof had already failed. The check of jam 49 was there and said nothing.
- **Cause**: `back_to` counted as the branch's own every file that differs from main's last commit. The branch
  had taken main in, then main got one more merge (AUTOMAT's own tools): those tools counted too, and no earlier
  commit of the branch has them as they are now, so nothing could match. A branch whose last commit is a refresh
  is not refreshed again before the AIs are asked, so this is the ordinary state after a merge into main.
- **Done**: what the branch changes, and which commits are its earlier ones, are counted from the main it last
  took in (`_last_main`: the main its newest refresh merged, since the check job holds main's last commit alone
  and cannot tell where the two part; main's last commit when the branch was never refreshed, as before). An
  answer that takes away all the branch did is "main" also when main changed that file since. The review found
  that the earlier commits were still counted from main's last commit: in the job's short history the walk went
  on into main's own old merges, which the narrower comparison could now match, so a new fix that happened to
  write what main once had would have been refused; they are counted from the same commit now. Tried on the real
  round: the old tool takes the answer, the new one answers "earlier" with the branch's own commits alone.
- **Guard**: `tests/test_automat_fix.py::test_an_answer_that_only_takes_the_branch_back_is_never_taken` (seven
  more cases: main moved after the refresh, two refreshes, a fix after the refresh, main's own old code, main
  changing the same file; every case also in a checkout as short as the job's).
- **Still open**: a refresh more than thirty commits back is not in the job's history: main's last commit is
  used then, as before this entry.
- **Rule**: what a branch changed is measured from where it left main, never from where main is now.
### 57. A provider that never answered looked like any other on the weekly board (2026-12-20, #550)

- **Sign**: in five rounds of #550, 16 of 45 provider-rounds left no trace anywhere, and the weekly board showed
  requests only: a provider that never answered (BeatAPI: 0 of 5) looked like any other. Nothing told
  availability from patches, proofs, repairs or machine minutes: the five answers pushed were all "untested",
  each of their proofs failed, and the rounds' own jobs took about 200 machine minutes while the runs those
  five pushes started took about 1,200.
- **Cause**: a round is recorded in AUTOMAT's memory only where an answer reached the judge. Why a provider
  gave none (its quota, its day spent, an answer cut off, a time-out, a server error) was printed in the job's
  log and kept nowhere; the board read the quota's requests and nothing of the memory or of GitHub's runs.
- **Done**: `record_round` records with each round what every provider of it did (`tools/automat-fix.py`
  `round_part`, `tools/ai-quota.py` `ran --asked`: a patch, an answer with nothing usable, or the reserve's
  own reason with the commonest stop of its requests, `tools/autofix-reserve.py` `note_stop`; two closed lists).
  The board (`tools/automat-scoreboard.py`) shows per provider its availability, the patches that reached the
  judge, those it proved, the repairs merged and proven on `main`, and the machine minutes of its jobs and of
  the runs its pushed answers started, with the requests and tokens it already showed. Counts only: no score,
  no order of merit, and nothing that asks or chooses an AI reads it.
- **Guard**: `tests/test_automat_scoreboard.py::test_the_numbers_of_the_week` (the table, the names that may
  have a row, the minutes) and `::test_a_part_not_read_hides_nothing_else` (a read that fails is "—", never a
  zero or a smaller sum), `tests/test_automat_fix.py::test_a_round_records_every_ai_and_starts_the_next_at_once`
  (what is recorded and what never is), `tests/test_automat_deadlock.py`
  `::test_a_minute_429_is_waited_out_in_the_run_and_a_busy_service_is_asked_again` (the stops) and
  `::test_the_watchdog_names_work_that_asked_nobody_for_two_days` (the closed lists).
- **Still open**: a round cancelled before its last job and a provider left out of the round's matrix are not
  recorded, so the availability counts fewer rounds than were started. The rounds before this record are not
  counted at all. The minutes are read for the newest rounds and commits of the week only (the board says when
  there were more), and a run's earlier attempts are not counted.
- **Rule**: what a provider could not do is recorded where it happens, with what it did; a log is not a record.

### 58. A proof that could not read its source ended green with nothing proven (2026-12-20, #550)

- **Sign**: the proof of the eighth fix of #550 (run 50576740265) ended "success" in two minutes. Its plan could
  not read the translator's releases ("HTTP Error 403: rate limit exceeded": the daily check reads GitHub with
  no token, from an address it shares), so the candidate's job was never made. The merge took the run as ended:
  Tests, Security and Arch Linux started whole on a fix nothing had proven, and nothing would run the proof
  again.
- **Cause**: jam 50 covers the candidate's job failing on an unread source. When the source is unread already at
  the plan, the job is left out and the run ends well: for the merge, a run that ended well without the job
  meant "that work is no longer planned" (`gone`), the only reading there was.
- **Done**: `tools/automerge.py proof_runs` reads the daily check's own notice on the run (`source_unread`,
  `tools/check-components.py UNREACHABLE`): such a run is "unread". The judge starts nothing else for it
  (`first_runs`), and the run goes once more, at once the first time, then half an hour after its last try, for
  a day (`proof_again`, the hourly pass by `proof_owed`; one rule of times with the plan's, `source_again`).
  The verdict knows it too (`gather_evidence` "unread"): the job is not "gone", and while the proof is unread
  the fix waits (`UNREAD_PROOF`), with no note to a person and no AI round, also when the whole checks already
  ran on the commit. A run of main that could not read the source, and so lacks one of the workflow's jobs to
  prove, tells nothing of them (`_main_runs`, one reading for each workflow): `gone` does not answer from it. A
  run started again keeps the day it was made, so "hanging" is counted from its last start (`_run_lost`).
  Tried on the real run, read only: "unread", to run again, nothing else to start. An adversarial review found
  the verdict's part, main's run read per job and the hanging re-run; none let a fix merge with less proof.
- **Guard**: `tests/test_full_auto.py::test_an_untested_fixs_proof_runs_first_and_by_itself` (six more cases:
  the first time, a fresh try, a try half an hour old, a day old, a job planned away, a job that passed beside
  another component's unread source, 23 hours old; what the verdict reads, main's own run with one job or
  two), `tests/test_merge_and_mail.py::test_it_waits_while_checks_run` (the verdict waits),
  `tests/test_full_auto.py::test_a_checked_pull_request_with_no_verdict_is_judged_within_the_hour` (a re-run is
  not hanging), `tests/test_maintenance.py::test_a_proof_whose_source_could_not_be_read_asks_no_ai` (the plan,
  by the same rule of times).
- **Still open**: the daily check reads GitHub's releases with no token, so the refusal comes back at random; a
  token there is the owner's decision (that step is kept without credentials on purpose).
- **Rule**: a run that says it could not look proves nothing, whatever colour it ends.

### 59. One idea a cycle, where only a slow proof can judge (2026-12-20, #550)

- **Sign**: eight attempts at the translator's build on #550, each a cycle of a round and a proof (the failed
  job done again, 20 to 30 minutes), each proof failed. Every round had three or four different answers that
  nothing could test; one was taken and the others were thrown away. The round of the eighth attempt took an
  answer that changed nothing of the cause, while another of the same round worked out the platform from the
  machine itself and was never tried.
- **Cause**: where no test names the error every answer is "untested", so the choice among them is blind (jam
  51 only gives each provider its turn), and the one judge, the proof, saw one answer a cycle.
- **Done** (the owner's yes, 2026-12-20): the round tries a second answer at the same time
  (`tools/automat-trial.py`). `tools/automat-fix.py second` names the next untested answer that does something
  else; after the fix's own push the job decide makes it one commit on the fix's parent, under AUTOMAT's rules
  (never a workflow, never an adapted test), pushes it to `automation/trial/<the fix's branch>` with the job's
  own token and starts there the fix's own proof workflow. A trial has no pull request and is never merged.
  When the fix's own proof has failed on the branch's commit, the next round's prep reads the trial's (`read`),
  waiting up to 45 minutes while it still runs (the two began together and fail at the same place: a trial
  that outlived the fix got further): passed, the round asks nobody and the trial's change is its one answer,
  carried in the AI's place, then judged, committed, proven on its own commit, reviewed and merged by the same
  rules as any answer; failed, the "candidate" record AUTOMAT's memory keeps of that answer ends "tests-failed"
  (`tools/automat-memory.py trial_failed`, by the fingerprint of the answer as its AI wrote it, kept in the
  trial's commit), and the AIs are asked as before. It is read only while it still answers the round: the fix's
  proof failed (not another job of the workflow), the failure's first round, the branch at the fix it was tried
  beside or only brought up to date with main since. Not made beside a reserved part's repair, the weekly
  proof's branch, a builder's branch, a workflow's repair, a fix that made or removed a file, or when the proof
  is one of Tests, Security and Arch Linux. The weekly sweep deletes a week-old trial, known by the tool's own
  line in its commit, never by the name alone (`tools/branch-sweep.py`).
- **Guard**: `tests/test_automat_trial.py` (the commit and where none is made; nine endings of the proof; where
  a trial still answers the round; the memory and the workflow's wiring),
  `tests/test_automat_fix.py::test_the_answer_is_chosen_by_what_was_proved_never_by_who_answered_first`
  (`second`), `tests/test_branch_sweep.py` (a trial a week old goes).
- **Still open**: the trial's proven answer is proven once more on its own commit before it merges (the merge
  rule asks for that very commit), so a passed trial saves the asking and a blind cycle, not that proof. A
  trial's failed proof is final, also when the machine failed it. The failed answer is among what the AIs are
  shown only for the same error's signature. Not yet seen on GitHub's machines: whether a trial's push is
  accepted when the branch's history holds a workflow's change, and the weekly board leaves the trials'
  minutes out.
- **Rule**: where only a slow proof can judge, a cycle tries two ideas, and what failed is remembered.

### 60. An hour of proving again what main already said (2026-12-20, #550)

- **Sign**: #580 merged at 06:21 UTC. The eighth attempt's proof failed at 07:30; the round that followed found
  the branch behind `main`, brought it up to date at 07:57 and ended. The whole tests and the proof had to run
  again on the refreshed commit before any AI was asked, although main's own run of the same job, on the very
  commit merged in, had failed at 07:28 at the same step.
- **Cause**: after a refresh a round always ended and waited for the branch's tests to bring the failure back
  (right for a failing test: the refresh may have repaired it, and the tests answer in minutes). A slow proof
  comes back only after the whole tests and the judge, and where main at the commit merged in fails that very
  job at that very step, the refresh brought the failure along.
- **Done**: `tools/automat-fix.py left_by_main` (command `left`): the failure's jobs are a slow proof's (never
  Tests, Security or Arch Linux, never the whole run), each with its failed step named, and each failed itself
  at that step in main's newest completed run, which is of the commit just merged in
  (`tools/automerge.py still_in_main`, on the judge's own reading of main's runs). Then the job decide, after
  the refresh, starts the same round again at once on the refreshed commit, and the AIs are asked there. Any
  doubt waits as before: GitHub not read, a run of an older main (a merge since may have repaired it), a job
  main has passed, no longer makes or failed at another step. A trial beside the fix is read in that round
  when it is the failure's first and nothing but the refresh came since: the fix's proof failed on the fix
  itself and has not ended on the refreshed commit (`tools/automat-trial.py read`; where it passed there,
  another job failed and the trial is not read).
- **Taken out** (2026-12-22, the review of the pull requests made after #550): it never acted. Main's daily
  maintenance ran three times in the two days after it merged, once well and twice ending after the refresh
  that had merged its commit, so no refresh ever merged a commit whose own run had already failed. As wired it
  could hardly act: since entry 61 the judge brings a branch up to date minutes after `main` moves, a round
  seldom finds it behind, and then main's commit is minutes old while its daily run takes sixteen to twenty
  minutes, once or twice a day. And entry 64, 48 minutes later, took most of what it saved: after a refresh
  the proof alone runs, about twenty minutes, not the whole tests. `left_by_main` and the command `left`,
  `tools/automerge.py` `still_in_main`, the workflow's lines after the refresh, the trial reader's look at the
  fix's proof on the fix itself and the test are gone: a round that brings its branch up to date ends there,
  as before.
- **Guard**: `tests/test_automat_fix.py::test_a_branch_behind_main_is_brought_up_to_date_before_any_ai_is_asked`
  (the refresh ends the round, with no wait and no round started), `tests/test_automat_trial.py` (the fix's own
  proof is read on the commit the round works on).
- **Rule**: a wait is kept only where its answer is not known yet.

### 61. A fix of AUTOMAT reached its work an hour after its merge (2026-12-20, #550)

- **Sign**: #580 (the proof that could not read its source runs once more, jam 58) merged at 06:21 UTC. The
  candidate it was written for, #550, was judged at 07:10, by the hourly pass that AUTOMAT's clock started in
  place of the scheduled one GitHub had dropped; the day before the same wait was 47 minutes.
- **Cause**: after its own merge the verified merge judges every other open pull request of the automation
  again (`redispatch_others`). A merge by a person or a session did nothing of the kind: the judge started for a
  candidate only when one of its checks ended, or at the hourly pass.
- **Done**: `automerge.yml` starts on a push to `main` too, and that run judges every open pull request of the
  automation again (`tools/automerge.py --others`, the same `redispatch_others`). The verified merge's own
  push starts nothing (GitHub starts no workflow for a push made with a job's token), so nothing is judged
  twice; a merge made with the owner's token (the workflows' pins, a workflow's repair) is: the second judge
  of a commit waits in that commit's queue and judges it again. The runs with no commit queue by what started
  them, so a push never replaces the hourly pass that waits, nor the pass the push's judging.
- **Still open**: every merge into `main` by a person or a session now judges every open candidate again, as
  the verified merge's own always did: a candidate whose verdict's next step is the fix is handed to the
  automatic fix once more, and one in conflict with `main` is refreshed under a round that may be running
  (its answer is then dropped as "moved").
- **Guard**: `tests/test_merge_and_mail.py::test_after_a_merge_the_others_are_judged_again`.
- **Rule**: what a merge unblocks is asked when the merge lands, by whoever merged.

### 62. The first real trial was never made: a tool it loads was not copied (2026-12-20, #550)

- **Sign**: round 1 of attempt 9 (run 50604311792) took Z.AI's answer among seven untested ones and chose
  Routeway's as the second. The step "A second answer tried beside the fix" ended on a traceback,
  `FileNotFoundError: .../trusted/automat-memory.py`, and said "no second answer is tried:" with no reason. The
  fix itself was pushed and proven as always.
- **Cause**: the job decide runs main's tools from a copy made before the branch's commit is checked out, and
  the list of what is copied did not have `tools/automat-memory.py`, which the trial's tool loads for the
  answer's fingerprint (added by the review of jam 59, after the list was written). Every test ran the tool
  from the repository's own `tools/`, where nothing is missing.
- **Done**: `automat-memory.py` is copied too. Since 2026-12-22 nothing is copied (entry 99).
- **Guard**: `tests/test_automat_trial.py::test_the_trial_is_made_in_the_branchs_work_tree_by_mains_own_tools`:
  the step's own commands (`make`, `branch`, `proofs`) run from main's checkout on a work tree beside it, as
  the workflow runs them, and leave that checkout as it was.
- **Rule**: what runs from a copy on GitHub is tested from the same copy.

### 63. An answer refused because I.K.E.'s window was late once (2026-12-20, #550)

- **Sign**: the same round (run 50604311792, GitHub's machines crowded): OpenCode's answer, which changed only
  `tools/build-translate-runtime.sh`, was refused, "I.K.E. does not start with it:
  tests/test_startup.py::test_starts_with_new_tab AssertionError: assert False". The seven other answers that
  changed the same script started on the same code.
- **Cause**: the judge ran the failing tests once more before a verdict (2026-12-02) but the start only once,
  and that test waits a fixed time for the window.
- **Done**: `tools/automat-fix.py run_again`: the failing tests and the start alike are run once more when they
  fail, never a third time. An answer that really stops I.K.E. fails both runs, and the whole tests on the
  branch run the same test again.
- **Guard**: `tests/test_automat_fix.py::test_a_failure_is_run_once_more_before_an_answer_is_judged_on_it`.
- **Rule**: no verdict on one run that may be the machine's.

### 64. After a refresh the whole tests ran before the one proof that decides (2026-12-20, #550)

- **Sign**: attempt 9's proof failed at 09:32 UTC; the round found the branch behind `main` (two candidates had
  merged by themselves), brought it up to date at 09:34 and ended. On the refreshed commit Tests, Security and
  Arch Linux started; the proof did not. The same at 07:57: the proof started at 08:05 only because another
  merge happened to judge the branch again, and it ended at 08:50. Jam 60 did not apply either time: main had
  moved since its daily run.
- **Cause**: on any commit the judge starts an untested fix's proof first and by itself (jam 52), but a refresh
  always started Tests, Security and Arch Linux and nothing else. The proof waited for the judge's next visit,
  after those checks: about 240 machine minutes and an hour that decided nothing, each time `main` moved under
  a fix that had failed.
- **Done**: `tools/automerge.py refreshed_runs`: where the branch's untested fix has not passed its proof on the
  commit refreshed (failed, not over, never run), the refresh starts what the judge starts first on any commit,
  that proof alone (`first_runs`); the others start once it has ended and not badly, as always. Where it passed
  there, everything starts together; a branch with no proof to give, or GitHub not read, as before. With the
  owner's token the pull request's own checks start by themselves and the proof is started beside them.
- **Guard**: `tests/test_merge_and_mail.py::test_the_refresh_is_pushed_to_its_branch_only_and_starts_what_decides`
  (nine cases on a real repository).
- **Rule**: what decides runs first, on a refreshed commit as on any other.

### 65. A whole round asked no AI: the fix waited behind work nothing would retry (2026-12-20, #550)

- **Sign**: the round of 10:10 UTC on the translator's fix ran all its jobs (the base, nine askers, nine
  checkers, 26 minutes) and every provider said `not asked: automation/autofix-main: many attempts without a
  fix, it asks after the other updates (automation/update/security-yanked-serde-core-1.0.229)`. That branch's
  last round had been stopped by hand the day before, its update was long in `main`, and it never had a pull
  request.
- **Cause**: past twenty failed rounds a fix asks only while no other security fix or update is pending (the
  owner, 2026-12-07). A row of failures in AUTOMAT's memory counts as pending for two days unless its branch's
  newest pull request was closed after it: a branch that never had a pull request could not be closed by
  anything. A stopped round leaves no next round waiting, so nothing would ever retry it, and for up to two
  days the long-retried fix asked nobody.
- **Done**: `tools/ai-quota.py rounds_ended`, used by `closed_branches` only for a branch with no pull request
  at all: its work is over once its newest fix round is over and was stopped by a person or left no next round
  waiting (the hourly resume's own test, so what the resume would start again still counts). While a round
  runs, when no round is found, or when GitHub cannot be read, the row stays pending. `automerge.yml` marks the
  row closed as for a closed pull request; a new failure clears the mark.
- **Guard**: `tests/test_automat_priority.py::test_a_branch_with_no_pull_request_whose_rounds_ended_holds_nothing_back`
  (eleven cases).
- **Rule**: only work that something will retry holds other work back.
- **Still open**: between a round that pushed a fix and the result of that fix's checks, a branch with no pull
  request counts as over (a new failure starts a round and it counts again within minutes). A round in which no
  provider may ask still runs all its jobs.

### 66. One server error of GitHub ended the judge (2026-12-20, #582)

- **Sign**: at 11:19 and 11:22 UTC the judge of the candidate's green commit ended on `gh api
  .../pulls?state=open: HTTP 503`, a red "merge" check twice. Every check of the candidate had passed; it
  waited for the hourly pass.
- **Cause**: `tools/automerge.py` read GitHub once: any error of a read, GitHub's own passing server error
  too, ended the run.
- **Done**: `api`, the judge's read, tries again twice (after 5 and 20 seconds) when GitHub answers HTTP 500,
  502, 503 or 504. Any other error, and a third server error, is raised as before. Writes (a merge, a note, a
  dispatch) are never repeated by it.
- **Guard**: `tests/test_merge_and_mail.py::test_a_server_error_of_github_is_read_again_before_the_judge_gives_up`
  (seven cases).
- **Rule**: a passing error of GitHub's servers is read again before anything is decided on it.

### 67. Every failed fix stayed on the branch, and the next was built on it (2026-12-20, #550)

- **Sign**: after thirteen attempts the translator's build script differed from `main` by the leftovers of
  fixes whose proof had failed: another platform, an option given twice, the processor's dispatch turned off,
  and a line that no longer ran (attempt 10), which had become the error itself. In the next round two answers
  that removed that line were refused ("it only takes the branch back to an earlier commit of its own, where
  the same job had failed"), and the two answers tried changed something else.
- **Cause**: an untested fix is pushed for its proof and nothing took it out when the proof failed. The AIs were
  shown the code with it and told to start from it; an answer had to undo it and repair the first error at
  once, and whatever passed one day would have carried the leftovers into `main`.
- **Done**: `tools/automat-repair.py back`, AUTOMAT's own repair with no AI, before anyone is asked. A fix comes
  out when its own proof failed: the job that had to pass on the fix's own commit failed there by itself,
  read from GitHub's runs as a trial's proof is (`tools/automat-trial.py result`). The fixes under it whose
  own proof failed too come out with it (git's own three-way merge, so what `main` brought meanwhile stays; one
  that does not come out cleanly stays, and the step's log says so). The first fix whose proof did not fail
  ends them: it passed (the same job failing later, because `main` broke it or a download failed, is not its
  failure), or nothing says it failed, or its tests judged it; so does a fix of what GitHub runs (`.github/`,
  a reserved part's proposal under `.automat/`): that is never moved by a commit no reviewer read, which the
  job's own token could not even push. The step comes after the trial is read (a second answer that passed takes the
  fix's place by itself) and never on a refresh. The commit names each (`Taken back: <commit>`) and holds
  nothing else; the judge accepts it only when it is exactly AI fixes of that pull request undone, computed
  again from git (`tools/automerge.py taken_problem`, `without_fixes`, `repair_problem`), and then reads the
  pull request without that commit and without the fixes it took back (`without_taken`): no rule that asks who
  changed a file counts them, and the reviewer of what is left is never its author (`tools/ai-review.py
  authors`: a fix taken back no longer gives its author's name to another AI's change). Who reads the commits
  as GitHub gives them leaves a fix taken back out too (`not_taken_back`: the review's request, the signing
  notice, what happens next). A take-back git could not compute again is read again, never sent to the AIs. The
  fix's record in AUTOMAT's memory ends as failed in that round (`tools/automat-fix.py record`), and the AIs
  are no longer shown the fix as kept or told to start from it (`tools/automerge.py taken_in`, read by
  `tools/autofix-plan.py earlier_fixes` and `tools/autofix-context.py kept_fixes`); the same fix given again is
  still a step back to an earlier commit, a part of it alone is not (`tools/automat-fix.py back_to` counts every
  file the branch's own commits changed, also one that is `main`'s again). The daily maintenance, which makes a
  candidate again with the fixes of its branch, carries over only the ones still there (`tools/automat-repair.py
  kept`: carried over with them, a fix taken back was on the branch again every day). The proof then runs on
  the code as it was and its failure goes to the AIs, who still read in AUTOMAT's memory what was tried.
- **Guard**: `tests/test_automat_repair.py::test_a_fix_whose_own_proof_failed_is_taken_back_before_any_ai_is_asked`
  (twelve cases), `::test_only_the_branchs_own_failed_fixes_come_out` (what is walked and trusted, a fix that
  no longer comes out), `::test_a_commit_that_only_says_it_takes_fixes_back_is_refused` (what the judge computes
  again), `::test_after_a_take_back_the_next_fix_is_judged_as_any` (the next fix, a fix that is `main`'s, who
  reviews what is left), `::test_a_fix_taken_back_is_no_ai_change_for_the_review_or_the_notice`,
  `::test_the_scenario_of_the_yanked_crate_is_merged_with_no_ai_request` (the wiring) and
  `::test_a_test_taken_back_ends_the_record_of_the_fix_that_changed_it` (the memory);
  `tests/test_automation.py::test_the_fixes_earlier_rounds_left_on_the_branch_are_shown_with_the_code` (what
  the AIs are shown); four cases of `tests/test_automat_fix.py::test_an_answer_that_only_takes_the_branch_back_is_never_taken`.
- **Rule**: a fix that failed its own proof does not stay: the next one starts from the code as it was. What
  takes it out proves from GitHub's own run that it failed, and the judge computes the commit again.
- **Still open**: every failed attempt now costs two rounds and two runs of the proof: the proof runs once
  more on the code as it was before the AIs are asked (the failure text of the round belongs to the code with
  the fix); where that tree is one whose failure is already known, the round could go on at once. Where the
  proof is the whole of "Tests", its failure on a take-back's commit is run again in full once before it goes
  to the AIs (`tools/autofix-plan.py` knows only an AI fix's own commit as an attempt). A fix that solved half
  of the error is taken out whole: the next answer has to bring that half again. A fix that came with a line of
  the changelog no longer comes out once a refresh wrote the changelog too (git's merge sees one place changed
  twice): it stays, the step's log says so, and the AIs are asked on the branch as it is, as before this entry.
  A second answer still being tried when the wait for it ends is not read again after the take-back. When every
  fix of the automatic fix's own branch came out, its pull request has no file until the next fix. When the
  take-back cannot be committed or pushed, the round has asked nobody and the next one finds the same (the
  quota's watchdog counts such rounds as ones that asked no provider, which the owner's notices show after
  days). A fix the daily maintenance carried over to a candidate made again is a new commit with no run of its
  own: nothing says its proof failed, so it stays, and so do the fixes under it. The judge's own run still
  starts a fix's proof on the take-back's commit: its failure there is what sends the next round to the AIs,
  and a fix kept on the branch waits for that job too. The review's request and the judge read the first
  hundred commits of a pull request, and every failed attempt now leaves two.

### 68. A fix built the translator for the builder's own processor, and no rule refused it (2026-12-20, #550)

- **Sign**: attempt 21 of #550, the first from the code as it was (jam 67), changed
  `-DCMAKE_CXX_FLAGS="-msse4.1"` to `"-march=native"` in the translator's build script. The quick check took it
  and it was pushed; had its proof passed on GitHub's machine, only the reviewing AI stood between it and a
  runtime that stops with "illegal instruction" on every computer whose processor is not the runner's.
- **Cause**: a build script may change "how it builds" (rule 7), and the danger checks refused only what it
  downloads or trusts. The package has its own rule (PKGBUILD builds for every x86_64 processor, never for the
  machine it is built on), the build scripts had none, and a proof that runs where the build was made cannot
  see it.
- **Done**: `tools/fix-guard.py shell_problems` refuses a command a change leaves in a build script, or in a
  workflow's step, that builds for the builder's own processor (`OWN_CPU`: `-march=native`, `-mtune=native`,
  `-mcpu=native`, `target-cpu=native`, `-xHost`), at the quick check and at the merge alike; taking such a flag
  away is never refused. The rules the AIs read say it in one clause (`tools/autofix-reserve.py simple_rules`).
- **Guard**: `tests/test_automat_rules.py`,
  `test_a_change_is_refused_for_what_is_dangerous_not_for_changing_a_line` (the build script's cases) and the
  rules' text in `test_automats_own_tools_only_where_automat_found_the_error_and_never_what_judges`.
- **Rule**: what a build makes is proven on the machine that made it; what must hold on every other machine is
  a rule of the change, never left to the proof.
- **Still open**: a flag that names one instruction set for the whole build (`-mavx512f`, `-march=x86-64-v4`)
  is not refused: which processors I.K.E. is built for is the owner's decision, not a danger check's.

### 69. A fix that got past the first error was thrown away with the ones that did nothing (2026-12-20, #550)

- **Sign**: the translator's build has two errors in a row: the link fails, and once the link is repaired the
  packaging fails (`auditwheel`). In the round of attempt 22 the fix changed nothing of the link and the second
  answer, tried beside it, repaired the link and stopped at the packaging. Both proofs had failed, so both were
  thrown away, and the next round began at the link again. Attempt 3 had repaired the link a day before; the
  memory held it as a failure of "this error", and the same patch written again was refused as already failed.
  No round could ever reach the second error.
- **Cause**: two things. The error's signature (`tools/automat-memory.py signature`) read only the lines it knew
  as errors: of a build's log, the wrapper's two last ones, the same whatever the build stopped at, so the link
  and the packaging were one error to AUTOMAT. And since jam 67 a fix whose own proof failed comes out, whatever
  it failed at: "failed" was the only thing read of a proof.
- **Done**: the signature reads a tool's own error line too (`collect2: error: ...`, `a.cc:12:5: fatal error:
  ...`, `x.sh: line 3: syntax error: ...`, `CMake Error ...`), and `marks` gives each error line of a failure its
  fingerprint, the first one first; a line that only says a command failed (`... returned non-zero exit status
  1`, `Process completed with exit code 1`) or that GitHub cut the job short (its time limit, a machine taken
  away) is the same whatever the error under it was and marks none, nor does a warning. The
  round writes the errors of the failure a fix answers in the fix's
  commit (`Errors answered: <mark>,...`, eight at most, from the plan's own text, never by an AI). When that
  fix's proof fails, `tools/automat-repair.py failed_fixes` reads the failed job's log (`tools/automat-trial.py
  shown`): the fix comes out when the log still shows an error it answered, or one a fix under it answered, and
  then every fix down to that one comes out with it; a fix whose log shows errors, none of them those, got past,
  stays, and the AIs are asked for the next error with it in place. Its record in AUTOMAT's memory ends
  "partial", no failure of the error it answered: the same patch is not one that "already failed" there. A second answer whose failed proof shows errors, none of them one the
  branch's fixes answered, is taken as one that passed (`further`), unless the fix's log says the same of the
  fix; the fix made of it carries the error the trial answered, the round's before, never the failure of the
  fix it replaces. Where nothing says what a fix answered, a log cannot be read or a log names no error (it only
  says a command failed), everything is as before.
- **Guard**: `tests/test_automat_repair.py`, `test_a_fix_whose_proof_failed_further_on_stays` (fifteen cases)
  and the record's test (a fix that stays ends "partial"); `tests/test_automat_trial.py`,
  `test_a_trial_that_failed_further_on_than_the_fix_is_this_rounds_answer` (fourteen); `tests/test_full_auto.py`,
  `test_the_error_signature_is_stable_across_runs` (a build's errors, the lines that mark none, the plan's
  notes, the commit line). Tried on the real logs of #550: of 2026-12-20, attempts 21 and 22 and the first
  trial still show the link, the second and third trials show the packaging alone, and attempt 23 (a wrong
  option: the builder printed its usage and stopped before the link) names no error, so it comes out as before
  and its trial, which got past the link, is the next round's answer; of the thirteen failed attempts 8 to 20,
  twelve come out as before and one stays (attempt 18; since jam 70 it comes out too).
- **Rule**: a proof that fails says more than "failed": where it stopped. An answer is judged by whether the
  errors it was asked for are still there, never by whether everything after them works too. "Got past" needs
  an error the log names: a line that only says a command failed proves nothing.
- **Still open**: a log cannot say whether a new error is further on or sooner. An answer that breaks the build
  with an error line of its own "gets past" and stays (a command refused as it was called no longer does, jam
  70: attempt 18 of #550 called a subcommand the packager does not have); the next rounds are asked for that
  error with it in place, and it comes out only when a later fix shows the answered error again, with that fix; its
  record in the memory stays "partial" then, so the same patch may be written and taken again. An
  error line whose text changes at each run (a temporary directory's name at its end) is never seen again and
  reads as gone. Forms no pattern knows (`cp: cannot stat`, `command not found`) name no error: such a failure
  is handled as before this entry. Of a failed job the log's last lines are read (what the plan keeps): an
  error above them is not seen, by either side. The signatures of build errors changed with this entry: what
  the memory held under the old ones is shown as other errors' attempts. Closes "a fix that solved half of the
  error is taken out whole" of jam 67.

### 70. The memory said that a fix had failed, never where its proof stopped (2026-12-21, #550)

- **Sign**: attempt 23 passed a linker's flag to the builder (`cmake --build ... -- -LINKER:--allow-multiple-
  definition`); the builder refused its command line (`ninja: invalid option -- 'L'`), printed its usage and
  the build stopped before the link. Two rounds later attempt 25, by another AI, did the same with `-Wl,...`
  (`invalid option -- 'W'`). Each cost a round and two proofs.
- **Cause**: a fix whose own proof failed is taken back (jam 67), and its proof then runs on the code without
  it: the next round's AIs are shown that failure, the link's, never the failure of the fix itself. All the
  memory kept of the fix was "its tests failed after it (error <signature>)". The AIs read that an approach
  had failed and not why, so the same idea came back in other words, and the fingerprint of a patch only stops
  the same patch. The same for a second answer tried beside the fix: "its proof failed".
- **Done**: `tools/automat-memory.py stopped_at` reads where a failure stops in its log's own words, its first
  error line that is no relayed failure and may be passed on, as one short line of data (`clean`: nothing that
  reads as an instruction is passed on, and a line is judged as it will be read, its characters in their plain
  form, the hidden ones out, markup and runs of spaces as one space; only the logs are read, `_logged`: what
  the plan shows after them of earlier fixes, their code and their authors' words, is no line of a log, for
  `marks` too). The
  record of a fix closed by a later failure ends "the failure after it stopped at: <that line> (error
  <signature>)" (`note`: whichever job or test that failure is), and a failed trial's "its proof stopped at:
  <that line>, tried beside ..." (`tools/automat-trial.py read` keeps it in trial.json, `remember` writes it):
  the line the next AIs read of that attempt. A command refused as it was called (the program's name and its
  subcommand where it says them, then getopt's, argparse's, clap's or click's words, or a compiler's for a
  flag: `MISCALLED`) is now an error line as any: told
  there, in the signature, with a mark of its own, so a fix may answer it. But that command did no work: a
  failed proof whose logs show one is never a step past an earlier error, whatever else they show. The rule
  is one function, `tools/automat-memory.py past`, read by both sides of jam 69 (`tools/automat-repair.py
  failed_fixes`, `tools/automat-trial.py further`).
- **Guard**: `tests/test_full_auto.py`, `test_the_error_signature_is_stable_across_runs` (sixteen refused
  command lines: one mark each, told as where the failure stops, never a step past, alone or beside another
  error; ten logs of commands that ran, a compiler's error about an argument, a program's own exception, a
  warning about an option and the packager's usage above its own error among them, are none of those; a
  relayed failure tells nothing; an instruction-like line is not passed on, with more spaces, markup, a
  hidden character or a wide letter in it either, and the next error line is told then; neither of the
  plan's sections after the logs is read);
  `tests/test_automat_repair.py`, the record of a fix taken back and four cases of the walk (a refused
  command alone, beside a new error, answered and shown again, answered and gone);
  `tests/test_automat_trial.py`, the trial's record, trial.json and a trial whose log shows a refused command
  beside a new error. On the real logs: attempts 23 and 25 read "/usr/local/bin/ninja: invalid
  option -- ...", and of the thirteen failed attempts 8 to 20 none stays for a wrong reason any more (attempt
  18, a subcommand the packager does not have, now comes out).
- **Rule**: what AUTOMAT remembers of a failed attempt is where it stopped, in the log's words: "failed" alone
  teaches nothing, and an AI that is not told why repeats it.
- **Still open**: the line an AI reads of an attempt is short (`LINE_WORDS`), so a long error line is cut. A
  failure whose log names no error line (`cp: cannot stat`, `command not found`) is still told as "its tests
  failed after it". The records written before this entry keep their old words. A log whose lines are newly
  read as errors (a refused command's) has another signature than before this entry: what the memory held
  under the old one is shown as another error's attempts, as after jam 69. A refused command in words no
  pattern knows (`bash: --x: invalid option`, `docker: unknown flag`, pip's `no such option` without "error")
  is no error line, or an error as any: beside a new error line the fix stays, as before this entry. `clean`
  does not know a letter of another alphabet that looks like a Latin one; what it passes on is one short line
  shown as data. A log that itself prints one of the plan's two headings at the start of a line is read down
  to there. A fix that answered an error named
  only in the plan's sections after the logs (no longer read) says nothing of it and comes out as any failed
  fix. A refused command the code under the fixes already showed keeps a fix that got past another error from
  staying: it comes out, as before jam 69 (closed by entry 101 where a fix of the branch wrote what the command
  refuses; a refusal that names nobody's word still takes the newest fix out).

### 71. A stranger's comment could reach the AIs as the agent's own words (2026-12-21, found by a review)

- **Sign**: none on GitHub: found while this register's entry 70 was reviewed. The failure description of a
  second attempt ended "What the agent wrote about it:" with up to 2000 characters taken from the pull
  request's comments.
- **Cause**: `tools/autofix-plan.py previous_fix` took the newest comment that held the heading of the old
  chain's report, whoever had written it, and showed its text to every AI asked. The old chain wrote that
  heading; since the simple chain (2026-12-02) nothing of AUTOMAT does, so the only comment that could hold it
  was one written by somebody else. The repository is public and anyone may comment on a pull request. The
  other readers of comments already took the report job's alone (`refusal_notes`, `open_reports`,
  `tools/ai-review.py rejections`).
- **Done**: `previous_fix` reads git alone: the earlier fixes' own changes, never a comment. The two options of
  `tools/security-fix.py report` that wrote that heading (`--summary`, `--guard`), passed by no workflow, are
  gone with it.
- **Guard**: `tests/test_automation.py`, `test_a_retry_on_a_candidate_counts_its_earlier_fix`: the pull request
  has a stranger's comment with that heading, and nothing of it is in the failure description (it fails on the
  old code).
- **Rule**: what a person can write on GitHub is shown to the AIs only when AUTOMAT's own job wrote it (its
  author is read, never a heading or a mark alone). A reader left behind by a part that was removed is removed
  with it.
- **Still open**: an AI's fix is still judged by the rules, the danger checks, the tests and a reviewer of
  another provider whatever it was shown: this entry closes one way in, it does not replace them.

### 72. A fork's pull request with one of AUTOMAT's branch names counted as AUTOMAT's own (2026-12-21, found by a review)

- **Sign**: none on GitHub: found by the review of entry 71, which looked for every other way a stranger's
  words or pull requests reach AUTOMAT.
- **Cause**: two readers of the open pull requests went by the branch's name alone. `tools/autofix-plan.py`
  took any open pull request from a branch `automation/update/arch-testing-...` as the fix that "already
  waits" and planned no fix of Arch's testing packages while it stayed open. `tools/ai-quota.py
  pending_from_prs` counted any `automation/...` branch as the automation's pending real work. Anyone may open
  a pull request from a fork whose branch has any name. The other readers already asked whose branch it is
  (the verified merge, the reviewers, the security fixes' list).
- **Done**: one reader in the plan, `own_prs(repo, prefix)`, for the security fixes and for Arch's testing
  fixes: this repository's own branches alone. `pending_from_prs` asks the same of each pull request.
- **Guard**: `tests/test_full_chain.py`, `test_arch_testing_runs_weekly_and_its_fix_needs_stable_and_testing`
  (a fork's pull request with the fix's name holds nothing back, for either prefix; the repository's own
  does); `tests/test_automat_priority.py`, `test_the_pending_real_work_is_also_read_from_the_open_pull_requests`
  (a fork's `automation/update/...` is neither open nor pending).
- **Rule**: a branch's name says nothing of who owns it: a pull request is AUTOMAT's only when its branch is
  in this repository.
- **Still open**: the scoreboard and the health report (`tools/automat-scoreboard.py`,
  `tools/automation-health.py`) still count pull requests by branch name: they are reports, nothing is decided
  from them.

### 73. A change that had failed was taken again because its comment had other words (2026-12-21, #550)

- **Sign**: attempt 27 of #550 (`PLATFORM=manylinux_2_41_x86_64`) failed its proof and was taken back. The
  next round took the very same change as attempt 28: two providers had written it, with other words in the
  comment at the end of the line. Its proof could only fail the same way, twenty-five minutes and a round of
  nine AIs for nothing, while another answer of that round named another value.
- **Cause**: the memory knows a failed patch by its fingerprint (`tools/automat-memory.py patch_hash`), and
  the fingerprint reads the changed lines whole, comments included: the same change under another comment
  was a new patch. `tools/automat-fix.py effect`, which counts the answers that agree, read a comment its own
  way (any line that begins with `#` or `//`, in any kind of file: a Rust attribute, a C `#include`).
- **Done**: one reading of a changed line's comment, `tools/automat-memory.py code(line, path)`, by the
  file's kind (the list `tools/automat-fix.py _what_runs` already had, now kept there once), and the line
  whole in any doubt: another kind of file, a comment a tool reads, a backslash at the line's end or before
  the comment (a commented line inside a continued command is no deleted line). Each record keeps, beside
  the fingerprint of its patch as written (`ph`, unchanged), what the patch did without its comments (`did`).
  A patch whose own tests or proof failed is known by both; an answer a rule or a reviewer refused only as
  it was written, since what they refused may be its comment. "Twice in one attempt" goes by the patch as
  written, as before. A record published before this change gets its `did` as it fails. In the same change,
  from the review of AUTOMAT's complexity: a failure with a failed job that is not read
  (`tools/automat-rules.py failed_jobs`, a job name `_JOB` does not know) asks the whole run to pass on an
  untested fix; that job's proof was not asked at all (no job has such a name today).
- **Guard**: `tests/test_automat_part2.py`, `test_the_same_patch_twice_is_recognised` (the same change under
  other comments did the same; a `#` that starts no comment, a comment a tool reads, a backslash, another
  kind of file and a removed file's lines are kept; told once under any words, then not kept; an answer
  refused for its comment may come again without it), `test_the_reserves_go_on_when_a_model_repeats_its_patch`
  (the asking tool tells a model that its change failed before, under other words too) and
  `test_the_memory_forgets_the_patch_of_a_merged_or_failed_fix` (a failed record keeps what it did, an older
  one too; a refused one is known only as written); `tests/test_automat_fix.py` (two answers that differ in
  a comment agree, never across a backslash; the whole run is asked when a job is not read). Each new line
  was broken on purpose and a test noticed. The real memory was replayed: when attempt 28 fails, the same
  value under new words is among the tried.
- **Rule**: a change is what it does to the code, never what it says of itself; where it is not sure what is
  a comment, the line counts whole.
- **Still open**: a `#` between spaces inside a quoted text of a `#` file is read as a comment: two patches
  that differ only after it did the same. A comment with no space after its `#`, one that ends a line with
  `//`, a docstring's words and a line split in two still make another fingerprint. The attempts that failed
  before this change and whose patch is no longer kept are known only as they were written. If a job name
  is ever not read, the whole run of the rehearsal must be green, other components' candidates included:
  the name is then to be added to `_JOB`.

### 74. A fix got past a build's error by switching off the check that found it (2026-12-21, #550)

- **Sign**: attempts 23 to 26 of #550 told the linker to accept the same symbols defined twice
  (`--allow-multiple-definition`); attempt 26 passed that step and stayed on the branch as "a part of the
  failure gone". Attempt 10 had put a copy in the place of the packaging check (`auditwheel repair`). Nothing
  of AUTOMAT refused either: getting past an error and repairing it were the same to it.
- **Cause**: the danger checks of a build script (`tools/fix-guard.py shell_problems`) knew what a script
  downloads or trusts and the builder's own processor (entry 68), nothing of the build's own checks. The
  proof of an untested fix runs the branch's own script: a script told to look away passes by construction.
- **Done**: `CHECK_OFF` and `BUILD_CHECK`, read by `shell_problems` (`_checks_off`) for a build script and for
  a workflow's step alike: a change is refused when it has more than before of a mark that tells the linker,
  the compiler or the shell to accept what failed, or when it leaves the script running a checking command
  fewer times than it did. Taking such a mark away, changing how a check is called and a line that already
  had its `|| true` are never refused. A reserved workflow's repair (rule 11) may no longer take its tests' step away either.
  The verified merge reads the whole pull request against main with the same rule, so a
  branch that already carries such a flag is refused there with the flag named, and the AIs are asked to
  change what the rule names.
- **Guard**: `tests/test_automat_rules.py`,
  `test_a_change_is_refused_for_what_is_dangerous_not_for_changing_a_line` (the linker's, the compiler's and
  the shell's marks, a check taken away; a warning no longer an error, a check called another way and the
  way back pass). The real branch of #550 against main is refused for its flag; attempt 28 alone is not.
- **Amended** (2026-12-22, the review of the pull requests made after #550): the second half did not hold on
  the real script. `BUILD_CHECK` asked whether the checking tool's name was still in the script, and the line
  that installs it names it too (`pip install ... auditwheel`): attempt 10's own change, tried again, passed.
  The tool is now read with what it is told to do (`auditwheel repair`) and counted, and the test's script has
  the installing line as the real one does.
- **Amended again** (the same day, the review of that change): the tool was then read only where its name
  stood right before what it is told, so the same check called another way was read as taken away
  (`"$env/bin/auditwheel" repair`, `auditwheel -v repair`, `"$AUDITWHEEL" repair`), and a good fix would have
  been refused for it. The tool is read however it is called: by a path, by a variable of its name, in quotes,
  with options before what it is told. Judged again, the 62 real answers to that script get the verdict they
  had.
- **Rule**: an error is repaired where it is; the tool that found it is never told to look away.
- **Still open**: the marks are a list, not a proof: a build can be made to look away in ways it does not
  name (a build option of the project itself, a Python tool's own call). The count reads the script's text: a
  check named in an `echo` or another command's text counts as run (one left in a comment no longer does: it
  occurred the day this was written, entry 102), and two lines that are the same
  count once; a check whose verdict is dropped (the `exit 1` after it taken away) or made empty by what it is
  told (attempts 20 and 34 asked for the tag `linux_x86_64`, which names no glibc) is not seen. Only the last
  occurred in the 62 real answers. The AI reviewer reads the rest.

### 76. A reserved part's repair ran its checks, and their end went to nobody (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none yet in a real run: the review of AUTOMAT's complexity found it reading the branch lists side by
  side. A reserved part's repair (rule 11, `automation/reserved/<id>`) is planned and fixed by
  `tools/autofix-plan.py` and judged by `tools/automerge.py`, but a failed or passed run of Tests, Arch Linux or
  Security there asked neither the automatic fix nor the judge.
- **Cause**: two lists of AUTOMAT's branches: the judge's (`verified_branch`) and the hand-over's own `case` in
  `.github/actions/automat-dispatch/action.yml`, which reads no tool (it checks out only its own folder). Rule 11
  added its branch to the first alone. Runs started with the job's token send no `workflow_run`, so nothing else
  hands their end on.
- **Done**: the hand-over's list holds `automation/reserved/*`; a trial's branch stays out (never merged).
- **Guard**: `tests/test_automation.py`, `test_every_branch_the_judge_merges_hands_on_its_result`: every kind of
  branch the judge merges hands a failure to the fix and a pass to the judge, a trial's nothing. The rows of the
  test before it that checked the same branches one by one are gone.
- **Rule**: a list that cannot read the one in the tools is held to it by a test.

### 77. A commit whose judge was never woken had its checks started only by the daily check (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none seen in a real run yet: the review of AUTOMAT's complexity found it reading the three judges side
  by side. A commit pushed with the job's token starts no run by itself; its checks were started by the judge of
  that one commit (`automerge.yml -f sha=`, `ensure_runs`). When that dispatch was lost (an outage of GitHub's,
  2026-12-07), the commit had no run, so no check ended to wake anything, and the hourly pass left it alone (it
  restarted only runs that existed and were lost, and judged only commits whose checks had all ended). The daily
  check's round judged it at last: up to a day of nothing.
- **Cause**: three judges, each with its own idea of what a commit's checks owe: the judge of one commit
  (`ensure_runs`), the hourly pass (`lost_checks`, `proof_owed`) and the daily check (`daily`, which started
  Tests, Security and Arch Linux by its own list, not the branch's `runs_of`).
- **Done**: one pass (`judge_all`): every run of `automerge.yml` (a check that ended, a dispatch, a push to `main`,
  every hour) takes every open pull request of the automation through the same ladder (`judge_pr`), and what a
  commit's checks owe is decided in one place (`owed_runs`: a workflow the merge reads that never ran there, one
  whose run was lost, a proof due to run once more) and started in one (`start_owed`). The workflows that pushed a
  commit no longer start its checks: they wake the judge, which does (only the merge starts a commit's checks; a
  round of the fix with no pull request still starts its own, which the judge cannot read). The daily check's job
  `judge-again` is gone: a new day judges a commit again in the same pass. A lost run is started again once on a
  commit, with no AI; lost again (`LOST_TRIES` runs), its verdict follows, the ladder below (the checks once more,
  then the fix, once a day), and a check its runs never made is waited for no more: a job cancelled by its own time
  limit is a hang, and a hang stays a failure (a version that restarted it each hour would never have reached an
  AI). While a run has not ended the commit gets no verdict (`_checks_owed`), and a start GitHub refused holds
  none: the next pass starts it again. A pass costs few requests: a pull request whose note was judged today on the
  same `main` (its head in the note, `MAIN_MARK`; never after the pass's own merge: entry 61), whose checks did not
  run since (a note's "checks" read again after an hour, `CHECKS_AGAIN_HOURS`: a lost dispatch is started again),
  is read no further than its comments and check runs (its commits only when a check failed, for `hand_over`; a
  conflict refreshed at most once a day); a pass woken for one commit (`--sha`) reads the others' notes of earlier
  days no further either, and leaves a new day to the hour's pass; one whose check runs or waits, no further than
  its proof (`_checks_owed`); a proof whose state GitHub could not give waits for a later pass (`_proofs` None:
  never read as a job gone, entry 58). The comments are read page by page, and AUTOMAT's memory step runs only
  after a merge and on the hour's pass. A check of the automation's own whose end wakes nothing (merge-ready wakes
  the pass before its run ends) is read by the hour's pass.
- **Guard**: `tests/test_full_auto.py`,
  `test_every_pass_starts_what_a_commit_owes_and_hands_over_what_nobody_acted_on` (lost, hanging, never started,
  lost twice, a start refused, a proof alone first, nothing beside a running round of the fix, what each kind of
  pull request costs),
  `test_the_pass_judges_a_commit_once_a_day_and_again_when_its_checks_ran` (when `main` moved, after a merge, a
  pass woken for another commit) and `test_an_untested_fixs_proof_runs_first_and_by_itself` (the proof unread:
  judged on a later pass); `tests/test_merge_and_mail.py`, `test_arch_linux_runs_on_the_candidate` (a lost run:
  once, then its verdict).
- **Rule**: what a commit owes is decided in one place and every wake reaches it.

### 78. Two passes of the judge could merge two pull requests into one main side by side (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none seen in a real run yet: found by the review. `automerge.yml` had a queue per commit
  (`automerge-<sha>`), so the judges of two pull requests ran at the same time. Each read `main` as it was, each
  found its commit not behind it (`behind_main`), and both merged: the second went into a `main` its checks never
  ran on.
- **Cause**: the queue was cut per commit so that one dispatch would not replace another's (GitHub keeps one run
  waiting per group and replaces it with a newer one): a run judged one commit, so a replaced run was a lost
  judgment.
- **Done**: one queue for the whole workflow (`concurrency: automerge`): every run is a pass over every pull
  request (entry 77), so a waiting run replaced by a newer one loses nothing, and two passes never judge side by
  side. That holds only when every run made is a pass: the runs that end on other branches make no run at all
  (`workflow_run` with `branches: automation/**`, no job left skipped, which had replaced the waiting pass), and
  AUTOMAT's clock counts no cancelled run as its hour's pass (`tools/automat-clock.py counts`). One merge a
  pass: after it the others are judged against the new `main` (its version read from GitHub, not the checkout)
  and refreshed, so AUTOMAT's memory records each merge (`merged=`, one a run) and `main`'s checks start once.
- **Guard**: `tests/test_merge_and_mail.py`, `test_the_workflows_are_wired` (one group, the woken commit read
  from the environment, one job) and `test_after_a_merge_the_others_are_judged_again` (the order, one merge a
  pass, a pass woken for one commit, and one pull request that
  cannot be judged stops none of the others: the run ends red); `tests/test_automerge_trigger.py` (the branches,
  no skipping condition); `tests/test_automat_clock.py` (a cancelled pass is no pass).
- **Rule**: what decides against `main` runs one at a time.

### 79. A failed check waited for the daily check, and one rule was written in four places (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none seen in a real run yet: found by the review. A verdict "the check tests did not pass" was left
  for the next day: only the daily check started Tests, Security and Arch Linux again, and only its next round
  sent the same verdict to the AI fix. The AI reviewers' rejection also started the fix from `ai-review.yml`
  itself, beside the judge's own follow-up of the same verdict, and a failed proof nobody acted on was handed over
  by the hourly pass alone (`failed_proof`, entry 42).
- **Cause**: the same rule, "it needs a fix and no round came since", written in four places (`failed_proof`,
  the daily check's step, `ai-review.yml`'s dispatch, the judge's follow-up), each with its own clock.
- **Done**: the ladder of 2026-12-07 inside the one pass (entry 77): a failed check is "checks" (the commit's
  first checks once more, `first_runs`: an untested fix whose proof failed reruns its proof alone, entry 52), and
  the same verdict once they ran again, or a note that recorded "fix", is "fix", whatever the check's conclusion
  (failure, timed out, skipped); the pass reads a commit again at once when its checks ran since its note, and on
  each new day. A check the merge reads (its newest run) that failed within the half hour is left to the plan its
  own run woke (`failed_lately`, `LOST_AFTER_HOURS`): the pass notes nothing, and the hour's pass judges it. By
  then the plan's round has started, and nothing is started or decided while a round started since the commit
  still runs (`_at_work`; a round queued or running for `STUCK_AFTER_HOURS` holds nothing: GitHub has left runs
  queued for ever; the old daily rerun skipped such branches, `fixing_branches`). The fix is asked at most once an
  hour for a commit (`PLAN_TITLE` with `refused/<sha>`), and the note's moment is taken before what it starts, so
  a check started in the same second counts as run since. The note `tell_person` writes is the one
  `recorded_step` reads (the first). `ai-review.yml` only wakes the judge
  with its verdict, and the judge asks a review again after six hours without an answer (`REVIEW_TITLE`). A failed
  proof nobody acted on is handed over by the same pass (`hand_over`): ended half an hour ago, no round since its
  run was made, not handed in the last hour (autofix.yml's run name, `PLAN_TITLE`); after a round that pushed
  nothing the ladder above goes on instead (the proof once more, then the fix, once a day: a version that handed
  it over again each hour asked the AIs all day). The way a failed run reaches
  the plan (each workflow's own hand-over, `autofix.yml`'s `workflow_run`) is unchanged.
- **Taken out again**: a first version left a failed check to the plan alone and read the plan's answer from its
  run's jobs. Its review found stalls: a conclusion other than "failure" was never answered, older answers fell
  off the one page read, a plan started by `workflow_run` had no name to find it by, a blocked security update
  read as "fix", and a plan that kept failing was handed over every hour. Reading another workflow's answer was a
  second judge of its own; the ladder above needs none.
- **Guard**: `tests/test_merge_and_mail.py`, `test_a_candidate_whose_own_security_check_failed_is_not_merged`
  (checks once more, nothing beside a round at work, then the fix, for a failure and a time-out),
  `tests/test_full_auto.py`, `test_what_is_not_merged_is_never_left_for_a_person` (the ladder),
  `test_the_follow_up_starts_the_next_attempt_the_rebuild_or_the_refresh` (the proof alone, the fix asked once
  an hour, a round at work and its age limit, a check failed within the half hour, the note's moment),
  `test_every_pass_starts_what_a_commit_owes_and_hands_over_what_nobody_acted_on` (a failed proof handed over once
  an hour, never after a round came; a check failed within the half hour waits, one the merge does not read
  holds nothing) and
  `test_the_review_workflow_keeps_keys_and_token_apart`.
- **Rule**: one rule in one place; the judge reads its own notes, never another workflow's answer.
- **Still open**: a failed check whose own workflow handed it to the plan can still get the judge's answer too
  when that plan started no round within the half hour, or its round ended without a push (the checks once more,
  then the fix with the reason); never beside a round that runs. A round that ends without a push wakes nothing:
  the hour's pass judges the commit.

### 85. Only the judge read GitHub's passing server error again, and no read had a time limit (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none yet in a real run: the review counted sixteen tools with a read of GitHub of their own, and only
  `tools/automerge.py api` tried again on HTTP 500, 502, 503 or 504 (jam 66); its `gh` had no time limit, where
  the clock's read (`tools/same-tree.py`) had 60 seconds.
- **Cause**: each tool wrote its read when it was made; jam 66 fixed the judge's alone. One server error ended
  AUTOMAT's clock's tick (nothing started until the next), and left a whole section of the weekly scoreboard
  and of the health check "not read" for a week; a gh that never answered held the judge's job to its end.
- **Done**: the weekly scoreboard (`tools/automat-scoreboard.py gh_api`), the health check
  (`tools/automation-health.py api`) and the clock (`tools/automat-clock.py gh_api`) read with the judge's
  `api`. A read there that has not answered in `API_SECONDS` (60) is given up and read again, as GitHub's
  server error; a write keeps no limit, so it is never cut half done. The tools that also write, or download a file, keep theirs (most retry every error
  already: `tools/ai-work.py`, `tools/maintenance-ledger.py`, `tools/autofix-plan.py`); so do the reserved ones
  (OWN_NEVER) and `tools/check-components.py`, which downloads an artifact.
- **Guard**: `tests/test_merge_and_mail.py::test_a_server_error_of_github_is_read_again_before_the_judge_gives_up`:
  a read with no answer is given up and read again, a write is not cut, and the three tools have no reader of
  their own.
- **Rule**: a read of GitHub is written once; a tool that only reads takes the one that reads a server error again.

### 86. The weekly scoreboard did not count the proof's fix nor a reserved part's repair (2026-12-21, from the review of AUTOMAT's complexity)

- **Sign**: none yet in a real run: "AUTOMAT's own branch" was written at least nine times, and the
  scoreboard's list (`automation/update/`, `automation/builder/`, `automation/autofix-main`) had none of the two
  kinds of branch added since (rule 8's `automation/autofix-proof`, rule 11's `automation/reserved/<id>`): their
  pull requests, merged or waiting, were left out of the owner's numbers.
- **Cause**: each tool kept its own list; jam 76 was the same drift in the hand-over's list.
- **Done**: `tools/automat-rules.py own_branch`, the one list, with the branch names (`FIX_MAIN`, `UPDATE_PREFIX`,
  `BUILDER_PREFIX`, `SECURITY_PREFIX`) the judge and the plan now take from it: the judge (`verified_branch`),
  the plan (`fixable`, which adds main and keeps to the work it knows: a known candidate or a security finding's
  branch) and the scoreboard use it. The lists that really mean another set stay where they are used, and the
  comment above `own_branch` names each with its difference.
- **Guard**: `tests/test_automation.py::test_every_branch_the_judge_merges_hands_on_its_result` (the judge's
  branches are the plan's, the two differences asserted), `tests/test_automat_scoreboard.py` (the proof's fix
  counted, a trial's branch not).
- **Rule**: a set of branches is written once; a narrower one says how it differs.


### 87. The AIs read that an attempt stopped, not the choices its error listed (2026-12-21, PR #550, attempts 29 and 30)

- **Sign**: attempt 29 set the translator's wheel to `manylinux_2_43`; its proof stopped at "auditwheel repair:
  error: argument --plat: invalid choice: 'manylinux_2_43_x86_64' (choose from 'manylinux_2_41_x86_64', ...)",
  and the memory kept that line. The next round's AIs read it cut to fourteen words, "... invalid choice:
  'manylinux_2_43_x86_64' ...", and attempt 30 tried `manylinux_2_42`, a choice the cut-off list did not hold.
- **Cause**: an attempt's ending was cut to `LINE_WORDS` for every ending (2026-12-05: shorter lines, more
  attempts in the budget); where the failure after it stopped (entry 70) is the one ending whose words lead the
  next attempt, and it lost them.
- **Done**: `tools/automat-memory.py _line` tells an ending that says where a failure stopped (`STOPPED`) up to
  `STOPPED_WORDS` (that line is at most 200 characters, `stopped_at`); every other ending stays short. The
  budget still bounds the section (#550's memory: 446 words, now 495).
- **Guard**: `tests/test_full_auto.py::test_the_prompt_quotes_the_failures_and_leaves_out_what_looks_like_instructions`
  (the stop of a fix and of a trial whole, any other ending cut).
- **Rule**: what a failure said is cut last: the words an AI needs to go further are the ones kept.


### 88. A packaging refused named no symbol, and five fixes guessed the platform tag (2026-12-21, PR #550, attempts 27 to 31)

- **Sign**: the translator's runtime, built on Ubuntu 26.04 since its runner moved (2026-12-07, `tools/ci-pins.py`),
  stopped at "auditwheel: error: cannot repair ... to "manylinux_2_39_x86_64" ABI because of the presence of
  too-recent versioned symbols". The AIs answered 2_35, 2_41, 2_43, 2_42 and 2_38 in turn: none can pass.
- **Cause**: the refusal says that some symbols are too new, never which ones nor of which library (glibc's
  own, or GCC's C++ library), so the log held nothing a fix could start from but the tag; and an AI reads only
  the log, it runs nothing.
- **Done**: `tools/build-translate-runtime.sh`: a refused `auditwheel repair` prints `auditwheel show` of the
  same wheel (its versioned symbols per library, the tag they hold it to) before the build fails.
- **Guard**: `tests/test_translate_update.py::test_a_refused_packaging_says_which_symbols_are_too_new` (refused:
  the symbols in the log and the build fails; repaired: nothing more).
- **Rule**: a build step that refuses tells why in the log, in the words of the tool that knows.


### 89. GitHub started a scheduled run every hour or two, and none ticked the clock (2026-12-21, PR #550)

- **Sign**: #550's round waited for the providers' quotas at 17:03 UTC and was due again at 17:53; from 17:31 to
  19:15 UTC no run of AUTOMAT started. GitHub's schedule started that day one run every hour or two across all
  its workflows, hours late ("Release ready", due at 08:13, at 17:52), and only one of them was the clock's.
- **Cause**: the clock (JAMS.md 36, 43) ticked when one of AUTOMAT's runs ended or at its own times. The runs of
  the other scheduled workflows that GitHub did start ended with no tick.
- **Done**: `automat-clock.yml` ticks when a run of any scheduled workflow that GitHub's schedule started ends,
  besides AUTOMAT's runs and its own times. Their other runs tick nothing: in its first twenty minutes every end
  ticked it, "Release ready" after nearly every run, sixteen ticks of a dozen reads of GitHub's API each. A
  skipped tick never takes the place of one waiting (the one-at-a-time group is the job's). The runs it starts
  itself send no event (a dispatch with the workflow's token), so no tick starts another.
- **Guard**: `tests/test_automat_clock.py`,
  `test_the_clock_ticks_after_automat_s_runs_and_at_its_own_times_and_starts_on_main`: the list is every
  scheduled workflow's name, read from the files, so a new one cannot be left out; only AUTOMAT's own runs tick
  it whatever started them.
- **Rule**: every run GitHub does start is a chance for the clock.

### 90. The log named the library that was too new, not the function (2026-12-21, PR #550)

- **Sign**: the first proof with jam 88's report said that libm.so.6 is wanted at GLIBC_2.43, newer than the
  tag's glibc 2.39, and that nothing else is too new. No line said which function of libm it is, and a fix
  that keeps the wheel off that version starts from the function.
- **Cause**: `auditwheel show` names each library with its versions, never the symbols behind a version.
- **Done**: `tools/build-translate-runtime.sh`: a refused packaging also prints each function that the wheel's
  libraries and CTranslate2's take from glibc at a version newer than the tag's (`objdump -T`, already on the
  machine), one line each, with its version, at most 40. Only a manylinux tag holds a glibc version: when an
  AI then tried "linux_x86_64" (attempt 34), the first version of this report read every function as newer and
  printed 117 lines, which pushed auditwheel's own refusal of that tag towards the edge of the log's end the
  AIs read. A tag with no glibc version now names none.
- **Guard**: `tests/test_translate_update.py::test_a_refused_packaging_says_which_symbols_are_too_new`: a too
  new function of the wheel and one of CTranslate2's are named, older ones and the tag's own version are not,
  nothing when it repairs, nothing for a tag with no glibc version.
- **Rule**: a refusal is told down to the line a fix changes, never only the part it is in.

### 91. A round that asked one provider lost its answer (2026-12-21, PR #550)

- **Sign**: at 21:45 UTC the round took the answer a trial had proved further (30 lines, Antigravity's) and
  asked nobody. Its check said "not-asked (no free provider could be asked now)" and decide "Antigravity not
  asked now (AUTOMAT's check did not finish)": the round waited with an answer in its artifacts. The same for the
  rounds where one provider alone had quota left (17:01 UTC, Cloudflare).
- **Cause**: download-artifact puts a single artifact a pattern finds in the folder itself ("Starting download
  of artifact to: .../answers"), several each in a folder of its name. check and decide read only
  `answers/answer-<provider>` and `verdicts/verdict-<provider>`.
- **Done**: `automat-fix.yml`: each answer and each verdict is uploaded inside a folder of its artifact's name,
  and every download of them by pattern is merged (`merge-multiple: true`): the same folders for one provider as
  for many.
- **Guard**: `tests/test_automat_fix.py`,
  `test_each_answer_and_verdict_is_read_under_its_providers_name_one_provider_or_many`: both uploads hold their
  folder, after a copy that runs whatever happened before, and the three downloads are merged.
- **Rule**: a reader never depends on how many of a thing there were.

### 92. A fix that took an earlier fix's line away took the good fixes back with it (2026-12-22, PR #550)

- **Sign**: at 00:13 UTC "repair: 3 fix(es) whose own proof failed taken back": attempts 36, 35 and 26. 26 had
  got the link through (its multiple definitions), 35 the packaging (sqrtf at GLIBC_2.43); 36 took 26's
  `--allow-multiple-definition` line away and its proof showed the multiple definitions again. The branch went
  back to before 26, and two steps forward were lost.
- **Cause**: `failed_fixes` took every fix down to the one that had answered an error that shows again, for an
  earlier fix may only have hidden that error by failing sooner. Here the newest fix had itself removed the
  line that took the error away.
- **Done**: `tools/automat-repair.py` `_rewrote`: when the fix whose proof shows the error again took away or
  changed a line the fix that answered it wrote, that error is its own doing. It alone comes out, and the fixes
  under it stay as the proof under it left them (the one under it stays when it got past, as any).
- **Guard**: `tests/test_automat_repair.py`, `test_a_fix_whose_proof_failed_further_on_stays`: the line taken
  away, the line changed, and another line of the same file (no rewrite: down to the fix that answered it, as
  before).
- **Rule**: what a fix itself undid is taken back with that fix alone.

### 93. The AIs were told that the way that worked had failed (2026-12-22, PR #550)

- **Sign**: after the take-back of jam 92 the multiple definitions were back, and attempts 37 and 38 tried other
  ways (no `-msse4.1`, `-fvisibility=hidden`). Nobody wrote attempt 26's `--allow-multiple-definition` again.
- **Cause**: `tools/automat-memory.py` `prompt_section` showed the AIs only the failed answers and the errors
  solved on main. Attempt 26 was recorded "partial" (it got past this error) and left out, while two other ways of
  writing the same option were listed as FAILED, "do NOT repeat them".
- **Done**: an answer that got past the very error asked about comes first in the memory the AIs read, "GOT PAST
  THIS ERROR", with what it added and its author's words whole, and the text says what that means: the approach
  works on this error, even where another way of writing it failed.
- **Taken out** (the same day, found by the audit of what AUTOMAT no longer needs): the answer this put first
  is one two older rules refuse when an AI writes it again. The check calls it a step back to an earlier
  commit of the branch (`tools/automat-fix.py` `back_to`), and `--allow-multiple-definition` switches off a
  check of the build (entry 74, `CHECK_OFF`). The refusal was recorded as a failed answer, so the memory said
  of one change both that it works and that it failed. `_past_line`, its lines and its test's block are gone;
  this entry stays as the record of the mistake.
- **Guard**: none; nothing of it is left to guard.
- **Rule**: before the AIs are told that a way works, the rules are asked whether they would accept it.

### 94. The AIs read only the end of the failed step's log (2026-12-22, PR #550, every failure)

- **Sign**: the owner: "come fanno a risolvere le cose se automat non gli espone l'errore completo?". The translator's
  failed step wrote about 120,000 characters; the AIs got the last 20,000, from the middle of a line. The link's own
  command and the line that says which target failed were not there.
- **Cause**: `tools/autofix-plan.py` `clean_log` keeps the last 160 lines (20,000 characters) and dropped the rest in
  silence, whatever the failure; for a provider with a small limit the end was cut again.
- **Done**: `step_errors`: after the logs a note, "Every error of the failed step", holds the errors of the whole step
  from the first one, with the lines around each, whichever program says them. Of the errors of one kind three are
  whole and the others counted; what does not fit is counted too. It is one of the plan's notes: a provider with a
  small limit gets it from its start, and the failure's signature and marks stay the ones of the log's end.
- **Guard**: `tests/test_automation.py`, `test_every_error_of_the_whole_failed_step_reaches_the_ais`: a link, a
  compiler, a missing command, a test, a Rust panic, words that say no error.
- **Rule**: what is left out of what an AI reads is said, and never the first error.

### 95. The whole error still did not say why (2026-12-22, PR #550)

- **Sign**: the first round that read the whole error (03:24 UTC, AUTOMAT's memory empty): of nine providers four
  answered with a guess at the build's options (two options the project does not have, another linker, one that
  only went back to an earlier commit). The link said that the plain kernels' file and the AVX one define the same
  functions; nothing in the log said how either file had been compiled.
- **Cause**: the build printed no command (ninja's "Building CXX object ..."), so the failed step's log held the
  error and not what explains it. An AI of this chain can run nothing and open nothing.
- **Done**: `tools/build-translate-runtime.sh`: each build prints the commands it runs (`cmake --build ...
  --verbose`). `tools/autofix-plan.py` `made`: after the errors, the note of entry 94 holds the step's own commands
  that wrote the files those errors name (a compiler's or a linker's `-o <file>`), four at most, the two ends of
  each line. A command among the errors' lines names every file it reads, so it names none at fault. And no note
  at all when the log's end is the whole step already (the audit of 2026-12-22: it said the same lines twice).
- **Guard**: `tests/test_automation.py`, `test_every_error_of_the_whole_failed_step_reaches_the_ais`: a build that
  prints its commands (the file compiled with another flag comes with that flag, another file's command does
  not), and a step the log's end holds whole. `tests/test_translate_update.py`,
  `test_the_builds_print_the_commands_they_run`.
- **Rule**: an error is whole with what explains it: a build shows how it made what failed.

### 96. Four answers of six switched a part of the build off, and the rules kept it (2026-12-22, PR #550)

- **Sign**: with the step's own commands in the note (entry 95), four answers of six set
  `ENABLE_CPU_DISPATCH=OFF`: CTranslate2 then builds one set of kernels, and the link passes. AUTOMAT took one as
  attempt 41 (attempt 39 had been the same, taken back by hand on the owner's order); its proof got past the
  link, the rules kept it as a step forward, and the next round was asked for the error after it. No answer said
  why the plain kernels' file, compiled with no option of its own, held the AVX2 ones.
- **Cause**: the danger checks of a build script knew a check of the build switched off (entry 74), not a part of
  what is built: to AUTOMAT, building less was a repair, while a lost feature is one of the things that block.
  And no line of the log says what the compiler turns on when no option asks.
- **Done**: `tools/fix-guard.py` `PART_OFF` (`_parts_off`, read by `shell_problems` for a build script and a
  workflow's step, and by the verified merge on the whole pull request): a change is refused when it sets off an
  option of the build that was not off before, `-D<NAME>=OFF` in each word cmake and meson read as off. One
  already off, and one switched on again, are never refused. The AIs read the rule with the others
  (`tools/autofix-reserve.py simple_rules`). `tools/build-translate-runtime.sh` `build`: a build that fails ends
  with the compiler and what it turns on by itself (`c++ -Q --help=target`: its `-march`, `-mtune`, SSE4.1, AVX,
  AVX2, AVX-512), in the log's end the AIs read.
- **Guard**: `tests/test_automat_rules.py` (the build script's cases: set off, in other words, a part the script
  did not name, a value that is no "off"; on again never refused). `tests/test_translate_update.py`,
  `test_a_build_prints_its_commands_and_when_it_fails_what_compiled_it`.
- **Amended** (the same day, the review of the pull requests made after #550): three ways of writing the same
  option passed, each one cmake reads as off: a blank after `-D`, the typed form (`-DNAME:BOOL=OFF`) and the
  option or its value in quotes. All are read now, and none is refused when it says ON.
- **Rule**: a fix repairs what is built, it never builds less of it.
- **Still open** (the review of that amendment tried each): the rule reads the words cmake and meson take as
  off. An option left empty, given by a variable (`${X:-OFF}`), set to a word of the project's own (`NONE`), or
  one that was on and is no longer named, is not seen; and an option whose "off" builds more
  (`-DCMAKE_SKIP_RPATH=OFF`) is refused like any other. None of these occurred in the 62 real answers. The AI
  reviewer reads the rest.

### 97. An update moved a version and left what described it behind (2026-12-22, every component)

- **Sign**: the plan told the AIs that "Tests" runs Python 3.13 when it ran 3.14; `docs/BUILDING.md` installed
  cargo-deny 0.20.2 when the workflows ran 0.22.3; `docs/TESTING.md` named the runner before the last;
  `tools/translate-models.py` named CTranslate2's version in two messages the runtime's update does not write.
- **Cause**: the number was written twice, once where the update's tool writes it and once in a sentence.
  `tools/ci-pins.py` changes the pin's own line and nothing else (the verified merge accepts exactly that), and
  `tools/translate-update.py` `apply_runtime` writes the pins and the licence line: no tool reads a sentence.
- **Done**: those sentences name the place of the pin, not its number (the command of `docs/BUILDING.md` reads
  cargo-deny's version from the workflow). The owner's rule is in CLAUDE.md and AGENTS.md, "What describes a
  component is current with it". Looked at for every kind of component: the engine and its crates
  (`tools/third-party.py`, `--check` on every pull request), the scriptlets' notice, the workflows' pins with
  their release comments, I.K.E.'s own version (`tools/prepare-maintenance.py`) and the runtime's licence line
  were already written by their tools. Not touched: the comment beside `PLATFORM` in
  `tools/build-translate-runtime.sh` still names the builder before the last; PR #550 is repairing that line.
- **Guard**: `tests/test_translate_update.py`, the runtime's update: nothing it writes still names a version it
  replaced.
- **Rule**: a number an update moves is written once, by the tool that moves it; a sentence names where.

### 98. The playbook told the AIs rules no longer in force (2026-12-22, found by the audit)

- **Sign**: none in a run; the audit of what AUTOMAT no longer needs read it in the code. Every fix's context
  carried the playbook's "Rules of every fix": "Only ADD statements: never change, move or delete an existing
  line", "never touch ... the tests, the workflows or tools/". The round that asks the AIs to repair a
  workflow's step (rule 10) matched the entry `tier-b-engine-switches`, which told them "answer fixable:
  false".
- **Cause**: the rules were written twice. The checks' own lists are told to the AIs by
  `tools/autofix-reserve.py` `simple_rules`; the playbook kept the text of the static guard that went on
  2026-12-07, and nobody changed it when a rule changed (lines of protected code since 2026-12-02, the sandbox
  and the start since 2026-12-03, AUTOMAT's own tools by rule 7, a workflow's step by rule 10).
- **Done**: `tools/automat-playbook.py`: `GENERAL` and "Rules of every fix" are gone, with the words of a rule
  no longer in force in four entries; the sign of `tier-b-engine-switches` no longer matches any workflow path.
  The same audit took out what nothing used or read: the switch between two chains that had one position, the
  entry points and outputs no workflow called, what was left of the chain of all providers in one run, and the
  places where a failure's notes were told apart a second time (now one list, `tools/automat-memory.py`
  `NOTES`).
- **Guard**: `tests/test_automat_playbook.py`: each entry's sample is one its sign matches, the context holds no
  "Rules of every fix", and the plan's line of rule 10 matches no entry.
- **Rule**: a rule is told to the AIs once, by the list that enforces it.

### 99. The job that publishes a fix ran main's tools from a list kept by hand (2026-12-22, the audit)

- **Sign**: none this time; entries 40 and 62 are the two times it jammed. The job decide copied thirteen of
  main's tools to a folder aside and checked the branch out over main's checkout. Those thirteen load fourteen
  more the list did not have. Tried from such a folder, the rules asked whether a builder's branch is
  AUTOMAT's own ended on `FileNotFoundError` (`tools/update-candidates.py`); no command of the job was shown
  to reach it yet.
- **Cause**: the jobs base, ask and check put the branch's commit in a work tree of its own and run main's
  tools where they are. The job decide did it the other way round, so each tool one of its tools came to load
  had to be remembered in a list in the workflow, and every test ran the tools from the repository, where
  nothing is missing. A tool run from the folder also took the folder above it for the repository: the danger
  check that reads a module of `ike/` to know whether it reaches the network (`tools/fix-guard.py`
  `_reaches_network`) found no module there and took each for one that does not, so the job's second look at
  the chosen answer was weaker than the check job's first.
- **Done**: `automat-fix.yml`, job decide: no tool is copied. Main's checkout stays as it is, the branch's
  commit goes in a work tree (`$RUNNER_TEMP/copy`), the fix and the trial beside it are committed there
  (`tools/automat-trial.py make --root`), and the steps after it push and name the commit by its id. Run
  before and after on a made repository (a build script's fix, a fix of the browser's code with its version
  and changelog line, a security fix): the same commit, message, push, pull request text and trial each time.
- **Guard**: `tests/test_automat_fix.py`,
  `test_an_untested_fix_merges_only_when_the_job_that_failed_passed_on_its_commit` (no tool copied, the proof
  lines written before the work tree is made);
  `tests/test_automat_trial.py::test_the_trial_is_made_in_the_branchs_work_tree_by_mains_own_tools`;
  `tests/test_full_auto.py::test_with_the_owners_token_the_pull_requests_own_runs_are_started` (the job's
  checkout is main's and stays so, and in the work tree only git, the shell and main's tools by their own
  path run, never a file of the tree).
- **Rule**: main's tools run from main's checkout, whole; the code they judge goes beside them, never over them.

### 100. A reserved tool's repair was never delivered (2026-12-22, the review of entry 99's change)

- **Sign**: none in a real run. The review of entry 99's change ran the step that commits a fix on a made
  repository, one case for each of its paths, and the repair of a reserved tool (rule 11,
  `automation/reserved/tool-*`) ended there: `fatal: pathspec '.automat/reserved/' did not match any files`.
  No commit, no push, no pull request, and no waiting round, since the stop was none of the step's own.
- **Cause**: since rule 11 was written (2026-12-07) the step added the folder of proposals for every reserved
  part. Only a workflow or an action is kept as a proposal (`tools/automat-rules.py` `keep_as_data`); a tool
  is repaired in its own file and leaves no such folder, git refuses a path that matches nothing, and the
  shell ends the step at the first command that fails. The tests read the line's spelling in the workflow and
  the rules one function at a time; none ran the lines for a tool.
- **Done**: `automat-fix.yml`, job decide: the folder is added where there is one. Run again on a made
  repository: a reserved tool's repair is committed (its one file), pushed, and its pull request opened; a
  reserved workflow's repair, a build script's fix, a fix of the browser's code and a security fix as before.
- **Guard**: `tests/test_automat_rules.py::test_a_reserved_workflow_is_repaired_only_as_data` runs the
  workflow's own lines after an accepted repair of a workflow and of a tool: each commits its one file.
- **Rule**: a line of a step is proven by running it, on each kind of input its rule names; its spelling in a
  test proves nothing.

### 101. The fix that repaired the error came out, and the one that broke the next command stayed (2026-12-22, PR #550, attempts 42 and 43)

- **Sign**: attempt 43 gave the base of the translator's build one processor to build for; three AIs of nine had
  written that very change, from the compiler's own defaults in the log (entry 96). Its proof linked the
  library, the step that had failed for days, and went on to the packaging, where the packager refused its
  command line: `auditwheel repair: error: argument --plat: invalid choice: 'manylinux_2_43_x86_64' (choose from
  'manylinux_2_41_x86_64', ...)`. One minute later the next round said "a046b8e56f04: an AI's fix whose own
  proof failed, taken back", pushed the take-back and recorded the answer as failed: the branch held attempt 42
  alone, and a proof of it started.
- **Cause**: the tag the packager refused was written by attempt 42, the fix under attempt 43, whose own proof
  had been cancelled with AUTOMAT's pause and never judged it. The rule of entry 70 read any command refused
  as it was called as "no step forward" for the newest fix (`tools/automat-memory.py` `past`: "that command did
  no work, so nothing says the build went further"), whoever had written what the command refuses. Entry 70
  said so itself under "Still open". A build stops at its first error: what a fix under the newest one broke
  further on is seen only once the newest one gets the build there.
- **Done**: `past` takes from its caller whose a refusal is. `tools/automat-memory.py` `refused` gives what each
  refused command says it refuses, the words it quotes and the options it repeats after its refusal, never the
  program's name nor the argument's; `tools/automat-repair.py` `anothers` says that a refusal is another fix's
  doing when it names a word a fix under the judged commit wrote (the lines it added, four characters or more)
  and none the judged commit wrote. The judged fix is then read by the errors alone: its own errors gone and
  another shown, it stays, and the AIs are asked for the refused command with it in place. One rule for the
  take-back (`failed_fixes`) and for the second answer tried beside a fix (`tools/automat-trial.py` `further`).
  Run on the real commit with its real proof: main's rule takes attempt 43 back, this one says "stays: its own
  proof failed further on".
- **Guard**: `tests/test_automat_repair.py`, `test_a_fix_whose_proof_failed_further_on_stays` (seven cases: the
  fix under it wrote what is refused and was never judged, or had failed further on itself; the newest's own
  error stands beside the refusal; the newest wrote the refused word itself, or changed the older word to it
  with the old one among the choices; the fix under it wrote only the program's and the argument's names; a
  word that only begins the same); `tests/test_automat_trial.py`, a trial whose log shows such a refusal;
  `tests/test_full_auto.py`, `test_the_error_signature_is_stable_across_runs` (what sixteen refusals name, and
  `past` with the caller's answer either way). The first two and the last fail on the old rule.
- **Rule**: a failure is laid on the fix that wrote what failed, not on the last one to arrive. When nothing
  says whose it is, the newest fix answers for it, as before.
- **Still open**: a refusal that quotes nothing (`expected one argument`, a missing argument) or names a word
  shorter than four characters is nobody's, so the newest fix comes out. A fix under the newest one that made
  another error than a refused command further on (a wrong value the program accepts and then fails on) is not
  told apart either: the newest fix stays there already, since that error is no refused command. What the
  wrong take-back of attempt 43 left behind, the branch without it and its record as failed, is not undone by
  this rule: it reads the fixes that are on the branch.

### 102. A check left as a comment at the end of its line counted as run (2026-12-22, PR #550, attempt 46)

- **Sign**: the round asked for the packaging error (the wheel built on the builder's newer glibc does not hold
  the tag it is given) took this answer as attempt 46: the line `if ! ... auditwheel repair --plat "$PLATFORM" \`
  of `tools/build-translate-runtime.sh` became `if ! ... # auditwheel repair (disabled to avoid glibc symbol
  errors) --plat "$PLATFORM" \`. The check of what the build made was switched off, and what followed it too:
  the line after it, once its arguments, became a command of its own that is not found, so the branch that
  stops the build was never taken. Other providers had answered the error itself in the same round (another
  tag, the functions' older versions, a compiler's option).
- **Cause**: the rule of entry 74 counts the lines that run a checking command before and after a change. It
  read a script's commands with the comments that fill a whole line taken out, and joined a line ending in `\`
  to the next before looking: the check's words after a `#` at the end of a line were still "the check, run",
  and the count had not moved. Entry 74 named this under "Still open" in the morning; the first answer to do
  it came in the afternoon.
- **Done**: `tools/fix-guard.py` `_shell_run` reads a script as the shell runs it, for this count alone: each
  line without its comment (`_uncommented`: a `#` that begins a word outside quotes, to the line's end), then
  each continued line joined, for a comment continues nothing. The marks that switch a check off, the parts
  switched off, the builder's own processor and what a script downloads or trusts are still read on every line,
  comments too: those rules refuse what a change adds, and reading more is their safe side; a check is
  counted only where it runs, which is the safe side of a rule that refuses what a change takes away.
- **Guard**: `tests/test_automat_rules.py`,
  `test_a_change_is_refused_for_what_is_dangerous_not_for_changing_a_line`, eight rows: the answer's own shape
  (the comment ending in `\`, the arguments on the next line), a check after `true #` and after `;#`, a
  whole line made a comment (each refused); a comment beside the check that still runs, a `#` inside quotes,
  `${#x}`, `$#` and an escaped quote before the check, a check written on two lines with a comment at its end
  (each accepted). The first fails on the old rule. On the real files: the answer of attempt 46 is refused
  ("a check of what the build made is taken away, auditwheel repair") and was accepted before; the link's fix
  and the second answer of that round keep their verdict, as do the 62 real answers of entry 74 (13 refused,
  49 accepted); in the repository's 24 scripts and workflows the same 21 checks are counted.
- **Rule**: a rule that refuses what a change takes away counts a thing only where it works. What a rule itself
  writes under "Still open" as "has not occurred" is the next answer's shortest way: a way through that costs
  one line to close is closed when it is seen, not when it is used.
- **Still open**: a check named in another command's text (`echo auditwheel repair`, `: auditwheel repair`, a
  quoted argument) still counts as run, and so does one that can never be reached (`if false; then ...`):
  telling them apart means reading the shell's grammar, and none occurred. A quote opened with `$'` and a
  comment inside a here-document are read as any quote and any comment. The proof on the fix's own commit and
  the reviewer of another provider still judge an answer the rule lets through; this one's proof was stopped
  with AUTOMAT before it ended, so what it would have shown is not known.

### 103. The reviewers judged a fix on a failure that was not its own (2026-12-22, PR #624, attempt 2)

- **Sign**: an update of the blocking engine made one test fail; the first fix passed the tests and was
  refused by the reviewers, with reasons; the second answered those reasons, passed the tests, and was
  refused again by two reviewers with the same words: "the reported failure is a fingerprint-config rk
  mismatch across presets, unrelated", so the change was "broader than any justified fix". No such failure
  existed. What they had been shown as the failure (kept in the artifact `ai-review-request` of the review's
  run) was a title, "A fix that passed the tests was refused", with nothing under it, and five rows headed
  "What Nothing gets worse found changed in the fingerprinting": the session's report key at each level.
- **Cause**: two things, each harmless alone. `tools/ai-review.py` showed the failure of the round that made
  the last attempt. A round started by a refusal keeps the reasons, as the plan's notes, and no failure; the
  notes are never shown to a reviewer, so only the title was left. The test that had failed, which says why
  the change exists at all, belonged to the round before. And the fingerprinting rows held every row "not
  the same", those a person accepted too: the report key is drawn anew at every start, the owner accepted its
  rows once for good, and since then the same five rows stood in every review of every fix, under a title
  that calls them a change. With a real failure beside them the reviewers passed them by (the first fix's
  review); with nothing else to read, they took them for the failure.
- **Done**: `tools/ai-review.py` `tests_run`: the failure shown is the last one the tests gave, the round of
  the newest attempt not made after a refusal (the name its commit carries, `REFUSAL` in
  `tools/automat-rules.py`, written by `tools/autofix-plan.py` `plan_refused`); the request's first line says
  so. `fingerprint_rows` leaves out a row a person accepted: main's own list is the one read, so no change
  brings it. The rows the comparison passed by itself, or found changed or worse, are shown as before.
- **Guard**: `tests/test_full_auto.py`, `test_the_reviewers_read_the_failure_the_simple_chains_run_kept`: a
  third attempt made after a refusal, whose round kept the title and the reasons; the failure of the tests is
  still the one shown, neither the title nor the reasons, and the refusal's round is not asked for.
  `tests/test_no_regression.py`, `test_the_reviewers_see_the_fingerprinting_rows`: a row a person accepted
  beside one the comparison found; only the second is shown, and nothing when the first is alone. Both fail on
  the old step. On GitHub's own data, read only: the old step gives for that commit exactly the 981 bytes the
  review's run kept; the corrected one gives the failed test, its assertion and no row.
- **Rule**: who judges a change is shown the failure the change answers, not the last thing that happened to
  the branch. What is shown under a title must be what the title says: a row that is there on every pull
  request says nothing about this one, and takes room from what does.
- **Still open**: the verdict already given on that commit was formed on the wrong failure, and its reasons
  would be the next round's "why earlier fixes were refused": it is retracted by hand once, as the wrong
  leftovers of entry 101 were (no code can tell a verdict formed on wrong evidence from another). The report
  key is still compared as a fixed value and accepted by the list at every run, so the step "Fingerprinting
  unchanged" of `tests.yml` never passes and nothing reads it any more: comparing the key by its shape in
  `tools/no-regression.py` would end both and see more (a weaker key would show); it changes the judge and
  waits for its own change. The test that failed belongs to the tests no AI may adapt: when an update changes
  what such a test holds as true (here, which rules the engine drops), the AIs can only make I.K.E. behave as
  before; whether that is wanted is the reviewers' question, and the owner's when it comes back.

### 104. Nobody measured what a fix of the lists' rewriting drops, so its reviewers could only guess (2026-12-22, PR #624)

- **Sign**: the new version of the blocking engine reads the lists' pop-up rules, which the old one refused.
  I.K.E. never names a request as a pop-up, so it has never applied them; one of AUTOMAT's judge tests, which no
  AI may adapt, holds that such a rule is not read with its meaning, and failed. The AIs' fix made I.K.E.'s own
  rewriting of the lists drop the rules whose options begin with that word. Every check passed. The reviewers
  refused it three times, the last with the right failure before them (entry 103): "it comments out blocking
  rules: a weakening". The plan started the next round on those reasons, and would have gone on.
- **Cause**: whether a rule the change drops was applied before is a fact, and nothing measured it. The
  comparison of the lists in the candidate's engine with main's counted the share of rules the *engine* does not
  read, on the list before I.K.E.'s rewriting: on that commit it said "EasyList: unread 0.0% (main's engine
  3.3%)" while the rewriting dropped about as many. So a reviewer who read "these rules are now comments" had
  no way to know that main's engine had never read them, and the instruction "when in doubt, reject" did the
  rest. The same blindness cut the other way: a fix that dropped in the rewriting rules main *does* apply would
  have passed that comparison too. And what the checks did measure on the commit never reached the reviewers,
  but for the fingerprinting rows.
- **Done**: `tools/check-components.py` `not_applied`: for each default list, the rules I.K.E. does not apply as
  the list writes them, its own rewriting counted (what `sanitize` does not pass on as written, and what the
  engine does not read of the rest), with the text the run read. `tools/filter-lists.py` `compare`: a rule main
  applies that the candidate does not is a failure, whoever drops it; a list whose text changed between the two
  readings, or a run that could not load the rewriting, is not verified (never passed). So that the text does
  not change, the job reads every list once (`--lists-kept`): the second engine reads what the first read.
  `tests.yml` keeps the
  comparison with the job's results, and `tools/ai-review.py` `measured` gives the reviewers, after the failure,
  what the checks measured on the commit against main: the lists rule by rule, "Nothing gets worse" by what it
  compares, the fingerprinting rows. Their instructions say what it is: a rule, a request or a value it shows
  lost is a reject; a rule the change drops that main did not apply either is no weakening; it measures nothing
  else. And the owner's rule of the same day ("automat deve mostrarlo sempre ai revisori"): what the authors of
  the updated component changed in its new version, which the AIs that write a fix have read since 2026-12-03
  (`tools/upstream-diff.py`), is shown to those that judge it too (`upstream_shown`, from the description the
  round kept). The fix's authors had read "Support $popup as a distinct request type"; its judges had not.
- **Guard**: `tests/test_full_chain.py`, `test_the_filter_lists_are_compared_with_mains_engine_on_the_commit`:
  four changes rule by rule (the same rules or fewer not applied: passed; one or two rules main applies lost:
  failed, and named), a list that changed between the readings and a report without rules (not verified), and
  the workflow's line. `tests/test_components.py`,
  `test_the_rules_ike_does_not_apply_count_its_own_rewriting`: five rewritings (none, a rule made a comment, a
  rule rewritten, a rule the engine does not read, both), comments and the engine's own cut of a long rule;
  with the built engine, the real report's rows. `tests/test_no_regression.py`,
  `test_the_reviewers_see_what_the_checks_measured_on_the_commit`; `tests/test_full_auto.py`,
  `test_the_reviewers_read_the_failure_the_simple_chains_run_kept`: the authors' notes after the failure, their
  start only, without the words said to the fix's author. On today's EasyList (84,211 rules), with the
  two engines built here and each side's own rewriting: main does not apply 2,774 rules, 2,767 of them pop-up
  rules; the candidate with the AIs' fix does not apply 2,767 and loses none ("every rule main applies is
  applied here"); a made-up fix that also drops the rules with `third-party` loses 1,804 and fails, where the
  engine's share still said 0.0%. The whole step as the job runs it, on the twelve default lists of that day:
  passed, a line a list, and what the reviewers read still holds the failed test's assertion.
- **Rule**: a judge who cannot know a fact will decide by caution, and caution refuses a good fix as readily as
  a bad one. What can be measured is measured by the automation and given to whoever judges; what is left to
  judgement is only what no measure says.
- **Still open**: the reviewers may refuse again, and the measure does not overrule them: it is what they read,
  not a verdict. What the authors changed is known only where `tools/upstream-diff.py` reads it: not for GitHub's
  machine and the workflows' tools, nor for the translation runtime's parts. "Applied" is what I.K.E. gives its
  engine and the engine reads: a rule the engine reads and
  I.K.E. never asks about (a pop-up rule in the new engine, with no fix) counts as applied; the judge test of
  the lists is what catches that. The rule-by-rule reading runs where the lists' comparison runs: on the
  automation's branches that change the engine or the adapter. When an update makes a judge test's own data
  outdated, and not, as here, I.K.E.'s behaviour unproven, no AI can follow it: that case has not occurred.

## Prepared responses (what Claude does, in order)

| Situation | First step | Never |
|---|---|---|
| All candidates red on the same step | fix the step on its own branch, merge it, update the candidates | re-run, or change the candidates |
| One candidate red after `main` moved | update its branch | re-run its failed jobs |
| A test red at one hour or in one shard | fix the test (fixed clock, nothing left behind) | mark it flaky and move on |
| "Nothing gets worse" red on a change that cannot cause it | compare the protection files with `main`, then the measure | allowlist the values |
| The same kind of failure comes back to the AIs every day with no fix | check that it can be fixed in the files they may change; if not, take it from them (`ENGINE_LIMITS`, the playbook) | let it retry for days |
| AI work asked nobody | read the "fix" job's "Reserve:" lines; the provider's own words are there | turn on a paid plan or change a privacy setting (the owner's decision) |
