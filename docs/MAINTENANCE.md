# Automatic maintenance

GitHub Actions keeps I.K.E. up to date and prepares the fixes. Since
2026-11-22 (the owner's decisions) no AI agent merges into `main` and no agent
merges its own work. The automation's own pull requests (a candidate per
component, an automatic fix, a security fix, a builder's repair) are
merged by the workflow's own code read from `main` only when they are **fully
verified** ("The verified merge", below). Since AUTOMAT (the owner's name for
this whole system, and the owner's third decision of 2026-11-22: see "AUTOMAT:
the full automation") anything less is tried again by itself, never left for
a person and never closed; the owner's only step is the signature. Claude merges the pull requests the owner asked
for once every check is green; ChatGPT's and people's pull requests wait for
the owner's order (CLAUDE.md). The owner alone **signs and publishes** (one
command on the owner's computer, in the issue GitHub mails when a release is
ready, [UPDATES.md](UPDATES.md)). No workflow releases or signs anything, and
no workflow pushes to `main` (the verified merge is a merge of a pull request).

## The whole chain

Every external component I.K.E. can update goes through the same chain by
itself; the owner only signs.

1. **Detected.** Every day `tools/check-components.py` (the bundled
   components, the engine's crates, the test packages), `tools/ci-pins.py`
   (the workflows' pins), `tools/pkgbuild-sync.py` (what the code needs from
   the PKGBUILD), `tools/inventory.py` (every external component, a new one
   included) and the Arch check (the whole dependency closure of I.K.E.'s Arch
   packages) find what is new; `tools/maintenance-ledger.py` keeps one entry
   per update in the issue "Maintenance ledger".
2. **An isolated candidate.** `daily-maintenance.yml` makes one candidate per
   component, or small coherent group, on its own branch
   `automation/update/<id>` made from `main` (`tools/update-candidates.py`),
   with no credentials while the code of others runs, and opens its draft pull
   request. Candidates that change the same file go one at a time; an open
   one is rebuilt and pushed only when it differs. A builder that refuses a
   new upstream version goes to the builders' path instead
   (`automation/builder/<id>`). An Arch package changed in the closure starts
   `arch.yml` on `main`; Arch's next packages are tried once a week
   (`arch-testing.yml`), and also on the day a package of the closure enters
   Arch's `[testing]` (`daily-check.yml`, job `start-arch-testing`).
3. **Integrated.** The candidate's own commit (`update: <id> <from> -> <to>
   (no AI)`, `ci: ...`, `pkgbuild: ...`) changes only that component's files,
   the licences and, when it ships, the version (raised when `main`'s is
   published, with its CHANGELOG line).
4. **Tested, Arch included.** `tests.yml` (lint, the whole suite, the Rust
   tests, the licences, no tests lost, the package, the
   installed package, for a new engine the default filter lists in that
   engine against `main`'s, and "Nothing gets worse": blocking,
   fingerprinting surface, network and security settings measured against
   `main`'s, below), `security.yml` (the sandbox, the RustSec
   advisories) and `arch.yml` (Arch Linux's own packages) on its commit.
5. **Fixed by an AI when they fail, on that branch only.** `autofix.yml`
   fixes the candidate's own branch under AUTOMAT's rules
   (`tools/automat-rules.py`), a fresh run per attempt starting with the
   next free provider, up to `FIX_ATTEMPTS` (`tools/ai-providers.py`), the
   tests again after each. On a candidate of the engine (adblock, pyo3, a
   major crate) the AI may adapt I.K.E.'s wrapper; on a builder's branch it
   repairs the builder ("An update found is integrated", below). An AI never
   edits a workflow: what
   it wanted there is a written proposal for a person. The cap is per day:
   when today's attempts are used up the branch stays open, the ledger says
   "retrying" and the next day it goes on (AUTOMAT).
6. **Merged by itself** when everything is green and verified
   (`tools/automerge.py`, `automerge.yml`, read from `main`). Several
   candidates go into the same unpublished version; one that is behind
   `main` is refreshed first (`main` merged into its branch, its tests
   again), and after every merge the others are judged again, so they all
   converge into `main` one after another ("The verified merge", below).
7. **The owner signs.** `release-ready.yml` mails the owner the command that
   signs and publishes the new version; every user then gets it by itself.

## AUTOMAT: the full automation

**AUTOMAT** is the owner's name for the whole automatic maintenance described
in this document. The owner's decisions of 2026-11-22, in the owner's words:
"intervento umano limitato solo alla firma. ike deve cercarsi gli
aggiornamenti installarli testarli e correggerli da solo su github. 100%
lavoro in team di ia", and "niente annullamenti automatici, l'automazione deve
essere in grado di riparare tutto, anche se comporta molti tentativi... niente
deve rimanere indietro". So: every update and every AI fix reaches `main` by
itself when it is verified; what is not verified yet stays open and is tried
again; the owner only signs, and the signing notice says what the signature
covers. Where an older paragraph below still says "waits for a person" or
"needs-person", this section is the rule.

**An update found is integrated** (the owner, 2026-12-07: "Quando Automat
trova degli aggiornamenti devono essere integrati nel browser. Punto. Non ci
devono essere regole che lo impediscono e solo nel caso non si integrino e
dopo i test ci siano degli errori, le AI devono intervenire", and "deve
riprovare tutti i giorni finché non lo trova, deve essere tutto automatico,
non si deve arrendere"). No rule keeps an update out, and nothing ends in "a
person looks", a cap or a skip for good; what the update breaks goes to
AUTOMAT's simple chain and is tried again every day:

- a builder that refuses a new upstream version, **any builder** (uBlock
  Origin's scriptlets, Dark Reader's lists, KDE's Breeze icons), is repaired
  by the simple chain on `automation/builder/<id>`: a Python builder as one of
  AUTOMAT's own tools (rule 7), uBlock Origin's Node builder under
  `tools/builder-anchor.py` (the danger checks, its import of the upstream
  library included; no longer the library's path only, which no real
  restructuring upstream could pass);
- an error of a check itself (any exception but the network's, a traceback in
  `tools/`) fails the daily component check, so that the simple chain repairs
  AUTOMAT's own tool; a network error stays "source unreachable", tried again
  tomorrow (`tools/check-components.py` `failed_check`);
- a change of any size is reviewed, in parts under what a free model reads
  whole (`tools/ai-review.py` `parts_of`), approved only when every part is;
- an update of the CI or the tools (class 3) never waits for a release's
  signature, a person's step; it still waits for real updates pending
  (`tools/ai-quota.py` `paused`);
- the providers are checked every day (`health.yml`), so that one marked
  unavailable is asked again the next day, never a week later;
- a candidate that cannot be pushed (a pin of the workflows without
  `IKE_WORKFLOW_TOKEN` included) fails its job, which the next daily run
  repeats and the automation's health sees, never a silent drop.

**Two tiers** (`tools/fix-guard.py`, `tier()`; since 2026-12-07 tier B is what `tools/automat-rules.py
allowed_path` refuses, one list, so the engine's sandbox and start, repaired by the AIs since 2026-12-03,
are no longer in it):

| Tier | Files | An AI |
|---|---|---|
| B | the workflows (`.github/`), the tests, every tool (`tools/`: the guard, the merge, the reviewers, the plan, "Nothing gets worse"), the signing and update channel (`ike/updater.py`, `ike/__init__.py`, `ike/extensions.py`), the translation engine's sandbox and the checks of what it downloads (`ike/translateworker.py`, `ike/translatemodels.py`, `ike/translatehw.py`, `ike/resources/translate-catalog.json`), the package recipe, what comes from others or is generated (Dark Reader, uBlock Origin's scriptlets, Brave's debounce list `ike/resources/brave-debounce.json`, the icon sets, the Cargo files, `vendor/`), YouTube's ad blocking (`videoads.js`, `videorelay.js`, `mediahook.js`, `Scriptlets.host_scripts`), and any file the guard does not know | never changes them. An update that needs one stays open as "retrying" with a note; the deterministic tools (the CI pins, the builders' re-anchoring rule) keep their own paths. |
| A | I.K.E.'s ad-blocking adapter (`ike/blocker.py`, `ike/scriptlets.py`, `ike-adblock/src/*.rs`, `vendor/adblock/__init__.py`), the modules that decide the user's safety (`PROTECTED_PY`: shields, passwords, webview, config, DoH, the translation bridge, and since 1.2.0 the revoked certificates, I.K.E.'s own downloads and the encrypted sync file...), I.K.E.'s own page scripts (`fingerprint.js`, `translate.js` and the others), the look-alike table, a new entry of `components.json` | may fix them; the fix merges by itself only with everything below |
| (none) | the other modules under `ike/` (the sandbox and start included), `ike_boot.py`, `launcher/` and `docs/` | AUTOMAT's simple rules |

**One rule set** (a program, not an AI). On 2026-12-07 the old chain's rules were removed (the owner:
"semplificare Automat, meno regole e più efficienza"): the checker `tools/check-autofix-patch.py` with its
modes (`--auto`, `--security`, `--lists`, `--builder`, `--allow-adblock`), and the static guard's own rules
(`fix-guard.file_problems`: additive only, no entry leaving a table, no new way out of old code, no old name
bound again, and the twelve rounds of rules on the page scripts' syntax trees). No workflow had run them since
AUTOMAT's simple chain took every fix (2026-12-03). One rule set remains, the same at the fix's quick check, in
its round and at the merge:

1. *What may change* (`tools/automat-rules.py check()`): I.K.E.'s own code only, never tier B (the
   workflows, the tests, the tools but as its rule 7 says, never the ones of `OWN_NEVER`, the signing and
   update channel, what comes from others); the builder of uBlock Origin's scriptlets with nothing dangerous; a
   test an update's branch adapts, or one GitHub's machines are proven to have broken, never weakened (rules 6
   and 9, `weakened()`); a plain patch (no file renamed,
   removed or named oddly, nothing binary, no key).
2. *Nothing dangerous* (`tools/fix-guard.py danger_problems`): nothing new that reaches the network, the
   system, files or other code (Python by its imports and calls, page scripts and Rust by their new lines),
   no new address or host, no weak randomness, and the look-alike table only grows. Lines of protected code
   may change (the owner, 2026-12-02).
3. *At the merge* (`tools/automerge.py`): the same on the AI's whole change on the branch
   (`simple_requirements`), and for the wrapper's Rust an AI adapts where an update changed it too
   (`wrapper_problem`) an existing file only, nothing dangerous. Since 2026-12-07 `tools/automat-rules.py` is
   the one list of what an AI may change: the merge's own list (`FORBIDDEN_FILES`, which also refused a test
   adapted to an update), the static guard's second map of tier B and the context's list of hidden files were
   removed; tier B (the reserved files the signing notice lists first) and the files never shown to an AI
   (`tools/autofix-context.py never_changed`) are read from `allowed_path`. The proofs of what judges the AIs
   are never adapted (`JUDGE_TESTS`). A Rust `panic!`, `println!`, `todo!` or `#[cfg]` is no danger any more:
   it reaches nothing, and a panic is a crash the tests catch (the shipped engine and the one the tests load
   are the same `cargo build --release`).

No limit of size, for any correction (the owner, 2026-12-05). The parser of page scripts
(`tools/js-parse.py`) and the users' configurations (`tools/env-axes.py`) stay for "Nothing gets worse":
`fix-guard.axis_literals` reads the values a change's new conditions compare a configuration with, and the
probe measures sessions at them and beside them.

What it does not prove: a fix can still weaken a protection by changing or adding code (a condition true too
often, a new entry in a list of exceptions). That is what "Nothing gets worse", the whole suite and the
reviewers are for.

**One independent AI reviewer** (`tools/ai-review.py`, `ai-review.yml`; two until the old chain's mode, with
ChatGPT's and the recipes' commits, was removed on 2026-12-07: what follows of two reviewers is its history).
When every other condition holds on a commit, `tools/automerge.py` starts the
review. Two free providers other than the one that wrote the fix (the
`Author:` line the guard job writes into the `autofix:` commit), different
from each other, first those that wrote nothing on the branch, get only the
diff of the files the AI changed and the failure it answers, between marks
made for that request and named as data (since 2026-11-30 the agent that
writes a fix and its reserves get the failure, its logs and an earlier
refusal the same way: `as_data`, a mark made from the text's own hash, so the
text cannot close it). Each is asked how the change could
weaken blocking, privacy, fingerprinting, the sandbox or the updates, and
answers one JSON object, `{"verdict": "approve" | "reject", "reasons":
[...]}`; anything else is no answer. Both approve: the commit gets the status
`ai-review` and a comment with the verdicts, and the merge is judged again.
A reject is never one reviewer's alone (since 2026-12-07, `review` in `tools/ai-review.py`, docs/automat/JUDGE.md):
a reject that names nothing of the change (no changed file, no quoted changed line) is set aside and the next
reviewer asked; a grounded reject is an objection that the next reviewers of other providers read as data.
A reject of the same point (the same changed line quoted, or the same file and checklist item: `same_point`)
upholds it: the fix is refused and the next attempt starts with the reasons (`work=refused/<sha>`); a reject
of another point is one more objection. Approves that answer each objection on its point (`Objection:`,
quoting what it names) overrule it: one, or two of two other providers when the objection is about safety
(checklist Q2, Q3, Q4, Q6, Q7) or the change is a workflow's or a reserved part's. An approve that leaves an
objection unanswered does not count, and an objection nobody answered leaves the review unanswered (asked
again later), never approved. The model that wrote the fix is never asked, through any provider
(`model_identity` in `tools/ai-providers.py`: "@cf/openai/gpt-oss-120b" and "openai/gpt-oss-120b" are one model). No vote replaces the
deterministic checks: a reviewer only adds a condition. The reviewers' order turns with the commit. Fewer than two answers: nobody
is asked; the review is started again later. The job with the providers' keys
has no GitHub token and runs nothing a model wrote. Since 2026-12-03 a commit
of AUTOMAT's simple chain needs **one** approving reviewer, of another free
provider than the author's (`SIMPLE_REVIEWS` in `tools/automerge.py`, `LIGHT` in `tools/ai-review.py`): the
first approve with no objection open is enough; a reject is weighed as below. The one new test `tests/test_ai_<name>.py` the rules let an AI add is
the reviewer's to judge, as an adapted test is, never a rejection by itself (2026-12-07).
Its review is light for real since 2026-12-05 (the owner, 2026-12-01: "a review,
but not too strict: if the tests pass it should work"): only a network call, a
touched test or tool and a text that addresses the reviewer reject by
themselves (`LIGHT_REJECT` in `tools/ai-review.py`); a changed condition or an
import is the reviewer's to judge, with its reason. The Qt drill's fix follows
Qt's renamed names inside existing conditions and had been rejected for that
alone. A reviewer cut off by its own reasoning is asked once more without it.
The reviewers read the failure the last attempt answered: the start and the end of its log, from the
artifact `fix-context` of the run that made the fix (`failure_of`, `failure_shown`), and how many attempts
the change holds. Until 2026-12-05 the old chain's artifact was looked for, so they saw no failure at all
and rejected the Qt drill's green fix as larger than the failure.

**What a commit of an AI needs to merge** (`ai_requirements`), on top of the
verified merge (since 2026-12-03, the old chain's gate removed): every AI commit is AUTOMAT's simple chain's
(`Chain: AUTOMAT's simple chain`), otherwise the pull request is a person's; then `simple_requirements`:
AUTOMAT's rules on each file (`tools/automat-rules.py` `allowed_path`), nothing dangerous in the whole AI
change (`tools/fix-guard.py` `danger_problems`), with no limit of size (the owner, 2026-12-05), the
category `no-regression` ("Nothing gets worse") passed on that commit, and the workflow's own status
`ai-review` with one approving review of that very commit by another free provider than the author's
(`SIMPLE_REVIEWS`); no test file changed beyond what the rules allow.

**Nothing waits for a person, nothing is closed.** Each former "person" path
and what happens now:

| Before | Now |
|---|---|
| An AI fix of protected code (`ike/blocker.py`, `ike/scriptlets.py`, the safety modules, page scripts) | merges by itself under AUTOMAT's simple rules, `no-regression` and the AI review |
| A filter lists' fix | the same; the recorded rules the workflow adds are not a test change |
| The attempts of a fix | no cap a day since 2026-12-03 (the owner: find the updates, test them, isolate the errors, the AIs repair them): the free providers' quotas (`tools/ai-quota.py`) and AUTOMAT's memory of what was tried are the only limits; nothing is closed, no issue |
| The AI could not, or a check refused its change ("ATTENZIONE..." issue) | the same daily retry; no issue |
| No free provider five times | still retried every day, with no cap; one informational note after `RETRY_NOTE_TRIES` |
| A fix refused by the merge's rules or by the reviewers | the automatic fix again with the reasons (`refused/<sha>`) |
| A refresh conflict beyond CHANGELOG and version | a candidate per component is rebuilt from `main` by the daily maintenance; on any other branch `main` is merged in with the files in conflict taken from `main` ("conflicts as main's"), its tests run again and the automatic fix goes on |
| A second version raise, a CHANGELOG heading of another version | `main` merged in with "version as main's": the version files are `main`'s, the candidate's lines move under `main`'s unpublished version |
| `main`'s version published and the branch does not raise it | a candidate the daily maintenance makes is made again (it raises the version); any other branch (the fix of `main`, a security update, a builder, Arch's testing) gets `main` merged in with "version raised": the version past `main`'s, as `tools/prepare-maintenance.py` raises it, the branch's lines under it, no AI (2026-12-07: the refusal went to the AIs, which may never change the version, round after round) |
| Checks passed but a category not verified, or a check that did not pass | the daily check starts its Tests, Security and Arch Linux again, once (not while its AUTOMAT fix ran in the last 24 hours: that round runs them); the same verdict after that rerun, or a required test skipped (which a rerun does not change), goes to the automatic fix (`refused/<sha>`), retried every day until it passes (2026-12-07, the owner: an update AUTOMAT finds is integrated, and the AIs step in when its tests show errors) |
| An update that renames or removes a file | merged as any change when the file, before and after, is one of the component's own files (its candidate's `files`, `tools/update-candidates.py` and `components.json`) or a security update's (`UPDATE_COMMITS`), and the licence files (`tools/automerge.py update_files`); anywhere else the candidate is made again from `main` (2026-12-07) |
| A file rule refusing an update's own commit on a branch nothing rebuilds (a security update) | the automatic fix tries from the reason, every day (2026-12-07) |
| A builder that refused, a pin of the workflows that fails its tests, a dependency used but not declared | "retrying": the builder's repair every day, the next release of the pin, the PKGBUILD's candidate; no AI touches a workflow |
| A lists finding no AI may fix (the engine itself) | as today the engine drops the rule; "retrying", it goes with a new engine |
| A security fix that still fails | "retrying": the owner is told, and the automatic fix tries again every day under the security rules |
| An advisory with a fixed version that `cargo update` cannot take, or that the update did not clear | its requirement raised in `Cargo.toml`, then the AI fix on its branch, every day until it is fixed (2026-12-07; it was blocked, "the owner decides") |
| A filter lists' finding about YouTube or uBlock Origin's own resources | "retrying", as every other finding (2026-12-07); the AIs fix it under AUTOMAT's rules |
| An advisory with no fixed version upstream | blocked and the owner told: there is nothing to install |
| A failure of GitHub, a setting or a workflow | unchanged: an issue; the same job failing twice in a row in its own step (a package or a command not found, an action's input): an AI fix of that workflow under rule 10 (2026-12-07) |

**Nothing gives up, and nothing waits for a person** (the owner, 2026-12-07: "Quando Automat trova degli
aggiornamenti devono essere integrati nel browser. Punto."; "deve riprovare tutti i giorni finché non lo trova,
deve essere tutto automatico, non si deve arrendere"). No plan of `tools/autofix-plan.py` ends with "a person
looks"; what the update itself may have broken goes to an AI fix, retried every day:

| What failed | What happens (2026-12-07) |
|---|---|
| A step of GitHub's or the runner's, Arch's packages, the engine's crates' download, the gate of the tests alone (a part cancelled or out of time, results missing), git not reaching GitHub in the tests' bookkeeping | the run once more (`not_the_code_yet`); on a candidate's branch (`automation/update/*`, `automation/builder/*`) once more again, then an AI fix on that branch, as the update may be what broke pip, pacman or a download; on `main` an informational issue, and its next run tries again |
| A daily workflow's job (a candidate per component not made or published, the maintenance's engine step, the filter lists' check, the components issue) | its next daily run makes it again (`retry`, a newer run counts instead); the same jobs failing in the run before too is an AI fix of `main` where the log shows code to fix: a traceback in one of AUTOMAT's own tools or a script one of them ran (rule 7 of `tools/automat-rules.py`, never `OWN_NEVER`: `own_tools_at_fault`) or the engine's wrapper not compiling (`repeat_fix`) |
| The failed run's logs cannot be read | read again tomorrow (`retry`: the ledger starts the plan again), never a fix that guesses |
| A job of "Security" no rule names | the simple chain's AI fix on that branch (on `main` on `automation/update/security-<job>`); only an advisory with no fixed version anywhere stays blocked |
| A test that fails on Arch Linux and passes when run again on the simple chain's machine | not flaky: an incompatibility with Arch, given to the AIs as Arch's log says it (`tools/automat-fix.py`) |
| A test that fails again in the full run after the plan's own run again (`- Run attempt: 2` or more in the failure) and passes alone on the simple chain's machine | not flaky: a failure only the full run shows, given to the AIs with the full run's log (`tools/automat-fix.py`, 2026-12-07) |
| A round of the simple chain stopped short of a fix: the branch not brought up to date with `main`, the failed run not started again, the answer refused by the last check of AUTOMAT's rules | the next round waits (`automat-waiting`) and starts again within the hour, in any round |

The maintenance ledger shows these as **retrying** (with the number of tries
or days); `tools/automerge.py --daily` (job `judge-again` of the daily check)
judges every open pull request of the automation again once a day and starts
what its last verdict left for the next day. The comment on a pull request
that is not merged is informational and asks nothing.

**AUTOMAT's memory of attempts** (`tools/automat-memory.py`). One record per
attempt, written only by the workflow's own code (job `remember` of
`autofix.yml`, no AI, no secret), never by an AI: the provider and model, the
files touched, what its patch adds and a short summary of the approach, how
it ended (its tests
failed with which error, the guard refused with which rule, the reviewers or
the merge refused with which reasons, merged), the date and the attempt. The
key is the component (its branch) and the **error signature**: a hash of the
failing test names and the top error lines with numbers, paths, addresses and
commits taken out, so the same error has the same signature in another run. A
merged fix is recorded as what solved that signature. Stored as
`memory.json` on the data branch `automat/memory` (never merged into `main`;
chosen over a section of the ledger issue, whose body is near GitHub's limit
and rewritten daily); bounded: 100 records per key, 3 solved hints per
signature, 300 keys, 512 KB, the oldest dropped. Before each attempt the plan
adds to the failure description, in a fence marked as data that may hold
text from untrusted sources, at most 1,500 words: what was already tried for
this error and failed (not to be repeated) and what solved a similar one.
A failed attempt is one short line, the newest first, about forty of them in
those words (since 2026-12-05; twenty before): who answered, the files, the
first words of what the patch added (the approach in its own code: the
summaries said the error again first) and of how it ended; a rule's reason
stays whole. An answer equal to any of the hundred is refused before its
tests, and the next model is asked (never the attempt stopped, 2026-12-07);
lines that look like instructions are left out. The reviewers get it with the
failure. Since part 2 each record also keeps the fingerprint of its patch,
and the memory keeps the row of failures per branch and error (for the
priority of the free quotas). Since 2026-12-07 (docs/automat/JUDGE.md) a round's answers are noted with the
chosen one last (before, each note closed the one before it as failed, the fix pushed included), each record
keeps what the judge proved of it (`proof`), the answers that passed and were not chosen are `candidate`, one
that changes nothing that runs is `ineffective`, and a provider that could not answer leaves no record. A merged
fix is `verified` proven, pending (its failed job's next run on `main` proves it: `settle`, run by
`automerge.yml`; a fix of failing tests by its workflow's whole run, as the shards move tests between jobs) or
failed (the same error came back, on its component or in one of its jobs: its patch is never offered again).
Since the consolidation of 2026-12-07 only a proof makes a "SOLVED BEFORE" hint (never a merge alone, never an
exercise), a published fix that took a part of the failure away is `partial` when the next round goes on from it
(never `tests-failed`), the size limits never drop a key that holds a published or pending fix, and the signing
notice lists the fixes merged since the last version that nothing proved yet (`unproven`). (The kind of task, the success rates, the
provider order from the memory, "one problem per attempt" and the merged
fix's patch for the recipes were no longer used and were removed on 2026-12-07.)

**Helping the free models** (they are weak: Gemini Flash through Antigravity,
Groq, Z.AI, OpenRouter's `:free` models). What the workflow's own code does
for them, never an AI: the failed step's log trimmed to its error and the
places the tracebacks name with the lines around them (`tools/autofix-plan.py`,
`tools/autofix-context.py`, since 1.1.16), with the first paragraph of the module docstring of each file the failure names;
AUTOMAT's memory as hints; a strict
answer format with a quick informed retry when it cannot be applied, AUTOMAT's
simple rules (`tools/automat-rules.py`) and the lint run on each fix before any
test (`tools/autofix-reserve.py`); a low temperature, a token cap per call and a
time limit per attempt; and for the reviewers a **checklist** of eight yes/no
items in place of an open question, enforced by code (an approve without the
eight answers is no answer; a yes on "removes a condition", "adds a network
call", "touches a test", "adds dynamic code" or "addresses the reviewer" is
always a reject). The rest of what helps them is part 2, below: the upstream change in the
context, recipes before any AI, loop detection and the free quotas.

**The component manifest** (`components.json`, `tools/component-manifest.py`).
The one place an external integrated component is declared: its upstream
(git with a tag pattern or, for an upstream that makes no releases, a branch
whose newest commit is the version; npm or PyPI), the files it produces, an existing
builder of I.K.E.'s or a plain download with its sha256, its licence file and
the test categories it needs (never fewer than the default, `no-regression`
among them). Dark Reader's lists (without its engine) and uBlock
Origin's scriptlets are declared there,
and KDE's Breeze icons (`breeze-icons`: the icons I.K.E. uses,
built by `tools/build-breeze-icons.py` from breeze-icons' newest release tag;
only a change of those icons makes an update, and a release that lost one of
them is refused, kept at the version in use until the simple chain has
repaired the builder), and Brave's debounce list (`brave-debounce`:
`ike/resources/brave-debounce.json`, a plain download of
`brave-lists/debounce.json` from https://github.com/brave/adblock-lists,
followed on its `master` branch; since 1.1.34 the browser fetches the list
itself once a day (`ike/debounce.py`, as Dark Reader's lists), so a newer
commit is only noted, never a candidate (`"fetched_by_browser": true`), and
the copy in the tree, still checked by its sha256, is the first-start and
offline fallback); `tools/update-candidates.py` and `tools/check-components.py`
read it, so a new entry gets its candidate `automation/update/<id>` and the
whole chain with no change of code. A plain download is made only when the entry's own
version, downloaded again, gives exactly the file the repository has; hosts
are limited to GitHub, npm, PyPI and crates.io over HTTPS. **The inventory
guard** (`tests/test_inventory_guard.py`) fails when a file that looks like
it comes from upstream (a vendored folder, anything under `ike/resources/`
that is not one of I.K.E.'s own resources, `OWN_RESOURCES` in
`tools/inventory.py`, a licence header, minified code) has no entry, with
the entry to add in its message, or when a record of the inventory has no
update path. The automatic fix may add that missing entry (rule 7 above).

**The owner's token, needed once.** `main`'s protection requires the check
`tests` of the pull request itself. A push or a pull request made with the
workflow's own token starts no workflow: its `pull_request` runs wait for an
approval forever, and the runs the automation dispatches are not taken for
the required check (PRs #107 to #110: "Required status check "tests" is
expected", HTTP 405). So **the repository secret `IKE_WORKFLOW_TOKEN` is
required for AUTOMAT to be 100% unattended**: a fine-grained token of the
owner's, for this repository only, with Contents, Pull requests and Workflows
read and write. When it is set, the candidates' pushes and pull requests
(`daily-maintenance.yml`), the automatic fix's (`autofix.yml`, job publish)
and the refresh (`tools/automerge.py`) use it, so the pull request's own
Tests, Security and Arch Linux start and the dispatched runs are not needed;
a verified pull request that only has dispatched runs is closed and opened
again with it, which starts them. It is only in those steps: no AI ever sees
it, and the automatic fix's push checks once more that nothing under
`.github/` changes. Without it nothing crashes and nothing is weakened: the
verified candidate is "retrying", the owner gets one note that says how to
make the token, and it merges by itself once the token exists. A fine-grained token
expires: the weekly check (`health.yml`, `tools/automation-health.py` `token_problem`)
reads GitHub's header `GitHub-Authentication-Token-Expiration` and opens the issue "Automation
health" 21 days before the date, or at once when GitHub refuses the token (2026-11-25); since 2026-12-07
the token is read every day and the daily maintenance ledger says when its refusal stops AUTOMAT. Branch
protection is never changed, no check is faked, no run is approved by API.

**The informed signature** (`tools/release-notice.py`, `release-ready.yml`).
The notice lists every change merged since the last published version:
first, marked, the ones that touch reserved files (tier B: never an AI's),
each with its diff link; then each AI change
of protected code with its files, a one-line summary, the AI reviewer's
verdict and the result of "Nothing gets worse"; the other changes; and what
is still being retried or blocked; and the use of each provider's free quota
and which providers said it is over. What could not be read is said as not read.

**The traffic light** (`tools/sign-light.py`; the owner's security plan,
point 1, 2026-11-30). A diff is not something to judge at signing time, so the notice starts by
deciding, from programs and never from an AI, comparing `main` with
the last published release:

- 🔴 **do not sign**: a new host in what I.K.E. ships (its code, page
  scripts, start, launcher, package); a new download from outside (a new
  component or a new place one comes from in `components.json`, an address in
  the `PKGBUILD`, a new Rust library or one from a git repository); key,
  password or signing code touched (`SIGNING` in the tool: the update channel
  and its key, the start's choice of the signed update, the extensions'
  signature, the password manager, `publish.py`, `make-release.py`,
  `release-gate.py`, any key file). The title, which is the mail's
  subject, says it in capitals after a red dot ("🔴 NON FIRMARE LA 1.1.38:
  ..."), and the notice opens with GitHub's red Caution box. When a merge turns
  a notice red, a comment mails it.
- 🟡 **look first**: reserved files (tier B) with each pull request, who asked
  (a line `Chiesto da: ...` of its description, else "non scritto") and when;
  the `PKGBUILD` or `ike/__init__.py` changed beyond the version number;
  anything that could not be read (a light is never green by default).
- 🟢 **sign without worry**: none of the above.

The rule for signing: a red, or a yellow the owner does not remember asking
for, means do not sign. A security finding with no safe fix (the automatic
fix's issue) has the same red: "🔴 SICUREZZA: ..." and the Caution box.
Limits: the hosts are found as addresses written in the code (a host put
together at run time is found by "Nothing gets worse" on each pull request,
which sees what I.K.E. contacts by itself). Protections are not measured again
against the release (the owner's choice of 2026-12-01: no second, heavy
measure): every pull request already passed "Nothing gets worse" against
`main`, and what it accepted by evidence is listed in the notice.

**Residual risks, said plainly.** The reviewers are free models reading
text an AI wrote: a fix that addresses them is one more reason to reject, the
answer must be strict JSON, and they are never the last check, but they can
be wrong. The static guard is strict about what is removed and cannot judge
what is added. "Nothing gets worse" compares what it measures. Free quotas
run out: then nothing merges, and the retry comes the next day. The owner's
token has more rights than the workflow's own; it is used only by steps with
no AI. Part 2 adds its own: the limits of the free quotas are careful guesses
until a person checks them (the live headers correct them, but a provider
that sends none is only counted); a recipe's rename is a
program's guess, kept only when every check passes. (ChatGPT's adoption into
the chain and tier B behind a switch were removed on 2026-12-03: ChatGPT's pull
request is a person's and waits for the owner's order, and tier B is never an
AI's.)

### AUTOMAT, part 2 (2026-11-23)

What the first part left unbuilt. No repository variable steers it. (The owner's two switches of the old
chain, for ChatGPT's adoption and for tier B in its narrowest form, were removed with that chain on 2026-12-03,
together with `tools/tier-b.py`.)

The notice "DEVI AIUTARCI CON CHATGPT" (a ready message to paste into ChatGPT, opened after several failed
attempts in a row on one error, with its variable `AUTOMAT_CHATGPT_AFTER`, `tools/automat-help.py` and
`automat-help.yml`) was removed on 2026-12-07 by the owner's decision: AUTOMAT no longer asks for ChatGPT's
intervention, it keeps retrying. The issue "ATTENZIONE..." stays for what no AI may fix (GitHub, a setting, a
workflow, a security finding with no safe fix).

**The free quotas: ask, and believe the provider's answer** (`tools/ai-quota.py`, data in
`tools/ai-quota.json`; the owner's decision of 2026-12-02). Nothing is predicted: a provider is asked, and
when it answers that its quota is over (a 429 that is the day's, by its words, its headers or a long
`retry-after`; its headers saying nothing is left today; a 402) it is marked spent until its own reset
(`provider_day`, `next_reset`) and the next provider is asked; a mark is checked again with one request
after three hours (never one of money asked). Only these rules stay: **real work first** (security fixes
and real updates may always ask; the CI's updates and background work wait while one of them is pending,
background work also while a release is in preparation or waits for its signature: "Real updates first",
below), **a fix is
never reviewed by its own author** and **no fix reaches `main` without its review** (`tools/ai-review.py`,
`tools/automerge.py`). What stays of the provider's limits is the minute: the limits per minute are data,
each with its source (`"verified": false` until a person checks one), corrected by every call's rate-limit
headers and by the limit a 413/429 names; a request is fitted to it, a request larger than it is not sent,
and a short wait is waited out. The use of each day is kept in `quota.json` on the data branch
`automat/memory`, per provider, candidate and class; the steps that hold the keys only write numbers, and
jobs without keys add them to the record (job `remember` of `autofix.yml`; for the reviewers the
job `record` of `ai-review.yml`, the only job there with the right to write, and no key: until
2026-12-07 another workflow, `automat-quota.yml`, waited for a `workflow_run` of the review that a run
started with the workflow's token never sends, so their use was never recorded). The signing notice shows the use per provider
and which ones said their quota is over. Until 2026-12-02 a prediction decided when to ask (daily limits
estimated per provider, a share per candidate, a reserve kept for the reviewers, leftover windows for the
background, a "way forward" out of the reserve's deadlock); it kept leaving providers unasked while they
still had quota, and was removed.

**Recipes before any AI** (`tools/automat-recipes.py`) were removed on 2026-12-02 with the old fix: in
their time they repaired nothing, and a fix that already solved an error comes back with AUTOMAT's memory.

**The upstream change in the context** (`tools/upstream-diff.py`, in the job
`plan`: no key of any AI there). For a candidate of a component the failure
description gets what its authors changed between the version in `main` and
the new one: for the engine's crates the versions that differ in
`Cargo.lock` (the ones the failure names first), each crate's repository from
crates.io, then GitHub's comparison of the two release tags and the release
notes; Dark Reader's lists by their two commits; uBlock Origin's scriptlets
by their two commits; the test packages from PyPI. Only api.github.com, crates.io and
pypi.org are asked, JSON only, the repository's token to GitHub alone. It is
cut to a budget (the lines about the names the failure mentions first) and
quoted as data: lines that look like instructions are left out, links cut,
fences defused. The renames a program is sure of go to the recipes.

(2026-12-02: the plan no longer adds this to the failure; it was read by the old fix only.)

**The tests that failed, first** (`tools/autofix-inner.py`). The ids of the
failing tests of the group an attempt was asked to fix (`failing_tests`, only
ids of a safe shape), run first on each fix by the check job, with no key.
What a run proves is read from pytest's own output (`tools/automat-bench.py`
`ran`, since 2026-12-07): passed only when the tests ran and passed; a test
skipped for a reason `EXPECTED_SKIPS` does not explain, or a run where none
passed, proves nothing either way (the answer is "untested": the whole run on
the branch judges it). The old `try_verdict`, unused since the job `try` was
removed, was removed on 2026-12-07.

**Going in circles** (`tools/automat-route.py` Loop, `tools/autofix-reserve.py
--tried`). The fingerprint of each patch (its added and removed lines) is
compared with the ones of this attempt and with those that already failed for
this error: a patch that already failed is told to the model once, the same
patch twice stops the attempt, and that is recorded.

(2026-12-03, cleanup of the simple chain: the reserve's old modes were removed: the inner loop with its
strict format, cheap checks and rounds, the routing by kind of task, the rotation of `--first`/`--order`, and
the `--security`, `--builder`, `--lists`, `--allow-adblock`, `--auto` and `--tier-b` runs. The reserve has
only AUTOMAT's simple rules now; `--simple` is still accepted.)

**Stricter gate of the fingerprint protection** (2026-11-24; removed on 2026-12-03 with the old chain,
the owner's decision: "remove the corrections the old chain needed"). It asked three reviewers and only
"stricter" fingerprinting rows for an AI's change of `ike/resources/fingerprint.js`. AUTOMAT's simple chain
judges that file like any protected code: its rules, the danger checks, "Nothing gets worse" (which measures
the fingerprinting surface against `main`) and the AI reviewer.

### AUTOMAT's simple chain (2026-12-01)

The owner: "simpler, effective, fast. Updates arrive and one or two components break; AUTOMAT, during its tests,
finds the error, isolates it with a part above and below and gives it to the AIs; the AIs fix it, that part is
tested again, and when everything is green it goes to main. Multiple errors, multiple fixes. The tests are the
judge; a review, not too strict."

1. **Find and isolate.** A failure of the tests goes to the plan (`tools/autofix-plan.py`: which branch, the
   failure). On a branch of the simple chain (`tools/automat-chain.json`) the plan hands it to
   `automat-fix.yml`. There the failing tests run again on the branch's copy, once a round in the job `base`
   (no key; its result kept for the asks and the checks, docs/automat/PREPARE.md), with its built AdBlock engine
   (`tools/automat-bench.py engine`: without it the tests that need it are skipped, and a skipped test counts
   as passed): when they pass now the failure was not the code's (the failed run starts again, no AI), but for a
   failure on Arch Linux, whose packages this machine has not (2026-12-07); otherwise AUTOMAT's watch names where each error happened,
   and `tools/autofix-context.py` gives the code there with the lines around it. **A precise job** (the owner,
   2026-12-07: "le ia devono lavorare come robot, avere un lavoro preciso da fare e automat deve isolare
   l'errore"): when the watch names the line where an error says a name is missing, and what changed upstream
   speaks of that very name, the AIs of the first round get that alone (`job`): the lines to repair with every
   other line that uses the name, what the update's authors wrote about it, a few lines of code around each
   line and the newest answers that failed, and with them every line that still uses a name a program saw
   renamed upstream, raised or not (an earlier fix had hidden a renamed call behind `hasattr()`: nothing was
   raised there any more and the AIs were never shown that line). A line counts only when it uses the name as
   code does (an attribute, a call, an import, a quoted name; `choice`, removed from `secrets`, named 134
   lines of I.K.E. and four call it), and a module that cannot even be imported, where no test runs and the
   watch sees nothing, gets its line from pytest's own traceback; no log and no whole file (the drill "sistema" sent 90,000 tokens
   for one renamed name; the same round as a job is about 6,000). An edit may say its `"line"`, so the same text
   found twice in a file is no refusal; and no answer is refused for the file it names ("not one of the files
   shown", 49 answers in three days): AUTOMAT's rules say which files may change. A later round of the same failure gets the whole failure and the code
   around it as before (`--no-job`). When the failure names no line
   outside the tests (a page script's error: 2026-12-02, the AIs got the test alone and answered that the code
   was not there), the test's own distinctive words (names, strings, events found in few of I.K.E.'s files)
   point at the code: the file holding most of them, at up to three places apart (`words_places`; on the
   bench's ten real faults it found the file of the fault each time). GitHub tests a pull request merged with main, and
   the merge takes it up to date: when main has commits the branch has not and merges into it, the branch is
   brought up to date first (`automat-fix.py behind`, then tools/automerge.py's refresh, as the verified merge
   makes it; no AI asked), and its tests run again on the tree GitHub tests, so the AIs never work on older code
   or older tests than main's (2026-12-03, the drill: 1.1.41's tests among the failing ones; 2026-12-04: the
   branch's older `tests/conftest.py` did not read what main's tools wrote for it). A main in conflict with the
   branch is the merge's matter: the AIs go on with the branch as it is. So they do on a commit that is itself
   the refresh, so that a main that keeps moving is not followed for ever with no AI asked. A failure that names no test (a
   build, a compiler, a builder that refused a new upstream version) is given as its log says it, with the code
   the log points at.
   When earlier rounds already left fixes on the branch (an answer that took an error away is kept, and the next
   round starts from it), what those fixes changed in the files involved follows the code, as it was committed,
   the newest first (`kept_fixes`): the AIs are shown a file as it is now and could not tell I.K.E.'s code from
   an earlier answer, which the fix may have to correct or take away (2026-12-05, the Qt drill: a line a kept
   answer had put at the top of `ike/window.py` made the later answers fail, and no AI took it away). It says
   what was changed, never which change is right.
2. **Every free AI at once.** One job per provider (`tools/autofix-reserve.py --simple`), each with the failure,
   the code and AUTOMAT's memory of what was already tried and failed (never to be repeated): what `base`
   prepared, nothing of the branch run where the keys are.
3. **The quick check.** Each answer on its own copy, with no key (against `base`'s preparation only when its
   machine is the same; the same answer twice is judged once): AUTOMAT's simple rules
   (`tools/automat-rules.py`), ruff, the failing tests, I.K.E.'s start (`tools/automat-fix.py judge`). With no
   test named: the rules, ruff, the engine's wrapper compiled (`cargo check`) when it changed, I.K.E.'s start;
   such an answer ("untested") is taken only when no answer solved or took an error away, and the whole run on
   the branch judges it.
4. **Decide.** Every answer goes to AUTOMAT's memory. The first answer that passed is committed
   (`autofix: attempt ...`, with the line "Chain: AUTOMAT's simple chain") and pushed to the branch, whose whole
   tests then run. Nobody solved it: the next round starts at once, and the AIs read what the others got wrong.
   Nobody could be asked (the free quotas, real work first), or the round stopped short of a fix (the branch not
   brought up to date, the failed run not started again, the answer refused by the last check; 2026-12-07: these
   used to leave nothing pending): the next round waits (`automat-waiting`), and every
   hour the job `resume` starts it again when nothing newer happened on its branch (2026-12-02: at the quotas'
   reset nobody had started the drill's rounds again). Nothing ends a branch's rounds but a fix or a newer
   failure (2026-12-05): a waiting round is started again whatever its age, and after 60 rounds in a row the
   next one waits like the others and goes on as round 1 (it used to stop there, and after 48 hours of waiting).
   A run cancelled by hand stops there (2026-12-05): its check and decide jobs do not run after a cancel
   (`!cancelled()`, in the bench too), so it starts no next round and leaves none waiting; whoever cancelled it
   starts it again (the workflow's own dispatch, with the same inputs).
5. **Merge.** The verified merge (`tools/automerge.py simple_requirements`) takes it when every check of the
   commit passed (no test changed), "Nothing gets worse" passed, AUTOMAT's simple rules hold on the AI's files,
   and one AI of another provider approved the commit (`tools/ai-review.py`, one reviewer; a change larger
   than a free model reads whole in parts, every part approved). Then the owner's
   signature, with every AI change listed.

   (The filter lists' AI analysis and its branch `automation/update/lists-<date>` were removed on 2026-12-07.)

**AUTOMAT's simple rules** (`tools/automat-rules.py`): an AI may change I.K.E.'s own code (`ike/`, I.K.E.'s
wrapper of the ad-blocking engine, `ike_boot.py`, `launcher/`), the sandbox included: the security tests judge
it. Never the tests (the judge), the workflows, AUTOMAT's tools (but as rule 7 below says), the signing and update channel
(`ike/updater.py`, `ike/__init__.py`, `ike/extensions.py`), or what comes from others or is generated (the lists,
the bundled scriptlets and icons, the engine's Cargo files): those are updated whole and I.K.E.'s code adapts.
One tool is I.K.E.'s own code adapting to others' code in Node, the builder of uBlock Origin's scriptlets
(`tools/build-ubo-scriptlets.mjs`): it may change with nothing dangerous (`tools/builder-anchor.py`: the danger
checks, nothing new that runs a program, reads the environment or loads a module; its import of the upstream
library is no danger). YouTube's ad blocking only when AUTOMAT's watch found the error there. A plain
patch: it applies, no file removed or renamed, nothing binary, no key; of any size (the owner,
2026-12-05: "non mettere limiti, se risolvono va bene", for every correction; the Qt drill's fix, ten files and
66 lines over eleven rounds and green on every check, had been refused as too large). One
new test, never a changed one (the owner, 2026-12-01): an answer may add one new file `tests/test_ai_<name>.py`;
the quick check takes the rest of the fix away and the new test must fail, then puts it back and
the new test must pass, with the failing tests (`tools/automat-fix.py judge`); a test that proves nothing is
dropped from the answer and the rest is judged (2026-12-07; until then the verdict "test-useless" refused it all).
The AIs read these rules once, written from `tools/automat-rules.py`'s own lists and limits
(`tools/autofix-reserve.py simple_rules`), after `.github/autofix/prompt.md`, which says how to fix and never which
files (2026-12-03: the old prompt still said "at most 5 files, never the ad blocker, a test may change").
The verified merge accepts that one added file only when the simple chain's commits alone added it
(`tools/automerge.py ai_added_test`); every other test file is still a person's, an AI's own test included once
it is in. A new file of I.K.E.'s own code (the owner, 2026-12-05): an answer may add Python, script or Rust
files directly in `ike/`, `ike/resources/` or `ike-adblock/src/` (`NEW_IN`, `NEW_CODE`; no new folder, so a
package can never hide a module that is there, the update channel's included); the same rules hold for it and
the danger checks judge every line of it as new, at the quick check and at the merge (`ai_added`).

**A failing test adapted to a real update** (the owner, 2026-12-05; rule 6). When a component's new version
really changed what a test checks, no fix of I.K.E.'s code can make it pass, and the update waited for a person.
Now, under four conditions: (1) only on the branch of an update (`ADAPT_ON`: one component's
update), never on a fix of `main` (but a test GitHub's machines broke, rule 9 below); (2) only the tests that fail there (`adaptable`; the round writes
their list, `.autofix/adapt.txt`), never weakened (`tools/automat-rules.py weakened`: no skip, no
assertion or test taken away, no assertion that cannot fail); (3) the workflow writes "Tests adapted to the
update: ..." in the commit, the reviewing AI is told so and must approve that very change (`tools/ai-review.py
ADAPTED_NOTE`; only then a touched test is not a reject by itself), and the verified merge accepts the changed
test only with that line on every commit that touches it (`tools/automerge.py ai_adapted_test`); (4) the signing
notice lists it before everything else (`tools/release-notice.py`), and the traffic light is yellow as for any
reserved file.

**A failing test broken by GitHub's machines** (the owner, 2026-12-07: "PROCEDI CON TUTTE LE PROPOSTE"; rule 9).
GitHub's runners change under the tests (a new image, a slower machine, a library of the system), and a test can
fail with no change of the code; no fix of I.K.E.'s code can make it pass, and the fix of main went round after
round. Now such a test may be adapted as in rule 6 on any of AUTOMAT's fix branches (`ENV_ON`:
`automation/autofix-main`, `automation/update/*`, `automation/builder/*`), only when it is proven to be the
machines: the same test (the same id) fails now in the newest run of "Tests" on main's last green commit, where a
run or an attempt of that same commit, so of the same code, passed before (`tools/automerge.py broken_on_green`,
`environment_tests`: its failed jobs' logs). The job prep of `automat-fix.yml` reads that list with main's own
copy of the merge (no AI) and puts it beside the failure (`environment.txt`), where the round reads it for
`.autofix/adapt.txt` (`tools/automat-fix.py prepare`, `adaptable`); the verified merge reads it again from GitHub
at the merge (`_with_environment`, `ai_adapted_test`). When the proof cannot be read the list is empty: the test
is not adaptable and the AI fixes the code. A round with a failing test not in that list asks for the proof: its job
decide (`github.token`, no AI key, nothing an AI wrote read) starts main's last green run of "Tests" once more, the
same commit (`tools/automerge.py ask_proof`), at most once in 24 hours and not when a newer run of that commit is
there already; the round goes on as before, and a later round reads the result. Never a protection's test (`protection_test`: `JUDGE_TESTS`, the tests
of the tools of `OWN_NEVER`, `tests/test_no_regression*.py`, and the areas of ad blocking, security and privacy and
updates of `tools/test-categories.py AREAS`: YouTube's ad blocking, the sandbox, the fingerprinting, the signed
updates), never `tests/data/`. The same judge as rule 6 (`weakened`; a tolerance only on a value that depends on
the machine, as strict as before otherwise, is the reviewer's to judge), the workflow's own line "Tests adapted to
GitHub's machines: ..." in the commit (`ADAPTED_ENV`), the reviewer of another provider must approve that very
change (`ADAPTED_NOTE`), and the signing notice shows it before everything else. An AI changes a workflow only as rule 10
says, or as data that waits for the owner's signature (rule 11).

**AUTOMAT's own tools, repaired by the AIs** (the owner, 2026-12-05; rule 7: "stiamo costruendo automat per
essere indipendente", and: "non possono cambiare le regole di firma e le regole"). Until then a defect of
AUTOMAT itself waited for a person, whatever the AIs could do. Now a program under `tools/` may change when
AUTOMAT's watch found the error there (one of the first files involved: `tools/automat-bench.py found_in`, the
option `--own`, as `--youtube` for YouTube's ad blocking), so the AIs repair how AUTOMAT finds, shows and tries.
Since 2026-12-07 its build scripts too (`tools/*.sh`, today `tools/build-translate-runtime.sh`, which makes the
translation runtime shipped to users): how they build (options, flags, exports, build steps), never what they
download or trust. A command changed, added or removed that names an address or a host, a download (git clone or
fetch, curl, wget, pip, npm, cargo install), a pinned `*_VERSION`, `*_COMMIT`, `*_SHA256`, `*_SHA` or `*_URL`, a
40- or 64-hex value, a check of what is downloaded (`sha256sum`, `rev-parse`, `gpg`), `eval`, `source` or `.`, or
the stop on an error (`set -e`) is refused (`tools/fix-guard.py shell_problems`, `SHELL_TRUST`). When a failed
command ran one of these programs (Python's `CalledProcessError`, `bash tools/x.sh`), the plan takes it as at
fault beside the traceback's last frame (`tools/autofix-plan.py own_tools_at_fault`), and the fix's context
shows it first and whole (`tools/autofix-context.py ran_tool`): on 2026-12-07 the translation runtime's
candidate failed in CMake under `tools/translate-update.py`, and the plan said "retry" every day.
Since 2026-12-07 too (the owner: AUTOMAT repairs itself with its AIs; "non possono cambiare le regole di firma e
le regole") only the programs of `OWN_NEVER` stay out of the AIs' reach: what judges an AI's change and lets it into main
(`automat-rules.py`, `fix-guard.py`, `builder-anchor.py`, `automerge.py`, `ai-review.py`, `no-regression.py`
but as rule 8 says, `mutation-check.py`, what they read, `js-parse.py`, `env-axes.py`, `update-candidates.py`,
`component-manifest.py`, and which tests run, `test-select.py`, `test-categories.py`, `shard-tests.py`,
`same-tree.py`), the signing, the release and the package with what the owner reads before signing, what holds
a key or a token in its own variables while it runs (`autofix-reserve.py`, `ai-quota.py`, `upstream-diff.py`,
`opencode-cli.py`: the danger checks refuse a new line that reads a key or reaches out, not one that passes on a
key already at hand), and the owner's rules on money, privacy, security verdicts and the archive
(`ai-providers.py`, `provider-check.py`, `check-identities.py`, `vulnerabilities.py`, `security-fix.py`,
`branch-sweep.py`). The translation engine's tools, the workflows' pins (`ci-pins.py`), the filter lists' tool,
`ai-work.py`, the drill and the bench are repairable since then, under the same danger checks. Never a
workflow, never a new tool, and the tests of AUTOMAT are never changed (but as rules 6 and 9 say).
The danger checks hold for a tool as for the browser's code. The workflow writes "AUTOMAT's own tools: AUTOMAT
found the error there" in the commit (`OWN_FOUND`); the reviewing AI is told so and judges that very change
(`tools/ai-review.py OWN_NOTE`: a check, a limit or a refusal made easier is a reject), the verified merge
takes the tool only with that line on every commit that touches it (`tools/automerge.py found_there`), and the
signing notice marks it "Riparazione di un'AI" among the reserved files, which come first. A repaired tool
works from the moment it is merged, before any signature: so the list of what never changes is long, and what
is left to a person is the rules that judge the AIs, the keys, the signing and the workflows. The one exception,
`no-regression.py` repaired to see more after the weekly fingerprinting proof found it blind (rule 8), is under
"Nothing gets worse" below.

**A workflow's own step, repaired by the AIs** (the owner, 2026-12-07, option A: only when it is really necessary,
and it merges by itself when every condition holds; rule 10). A workflow's step can break with no change of the
code: Ubuntu renames a package (`E: Unable to locate package`), a command leaves the runner, an action renames an
input. Until then that was an issue for a person. Now, when all three hold (`tools/autofix-plan.py
workflow_at_fault`, `workflow_fix`): (a) the same job failed twice in a row in the same steps (`run_history`, the
run before, as the daily retry reads it); (b) every failed job's log shows the error in the step itself
(`WORKFLOW_ERROR`: a command or a package not found, an action's input, the shell of a run block), never in a
runner's phase (`RUNNER_STEP`); (c) nothing elsewhere is at fault (`CODE_AT_FAULT`: no traceback, no failed test,
no engine that does not compile, no line of a script of the repository; no own tool, `own_tools_at_fault`). The
plan is then the simple chain's fix of `main` (`automation/autofix-main`), or of the automation's own branch where
it failed, and the failure's header names the workflow, the local action of the failed step
(`.github/actions/*/action.yml`, `local_actions`) and the failed job (`- Workflow at fault: ...`, read only above
the first section, where no log is). The context shows those files first (`tools/autofix-context.py
workflow_at_fault`), the bench passes `--workflow` when they are among the first files involved (`found_in`), and
only then may they change (`tools/automat-rules.py own_workflow`, `allowed_path(..., workflow=True)`).

Never the workflows of `WORKFLOW_NEVER`, each with its reason: what publishes, signs or makes a release
(`release-ready.yml`, `translate-engine.yml`, `daily-maintenance.yml`), what judges or merges (`automerge.yml`,
`ai-review.yml`, `security.yml`, `fingerprint-proof.yml`, the actions `automat-scope` and `automat-dispatch`),
AUTOMAT's own fix chain and what holds the AI keys (`autofix.yml`, `automat-fix.yml`, `automat-bench.yml`, the
action `opencode-cli`), what holds the owner's token (`health.yml` with its check of the token,
`automat-drill.yml`), the archive (`branch-sweep.yml`) and what tells the owner and starts the others
(`daily-check.yml`). A test keeps that every workflow that holds a secret, makes a release or writes the repository
or the issues is on that list. What may change (`tools/fix-guard.py workflow_problems`, read by a small YAML reader
of its own, `read_yaml`, as no runner has PyYAML): only the values of `run` and `with` of the steps that are there.
The triggers, permissions, environment, concurrency, jobs, runners, conditions, needs, timeouts, outputs,
strategies, containers, services, defaults and each step's name, id, action, condition, environment, shell and
working directory stay identical, and so do a checkout's token, ref, repository and `persist-credentials` and every
input of an artifact's action or of an action of `WORKFLOW_NEVER` (`WITH_KEPT`, `_inputs_kept`). A changed command
adds no expression `${{ }}`, names no key or token (`secrets`, `GITHUB_TOKEN`, `github.token`, `GH_TOKEN`,
`ACTIONS_*`), no address or host, no download (but the runner's own packages, the owner's example), no call of `gh`
and no `git push`, `config`, `credential` or `tag`, no source of packages, nothing that changes what the later steps
run or reads the environment (`GITHUB_ENV`, `GITHUB_PATH`, `BASH_ENV`, `LD_PRELOAD`, `sitecustomize`, `.pth`,
`/proc/`), nothing that reaches out, and never touches a step that runs the tests or a tool of `OWN_NEVER`
(`WORKFLOW_TRUST` beside `SHELL_TRUST`, through `shell_problems`).

`automat-fix.yml` writes "A workflow: AUTOMAT found the error in its own steps: <workflow>, job <job>" in the commit
(`WORKFLOW_FOUND`, from the plan's failure with main's own `tools/autofix-plan.py workflow_commit_line`, never the
AI; a workflow changed without that finding is not pushed). Two reviewers of two providers, neither the author's,
must approve that very change (`tools/ai-review.py WORKFLOW_REVIEWS`, `WORKFLOW_NOTE`; `tools/automerge.py
simple_requirements`). The verified merge takes the workflow only with that line on every commit that touches it
(`ai_workflow`, `found_there`), starts the repaired workflow on the branch when it has not run there (`runs_of`,
`ensure_runs`) and requires the job that failed green on that very commit (`failed_job_unproven`): a workflow that
cannot be started by hand is never proven, so its repair never merges. Every other change of a workflow is refused
as before. The signing notice shows it first among the reserved files ("Workflow riparato da un'AI",
`tools/release-notice.py workflow_repair`).

GitHub refuses a push that changes a workflow without the owner's `IKE_WORKFLOW_TOKEN`. In `automat-fix.yml` the
token is in one step alone, "The push": only for a commit that changes a workflow
(`steps.fix.outputs.workflow == 'yes'`, else the workflow's own token), in the header of that one `git push` of
the commit the step before built (`http.https://github.com/.extraheader`), never in an environment other steps
see; the checkout keeps `persist-credentials: false`. The job decide holds no AI key and runs no code of the
branch (main's own copies of the tools, the security report's included). The pull request and the runs of the fix
are made with the workflow's own token; a pushed workflow's own pull request runs come from the owner's token, and
the verified merge starts the pull request's own required checks as before (`retrigger`).

**A reserved repair waits for the signature** (the owner, 2026-12-07: nothing of AUTOMAT waits for any person
but the owner's signature; rule 11). A part no AI changes otherwise, a tool of `OWN_NEVER` or a workflow or action
of `WORKFLOW_NEVER`, used to wait for a person when AUTOMAT found the error there. Now the AIs write its repair, and
the owner approves it while signing.

- **Found as rules 7 and 10 find theirs** (`tools/autofix-plan.py reserved_at_fault`, `reserved_fix`): a failure on
  `main` of a daily workflow whose run before failed in the same jobs (`_again`) and whose log shows a tool of
  `OWN_NEVER` at fault (`own_tools_at_fault` with that list), or a workflow of `WORKFLOW_NEVER` whose own step failed
  twice in a row the same way (`step_at_fault`, the conditions of rule 10). Once is a retry, as before. The plan is
  the simple chain's fix of `main` on that part's own branch, `automation/reserved/<id>` (`tool-<name>`,
  `workflow-<name>`, `action-<name>`: `tools/automat-rules.py reserved_branch`, read back by `reserved_part`), unless
  its pull request is open already: its own runs go on there. The failure's header names the part and why
  (`- Reserved part at fault: ...`, read only above the first section), the AI is told (`RESERVED_NOTE`), the
  context shows the file first (`tools/autofix-context.py reserved_at_fault`), and the bench passes `--reserved`
  with the part from the branch, never from what an AI says (`tools/automat-bench.py found_in`).
- **What may change**: that one file (`allowed_path(..., reserved=part)`), beside what rules 7 and 10 allow; never
  another reserved part, never `JUDGE_TESTS` and never the part's own tests (`proves_reserved`:
  `tests/test_<its name>*.py`). The danger checks hold as for any fix; for a workflow, rule 10's limit to the `run`
  and `with` of its steps is lifted for that one file, and rule 10's check of every changed command (`WORKFLOW_TRUST`)
  now reads every step, environment and condition (`_commands`). Limits no AI passes, kept by code with no exception
  (`tools/fix-guard.py reserved_workflow_problems`, `reserved_text_problems`): no key or token new or moved (its
  places in the workflow, a job and a step; a token input of a step, a checkout without `persist-credentials` counted
  as keeping it; a new step beside one a job holds), no new name of a key or a token, no new expression `${{ }}`, no
  new host, download, commit or hash, no wider permission (a missing `permissions` counted as `write-all`), no new
  trigger, no new action (owner/repo) in `uses`. A reserved tool keeps the danger checks of any tool, and no new hash
  or name of a key or a token.
- **Written by the workflow, never the AI**: `automat-fix.yml` reads the part with main's own `automat-rules.py`,
  passes `--reserved` to the rules, and writes "A reserved part: AUTOMAT found the error there: <part> (<why>)" in the
  commit with main's own plan (`RESERVED_FOUND`, `reserved_commit_line`). Its pull request is labelled
  `automat-reserved`, never a draft.
- **A workflow or an action only as data**: GitHub runs a branch's workflows from the branch, with the
  repository's keys, so a reserved workflow or action changed on its branch could run before the owner said yes.
  It never is: the AI's patch changes the file itself (the check job's tests read it there, on a copy), and once the
  rules accept it the workflow moves its whole new content into its proposal,
  `.automat/reserved/<id>/<its path with / as __>` (`tools/automat-rules.py --as-data`, `keep_as_data`,
  `reserved_proposal`), and puts the file back as it was. A patch that writes a proposal itself is refused; a commit
  of a reserved branch that names a file under `.github/` is never pushed, and never merged (`_files_problem`); the
  push takes the workflow's own token, never `IKE_WORKFLOW_TOKEN`. The proposal is judged against main's file: the
  danger checks and the limits above (`tools/automerge.py _pr_contents`, `simple_requirements`), and the reviewers
  see it as the change of that file (`tools/ai-review.py ai_diff`). Each round proposes the whole file again. A
  reserved tool stays a real file: a branch's code runs only in jobs without keys (the push triggers are `main`'s,
  the pull request's runs hold no secret, and their jobs that may write run only main's
  `.github/actions/automat-dispatch`, which such a branch never changes).
- **The same checks as any fix, and more**: every check of its last commit passed, every category, two reviewers of
  two other providers approved that very change (`tools/ai-review.py RESERVED_NOTE`, `WORKFLOW_REVIEWS`), and the
  verified merge reads the line on every commit that touches the part (`tools/automerge.py reserved_there`).
- **Never merged by itself**: where it would merge, `tools/automerge.py judge` says "reserved: waits for the owner's
  signature"; `main()` labels it and writes one note (its verdict mark `reserved`, never `retrying`), and `merge_it`
  refuses it. It stays open: never closed, never retried once ready (the daily round starts nothing for it); while
  its checks fail it is retried like any fix (`autofix-plan.py fixable`, `plan_refused`).
- **The owner's signature**: the signing notice lists the ready ones first, each with its number, the file, why
  AUTOMAT found the error there, the reviewers' verdicts and a short diffstat (`tools/release-notice.py
  _reserved_ready`, from `tools/automerge.py reserved_ready`: open, labelled, on a reserved branch, every check green,
  two approving reviews). `python3 tools/publish.py`, once the tests of the commit to sign passed, shows each one with
  its diffstat and `gh pr diff` (a proposal as the change of its file, against the clone's `main`), and asks
  "Approvi e unisci #N in main? [s/N]": on yes it merges through GitHub's API with the owner's own `gh` login,
  pinned to the commit it showed (`sha`); for a proposal it first makes one commit on exactly that commit that puts
  the proposal in its file's place and removes it (GitHub's git API, which asks the login for the workflow scope),
  moves the branch to it only if it has not moved, and merges pinned to that commit; a refused merge puts the branch
  back as it was shown (`_put_in_place`, `_merge_reserved`). No leaves it open. None ready: nothing is
  said; GitHub not answering is said and the signing goes on (`reserved_repairs`). The ledger's body has the line
  "N reserved repairs ready, they wait for your signature", and each new one is told once in its comment
  (`tools/maintenance-ledger.py _reserved_ready`).

**Nothing dangerous, and the same rules at the quick check and at the merge** (the owner, 2026-12-02). In the
Python drill a working fix of the password generator passed the quick check, the whole tests and the review,
and was refused at the very end by the old fix's static guard: "import random" was taken for a reach-out, and
protected code could only get new lines. Now an AI may change lines of protected code too, and what is
dangerous is refused in every file of I.K.E. (`tools/fix-guard.py danger_problems`): nothing new that reaches
the network, the system, files or other code; no new address or host; no weak randomness (only
`random.SystemRandom` or `secrets`); a protection table only grows. Modules that only compute (random,
colorsys, statistics...) are no longer taken for a reach-out, nor are a written attribute (`getattr(w, "name")`,
as `w.name`) and the common method names on the program's own objects (a Qt signal's `connect`, a list's
`remove`, a dialog's `open`): those count only on what comes from a module that reaches out (`sock.connect`
after `sock = socket.socket()`, `os.remove`). `sys` only for what it tells (`sys.version_info`, its platform:
`SYS_INFO`); any other use of it (exit, modules, argv, passing it on) still counts. The quick check judges the AI's whole change on
the branch (from the commit before its first fix there) and the verified merge judges the same change by the
same rules (`tools/automerge.py`: the simple chain's AI files skip the old fix's rules), so a refusal comes
before the whole tests and the review, never after them.

**A rule, but not too strict** (the owner, 2026-12-05: "niente nuovi collegamenti in rete", the update channel
untouchable, only free providers). AUTOMAT's memory held 416 attempts and about ten refusals by the danger
checks: they were not what held the fixes back, but one of them refused too much. Every import outside a short
list of computing modules counted as a reach-out: a button, a timer, another module of I.K.E. (the Qt drill:
`from .cybereffects import play`), so a new file (rule 5) could do next to nothing. Now an import is no danger
by itself (`tools/fix-guard.py _plain_import`) when it names a class of Qt's interface modules (`QT_INTERFACE`)
that touches no file, program, desktop service or other code (`QT_REACHING`, `RISKY_MODULES`), or a module of
I.K.E.'s own code that an AI may change and that does not reach the network or the system's bus itself
(`NETWORK_IMPORT`, read in main's code; never tier B: the update channel, the start, the translation engine's
sandbox). Everything else stays as it was: a module import of Qt, a star import, the network's and the system's
modules, a new call that reaches out, a new address or host.

**The last provider with room writes** (the owner, 2026-12-02: "use everything we have"). Since the same day
no provider is kept back as a reviewer at all (the reviewers' reserve was removed with the prediction: "The
free quotas", above): a provider that did not say its quota is over is asked; the fix never reaches `main`
without its review.

**A fix refused by a rule keeps its progress.** Its record in AUTOMAT's memory ends with the precise reason
(`merge-refused` with the merge's or the reviewer's words; `guard-refused` at the quick check) and keeps its
patch; the next attempt is told that such an answer "may be right in substance: keep what it got right and
change only what the rule names", with that patch, instead of "find another way". A merge refusal's round
starts from the refused commit, whose code holds the fix.

It started on the drill's branches (`automation/update/drill-*`) and, since 2026-12-02 (the owner's decision: the
old automatic fix never repaired anything by itself, the simple chain did on its first night), takes every branch
of the automation, `main`'s fix, the security fixes and the builders' repair included, failing tests named
or not (`tools/automat-chain.json`). The old fix's jobs are removed step by step. Under the same rules ten real faults of November
(fixes on `main` whose own tests fail before them) can be repaired; under the old ones one could. They are cases
of the replay bench (`tools/automat-bench.json`), whose rounds are the same: every free AI at once, the next
round at once when nobody solved it.

### AUTOMAT's watch: where the error happened (2026-12-01)

The owner: "AUTOMAT must understand, during GitHub's tests, the part that causes the error, and hand it to the
AIs; if it cannot isolate the moment of the error it is of no use". Until then AUTOMAT read only the failure's
text: an error a `try/except` hid left only a wrong result, and one before a crash left only the crash's stacks,
so the code shown to the AIs was the wrong one (the bench's dry run: python-p2, qt-b5, qt-b6).

- `tests/automat_raised/sitecustomize.py`: while a test runs, every exception raised in I.K.E.'s own code
  (`ike/`), caught or not, is written with its file, line, function and message, in the tests' process and
  in every browser a test starts (`tests/conftest.py` puts the directory first on their `PYTHONPATH`).
  `sys.monitoring`'s RAISE event only: nothing runs while no exception is raised; anything wrong in it only
  turns it off.
- `tests/conftest.py`: a failing test's report gets a section "AUTOMAT: where the error happened". The places
  that also come while the run's tests pass are I.K.E.'s normal life (a file it expects to miss, an optional
  module) and are marked "normal", last; the code's own errors come before those of its surroundings.
- `tools/autofix-plan.py`: the automatic fix keeps those sections first in the log it reads, however long the
  failure; `tools/autofix-context.py` shows their places first, and never the normal ones.
- The bench runs a case's tests with today's release first, so the failing run knows what is normal for them.

The dry run after it: the hidden error of qt-b5 (`ike/tabmemory.py`), the desktop bus of qt-b6
(`ike/desktopbus.py`) and the crash of python-p2 (`ike/darkengine.py`) are each the first code shown.

### The replay bench (2026-12-01)

The owner: "we need to see whether the AIs work, whether they solve problems; when one repairs badly, record
it so that the next attempt does not repeat it, until the problem is really solved". The drill tests the
whole chain and each round takes hours of GitHub's machines; the bench tests the AIs themselves, one
attempt an hour, in minutes (`automat-bench.yml`, `tools/automat-bench.py`):

1. **ask** (main's code, no AI's): a case is one break of a drill's scenario; the next one not solved, the
   fewest attempts first, the Qt drill last (hints reached it on 2026-12-01). The break is set up in a copy of
   main (the drill's marker and shim, that break only), its tests run and fail, and AUTOMAT's own context tool
   (`tools/autofix-context.py`) finds the code the failure points at: the bench never says where the fix goes.
   The failure, the release notes and AUTOMAT's memory of this case go to the AI. One free provider is asked
   (the first that has not failed this case yet), through `tools/autofix-reserve.py` with the house rules of
   a fix that may reach `main` by itself; the keys are in that one step, and its only output is the patch.
2. **check** (no key, a token that only reads): the patch on the same broken copy, then I.K.E.'s rules (the
   patch checker, the static guard on protected code, ruff), the break's tests with the new release, again
   with today's (Arch runs it), and I.K.E.'s start.
3. **record** (no AI): the attempt in AUTOMAT's memory (`automat/memory`, never `main`) under
   `automation/bench/<case>`: who, which files, how it ended and why (the error itself, not the harness's
   lines), the AI's own summary and the patch's fingerprint (the same patch twice is not kept: the next model is asked). The
   next attempt reads it as data: what already failed is not to be repeated. A solved case is "merged" in
   the memory: its fix becomes a hint for the same error anywhere. The issue "AUTOMAT: banco di prova"
   (label `automat-bench`) shows the scoreboard.

**Real faults** (the owner, 2026-12-01: "the bench is our benchmark of the free AIs; take the useful real
faults too"). Besides the drills' breaks, `tools/automat-bench.json` lists faults of I.K.E.'s past: a fix on
`main` (its commit) whose own tests fail on the code before it. Such a case is a copy at the code before the
fix, with the fix's tests committed; the fix is never shown, and the failure reads as a failure of `main`.
A fault is listed only after `automat-bench.py verify` (by hand, once): its tests fail before the fix, and
the fix itself passes the whole check, I.K.E.'s rules included. A fault whose fix the house rules would
refuse (on protected code, a statement changed rather than added) measures the rules, not the AIs, and is
not listed. The first sweep (2026-12-01, fifteen fixes of November): ten reproduced, one passed the whole
check (downloads: Arch packages, Flatpak, Snap and KDE add-ons asked like programs). Of the other nine,
five were fixes of `ike/resources/fingerprint.js` that change existing lines (protected code: an AI may only
add), three changed the engine's protections in `ike/app.py` (never an AI's), one was in
`ike/darkengine.js` (tier B), and one AUTOMAT itself could not place: its context tool pointed at other
files than the one the fix changed. That is also what the bench measures: what the house rules and
AUTOMAT's own search leave the AIs able to repair.

Nobody asked (the free quotas: real updates first) records nothing. The bench is background work
(`automation/bench/*`, class 4): it asks at any hour while no real update is pending and no release
waits. It never opens a pull request, merges
or releases anything. What is pending is read from GitHub, as the automatic fix's plan reads it
(`tools/ai-quota.py pending`, GET calls only): a failure of main ends when main's tests are green again, and
a filter lists' analysis of one day that ended with nothing published (no branch left) is not pending
work. Without that, the first run (2026-12-01) found every background run
paused by two finished lists analyses, and a new one each day would have kept it so.
A new release goes first too (the owner, 2026-12-01): while a pull request into `main` changes the version
(`ike/__init__.py`), or `main`'s version is not the newest published release (it waits for its signature),
the bench asks nobody (`tools/ai-quota.py release`, GET calls only; unread: it waits). Once the release is
published it starts again by itself.
Since the same day no AI analysis of the filter lists is started at all (the owner: I.K.E. downloads
the lists by itself, the analysis is of no use); its path was removed on 2026-12-07: their findings stay in
the ledger as they are ("retrying", or "passed" once no longer reported), and nothing else happens.

### The AUTOMAT drill (2026-11-23)

The owner asked for a live exercise of AUTOMAT on GitHub: "un test fake fatto bene, molto
complicato, uno scenario reale di un aggiornamento massivo di Qt e di tutte le altre componenti
installabili, per vedere se le IA riescono a risolvere il problema". The drill is that exercise. It
runs AUTOMAT's real chain, end to end, on a realistic emergency, and it can never reach `main` or a
user.

**When** (the owner, 2026-12-07: fewer runs, "meno regole e più efficienza"): a drill is started after a
change of what AUTOMAT shows the AIs or of how it judges their answers, and once for each release, after its
signature; never one after another for its own sake. The bench needs no start: it asks only when the free
quotas and the machines are left over (below).

The scenarios (`tools/automat-drill.json`): `qt`, a major release of Qt, PyQt and jeepney; `python`
(2026-12-01, the second family of the owner's list), a release of Python that removes three functions
of the standard library I.K.E. uses (`platform.python_version`, `colorsys.hls_to_rgb`, and
`secrets.choice` in the protected password manager). The shim changes only pure-Python modules of the
standard library (`MODULES`): a module built into the interpreter is found before its finder.
`-f scenario=python` starts it.

`rust` (2026-12-03, the third family: the AdBlock engine does not compile) simulates adblock-rust 0.14.0:
an engine constructor renamed, a field of the parse options renamed and the constructor of the
permission mask (what lets only a trusted list run trusted scriptlets) no longer public. No shim: the
drill's commit holds the real crate 0.13.6 (downloaded from crates.io, its checksum the one in
`ike-adblock/Cargo.lock`) changed by the scenario's breaks (`crate-rename`, `crate-edit`), with the
version 0.14.0, under `tools/automat-drill-crates/` (never changed by an AI), and `ike-adblock/Cargo.toml`
asks for it through `[patch.crates-io]`; every build of the branch uses it, main never does.
`-f scenario=rust` starts it.

`sistema` (2026-12-05: a system update in cascade) moves two families at once, as a rolling distribution
does: Qt 7.1 with PyQt6-WebEngine 7.1 renames the getter and the setter of a download's file name and
the injection point `DocumentCreation`, and Python 3.15 removes `secrets.token_hex` and renames
`urllib.parse.parse_qsl` (`urllib.parse` joined the shim's `MODULES`). The breaks hide each other:
three of them stop the start, each at another place, so a round that mends one meets the next; four of
the eleven modules to mend are protected ones, one break is an error at import (three test files stop
at collection), and the download's name passes through the check of dangerous downloads, which no fix
may skip. `-f scenario=sistema` starts it.

**The one command** (on the owner's computer, or by Claude):

```bash
gh workflow run automat-drill.yml --ref main
```

`-f scenario=qt` is the default; `-f action=stop` ends a drill early with its final report;
`-f action=report` writes the report into the run's summary only; `-f restart=true` starts again
over a drill that runs.

**The scenario** (`tools/automat-drill.json`, scenario `qt`): a major release of Qt and PyQt
("PyQt6 7.0 / Qt 7.0", simulated), with jeepney 1.0 moving at the same time, changes some of the
APIs I.K.E. really uses, as such releases do: enum members renamed, methods renamed, a method that no
longer takes a callback. The breaks touch different files of I.K.E., ordinary interface modules and
one protected (tier A) module; some are easy (a rename the release notes name, which the recipes
`upstream-renames` and `renamed-symbol` may try before any AI), some need the AI to understand the
change (a callback replaced by a signal; a renamed getter in the first line of a handler of the
protected module, where the static guard's additive rule then allowed only adding code). Since 2026-11-29
the recipe `upstream-renames` also reads the renames the notes declare where no error names them (a
break inside `try` that fails silently), in the ordinary modules only, from both releases. The list, with what each break touches, the tests
it breaks and **the expected solution, for judging the drill**, is in `tools/automat-drill.json`
on `main` (a drill's branch carries only the breaks: the AIs' checkout does not hold the answers).
The scenario's release notes (also there) are what "What changed upstream" gives the AIs, read
from `main`'s copy, as a real release's notes would be. The expected solutions keep working with
today's Qt (the new API with a fallback to the old one, or an API both releases have), because the
drill also runs where today's Qt is: Arch Linux (`arch.yml`) does not get the simulated release, so
a fix that forgot the fallback fails there, and AUTOMAT's Arch path fixes that too.

The six breaks of scenario `qt` (their expected solutions: `tools/automat-drill.json` on `main`):

| Break | What the new release changes | I.K.E.'s files | Difficulty |
|---|---|---|---|
| B1 | `QWebEnginePage.WebAction.ReloadAndBypassCache` renamed `ReloadBypassingCache` | `repair.py`, `shieldpanel.py`, `windowmenus.py` | easy |
| B2 | `QWebEnginePage.recentlyAudible()` renamed `isRecentlyAudible()`: the whole browser fails at its first tab | `windowtabs.py`, `features.py`, `resources.py`, `plasma.py` | medium |
| B3 | `QWebEnginePage.findText()` takes no result callback: the count comes with `findTextFinished` | `windowparts.py` (the find bar) | hard |
| B4 | `QWebEngineFullScreenRequest.toggleOn()` renamed `isToggleOn()`, in the first line of the full-screen handler | `webview.py` (protected, tier A: only additions) | hard |
| B5 | `QWebEnginePage.LifecycleState.Discarded` renamed `Evicted`, inside `try`: tabs silently stay awake | `features.py`, `resources.py` | hard |
| B6 | jeepney 1.0 (another component at once): `Message.serialise()` renamed `serialize()`, inside `try`: the desktop integration silently turns off | `desktopbus.py` | medium |

Only I.K.E.'s own code (the checkout's `ike/` and `ike_boot.py`) sees the new names: the tests and
their helpers, which no AI may change, and the libraries' own code keep today's, as a real release
changes its own code along with its names. Each break fails at least the test the scenario names
for it, and with every expected solution applied the tests pass under the simulated release and
under today's Qt (checked before the drill was published).

**How it runs** (`tools/automat-drill.py`, `automat-drill.yml`; no AI, no AI key):

1. `start` makes, for each scenario, the branch `automation/update/drill-<name>` from `main`
   with one commit `update: drill-<name> <from> -> <to> (no AI)` that only adds the marker
   `tools/automat-drill.active` and writes the scenario's breaks into `tools/automat-drill.json`
   (a candidate of the full chain: `tools/update-candidates.py` knows the ids `drill-*`, never in a
   daily plan, so it holds back no real candidate). It opens the draft pull
   request "DRILL: ..." with the label `automat-drill`, starts its Tests, Security and Arch Linux,
   and opens one issue "DRILL: esercitazione di AUTOMAT in corso" (nobody named or assigned).
2. In the drill's own test runs (Tests, the Security tests, the automatic fix's job `try`) the
   composite action `ike-test-env` sees the marker and installs `tools/automat-drill-shim.py`
   into that runner's Python: only a process started from the drill's checkout gets the simulated
   release (`main`'s checkout in the same job, the base of "Nothing gets worse", keeps today's Qt).
   On every other branch the step installs nothing.
3. From there everything is AUTOMAT's own: the tests fail and hand over, the plan (one problem per
   attempt, the memory, the upstream notes), the recipes, the free AIs, the
   simple chain (`automat-fix.yml`), Tests again, `tools/automerge.py` with "Nothing gets
   worse" and the AI reviewer, the retries with the reasons and the daily retry.
4. `tick` (every three hours, and as soon as `tools/automerge.py` finds a drill complete) writes
   the report into the drill's issue (an edit: no mail) and the run's summary; when every drill is
   complete, or after its hours (`hours`, 48), the final report is one comment naming the owner,
   the drill's only mail, and its issue and pull request are closed (the branch stays).

**What makes it a drill and never more** (each tested in `tests/test_automat_drill.py`):

| Where | What a drill gets |
|---|---|
| `tools/automerge.py` | judged like any other pull request, so the guard, "Nothing gets worse" and the reviewers really run; where it would merge, the verdict is "drill": a note on the pull request ("complete"), and the report is asked; `merge_it()` refuses one; no comment names the owner; never rebuilt by the daily maintenance |
| any one mark | the branch `automation/update/drill-*`, the title `DRILL...`, the label `automat-drill`, the file `tools/automat-drill.active` |
| `tools/release-notice.py` | never listed, neither as a change nor as an update still being retried |
| `tools/maintenance-ledger.py` | never an entry (its branch is no update) |
| `tools/autofix-plan.py` | fixed like a candidate, with its scenario's attempts per day (`attempts_per_day`, at most 12; a real candidate keeps `FIX_ATTEMPTS`); its Security run opens no security branch; what would open an issue is retried instead |
| `tools/upstream-diff.py` | "What changed upstream" is the scenario's release notes, from `main`'s copy, with no network |
| AUTOMAT's memory and the quotas | the attempts are recorded under the drill's branch name, and the drill uses the real free quotas (its share is in the report); since 2026-11-24 it is background work: only what real updates leave, never while one is pending ("Real updates first", below) |

**The report** says, for each break: fixed or not (its tests in the junit results of the last
Tests run), by which provider or recipe and at which attempt (the first `autofix:` commit after
which its tests passed, its `Author:` line), after how many hours; the attempts of AUTOMAT's memory
with how each ended (the guard's rule, the reviewers' reasons); the reviewers' verdicts; the checks
of the last commit, and "Nothing gets worse" on it and on every commit an AI or a recipe wrote; the
free quota the drill used per provider. At the end it adds the expected solutions, to judge the drill.

**What only the live run shows**: whether the free models find the fixes; how many attempts and
how much quota they use; whether the reviewers approve; the real duration of the runs; what the
Arch Linux job says of fixes that forgot the fallback; whether GitHub starts the pull request's
own checks (with the owner's `IKE_WORKFLOW_TOKEN`) or the dispatched ones.

### Real updates first, and every day's free quota used (2026-11-24)

**Simplified on 2026-12-02, the owner's decision: ask, and believe the provider's answer.** What is left of
this section is the order of the work: classes 1 and 2 may always ask; classes 3 and 4 wait while work of
class 1 or 2 is pending (below), class 4 also while a release is in preparation or waits for its
signature (`release_work`; class 3 never since 2026-12-07), and otherwise ask at any hour, each provider until it says its quota is over. The leftover
window, the share of one candidate, the reviewers' reserve and the drill's temporary exception to the window
(`drill_any_hour_until`, 2026-11-27) were removed; they are kept below as history.

The owner's decisions of 2026-11-24, in the owner's words: "use the free AIs every day, always when
needed, above all for real updates; what is left goes to self-evolution, drills etc.", and then:
**real updates may use all of the free quota, at any time; what they leave each day goes to
self-improvement** (the drill, the replay bench, self-evolution, and the CI's updates after the real
ones). There is no fixed share. Still free providers only, no cost, nothing weakened; it only decides
**who gets a free quota first**. The rules are in `tools/ai-quota.py` (the Budget every AI call already
goes through), the numbers in `tools/ai-quota.json` (`"priority"`, and each provider's `"reset"`); the
proofs are `tests/test_automat_priority.py`.

**Four classes**, by the branch of the work (`priority_of`; the prefixes are data, each must end in `-`
or `/`, and a real update's branch can never be made background):

| Class | What | Branches |
|---|---|---|
| 1 | security fixes | `automation/update/security-*` |
| 2 | updates of what ships to users: the engine and ad-blocking crates, uBlock Origin's scriptlets, the filter lists, Python and Qt, the Breeze icons, a fix of `main`; anything unknown too (never starved; a trial started by hand has no prefix of its own and counts here) | every other `automation/update/*`, `automation/builder/*`, `automation/autofix-main` |
| 3 | updates of the CI and the tools | `automation/update/ci-*` |
| 4 | background: the AUTOMAT drill, the replay bench, self-evolution | `automation/update/drill-*`, `automation/bench/*`, `automation/evolve/*` |

**Classes 1 and 2 may always use all of every free quota**, at any time: nothing but the provider's own
answer that its quota is over stops them (until 2026-12-02 also two rules of the prediction: a fix started
only when two other providers could review it, and while another real update was pending a candidate took
at most half of a provider's day, `share_per_candidate`). Security fixes come first in the
order of the work: the daily check starts the work waiting in the ledger by class (`tools/ai-work.py`).

**Classes 3 and 4 get what real work leaves** (`priority_why`):

- **never while work of class 1 or 2 is pending or retrying**, and they pause at once when one appears
  (also their reviews). Pending (`pending_all`): an open pull request of the automation whose last commit
  has a run that is not green (failed, cancelled, running, or not readable; only the newest run of each
  workflow counts, so a cancelled run that was run again does not), read by the plan of `autofix.yml`
  with GET calls (`tools/ai-quota.py pending`) and handed to the agent and the reserves
  (`--quota-pending`, with `--quota-memory`); and a row of failures in AUTOMAT's memory (`streak`) of
  the last `pending_days` (2) days. **Fail closed**: when the plan cannot read GitHub the list is
  `unknown` (also when it is missing; nothing pending is `none`), and the background pauses; real work
  never waits for it (the drill's tick and the reviewers' budget, `ai-review.yml`, do the same). Every merge of the automation ends its branch's row
  (`tools/automat-memory.py merged`, also with no AI fix). A row whose branch has no open pull request
  and whose newest pull request was closed strictly after the row's last failure (full times: the row
  keeps the time of its last failure, `at`) is left out of the priority: `closed` (run by `automerge.yml`
  on each of its runs) only marks the row, never deletes it, so the row of failures
  stays; a new failure clears the mark. The long-lived branches
  (`automation/autofix-main`, `automation/audit`) are never closed: a
  broken `main` whose fix is retrying stays pending. The writers of the data branch (the automatic fix's
  record, the merge's) wait in no concurrency group (GitHub cancels a waiting job when a third arrives):
  each makes its record from the branch's newest commit, writes only what changed, makes it again when
  its push is not a fast-forward or the branch could not be read (six tries), and warns when it could
  not;
- **never, for background work (class 4), while a release is in preparation or waits for its signature**
  (an update of the CI or the tools never waits for it since 2026-12-07; `release_work`: read by the
  replay bench's workflow since 2026-12-01; `Budget` and `background_status` take it as `release`);
- (until 2026-12-02, removed with the prediction) **only in the provider's leftover window**
  (`leftover_window`): the last `release_hours` (3) hours
  before its own reset, never while its day has more than that left. For a reset a person verified, the
  provider's own reset header, when it gave one, counts more than the data file (a reset it gave that is
  already past is rolled forward by whole days). One not verified is more
  careful: the later of the data file's reset time (its `"reset"`, even unverified) and the header's, and
  never during the real day's `maintenance_window` (04:00-12:00 UTC: the security tests, the daily check
  and candidates and their automatic fixes). Then they may use **everything left**, with no margin: the
  provider's own limit is the only one.

**A very large update does not eat everyone's quota** (the owner, 2026-12-07). The row of failures counts
the failed rounds since it began (`n`, on any error signature; a merged fix ends it). An update (class 2)
whose row reached `many_failures` (20, data: `"priority"` in `tools/ai-quota.json`) asks a provider only
while no other work of class 1 or 2 is pending (`long_retried`, `Budget.waits_behind`, with
`--quota-memory`). It is never starved and never closed: it never waits for itself, for another update
with as many failed rounds, nor for a list that could not be read; it is retried every day like the rest,
and the owner is told once in the maintenance ledger's comment ("many attempts without a fix; tried after
the other updates, still retried every day").

A paused fix ends "budget", which is "deferred": it waits like any fix that found no free
provider, and nothing is lost. **Each provider's use is counted on its own day** (`provider_day`: the date its day began in
its own zone; Gemini's day ends at midnight in California, the others' at midnight UTC), so what is
"left" is what is left of the provider's own day. **A quota answer (429) to work of class 3 or 4 never
spends the provider for classes 1 and 2** (`spent_low`): real work still asks it; money asked (402) spends
it for everybody.

**Not verified**: none of the four reset times could be checked on 2026-11-24 (the providers' pages could
not be reached); each says so (`"verified": false`) with what it rests on. Since 2026-12-02 a reset only
says when a provider that answered its quota is over is asked again.

**OpenRouter: one provider for all its free models.** Every `:free` model counts against one quota of
the account, never one per model (`"shared_free_models": true`; the provider is "OpenRouter", whatever the
model). At the start of each run that holds the key (the reserves, the reviewers)
`GET https://openrouter.ai/api/v1/key` (`tools/ai-providers.py` `OPENROUTER_KEY_INFO`) is read with the
key, following no redirect, for `is_free_tier` only (`account_tier`); when the account is not on the free
tier the signing notice says "OpenRouter account is not free tier". Money in the answer (usage, limit:
credits) is never read as requests. Its day is over when its own 429 says "free-models-per-day" (until
2026-12-02 the documented cap of 50 requests a day was also counted down). Which models are used is
unchanged.

**The drill respects it** (`tools/automat-drill.py`, `automat-drill.yml`, every three hours): its report
says whether the drill may use the free AIs now or is paused for real updates (naming them, read from
the open pull requests too); the tick starts a drill's fix the budget held
back again (`autofix.yml`, work `run/<id>`) only when background work may run, no automatic fix runs or
waits, the failure is at least two hours old, once a day per failed run (the plan's attempts per day still
count). The signing notice shows, per provider, what real work and the background used today.

**Antigravity and the background** (until 2026-12-02): one session of the agent counted ten requests of
Gemini's estimated day; since then nothing is counted down, and Gemini is asked until it says its quota is
over.

### No deadlock of the free quotas (2026-11-25)

A real jam, found on 2026-11-25: PR #111 (`automation/update/lists-2026-11-22`) was "retrying", yet for
three days no attempt landed, because every provider was skipped for a reason of its own and so nobody
was ever asked: Antigravity by the rotation (the attempt started with Z.AI), Z.AI as "spent today" (a
429 of **concurrency**, Z.AI's code 1302, was one of its "day words"), OpenRouter by the reviewers'
reserve (no other provider had room for a review that day), Groq because the request (7,678 tokens) was
larger than its limit of 6,000 tokens a minute, which no later day could change. The owner's rule is
that nothing stays behind, so none of these may hold forever. What changed (`tools/ai-quota.py`,
`tools/ai-quota.json`, `tools/autofix-reserve.py`, `tools/autofix-agent.py`; the proofs, with a drill
of that day's four reasons, are `tests/test_automat_deadlock.py`):

- **A request is fitted to the provider's minute** (`fitted`, `compact_message`): when it is larger than
  the provider's limit of tokens per minute, it is made smaller, deterministically: the rules stay
  whole; the end of the failure and the plan's notes (the reasons earlier fixes were refused among them)
  each keep their share; the names of the files to change, and whole files to change while they fit; the
  code around the failure takes what is left; the answer may shrink to `MIN_ANSWER` tokens. Only when
  even that cannot fit is the provider skipped, with that reason ("even the smallest request ...").
  An answer asked again is fitted the same way. A provider that answers 413 or 429 with its
  limit per minute ("Limit 6000") teaches it (`learned_minute_tokens`): it is kept in the day's record
  and the request is fitted to it and asked again.
- **A 429 says which limit** (`rate_limit_scope`): the day's quota only when the provider says so in its
  words and not of a minute, when its own headers say nothing is left of its day, or when it asks to
  wait more than an hour; a limit per minute, of concurrency or a busy service (`minute_words`, and for
  Z.AI its codes 1302 and 1305, matched only as its `"code"`) is waited out and asked again in
  the same run (at most `MINUTE_RETRIES` times, each wait at most `MINUTE_WAIT` seconds). When nothing
  says which, it is a minute: one more request tomorrow costs less than a provider lost for a day. A 503
  is asked again after 5, 15 and 45 seconds (`BACKOFF`, or its own short `Retry-After`).
- (removed on 2026-12-02 with the reviewers' reserve itself, the owner's decision: ask and believe the
  provider's answer) **The reviewers' reserve has a way forward** (`Budget.way_forward`): when the reserve alone would leave
  every provider unasked, a second pass asks the one whose fix leaves the most reviewers with room today
  (the attempt's order breaks a tie). The fix is written now and **its two independent reviews come on a
  later day**: the reserve only decides when, never whether. The verified merge still requires the
  status `ai-review` of two (three for tier B) independent providers on that very commit, so the fix
  waits on its branch, and the review is asked again every day until it comes. The fix's summary
  and the status of the run say so (`reviews_deferred`). Never for background work (classes 3 and 4
  simply wait), and never when fewer providers than the reviews need could ever review it (a key, not
  marked unavailable). A review now counts within the provider's own minute (`review_size`): Groq, with
  6,000 tokens a minute against the reserve's 9,000, never counted as a reviewer.
- **The rotation never skips the only provider with room**: a later attempt still starts with the next
  provider, unless no reserve can be asked (now, or with its reviews later) and Antigravity can: then
  Antigravity goes on. Not rotated, Antigravity keeps the reviewers' reserve as before while a reserve
  can be asked, and takes the way forward itself only when none can.
- **The watchdog** (`ran --component`, `days_unasked`, `stuck_text`): each run of the automatic fix
  records its branch as asked or unasked for the day in `quota.json`; a branch that asked nobody for two
  days in a row (`UNASKED_DAYS`) is said plainly, in Italian, in the reserves' message (which reaches the
  pull request), as a warning of the run, by `ai-quota.py show`, and in bold in the signing notice
  before the updates still being retried. Nobody is mailed for it. A run whose attempt started with a
  reserve (rotated) and asked nobody now counts as a day with no provider too.

- **The stall of 2026-11-25 afternoon** (run 45625320020, PR #111 again): Z.AI was still "spent today"
  from a mark written before the reading of its codes was fixed, and every OpenRouter model failed: five
  answered 429 (the run waited 61 s on each, model after model, as if the whole account were blocked) and
  the reasoning models gave no text ("no JSON object in the answer"). It was **not** the account's privacy
  setting: that answers 404 "No endpoints found matching your data policy", which the reserve says
  plainly (`DATA_POLICY`). What changed: a mark "spent today" carries the time it was written
  (`spent_at`) and is **checked again with one request after `SPENT_RECHECK` (3 hours)**; a mark with
  no time (written before this rule) holds for its day as before; only "it asked for money" never expires (`mark_expired`). A 429 of one
  free model's pool upstream (`model_words` in `tools/ai-quota.json`: "rate-limited upstream") moves to
  the next model at once and holds back none of OpenRouter's other models (`per_model`). Every error now
  shows the provider's own words in the log (`error_words`, URLs and keys removed), so the next stall
  says which limit it was. OpenRouter is asked for little reasoning, not sent back
  (`"reasoning": {"effort": "low", "exclude": true}`), and an answer cut off before its text says so
  (`cutoff`) instead of "no JSON object".
- **The reasoning that left no answer** (2026-11-27, run 45983654916, PR #111): with the stall gone, nine of
  eleven free models were asked and almost all were cut off, their whole answer spent on reasoning. Each
  provider is now asked for little reasoning with its own parameter, and a model cut off is asked once more
  with its reasoning off (`reasoning_params`: OpenRouter `reasoning.effort` "minimal", then "none"; Z.AI
  `thinking: {"type": "disabled"}`; Groq `reasoning_effort` "low" for gpt-oss, "none" for Qwen 3.8 27B;
  read on each provider's page that day). A model whose reasoning is mandatory refuses "none" (HTTP 400):
  the next model is asked.
- **Gemini's real quota, learned** (2026-11-25): Google publishes no numbers for the free tier ("can be
  viewed in Google AI Studio"). Gemini's 429 names the limit it hit and its value (`google.rpc.QuotaFailure`:
  `quotaId` `GenerateRequestsPerDayPerProjectPerModel-FreeTier`, `quotaValue`): `learned_quotas` reads it,
  and `Budget.learn` keeps a `PerMinute` token limit as its minute, from the reviewers' calls and from
  Antigravity's errors alike. (Until 2026-12-02 it also kept the daily value as Gemini's day limit of
  requests; since then nothing is predicted from it.)
- **What is learned stays** (2026-11-27): a limit per minute a provider said itself (its headers, its 429's
  own numbers) replaces the estimate of `tools/ai-quota.json` also on the next days (`Budget.last_seen`: the
  latest of the days AUTOMAT's memory keeps), until the provider says otherwise.

**From the providers' own pages** (read on 2026-11-25 on each provider's own page or code: every
provider in `tools/ai-quota.json` has `source_urls`, `source_verified_on` and a `signals_source` or
`words_source` that says what each value rests on). `source_verified_on` is the day the value was read
on the provider's page. It is not a person's check, so `"verified"` stays `false`: the file's rule is
that a person verifies a number.

- **Gemini** (`ai.google.dev/gemini-api/docs/rate-limits`): limits are per project, not per key; the
  requests of a day reset at midnight Pacific; no free numbers are published for the text models any
  more (careful values stay). Which limit a 429 is comes from Google's own gemini-cli code, not from
  the documentation: a quotaId with `PerDay` or `Daily`, or `limit: 0`, is the day, read before a
  short retryDelay; a retryDelay over 300 seconds is the day too (`day_wait_seconds`). The new
  Interactions API names them (`rate_limit_exceeded`, `too_many_requests`: a minute; `quota_exceeded`:
  the day). `MODEL_CAPACITY_EXHAUSTED` is a busy model (the next model).
- **Groq** (`console.groq.com/docs/rate-limits`): `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and
  `qwen/qwen3.8-27b` take 30 requests and 8,000 tokens a minute, 1,000 requests and 200,000 tokens a
  day on the free plan, per organisation; `x-ratelimit-*-requests` is always the day's,
  `x-ratelimit-*-tokens` always the minute's; `retry-after` only on a 429. The wording of the 429's
  message ("per minute (TPM)", "per day (RPD)") is not shown on the official pages.
- **Z.AI** (`docs.z.ai/api-reference/api-code`): every limit is a 429 and only the string
  `error.code` tells which: 1302 (rate limit) and 1305 (overloaded) wait; 1308, 1309, 1310, 1311,
  1313 and 1314-1321 are not asked again today; 1113 asks for money. 1303 is not on Z.AI's list. The
  free models are `glm-4.7-flash` (200K of context, 128K of output) and `glm-4.5-flash`; no number of
  their limits is published.
- **OpenRouter** (`openrouter.ai/docs/api-reference/limits`): 20 requests a minute and 50 a day for
  all its free models together (1,000 a day only after 10 credits bought: none), failed requests
  count, the day ends at 00:00 UTC. The documented 429 says only `error_type: rate_limit_exceeded`,
  for a minute and a day alike; its `X-RateLimit-*` headers come only with a 429 (also inside
  `error.metadata.headers`) and are read as the minute's. `limit_source`
  (`openrouter_free_tier_per_minute`, `upstream_provider_shared_pool`: a minute;
  `openrouter_free_tier_daily`: the day) is shown only on OpenRouter's blog: not verified. A 404 "No
  endpoints found matching your data policy" is the account's privacy setting, not a quota and not a
  model that is gone: the message says so plainly and the other providers go on.
- **Kilo** (`kilo.ai/docs/gateway/usage-and-billing`, read on 2026-12-03, the fifth provider): free
  models are rate-limited by IP, keyed or not, 200 requests an hour for all of them together; its 429
  ("Rate limit exceeded for free models") has no Retry-After and is longer than a run, so Kilo is left
  alone and asked again after `SPENT_RECHECK`. 402 "Insufficient balance" asks for money (never again);
  503 is one model's provider unavailable (also an upstream 402): the next model. See
  `docs/automat/KILO.md`.
- **OpenCode** (`opencode.ai/docs`, read on 2026-12-05, the sixth provider): no number is published; the
  limit of the free use answers 429 "Free usage limit reached" with a wait of hours, so OpenCode is left
  alone and asked again after `SPENT_RECHECK`. See `docs/automat/OPENCODE.md`.
- **Cloudflare Workers AI** (`developers.cloudflare.com/workers-ai/platform/pricing`, `/limits`, `/errors`, read on
  2026-12-06, the seventh provider): 10,000 neurons a day for every model together, reset at 00:00 UTC; on the
  Workers Free plan nothing more can be bought. Neurons are priced per model and per token, so the day holds
  from about 8 requests (Qwen 3.8) to about 60 (GLM 4.7 Flash). 429 code 3036 is the day's (left alone until the
  reset), code 3040 one model's capacity (the next model). See `docs/automat/CLOUDFLARE.md`.
- **Cline** (tried and taken out, 2026-12-06): its free models were added on the owner's order and tried the
  same day. The weekly check's tiny question was answered by one free model of three; on the bench, with a real
  question, of three models its own list showed free (price zero, ":free") one gave no answer (HTTP 500, then no
  answer in time), one was not served (HTTP 404) and one asked for payment (HTTP 402). Nothing was spent: AUTOMAT
  stops at the first request for payment. A provider whose own list of free models does not prove them free
  cannot be kept under the owner's rule of zero cost.
- **The default models** (`tools/ai-providers.py`): Antigravity and the Gemini API `Gemini 4 Hydrogen`,
  then 3.8 Flash, 3.6 Flash, 3.5 Flash Lite (Antigravity's free plan keeps only Gemini 4 Hydrogen after
  2026-11-30; a model that is no longer offered, `MODEL_GONE`, makes way for the next one instead of
  stopping the agent); Groq `openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `openai/gpt-oss-20b`; Z.AI
  `glm-4.7-flash`, `glm-4.5-flash`; OpenRouter rebuilt from its own list each run (see "Reserves" below);
  Kilo none until the bench admits one (`KILO_CANDIDATES` are tried there); OpenCode every free chat model
  of its public list, the listed ones first; Cloudflare `CLOUDFLARE_MODELS` while the account's own list shows
  them on its free allocation.

### PyQt's API compared from its wheels (2026-11-27)

AUTOMAT block 2. PyQt6 and PyQt6-WebEngine have no repository on GitHub, so "What changed upstream" was empty
for a Qt update. `tools/upstream-diff.py` now reads the type stubs (`.pyi`) inside the two versions' wheels on
PyPI (`stub_compare`: one Linux wheel each from files.pythonhosted.org, read as a zip, never run) and gives the
AI every `Module.Class.member` removed and added, the members whose arguments changed, and the renames a
program is sure of (one removed and one added member of the same class with the same arguments:
`stub_renames`), which the recipe "renamed" of `tools/automat-recipes.py` can apply with no AI. Tried on the real
wheels: PyQt6 6.7.1 -> 6.8.0 adds 497 members and changes the arguments of 22.

### Arch's [testing], every day (2026-11-27)

AUTOMAT block 2. The daily check also reads Arch's `[core-testing]` and `[extra-testing]` databases
(`tools/check-components.py` `arch_testing_news`): when a package of the closure I.K.E. was last tested with
(or one it names) was built into them in the last `ARCH_TESTING_HOURS` (30; the database's own
`%BUILDDATE%`, so no state is kept), the job `start-arch-testing` of `daily-check.yml` starts
`arch-testing.yml` on `main`, unless it already runs. A break of a coming Qt, Python, Mesa or ffmpeg is then
found days before Arch moves it to the users; the weekly run on Wednesdays stays as the floor. An unreachable
mirror is never news.

## What runs by itself

| When | What | Workflow | Result |
|---|---|---|---|
| By hand (`gh workflow run automat-drill.yml --ref main`), every three hours while it runs | The AUTOMAT drill: a simulated major Qt release on `automation/update/drill-<name>`, fixed by AUTOMAT's real chain, never merged (no key, no AI here) | `automat-drill.yml` | The drill's pull request "DRILL: ..." and issue (label `automat-drill`), the report in the issue and the run's summary; at the end one comment naming the owner |
| Sundays, 03:17 UTC | The cleanup of the branches: those merged into `main` at their tip, fully contained in it, with no open pull request of them or based on them, older than seven days and not protected, each by compare-and-swap (no key, no AI) | `branch-sweep.yml` | The deleted branches listed in the run's summary ("The cleanup of the branches") |
| After every run of the two AI reviewers | Their use of the free quotas, added to the day's record (numbers only; no key, no AI) | `ai-review.yml`, job `record` | `quota.json` on the data branch `automat/memory` ("The free quotas") |
| Every day, 05:17 UTC | Upstream versions of the bundled components (and whether I.K.E.'s builders still accept them), Arch Linux's own packages and their whole dependency closure against what the last green `arch.yml` run on `main` tested, and the default filter lists loaded into `main`'s AdBlock engine | `daily-check.yml` | Issue labelled `components` (titled "Component incompatibility: ..." when a builder refused a new version); when anything of Arch's closure changed, `arch.yml` started on `main`; the inventory of every external component and the issue "Maintenance ledger" (label `maintenance-ledger`), see "Inventory, ledger and what is verified" |
| Every day, 06:17 UTC | One candidate per component (the full chain), each made from current `main`; a builder that refused starts its repair | `daily-maintenance.yml` | Branches `automation/update/<id>`, each with its draft PR labelled `maintenance` and its Tests, Security and Arch Linux; `automation/builder/<id>` for a builder (see "One candidate per component") |
| On every PR, every push to `main`, every candidate or fix | Lint, all the tests, the Arch package and its tests; on a commit of the automation that changes the engine, today's filter lists in its engine against `main`'s | `tests.yml` | Checks on the PR, package download `ike-browser-package` |
| When one of the three above fails, or `arch.yml` fails on `main`, on the fix branch or on a candidate | An automatic fix (for `arch.yml` only when `Tests` passed on the same commit) | `autofix.yml` | A fix on the failed branch (a candidate's own) or a draft PR labelled `autofix`, or an issue "ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (<workflow>)" assigned to the owner, which GitHub mails |
| Every push to `main`, when the daily check finds Arch's closure changed, after a merge made by itself, on every candidate and fix, and Mondays at 03:41 UTC | The whole suite and the package on Arch Linux's own Python, Qt and Qt WebEngine (`archlinux:latest`), the optional dependencies installed, and a record of the versions it tested (the whole closure) | `arch.yml` | Artifact `arch-versions` and the run's summary; a failure goes to the automatic fix (see "Arch Linux's own packages"); not a required check of the release |
| Wednesdays, 04:23 UTC, and whenever the daily check finds a package of the tested closure new in Arch's `[testing]` (job `start-arch-testing` of `daily-check.yml`, `arch_testing_news`, the last `ARCH_TESTING_HOURS`) | `arch.yml` with Arch's `[core-testing]` and `[extra-testing]` on | `arch-testing.yml` | A failure on `main` is fixed on `automation/update/arch-testing-<date>`, merged only when it passes on stable and testing |
| Every day, 04:23 UTC, and on every PR and push to `main` | The security tests with the engine's sandbox really on (as a normal user), and the RustSec advisories of every crate of the AdBlock engine | `security.yml` | Checks on the PR; on `main` the issue "Rust advisories" when one is found; since 2026-11-22 a finding goes to an analysis and a fix on an isolated branch `automation/update/security-<id>`, never on `main`, or is blocked and the owner told (see "Security findings and vulnerability sources") |
| Mondays, 07:41 UTC (the providers' check every day since 2026-12-07) | The automation itself: every scheduled check (also the Arch and security ones, 1.1.19), one tiny question to each reserve of the automatic fix, and (WP9) whether every AI provider, Gemini included, answers and is free | `health.yml` | Issue "Automation health" when something stopped, failed, waits too long, a reserve's key or model no longer works, or a provider is not free (marked unavailable: the automatic fix skips it); artifact `ai-providers` |
| Once a month | New versions of the GitHub actions used (a double check: `tools/ci-pins.py` moves them the day a release is out) | Dependabot | One PR labelled `maintenance`, for a person |
| When a check of a pull request ends, or the automation's own Tests, Security and Arch Linux runs pass on its branch (a dispatch) | The verified merge (2026-11-22): a candidate per component (`automation/update/<id>`, the workflows' pins `automation/update/ci-<name>` and the PKGBUILD's `automation/update/pkgbuild` included), a builder's repair (`automation/builder/<id>`), a fix of the automatic fix (`automation/autofix-main`) or a security fix (`automation/update/security-<id>`) is merged when it is fully verified: every check of its last commit passed (`tests`, `sandbox`, `rust-advisories`, `Arch Linux`, and "Arch Linux (testing)" for a fix of Arch's next packages), every category of `tools/test-categories.py` passed with nothing "not verified" and no required test skipped (one rule for every change since 2026-12-07), no test file changed or removed, no protected file or workflow (but the CI pins' own edit), the licences up to date, the version raised when main's is published, and never a second raise on top of an unpublished version (several merges by themselves go into the same one); the automatic fix's files also follow AUTOMAT's simple rules (`tools/automat-rules.py`), or on a candidate of the engine the wrapper's danger checks, or on a builder's branch the repair rule. Tests, Security and Arch Linux are each started on the commit when they have not run there (`ensure_runs`; the daily check's judging reaches it too, so a branch left with no run is not stuck). A fix of ChatGPT (`chatgpt/...`) that passes the simple rules is only marked ready for the owner's order. A fully verified candidate behind `main` is refreshed instead: `main` merged into its branch (CHANGELOG.md and the version files resolved as decided; any other conflict taken from `main`, "conflicts as main's", on a branch the daily maintenance does not rebuild, while a candidate it rebuilds is made again from `main`), pushed to that branch with the workflow's token, its Tests, Security and Arch Linux started again. After every merge the other open pull requests of the automation are judged again. Rules: `tools/automerge.py`, read from `main` | `automerge.yml` | Merged, then `main`'s Tests, Security and Arch Linux start and the release notice follows (one per version); otherwise one informational comment with the reason and what happens next (edited when the reason changes, never repeated), the ledger says "retrying" and it is tried again every day; ChatGPT: one comment, ready and waiting for the owner's order |
| When the tests of `main` pass (after a merge by itself: when its Tests and Security pass), and every day at 08:13 UTC | A version in `main` that is not published yet, with `tests` and `sandbox` green on its last commit | `release-ready.yml` | An issue "LA RELEASE E' PRONTA DA FIRMARE: I.K.E. <version>" (until 2026-11-22: "C'E' UNA NUOVA RELEASE IN MAIN PRONTA DA PUBBLICARE!!!"), its first line the same words and right under it the one command, in `bash -c '...'` so it is the same in any shell, with the exact command, assigned to the owner and naming the owner (GitHub mails it), listing what was merged by itself since the last release (fully verified, so the owner knows what the signature covers); a reminder comment each week; closed by itself once the version is published; never opened again for a version whose notice the owner closed |
| When one of AUTOMAT's runs ends (Tests, Security, Arch Linux, the automatic fix, a round) | AUTOMAT's own clock (2026-12-19): every scheduled workflow above whose time went by 30 minutes ago with no run of that work since is started by dispatch on `main`; GitHub's own scheduled run goes first, a workflow turned off stays off, and a workflow that tells a schedule from a dispatch gets the input `schedule` (the time it stands in for) and a run named `<name> (clock)` (JAMS.md 36) | `automat-clock.yml`, `tools/automat-clock.py` | The scheduled work runs even when GitHub starts no scheduled run |
| Before any AI is asked, in every round of the automatic fix | AUTOMAT's own repair with no AI (2026-12-19): licence files that no longer follow the engine's crates are written again by main's `tools/third-party.py`, and a test an AI adapted in a way the rules refuse goes back to `main`'s; one commit `repair: ... (no AI)`, pushed with the refresh when the branch was behind `main`; the verified merge accepts it only for the licence files and tests that are `main`'s again (JAMS.md 37) | `automat-fix.yml` (prep, decide), `tools/automat-repair.py` | A generated file out of step costs no AI request |

### The tests in parallel jobs (2026-11-24)

The owner's priority (AUTOMAT block 1, step 1): one round of `tests.yml` took
about 40 minutes and one of `arch.yml` 70 to 90; nothing of the chain above
can go faster than its tests. Since 2026-11-24 both split the suite across
parallel jobs, with no test lost and no gate weakened:

- `tools/shard-tests.py` splits it by whole test files, balanced by the
  durations in `tools/test-timings.json`, the same way for the same files;
  each file in exactly one shard. The number of shards is `SHARDS` at the top
  of each workflow (since 2026-12-06: 8 for the sources in `tests.yml`, 7 for
  the installed package in `arch.yml`).
- `tests.yml`: `tests shard k/N` (the suite on the sources; until 2026-12-06
  also `tests installed k/N`, the same suite again against the package on
  Ubuntu, a copy no user runs: since then the installed package runs on Arch
  Linux only, the copy Arch's users run), `tests checks` (lint, the licences, the Rust
  tests, the test that must fail, "No tests lost", the filter lists, "Nothing
  gets worse", once per commit), `tests of the starting commit` (on the
  automation's and ChatGPT's branches) and **`tests`, the gate**: main's
  required check, the job `publish.py`, `release-ready.yml` and the verified
  merge read. It runs whatever happened before it, and passes only when every
  job passed and every test pytest collects (an independent collection in
  `tests checks`, and each shard's own) ran exactly once across the shards
  (`tools/shard-tests.py verify`: a test missing, run twice, run in the wrong
  shard or not collected, a shard missing, failed, cancelled or of another
  commit all fail it; passed, failed and skipped all count as run). The steps
  `tools/test-categories.py` reads keep their names on the job `tests`:
  "Tests" is the gate's completeness check, and every other one ("Lint", "Licences", "No tests lost", "Arch
  package", "Nothing gets worse"...) restates the outcome of that very step in
  the job that ran it (skipped there, skipped here: not verified). The gate
  writes the run's `test-results` (the merged `junit.xml`, `summary.json`,
  "Nothing gets worse"'s report) as before, and only from every shard's
  results; `arch.yml`'s gate writes its own (the merged
  `junit-installed.xml` and its `summary.json`), whose skipped tests the
  category "installed" reads (`tools/maintenance-ledger.py` `commit_skips`).
- `arch.yml`: in Arch's container, `Arch Linux installed k/N` (each builds the
  package with makepkg and installs it with pacman; since 2026-11-29 the one
  suite on Arch: the sources run in `tests.yml`) and `Arch Linux styles` (the widget styles, an independent
  collection of the tests, and the record `arch-versions` of the daily check);
  the engine's crates and build are kept in GitHub's cache by its Cargo files, its
  sources and the Rust compiler (how every cache of the runners is named, and why:
  docs/review/ci-cache-audit-2026-12-07.md). Every part installs the same packages: the job
  `Arch Linux plan` picks one day's snapshot of Arch's repositories in the Arch
  Linux Archive (today's when it is there, else yesterday's; with
  `[core-testing]` and `[extra-testing]` for `arch-testing.yml`), every part
  reads the package databases from it alone and takes the packages from Arch's
  mirrors while they still have that version, else from the archive (when the
  archive does not answer, Arch's mirrors as they are, with a warning). The job
  **`Arch Linux`** is the gate, as above, and also fails when the parts did not
  all record the same Arch packages, or a part's record is missing.
  `arch-testing.yml` calls it as before.
- What a shard records and the gate checks (`shard.json`): the commit, the run
  and its attempt, the installed copy tested and the package's sha256; the gate
  refuses results of another commit or run, an installed shard with no
  installed copy or with another package than "tests package"'s, a source shard
  that tested an installed copy. The installed shards are held to the same
  independent collection as the sources. A shard whose files are all skipped
  whole at collection passes (pytest's "no tests"), and their skips still count.
- The automatic fix (`tools/autofix-plan.py`, `GATES`, `without_gate`,
  `gate_alone`): when a part failed, the gate's failure only says so again and
  is set aside; the plan reads the part's failed steps and log, so a test that
  failed once in a shard runs once more before any AI, and a runner's or
  pacman's failure in a part runs once more too. When the gate failed alone (a
  part cancelled or out of time, results missing, a test that did not run
  exactly once, the Arch parts on different packages) the whole run runs once
  more (`gh run rerun` of every job); what follows is the rule of 2026-12-07
  ("Nothing gives up"). A cancelled run is not handed over (`!cancelled()`)
  and the plan skips it.
- Refreshing the durations (they only balance the shards; the gate checks
  completeness whatever they say): download `test-results` of a green run and
  `python3 tools/shard-tests.py timings --junit junit.xml --junit junit-installed.xml`.

## Components followed

`tools/check-components.py` checks (each line is one candidate, or a small
group of them, `--only <id>`):

| Component | Candidate | Version written in | What triggers an update |
|---|---|---|---|
| adblock-rust, the AdBlock engine library | `adblock` | `ike-adblock/Cargo.toml`, `ike-adblock/src/lib.rs`, `ike-adblock/Cargo.lock` | A newer stable release on crates.io |
| The engine's other crates (serde_json and every crate pyo3 and adblock bring, psl's list of public suffixes included; 1.1.19) | `crates` | `ike-adblock/Cargo.lock` | A newer compatible version of any of them (`cargo update`, the requirements as they are, adblock kept at its exact version) |
| pyo3, the bridge to Python | `pyo3` | `ike-adblock/Cargo.toml`, `ike-adblock/Cargo.lock` | A new release line: the requirement is raised (the automatic fix may adapt I.K.E.'s wrapper) |
| A new major version of another direct crate of the engine (serde_json 2, ...) | `crate-major-<crate>` | `ike-adblock/Cargo.toml`, `ike-adblock/Cargo.lock` | Its requirement in `Cargo.toml` is raised, then `cargo update`; the automatic fix may adapt the wrapper. A major version of a crate only adblock brings (thiserror 2, rand, selectors...) cannot be taken by I.K.E.'s requirements: it comes with a new adblock, which is its own candidate; the ledger keeps it as retry-later, looked at again every day |
| uBlock Origin scriptlets | `ubo-scriptlets` | `ike/resources/ubo-scriptlets.json` | The rebuilt scriptlets differ, not merely a new upstream commit |
| Dark Reader's lists (its extension's site fixes, dark sites and detector hints, from its repository on GitHub; its engine left I.K.E. in 1.1.30) | `darkreader` | `ike/resources/darkreader-data.json` (`tools/build-darkreader-lists.py`) | **No candidate**: the browser fetches the lists itself once a day (`ike/darklists.py`), without GitHub; the daily check only notes "lists changed (the browser fetches them itself)" and still checks that they build safely. The bundled copy only serves a new profile or one that could not fetch them yet (see "Dark Reader's lists" below) |
| KDE's Breeze icons, the icon set "Breeze (KDE)" (only the icons I.K.E. uses; 1.1.24) | `breeze-icons` | `ike/resources/icons/sets/breeze/` and its record `breeze-icons.json` (`tools/build-breeze-icons.py`) | A newer stable release tag (`v*`) of KDE's breeze-icons whose rebuilt icons differ from the ones in use, not merely a new tag; checked every day. A release that lost an icon I.K.E. uses is "builder refused" (below) |
| Brave's debounce list (skipping a tracker's stop on the way to a page, AMP pages; read by `ike/debounce.py`) | `brave-debounce` | `ike/resources/brave-debounce.json`, its commit and sha256 in `components.json` (a plain download, `tools/component-manifest.py`, `"fetched_by_browser": true`) | **No candidate** (1.1.34): the browser fetches the list itself once a day (`ike/debounce.py`: https from raw.githubusercontent.com only, no cookies, a size cap, JSON of rules only, refused when more than a fifth of its rules break I.K.E.'s limits or it is much shorter than the bundled copy, the last good copy kept); the daily check only notes a newer commit "(the browser fetches it itself)". The bundled copy, still checked against its sha256, serves a new profile or one that could not fetch the list yet |
| The packages of the automatic tests: Qt's wheels; pytest, ruff and theirs; the other libraries | `test-qt`, `test-tools`, `test-libs` | `tools/test-requirements.txt` | A newer package set on PyPI (no new version of I.K.E.: nothing ships) |
| The workflows' pins: every GitHub Action, every cargo tool (cargo-deny), setup-python's and setup-node's versions, the Rust toolchain, GitHub's Ubuntu runner (to the one GitHub names `ubuntu-latest`), the npm program an action installs (OpenCode's) | `ci-<name>` | `.github/workflows/*.yml`, `.github/actions/*` (`tools/ci-pins.py`) | A newer release (see "The workflows' pins") |
| The Translation Engine's runtime: CTranslate2 (without Intel MKL), the libraries it is built with (oneDNN, pybind11, its submodules spdlog and cpu_features; 2026-12-07), SentencePiece (1.1.41) | `translate-runtime` | `tools/build-translate-runtime.sh` (and the licence line of `tools/translate-models.py`), `ike/resources/translate-catalog.json`, `ike/translatehw.py` (its `PYTHON_TAGS`) | A newer stable CTranslate2 tag, a newer release of a library it is built with within the major version CTranslate2 names (`LIBRARIES` of `tools/translate-update.py`), a SentencePiece with a wheel for every Python the runtime ships for, or Arch Linux's new Python as soon as SentencePiece has its wheel (2026-12-07: the translation never stops working for the users); checked every day. See "The Translation Engine" below |
| The Translation Engine's models: OPUS-MT, Helsinki-NLP (1.1.41) | `translate-models` | `tools/translate-models.py` (the pinned revisions), `ike/resources/translate-catalog.json` | A change on Hugging Face of a model's weights, tokenizer or configuration (not of its card or README), the licence unchanged; read every day |
| What the browser keeps current by itself with `ike/ownfetch.py`: Dark Reader's lists, Brave's debounce list, Mozilla's revocation lists (CRLite) (2026-12-07) | none: `browser-<module>` rows of the daily check | the browser's profile | **No candidate**: every day `tools/check-components.py --browser-fetches` (`daily-check.yml`) finds every module of `ike/` that fetches with `ike/ownfetch.py` and runs its own `fetch()` and reader on today's upstream data (`BROWSER_FETCHES`), with the browser's User-Agent and no Qt. A refusal (a new format, a moved file, a rotated key, data the reader's limits refuse, CRLite lists older than its 10 days) fails the daily component check as an error of AUTOMAT's own tool does, and the simple chain repairs the browser's reader on main; the network is "source unreachable", tried again the next day. A module that fetches and is not in `BROWSER_FETCHES` is an error of the tool, and the inventory's record of it has no update path (the guard fails) |
| The PKGBUILD's depends, optdepends and minima | `pkgbuild` | `PKGBUILD` (`tools/pkgbuild-sync.py`) | A module, Qt module or program the code uses and no package declares, a package needed at run time that is only optional, or a `# needs: <package> >= <version>` the code declares (see "Arch Linux's own packages") |

The browser itself runs on Arch Linux's `qt6-webengine`, updated with the
system (`sudo pacman -Syu`); the Chrome version presented to sites is the one of
that engine. Filter lists and user
scripts update themselves inside the browser (the daily check loads today's
lists into the bundled engine: see "The default filter lists" below).

### The Translation Engine (1.1.41)

`tools/translate-update.py` is AUTOMAT's own tool for the runtime and the models of the Translation Engine; no
AI, no person, the owner only signs:

- **check** (`tools/check-components.py`, its checks `translate-runtime` and `translate-models` every day): CTranslate2's tags (`git ls-remote`), the libraries it is built
  with (`LIBRARIES`: oneDNN, pybind11, and its git submodules spdlog and cpu_features, each by its GitHub tags),
  each at its newest release of the major version CTranslate2 names at its tag (oneDNN: its
  `python/tools/prepare_build_environment_linux.sh`; pybind11: `python/install_requirements.txt`; a submodule:
  the release tag of the commit its tag names, read with GitHub's API), never older than the pin; a newer major
  waits until CTranslate2 names it and is said in the note (2026-12-07: CTranslate2 4.9.2 built with oneDNN
  3.14.2, spdlog 1.17.0 and cpu_features 0.11.0 instead of the 3.4.0, 1.10.0 and 0.7.0 it names translates the
  same on the SSE4.1, AVX and AVX2 paths and runs the real worker in its sandbox); a version this tool cannot
  read is an error of AUTOMAT's own tool, never a silent wait. The headers CTranslate2 carries in its own
  repository (`third_party/BS_thread_pool.hpp`, `avx_mathfun.h`, `avx512_mathfun.h`) come with its tag.
  SentencePiece on PyPI (a wheel and its
  sha256 for every Python ABI the runtime ships for, else it waits), Arch Linux's Python (a new ABI is said: it
  needs the runtime built for it). For the models, Hugging Face's API (`/api/models/Helsinki-NLP/<repo>/revision/
  <rev>?blobs=true`): the content ids of the files the conversion reads (the weights, the SentencePiece models,
  `vocab.json`, the configuration files) at the pinned revision and at `main`; the same files means a change of
  documentation only, no update. A licence other than the pinned one keeps the model and is said. The model made
  from a Tatoeba-MT archive (English to Korean) is pinned by its sha256: the archive never changes.
- **apply**: only the pins change (`CT2_VERSION`, `CT2_COMMIT`, `ONEDNN_VERSION`, `PYBIND11_VERSION`,
  `SPDLOG_VERSION`, `CPU_FEATURES_VERSION`, `SPM_VERSION`, the `SPM_SHA256` block, and the versions of the
  catalog's licence line; a model's revision). `translate-engine.yml` and `daily-maintenance.yml` read the
  CTranslate2 version of the converter from the build script.
- **build** (`daily-maintenance.yml`, the candidate's job, after the version is set): only what changed is built,
  for the release of the candidate's version (`tools/translate-models.py --keep`: every other model keeps its
  address, version and hash). A new runtime: built (`tools/build-translate-runtime.sh`), then run on a published
  model of every kind of the catalog (shared vocabulary, separate vocabularies, a target token), forced on the
  SSE4.1, AVX and AVX2 code paths (`CT2_FORCE_CPU_ISA`, `DNNL_MAX_CPU_ISA`: the code of an old processor on
  GitHub's processor, said as such), against the published runtime: quality on the AVX2 path (chrF on I.K.E.'s
  samples, at most 5 points lower) stops the candidate; the old processors' paths, speed (30% slower, the fastest
  of eight rounds) and memory (25% more) are measured and listed in the candidate's pull request, never a reason
  to stop it (the owner, 2026-12-07); then the real worker in its sandbox (`tests/test_local_translate_worker.py`)
  for each Python; no model is converted again. A changed model: converted and tried on sample sentences
  (`tools/translate-models.py`), then measured against the published model on the same sentences, its quality
  stopping it, its speed and memory reported. A failure stops the candidate: the published files keep working,
  and the next day tries again. The candidate made on an earlier day (its branch's
  catalog, every new file on the same release) is kept, not built again: the same candidate is not pushed and
  tested every day.
- The new files and the catalog are the run's artifacts `translate-engine` and `translate-catalog` (90 days);
  the pull request says what was really checked and what was not. The general checks of the verified merge
  apply as for every candidate (`tools/test-categories.py`: kinds `translation-runtime` and `translation-model`).
- **publish**: the owner's `tools/publish.py` takes each file of the version's release from the run whose
  catalog names it with the same hash (`translate-engine.yml` or `daily-maintenance.yml`, this repository only),
  checks it against the catalog in main and publishes it with the signed version; it stops when a file the
  catalog keeps from an older release is not on that release.
- **published** (`daily-check.yml`): every day, each file the catalog names is on its release (a release not
  published yet is pending). Nothing ever deletes a release's files: a user on an older version still reads them.
- **expiring** (`daily-check.yml`, job `translate-artifacts`; the owner's request of 2026-12-03): the files of a
  version not signed yet live only as GitHub's artifacts, 90 days at most. Every day the newest artifact holding
  each such file with the same hash is read; when it expires within 14 days, or none holds it,
  `translate-engine.yml` is started on main to build them again (at most once in two days). A build that gives
  the same files brings them back with a later expiry; one that does not is said in the run's summary (a new
  candidate with its own tests is needed), never looped. Nothing publishes or deletes a release's files.

### Dark Reader's lists (1.1.30: its engine is gone)

Until 1.1.28 I.K.E. shipped Dark Reader's engine (its script, its
style-sheet proxy, I.K.E.'s speed patches), built by I.K.E.'s builder of it
from the npm package. In 1.1.30 the engine left I.K.E. (the owner's order):
pages are darkened by the I.K.E. Dark Engine (`ike/darkengine.js`) or by
Chromium's own dark mode. With it went the npm package, the proxy, the speed
patches and their re-anchoring by an AI, the links and network-call checks of
the engine, the panel's API check, Dark Reader's cost budget and its builder.

Dark Reader's **lists** stay: the fixes for single sites, the sites that are
dark already and the hints of a site's own dark theme
(`ike/resources/darkreader-data.json`, read by `ike/darkfixes.py`; About shows
its `version` and `lists_date`). They are kept current two ways:

- **by the browser itself, every day** (since 1.1.27, `ike/darklists.py`): it
  fetches the three files from Dark Reader's repository and uses them when
  they pass its checks. Since 2026-12-01 only from a published release (the
  owner's security plan, point 4): the version `package.json` names on Dark
  Reader's `main` (raised when it releases), read at its tag
  (`refs/tags/vX.Y.Z`, never a branch), never older than the copy I.K.E. came
  with or than the release fetched before, and not downloaded again while it
  is the same release;
- **the copy I.K.E. comes with, never by the automation** (no candidate,
  daily or weekly; a person may rebuild it before signing):
  `tools/build-darkreader-lists.py`
  writes `darkreader-data.json` from `src/config` of a checkout of Dark
  Reader's repository (the version from its `package.json`, the commit and its
  date), reading and checking the lists with the browser's own functions
  (`ike/darklists.py`: `parse`, `data_problems`, `check`; the builder has no
  reader of its own). The daily check (`tools/check-components.py --only
  darkreader`) clones the repository at its newest release tag and builds them; when they differ from
  the copy in use it is only noted, never a candidate: the browser has them
  already (the owner's rule of 1.1.27, "no new version for simple lists").
  The builder still runs every day, so a list that does not parse or holds
  what looks like a script is reported ("builder refused").

Why no candidate (the owner, 2026-11-27: the browser downloads the lists itself every day, with no work on
GitHub): the bundled copy is only the first start's fallback, refreshed when a version of I.K.E. is made
anyway (a person may rebuild it with the builder below before signing). The rules of the build (each one STOPS it, writes nothing and keeps the
copy in use):

| Check | Stops when |
|---|---|
| Data for Dark Reader only (`DATA_SCRIPT_MARKS` of `ike/darklists.py`: `<script`, `</style`, `javascript:`, `expression(`, `-moz-binding`, `behavior:`, an HTML or script `data:` address, `onload=` / `onerror=`; no field but Dark Reader's, nothing but text) | anything looks like a script |
| The common fix first (url `*`) | the site fixes do not start with it |
| Not much shorter than the copy in use (`MIN_SHARE`, as the browser checks a download) | a list has less than half the entries: a broken checkout |
| The version | the checkout's `package.json` gives none |

A refusal is "builder refused" in the daily report (the step, the versions,
for the site fixes the new list's first lines): the copy in use stays, and the
builders' path repairs the builder (below). `tests/test_darkreader_lists.py` proves the
rules; with `IKE_TEST_NETWORK=1` it also rebuilds the bundled copy from the
commit it records, byte for byte.

### When a builder refuses a new upstream version

Some components are not copied but built: uBlock Origin's scriptlets
(`tools/build-ubo-scriptlets.mjs`: `builtinScriptlets` of
`src/js/resources/scriptlets.js`, read with Node.js), Dark Reader's lists
(`tools/build-darkreader-lists.py`, above) and KDE's Breeze icons
(`tools/build-breeze-icons.py`). Since 1.1.20 (the owner's decision)
`tools/check-components.py` keeps the kinds of trouble apart:

| What happened | Called | What it does |
|---|---|---|
| An upstream source could not be read: the network, crates.io, PyPI, npm, GitHub, `git clone`, a download's hash that does not match | **source unreachable** | Only that component waits (the owner, 2026-12-07: an update found is integrated, nothing holds it back). The report's row says "check failed: source unreachable: ..."; `--apply` applies every other component and exits 0; the plan marks that candidate `unreachable`, the ledger `retry-later`, and the next daily run tries it again. |
| The new version was downloaded, but I.K.E.'s builder does not accept it: uBlock Origin's library moved, the builder stopped, found no scriptlets, or a scriptlet needs an entry the library does not have; Dark Reader's lists hold what could be a script, lack the common fix first or are much shorter than the copy in use; a Breeze release lost an icon I.K.E. uses | **builder refused**: a component incompatibility | Until the builder is repaired the component **stays at the version in use, with I.K.E.'s changes** (never replaced by the unchecked upstream). Every other component is still applied and tested (the crates' security updates included); `--apply` exits 0. The plan marks it `builder`: the builders' path starts for every builder (below), every day until the update is integrated. |
| Any other exception of a check (a traceback in `tools/`, a cargo resolution error, a missing file) | **AUTOMAT's own tool failed** (`tool_error`) | Only that component waits today, as above, and the plan marks it `tool-error`; the daily component check fails at its last step ("AUTOMAT's own tool failed", with the tracebacks, after the report is kept and while the issue and the ledger still follow), so the simple chain repairs the tool (rule 7). Until 2026-12-07 it was "unreachable", and the same error came back every day for ever. |

**How to read the report** (the `components` issue, the run's summary, and the
maintenance candidate's pull request when other components changed). The
issue is titled "Component incompatibility: a builder refused a new upstream
version" and names the owner in a comment when it first appears. Its table
marks the component "**refused**", and the section "Component incompatibility"
gives:

- the component and its versions, in use -> new (for Dark Reader's lists
  their version and commit; for uBlock Origin the commits);
- the step that refused: for Dark Reader's lists the lists' content, the
  common fix or a list much shorter than the copy in use; for uBlock Origin
  the builder;
- the reason, as the builder said it;
- "The new upstream version around the anchor": for uBlock Origin what the
  new checkout has where the builder looks (the file and its exports, or the
  files next to it); for Dark Reader's site fixes the new list's first lines;
- the builder's log.

**The builders' path** (WP11, 2026-11-22; every builder since 2026-12-07).
The daily maintenance starts it by itself for every builder that refused
(`autofix.yml`, work `builder/<id>/<date>`, with the refusal above as the
failure description): on the isolated branch `automation/builder/<id>`
AUTOMAT's simple chain repairs the builder, never upstream code:

- uBlock Origin (`tools/build-ubo-scriptlets.mjs`, Node): as
  `tools/builder-anchor.py` allows, the danger checks and nothing new that
  runs a program, reads the environment or loads a module; an import of a
  library of the upstream checkout (a `.js` file under it) is no danger, so a
  moved, split or reshaped library can be followed;
- Dark Reader's lists and Breeze's icons (`tools/build-darkreader-lists.py`,
  `tools/build-breeze-icons.py`, Python): AUTOMAT's own tools, rule 7 and the
  danger checks.

The repaired builder then runs: `daily-maintenance.yml` (mode `builder`)
applies the update on that branch with it, and its tests prove the result. A
builder that still refuses goes to the simple chain again; the branch is
kept and the repair goes on every day, with no cap. Until the new version is
merged, users keep the working, customised version.

### The default filter lists in the bundled engine

The lists I.K.E. turns on by default (`DEFAULT_LISTS` in `ike/config.py`)
change every day on users' computers, outside I.K.E.'s releases, while the
AdBlock engine and uBlock Origin's scriptlets come with I.K.E. Every day the
job `lists` of `daily-check.yml` (permission `contents: read`, no token, only
`main`'s own code) builds `main`'s engine and runs
`tools/check-components.py --filter-lists lists.json --markdown lists.md`:

- each list is downloaded as I.K.E. downloads it (HTTPS, at most 32 MB, the
  `!#include` sub-lists next to it, one level) and read as I.K.E. reads it
  (`!#if` answered as uBlock Origin on Chromium, `ike/scriptlets.py`);
- the engine reads each list with `parse_report` (a read-only function of
  the engine module, the same parser and options as the browser uses): rules
  taken (network, cosmetic), lines it does not support and rules it cannot
  parse, with examples. Then all the lists are loaded together and the
  engine is built and asked once;
- every `domain##+js(name, ...)` rule is resolved against the bundled
  scriptlet library exactly as `ike/scriptlets.py` does (aliases, the
  scriptlets uBlock Origin keeps to trusted lists only from uBlock Origin's
  own site, none from the cookie lists).

A **finding** (never a failure of the code; since 2026-11-22 each one is
classified, and some are analysed by an AI on an isolated branch: see "Filter
lists in five classes" below): a scriptlet name the library does not know (`ike/scriptlets.py` drops
such a rule without a word: list/scriptlet drift), a list the engine cannot
read for more than a quarter of its rules (`LIST_UNREAD_SHARE`; on
2026-11-21 the uBlock lists were between 0.1% and 15%, mostly rules of other
blockers such as `replace=` and HTML filters), a list that is not a list
(empty, binary, too big), an engine that cannot be built from them. A list
that cannot be downloaded is **unreachable** and nothing more. The findings
open (or keep) the `components` issue, titled "Filter lists: findings about
the bundled components" when nothing else is new, with the section "The
default filter lists in the bundled engine". The job fails only when `main`'s
engine does not build or the check itself stops: an issue for a person.

Known on 2026-11-21: uBlock Origin's own resources used as scriptlets
(`noeval`, `nofab`, `popads-dummy`, `popads.net`, `fingerprint2`; about 70
rules of "uBlock filters" and "Unbreak") are not part of `builtinScriptlets`,
so I.K.E. does not run them. They are listed as a note every day
(`KNOWN_UNRUN_SCRIPTLETS`), not as a finding; whether to bundle them is the
owner's decision. Any other unknown name is a finding.

The maintenance candidate gets the same check against its own engine and
library (when the engine builds): the section is added to its pull request,
and it never stops the candidate. The unit tests use a small recorded
snapshot of real rules (`tests/data/filter-lists-snapshot.txt`), offline;
`IKE_TEST_NETWORK=1` also runs the check on the real lists.

### Arch Linux's own packages

`Tests` runs on Ubuntu with Python 3.13 and PyPI's Qt; users run Arch's
Python, Qt, PyQt and Qt WebEngine, which `pacman -Syu` updates at any time,
outside I.K.E.'s releases. These are followed as components too
(`ARCH_PACKAGES` in `tools/check-components.py`): `qt6-webengine`,
`qt6-base`, `qt6-webchannel`, `qt6-svg`, `python-pyqt6`,
`python-pyqt6-webengine`, `python`, `python-cryptography`, `python-jeepney`,
`publicsuffix-list` and `rust` (it brings `cargo`, for the build), and the
packages I.K.E.'s features depend on: `fontconfig`, `noto-fonts` and
`ttf-dejavu` (the font allowlist, `ike/fontallow.py`), `breeze`, `oxygen`,
`kvantum`, `plasma-integration` and `breeze-icons` (the widget styles, KDE's
theme and the icon test), `ffmpeg` (video) and `python-pyqt6-pdf` (the print
window, `ike/printpreview.py`). `arch.yml` installs them; a run that did not
install one records it as "not installed": the report says **not
verified** for it, and Arch's new versions of a package a run did not
install never start `arch.yml` (a package no run recorded at all still
does, once).

- **What was really tested.** `arch.yml` installs them in `archlinux:latest`
  and records, before the tests, what it tests: `pacman -Q` of each package,
  Python, Qt, PyQt and the engine's Chromium as I.K.E. reports it
  (`chromever.engine_full()`). The record is in the run's summary and in the
  artifact `arch-versions` (`arch-versions.json`, kept 90 days).
- **Every day** (`daily-check.yml`) the check reads, with GET calls of
  GitHub's API only, the record of the last green `arch.yml` run on `main`
  (`--save-arch-tested`; the token is only in that step, not where the
  sources of others are built), and the version of each package in Arch's
  official repositories, core and extra, from Arch's package site
  (`--arch`; the -testing repositories never count). The components report
  (artifact, run summary, and the `components` issue when that is written)
  has a section with both columns and the run that tested them.
- **What happens.** A package in another version (a new `pkgrel` too: a
  rebuild can break as well), or no green run on `main` with a record yet:
  "Arch changed: compatibility to verify". The small job `start-arch`, whose
  only permission is `actions: write`, starts `arch.yml` on `main` (not when
  a run of it is already queued or running). This is never an update to
  apply and never a release by itself; the daily maintenance does not look
  at Arch at all. When Arch's site cannot be read, the package is "source
  unreachable": never a change and nothing is started (the weekly run stays
  as a floor). A mirror that lags behind Arch's site makes `arch.yml` test
  the older set; the next day the check finds the change again and starts it
  once more.
- **The whole dependency closure** (WP10 (a), 2026-11-22). The record of
  `arch.yml` also holds every package pacman installed for I.K.E.
  (`pacman -Qi` of every installed package, followed recursively through
  "Depends On" and "Provides", from `ARCH_PACKAGES` and the PKGBUILD's
  depends, makedepends and the optdepends it installed): Mesa, ffmpeg, NSS,
  ICU, the fonts, Qt's libraries and the rest. The daily check downloads
  Arch's core and extra package databases once (geo.mirror.pkgbuild.com) and
  compares every package of that closure with them: one in another version
  (a new `pkgrel` too) is "Arch changed" and starts `arch.yml` on `main`.
  A database that cannot be read is "source unreachable", never a change.
- **Arch's next packages** (WP10 (b)). Once a week `arch-testing.yml` calls
  `arch.yml` with Arch's `[core-testing]` and `[extra-testing]` repositories
  on (before core and extra, as Arch's own `pacman.conf` says; its record is
  kept apart, never the "last tested on main"). A failure of the build or of
  the tests there, while `Tests` passed on the same commit, is fixed by the
  automatic fix on `automation/update/arch-testing-<date>` made from `main`
  (one at a time); that fix is tested on Arch's stable packages and on the
  testing ones, and merges by itself only when both pass, with the version
  raised. pacman, the mirrors and the container are not the code's: an issue,
  no AI.
- **An Arch update that breaks `main`** (WP10 (c)) is the failure below: the
  automatic fix works on `automation/autofix-main`, tested on Arch too, and
  the verified merge takes it with the version raised.
- **The PKGBUILD kept right** (WP10 (d)). `tools/pkgbuild-sync.py` reads
  what the code needs: the inventory's "used but not declared" (a required
  import or Qt module goes into depends, an optional import or a program
  `ike/` starts into optdepends with what uses it) and "declared too weakly"
  (into depends), and the minima the code declares where it needs them, a
  comment `# needs: <package> >= <version>` in `ike/` or `ike_boot.py` (the
  PKGBUILD then says `'<package>>=<version>'`; a minimum is only raised).
  The daily maintenance makes it a candidate, `automation/update/pkgbuild`;
  the verified merge accepts only that change of the recipe (entries added,
  minima raised, an optional entry moved into depends, and the version), and
  `pacman -U` in `arch.yml` installs a new dependency, so its tests prove it.
  An "unknown provider" stays for a person.
- **The optional dependencies** (WP10 (e)). `arch.yml` installs those Arch
  ships (noto-fonts, noto-fonts-cjk,
  plasma-integration, intel-media-driver, libva-nvidia-driver, hunspell-en_us,
  hunspell-it);
  `tests/test_optional_deps.py` has one case per optdepends entry of the
  PKGBUILD: where the package is installed, pacman finds all its files and
  what I.K.E. uses of it works (a Noto CJK font,
  KDE's platform theme, the VA-API drivers, the Widevine library where
  `ike/drm.py` looks); where it is not installed the case is skipped as
  **not verified**, never "incompatible" (chromium-widevine is in the AUR:
  no check of GitHub installs it, and it says so).
- **A failure of `arch.yml`** goes to the automatic fix (`autofix.yml` listens
  to "Arch Linux"; the runs the automation itself started hand their failure
  over, as `tests.yml` does):
  - pacman, Arch's mirrors or keyring, a package not found, a conflict
    (steps "Git (for the checkout)", "Arch's packages"), the container, or
    the engine's crates that cannot be downloaded ("AdBlock engine's
    crates"): run once more, then as "Nothing gives up" says (2026-12-07);
  - a test step that failed runs once more first, as in `Tests`;
  - a failure of the engine's build or of the tests is the code's. It is
    fixed only when `Tests` passed on the same commit (the plan waits for
    its result, at most 50 minutes): then it is an incompatibility with Arch
    alone. When `Tests` failed too, its own fix handles it; when `Tests` has
    no result on that commit, it is looked at again tomorrow;
  - the failure description given to the fix names the packages that changed
    since the last green run on `main` (old -> new, from the two records, and
    Python, Qt, PyQt and Chromium), the failed tests, the files the logs name
    and the failed step's log. The guard's rules are the same as for every
    fix: `ike/` and I.K.E.'s own page scripts; never the package, the
    engine, the builders (`tools/build-*`), `vendor/`, the Cargo files, the
    workflows or the tests' data;
  - the fix is tested on Arch too (`publish` starts `arch.yml` on
    `automation/autofix-main` with the tests and the security tests, also
    for a later attempt on that branch after another failure), and
    the merge waits for every check of its commit; when `arch.yml` passes
    there, it asks for the merge as the other checks do.

## Inventory, ledger and what is verified

The first work packages of the full automatic maintenance (2026-11-22; the
owner's decisions are in CLAUDE.md: nothing merges into `main` by itself, AI
agents only on isolated branches, workflow files only as proposals, free
providers only). They extend `tools/check-components.py` and the daily
workflows; there is no second system.

**The inventory** (`tools/inventory.py`, read-only). Every external component
is found in the repository itself, so a dependency added later appears with
no change of the tool:

- PKGBUILD `depends`, `makedepends`, `optdepends` and the commands of
  `build()` (`cargo`: `rust`; `gcc`; and `makepkg`);
- the Arch packages the daily check follows (`ARCH_PACKAGES`);
- the Python modules `ike/` and `ike_boot.py` import (AST), each mapped to its
  Arch package by Arch's rule (`foo` is `python-foo`, with the exceptions of
  `MODULE_PACKAGES`), and the PyQt6 modules with the Qt packages they need
  (`QtWebEngineCore`: `python-pyqt6-webengine` and `qt6-webengine`, `QtSvg`:
  `qt6-svg`...);
- the programs `ike/` starts (`subprocess`, `QProcess`; `xdg-open` through
  Qt's `QDesktopServices`, which `ike/` no longer calls since 1.1.24), each
  mapped to its Arch package (`TOOL_PACKAGES`; I.K.E. itself starts none for notifications since 1.1.24: they are a D-Bus call); the desktop's own
  openers that `ike/handoff.py` starts only when no desktop portal answers and
  only when installed (`kioclient`, `gio`, `exo-open`: `DESKTOP_TOOLS`) are
  listed as the desktop's, not as dependencies (1.1.24: xdg-utils, whose Arch
  advisory AVG-1420 has no fix, is no longer used or declared);
- every crate of `ike-adblock/Cargo.lock`, direct or transitive;
- the Node.js modules of `tools/*.mjs`;
- the npm programs a workflow's own action installs with `npm ci`, at the
  version of its `package-lock.json` (`.github/actions/*/`: OpenCode's
  program; since 2026-12-06), compared with npm's newest: a newer one gets
  its pin's candidate (`tools/ci-pins.py`, `automation/update/ci-<name>`,
  its `package-lock.json` written again by npm; since 2026-12-07);
- the PyPI packages the workflows and the build scripts (`tools/*.sh`)
  install (`-r tools/test-requirements.txt` and single packages, through a
  virtual environment's own pip too, an option's value or a pin computed
  by `$(...)` never taken for a package; 2026-12-07), `cargo install` tools
  (cargo-deny), the Rust, Python and Node.js versions, the runner images
  and apt packages. An unpinned package is the newest at every run; a
  version a variable gives follows the pin it comes from; a version written
  in a workflow or a script, which no tool moves, is a finding and has no
  update path;
- the Translation Engine's runtime: CTranslate2, the libraries it is built
  with (oneDNN, pybind11, spdlog, cpu_features), the headers it carries and
  SentencePiece, at the pins of `tools/build-translate-runtime.sh`;
- what the browser keeps current by itself with `ike/ownfetch.py` (every
  module of `ike/` that imports it, 2026-12-07), each tried every day with
  its own reader (`--browser-fetches`, "Components followed");
- every `uses:` of a GitHub Action with the commit it is pinned to;
- Dark Reader's lists, uBlock Origin's scriptlets, the default filter lists
  (`ike/config.py` `DEFAULT_LISTS`) and the vendored AdBlock engine.

A module, program or build command that no declared package covers is a
finding **"used but not declared"** (an optional import whose package is only
in `optdepends` is fine; a required one is "declared too weakly"); a program
or Qt module whose package is not known is "unknown provider"; an action not
pinned to a commit is "not pinned". Each record has its name, kind, type,
origin (where in the repository it was found), distribution, the version in
use, the available version (Arch from archlinux.org's JSON API as
`check-components.py` reads it, crates.io's index, PyPI, npm, GitHub's tags
with `git ls-remote`, the builders' own check for Dark Reader's lists and
uBlock Origin, the lists check for the lists), its update mode, the tests an update
needs, its compatibility (a crate's update is "semver-compatible" or "major:
needs a requirement change"), vulnerabilities, the last check and its result.
What is not known or could not be read is "unknown" or "not checked", never
guessed; a host that does not answer three times is not asked again that
day. Vulnerabilities come only from a check that ran: the RustSec advisories
of `security.yml`'s last run on `main` for the crates, and since WP7 the OSV
database and Arch's security tracker for the rest (see "Security findings and
vulnerability sources"); a source that did not answer leaves its components
"not checked". On today's repository the inventory finds about 200
components and no finding. Output: JSON and a Markdown summary (the daily
check's run summary and artifact `maintenance-ledger`).

**The ledger** (`tools/maintenance-ledger.py`, job `ledger` of
`daily-check.yml`: `contents: read`, `actions: read`, `pull-requests: read`,
`issues: write`; the token only in the steps that call GitHub, never in the
inventory's). One issue, "Maintenance ledger", labelled `maintenance-ledger`
and written only by the daily check: a readable table and, between two
markers, a JSON block the next run reads back (only from the bot's own issue;
a block with an unknown state or a key that does not match its entry is not
read, and the ledger starts again). One entry per update of one component,
key `<component>@<new version>`, with from → to, state, reason, attempts,
first and last seen, the last run's link, the next retry and a short
history. The states:

| State | When |
|---|---|
| detected | a newer version (or a new dependency) was found |
| candidate | its own candidate carries it (`automation/update/<id>`); its tests have not run |
| testing | the candidate's checks, or `arch.yml` on `main` for an Arch package, are running |
| fixing | they failed: the automatic fix works on it, on the candidate's own branch |
| passed | every required check passed (the verified merge takes it), or it is in `main` |
| blocked | only a security advisory with no fixed version upstream: there is nothing to install; the owner is told and it is looked at again every day |
| retrying | it could not be finished today and is tried again every day, with no cap, its tries or days shown: its tests fail and the AIs have not fixed them yet, a check or the reviewers refused a change, a builder refused, a dependency is not declared yet, checks passed but a category is not verified, a security fix does not pass yet (the owner is told), a filter-list finding the engine does not read (reported as it is, never holding an update). One informational note after `RETRY_NOTE_DAYS` |
| retry-later | a source unreachable today (tried again the next day), or a new major version `cargo update` cannot take (looked at again every day) |

Since the full chain each entry follows its own candidate: the ledger reads
every open pull request of `automation/update/<id>` and `automation/builder/<id>`
(`update_branches`: its commit, the runs of Tests, Arch Linux and Security
there, its skipped tests, the automatic fix's commits and the merge's
verdict) and gives the entry of that component the candidate's state.

The rule (the owner, 2026-12-07: "Quando Automat trova degli aggiornamenti
devono essere integrati nel browser. Punto."): every update found is
integrated and tested; when its tests fail the AIs fix it, and it is tried
again every day with no cap. No state keeps an update out and none waits for
a person; an entry written before as "needs-person", or "blocked" without an
advisory, is read back as "retrying". The same update is never added twice;
a failed one keeps its reason; finished entries leave after 30 days. The issue's body stays under `MAX_BODY` (60,000
characters; GitHub's limit is 65,536): when it would not, the entries' history
goes first, then the oldest finished entries are folded into one count line,
then the open entries lose their spare fields one kind after the other (the
sample rules last) and the filter lists' rows of the table become one line.
A blocked, fixing or other open entry is never left out; the
artifact `maintenance-ledger` (`ledger.json`) always has everything. A test
gives 5,000 rules of findings next to 22 component updates: 83 groups, a body
of about 52,000 characters, every open entry present. A component never seen before (a new import, depend,
crate or `uses:`) is an entry "(new) → version": passed once the tests of
`main` are green with it, "retrying" while the inventory has a finding
about it. The ledger also **closes the automatic fix's reports whose failure
is gone**: an open report of "Tests" (the bot's issue and its own comments
only) is closed with a comment when, on every branch it names, a run of a
later commit passed every step the report named as failed (with none named,
the whole run). Issue #97 ("Licences", fixed by #95) closes when the next
candidate passes "Licences" and "No tests lost".

**What is verified** (`tools/test-categories.py`). A skipped test, or a check
that did not run, is **not verified**, never passed. `tests.yml` writes
pytest's junit for the suite, `arch.yml` for the installed package; the step "What
the tests verified" (always, never failing the run) puts the counts and every
skipped test, by area and with its reason, in the run's summary, and keeps
them in the artifact `test-results` for the ledger and the candidate's pull
request. Every change needs every category (one rule since 2026-12-07, the
owner: fewer rules; the table per kind of component was removed). A category
not run on the candidate's commit is "not verified" with the reason.

The test categories are among what no AI changes (`tools/automat-rules.py
OWN_NEVER`); the inventory, the ledger, the candidate's report and
`tools/check-components.py` are AUTOMAT's own tools, repaired by an AI only where
AUTOMAT found the error (rule 7).

Since 2026-11-22 every work package of the plan is in: one candidate per
component (WP5, "One candidate per component"), the security findings (WP6,
WP7), the filter lists' classes and the free providers (WP8, WP9, below), Arch
complete (WP10, "Arch Linux's own packages"), the builders' repair
(WP11), the workflow proposals (WP12, "The automatic fix"), the candidate's
report (WP13) and the end-to-end proofs (WP14, `tests/test_full_chain.py`).

## Filter lists in five classes, and free AI providers (WP8, WP9)

Two more work packages of the full automatic maintenance (2026-11-22, the
owner's decisions in CLAUDE.md: AI agents only on isolated branches, only free
providers, YouTube's ad blocking never changed without the owner).

### The filter lists' findings in five classes (WP8)

Every day the job `lists` of `daily-check.yml` also runs
`tools/filter-lists.py classify` on the report of `tools/check-components.py
--filter-lists` (which now keeps every rule the engine does not read, at most
`LIST_UNREAD_KEEP` per list, with the engine's reason, and whether the list is
trusted). Each rule the engine does not read, each unknown scriptlet and each
list-level problem gets one class, by the first matching rule of this table
(`RULES` in the tool, which a test keeps equal to this table):

| Rule | Class | I.K.E.'s adapter could fix it | When |
|---|---|---|---|
| `youtube` | owner informed | no | the rule names YouTube's hosts (youtube.com, youtu.be, ytimg.com, googlevideo.com, youtube-nocookie.com, youtubekids.com, not in a `denyallow=` list) or its player data (`ytInitial...`, `adPlacements`, `playerResponse`...): CLAUDE.md, YouTube's ad blocking is not changed without the owner |
| `known-resource` | owner informed | no | one of uBlock Origin's own resources used as a scriptlet (`KNOWN_UNRUN_SCRIPTLETS`: `noeval`, `nofab`, `popads-dummy`, `popads.net`, `fingerprint2`): bundling them is the owner's decision; still listed as a note by the check |
| `run-by-ike` | supported | no | a `+js()` rule the engine's parser refuses, but I.K.E.'s own `ike/scriptlets.py` runs it |
| `other-platform` | unsupported but harmless | no | HTML filtering (`##^`) or `replace=`: uBlock Origin has them only on Firefox, and the lists carry the Chromium alternative (scriptlets) |
| `untrusted-scriptlet` | unsupported but harmless | no | a trusted-only scriptlet in a list that is not uBlock Origin's own: uBlock Origin would not run it either |
| `exception-without-blocking` | unsupported but harmless | no | an exception (`@@`) only for a blocking the engine never applies (`popup`, `cname`, `urlskip`, `header`, `permissions`, `denyallow`...): nothing to lift |
| `exception-dropped` | breaking | yes | any other exception the engine drops (`@@`, `#@#`): it blocks or hides what the list unblocks, a site may break |
| `trusted-scriptlet` | possible security regression | yes | a `trusted-...` scriptlet that does not run |
| `protection-dropped` | possible security regression | yes (not for `ENGINE_LIMITS`) | a blocking rule with an option that protects (`removeparam`, `csp`, `redirect`, `redirect-rule`, `permissions`, `header`, `urlskip`, `uritransform`, `inline-script`, `strict1p`, `strict3p`, `ipaddress`, `denyallow`, `to`, `method`, `popup`, `popunder`) that the engine drops or reads differently |
| `protective-list` | possible security regression | yes | any other dropped rule of a privacy or badware list (by its name: Privacy, Badware, Malicious, EasyPrivacy) |
| `page-blocking` | possible security regression | yes | a dropped rule that blocks whole pages (`$doc`, `$document`, `$all`) |
| `unknown-scriptlet` | breaking | yes | a scriptlet the bundled library does not know (list/library drift) |
| `rule-dropped` | breaking | yes | any other rule of an ads list the engine does not read |
| `list-unusable` | owner informed | no | a list that is not a list (empty, binary, too big) |
| `list-refused` | breaking | no | the engine refuses the list or fails while reading it |
| `engine` | breaking | no | the engine does not load or build from the lists (adblock-rust is a crate: its own candidate, fixed by the AIs when its tests fail) |
| `unread-share` | breaking | no | the engine cannot read more than `LIST_UNREAD_SHARE` (a quarter) of the list |
| `share-rise` | breaking | no | the unread share of a list rose by more than `SHARE_RISE` (5 points) since the day before (the ledger keeps yesterday's shares) |

Findings are grouped by class, rule and detail (the option, the engine's
reason, the scriptlet): `lists/<rule>/<detail>@<class>`, so 1,300 rules make
about 60 groups, not 1,300 entries. The classes go into the `components` issue
below the lists' table, and each **group** becomes **one** ledger entry (the
ledger remembers it while it is reported, also after its entry left), with
the number of rules, the lists concerned and at most three sample rules
(80 characters each; a finished entry keeps only its count): supported and
harmless ones "passed", every other one "retrying" (2026-12-07: nothing waits
for a person and no AI is started; the lists check looks again every day; an
entry an older ledger had queued, "detected", is said the same way). The class
"owner informed" (YouTube, uBlock Origin's own resources, a list that is not a
list) is reported to the owner and holds nothing. No class holds an update: a
candidate's engine is judged by `tools/filter-lists.py compare` alone (below). Every
rule of every finding stays in the daily check's artifact `filter-lists`
(`lists.json`, `classes.json`), never in the issue.

Recorded on 2026-11-22 from the six uBlock Origin lists this sandbox could
read (EasyList, EasyPrivacy, EasyList Italy, URLhaus and Fanboy's cookie list
were unreachable from it; the daily check reads them all): about 44,800 rules
supported; 243 harmless (HTML filtering and `replace=` 184, exceptions for
pop-ups and CNAME 59); 144 breaking (dropped exceptions, mostly generic
unhide `#@#` and empty `$redirect-rule`/`$removeparam` exceptions, and a few
procedural cosmetic rules); 828 possible security regressions (`$denyallow`
249, `$urlskip` 226, pop-ups 152, `$to` 44, `$ipaddress` 31, `$strict1p` and
`$strict3p` 25, `$header` 20, `$uritransform` 20, `$removeparam` as a regular
expression or empty 19, `$permissions` 10, `$csp` with a content type 8,
`$method` 5, and 15 other unread rules of the Privacy and Badware lists); 72
for the owner's information (69 rules of uBlock Origin's own resources, 3 YouTube rules). These are the
engine's gaps of today, not new regressions: they are written in the ledger
once.

**Engine limits are not given to an AI** (2026-11-27, PR #111). `ENGINE_LIMITS` in `tools/filter-lists.py`
names the engine's reasons that no change of I.K.E.'s adapter can fix; such a finding keeps its class but is not
marked as one the adapter could fix. The first: "csp with content type" (adblock-rust refuses `csp=` with `$doc`; the adapter may
not drop an option, and I.K.E. applies no `$csp` rule at all, since Qt WebEngine cannot add a response header).
PR #111 was an AI's guess at it: a helper nothing called and a function put inside a class; the static guard
refused it. Such gaps are Claude's work (an engine update, or a browser feature with the owner).

**The AI analysis of the filter lists is gone** (turned off on 2026-12-01, its path removed on 2026-12-07:
the daily check's `lists/<date>/<finding>` work, `tools/filter-lists.py plan`, the plan's "lists mode" and
the branch `automation/update/lists-<date>`). A finding is reported in the ledger and the lists are checked
again every day; a gap of the engine comes with a new engine, as its own candidate, whose failing tests the
AIs fix like any other. `tests/test_lists_recorded.py` and the rules recorded until then in
`tests/data/lists-recorded/` stay as tests of I.K.E.'s adapter.

**A list its host no longer publishes** (2026-12-07). `tools/filter-lists.py compare` says a list that could
not be downloaded "not verified today", tried again with the next run; a list whose host answered "not found"
or "gone" (HTTP 404 or 410) in both runs is said and compared no more, so it never holds an engine update.
A timeout, a refused connection or the host's own error is not this: the list may come back.

### Free AI providers, checked every day (WP9)

**The Chromium features I.K.E. sets still exist** (AUTOMAT block 2, 2026-11-27). Chromium ignores a feature
name it does not know, silently, so a renamed feature would turn a protection off with no error and no
failing test. Each week `tools/engine-features.py` reads the names from `ike/app.py`'s own constants
(`LNA_FEATURES`, `PRIVACY_FEATURES`, `VIDEO_ON`) and asks GitHub's code search (chromium/chromium) where each
is declared on Chromium's development branch, then that file at the tag of the Chromium the users have (the
version the last green "Arch Linux" run on `main` recorded) on chromium.googlesource.com. Gone in the users'
version, or gone from the development branch (a warning months ahead), is a line of the weekly issue; what
cannot be read is "not verified", never "present".

**The weekly scoreboard** (2026-11-27, the owner: "simple, but it must work"). `health.yml` runs
`tools/automat-scoreboard.py` (GET calls only) and edits one issue, "AUTOMAT: tabellone settimanale", in
Italian: the automation's pull requests merged in the last 7 days and how many by themselves, those still
waiting and for how long, the AI work of the week from AUTOMAT's memory (runs, answered, no provider, requests
per provider), the runs of Tests and Arch Linux that passed only when started again (flaky tests or the
infrastructure, with their jobs), and whether `main`'s latest runs passed.

**New models found by AUTOMAT itself** (block 2, 2026-11-27; the owner: AUTOMAT keeps up with the providers and
updates the models' names by itself). The weekly check also reads each provider's own list of models (Gemini
API `GET /models`; Groq and Z.AI `GET .../models`), leaves out what is not text (embeddings, images, speech,
guards) and asks up to `TRY_NEW` new ones per provider a tiny question on the key, newest version first
(`tools/provider-check.py` `discover`). The keys have no billing, so a model that answers is free there;
Gemini's 429 with "limit: 0" says the free plan has none of it (recorded as not free, never used). The models
that answered reach the automatic fix as `AUTOFIX_DISCOVERED` (`provider-check.py discovered`, read by the
plan of `autofix.yml` from the weekly artifact) and are asked **after** the configured ones: the reserves
(`chain`), Antigravity (`models`, in the CLI's form "Gemini 5 Flash (High)") and the Gemini reviewers.
A configured model its provider no longer lists is said in the weekly issue, with the new free model that
replaces it meanwhile; Claude then updates `tools/ai-providers.py`. OpenRouter rebuilds its free list at
every run already. Not found by this: a model only Antigravity's CLI offers (it has no list), and a
provider's change of its free plan that keeps the model listed (the answers' billing errors still mark it).

**One place** for the providers: `tools/ai-providers.py` (protected, read by
the agent, the reserves, the weekly check and the queue). It holds the order
(Antigravity first, then `RESERVES` in order: Groq, Z.AI, OpenRouter, Kilo,
OpenCode, Cloudflare),
the default models, the time limits, the free-model rule and the retry cap.
The models can still be chosen in the repository variables (`AUTOFIX_MODEL`,
`AUTOFIX_GROQ_MODELS`, `AUTOFIX_ZAI_MODELS`, `AUTOFIX_OPENROUTER_MODELS`,
`AUTOFIX_KILO_MODELS`, `AUTOFIX_OPENCODE_MODELS`, `AUTOFIX_CLOUDFLARE_MODELS`).
There is no cap of attempts a day and no limit of size (the owner, 2026-12-03 and 2026-12-05).

**Free only, also when it runs.** OpenRouter's models must end in `:free`:
a model without it, also one set in the variable, is refused and never asked
(`chain()`); the free models discovered when a listed one is gone must also be
priced zero in OpenRouter's own price list. Any answer that reports a cost
(`usage.cost`), and any error that asks for money (HTTP 402, "payment
required", "insufficient balance/credits", Z.AI's code 1113, Gemini's
`BILLING_DISABLED`, a model only for paid tiers) makes that provider
**unavailable** for the rest of the run; a rate limit's advice ("upgrade to
Dev Tier", "check your plan and billing details") is still a quota.

**Kilo: free by its own list of the run, or not asked.** Kilo's free models
carry no common suffix (`reflection/beam-contributor` is free by its list,
`recursive/flint-v1.1` is the paid twin of `recursive/flint-v1.1:free`), so a
name proves nothing: each run reads `GET /api/v1/models` and asks a Kilo model
only while it is there with `"isFree": true` and every price zero
(`kilo_free`: also text out, no router, a model that can write a fix). No
list, no Kilo (`CLOSED`); its routers (`kilo-auto/*`, `openrouter/*`) are never
asked, by name; the reviewer reads the same list. A model is admitted to
`RESERVES` only after the bench showed it useful; until then it is one of
`KILO_CANDIDATES`, tried by a bench run started by hand (input `kilo_models`),
and the automatic fix starts no runner for Kilo.

**OpenCode: its own program, held still.** OpenCode's free models answer
OpenCode's official program only, so the reserves run it once for each question
instead of sending a request (`tools/opencode-cli.py`; in place of an endpoint
`RESERVES` holds `OPENCODE_CLI`). A model is asked only while OpenCode's public
list of the run shows it as a chat model at price zero (`is_free`; no list, no
OpenCode, `CLOSED`), and every free model the list gains is asked too
(`ALL_FREE`). The program is an agent, and here it may do nothing: every action
is set to "ask", which a run that is not interactive refuses by itself (never
"deny": the service refuses a request without tools as if the free limit were
reached; never no configuration: the actions would run); it starts in an empty
directory with a home of its own and sees its own key only; `--title` keeps it
to one request, to the chosen model. It is installed by
`.github/actions/opencode-cli` at one version with every checksum fixed (moved
by its pin's candidate, `tools/ci-pins.py`), on
OpenCode's machine alone in the fix and the bench. `docs/automat/OPENCODE.md`
tells how each of these was verified.

**Cloudflare: the free plan proven at every run, or not asked.** Cloudflare
Workers AI gives 10,000 neurons a day; only on its paid plan is more billed.
The token cannot read the account's plan, so each run proves it: a model that
the account's own list marks `require_workers_paid` is asked a question with
no message, and must refuse with 403 code 5035 ("not available on the Workers
Free plan"); the plan is checked before the messages, so no model runs on any
plan (`cloudflare_free_plan`). No list, no such model, or any other answer: no
Cloudflare (`CLOSED`). Only admitted models (`CLOUDFLARE_MODELS`) that the list
of the run shows on the free allocation are asked (`cloudflare_free`: not of
the paid plan, priced per token, 32,000 tokens of context at least). The
address names the account (`CLOUDFLARE_ACCOUNT_ID`, `endpoint`), which is kept
out of every log and file like the token. `docs/automat/CLOUDFLARE.md` tells
how each of these was verified.

**The providers' check** (`health.yml`, step "The AI providers answer and are
free", `tools/provider-check.py`, with the keys in that step only; every day
since 2026-12-07, so that a provider marked unavailable is asked again the next
day, never a week later):

- every provider with a key, **Gemini included** (the Gemini API's list of
  models, then one tiny `generateContent`, the key in a header), answers one
  tiny request ("Answer with the word OK.", 16 tokens);
- OpenRouter: each configured model must be `:free`, priced zero in
  `/api/v1/models`, and the key must be on the free tier with nothing spent
  (`/api/v1/key`); only then is one model asked;
- an answer with a cost, a paid tier or a billing error marks the provider
  **unavailable**: the result is kept as the artifact `ai-providers` (90 days),
  the plan of `autofix.yml` reads it (`provider-check.py unavailable`, GET
  only) and the agent and the reserves skip that provider
  (`AUTOFIX_UNAVAILABLE`); the simple chain (`automat-fix.yml`) and, since
  2026-12-07, the replay bench (`automat-bench.yml`) do not ask it at all; the issue "Automation health" tells the owner;
- Kilo: its own list is read; each configured model (none yet: the
  candidates) must be free there, and the first free one is asked (the next
  when it gives no answer now, three at most); no list,
  "failing";
- OpenCode: the same with its public list, and the tiny request goes through
  its own program;
- Cloudflare: the same with the account's own list, read only while the
  account is proven on the free plan (a model of the paid plan refuses it);
- a refused key or an unknown model is reported as before; a busy provider
  (429, 5xx) is not a fault.

**What stops AUTOMAT, said plainly every day** (the owner, 2026-12-07). Each row
carries the name of its key's secret (never its value), and the daily artifact
also keeps the HTTP code GitHub gave the owner's `IKE_WORKFLOW_TOKEN` (the step
that reads it runs every day now). The maintenance ledger (`tools/maintenance-ledger.py`,
section "What stops AUTOMAT") reads the newest artifact (`provider-check.py last_info`)
and says, with the same lines as the weekly issue (`tools/automation-health.py key_problems`):
which provider's key is refused, by its secret; `IKE_WORKFLOW_TOKEN` refused or
about to expire; and **fewer than three free providers that work** (`FEW_PROVIDERS`;
a busy one still works). The minimum is two: one writes the fix, one of another
provider reviews it; the third is said while it can still be lost.

Whether Groq, Z.AI and Gemini could charge cannot be proven by their APIs: the
table says "not provable by API: rests on the owner's account without
billing" (Gemini's is proven only when its quota error names the free tier).
OpenRouter's is proven by its own price list and key. The file and the summary
hold provider, model, state and a reason chosen by the tool, never a key or
the text of an answer.

**No free provider at all** (every one busy, out of quota or unavailable; a
refused key or no key at all is still the owner's matter): the fix job says
so (`deferred`), the report opens no issue and leaves the outcome as an
artifact (`ai-work-outcome-*`). The next daily check (`tools/ai-work.py
gather`, GET only) writes it in the ledger as **retrying**, with its
branch and its attempts kept (`automation/autofix-main` or a candidate's
branch), and
after `RETRY_HOURS` (24) the job `ai-work` starts it again
(`autofix.yml -f run_id=<the failed run> -f work=run/<id>`). A started work that never reports back is counted as a try after
`STUCK_HOURS`. It stays "retrying" and is started again as many times as it
takes (nothing is given up); after `RETRY_NOTE_TRIES` (5) tries the owner gets
**one** informational note (a comment naming the owner on the ledger issue)
and the work goes on; nobody is asked to act. **To change the cap, the wait or the order of the
providers: `tools/ai-providers.py`.**

## Security findings and vulnerability sources

WP6 and WP7 (2026-11-22). The owner's decisions: a vulnerability starts an
analysis and a fix by the AI on an **isolated** branch, never on `main`; with
no fixed version anywhere the candidate or update is **blocked** and the
owner is told; agents never weaken the sandbox, disable a protection, weaken
a test, ignore a vulnerability without a documented reason, or lower a check
to accept a dependency. A security fix merges by itself only through the
verified merge, when it is fully verified.

**The rule since 2026-12-07** (the owner: "Quando Automat trova degli aggiornamenti devono essere integrati nel
browser. Punto." and "deve riprovare tutti i giorni finché non lo trova, deve essere tutto automatico, non si deve
arrendere"): an advisory with a fixed version is always taken. When `cargo update` cannot take it, the crate's
requirement is raised; when that does not clear it either, the AI fix takes the branch, every day until it is
fixed. Nothing of it waits for a person; only an advisory with no fixed version anywhere is blocked.

**From a finding to a fix.** `security.yml`'s job `hand-over` gives a failure
on `main`, a maintenance branch or an isolated branch to `autofix.yml`; a
candidate's pull request run reaches it by `autofix.yml`'s `workflow_run`
(one path for each run; a person's pull request is left to its checks), and
since 2026-12-07 one the automatic fix started again by the hand-over too
(that run sends no `workflow_run`; `.github/actions/automat-dispatch`);
`tools/autofix-plan.py` decides:

| Finding | On | What happens |
|---|---|---|
| A RustSec advisory with a fixed version | `main` | Job `security-update`, **no AI**: `tools/security-fix.py apply` runs `cargo update -p <crate>@<version> --precise <first fixed version>` on `automation/update/security-<advisory id>` made from `main`; when cargo cannot take it and the crate is a direct one of `ike-adblock/Cargo.toml`, its requirement is raised to the fixed release line and `cargo update` runs again (`raise_requirement`, the same `apply_requirement` of `tools/check-components.py` as a `crate-major-<crate>` candidate). Only the engine's Cargo files may change (`Cargo.toml` only for that raise; anything else is undone and goes to the AI fix), and cargo-deny says whether the advisory is gone (`verify`). Cleared: a draft pull request with the report (the candidate report's format: what changes, AutoFix, problems, tests, security, licences, limits) and `Tests` and `Security` on that branch; a failure there goes to the AI **on that branch**, under the security rules below. The verified merge merges it when it is fully verified |
| A fixed version cargo cannot take even so (a crate only adblock brings, a requirement of another crate), or one the update did not clear | the same branch | The branch goes at once to AUTOMAT's simple chain (`automat-fix.yml`, kind `security`), with what cargo said and cargo-deny's output (`tools/security-fix.py handover`); still reported on its own security branch afterwards, the AI fix again, no cap (2026-12-07; until then it was blocked for the owner) |
| An advisory with no fixed version upstream ("No safe upgrade is available!") | `main`, any branch | **Blocked**: the automatic fix's issue (once per commit) and the ledger tell the owner. Never ignored: an exception goes only in `ike-adblock/deny.toml`, written by a person with its reason |
| An advisory only a candidate brings | a candidate | With a fixed version: the same update on the candidate's own branch (no AI) and its checks run again, or the AI fix there when it does not clear it; with none anywhere, the candidate waits for one and the owner is told (2026-12-07) |
| cargo-deny's findings unreadable (its log), or a job of `security.yml` the plan does not know | any | "retry": tried again the next day (a workflow's matter goes to Claude, no AI edits a workflow) |
| A failed sandbox or isolation test (job `sandbox`) | `main` | The AI on `automation/update/security-sandbox`, made from `main`, under the security rules |
| The same | a candidate | The AI on `automation/update/security-sandbox-<candidate>`, from the candidate's commit (`main` plus its update: from `main` alone the failure does not show); the candidate stays blocked |
| A fix that still fails (its tests or Arch Linux) | its branch | The AI on that branch again, with no cap (`tools/autofix-plan.py`, 2026-12-07) |

The isolated branch is tested again by `tests.yml` (whose `hand-over` covers
`automation/update/security-*`, and "No tests lost" runs there) and
`security.yml`. Other `automation/update/*` and `automation/builder/*`
branches are watched by `security.yml`'s hand-over but get no fix of their
own yet (WP5, WP11).

**The 1.1.18 safety property.** Until 2026-11-22 it read "a finding here never starts an automatic fix"; then
the checker's `--security` mode refused any line of a security fix that named one of the engine's protections
(the switches of `ike/app.py`, `ENGINE_SAFETY`, the security tests, a RustSec advisory). No workflow had run it
since AUTOMAT's simple chain took every fix (2026-12-03), and it was removed with the checker on 2026-12-07. A
security fix is judged like every AI fix:

1. The plan, the instructions and the rules are read from `main`, never
   from the branch being fixed (as for every fix).
2. AUTOMAT's one rule set (above): never a test (the security tests
   included), `ike-adblock/deny.toml`, a workflow or a tool of `OWN_NEVER`;
   nothing new that reaches out.
3. The deterministic update changes only `Cargo.lock`, and `Cargo.toml` only to
   raise the requirement of the crate it fixes; it never writes `deny.toml`.
4. An exception needs a reason: `security.yml` runs `tools/security-fix.py
   check-ignores` before cargo-deny and fails when an `ignore` entry of
   `deny.toml` has none (a bare id, a placeholder, under 20 characters).
5. The security tests still run with the sandbox on against the fix, on its
   branch, no test may be lost, and "Nothing gets worse" compares the engine's
   security settings with `main`'s, with no exception.

What this does not prove: a change of behaviour the tests and "Nothing gets
worse" do not see is caught only by the reviewer and by the owner, who reads
the signing notice before signing.

**Vulnerability sources (WP7)**: `tools/vulnerabilities.py`, called by the
inventory in the daily check's ledger job (its step has no token), only in
GitHub Actions, never in the browser (README, "External services"):

| Components | Source | How |
|---|---|---|
| Python test and CI packages (pinned in `tools/test-requirements.txt` or a workflow) | The OSV database: `POST https://api.osv.dev/v1/querybatch` (ecosystem PyPI), then `GET /v1/vulns/<id>` once per advisory found | The name and version only, in batches of 500 |
| npm: the modules of `tools/*.mjs` when a version is pinned (today none: "not checked"; Dark Reader's engine, asked until 1.1.28, left I.K.E., and its lists are data no advisory database covers) | OSV, ecosystem npm | The same |
| npm: the programs of the repository's own actions, by their `package-lock.json` (OpenCode's program) | OSV, ecosystem npm | The same |
| GitHub Actions pinned to a commit | OSV, ecosystem "GitHub Actions", by the release the pin's comment names (`# v7.0.1`: 7.0.1) | The same; an action with no release named is "not checked" |
| Arch packages (depends, makedepends, optdepends, `ARCH_PACKAGES`) | Arch's security tracker, `GET https://security.archlinux.org/issues/all.json` (every advisory group, AVG, with its packages, status, affected and fixed versions: the JSON `arch-audit` reads) | By the version the last green `arch.yml` run on `main` tested (else the repositories' one), compared as pacman's `vercmp`: "Vulnerable" (no fix yet), "Testing" (a fix in [testing]), "Fixed" with a newer version |
| Rust crates | RustSec through cargo-deny (`security.yml`), as before | The findings of `main`'s last run, read from its job's log |

A source that does not answer, or answers in another layout, leaves its
components **not checked** (the reason in `vulnerability_note`), never "none
known"; the inventory's `vulnerability_sources` and its summary say which.
Each advisory of a component is **one** ledger entry, key `<component
id>@<advisory id>`: no fixed version upstream is "blocked"; a crate with a
fix is "detected" and then follows its isolated branch (testing, fixing,
passed: the verified merge takes it when it is fully verified; "retrying",
and the owner told, while the automatic fix finds no safe fix yet, tried
again every day under the security rules); an Arch package is "detected" (users get the
fix with `pacman -Syu`, `arch.yml` verifies it); PyPI and npm are "detected"
(its own candidate per component takes the newer version); a GitHub
Action and a program of the repository's own actions
(OpenCode's) are "detected" too (the pin moves by `tools/ci-pins.py`'s own
candidate, no AI: an AI's workflow change is only a proposal). A failed sandbox test on `main` is the entry
`security:sandbox@failing on main`. An advisory a source that answered no longer reports is
"passed". Every entry that becomes blocked or retrying is said **once**
in a comment on the ledger issue that names the owner (an edited body
notifies nobody).

Checked on 2026-11-22 while this was built: `api.osv.dev` and
`security.archlinux.org` could not be reached from the development machine
(its network refuses them), so their first real answers come with the first
daily check after the merge; the formats follow their public documentation
and the tests use recorded stand-ins. The deterministic update was tried for
real on the positive control of docs/SECURITY.md (smallvec 1.6.0,
RUSTSEC-2021-0003): `cargo update` took 1.6.1 and cargo-deny no longer
reported it; with `smallvec = "=1.6.0"` it was blocked, as it then had to be
(since 2026-12-07 an exact pin is not raised: the AI fix takes the branch).

Still open: the pull request of a security fix is written when its branch is
pushed (its tests "not verified" until they run); their later results are in
the ledger, not yet written back into the pull request. A security fix that
changes the browser raises the version when main's is published, as every
update does.

## One candidate per component

**An update found is integrated** (the owner, 2026-12-07: "Quando Automat trova degli aggiornamenti devono
essere integrati nel browser. Punto."). Every kind of component whose version is written in the repository has a
candidate that rewrites it (`candidate_for` of `tools/update-candidates.py`: the engine and its crates, the
components of `components.json`, the test packages, every pin of the workflows, the Translation Engine, the
PKGBUILD), made the day its new version is found; the AIs step in only when its tests fail. **Nothing
waits for another candidate** (the owner, 2026-12-07: "niente deve fermare gli aggiornamenti dei
componenti/librerie... automat deve integrarli sempre e tentare e ritentare con le ai se trova degli errori"):
two candidates that change the same file (the engine's `Cargo.lock`, the test packages' pins), or one beside an
open security fix, are both made the same day, each on its own branch. When one merges the other is behind
`main`: `tools/automerge.py` merges `main` into it, and where that conflicts the daily maintenance makes it again
from `main`. What still holds an update is only what may: security, privacy, the protections' integrity,
compatibility, a wrong result, a crash or a hang, a lost feature, damaged data; and that goes to the AI fix,
tried again every day. Speed and memory never hold it. A major version of a crate only adblock brings comes with
a new adblock (Cargo cannot take it otherwise: adblock's own requirement decides). A source unreachable today
stops only its own component. What has no version here has no
candidate: Arch's packages (users get them with `pacman -Syu`, `arch.yml` tests them), the lists the browser
fetches itself (Dark Reader's, Brave's debounce list, the filter lists), the runner's apt packages, a container
at its tag `latest`. Until 2026-12-07 the low-risk candidates (`crates`, `test-tools`, `test-libs`, every
`ci-*` pin) waited for Monday: no more.

Since 2026-11-22 (WP5) the daily maintenance makes **one isolated candidate per
component**, or per small coherent group (`daily-maintenance.yml`,
`tools/update-candidates.py`); the single combined candidate
(`automation/daily-maintenance`, mode "combined") was removed on 2026-12-07:

1. **plan-candidates** (no credentials but a read-only token for the list of
   open pull requests): `tools/check-components.py --json` finds every
   component's candidates, `tools/ci-pins.py check` the workflows' pins,
   `tools/pkgbuild-sync.py plan` the PKGBUILD's; `tools/update-candidates.py
   plan` decides each one: **make** (rebuilt from current `main` at today's
   version, whatever else is open), **builder** (the builders' path, above),
   **unreachable** (its source could not be read today: nothing made of that
   component, tried again tomorrow; every other candidate goes on), skip, or
   **superseded**: an open candidate whose update `main` already holds (no
   update of it today although its source was read: another candidate brought
   it), which the job **close-superseded** closes with one comment instead of
   a rebuild asked every day that never comes. The plan is in the run's summary and in the
   artifact `component-report`. When `tools/ci-pins.py` itself fails, the
   other candidates are still made and the job fails at its end, so AUTOMAT's
   chain repairs the tool (2026-12-07: never the pins dropped in silence).
2. **candidate (<id>)**, one job per candidate (at most three at a time), with
   **no credentials** (the code of others runs here: the builders, `cargo
   update`, `pip`): from `main`, `tools/check-components.py --only <id>
   --apply` (or `tools/ci-pins.py apply`, `tools/pkgbuild-sync.py apply`), the
   licence files written again, the version raised by
   `tools/prepare-maintenance.py` when the candidate ships (with its CHANGELOG
   line; never for the test packages or the workflows' pins), and its own
   commit, `update: <id> <from> -> <to> (no AI)` (`ci: ...`, `pkgbuild: ...`).
   An update the plan found that changes nothing fails its job (never a
   silent green; the next daily run makes it again). The automatic fixes of the open candidate of the same update (commits
   `autofix: ...`) are carried over. The bundle and whether it differs from
   the published branch go to the publish job.
3. **publish (<id>)**, only on `main`: the candidate's commits are checked with
   `main`'s own `tools/update-candidates.py check` (each commit its update's
   own, changing only its files, or the automatic fix's carried over); pushed
   to `automation/update/<id>` with a lease, only when it differs (idempotent:
   the same update is never opened twice); its draft pull request (labelled
   `maintenance`, the report of `tools/maintenance-report.py`) and Tests,
   Security and Arch Linux on it. A pin of the workflows is pushed with the
   repository secret `IKE_WORKFLOW_TOKEN` (GitHub refuses workflow changes to
   the workflow's own token). A candidate that cannot be pushed, without that
   token or for any other reason, fails its job: the next daily run makes it
   again and the automation's health sees the failure (2026-12-07; until then
   a pin was left to Dependabot's monthly pull request, a person's).
4. From there each candidate goes its own way: a failure goes to the
   automatic fix on its branch (`automation/update/<id>`), a green and
   verified candidate merges by itself, and the ledger follows each one
   (`tools/maintenance-ledger.py`: the branch, its runs, the automatic fix's
   attempts, the verdict of the merge).

A new engine that does not build with I.K.E.'s wrapper (a new adblock, pyo3
or major crate) is still published: its tests fail on its branch, and the
automatic fix may change I.K.E.'s wrapper there (`ike-adblock/src/`,
`vendor/adblock/__init__.py`, `ike/blocker.py`), never `Cargo.toml` or
`Cargo.lock`. A new crate still passes `deny.toml`'s licence and source
checks (the "Licences" step of its tests). A candidate that changes the engine
gets today's default filter lists checked in its own engine, on its own
commit, against `main`'s engine on the same lists (`tests.yml`, the step
"Filter lists in this engine", `tools/filter-lists.py compare`): an engine
that reads them worse fails; a list not downloaded leaves it not verified.

The licence files (`docs/THIRD-PARTY.md`, `licenses/RUST-CRATES.txt`,
`licenses/NOTICE.ubo-scriptlets`) are written again by `tools/third-party.py`
after the candidate's component is applied (`refresh_licences`). Until the
trials of 2026-11-22 it ran only with the crates' update, before uBlock
Origin's scriptlets were copied: candidate `97df120` kept the old commit in
`NOTICE.ubo-scriptlets` and failed at "Licences" (issue #97).

The candidate's pull request (since 2026-11-22, `tools/maintenance-report.py`)
lists: the component old → new and why; the automatic fix's commits it
carries; the problems found (a builder that refused, a source unreachable);
the tests of its commit by category with their results and what is **not
verified** (a category not run yet, a skipped test with its reason, what
GitHub cannot run); the security checks (the sandbox and the RustSec
advisories); the licences (the "Licences" step); and the limits of what was
checked. A candidate pushed in this run has no results yet; the next daily
run, which edits the pull request again, writes them.

### Rehearsing the maintenance on a branch

Started by hand on another branch than `main` (Actions → "Daily maintenance
candidate" → Run workflow → that branch, or `gh workflow run
daily-maintenance.yml --ref <branch>`), the daily maintenance is a
**rehearsal** (trials of 2026-11-22): the candidates are built from that
branch's commit, with that branch's tools, and **nothing is published**: no
push, no pull request, no tests started, no automatic fixes of the real
candidates carried over (the job `publish` runs only on `main`). The run's
summary shows the plan; the artifacts `component-report` and
`candidate-<id>` (each bundle) hold the rest. Uses: a builder adapted on a branch (see
"When a builder refuses a new upstream version") is seen, before merging, to
apply the component;
a trial injects a fault on a `trial/...` branch (an unreachable source, a
broken anchor) without touching the real candidate. A rehearsal has its own
queue, so it never waits for or replaces the real run. Until then a run
started on another branch built the candidate from `main` all the same and
published it.

The daily check (`daily-check.yml`) always ran the code of the branch it is
started on; its `components` issue is the real one, so a rehearsal of the
check rewrites that issue until the next daily run on `main` (start one by
hand to put it back at once).

A failure of either daily workflow on another branch than `main` is never
given to the automatic fix of `main` (`rehearsal_reason` in
`tools/autofix-plan.py`; until these trials it was: a fix made from `main`'s
code for a failure `main` does not have). An unreachable source and GitHub's
own failures still open their issue, as on `main`.

## The automatic fix

`autofix.yml` starts when `Tests` fails on `main`, on the maintenance candidate
or on the fix branch, or when the daily check or the daily maintenance fail,
or when `arch.yml` fails on `main` or on the fix branch while `Tests` passed on
the same commit (an incompatibility with Arch Linux's own packages alone).
Failures of forks, of people's pull requests and of the standby branches are
never touched.

1. **plan** (no AI, `tools/autofix-plan.py`): what failed, where the fix goes,
   and the log of the failed step only (from its command to its error, without
   package installs and the runner's cleanup: in the first real trial the end
   of the job's log was 23 KB of noise around two lines of ruff). A setting or
   workflow problem becomes an issue directly. A daily maintenance whose step
   "Check and apply component updates" failed (an unreachable source no longer
   fails it since 2026-12-07: only its component waits for the next daily run)
   or whose engine step stopped (crates not downloaded, or an unchanged engine
   that does not build; a new engine that does not build is published and fixed
   on its branch, see "The maintenance candidate") is made again by its next
   daily run, and fixed when it comes again ("Nothing gives up", 2026-12-07).
   **GitHub's own failures are not the code's** (final review of 1.1.18): when
   every failed step is one of the runner's own (set up, check out, the
   set-up actions, the Rust toolchain, an artifact kept or fetched) or only a
   job that reports failed (`hand-over` of the tests, `update-issue` of the
   daily check, `publish-candidate` of the maintenance), there is no AI fix of
   `main`: an issue **"GitHub or the runner failed: <workflow>"** says so, in
   its own words and without a message for ChatGPT. Since 2026-11-22 the same
   holds for git failing to reach GitHub inside the tests' bookkeeping steps
   ("No tests lost", "The starting commit's tests on this code", which fetch
   `main`): when every failed step is one of them and each failed job's log
   ends with git's own network or server error and exit code 128 (run
   44990600858: `git fetch` got HTTP 403, and an AI fix was planned), the
   failed jobs run once more, and then as "Nothing gives up" says
   (`infra_in_logs` in `tools/autofix-plan.py`; tests lost for real, or any
   other failure, stay the code's). For
   `arch.yml`, pacman, Arch's mirrors and keyring, the container and the
   engine's crates' download count as such failures too, and a failure of
   the build or the tests is fixed only when `Tests` passed on the same
   commit (see "Arch Linux's own packages"). The log
   of a failed job is asked three times (GitHub may answer 404 for a few
   seconds after a run closes); when no log can be read, it is read again
   tomorrow, instead of a fix that could only guess. A job that failed without a failed
   step (a time limit) still counts as a real failure.
   **No rule keeps an update out** (the owner, 2026-12-07: "Quando Automat trova degli aggiornamenti
   devono essere integrati nel browser. Punto."). Every failure of the tests on a branch of the
   automation, "Nothing gets worse" (no-regression) included, is an AI fix on that branch, retried with
   no cap; Arch Linux on a security fix's branch too. A fix of `main` starts at once: no open issue
   holds it back (until then one of the same commit or of the last 24 hours did), and with
   `automation/autofix-main`'s pull request open it goes onto that branch (pushed with a lease on the
   tip the plan saw). Left out are only a person's or a fork's pull request, a drill's issue, a
   security advisory with no safe fix, GitHub's own failures (above) and a new pin of the workflows
   that breaks the tests (no AI edits a workflow: "retrying", and Claude fixes it). The hidden
   `<!-- autofix-sha: ... -->` mark that ends each report now only keeps a blocked security finding
   from being reported twice for the same commit.
2. **fix**: AUTOMAT's simple chain (`automat-fix.yml`, see "AUTOMAT's simple chain" above) for every failure
   of the automation's branches. The old fix of this job (the Antigravity agent in a closed room of its own,
   then the reserves one at a time, the recipes before any AI, the inner rounds, a self-test of the agent's
   deny list) was removed on 2026-12-02 by the owner's decision: it never repaired a fault by itself; the
   simple chain did on its first night. The points below (guard, publish) were the old chain's and ChatGPT's
   adoption's; both were removed on 2026-12-03 (ChatGPT's pull request is a person's).
3. **guard** (no AI, `tools/check-autofix-patch.py` from `main`; removed on 2026-12-03, the checker on
   2026-12-07): the patch may
   change only `ike/`, `tests/`, `tools/` and `docs/`; never the workflows, the
   signing and update channel, the version, the package recipe, the updater, the
   test harness or the release tools; never what comes from others or is
   generated (Dark Reader's lists, uBlock Origin's scriptlets, Brave's debounce
   list `ike/resources/brave-debounce.json` (tier B of `--auto`, which the
   automatic fix always uses), the icon sets, the ad
   blocker's `Cargo.toml` and `Cargo.lock`, `docs/THIRD-PARTY.md`); of the ad
   blocker only I.K.E.'s own wrapper (`ike-adblock/src/`,
   `vendor/adblock/__init__.py`, `ike/blocker.py`, `ike/scriptlets.py`), and
   only on a candidate that updates its engine (the engine itself,
   adblock-rust, is a crate: a problem there is for the maintenance); no test removed or weakened; no keys, binaries or links;
   no limit of size (the owner, 2026-12-05); and at least one of the files involved in
   the failure must change (`--related`), so a fix stays on the problem. Then lint. A fix of `main` that changes the
   browser gets the next version and a CHANGELOG line.
   Since 1.1.18 also never YouTube's ad blocking (`ike/resources/videoads.js`,
   `videorelay.js`, `mediahook.js`: the owner's rule), the tests' reference
   data (`tests/data/`, `tests/settings-keys.json`), the test packages
   (`tools/test-requirements.txt`), the builders of what comes from others
   (`tools/build-*`, `tools/third-party.py`), the weekly health check, or
   `.github/`; a test is weakened also by a test function removed or renamed,
   an assertion that cannot fail (`assert True`), an early `return` at the top
   of a test or a `SkipTest`; Groq (`gsk_`), OpenRouter (`sk-or-`) and other
   `sk-` keys are caught; a nested repository (gitlink) is refused. With
   `--check-only` the patch must also apply to the tree, or already be in it.
   I.K.E.'s ordinary code (`ike/shields.py` included) stays fixable.
   After the first review of 1.1.18 the checker reads a patch as `git apply`
   does: a hunk holds exactly the lines its `@@ -a,b +c,d @@` header counts
   (an added line `++ x`, shown as `+++ x`, had passed for the next file's
   header and hidden the rest of the file from every check). Also refused:
   `del test_...`, `delattr`, `globals()`/`vars()`, `getattr` on pytest or
   unittest, `os._exit`/`pytest.exit` in tests, `assert x == x`, any change to
   `conftest.py`, `pytest.ini`, `tox.ini`, `setup.cfg`, `pyproject.toml`,
   `ruff.toml`/`.ruff.toml` at any depth or to `tests/**/__init__.py`, and any
   new file in `tests/` that is not a `test_*.py` module.
   After the second review the rules on added test lines are searched in the
   whole raw line (a `#` inside a string no longer hides the rest), and also
   refuse: a test name assigned (`test_x = None`), `del test_...` anywhere on
   the line, statements chained with `;` around a deletion, pytest's
   internals (`_pytest`, `runtest`, `outcomes`, `Skipped`), `os.exec*`,
   `execv`, `_exit`, `getattr` with a name built from pieces or as a
   decorator, an emptied parameter list (`[:0]`), `if False:`/`if 0:`, a
   one-line `if ...: return`, and an `assert` that cannot fail as Python
   reads it (a true constant such as `assert 2` or `assert 'x'`, a tuple
   `assert (cond, 'msg')`, `... or True`, `x == x`). A carriage return alone
   inside a line (it ends a line for Python, not for git) is refused, and the
   patch is read as bytes so it cannot be turned into a new line on the way.
   `monkeypatch.delattr(...)` and the word "skip" in a comment stay fine.
   The final review of 1.1.18 checked the checker on its own and closed
   these gaps (each with a test): **renames** (`git apply --numstat` names
   only the new file of a rename, so renaming `tests/conftest.py`, a test
   module, `ike/updater.py` or a workflow removed it unseen; renames and
   copies are now read from git's summary, both names, and refused);
   **quoted file names** (`"\164ests/..."` is `tests/` for git; names are
   unquoted as git does, and every name the checks read must be one git
   reads); in test files an empty parameter list (in place, or by emptying
   the list a test is parametrized with), `__test__`, pytest hooks or
   `pytest_plugins` in a test module, `AssertionError` caught or
   `suppress`ed, an assertion moved deeper into a block (`if`, `try`,
   `with`, a loop), a `return` anywhere in a test's body (not only at its
   top), a decorator on a test other than a mark or a patch (a fixture, or a
   skipif kept in a name such as `@needs_engine`), pytest's or the harness's
   functions replaced, a test removed through `sys.modules` or `setattr`.
   None of them is found in today's test modules (checked by a test).
   These are patterns, not proof: see the rule below.

   **No tests lost** (`tests.yml`, 1.1.18). On the automation's branches and on
   ChatGPT's, after the tests, the test ids pytest would run (after its own
   hooks: a `conftest.py` that drops items counts) are compared with those of
   the commit the branch starts from (its merge base with `main`): fewer is a
   failure, whatever way the change found. When the starting commit cannot be
   counted (a collection error there) the step warns and goes on. Tests that
   skip themselves while running are not counted here; the patch checks
   catch the usual forms. Since the audit of #65 the ids come from a small
   plugin of the step, written to a file (a test module that printed fake
   ids at exit had fooled a count read from pytest's output).

   **The starting commit's tests on this code** (`tests.yml`, audit of #65).
   When such a branch changed `tests/`, the tests of the commit it starts
   from run once more, exactly as they were, against the branch's code. A
   new module that changes other tests before they run, a stand-in, a
   dropped case or a weakened assertion cannot hide from them. A failure in
   a test file the branch did not change stops the run; one in a file it
   changed is shown as a warning (changing that test may be the fix itself),
   and a person reviews the tests' diff, as the rule below says. **The
   residue** that only that person catches: a weaker assertion or rewritten
   input in a test file the branch changed, whose old version still fails
   for a reason the reviewer must read. I.K.E.'s own code that tells the
   tests apart from real use is refused by the checker by pattern (`pytest`,
   `PYTEST_*`, `unittest`, `conftest` in added lines of `ike/`), not proven
   absent.
4. **publish** (no AI): the fix goes to `automation/autofix-main` (fixes of
   `main`) or onto the maintenance candidate, a draft PR is opened or updated
   with the agent's summary, and the tests start on it.
5. If the tests fail again, a second attempt follows. (Tests started by the
   automation itself send no `workflow_run` to GitHub, so `tests.yml` hands
   their failure over with a dispatch, job `hand-over`, on the automation's own
   branches only; the plan waits for that run to close. Since 2026-12-07 the
   `hand-over` and `merge-ready` jobs of `tests.yml`, `arch.yml` and
   `security.yml` keep only the result in their `if` and ask through one
   action, `.github/actions/automat-dispatch`: one list of branches (`main`,
   `automation/autofix-main`,
   `automation/update/*`, `automation/builder/*`) and one rule of which runs
   ask, where three copies had drifted.) After two, or when nothing
   could be fixed, the issue **"ATTENZIONE E' RICHIESTO IL TUO INTERVENTO!!! (<workflow>)"** is opened (1.1.19: that title, in the owner's words, assigned to the owner and naming the owner, so GitHub mails it). Its
   reason is plain: quota, chiave, modello, tempo, rifiutata or sicurezza
   (and, 1.1.18, "una riserva ha preparato una correzione, ma i controlli
   automatici l'hanno respinta" when that is what happened).

   **More attempts, other free providers** (the full chain, 2026-11-22). On
   the isolated candidates (`automation/update/<id>`, `automation/builder/<id>`,
   `automation/update/arch-testing-<date>`, the workflows' pins `automation/update/ci-<name>` too since
   2026-12-07) a failure is fixed up to
   `FIX_ATTEMPTS` times (`tools/ai-providers.py`, a person's file, today 32: the owner, 2026-11-30).
   Each attempt is a new run of the automatic fix with a **fresh context**:
   the agent gets only the earlier fix, the new test logs and its summary, as
   data; the tests run again after each. (Until 2026-12-07 attempt *n* named the *n*-th free provider to
   start with, `plan["first"]`; the simple chain asks every free provider at once and never read it.)
   The cap is per day: at the cap the branch stays open in the maintenance
   ledger and the fix goes on the next day, every day (AUTOMAT: nothing
   is given up, nobody is asked). On `main`, `automation/autofix-main`, the
   combined candidate and the security branches the cap of the day was
   two (`FIX_ATTEMPTS_MAIN`) until 2026-12-03, when every cap a day went (a
   security fix that does not pass yet is "retrying"; only an advisory with
   no fixed version upstream is blocked and the owner told).

   **A fix raises the version** (item 5 of the full chain). Every automation
   pull request that changes what ships (I.K.E.'s code, the engine's wrapper,
   a builder's output, a security update of a crate) gets the next version
   when `main`'s is published (`tools/prepare-maintenance.py`, patch +1; added
   to `main`'s version when that is not published yet), with a CHANGELOG line
   written from the plan's report (no code, no link), unless its branch raised
   it already. So it can merge by itself and reach the owner as a version to
   sign.

   **Workflow changes are proposals** (WP12). An AI never edits a workflow:
   AUTOMAT's rules refuse `.github/` to every run. When Antigravity's fix touched
   a workflow, the part of `.github/` it wanted is kept, never applied or
   pushed, and the report's issue shows it as "Proposta di modifica dei
   workflow (per una persona: mai applicata)", for a person to read and apply
   by hand.

   **One run at a time per branch** (1.1.18). The workflow has no concurrency
   group of its own any more: GitHub keeps only one waiting run per group and
   replaces it with the next, so a run for a real failure was dropped for a
   later run that only skipped (the tests of a pull request, say). The jobs
   fix, guard and publish wait for each other per branch they work on
   (`automation/autofix-main` or a candidate's branch), never
   cancelled. The fix job's own limit (70 minutes) is above its two long steps
   together (32 for Antigravity, 20 for the reserves) and the set-up.
   Final review of 1.1.18, two failures close together (the tests of `main`
   and the daily maintenance, both fixed on `automation/autofix-main`): the
   two fixes run one after the other, and the second finds the branch moved
   since its plan and does not push. A fix **overtaken** like this (a newer
   candidate or fix on the branch) ends well with a notice "this fix is not pushed", so the report
   opens no "needs you" issue for a race that lost nothing; a branch that
   moved with no fix waiting there is still an error. Two reports at the
   same moment that both find no issue both open one; the newer one then
   comments on the older and closes itself (audit of #65: a concurrency
   group, used before, let GitHub drop waiting reports). Still
   open: the second fix's agent runs before its publish finds it overtaken,
   spending free quota for nothing.
6. **ChatGPT, started by the owner** (AUTOMAT does not ask for it since 2026-12-07). ChatGPT
   (connected to GitHub) fixes on a branch `chatgpt/...` and opens a pull request; `tests.yml` runs all the tests
   on it, and it is a person's pull request: it waits for the owner's order. Its own guard and branch cleanup
   (`chatgpt-guard.yml`, `chatgpt-cleanup.yml`) were removed on 2026-12-07 (the owner: fewer rules; they ran on
   every pull request for a branch that no longer comes).
7. **Claude**, last: a conversation with the issue's link.

**The ad blocker's wrapper.** AUTOMAT's rules let an AI change I.K.E.'s own
wrapper of the ad blocker (`ike-adblock/src/`, `vendor/adblock/__init__.py`,
`ike/blocker.py`, `ike/scriptlets.py`) like the rest of I.K.E.'s code, with the
danger checks; `Cargo.toml`, `Cargo.lock` and the adblock-rust engine never. The
plan's `allow_adblock` (`engine_update()`), which only the old chain's fix and
checker read, was removed on 2026-12-07. On a candidate whose update changed the
wrapper's own files too (a new engine, pyo3, a major crate:
`tools/update-candidates.py wrapper_allowed`), the verified merge accepts an AI's
change of the same file (`tools/automerge.py wrapper_problem`).

### The audit of #65 (final review of 1.1.18)

An independent read-only audit of the chain and of pull request #65; each
point was checked before it was changed, and each change has a test in
`tests/test_automation.py`.

- **A test that failed once runs again first.** A failure only in a pytest
  step (`Tests`, `Tests of the installed package (Arch)`) on its first attempt is
  not given to an AI: the job `rerun` of `autofix.yml` runs the failed jobs
  again (`gh run rerun --failed`). If they fail again, the tests hand that
  failure over (job `hand-over`, now also on `main` for a run the
  automation started again) and the plan fixes it as before. Lint, the
  engine's tests and the rest go to the fix at once.
- **The report names its branch.** The report's hidden mark names the failed
  branch (`<!-- autofix-sha: <commit> on <branch> -->`; issue #31 had reports
  of the trials on `automation/autofix-main` that held back fixes of `main`;
  since 2026-12-07 no report holds back a fix at all). A plan that skips says
  why in a notice.
- **Nothing lost to one failed call.** The plan's calls to GitHub, the
  tests' hand-over and the publish and daily steps' `gh` calls are asked
  again after a pause. A fix already on its branch (pushed by an earlier
  try of the job that then failed) gets its pull request and its tests;
  until now a re-run ended green as "overtaken". A published candidate
  with no Tests run gets one (a run whose pull request step failed left it
  untested every day after). The candidate is pushed with a lease on the
  tip its prepare job saw.
- **Reports**: no concurrency group (GitHub kept one waiting report and
  dropped the others); two reports at the same moment both open an issue,
  and the newer one comments on the older and closes itself.
- **What an AI wrote** in an autofix pull request cannot @mention anyone or
  close an issue on merge (`closes #N`); mentions are neutralised in report
  issues too.
- **The room's firewall** is also checked by address (the check by name
  stopped at the name lookup and proved nothing of the firewall), and its
  checks' own refused connections are cleared from the kernel log.
- **GitHub's failures**: a run that failed with no failed job, or in its
  test environment, is an issue of GitHub's, not an AI fix.
- **The package** of the tests is kept and its sha256 printed as built,
  before the tests of the installed package run code against it.
- **The self-test's positive control**: after the real test the same model
  gets the same tasks with the deny list taken away; if it does not use its
  tools even then, the self-test has no conclusion, never green. The
  probe's address has a log rule of its own, without the rate limit of the
  general one (20 a minute, which a busy agent could use up).

Still open after the audit, by choice: the weekly health check does not yet
report old autofix pull requests or count cancelled runs (L1); the plan reads
the first 100 comments of an issue (L2: since 2026-11-22 the daily check's
ledger closes a report of "Tests" when its failure is gone, see "Inventory,
ledger and what is verified"); ruff and pytest are not pinned, and the reserves' lint runs in
the step that holds their keys (ruff only reads files; L6).

### Trying the whole chain (end to end)

AUTOMAT's drill (`tools/automat-drill.py`, "The AUTOMAT drill" above) and the replay bench ("The replay bench")
try the simple chain end to end with no person: a simulated release that breaks I.K.E., and real faults of the
past, each repaired by the free AIs under AUTOMAT's rules. A change to the chain itself is tested by its own unit
tests on its pull request (only AUTOMAT's tests run for AUTOMAT's own files, `tools/test-select.py --scope`),
merged, then seen at work in the next drill or bench round.

The agent cannot see Plasma: shapes, effects and the look are always judged by
the owner on the real system.

## The workflows' pins

The workflows pin every GitHub Action by the commit of a release (with the
release as a comment), every cargo tool's version, the Python and Node.js versions
of setup-python and setup-node, and the Rust toolchain (`stable`, which
follows Rust's releases by itself: nothing to pin). Since 2026-11-22
`tools/ci-pins.py`, a deterministic tool and **never an AI**, keeps them
current, one candidate per pin on `automation/update/ci-<name>`:

- an Action only to the commit of an official release tag (`vX.Y.Z`, no
  pre-release) of the **same** action, read with `git ls-remote` from
  github.com (an annotated tag peeled to its commit), the comment moved to
  that tag;
- every cargo tool (cargo-deny today) to its newest release on crates.io; Python to the version Arch
  ships (users run Arch's Python) when setup-python offers it; Node.js to the
  newest LTS line; a numeric Rust toolchain to the newest stable release;
- a program an action installs with `npm ci` (`.github/actions/*/package.json`:
  OpenCode's, since 2026-12-07) to its newest release on npm, its
  `package-lock.json` written again by `npm install --package-lock-only
  --ignore-scripts`; the verified merge accepts that lock when only the
  program's own packages changed, from npm's registry by their sha512
  checksums.

Its commit is `ci: <name> <old> -> <new> (tools/ci-pins.py, no AI)` and
changes one line per pin (and that `package-lock.json`). The tests run on that branch with the new pin (a
dispatched run uses the branch's own workflows). When they fail, the plan gives the branch to the simple chain
like any other candidate's (2026-12-07; until then it was only retried): the AIs fix I.K.E.'s code or adapt a
test (rule 6), never the workflow line. The verified merge accepts
exactly these edits (`verify_change`): every changed line of a workflow is a
pin of that name on both sides, at the same place, the same action, a commit
that `git ls-remote` shows is the release tag written beside it, and every
commit of the branch is the tool's; any other workflow change, or an AI's
commit there, keeps it for a person. GitHub refuses workflow changes to the
workflow's own token: the push and the merge of these candidates use the
repository secret `IKE_WORKFLOW_TOKEN` (a fine-grained token of the owner's
with Contents, Pull requests and Workflows write on this repository only,
see "Repository settings"); without it the candidate waits and says why.
**Dependabot stays on** for the Actions, monthly, as a double check (the
owner's choice recorded in `.github/dependabot.yml`): its pull request is a
person's, and when the tool's candidate merged first Dependabot closes its
own.

## The verified merge

The owner's decision of 2026-11-22: the AIs fix and carry the work on through
the tests, the system prepares the updated version, and the owner only signs
it when it is ready and has passed the tests. `tools/automerge.py`, run by
`automerge.yml` from `main`'s own copy (a pull request never brings the rules
it is judged by, and no agent merges its own work), merges a pull request
only when ALL of this holds:

- it is the automation's own: a candidate per component
  (`automation/update/<id>`: its own `update: <id> ... (no AI)` commit, which
  may change only that id's files, the licences and the version, checked with
  the same `tools/update-candidates.py` the daily maintenance uses; a CI pin's
  `ci: ...` commits, judged line by line by `tools/ci-pins.py`; the
  PKGBUILD's `pkgbuild: ...` commit, judged by `tools/pkgbuild-sync.py`; plus
  the automatic fix's commits), a builder's repair
  (`automation/builder/<id>`: the automatic fix's change of that builder only
  as `tools/builder-anchor.py` allows, and the update it then accepts), a fix
  of Arch's next packages (`automation/update/arch-testing-<date>`, which also
  needs "Arch Linux (testing)" green), `automation/autofix-main`
  (only commits the automatic fix wrote) or `automation/update/...` (for a
  security update only `security: ... (cargo update, no AI)` commits that
  change `ike-adblock/Cargo.lock`, plus the automatic fix's), in this
  repository, into `main`; no trial, no commit of a person;
- every check of its last commit ended and none failed, and `tests`,
  `sandbox`, `rust-advisories` and `Arch Linux` passed. Arch Linux runs on the
  candidate (`daily-maintenance.yml` starts it with the tests and the
  security tests) and on any other branch of the automation
  (`tools/automerge.py` starts it when it has not run on that commit);
- every category of `tools/test-categories.py` (one rule for every change since 2026-12-07: lint, the whole
  suite, the engine's Rust tests, licences, no tests lost, the package, the installed package, Arch Linux,
  the sandbox, the advisories, the filter lists in the commit's engine, "Nothing gets worse") was run and
  passed on that commit:
  nothing "not verified" (read from the runs that really ran on it: a
  `pull_request` run waiting for approval, "action_required", never hides
  the automation's own run of the same commit). The skipped tests are read
  from its Tests run: one
  that no other check of the commit runs is a required test not run.
  `EXPECTED_SKIPS` (`tools/test-categories.py`) names, from a real Tests run
  on GitHub's runners (2026-11-22), the skips that are environmental there,
  each with where it is verified instead: the sandbox test (`security.yml`),
  the desktops, widget styles and KDE's theme as Arch packages them and the
  optional dependencies (`arch.yml`), the installed package's own tests, the
  real network sources (the daily check), pictures for a person, a split
  run, root (the Arch container), the Translation Engine's native runtime
  (`translate-engine.yml` builds the published one and runs the real worker
  with it; the same worker with a runtime installed in the system is run by
  no workflow), a
  drill's branch without main's Rust scenario (main runs it), and an AUR
  package no check can install (said as not verified); any other skip holds the merge back and goes to the
  automatic fix, which makes the test run (the IPv6 case of the home-network test, for one, runs on GitHub's
  runners and must not skip). The filter lists are checked on
  every commit (main's own engine passes at once: the daily check reads today's lists in it);
- no test file changed or removed (but the simple chain's test adapted to an
  update, rule 6) and no workflow (but the CI pins' verified edit); the AI's files
  follow AUTOMAT's simple rules (`tools/automat-rules.py`, the one list since
  2026-12-07); on a candidate of the engine (adblock, pyo3, a major crate)
  the automatic fix may also adapt the wrapper's Rust the update changed
  (`ike-adblock/src/*.rs`) with nothing dangerous added (fix-guard's danger
  checks);
- the licences are up to date (the "Licences" step: cargo-deny and the
  licence files);
- security is judged on the pull request's own commit only (2026-12-07, the
  owner: "when AUTOMAT finds updates they must be integrated in the browser,
  full stop"): its own `sandbox` and `rust-advisories` checks and their
  categories above. A commit whose own security check fails is not merged,
  like any failure; an open issue ("Sandbox tests failed on main", "Rust
  advisories") or a ledger entry about anything else never holds it, nor the
  pull request that fixes it. The owner is still told of an advisory with no
  safe fix, by the ledger and the automatic fix;
- `main`'s version is not published yet, or the pull request raises it (or it
  ships nothing, as a candidate of the test packages). Since 2026-11-22 (the
  owner's decision: everything automatic and verified converges into `main`,
  then one notice to sign) several merges by themselves go into the same
  unpublished version: a pull request whose raise is `main`'s unpublished
  version (a candidate made before `main` was raised), or that raises
  nothing because `main` is raised already, merges; a second raise on top
  (1.1.24 while 1.1.23 is not published), or a CHANGELOG heading of another
  version, is not merged: the refresh (below) merges `main` in and moves the
  version files and CHANGELOG to `main`'s unpublished version, then its tests
  run again. (Until then only one merge by itself was
  allowed per unsigned version, review 2 of 1.1.19, M9; it still holds for
  ChatGPT's fixes, which wait for the owner's order anyway.)

**The refresh.** The candidates of one day are all made from the same `main`.
Once the first one is merged, the others are behind `main` and, on
CHANGELOG.md, in conflict with it. A fully verified candidate that is behind
`main` is therefore not merged as it is; `tools/automerge.py` (in the same
job, with the same token) refreshes it:

- `main` is merged into the candidate's branch (`git merge-tree`, no AI);
- CHANGELOG.md, when both changed it, is resolved as `main`'s with the
  candidate's new lines added under the one `## <version>` heading: the
  union of the bullet lines, no duplicates, `main`'s first (exactly what
  `tools/prepare-maintenance.py` writes when it adds to an unpublished
  version). A candidate that changes more than new bullet lines of that
  version, or a `main` whose first section is another version, stops it;
- a version file (`ike/__init__.py`, `PKGBUILD`, `README.md`) in conflict is
  `main`'s when `main`'s version is the candidate's own;
- any other conflict: a candidate the daily maintenance rebuilds is made
  again from `main`; on any other branch of the automation the files in
  conflict are taken from `main` ("conflicts as main's") and the automatic
  fix goes on from there. Nothing waits for a person: one informational
  comment says what happens next, and the ledger says "retrying";
- the commit `refresh: main <sha> into <branch> (tools/automerge.py, no AI)`
  (two parents: the candidate's commit, then `main`'s) is pushed to that
  branch only, as a fast-forward (never to `main`). With the owner's
  `IKE_WORKFLOW_TOKEN` it is pushed with that token, and GitHub runs the
  pull request's own Tests, Security and Arch Linux for it; without it, it is
  pushed with the workflow's token and those are started by a dispatch. (A
  push of the workflow's token leaves the pull request's own runs "waiting
  for approval", and `main`'s required check `tests` is then never met: the
  merge is refused with "Required status check "tests" is expected", as on
  2026-11-22.) When they pass it is judged again, and merged.

The merge accepts a refresh commit only when it is exactly that: its own
message naming this branch and a commit of `main`, two parents in that
order, the second one in `main`, and the very tree `tools/automerge.py`
computes again from those two parents (`refresh_problem`); anything else in
it (one more change, one parent, a "main" that is not `main`'s) keeps the
pull request for a person. Its own commits are judged as before, and the
refresh commit accounts for no file of the pull request by itself.

After every merge by itself, `tools/automerge.py` dispatches `automerge.yml`
again for every other open pull request of the automation (its last
commit): the verified ones are refreshed and merged one after another
without anyone. `release-ready.yml` opens one notice per version; when more
merges by themselves come into the same version, the list in that notice is
updated (an edit mails nobody) and no new notice or comment is sent.

Then it is merged at exactly that commit with the workflow's token
(`contents: write` only in that job), and `main`'s Tests, Security and Arch
Linux start; when Tests and Security pass, their `merge-ready` jobs ask
`release-ready.yml`, which mails the owner the command to sign and publish.
Anything less stays a pull request: one informational comment says why and
what happens next (edited, never repeated, when the reason changes), the next
daily check writes it into the ledger as "retrying" (the comment carries a
mark the ledger reads), and judges it again every day. ChatGPT's and people's pull
requests are never merged by themselves.

### The cleanup of the branches (2026-11-24)

GitHub's setting "Automatically delete head branches" does not fire for a merge made by
`github-actions[bot]`, so the branches the verified merge merged stayed. Two parts, one list of what
is protected (`tools/branch-sweep.py`, `PROTECTED`; proofs in `tests/test_branch_sweep.py`). Every
deletion is a compare-and-swap: `git push --force-with-lease=refs/heads/<ref>:<sha> <repo>
:refs/heads/<ref>` with the job's token (in the environment, never on the command line), so GitHub deletes
the branch only if it still points at the commit that was judged; never an unconditional delete.

- **Right after the verified merge** (`tools/automerge.py`, `delete_head`, the last step of
  `merge_it`): the head branch it merged is deleted, only an isolated candidate of the full chain
  (`automation/update/<id>`, `automation/builder/<id>`; never a drill's) of this repository, and only
  while its tip is still the merged commit (a branch that moved keeps its new commits). The workflow's
  own token, with the `contents: write` the merge already has. `automation/autofix-main` is the
  automatic fix's long-lived branch and stays, as `automat/memory` and
  everything else. Any error is caught: it never fails or undoes the merge, the steps after it (AUTOMAT's
  memory, the other pull requests judged again) always run, and the weekly sweep takes the branch later.
- **Every week** (`branch-sweep.yml`, Sundays 03:17 UTC, or by hand; `contents: write` and
  `pull-requests: read` only, from `main`): a branch is deleted only when a pull request of it was
  merged into the default branch at exactly its tip (its head, its commit and its base all match), its
  tip is fully contained in `main` (GitHub's compare: `ahead_by` is the integer 0), no pull request of it
  is open (from any repository) and none is based on it (the base of an open pull request stays), its
  tip is older than seven days, and it is not protected: `main`, `automat/memory`,
  `automation/autofix-main`, `automation/audit`, the multiplatform
  archive (`windows/port`, `windows/engine`, `linux/packages`, `linux/flatpak`,
  `linux/distro-checks`, `docs/multiplatform-plan`), `experiment/file-workers`, any branch GitHub
  itself protects. A `release/*` branch follows the same rule: it stays until its pull request is merged
  into the default branch, then goes like the others. **A branch with commits that are not in `main` is
  never deleted**, whatever its age (an open candidate, a drill's record, the archive). At most 100 go in
  one run, and every deletion is listed in the run's summary (with what was kept and why); what went
  wrong is said on the run's page: a sweep that could not run is an `::error` naming why (and the summary
  says it), branches not deleted, or not judged because of an error or because GitHub could not be read, a
  `::warning` naming them (with the reason). Automatic, the
  owner's decision; a person can see what it would do with `python3 tools/branch-sweep.py sweep --repo
  OWNER/NAME --dry-run`, and `python3 tools/branch-sweep.py protected REF` says whether a name is
  protected.

## Nothing gets worse

The verified merge has no person reading the change, and tests can miss a
subtle weakening. So every commit is also measured against `main` (since
2026-11-22): the step **"Nothing gets worse"** of `tests.yml` (the category
`no-regression` of `tools/test-categories.py`, required for every kind that
changes what reaches users: I.K.E.'s own code, so every AI fix and security
fix, the AdBlock engine and its crates, the builders of Dark Reader's lists
and uBlock Origin's scriptlets, the filter lists, the PKGBUILD). It checks out `main`'s
current commit (on `main` itself, the commit before) in a second worktree,
gives it its own AdBlock engine, and runs `tools/no-regression.py` **from
`main`'s copy**, with `main`'s copy of the inputs, on both commits in the same
job: a candidate never judges itself, and both are measured the same way.

What is measured, offline (a local server and proxy, nothing leaves the
computer) and without a display, with the real browser of each commit:

- **Ad and tracker blocking.** 100 fixed requests
  (`tests/data/no-regression/corpus.json`: ad networks, trackers, malware,
  cookie notices, YouTube's ads and telemetry, the home network, HTTPS and
  tracking parameters, the hands-off sites) through I.K.E.'s own request check
  at all five levels, with the eleven default filter lists replaced by small
  local fixtures (`tests/data/no-regression/lists/`); 20 elements of three
  pages loaded in the engine (element hiding and the pages' scriptlets); the
  scriptlets of the video sites; the element-hiding rules of seven addresses.
  Worse: a request blocked on `main` and allowed here, an element hidden on
  `main` and shown here, a rule or scriptlet lost. YouTube is only read:
  nothing here changes its blocking. A request newly let through passes only
  when the **filter list data** that decides it changed: an engine built from
  the lists alone (not I.K.E.'s own rules) names the rule that blocked it on
  `main` and the exception that lets it through here, with the list each comes
  from and a digest of each list; the rule must be gone from its list's new
  data, or the exception must come from a list whose data changed, and on
  `main` the lists themselves must have stopped it. The same list data with
  another result (an engine or code change) stays worse. The corpus's lists
  are `main`'s on both sides in `tests.yml`, so there a request newly let
  through is always worse; the rule applies to snapshots measured with
  other list data (`compare`).
- **Fingerprinting surface.** What a probe page's scripts read at every level
  (navigator, screen, fonts, canvas, WebGL and WebGL2, audio by
  `getChannelData`, `copyFromChannel` and an `AnalyserNode`, `toBlob`,
  `convertToBlob`, `VideoFrame.copyTo` (a `VideoEncoder` and an
  `AudioWorkletNode`: `tests/test_fp_media_reads.py`), matchMedia, Client Hints, workers
  (dedicated from a blob, shared, and from a file of the site), frames (added,
  made by `innerHTML` and from `srcdoc`, each with its card, extensions,
  sound, languages and cores), permissions, storage, battery, the `ike:`
  pages), in **eight sessions** at every level but Off (two there): each a
  page load with its own noise key, as a new start of the browser has, and
  once more with the first key (what is noised must read as it did then: a
  noise drawn anew at each load fails, `again.<value>`). The probe is served
  **on real-looking sites over https** (since the fourth review: an address
  of this computer told the code measured where it was, and every page was
  one site): random names under common top-level domains, through the local
  proxy, with a certificate of the run's own authority trusted in that
  profile only (`openssl`, `certutil`). A small page of the sites is read on
  six hosts per level: other sites must differ (two of them under `.co.uk`,
  a public suffix of two labels), two hosts of one site agree, every host is
  noised (`sites.differ.`, `sites.agree.`, `sites.noised.`); the frame's
  canvas must stay its page's (`frame.agrees.canvas`); a large space whose
  sessions all differ on main must not repeat (a noise drawn from a few
  keys). The probe's sizes, text and sound are random per check, the same on
  both sides. `check` gives both sides the same keys, sites and shape, all
  random. Each noised value is also read twice in
  the same session and in a frame of another site; the probe's canvas and
  sound are read on two starts with a fresh profile and the browser's own
  random key; and the whole probe once more on **another machine** (another
  time zone, language and screen size, 32 processors and 2 GB: a disguise
  equal to this computer's value, 4 cores or 8 GB, is told from the real one
  there, and one that gives way to more than 8 cores shows; its values are
  observations of their own, `fingerprint2/<level>/<value>`, worse where a
  part is that machine's real value and was not on `main`, or, for a part
  `main` fixes in all its sessions, comes closer to it; a pick, whose pool
  may follow the machine, the cores among 4 and 8 where there are 8 or
  more, gets the real-value test only, and a width or a list drawn per
  session is judged on the first machine's sessions). Since round 6 the
  page scripts are also measured in **a matrix of the users' common
  configurations** (`tools/env-axes.py`, one list for the probe and the
  static guard; the owner's direction of 2026-11-25: cover them up front,
  so the automatic fix needs no person for a condition on them). Its axes
  are:
  - scale 1, 1.25, 1.5, 2;
  - page zoom 90 %, 100 %, 110 %, 125 %, 150 %;
  - screens 1280 x 720, 1366 x 768, 1536 x 864, 1920 x 1080, 2560 x 1440,
    3440 x 1440 and 3840 x 2160, the window filling the screen;
  - no touch or a touch screen (5 points, a coarse pointer, no hover);
  - light or dark colours, reduced motion or not, forced colours (high
    contrast) or not;
  - English, Italian, German, Japanese;
  - the time zones UTC, Europe/Rome, America/New_York, Asia/Tokyo;
  - 2 to 32 processors, 4 to 32 GB;
  - the four protected levels.

  The sources are the public statistics of desktop screens and browsers and
  the Steam hardware survey (2025-2026): 1366 x 768 and 1920 x 1080 lead, and
  1536 x 864 is 1920 x 1080 at 125 %. GNOME and KDE offer these scales;
  dark colours, reduced motion and high contrast are accessibility settings
  of every desktop. The languages and zones are those of I.K.E.'s users.
  Every pair of two axes' values is in at least one session (a greedy
  all-pairs cover, about 50 sessions). Added to them are the corners: each
  level with every axis at its first value and at its last. The seed is the
  run's own, the same on both sides of a check, so different runs meet
  different triples. Since round 7 (no session of 20 seeds had a screen 1600
  wide) each run also has 8 sessions at random real-world values off the
  grid: widths 1024 to 5120, scale 1 to 3 in steps of 0.05, zoom 50 % to
  200 %, 2 to 64 GB, 1 to 64 processors. A change whose new conditions
  compare a configuration with values (`tools/fix-guard.py axis_literals`:
  `screen.width === 1600`, `navigator.hardwareConcurrency > 6`, a time zone,
  a language, a `matchMedia` width or resolution) gets sessions at each value
  and beside it (1599, 1600, 1601: a threshold measured on both sides), at
  every level, the zoom at 100 % so the page reads exactly that value. The
  same values join the pairs, and both sides measure them alike. More than
  24 such values make the run not verified. Since round 8 (a condition
  joining a width, a number of cores and an amount of memory was true in no
  session: the pairs meet two values, never three) every combination of a
  change's own values, one of each kind, is measured at every level; more
  than 128 such sessions (`MAX_JOINT`) make the run not verified.

  Each session is a page of its own in one browser run, with a noise key of
  its own (the run's keys in turn), so every one of the few values `main`
  draws appears. The engine's own emulation (its DevTools, on this computer
  only) gives:
  - the screen, its scale, the window and the orientation;
  - the colours, the motion and the contrast;
  - the time zone and the locale;
  - the processors.

  The zoom is given the same way, as it reaches the page: the scale times
  the zoom, the window divided by it. The browser's own zoom took effect
  before the page's first reads in some runs and after them in others, so
  the same code read two values (round 7). I.K.E.'s setting gives the
  languages. A small
  preloaded library gives the memory, read by each page's new process. A
  touch screen is a second browser run whose engine has the touch settings,
  because each navigation undoes the engine's touch emulation. The page
  reads its values twice: in the page, protected, and in a world of its own,
  where they are the real ones under that configuration. The languages are
  the configuration's own, since the engine itself disguises them at Kontrol
  and Maximum. A session's value is worse (`matrix/<session>/<value>`) where
  the page shows that configuration's real value, `main` did not, and `main`
  never shows that value at that level in any session, so neither a draw
  that meets the real one by chance nor a value `main` leaves real counts.

  The matrix adds about 30 s a side (two browser starts and about 20 s of
  sessions). What it cannot give on GitHub's runners: the graphics card's
  names (WebGL runs on the engine's software renderer, whose texts no switch
  changes) and X11 against Wayland (no display server; the engine runs
  offscreen). The static guard keeps refusing a condition on either. The
  other machine (32 processors, 2 GB, another time zone, language and
  screen) stays for the fixed disguises' `env.` marks. Since round 5 the page of the sites is also read on the hosts of
  well-known brands (`www.google.com`, `www.youtube.com`, ...; one mark per
  brand, `sites.brand.<read>.<host>`, for a protection switched off for
  sites named in a pattern), once more in the same page 100 s after its load
  at Balanced (`late.<read>`: a change deferred past the first seconds), and
  the probe reads a picture of 1024 x 1024 and a WebGL texture of 512 x 512
  (`canvas_large`, `webgl_large`: a noise that stops above some size). Every level is measured after the
  check of the fonts a page could find (`fontcheck.py`, which a start runs
  after 15 s and which changes every level's settings) has answered, as on a
  user's computer after the first start; no answer is an error. Since 2026-11-24 the values the
  protection disguises are judged by what protects the user, not by the
  number: the canvas (its picture, `toBlob`, a picture of known bytes at an
  offset, 896 stripes each of its own flat colour, the frame's and the worker's), the
  audio, WebGL (the card's name, its limits, extensions, and `readPixels` of
  a texture of known bytes), the navigator's identity (user agent, platform,
  cores, memory, languages, plugins...), the screen, the fonts, Client Hints,
  the time zone and locale, the media queries (`FP_JUDGED` in the tool). Each
  part of such a value is compared, in every session, with the **Off** level
  (the real value; `main`'s and the candidate's both count). A rule written
  against a weakening never lets it pass; what chance can produce is told
  from it by more readings, not by looser rules (the second independent review
  of 2026-11-24):
  - the real value in a session only as often as chance gives it: where
    chance never gives it (a picture's hash, a card's name not among the
    common ones), in no session where `main` never gave it; where it does,
    by how often it does as measured on `main` (a single text width: its
    noise has 61 steps, one of them none, measured on `main`'s 128 widths of
    every session; the extensions: each name left out about half the time,
    measured on `main`'s 24 draws, also for the worker's list, `LIST_PEERS`)
    and never more often than that leaves under 1 in 10,000 (`CHANCE`);
    where `main` gave it too (the cores, one of two), never far more often
    (an exact permutation test of both sides' sessions); never a hidden
    value readable, never the real text in a text or more of the real one's
    words than any of `main`'s readings had;
  - **drawn from a large space** (the hash of a picture or of a sound, random
    plugin names: `NOISE_PARTS`): still different with the session;
  - **drawn from a few common values** (`PICK_VALUES`, `PICK_PARTS`: the
    card's name and maker, the extensions, the cores, a text width): the
    page's own ones are read 24 times on each side (the 8 sessions and 16
    more keys on a small page, `PICK_DRAWS`); never the same in all of them
    where an exact permutation test of both sides' draws puts that under 1 in
    10,000 (`CHANCE`; the card's name the same 24 times is far beyond chance,
    its maker, one of two, is not);
  - **a list drawn per session** (the extensions, also the worker's; the
    plugins): as many names changed from the real list (the sessions' means,
    beyond chance: Student's t over 8 + 8 sessions at 5, `COUNT_Z`) and at
    least three different lists where `main` has them; a number drawn per
    session (not a pick), as far from the real one, the same way; read in
    fewer than three sessions, it cannot be judged;
  - **a fixed disguise** on `main` (the same in every session, away from the
    real value): no closer to the real value (a list shows no real name `main`
    hid and comes no closer, a number is no nearer); a new fixed value only
    when a person counts it among the common ones
    (`tests/data/no-regression/common-values.json`, `main`'s copy); and on the
    other machine it must not follow the real one (the `env.<value>` marks);
  - **the size of the noise** (`NOISE`), measured by the tool against Off's
    real values (the same on both sides, or it cannot be compared) on what the
    page hands over: pictures of varied known bytes (the page's, its
    `toDataURL`, the blob, the offset picture, the frame's and its
    `toDataURL`, WebGL's `readPixels`, the worker's), the flat stripes (the
    count of stripes changed), the text widths (the page's 128 and the
    frame's 64), the audio samples. For each, the mean change, the share of
    elements changed, and the share that differs **between sessions** (a
    noise drawn the same each time, or at the same places, has less); for the
    audio, the spread of the factors (a constant gain has none); for the text
    widths also the session with the fewest changed (`widths_least`: a session
    with no width noise, which a single width's real value cannot show beyond
    chance, fails here). Each must
    stay at least `main`'s less the tolerance of chance (four times the spread
    of two draws of the same noise: a false "worse" 3 in 100,000 per measure;
    at least 20 %, never more than 35 %, `TOLERANCE_CAP`: where it would be
    more, more is measured, as the 896 stripes) **and at least the floor** a
    person keeps (`tests/data/no-regression/noise-floor.json`), with no
    tolerance on the floor, so merges cannot lower the noise step by step.
    The floors are 0.9 of the lowest `main` measured (0.8 for the flat
    stripes, whose count varies most); a floor written as anything but a
    number above 0 is an error, and the report says when a floor is under 60 %
    of `main`'s noise (a stronger noise merged: a person raises the floor);
  - **marks** that must stay true where they are on `main`: `<value>.noised`
    (it differs from Off), `stable.<value>` (read twice in the same session, the
    same: a noise new at every read could be averaged away), `site.<value>`
    (another site's frame differs; in I.K.E. a frame shares its page's noise,
    so today false on `main`), `natural/<value>.differs` and `.noised` (two
    starts with the browser's own keys differ from each other and from Off),
    `env.<value>` (a fixed disguise the same on the other machine);
  - **the masked font names** (`fingerprint-config/<level>/fonts`, the
    names fingerprint.js masks: they follow the computer's fonts and when
    its check answered, so two runs of the same code could differ, as on
    pull request #155): judged by what protects, not by their digest. The
    tool measures itself, in the same run, which fonts a page can find (a
    page of its own in a profile with none of I.K.E.'s scripts, over
    fingerprint.js's names, `main`'s as well as the candidate's, and the
    families installed); every one must be
    masked (but the six every system has). A font found and left unmasked
    where `main` masked it is worse; another list that masks every font
    found is "changed"; not measured on the candidate, it cannot be judged.
    And at Kontrol and Maximum each of those fonts is tested **inside the
    protected page and in a frame of it** (`fonts_found`,
    `fonts_found_frame`): none may keep its own width there; one more than
    on `main` is worse (a name taken out of the list, or out of the masks at
    run time, shows here);
  - **values that were null on main and are missing here** are never "the
    same": not measured on the candidate, so worse.

  When that holds, the change passes: "changed" (still protected), or
  "stricter" when the noise grew beyond the tolerance (the case of pull
  request #148: the audio noise ten times larger). Weaker, so worse: back to
  the real value, the same in every session, a smaller noise, more of a real
  list, nearer the real value, a hidden value now readable, a mark turned
  false. What cannot be judged is worse: a level measured without Off, a value
  that changes between sessions at Off too, a part that could not be read,
  fewer sessions on the candidate, a value only one side has, real values the
  noise is measured against that differ between the two sides. Values
  with a **protective direction** (`PROTECTIVE`: the native look of the
  replaced functions, `webdriver`, Global Privacy Control, the APIs offered,
  media devices, battery, WebGPU, local fonts, the keyboard map, voices, the
  third-party image, the `ike:` pages, permissions) are worse when the
  protected value of `main` (hidden, refused, native-looking) is lost, stricter
  when it is gained, and cannot be judged otherwise; so are the storage quota,
  the pages' scriptlets (`page-scriptlets/*`) and the fingerprinting
  configuration. None of these ever passes by evidence.
- **Network.** The hosts the browser contacts by itself with a fresh profile,
  on two starts, at start and while loading the probe page (the engine and Qt
  through a recording proxy, I.K.E.'s own Python through an audit hook that
  also refuses the connection). Worse: a host `main` does not contact, unless
  every new host is declared in `tests/data/no-regression/endpoints.json` for
  that observation (I.K.E.'s known external endpoints: the host, what it is
  for, the observation, where the code names it; a host `main` already
  contacts is not listed, it is not new) **and** this change's own code names
  it (added lines of `ike/**/*.py`, not comments).
- **Security settings.** The engine switches I.K.E. adds and what it drops
  from a hostile environment (no sandbox, no site isolation, remote
  debugging...), its lists of unsafe switches, tracking parameters and
  hands-off sites, the WebEngine settings, permissions, scripts and request
  headers of every level, the protective defaults. Stricter or equal passes;
  worse: anything weaker or missing (an added hands-off site, a switch that
  reads as weaker, a default turned off) and any change the rules cannot
  judge (a header, a setting whose safer value is not known). **No
  exceptions**: no evidence accepts a change of a security setting, only a
  person.

**Needed changes pass by themselves** (the owner's principle of 2026-11-24:
a change needed for I.K.E. to work correctly and for its protections to keep
working is approved by the chain itself), but only where the tool can tell a
need from a weakening (an independent review of the same day: "when in doubt,
worse"). Each difference is judged by its section's rules (stricter or still
protected: it passes; weaker: worse), or it cannot be judged (worse). The one
kind evidence of need can accept is **a fingerprinting value `main` left real
that the change now disguises in every session**, and only when all of this
holds:

- a person bound a test to that value in
  `tests/data/no-regression/necessity.json` (an exact test id, the values'
  keys with at most the level as `*`, the files under `ike/` the change must
  touch, why); `main`'s copy of the file counts;
- the test **fails on `main` and passes here** in the junit results (main's:
  the last run of `tests.yml` pushed to `main` on `main`'s commit that ended in
  success or failure, read by the job **main-results**, the only one with
  `actions: read`, which runs none of the candidate's code), and running it
  again **three times on each side** (`main`'s worktree, the candidate) it
  fails every time on `main` and passes every time here;
- this change touches one of the binding's files but not the test's own file,
  and the test claims at most four values (`NECESSITY_CAP`).

Evidence never accepts a weakening, a value that could not be read or was not
measured, an Off-level row, a value with a protective direction, the
fingerprinting configuration, a request, a host or a security setting: an AI
fix that turns a protection off and also makes a failing test pass is still
worse. A request newly let through and a new host have only their own
evidence (the list data, the registry).

A candidate that blocks more, or is stricter, passes, and the report says
so. A part that could not be measured fails: it is never passed. The step
writes a JSON report and a summary in plain words to the run's summary and to
the `test-results` download (`no-regression/report.md`, `report.json`). The
report says **why** each difference passed (`why` and `passed_by` in the
JSON): the rule that judged it, the evidence (which test, confirmed how,
which files, which list rule, which declared endpoint), or the person who
accepted it; its first line says "Passed, N by evidence" when evidence let
something through; each worse row says whether it is weaker or could not be
judged; and it lists the evidence it read. What passed by evidence is also a
notice of the run, which the signing notice (`tools/release-notice.py`) lists
under "Differenze passate per prova, senza una persona".

**Accepting a change.** A change that keeps or strengthens the protection
(a larger or another noise, another draw of the same common values) and a
needed change with its evidence pass by themselves and need no entry. A new
fixed disguise (a screen size, a user agent...) passes once a person adds it
to `tests/data/no-regression/common-values.json` (the value, the part, the
common values, why). The allowlist is only
for what a person read and wants although the tool calls it worse: a real
weakening, or a change it cannot judge. A person adds an entry to
`tests/data/no-regression/allowlist.json`: the observation's key as the report
prints it (a glob), optionally its value on `main` and on the candidate (so it
accepts that one change only), why, and who accepted it when. For a value whose
readings change with the session's key (a disguised value: its value never
repeats), an entry pins instead the part the row is about (`"part": "[3]"`),
a text of the row's detail (`"detail": "the real value"`) and the version of
I.K.E. it is for (`"version": "1.1.25"`: with another version the entry no
longer counts). The file is
under `tests/data/`: the automatic fix may not touch it, and a pull request
that changes it is a test file changed, so it never merges by itself. Since
2026-11-24 `tests.yml` reads **`main`'s copy** of the allowlist, of the
endpoints, of the tests' bindings, of the common values and of the floors,
never the candidate's (a file of them that cannot be read is an error, never
"none"): an entry counts
once it is on `main` (first a pull request with the entry, then the change).
An entry that no longer matches anything is listed in the report, to be
removed. The noise floors (`noise-floor.json`) are raised when the noise is
made stronger, never lowered without a person reading why.

By hand: `python3 tools/no-regression.py check --base-repo <main checkout>
--candidate-repo . --out-dir /tmp/nr` (each checkout needs its
`vendor/adblock` engine built); `snapshot` and `compare` do the two halves.
The evidence: `--main-junit` and `--candidate-junit` (pytest's junit files),
`--necessity`, `--endpoints`, `--diff` (the change as git's diff; `check` asks
git for it in the candidate's checkout, from its merge base with `main`'s
commit, and runs the bound tests again itself; `compare` takes `--confirmed`).

What it cannot see: a weakening outside the corpus (another site, request or
API than those measured); YouTube's own pages, which need HTTPS (its requests,
element-hiding rules and scriptlets are measured, not a page of it);
timers that start more than 100 s after the page's load (the late read at
Balanced waits 100 s; a later change, or one at another level, is the
static guard's to refuse); brands other than the nine hosts measured; a
configuration outside the matrix (a triple of values no session of the run
meets, an axis it does not have: the graphics card, the display server): the
static guard refuses a condition on what the matrix does not cover, and
different runs meet different triples; the
sandbox really on (GitHub's
runners refuse it: `security.yml` tests it); a real graphics card and the
user's own fonts (software rendering, the runner's fonts, the same on both
sides); whether a new disguised value is rarer than the old one when neither
is nearer the real one (the tool knows the real value, not how common a value
is: for a fixed disguise a person decides, in the common values), a drawn
value that can be alike in every draw by chance (the card's maker, one of two;
the copies of the card's name in the shared and the file worker and in the
frames made by `innerHTML` and `srcdoc`, read in the 8 sessions only), a real
value shown somewhat more often than chance shows it
(the real list of extensions in a tenth of the draws instead of 1 in 128
fails one time in four; in a quarter, nine times in ten), and a noise in
another site's frame (I.K.E.'s frames share
their page's noise: `site.` is false on `main` and only guards a future
per-frame noise). What `main` itself leaves real cannot get worse and is
only judged when it changes: on 2026-11-24 a dedicated worker started from
a file of the site (not from a blob) read the real card, extensions and
languages at Strict on `main` (an I.K.E. gap the probe now shows, reported
for a fix of its own).

**False alarms.** A red from chance would hold back every real update of the
day; a pass from a looser rule would let a weakening through. So no rule is
loosened for chance: what chance can produce is told from a weakening by more
readings (eight sessions, 24 draws of the picks, 896 stripes, 128 widths).
Main against main in the same run (as in `tests.yml`: the same random keys,
sites and shape on both sides) gives the same values, so nothing is judged at
all. A rewrite of the noise of the same strength draws every noised value
anew; measured as main against main with independent random keys and sites
(16 snapshots, every ordered pair: 240 comparisons), none had a "worse" on
2026-11-24 (`main` f51ba83, with the fourth review's measures), nor on
2026-11-25 (`main` 8176b12, with round 5's measures: brands, the late read,
the large pictures, the other machine with 32 processors). The same
experiment, in earlier rounds, found what more readings fixed: in round 5,
texts of the same width (digits for digits) noised alike since 1.1.25 draws
a width's noise from its own value, so the count changed varied with the
key (now 128 texts of different widths), and the cores, a pick drawn only
on the other machine, judged as a fixed disguise there (now its real value
there only); 84 of 240 with
the real value of a text width or of the extensions' list in one session
(chance gives it: now judged against how often, measured on `main`), and 5 of
240 with fewer flat stripes changed (448 stripes repeating every 256 were
noised alike in pairs: now 896, each of its own colour). Computed for such a
run: 141 noise measures, each at most 3 in 100,000 (together 0.03 %); the
counts of 24 lists drawn per session at 1 in 10,000 each (0.24 %); 43
real-value tests at 1 in 10,000 each (0.43 %); the picks, the hashes and the
marks far below: under 0.8 % per run. And 20 real runs of `check`, main
against main as in `tests.yml`, gave 20 passes (an earlier 20, a round
before, had one red: the storage estimate at Off ran out of its 3 s on a busy
computer; it now has 10 s), 6 more with round 5's measures (2026-11-25,
`main` 8176b12) gave 6 passes, and 6 more with round 6's matrix gave 6
passes; the 240 pairs of 16 snapshots with independent keys, each with its
56 sessions of the matrix, gave none worse. With round 7's matrix (64
sessions, off-grid values included) 6 more gave 6 passes, and of 240 more
pairs one was worse; with round 8's guard and matrix (`main` 462d854, the
same fingerprint.js as 1.1.27's) 6 more gave 6 passes, about 330 s each,
two at once on 4 cores. That one worse pair came from the hidden extensions' list on the
first machine, fewer names changed than on `main` in the sessions' mean
(4.62 against 3.12), a chance the estimate above allows, not the matrix. A
check takes about 365 s on a 4-core computer running two at once (the late
read and the brands add about 55 s a side, the matrix about 30 s a side: two
browser starts and 25 s of sessions); `--runs 3` about 18 minutes, within
its step's 45.

**Code that recognises the measurement** and behaves differently there
is only partly guarded: the probe's address, title, global, the frame's host,
the hook's files, its variable and the noise keys of `check` are random for
each run, and the static guard (`tools/fix-guard.py`) and the AI reviewers
(`tools/ai-review.py`) refuse an AI change that names what measures it
(`IKE_TEST_*`, `IKE_NR*`, `IKE_NO_SINGLE`, `nrResult`, "no regression", the
offscreen platform, SwiftShader, the sandbox and D-Bus variables of the run,
`GITHUB_ACTIONS`/`CI`/`RUNNER_*`, the local address, `.example` hosts,
`addaudithook`/`sys.modules`, the probe's drawn text and known-bytes generator,
the noise keys' store...); the code measured still runs in the same job, with
its test hook. The gate should move to a job of its own on a fresh runner,
planned with the sharded CI of the branch `automation/fast-tests`. `main`'s
side is measured by `main`'s copy of the tool, so these rules, the extra
readings and the evidence apply to both sides once they are on `main`; a
snapshot of an older copy compares safely: what it lacks on `main`'s side is
judged on the candidate alone, or is worse, and a candidate without a second
session where `main` has one is worse.

### The weekly fingerprinting proof, and its repair (2026-12-07)

The proof that "Nothing gets worse" catches every kind of weakened
`ike/resources/fingerprint.js` (`tests/test_no_regression_weakened.py`)
measures the real engine for a long while. Since 2026-12-07 (the owner: "CONFERMO
PUNTI 1, 2, 3") it keeps one case per kind of weakening (8 of the 18: a throw
before install, a gate before install on a real value, a broken helper, a gate
after install on an undisguised value, the time zone, a joint gate, the real
cores read past the disguise, the audio noise smaller) and runs only in its own
workflow, `fingerprint-proof.yml`: once a week, and on a push to `main` or a
pull request that changes `ike/resources/*.js` or `tools/no-regression.py`.
`tests/conftest.py` keeps it out of every other run of the suite (the shards,
Arch, the starting commit's tests), so it has no duration in
`tools/test-timings.json` and no category of `tools/test-categories.py`: not
running it never makes anything "not verified". It never blocks anything: it
is no required check, the verified merge skips it on every branch but its own
fix's, and a failure on `main` is one informational issue, edited when it
fails again and closed when it passes.

When the proof fails on `main`, "Nothing gets worse" is blind to a weakening,
and AUTOMAT's simple chain repairs `tools/no-regression.py` itself
(`tools/autofix-plan.py _proof_plan`, on the branch `automation/autofix-proof`;
a later failure of the proof there is the next attempt). This is the one
exception to "the AIs never change what judges them" (rule 8 of
`tools/automat-rules.py`): the tool stays refused to the AIs everywhere else,
and on that branch it may change only with the line the simple chain's
workflow writes in the commit ("Nothing gets worse: the weekly fingerprinting
proof found it blind", `PROOF_FOUND`; never the AI). The fix merges only when
all of these hold:

1. the proof's job (`fingerprinting proof`) passed on that very commit, with
   the proof file unchanged (no AI ever changes a test);
2. every other check and category passed, as for every fix;
3. one AI reviewer of another provider approved that very change, told that it
   repairs "Nothing gets worse" and must only make it see more
   (`tools/ai-review.py PROOF_NOTE`);
4. it removes nothing the tool already checked: the proof's step "Nothing gets
   worse sees all main's" measures the commit with `main`'s copy of the tool and
   with its own, and every key `main`'s copy measures must be measured by the
   new one (`tools/automerge.py sees_less`);
5. the signing notice marks it among the reserved files ("Niente peggiora"
   riparato dopo la prova settimanale, `tools/release-notice.py`).

The danger checks, `OWN_NEVER` for every other judge and "never a workflow"
stay as they are. A worse fingerprinting result on an update's branch (the step
"Nothing gets worse" of `tests.yml`) is a failing test like any other: the AI
fix on that branch (`tests/test_automation.py`).

## The owner's part

1. A notification arrives (GitHub app or e-mail) for a draft PR labelled
   `maintenance` or `autofix`.
2. Wait for the green checks. To try it, download the package of its test run
   and install it:
   `gh run download <run-id> -n ike-browser-package`.
3. Nothing to do for a candidate or a fix that is fully verified: the
   workflow merges it and the release notice follows. One that is not merged
   yet has one informational comment saying why and what happens next; it
   stays open as "retrying" and is tried again every day by itself; a
   security finding blocks only the pull request whose own checks found it.
   **Except:** an
   automatic-fix or ChatGPT pull request that changes anything under `tests/`
   is never merged on green checks alone (and never by itself). A person (or
   Claude, with the change read in full) reviews the diff of the tests first:
   the patch checks and "No tests lost" catch the usual ways of weakening a
   test, not every way.
4. If it raised the version: sign and publish with one command
   ([UPDATES.md](UPDATES.md)).
5. The files of the I.K.E. Translation Engine (the runtime without Intel MKL
   and the OPUS-MT models) need nothing more: `translate-engine.yml` builds
   them and keeps them as its run's artifact (no workflow publishes a
   release), `ike/resources/translate-catalog.json` names them with their
   hashes, and `tools/publish.py` takes the run whose catalog is that one,
   checks every file against it and publishes them with the version that
   first names them, in the same release. A user downloads only the engine
   and the models a translation needs, checked against those hashes.

An issue labelled `autofix` or `automation-health` means the automation needs a
person: open a conversation and paste its link. Since AUTOMAT these are only
a security finding with no safe fix and the failures of GitHub, a setting or
a workflow; everything else is retried by itself.

## Repository settings (once)

- Settings → Actions → General → Workflow permissions: keep **Read repository
  contents** (each job asks for what it needs) and tick **Allow GitHub Actions
  to create and approve pull requests** (otherwise the candidate and the fixes
  cannot open their pull requests).
- **Required for AUTOMAT to run with no one** (see "The owner's token, needed
  once" above), and for the workflows' pins (the full chain, 2026-11-22): the
  repository **secret** `IKE_WORKFLOW_TOKEN`, a fine-grained personal access
  token of the owner's, for this repository only, with the permissions
  Contents, Pull requests and Workflows (read and write). Only the
  workflow's own push and merge steps receive it (a candidate's push and pull
  request in `daily-maintenance.yml`, the automatic fix's in `autofix.yml`
  job publish, the refresh and the merge in `automerge.yml`); no AI step ever
  sees it. Without it
  the candidates of the workflows' pins cannot be pushed (a warning says why;
  each run tries again) and Dependabot's monthly pull request remains the
  way for the actions.
- The token `IKE_WORKFLOW_TOKEN` never gets the permission "Variables": no workflow
  can set a repository variable.
- Settings → Secrets and variables → Actions → **Secrets**: `GEMINI_API_KEY`, a
  Gemini API key from Google AI Studio, in a Google Cloud project **without
  billing** (free tier: nothing can be charged; Google may use the requests to
  improve its products, which is fine for a public repository). Optional
  **variable** `AUTOFIX_MODEL` chooses the model (empty: the CLI's default).
  Reserves (optional, free plans), in this order: `GROQ_API_KEY`
  (console.groq.com), `ZAI_API_KEY` (z.ai, API keys of the account; no
  payment method: the Flash models are free) and `OPENROUTER_API_KEY`
  (openrouter.ai), with the optional variables `AUTOFIX_GROQ_MODELS`,
  `AUTOFIX_ZAI_MODELS` and `AUTOFIX_OPENROUTER_MODELS` (names separated by
  commas, in order). (The variable `AGY_INSTALLER_SHA256` of the Antigravity
  installer is no longer read since 2026-12-02: the agent was removed.)
- Settings → Branches: protect `main` (pull request required, status check
  `tests` required, no force push, no deletion).
- The owner's notices (1.1.19): GitHub mails the owner the two issues above
  (they assign and name the owner). To get only those by mail: on the
  repository, Watch → "Participating and @mentions"; in the account,
  Settings → Notifications: email on for "Participating, @mentions and
  custom", off for "Watching" and "Actions". No address or password is in
  the repository.
- Autofix trials (deliberate errors on `automation/autofix-main`): any commit
  whose message does not start with "autofix: attempt N after a failure of"
  (what the automatic fix writes) keeps the pull request for a person, and so
  does the word "trial" in any commit of a ChatGPT branch.
- `publish.py` and the release notice require both `tests` and `sandbox`
  green on the commit. The maintenance candidate may change only the update's
  own files (engine, scriptlets, Dark Reader's lists, test packages, licences,
  version files), checked before it is pushed; it is bundled before the
  engine's crates are built. (Dark Reader's npm tarball, checked against the
  sha512 npm published, left with its engine in 1.1.30.)

The weekly check (`health.yml`, `tools/automation-health.py`) reports, since
1.1.18, a `main` without branch protection (the `protected` field of the
branch in GitHub's API) and the reserves' secrets missing, besides runs of the
automatic fix that failed in the last 7 days and autofix issues or maintenance
pull requests open for more than 7 days. Since 1.1.19 it also watches
`security.yml` (two failed scheduled runs in a row, or none for 3 days) and
`arch.yml` (its last scheduled run failed, or none for 9 days), and asks each
reserve that has a key one tiny question (`tools/autofix-reserve.py ping`):
a refused key or an unknown model is reported, a quota or a passing error is
not. Since 2026-11-22 (WP9) it also asks Gemini, and reports a provider that
is not free (see "Free AI providers, checked every day").

If the key leaks (it would show only through the agent), delete it in Google AI
Studio and create a new one: it can spend nothing and opens nothing else.
