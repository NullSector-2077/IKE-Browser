# Instructions for Claude

Read this first in every session, then README.md, ROADMAP.md (working rules,
decisions, status) and CHANGELOG.md.

- Talk to the owner in Italian: short, plain, no jargon. Repository
  documentation stays in English.
- **No information about the owner in the repository, ever** (the owner's
  order of 2026-12-01, strictly forbidden, for every session now open or
  started later and for every agent): no name, e-mail address, account,
  computer or component (processor, graphics card, memory, disk, screen),
  operating system set-up, sites visited, habits, skills, place
  or anything else that describes the owner as a person. This holds for
  files, code comments, tests, commit messages, pull requests, issues and
  measured results alike. A measure taken on the owner's PC is written
  without the PC (for example "an old PC without AVX2"); old PCs are
  described as about 10-15 years old, without AVX2. When unsure, leave it
  out. Commits carry an anonymous identity, name and address alike, never
  the computer's own (Claude: `Claude <noreply@anthropic.com>`; ChatGPT,
  Codex and every other agent: AGENTS.md; checked on every pull request by
  `tools/check-identities.py`). The same rule binds ChatGPT, Codex and every
  other agent, and holds for pull request texts, issues, comments and
  release notes too. Personal details found already on GitHub are never
  copied anywhere: say where they are, so that they can be removed.
- Arch Linux / CachyOS only. The multiplatform pull requests (#16, #14, #13,
  #11, #10) were closed on 2026-11-20 by the owner's decision; their branches
  (windows/port, windows/engine, linux/packages, linux/flatpak,
  linux/distro-checks, automation/audit, docs/multiplatform-plan) are the
  archive: never delete them.
- Priorities: simplicity, speed, protection, privacy. I.K.E. runs on any
  graphics card (NVIDIA, AMD, Intel, old and new). Processors without AVX2 are
  no longer a requirement (the owner, 2026-12-07: "Lasciamo che sia adatto ad
  AVX2, per i PC vecchi ci guarderemo"): no check holds an update back for
  them, and none is added again without the owner's word. By default the web engine chooses the GPU path, no
  forced flags. Only the user's own switch "Use the graphics card for
  everything possible" (Settings, Appearance; off by default; the owner,
  2026-12-05) asks the engine for the card where it would not choose it by
  itself, and it turns itself off when I.K.E. then does not close normally.
- **Speed and memory never block** (the owner's order of 2026-12-07, for every check and every agent): no
  update, candidate, test, verified merge or release is held back because it is slower or heavier. Speed and
  memory are measured, recorded and shown (the fixture `slower` in tests/conftest.py, the run's summary, the
  signing notice; tools/translate-update.py `slower`), never a failure. What still blocks: security and
  privacy, the protections' integrity, compatibility, a wrong result, a crash, a hang or a frozen interface, a
  lost feature, damaged data or components. A time limit that catches a hang stays a failure. No exception
  for one component, no other threshold in its place.
- Do not change YouTube ad blocking and do not reorganize menus or settings
  without asking.
- GitHub: Claude does everything on GitHub by itself (branches, pull requests,
  issues, workflows) without asking each time. Merging into `main` (the
  owner's decision of 2026-11-22): no AI agent merges by itself (AutoFix,
  Antigravity, Groq, Z.AI, OpenRouter...), and no agent ever merges its own
  work. Claude merges the PRs the owner asked for when all checks are green
  (the owner's standing order). Claude's own fixes of AUTOMAT (its tools,
  workflows and tests, never the browser's code) are merged by Claude
  as soon as every check is green, without asking (the owner, 2026-12-04:
  "I tuoi errori li devi correggere senza chiedermi il permesso. Le unisci e
  vai avanti"); the other rules here still hold. The same for AUTOMAT's work of the other Claude
  sessions (the owner, 2026-12-07: "perchè mi chiedete sempre l'autorizzazione se hanno i test verdi,
  unitela e basta, soprattutto te che sei la convo principale"): the main AUTOMAT session merges their
  pull requests on AUTOMAT (tools, workflows, tests, docs, never the browser's code), pinned to the head
  whose checks are all green, without asking the owner; the sessions agree among themselves on the order.
  ChatGPT merges only on the owner's explicit
  order, after green tests; people's PRs (ChatGPT's included) wait for the
  owner's order. The one exception, the verified merge (the owner's second decision of 2026-11-22):
  the automation's own PRs (a component's candidate
  `automation/update/<id>`, an AutoFix fix `automation/autofix-main` or
  `automation/update/*`) are merged by the workflow's own code read from
  `main` (`tools/automerge.py`, `automerge.yml`), only when fully verified:
  every check of the last commit passed (tests, sandbox, Security, Arch
  Linux), every category of `tools/test-categories.py` (one rule for every
  change) passed with nothing "not verified" and no required test
  skipped, no test file changed or removed, no protected file or workflow
  touched, licences up to date, its own security checks passed (an open
  finding about something else never holds it, 2026-12-07). AUTOMAT, the full
  automation (the owner's third decision of 2026-11-22; AUTOMAT is the
  owner's name for the whole automatic maintenance; in the owner's words:
  "intervento umano limitato solo alla firma. ike deve cercarsi gli
  aggiornamenti installarli testarli e correggerli da solo su github. 100%
  lavoro in team di ia", and: "niente annullamenti automatici, l'automazione
  deve essere in grado di riparare tutto, anche se comporta molti
  tentativi... niente deve rimanere indietro"): an AI fix, of tier-A
  protected code too (the ad-blocking adapter, the modules that decide the
  user's safety, I.K.E.'s own page scripts), is written by AUTOMAT's simple
  chain and merges by itself when it is fully verified as above, "Nothing
  gets worse" passed (the category `no-regression`), AUTOMAT's rules accept
  it (`tools/automat-rules.py` and the danger checks, `tools/fix-guard.py
  danger_problems`: nothing new that reaches out, no new host, no weak
  randomness, protection tables only grow; since 2026-12-02 it may change
  lines of protected code too) and one AI reviewer of another free provider
  than the author's approved that commit (`tools/ai-review.py`). Tier B (workflows,
  tests, tools, the signing and update channel, the package, what comes
  from others) is never changed by an AI; the two exceptions (the owner,
  2026-12-05): on the branch of a component's update an AI may adapt a
  failing test when the new version really changed what it checks: only
  that test, never weakened, the reviewing AI must approve that very change
  and the signing notice shows it first (`tools/automat-rules.py` rule 6);
  and an AI may repair one of AUTOMAT's own tools when AUTOMAT found the
  error there (rule 7; the owner: "stiamo costruendo automat per essere
  indipendente", and: "non possono cambiare le regole di firma e le
  regole"): never the rules that judge the AIs (one exception, the owner
  2026-12-07: tools/no-regression.py may be repaired by the AIs only to see
  more, when the weekly fingerprinting proof found it blind, under the
  conditions in docs/MAINTENANCE.md), what decides the tests,
  the signing and the release, what holds a key, the owner's rules on
  money, privacy, security verdicts and the archive (`OWN_NEVER`, nothing
  else since 2026-12-07, the owner: AUTOMAT "deve essere indipendente ... e
  usare le ai per correggersi"; its build scripts `tools/*.sh` too, never
  what they download), a workflow only by rule 10 (the owner, 2026-12-07,
  option A: when the same job failed twice the same way, the error is in
  the step itself and nothing else is at fault; only the `run` and `with`
  of existing steps, nothing that reaches out, calls GitHub or reads a key;
  never the workflows of `WORKFLOW_NEVER`; two reviewers of two other
  providers and the failed job green on that commit; the owner's
  `IKE_WORKFLOW_TOKEN` only in `automat-fix.yml`'s push step); the reviewing AI must approve that very change and the
  signing notice marks it among the reserved files. Since 2026-12-07 (the
  owner: "PROCEDI CON TUTTE LE PROPOSTE") a failing test broken by GitHub's
  machines, not by the code, may be adapted the same way as rule 6 on any of
  AUTOMAT's fix branches, `automation/autofix-main` included, only when it is
  proven: the same test fails now on main's last commit whose tests had
  passed there (read from GitHub's own runs; when it cannot be read the AI
  fixes the code), never a protection's test (rule 9). Rule 11 (the owner,
  2026-12-07: "a me resta solo la firma"): a reserved part (`OWN_NEVER`,
  `WORKFLOW_NEVER`) where AUTOMAT found the error twice the same way is
  repaired by the AIs on `automation/reserved/<id>` with every check of any
  fix, the danger checks, absolute limits (no key or token new or moved, no
  new host, download, hash, expression, trigger or action, no wider
  permission, never its own tests or `JUDGE_TESTS`) and two reviewers of
  other free providers. A workflow or an action is delivered only as data
  (`.automat/reserved/<id>/`), never as a file under `.github/` on any
  branch and never pushed with `IKE_WORKFLOW_TOKEN`, so nothing of it runs
  before the owner's yes. It never merges by itself (verdict "reserved:
  waits for the owner's signature", label `automat-reserved`), is never
  closed nor retried once ready, is listed first in the signing notice, and
  is merged only when the owner answers yes in `tools/publish.py` while
  signing: a proposal is first put in its file's place with the owner's own
  login, in one commit on exactly the reviewed commit, then merged pinned to
  that commit.
  The AIs repair everything else
  (the owner, 2026-12-03: "devono riparare tutto"; the reviewer checks):
  the sandbox and start (ike/app.py, ike_boot.py, launcher/) included, and
  YouTube's ad blocking where AUTOMAT found the error (tools/automat-rules.py). Nothing waits for a person and nothing is closed or given up:
  what is not merged stays open as "retrying" and is tried again
  (no cap of attempts a day since 2026-12-03: the free providers' quotas are
  the only limit; the free providers rotated, a fresh context
  with AUTOMAT's memory of what was already tried), with informational notes
  only; a security finding with no safe fix stays blocked and the owner is
  told. The signature is the one human step, so `release-ready.yml`'s notice
  lists everything it covers (changes of reserved files first, each AI
  change of protected code with its files, its reviewer's verdict and
  the no-regression result, and what is still being retried). Only signing
  and publishing releases belong to the owner (`python3 tools/publish.py` on
  the owner's PC).
- Automatic maintenance (the owner's decisions of 2026-11-22): AI agents work
  only on isolated branches (`automation/update/*`, `automation/builder/*`
  and the existing maintenance branches; since 2026-12-20, the owner's yes,
  `automation/trial/*` too: a round's second answer tried beside its fix,
  never merged; the next round reads its proof and, when it passed, takes its
  change as its one answer, judged again as any, `tools/automat-trial.py`), never on
  `main`; for the builders of
  Dark Reader and uBlock Origin they may only re-anchor I.K.E.'s existing
  patches, with tests; workflow files only as proposals a person reads; they
  never change their own protections or permissions. A vulnerability starts
  an analysis and a fix on an isolated branch; with no safe fix the candidate
  is blocked and the owner is told. Only free AI providers (the owner
  confirmed no billing on Gemini, Groq, Z.AI, OpenRouter, Antigravity; Kilo
  Gateway's free models since 2026-12-03; OpenCode's free models since
  2026-12-05, through OpenCode's own program with every action refused;
  Cloudflare Workers AI's free daily allocation since 2026-12-06, on the
  Workers Free plan proven at every run; Routeway's `:free` models and
  BeatAPI's `-free` models since 2026-12-19;
  Cline's free models were tried on 2026-12-06 and taken out the same day: a
  model its own list showed free asked for payment), with periodic checks,
  `:free` models on OpenRouter, on Kilo, OpenCode, Cloudflare, Routeway and
  BeatAPI only what their own lists show free at each run, no local inference.
- The private signing key never goes in the repository, in a package or on
  GitHub Actions. The repository is public: no personal data, keys or secrets.
- Open pull requests with the REST API (`gh api
  repos/NullSector-2077/IKE-Browser/pulls`); GraphQL is not available.
- Autofix (AUTOMAT's simple chain since 2026-12-02: `.github/workflows/autofix.yml`,
  `automat-fix.yml`, `tools/automat-fix.py`, `tools/autofix-plan.py`): do not run tests by
  hand, GitHub Actions decides; changes to it never touch the browser's code.
- Every version merged and signed must reach every user by itself (AdBlock
  engine included), with no commands. The update check stays once every 24
  hours.
- **Clean code** (the owner's order of 2026-12-04, strict, for every change
  from now on and for every agent): what is written must be tidy and easy to
  change. One thing in one place: before writing a function, look for the one
  that already does it, and share it instead of copying it. Nothing dead: what
  a change leaves unused is removed in that change. Functions short enough to
  follow, each with one job and a name that says it; a new one over 100 lines
  is split into named steps, and a long one is never made longer. Every module
  says at its top what it is for; a comment says why, not what. No new
  dependency, layer or option "for later". The same change stays small and
  targeted: tidying is not a reason to rewrite what works, and a larger
  restructuring is proposed to the owner first.
  `tests/test_code_order.py` refuses what breaks this (dead code, a function
  written twice, a module that does not say what it is, long functions); the
  review is docs/review/code-order.md.
  The owner, 2026-12-06: AUTOMAT's code and the browser's alike are written
  this way from the first line, by every agent and every AI fix, so that the
  step-by-step tidy of AUTOMAT's tools (and the 1.2.0 tidy of `ike/`) never
  has to be done again.
- **No duplicate tests** (the owner's order of 2026-12-07, for every change
  and every agent: "non voglio 300000000 test per la stessa cosa"): one test
  for one thing. Before adding a test, look for the one that already drives
  the same path and extend it instead of writing another; put it in the
  module's own test file, not in a new one when that file exists; cases that
  differ only in their data are one parametrized test, not copies. When a new
  test makes an older one redundant (it checks all of what the old one did),
  the old one is removed in the same change. A test is never weakened to make
  it shorter, and AUTOMAT's AIs still never remove a test (tier B): cutting
  duplicates is the agents' work in their own pull requests.
- **What describes a component is current with it** (the owner's order of
  2026-12-22, for every change, every agent and AUTOMAT: "quando uno va a
  leggere il repo tutto deve essere aggiornato"): a version or a number an
  update moves is written once, by the tool that moves it (the pin, the
  translation runtime's licence line, the generated parts of
  docs/THIRD-PARTY.md, I.K.E.'s own version in README.md and PKGBUILD), so the
  update carries it by itself. Everything else that describes the component
  names the place where it is pinned, never the number: no document, comment
  or message repeats it. A dated remark about one version (what a release
  changed, the least version that works) is history and stays as written.
- **AUTOMAT works on real maintenance only** (the owner's definitive
  decision of 2026-12-19): the AIs take care only of I.K.E.'s real
  maintenance, its updates and the fixes needed to integrate them. No free
  quota for exercises, simulations, benchmarks or problems already solved:
  the drill and the replay bench were deleted, and no such system is added
  again without the owner's word. The AIs are judged by real maintenance
  alone (fixes merged and refused, requests used, results verified).
- **When AUTOMAT cannot integrate an update** (the owner's procedure of
  2026-12-07, for every Claude session that follows AUTOMAT): let AUTOMAT
  try to repair it by itself; where it jams, refine only AUTOMAT's own code
  (never hints to its AIs, never the repair done by hand), until AUTOMAT
  integrates the update by itself. The same round every time it happens
  again. Every change an AI makes to a workflow, one of AUTOMAT's tools, a test
  or protected code is told to the owner in capitals, above the signing
  command (`tools/release-notice.py ai_banner`) and while signing (the
  owner, 2026-12-07: "voglio avvisi chiari scritti in stampatello").
- **AUTOMAT rests while its code is changed** (the owner's order of
  2026-12-22, for every Claude session that follows AUTOMAT: "ogni volta che
  facciamo modifiche non deve girare a vuoto"): before changing AUTOMAT's code
  to answer a jam of an open candidate, switch off what drives the candidate
  (`autofix.yml`, `automat-fix.yml`, `automat-clock.yml`, `automerge.yml`) and
  stop its runs; switch them on again once, when every change is merged. No
  round, proof or request to an AI is spent on code that is about to change.
- Do not stop for small things; keep going. If the owner interrupts, stop and
  wait.
