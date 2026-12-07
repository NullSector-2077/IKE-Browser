# The runners' caches, downloads and preparation (audit of 2026-12-07)

What every GitHub Actions job of I.K.E. downloads, keeps and builds before its own work starts, what was
wrong, what changed, and what was measured before and after on real rounds (pull request #539). The rounds
themselves (shards, balancing, what runs where) are the audit of 2026-12-01
([ci-audit-2026-12-01.md](ci-audit-2026-12-01.md)); nothing of that changed here.

## 1. The fault that started it

Pull request #527 took the runner from Ubuntu 24.04 to 26.04. apt's cache was named by the week
(`ike-apt-Linux-2026-50`), and that week's cache already existed, filled on 24.04. So every job:

- found the cache "exactly" and restored 85 MB of the old system's files, none of them usable;
- downloaded all 102 MB from Ubuntu's mirror again;
- kept nothing at its end ("Cache hit occurred on the primary key, not saving"), the name being taken.

It would have gone on until the next Monday, and again at any later change inside a week. The mirror is
the weak point the cache was made for: in the round measured before the change (Tests, 2026-12-07 16:26
UTC) eight machines took the 102 MB in 1 to 17 s, and two took 20 min 15 s and 22 min 26 s (about 80 kB/s).
The round ended after 35 minutes instead of 15.

The same fault, a cache whose name does not follow what makes its content, was in two more places:

- **the AdBlock engine's build on Ubuntu** (`adblock-<Cargo.lock, src>`): no compiler, system, Python or
  `Cargo.toml` in the name. A new Rust would have found the old build "exactly", compiled everything at every
  run and never kept it;
- **cargo-deny's program** (`cargo-deny-0.22.3-Linux`): no system in the name. It runs on 26.04 (checked in
  the logs: found, not built again), so nothing is wrong today. Left as it is, see section 5.

And one more waste, in every job, with or without a cache: **the engine was compiled again at every run**
(20 to 38 s on each of about twenty machines of a release round). A checkout writes every source file anew;
cargo takes a source for changed when its file is newer than the build it has, so the cache gave the
libraries the engine uses and never the engine itself.

## 2. What changed

| Where | Before | Now |
| --- | --- | --- |
| apt's cache (`.github/actions/ike-test-env`) | named by the week | named by what apt would download now: each file's name (package, version, architecture), size and SHA-256, read from the signed lists just updated, after the system and the architecture (`ike-apt-ubuntu-26.04-amd64-<hash>`). The newest cache of the same system is the start, so a changed package costs its own download only |
| | old files stayed in it for the week | only the files of today's list stay |
| | saved at the end of the job, 15 minutes later | saved as soon as the files are downloaded, before the installation: the jobs of a round that start first (the package, the checks) prepare them for the shards, which start half a minute later. No job more, nobody waits: a shard that comes too early downloads what it misses by itself |
| | a slow mirror was waited for, 20 minutes | the download is asked again after 45 s, three times (apt goes on from the files it has), then left to end unhurried: never a failure |
| | each machine could get another version of a package Ubuntu hands out in phases | every machine the newest (`Always-Include-Phased-Updates`): the same packages, the same cache |
| the engine's cache on Ubuntu | `adblock-<Cargo.lock, src>` | `adblock-<system, architecture, rustc, Python>-<Cargo.lock, Cargo.toml, src>`, saved as soon as it is built |
| the engine's cache on Arch (`arch.yml`) | by Arch's Rust, `Cargo.lock`, `src` | `Cargo.toml` too |
| the engine's build, Ubuntu and Arch | compiled again at every run | the sources' age is set aside before the build (the cache found is the build of these very files: its name holds their content), so cargo finds the engine built: 0 to 1 s |
| Python's packages (pip) | 250 MB from PyPI in every job: 7 to 15 s, but 226 s on one machine of the last round measured here (a download of 117 MB interrupted and taken up again) | pip's own cache kept by `setup-python` (`cache: pip`), named by the system, the architecture, Python's version and the content of `tools/test-requirements.txt`; pip still asks PyPI which files each pinned version has, and downloads nothing it already holds |
| Rust, the cache and the build | written twice (`ike-test-env`, `daily-check.yml`) | one action, `.github/actions/adblock-engine`, used by both |
| times | only the whole step's | each part writes its own line into the run's summary and the log: packages downloaded (size, seconds, cache found or not), installed, Python packages, the engine's build |

Nothing of the checks is weaker. apt still verifies every file, cached or downloaded, against the signed
lists of that very run; cargo still verifies every crate against `Cargo.lock`; a cache is found only under
the exact name of what it holds. No version is frozen: the lists are updated at every run and the newest
packages are always taken. The tests, the shards and their balancing are untouched.

## 3. Measured

Three real rounds of Tests on pull requests, read from the jobs' logs: the one before the change, the first
after it (cold: no cache under the new names yet, the worst case there will be) and the second (the caches
found, every round from now on until a package or the compiler changes).

| | Before (#538, 16:26 UTC) | After, cold (#539, 17:53) | After, caches found (#539, 18:17) |
| --- | --- | --- | --- |
| Round, first job's start to last job's end | 35 min 21 s | 15 min 24 s | 14 min 8 s |
| Machine time of the round | 158 min | 120 min | 108 min |
| Shards, shortest to longest | 12 min 16 s to 34 min 25 s | 12 min 10 s to 14 min 29 s | 11 min 2 s to 13 min 6 s |
| Downloaded from Ubuntu's mirror, each machine | 102 MB | 102 MB | 0 B |
| Slowest download | 22 min 26 s | 2 min 54 s | 0 to 1 s |
| Installation of the system packages | 9 to 16 s | 9 to 17 s | 10 to 21 s |
| Python's packages | 7 to 11 s | 8 to 11 s | 7 to 15 s |
| Engine's build | 20 to 38 s, every machine | 44 to 61 s (0 to 1 s on the three machines that started after it was kept) | 0 to 1 s |
| The tests themselves, per shard | 8 min 58 s to 13 min 17 s | 10 min 35 s to 12 min 36 s | 10 min 12 s to 12 min 17 s |

In the cold round the mirror was slow again for three machines of thirteen: asked again, their downloads
took 174 s, 128 s and 100 s (one of them: 6 MB in the first two minutes, the other 96 MB in 8 s). The trial
was 120 s then; it is 45 s now. That round kept apt's files 25 s after its first job started and the shards
looked for them 5 s earlier; since then they are kept before the installation, about 10 s sooner.

Security's "sandbox" job, which fills main's caches: 5 min 11 s cold (102 MB in 100 s), 3 min 19 s with the
caches found.

Arch Linux, eight parts: the engine's step went from 24 to 38 s to under 0.1 s in each part (cold round: 48
to 85 s once, the name having changed). The whole time of the parts that test the installed package is the tests' own
and pacman's installation, which did not change: 14 min 33 s to 16 min 53 s in the second round, 14 min 45 s
to 17 min 35 s before.

The difference between the shortest and the longest shard of a round went from 22 minutes to 2: what is
left is the tests' own time, which the balancing of 2026-12-01 already evens out.

## 4. Looked at and left as it is

Measured in the same rounds; each would add a cache, space or a step and gain nothing.

- **Arch's packages (pacman)**: 1110 MiB for each of the eight parts, downloaded from Arch's mirrors in 5 s
  (about 200 MB/s); the other 80 s of the step are pacman checking and installing 4 GB, which a cache does not
  shorten. GitHub's cache would give the same files more slowly and take 1.1 GB of the repository's 10 GB for
  every day's snapshot. The snapshot of the day (the job "plan") already gives every part the same packages.
- **A container image prepared beforehand** (Arch's packages installed once, the parts start from it): it
  would save a minute per part and need a registry, a build of its own and a rule for when it is stale; it
  would test yesterday's packages unless rebuilt at every round, which is the same work. Not simple, not done.
- **makepkg's build in each Arch part** (55 s, the engine from nothing) and in "tests package": on purpose.
  The package is built as a user's `makepkg` builds it, from nothing, and tested as installed.
- **Rust's toolchain**: the runner's own, 2 s. **Python**: the runner's own copy, under 1 s.
- **Arch's container image**: 6 to 26 s per part from Docker Hub; nothing to keep on a hosted runner.
- **A job that prepares the environment before the others**: every job would wait for it at every round,
  and in the usual round (the caches found) it would have nothing to do. The jobs that already start first
  do the same now, with no waiting.
- **Crates of the engine, ninja and cmake of the translation runtime's build, OpenCode's program, pytest of
  the health check**: seconds, on one job each.

## 5. What is left open

- **cargo-deny's cache** (`tests.yml`, `security.yml`, `autofix.yml`): its name has no system. If a future
  runner cannot run the kept program, the step builds it again at every run (about 5 minutes on one job)
  until cargo-deny's version changes; the checks' result is the same. The three copies of that step are in
  workflows that judge changes; making them one is a change of those workflows, proposed apart.
- **The translation runtime's build tools** (`daily-maintenance.yml`, `translate-engine.yml`): installed with
  apt without updating the lists first. Rare jobs, seconds; they fail (and are retried) if the runner's lists
  are stale.

## 6. How it maintains itself

Nothing here needs a hand when Ubuntu, the architecture, Rust, Python or a package changes: each cache's
name is computed from them at every run. For AUTOMAT and whoever follows it:

- **A new Ubuntu runner** (`ci-runner`, `tools/ci-pins.py`): the cache's name changes by itself. The first
  round downloads everything once; the old system's caches are never asked again and GitHub drops them after
  seven days. A package Ubuntu renamed fails "Test environment" as before (rule 10 repairs the list, which is
  in one place: the step "The system packages and the name of their cache").
- **`actions/cache` updated**: three `uses:` lines in two actions carry the same commit
  (`actions/cache/restore`, `actions/cache/save`); `tools/ci-pins.py` reads them as `actions/cache`.
- **A new version in `tools/test-requirements.txt`, a new Python**: pip's cache gets a new name by itself
  (`setup-python` computes it); the first round downloads everything once from PyPI, as before.
- **`.github/actions/adblock-engine/action.yml`** is a local action like `ike-test-env`: not in
  `WORKFLOW_NEVER`, so rule 10 may repair its steps as it may `ike-test-env`'s.
- **main's caches**: a pull request reads main's caches and its own. main keeps them through Security's
  "sandbox" job (every push and every day), which uses `ike-test-env`; Arch's through the runs of `arch.yml`
  on main (weekly, and when Arch's packages changed).
- **A cache can never make a test pass that a fresh machine fails**: a cache is found only under the name of
  its exact content, apt and cargo check what they take from it, and with no cache the same steps download
  and build the same things.
- **Slower is shown, never a failure**: the lines "System packages: ...", "Python packages: ..." and "AdBlock
  engine: ..." in each job's summary. A warning "Ubuntu's mirror was slow" is information.
