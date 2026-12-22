# Roadmap

I.K.E. is a browser for Arch Linux and CachyOS. Versions go up in order
(1.1.17, 1.1.18, …); maintenance releases prepared by GitHub Actions raise the
last number. The history of every version is in CHANGELOG.md. Decisions below
are agreed with the project owner; do not reopen them without asking.

## Working rules

- Plans are agreed with the owner first; once a plan is approved, the work
  is carried through without asking again (see CLAUDE.md).
- Small, targeted changes; do not rewrite what already works.
- Security and features have the same priority: no feature removed, ad
  blocking and fingerprinting protection never weakened, no general
  "fail-closed", the browser stays light and fast (measure before and after).
- Never break websites to improve a test score.
- Keep the project independent: no other browser's branding or identity, no
  external services beyond those documented in README.md.
- Each step goes on its own branch with a pull request whose base is `main`
  (no pull requests stacked on other pull requests). Since 2026-11-22 no AI
  agent merges into `main` by itself and no agent merges its own work:
  Claude merges the PRs the owner asked for when all checks are green (the
  owner's standing order), ChatGPT only on the owner's order; the
  automation's own PRs (daily candidate, AutoFix fix, isolated update) are
  merged by the workflow's own code from `main` only when fully verified
  (the verified merge, below; since AUTOMAT also an AI's fix of protected
  code, under the static guard and two AI reviews), ChatGPT's and people's
  pull requests wait for the owner (see CLAUDE.md); signing and publishing
  stay with the owner. The repository is
  public: never commit personal data, keys or secrets.
- The private signing key stays with the owner: never in the repository, in a
  package or on GitHub Actions.
- Test on the real browser (headless PyQt6 + Qt WebEngine) with the existing
  automatic tests (`ruff check .`, `python3 -m pytest`), add tests for new
  parts, including tests that simulate attacks, and say clearly what could not
  be tested.
- Deliver an installable package (`ike-browser-<version>-1-x86_64.pkg.tar.zst`)
  built from the PKGBUILD, update CHANGELOG.md and docs/TESTING.md, and guide
  the owner step by step to sign and publish the release.
- Documentation in English; the owner talks in Italian and prefers short,
  plain explanations.
- **Nothing about the owner in the repository, ever** (owner's order,
  2026-12-01; the full rule is in CLAUDE.md): no name, e-mail, account,
  computer or component, sites visited, habits or anything else personal, in
  files, comments, tests, commits, pull requests or issues.
- When the owner has approved a session plan and asks for unattended work,
  carry it through without stopping for approvals on analysis, coding and
  tests. Commit and push to the session's branch often, so nothing is lost if
  the session stops, and write in "Status" below where the work stopped. Even
  then: never sign or publish, and no destructive Git operations.
- Never report a check that was not actually run.
- **Clean code** (owner's rule, 2026-12-04, strict; the full rule is in
  CLAUDE.md): one thing in one place, nothing dead left behind, short
  functions with one job, every module saying what it is for;
  `tests/test_code_order.py` checks it, docs/review/code-order.md is the
  review and lists the restructurings that wait for the owner.
- **Every release reaches every user by itself** (owner's rule, 2026-11-18,
  for Arch and for every future platform: other Linux, Windows...): each
  version merged into `main` and signed by the owner is installed
  automatically at the next start of I.K.E., the AdBlock engine and the other
  bundled components included. Nobody (the owner included) has to visit
  GitHub, run a command or install a package by hand. The self-update carries
  everything it can (the AdBlock engine too, in `ike/_engine`);
  `__min_system__` is raised only when nothing else is possible, and then the
  release must say how it still reaches users without commands. The web engine
  of the system (Arch's `qt6-webengine`) updates with the system. Automatic
  installation is the default; users may turn updates off, at their own risk.
- Pages must not be able to see I.K.E.: outside the protections the user
  chose, nothing in a page is changed, and on sensitive services (sign-in,
  AI Studio, cloud consoles, payments) the protections stay light (Google's
  own requests there are left alone, and PayPal's and Stripe's parts of any
  shop too; other companies' trackers stay blocked), so anti-abuse checks
  never refuse the user.

## Owner's decisions

- 2026-12-19, **AUTOMAT works on real maintenance only** (the owner's
  definitive decision: the AIs take care only of I.K.E.'s real maintenance,
  its updates and the fixes needed to integrate them; no free quota is spent
  on exercises, simulations or problems already solved). The AUTOMAT drill
  and the replay bench are deleted, not disabled: their workflows
  (`automat-drill.yml`, `automat-bench.yml`), tools, scenarios, cases, tests,
  the drill's simulated release in the test environment, the class of
  background work of the free quotas (class 4, and the wait for a release's
  signature that only it had), the drill's verdict in the verified merge,
  its ids among the candidates and its exceptions in the ledger, the sweep
  and the scoreboard. What the real chain used from them stays, in one
  place each: the running of the tests and what a run proves
  (`tools/autofix-inner.py`), where AUTOMAT found the error, the reuse of a
  round's preparation and the record of a round in AUTOMAT's memory
  (`tools/automat-fix.py`). The AIs are judged by real maintenance alone:
  fixes merged and refused, requests used, results verified. No other
  benchmark, exercise or simulation takes their place.
- 2026-12-07, **A reserved repair waits for the signature** (the owner's
  decision of that day: nothing of AUTOMAT waits for any person except the
  owner's signature). Rule 11 of `tools/automat-rules.py`: when AUTOMAT finds
  the same error twice in a reserved part (a tool of `OWN_NEVER`, a workflow
  or action of `WORKFLOW_NEVER`), the AIs repair that one file on its own
  branch `automation/reserved/<id>`, with every check, the danger checks and
  limits no AI passes (no key or token new or moved, no new host, download,
  hash, trigger or action, no wider permission, never its tests), the
  workflow's own line in the commit and two reviewers of two other
  providers. A workflow or an action is delivered as data
  (`.automat/reserved/<id>/`), never as the file GitHub runs, so nothing of
  it runs before the owner's yes; `tools/publish.py` puts it in place with
  the owner's own login, then merges. It never merges by itself: its pull request (label
  `automat-reserved`) waits open, first in the signing notice, and
  `tools/publish.py` shows each ready one with its diff and merges it, pinned
  to that commit, only when the owner answers yes. The ledger says how many
  wait. The conditions are in docs/MAINTENANCE.md.
- 2026-12-07, **A workflow's own step may be repaired by an AI, only when it is
  really necessary** (the owner's decision of that day, option A). Rule 10 of
  `tools/automat-rules.py`: when the same job failed twice in a row the same
  way, its log shows the error in the step itself (a package or a command not
  found, an action's input) and nothing else is at fault, the simple chain
  repairs that workflow (and the local action of the step), only the `run`
  and `with` values of its existing steps, with nothing that reaches out,
  calls GitHub, reads a key or changes what later steps run
  (`tools/fix-guard.py workflow_problems`). Never the workflows of
  `WORKFLOW_NEVER` (what publishes, signs, judges, merges, holds a key or a
  token, keeps the archive or tells the owner). It merges by itself with the
  workflow's own line in the commit, two reviewers of two other providers,
  and the failed job green on that very commit; the signing notice shows it
  first. The owner's `IKE_WORKFLOW_TOKEN` is in `automat-fix.yml`'s push step
  alone, only for such a commit. The conditions are in docs/MAINTENANCE.md.
- 2026-12-07, **AUTOMAT repairs itself, its build scripts too** (the owner's
  decisions of that day). Rule 7 (`tools/automat-rules.py`) covers
  `tools/*.sh` too: an AI may repair a build script where AUTOMAT found the
  error (how it builds), never what it downloads or trusts
  (`tools/fix-guard.py shell_problems`); a script a failed command ran is at
  fault beside the traceback (`tools/autofix-plan.py own_tools_at_fault`) and
  shown first (`tools/autofix-context.py ran_tool`). `OWN_NEVER` keeps only
  what judges the AIs and lets a change into main, the signing, the release
  and the package, what holds a key, and the owner's rules on money, privacy,
  security verdicts and the archive; the translation engine's tools, the
  workflows' pins, the filter lists' tool and `ai-work.py` are repairable.
  Workflows only by rules 10 and 11.
- 2026-12-07, **A very large update waits behind the others; a refused key and
  too few providers are said plainly** (the owner's decisions of that day,
  points 2, 4 and 5). An update whose row of failures reached many failed
  rounds (`many_failures`, 20, data in `tools/ai-quota.json`) asks the free
  providers only while no other security fix or update is pending; it is
  never starved, never closed, retried every day, and the owner is told once.
  The daily maintenance ledger says which key stops AUTOMAT (a provider's or
  `IKE_WORKFLOW_TOKEN`, by the secret's name, never its value), and the
  weekly and daily notices say when fewer than three free providers work
  (the minimum is two: one writes the fix, one of another provider reviews
  it).
- 2026-12-07, **A test broken by GitHub's machines is adapted, with the
  proof** (the owner: "PROCEDI CON TUTTE LE PROPOSTE"). On any of AUTOMAT's
  fix branches, `automation/autofix-main` included, an AI may adapt a failing
  test as rule 6 allows on an update's branch, only when GitHub's own runs
  prove it is the machines: the same test fails now on main's last commit
  whose tests had passed there, the same code (`tools/automerge.py
  environment_tests`, read again at the merge). Unread, the test is not
  adaptable and the AI fixes the code. Never a protection's test (the ad
  blocking with YouTube's, the security and privacy with the sandbox and the
  fingerprinting, the signed updates, "Nothing gets worse", what judges the
  AIs and the tests of the tools no AI changes); never weakened; the
  reviewer of another provider approves that very change and the signing
  notice shows it first (`tools/automat-rules.py` rule 9). Workflows stay
  outside what an AI may change.
- 2026-12-07, **The fingerprinting proof runs once a week, and "Nothing gets
  worse" may be repaired to see more** (the owner: "CONFERMO PUNTI 1, 2, 3").
  The proof that `tools/no-regression.py` catches every kind of weakened
  `fingerprint.js` keeps one case per kind (8 of 18) and runs only in its own
  workflow (`fingerprint-proof.yml`: weekly, and when the page scripts or the
  tool change), never in the shards; it never blocks anything, a failure on
  `main` is one informational issue. When it finds the tool blind, AUTOMAT's
  simple chain repairs `tools/no-regression.py` on `automation/autofix-proof`
  (rule 8 of `tools/automat-rules.py`, the one exception to "the AIs never
  change what judges them"); the conditions are in docs/MAINTENANCE.md. A
  worse fingerprinting result on an update's branch already goes to the AI
  fix there.
- 2026-12-07, **Every update found is integrated; nothing waits** (the owner's
  orders of that day: "Quando Automat trova degli aggiornamenti devono essere
  integrati nel browser. Punto.", "niente deve fermare gli aggiornamenti dei
  componenti/librerie", "deve riprovare tutti i giorni finché non lo trova").
  Every component written in this repository has a candidate made the day its
  version is found (no weekly read, no queue behind another candidate,
  OpenCode's program included); a failure goes to AUTOMAT's AI fix, retried
  every day with no cap; no state waits for a person. Only a security
  advisory with no fixed version anywhere stays blocked, and the owner is told.
  Speed and memory are measured and reported, never a failure. The rules that
  held updates back for no reason of security, privacy or correctness were
  removed, and AIs' records caused only by AUTOMAT's own errors were cleared
  from its memory.
- 2026-12-07, **AUTOMAT no longer asks for ChatGPT's intervention** (the owner's
  decision): the notice "DEVI AIUTARCI CON CHATGPT", its repository variable
  `AUTOMAT_CHATGPT_AFTER`, `tools/automat-help.py` and `automat-help.yml` were
  removed. AUTOMAT keeps retrying; a pull request from ChatGPT is still a
  person's and is still checked by its guard.
- 2026-12-06, **Widevine is a system package** (the owner's order, to lower
  the legal exposure and the upkeep): I.K.E. neither ships nor downloads
  Widevine. Settings keeps its button, shows a notice (a proprietary
  component of Google, separate from I.K.E., under its own licence) and asks
  for explicit consent; an AUR helper (paru or yay) installs
  `chromium-widevine` in a terminal, as the user (from a repository that has
  it, else from the AUR), and updates it. Otherwise the steps by hand. I.K.E. never
  runs as administrator; an old copy of its own is deleted only when the
  user asks. No legal compliance is claimed: the doubts are in
  docs/THIRD-PARTY.md.
- 2026-12-03, **the old chain's corrections removed** (the owner: "remove the
  corrections the old chain needed, but never remove the parts proven to
  work"). The merge judges every AI commit only by AUTOMAT's simple chain
  (its rules, the danger checks, "Nothing gets worse", one AI reviewer); an
  AI commit the simple chain did not write makes the pull request a
  person's. Removed: the static guard as a whole-change gate, the stricter
  gate of the fingerprint protection, the label of a "worse" change, ChatGPT's
  adoption into the chain and tier B in its narrowest form, with their two
  switches (`tools/tier-b.py` deleted). ChatGPT's pull request is a person's
  and waits for the owner's order, as CLAUDE.md always said. Kept: the
  verified merge, the refresh and conflicts, the drills, the version rules,
  the evidence and findings, the release round, AUTOMAT's
  memory and the quotas.
- 2026-11-29, **the independent audit of AUTOMAT** (by ChatGPT, given by the owner as input, not as an
  order; the owner's earlier directives come first; the owner's manual signature stays as it is). Points
  checked against the code, and the decision on each:
  - **A, ready to sign: done** (#263). `tools/release-gate.py` is the one rule of the release notice and
    of `tools/publish.py`: tests, sandbox and Arch Linux, the last finished run of each, on exactly that
    commit, none still running.
  - **B, one round per version: done** (#258, #259, #264). A merge of a tested head takes its run
    (`tools/same-tree.py`): only a single merge, only the same git tree, only a passed gate (never a
    draft round alone), only results from the last 48 hours; anything else runs everything.
  - **C, release priority: done** (#258, #263). AUTOMAT's rounds wait while a release's round runs (Tests,
    Arch Linux and Security), at most 90 minutes, never stopped. The wait holds one runner: a concurrency
    group would hold none, but GitHub cancels an older pending run when a newer one queues. Measured: a
    release round peaks at 19 runners of GitHub's 20.
  - **D, the Qt drill** (removed on 2026-12-19 with the drills, above). The last drill ended 0 of 6: the AIs undid each other's renames, and
    two breaks are silent (no error names them). The recipe `upstream-renames` (#264) reads every rename
    the release notes declare in the ordinary modules from both releases (B1, B2, B5, B6 on the drill's
    own notes). The protected B4 and the semantic B3 stay with the AIs. Next: the drill again on 1.1.35,
    then its results read before any new change.
    For it, the drill may make 32 automatic attempts a day instead of 8 (the owner, 2026-11-30: use all
    the free quotas when no component update is around; the quotas are the limit): back to
    8 (`tools/automat-drill.json`) once the drill is passed.
    Real updates first, all of the quotas (the owner, 2026-11-30): a real update may use 32 attempts a
    day like the drill (`FIX_ATTEMPTS`, `tools/ai-providers.py`), and the drill waits until every real
    update is done and green. A "leftovers" rule (the drill using the quota of a real update that had its
    turn of the day) was merged the same evening and removed again on the owner's word: it served nothing.
    A batched final round of all of a day's updates was evaluated the same day and dropped: it would mean
    new code against simplicity.
    **Next drills, once the Qt drill is passed** (the owner, 2026-11-30: every kind of failure the future may
    bring, one family at a time, then combined; each with release notes as a real release has, the expected
    solutions only on main, and the same rule: AUTOMAT repairs, Claude never does it in its place):
    1. the AdBlock engine (Rust): a new release of Brave's crate that changes how it is called;
    2. Python on Arch: a removed standard-library function (a Python 3.15-like release): **ready**, the scenario
       `python` (2026-12-01): `platform.python_version`, `colorsys.hls_to_rgb` and, in the protected password
       manager, `secrets.choice` removed; each verified to break its test and its expected fix to pass. It found a
       real gap first: the password generator had no test (now `tests/test_password_generator.py`);
    3. Chromium: a switch I.K.E. sets that the engine silently ignores from one release on;
    4. the filter lists and uBlock Origin's scriptlets: a rule syntax or a scriptlet name that changes;
    5. the free AIs themselves: a model withdrawn or renamed, a provider gone for a day;
    6. combined: two of these on the same day (Qt and the AdBlock engine, say).
  - **The replay bench (the owner, 2026-12-01; removed on 2026-12-19, above).** The free AIs tested for real on the drills' breaks, one attempt an hour,
    AUTOMAT isolating the code itself, every error recorded in its memory so that the next attempt does not repeat it,
    until the break is solved.
  - **E, the free AIs: mostly there.** Quotas are counted per provider and per model, and learned from the
    providers' own answers (#262). Routing ranks providers by the fixes really merged (`automat-route`).
    The same per model, not only per provider, waits for enough samples (on 2026-11-30 almost every
    attempt was one Gemini model: a ranking on two or three cases would be chance).
  - **F, recipes first: started** (#264). Next candidates only from real failures: signatures that lost an
    argument; Python's removed APIs; a remembered fix re-applied with its line numbers moved.
  - **G, simpler code: only with a measurable gain.** No refactoring for its own sake.
  - **H, AUTOMAT repairing itself: a light form only.** A known-good copy of the tools, read from main,
    already decides each run, and AIs never change tier B. To study: a check that the tools of the
    automation still pass their own tests before a round, and a "last good" tag to go back to.
  - **I, memory and ledger: started.** The ledger closes, with the reason, an update of a component
    that left I.K.E. and an older version superseded by today's (not left open for 14 days). Next: the
    AI work entries of failures main no longer has.
  - **J, foresight: already in the daily and weekly checks** (components, Arch [testing], advisories).
    Gaps are added when a real case shows one.
  - **K, recovery when I.K.E. does not start: a study only.** It touches the start and the update channel,
    so it waits for the owner's authorization.
  - **L, proofs that the protections refuse: done.** `tools/mutation-check.py`, every Monday in
    `health.yml`: ten weakenings of the verified merge, the static guard, the patch checker, the signature's
    rule, the single round and the release priority, each in a throw-away copy; all ten are caught (three
    were not before: the size limits are now held by a test as the owner's policy). A weakening that passes,
    or a proof that does not run, fails the job.

- 2026-11-28, **no worker guard; Kontrol and Maximum told apart again**
  (the owner, after two feasibility studies, docs/review/worker-guard-study.md):
  no privileged DevTools channel or equivalent component, official Qt
  WebEngine only, security before anti-fingerprinting. Workers per level:
  Compatibility and Balanced unchanged; **Kontrol** protects every worker that
  can be protected and lets the site's own unprotectable ones run (service
  workers, shared workers, a file worker whose protected copy the site's policy
  refuses), says clearly that they may show real values, and the user can block
  them on a site and undo it; **Maximum** protects every worker that can be
  protected and refuses the others, as 1.1.31 did, with 1.1.32's code: no
  exception lets them in at Maximum (a "workers allowed" choice made at Kontrol
  stays stored and counts only at Kontrol), the level is never lowered by
  itself; "Repair this site" at Maximum explains the cause and may offer
  "Switch this site to Kontrol" as the user's own choice. This replaces the
  decision of 2026-11-28 that let the sites' own workers run at Maximum.
  Built in 1.1.33.
- 2026-11-28, **"Ripara sito" becomes a diagnosis centre, and the octagon
  has four colours** (the owner's brief "Evoluzione strutturale della
  compatibilità, delle protezioni e di «Ripara sito»" and its two additions):
  "Proteggere il più possibile, interferire il meno possibile e intervenire
  esclusivamente sulle protezioni che compromettono realmente il
  funzionamento di un sito." A finding needs a protection that really acted
  (I.K.E.'s request check), a coherent error, a real impairment and a narrow
  repair; nothing is turned off by itself, the page cannot raise or settle
  anything by itself, nothing leaves the computer. The shield's octagon:
  green (#00E676, once, nothing found on a page that loaded well; never a
  safety guarantee), yellow (#FACC15, a feature may not work), orange
  (#FF9100, something essential may not work: "Repair this site"), red
  (#FF254F, only I.K.E.'s safety warnings, never "Repair this site").
  Precedence red, orange, yellow, green. The bar for Maximum's workers is
  absorbed into the shield.
- 2026-11-28, **Maximum runs the sites' own workers too, except where it is
  not safe** (replaced for Maximum by the decision "no worker guard" above;
  the owner's explicit authorisation to change Maximum, in the Cloudflare
  session: "no lo sblocchi anche a maximum, i siti devono
  funzionare, almeno quelli fidati", then "ok fai come hai detto te" and
  "ok fai così"). As Kontrol: a site's own service, shared and file workers
  run; they stay out on a page of I.K.E.'s safety warnings (no list of
  sites of its own) and where the user blocked them. The shield does not
  light up for them (alarm fatigue): one quiet line in its panel with
  "Block them on this site", at Kontrol too.
- 2026-11-28, **compatibility first, and the user told what is turned off**
  (the owner, after the web compatibility campaign,
  docs/review/web-compat-2026-11.md: "deve essere utilizzabile il
  browser... rendiamo consapevole l'utente che verranno disattivati i worker
  o alcune protezioni per far funzionare il sito"). Kontrol lets the sites'
  own workers run (service workers, shared workers, workers from their own
  files: WhatsApp and Telegram need them); every worker a page's script can
  make from its own text keeps the protection. Maximum keeps refusing them,
  says so (a bar above the page and the shield) and lets the user allow them
  for one site; "Repair this site" turns off only the workers there, not the
  whole fingerprinting protection. Nothing is turned off by itself. This
  replaces, for Kontrol, the worker rule of 2026-11-24. (For Maximum, the
  decision "no worker guard" above applies: no exception lets them in.)
- 2026-11-24, **a stricter gate for an AI's change of the fingerprint
  protection, permanent** (the owner's decision; the owner never has to
  intervene). An independent review showed weakened copies of
  `ike/resources/fingerprint.js` that pass both the static guard and "Nothing
  gets worse". So an AI's change of that file merges by itself only with
  three independent AI reviewers and with only "stricter" fingerprinting rows
  in "Nothing gets worse"; short of that it is retried by the automatic fix
  with the reason, like any refused AI fix. The gate stays for good, also
  after "Nothing gets worse" and the static guard are hardened. Nothing else
  changes (`tools/tier-b.py` `STRICT_GATE_FILES`, `tools/automerge.py`
  `strict_gate`; docs/MAINTENANCE.md, "AUTOMAT, part 2"). Removed on
  2026-12-03 with the old chain (below).
- 2026-11-24, **AUTOMAT, block 1: real updates first, and the branches
  cleaned** (the owner: "use the free AIs every day, always when needed,
  above all for real updates; what is left goes to self-evolution, drills
  etc.", and: real updates may use all of the free quota at any time; what
  they leave each day goes to self-improvement). AI work has four classes
  (security fixes, updates of what ships, the CI's, background such as the
  drill). The first two may always use all of every free quota; the other
  two run only while none of the first is pending (or while that cannot be
  read), and only in each provider's leftover window (the last hours before
  its reset; with a reset not verified, also never during the day's
  maintenance window), each provider counted on its own day; one
  candidate's share of a provider holds only while another real update is
  pending at the same time;
  OpenRouter's free models are one budget of the account
  (`tools/ai-quota.py`, docs/MAINTENANCE.md "Real updates first"). The class
  of background work was removed on 2026-12-19 (above). The verified merge deletes the candidate branch it merged, and a weekly sweep
  deletes branches merged into `main` at their tip, never a protected one or
  one with commits not in `main`, always by compare-and-swap
  (`tools/branch-sweep.py`, `branch-sweep.yml`). Still to do by a person:
  check each provider's reset time (all marked unverified).
- 2026-11-23, **the menus and the Settings regrouped again, for 1.1.24**
  (work package B2; the owner: "puoi riorganizzarli tu, ma devono essere
  fatti con criterio e logica, e con le scritte centrate bene, annota anche
  il fatto di risolvere sta parte di altro"). The ☰ menu goes new tabs and
  windows → this page → print and save → history, bookmarks, downloads →
  protection, extensions, More → Settings, Help → Quit; "More" ("Altro")
  holds the menu bar's File, Edit, View and Tools with their icons, and its
  texts no longer touch the submenu arrows (in Breeze they did: fixed for
  every menu, tests/test_menus_124.py and the text-fit test). Settings: the
  pages in the order of everyday use, Appearance in groups, the options of
  each page on one line, a search field. Five toolbar buttons a user can
  add, off by default. Nothing removed, every shortcut kept. Any further
  reorganisation goes back to asking the owner.
- 2026-11-23, **the AUTOMAT drill** (the owner's request: "un test fake
  fatto bene, molto complicato, uno scenario reale di un aggiornamento
  massivo di Qt e di tutte le altre componenti installabili, per vedere se
  le IA riescono a risolvere il problema"). One command,
  `gh workflow run automat-drill.yml --ref main`, starts a simulated major
  release of Qt, PyQt and jeepney on `automation/update/drill-qt` (six
  breaks in I.K.E.'s code, one in a protected module), and AUTOMAT's real
  chain fixes it; it is never merged, never in the signing notice or the
  ledger, and mails the owner once, at its end, with the report. Removed
  on 2026-12-19 (above).
- 2026-11-23, **AUTOMAT, part 2** (what the first part left unbuilt; the
  owner wants nothing left behind). Built, all inert towards `main` until a
  check passes: (the notice "DEVI AIUTARCI CON CHATGPT", with a ready
  message for ChatGPT, was removed on 2026-12-07, above); the budget of each provider's free quota, its
  limits as data (`tools/ai-quota.json`, unverified ones marked) corrected by
  the live headers, a reserve kept for the reviewers (`tools/ai-quota.py`);
  deterministic recipes before any AI (`tools/automat-recipes.py`); the
  upstream change in the context (`tools/upstream-diff.py`); the inner loop
  (strict patch format, cheap checks, the errors back to the same AI, the
  failing tests first: `tools/autofix-inner.py`, the job `try`); routing by
  kind of task and loop detection (`tools/automat-route.py`). The static
  guard also refuses a new statement that binds an old name again. Two
  switches, **off until the owner turns them on** in GitHub's settings:
  `AUTOMAT_CHATGPT_AUTOMERGE` (a verified ChatGPT fix is adopted and merges
  under the gate of an AI's fix) and `AUTOMAT_TIER_B` (tier B in its
  narrowest form: a workflow's pinned versions; statements added to
  `ike/app.py`, `ike/updater.py`, `ike_boot.py` outside their frozen
  functions; three reviewers). Still to do by a person: check each
  provider's limits against its documentation and mark them verified
  (docs/MAINTENANCE.md, "AUTOMAT, part 2"). The two switches were removed on
  2026-12-03 with the old chain (below).
- 2026-11-22, **AUTOMAT**, the full automation (the owner's name for the
  whole automatic maintenance; in the owner's words: "intervento umano
  limitato solo alla firma... 100% lavoro in team di ia", and "niente
  annullamenti automatici... niente deve rimanere indietro"). The owner's
  only step is the signature. An AI fix of tier-A protected code (the
  ad-blocking adapter, the safety modules, I.K.E.'s page scripts) merges by
  itself when it is fully verified, "Nothing gets worse" (no-regression)
  passed, the static guard accepts it (`tools/fix-guard.py`: only statements
  added) and two independent AI reviewers of other providers approved that
  commit (`tools/ai-review.py`). Tier B (workflows, tests, tools, sandbox and
  start, signing and updates, the package, YouTube's ad blocking) is never an
  AI's. Nothing waits for a person, nothing is closed: the attempts are
  capped per day and go on the next day ("retrying" in the ledger, with
  AUTOMAT's memory of what was tried, `tools/automat-memory.py`); a refresh
  conflict or a second version raise is resolved by a rebuild or by main
  merged in; only a security finding with no safe fix stays blocked and the
  owner is told. Every external component is declared in `components.json`
  and updated by the same chain (a guard fails when one is not). The signing
  notice lists everything the signature covers. For AUTOMAT to run with no
  one, the owner sets the repository secret `IKE_WORKFLOW_TOKEN` once
  (docs/MAINTENANCE.md, "AUTOMAT: the full automation").
- 2026-11-22, everything automatic and verified converges into `main`, then
  one notice to sign: several verified merges go into the same unpublished
  version (a second raise on top waits for a person); a verified candidate
  behind `main` is refreshed by itself (`main` merged into its branch,
  CHANGELOG.md and the version files resolved deterministically, any other
  conflict for a person, its tests again, no AI) and the others are judged
  again after every merge (docs/MAINTENANCE.md, "The verified merge").
- 2026-11-22, the verified merge (later the same day as "nothing merges by
  itself", which stays for everything else): the AIs fix and carry the work
  on through the tests; the system prepares the updated version and the
  owner only signs it when it is ready and has passed the tests. The
  workflow merges the automation's own PR by itself when everything is green
  and verified (like the old "Merge green fixes", but only for complete
  candidates), then the signing notice: the daily candidate, an AutoFix fix
  or an isolated update, merged by `tools/automerge.py` read from `main`,
  never by an agent, only when every check of its last commit passed (tests,
  sandbox, Security, Arch Linux, which now runs on the candidate), every
  category of tools/test-categories.py passed (one rule for every change since 2026-12-07; nothing "not verified", no required
  test skipped), no test file changed or removed, no protected file or
  workflow touched, licences up to date and no open security finding.
  Anything less stays a PR, one comment naming the owner, "retrying" in the
  ledger (2026-12-07: retried every day, never blocked). ChatGPT's and people's PRs keep waiting for the
  owner's order. The owner's standing order to Claude: Claude merges the PRs
  the owner asked for when all checks are green.
- 2026-11-21, for 1.1.21 (obsolete since Dark Reader's engine left I.K.E.;
  only its lists remain, `tools/build-darkreader-lists.py`): I.K.E.'s changes
  to Dark Reader stayed only when their speed gain was measured (larger than
  the spread in two runs); the numbers are in
  docs/review/tests-and-performance.md, "1.1.21".
- 2026-11-21, for 1.1.20: menus and Settings regrouped with icons and short
  explanations, an "I.K.E. extensions" section with a switch for each;
  Ctrl+Shift+A opens the extensions; Chrome's default font families for
  every page; at the global level Maximum the engine itself runs in en-US.
- **Arch Linux / CachyOS only** (2026-11-17). Other Linux distributions and
  Windows were suspended, and on 2026-11-20 their pull requests (#10, #11,
  #13, #14, #16) were closed; the branches stay as the archive and are never
  deleted: `windows/port`, `windows/engine`, `linux/flatpak`,
  `linux/packages`, `linux/distro-checks`, `automation/audit`,
  `docs/multiplatform-plan`. Their Arch container check now runs weekly on
  `main` (`.github/workflows/arch.yml`).
- One change at a time, each tried by the owner before release. Menus, settings
  and navigation are not reorganised, and YouTube ad blocking is not changed,
  without asking.
- I.K.E. runs on any graphics card (processors without AVX2 are no longer a requirement: the owner,
  2026-12-07, "per i PC vecchi ci guarderemo"; their check was removed); by default the web engine chooses the GPU path, no forced flags. Forced flags only when the
  user turns on "Use the graphics card for everything possible" (2026-12-05, the owner; off by
  default, it turns itself off after a start that did not end well; it takes in 1.1.16's video
  decoding choice).
- The update check runs once every 24 hours; every signed release reaches
  every user by itself (rule above).
- At Kontrol and Maximum Chrome's version is the reduced one (140.0.0.0) in
  JavaScript and in the client hints alike (2026-11-20).
- Filter lists without a licence are not shipped (one was removed in 1.1.18,
  CHANGELOG).
- Android would be a separate project (Qt WebEngine does not exist there).
- **Menus, Settings and I.K.E. extensions** (2026-11-21, asked and approved
  by the owner): the ☰ menu and the menu bar
  grouped by what an ordinary user looks for, eleven Settings pages with an
  explanation under each option, and the built-in features listed as "I.K.E.
  extensions" with an on/off switch each (`ike/ikeextensions.py`). No option
  removed, every setting keeps its name, default and meaning; the two new
  extensions (automatic scrolling, open the selected text with the middle
  button) are off until the user turns them on.
- **Fast or quality translation models** (2026-12-03, the owner's choice and order): one option in
  the Translate panel and in Settings, Language, Translation ("Translation models: Fast / Quality"; the
  owner wanted it in the panel too), "Fast" by default. The quality
  tier is built to grow: a quality model added for any pair (one line in `tools/translate-models.py`) is
  used with no other change. A candidate enters only when it translates better than the fast model on
  FLORES-200 (COMET); 1.1.42 holds 17 (10 "base", 7 "tc-big"), Catalan both ways and Greek to English stay
  fast only. Hugging Face's copies of tc-big Greek, Italian and Arabic to English write nonsense.
- **Signing leaves nothing on the owner's computer** (2026-12-03, the owner's order): `tools/publish.py`
  removes what it made once it ends (`tidy()`), the build's Rust crates included.

## Status

- **1.2.4** is the last published release (2026-12-21): with a Cyber theme,
  Cyber QML gives menus, lists, buttons and text fields the tabs' look; carbon
  fibre in the bookmarks bar too; adblock-rust 0.13.11 and newer uBlock Origin
  scriptlets. 1.2.3 (2026-12-21) brought Cyber QML, the experimental interface
  whose tabs are drawn by Qt Quick (off by default, docs/cyber-qml/), the
  I.K.E. Cyber Icons and the theme Cyber graphite; 1.2.2 (2026-12-19) the
  download protection that checks the received bytes before a file is made
  available (docs/review/download-protection.md); 1.2.1 (2026-12-07) the
  Cyber Effects exactly centred, a finer grid on the new tab page and every
  external part followed by the automatic maintenance; 1.2.0 (2026-12-07)
  revoked certificates recognised with Mozilla's CRLite lists, the
  synchronization through an encrypted file, and I.K.E.'s own code tidied
  with no long function left. 1.1.49 handed Widevine
  to the system's package manager, 1.1.48 put
  every graphic effect on the card wherever there is one, 1.1.47 videos
  decoded by the card, NVIDIA's cards included. 1.1.46 put the
  bars' lights on the card in every kind of OpenGL window, 1.1.44 redrew the Cyber
  Effects and gave I.K.E.'s photo and the address bar's lights to the card,
  1.1.43 brought the
  experimental Cyber Effects, off until the user turns them on, 1.1.41 the
  I.K.E. Translation Engine (51 languages), 1.1.42 its "Fast" and "Quality"
  models.
- **In progress** (branches kept, not merged yet): the native compatibility
  layer (`experimental/native-compat-layer`: one identity for every site,
  canvas exports and the card's name at Kontrol and Maximum, with its study
  in `study/web-compat-deep/` on that branch; waiting for the owner's tests),
  Qt WebEngine 146 on its own branch (`experiment/qtwebengine-146`), the font
  names experiment of Kontrol and Maximum (`claude/font-names-*`, results in
  docs/review/fontmask-names/).
- **Open pull requests waiting for the owner**: none (checked on
  2026-12-22). #283 (new animated logos) and #316 (AUTOMAT: house rules for
  the AIs) were closed without a merge on 2026-12-04 and 2026-12-19.
- **Dark Engine**: no open point. When a new case comes, the diagnosis tools
  are `tests/dark_engine/live-diag.py` (its docstring says how) and, for a
  private profile, `owner-check.sh` (`docs/DARK-ENGINE.md`).
- **AUTOMAT**: the audit of 2026-11-29 and every later decision are in
  "Owner's decisions" above; how it works today is docs/MAINTENANCE.md.
  Waiting for the owner: the recovery when I.K.E. does not start (point K).
- AUTOMAT block 1 (2026-11-24, branch `automation/block1-priority`, merged):
  real updates may use all of the free quota, the CI's updates only the
  day's leftovers and never while a real update is pending, OpenRouter's free models as one budget, the merged candidate
  branches deleted and a weekly branch sweep (two independent reviews'
  findings fixed); the providers' reset times are not verified.
- **Kept for the owner's decision**: `release/rollback-command` (point 5 of
  the signing's security plan, not adopted) and `claude/jolly-clarke-xw3fzd`
  (the archive of the Native Privacy Layer study's working material). Two
  more branches hold studies that are not in `main`:
  `claude/trusting-cerf-urbrvn` (the font masks' memory at Kontrol and
  Maximum measured for 1.1.38, `docs/review/fontmask-1.1.38/` there; pull
  request #304, closed without a merge) and `ccr-3b139635-uomvx1` (the
  feasibility and coverage studies written before the I.K.E. Translation
  Engine of 1.1.41).
  `experiment/file-workers` (workers started from a file) is in the branch
  sweep's protected list (`tools/branch-sweep.py`) but is no longer on
  GitHub (checked on 2026-12-04); its approach is in docs/SECURITY.md.
  `experiment/ike-dark-engine` is no longer on GitHub either.
  `feature/engine-identity-check` and `feature/1.1.29-dark-engine` were
  removed on 2026-12-01 (the owner's decision); their studies are in
  `docs/review/engine-probe-archive/` and in `main`'s history.

## Open work

- **The signing's security plan** (the owner, 2026-11-30, after 1.1.37; in this order). A diff is not
  something to judge at signing time, so the notice decides in plain Italian, from programs, never
  from an AI. The rule for signing: a red, or a yellow the owner does not remember asking for,
  means do not sign.
  1. **A traffic light in the signing notice and its e-mail: done** (`tools/sign-light.py`, from the code's changes only, no second heavy measure: the owner, 2026-12-01; docs/MAINTENANCE.md, "The traffic light"). 🟢 ordinary changes, one line each. 🟡
     tier-B or reserved files, with who asked and when. 🔴 found by a program: a new host I.K.E. itself
     contacts, a new download from outside, a protection removed or weakened, key, password or signing
     code touched. The subject says it: a red is in capitals with a red dot first ("🔴 NON FIRMARE LA
     1.1.38: ..."), a quiet one starts with a green dot; the issue holds GitHub's red Caution box.
     Today `tools/fix-guard.py` and `tools/no-regression.py` find these only to block a merge, and
     `tools/release-notice.py` does not carry them; the comparison must be with the last published
     release. The same red style for the existing alarm "a security finding with no safe fix".
  2. **The owner first: done** (`tools/make-release.py` ROLLOUT_DELAY_HOURS: the window of 24 hours opens a
     day after the signature, while the owner takes the release at once with "Check for updates").
  3. **The AIs never obey outside text, everywhere: done** (the failure, its logs and a refusal reach
     `autofix-reserve.py` between marks made from the text's own hash, `tests/test_ai_outside_text.py`; so in
     `ai-review.py`, `upstream-diff.py`, the memory and the rules too).
  4. **uBlock Origin and Dark Reader from published releases only: done in the daily check** (`tools/check-components.py` clones their highest tag like 1.2.3, `tests/test_components_from_tags.py`; and in the browser too, the owner's "anche per ike" of 2026-12-01: `ike/darklists.py` reads the lists of Dark Reader's last release at its tag, never an older one, `tests/test_darklists.py`), checked against their tags, not
     from the head of their branch (`tools/check-components.py`).
  5. **One-command rollback: not done, the owner's decision of 2026-12-02.** It was built (a new, higher version
     with the code of the last good release, on its own branch: the closed PR #360, its branch
     `release/rollback-command` kept) and the owner chose not to have it. A bad version is stopped with a halt
     (`make-release.py --halt`, docs/UPDATES.md) and fixed with the next release.
  6. **The built package's behaviour before signing: not done, the owner's decision of 2026-12-02.** The traffic
     light (point 1) already reads the code's changes for a new host, a new download, a protection removed or
     signing code touched.
- **The Translation Engine's updates** (the owner's request of 2026-12-03: "AUTOMAT deve occuparsi autonomamente
  degli aggiornamenti", deterministic first, free AIs only when needed, the owner only signs): done
  in 1.1.41 with the 51 languages (the owner's decision of 2026-12-03). `tools/translate-update.py` gives AUTOMAT
  two candidates of its own, no AI: `translate-runtime` (daily: CTranslate2's tags, the oneDNN version
  CTranslate2's own build script names at that tag, SentencePiece's wheels and hashes on PyPI, Arch's Python
  ABI said when new; since 2026-12-07 also the libraries CTranslate2 is built with, each within the major
  version CTranslate2 names) and `translate-models` (daily too since 2026-12-07: Hugging Face's metadata; only a change of a
  model's weights, tokenizer or configuration is an update, a card or README alone is not; a changed licence is
  refused and said). The candidate is built in `daily-maintenance.yml` and only what changed: a new runtime is
  tried by the real worker in its sandbox and on published models of every kind (shared and separate
  vocabularies, a target token) on the SSE4.1, AVX and AVX2 code paths, against the published runtime's quality,
  speed and memory, and no model is converted again; a changed model is converted alone and compared with its
  published self (chrF on I.K.E.'s samples, speed, memory). Its files are the run's artifacts (90 days);
  `tools/publish.py` gathers them from every run that built them, checks each against the catalog and refuses a
  catalog naming a file missing from an older release. `daily-check.yml` checks every day that each file the
  catalog names is on its release. Old release assets are never deleted. Open: when the artifacts of a merged
  but unsigned candidate expire (90 days), the owner's `publish.py` stops and the candidate must be built again.
- **The evolution programme after 1.1.36** (the owner's brief of 2026-11-30:
  compare I.K.E. with the other browsers and close the real gaps):
  docs/review/evolution-1.1.37/ (`REPORT.md` the record, `PROGRESS.md` where
  the work stands). Proposed in its first round (PRs #293–#295): the HTTP cache kept apart for
  each site, tab suspension that loses nothing (the Memory Engine), Arch
  packages and other installers asked like programs. Its roadmap (section 9)
  lists what is open; the cookie-banner handler (`consent.js`) is the owner's.
- **Security** (docs/SECURITY.md): the engine's Local Network Access (it
  covers DNS rebinding) is on for every site, with no per-site exceptions:
  the engine has no per-site permission, and its only way to let a device
  through (`--ip-address-space-overrides`, now an unsafe switch) opens it to
  every site (tried: an exception for one site let another through). Left
  open: WebSockets by a public name that points home (the engine only warns
  in Chromium 140), and behind a proxy the engine sees only the proxy's
  address. The owner's decision (2026-11-21): no setting to turn the
  protection off; a per-site permission comes when Qt WebEngine passes the
  engine's permission request to the browser. Certificate Transparency, HSTS
  preload and Arch's V8 hardening to be verified on a real system.
- **Smooth page loading**: measured with `tests/measure_smooth.py`
  (docs/review/tests-and-performance.md, "1.1.19", when the page dark mode
  was still Dark Reader's engine): pictures, big photos, lazy pictures,
  growing feeds and slow pages showed no cost of I.K.E. beyond the page dark
  mode, whose lighter choice is Chromium's own. Not measured again with the
  I.K.E. Dark Engine. Scrolling with a real graphics card is still to be
  measured on real hardware.
- **Workers started from a file**: the partial way around it (see Known
  limits) was on `experiment/file-workers`, no longer on GitHub; it would be
  rebuilt only if the owner wants it, probably as an option.
- **Fingerprinting** (docs/SECURITY.md): left from the work of 2026-11-24:
  CreepJS's list of real cards' limits ("suspicious capabilities" as
  "trash", no lie) and behavioural probes of the real WebGL limits. The limits of the noise on read-backs (a
  canvas's `captureStream()`; the audio factor is one number per input) are
  listed there too.
- **Native Privacy Layer study** (docs/review/npl-study.md, 2026-11-28,
  study only, waiting for the owner): the engine itself can report 8 cores
  in every context (`ReduceHardwareConcurrency`, no site changed in the
  compatibility run) and one language everywhere (with two traps); per-site
  noise, canvas, WebGL, audio and fonts stay with fingerprint.js; a hub that
  shares a protected copy of a site's shared worker could let Telegram Web
  work at Maximum, but its prototype is not safe yet (second study step);
  service workers stay refused at Maximum. Five questions for the owner are
  in its section 9.
- **I.K.E. Native Protection Layer, first steps** (1.1.34, experimental;
  docs/review/npl-review.md): the font filter of Kontrol and Maximum takes
  the families from the system's folders only; permission blocks reach the
  sites allowed before; the device memory hint says 8 as JavaScript.
  Measured and waiting: one common name for the fallback fonts (588 → 96
  masks per document, but Qt's interface loses scripts: needs another
  approach), Qt's client-hints switch at Kontrol and Maximum (the owner's
  choice on sites at Off and the untouched services),
  `ReduceHardwareConcurrency` (npl-study.md).
- **Still open from the fingerprinting audit**: Balanced's open values
  (L-4, owner's choice), workers loaded from an address (H-C, Qt limit).
  Review 4's N11 (the embedded video click checking the frame's content,
  shadow roots) touches the YouTube helpers: with the owner.
- **Open-Meteo's credit on the new tab page** (found in the review of
  2026-12-22): Open-Meteo's licence (CC BY 4.0) asks for its name, with a
  link, next to where its data are shown. Today the credit is in Settings →
  New tab page and in README.md, not beside the weather on the page
  (docs/THIRD-PARTY.md). A credit there changes the page: with the owner.
- **AUR**: publish I.K.E. there when the owner says it is time.

## Starting a new session

The owner opens a new conversation with this repository attached and asks
for the task in Italian. Claude reads CLAUDE.md, README.md, this file and
CHANGELOG.md first, and docs/TESTING.md, docs/UPDATES.md and
docs/MAINTENANCE.md when the task touches them.

## Known limits to keep in mind

- With DejaVu Sans as the system font, Settings → Appearance scrolls sideways
  by a few pixels in German and Spanish (fine with Noto Sans, Plasma's font).
- "Cookies and site data" deletes cookies at once; local storage, databases
  and service workers go when I.K.E. starts next (Qt WebEngine cannot delete
  them while it runs). The dialog says so.
- A page opened from a file can still load pictures, media, style sheets and
  scripts from anywhere on the disk (saved pages need it), so it can tell
  whether such a file exists; it can no longer read other files.
- Open issues of the 1.0.3 audit: see `docs/review/security-audit.md`.
- Media controls: next / previous are offered only where the site declares them
  (Media Session API); "Raise" (bring the tab to the front) may only make the
  task manager entry blink on Wayland, where a window cannot take the focus
  without a token from the desktop.
- User scripts: `GM_registerMenuCommand` is accepted but shows no menu;
  `GM_xmlhttpRequest` to other sites works from the page but not from frames.
  A name that resolves to a public address when checked and to a local one
  when the request is made (DNS rebinding) is not caught. Scripts in the same
  world trust each other: a malicious installed script could watch another
  one's messages (scripts are installed by the user).
- The graphics card presented to sites at Balanced is a common Intel or NVIDIA
  model; a script comparing rendering with the model could notice the
  mismatch. At Kontrol and Maximum no model is named (one shared set of
  extensions and a floor of limits for everyone).
- The I.K.E. Dark Engine costs more than Chromium's own dark mode (it
  rewrites the page's style sheets): measured in docs/DARK-ENGINE.md
  (Speedometer 3.1, about 15 % slower than a page without dark mode);
  Chromium's is the lighter choice.
- A worker a site starts from a file of its own (`new Worker("/w.js")`) sees
  the real values (graphics card, cores): Qt WebEngine gives no way to add a
  script to it. A partial way around it was built on the branch
  `experiment/file-workers` (no longer on GitHub), never merged. At Kontrol
  and Maximum such a worker gets the protection (its script runs after it from a
  blob address). What cannot be protected (a site's own service and shared
  workers, and a worker whose protected copy the page's policy refuses) runs
  at Kontrol, with a notice in the shield and a block for the site the user
  can undo, and is refused at Maximum. What still differs from the engine is
  in docs/SECURITY.md (its script's request, timelines, one blob line under a
  stack, a `text/plain` file refused).
- The ad-blocking engine is adblock-rust (open-source library, MPL-2.0)
  with uBlock Origin / EasyList filter lists and uBlock Origin scriptlets; the
  integration around them is I.K.E.'s own.
