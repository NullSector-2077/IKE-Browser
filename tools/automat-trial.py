#!/usr/bin/env python3
"""A second answer tried beside the one a round takes (the owner, 2026-12-20). No AI here.

Where no test can judge a failure (a build, a builder), every answer of a round is "untested": only the failed job,
done again on the fix's commit, says whether it works, and a round takes one answer. On PR #550 that was one idea
every cycle of the proof, the round's other ideas thrown away each time (docs/automat/JAMS.md 59). So the round's
next answer that does something else (tools/automat-fix.py second) is tried at the same time, on a branch of its
own, automation/trial/<the fix's branch>:

    make   the round's job decide, after its push: that answer as one commit on the fix's own parent, under
           AUTOMAT's rules like the fix (never a workflow, never an adapted test), with the fix's own proof lines.
           The workflow pushes it and starts that proof there (proofs). A trial has no pull request and is
           never merged. None beside a fix that made or removed a file (its trial could not take its place)
    read   the next round's job prep, in the failure's first round (a later one asks the AIs), when the fix's own
           proof failed (on the branch's commit, or on the fix when the branch was only brought up to date since
           and the proof has not ended there; another job of the same workflow failing is not it): what the
           trial's proof showed, waited for while it still runs (WAIT_MINUTES: a trial that outlived the fix's
           failure is the one worth waiting for).
           "passed": the round asks nobody, the trial's change is its one answer (fix.patch, reserve.json in
           --out), judged, committed, proven on its own commit, reviewed and merged by the same rules as any
           answer. The same for a trial whose proof failed further on than the fix's: it got past the error
           both answered and the fix did not (further), so the next round is asked for the error after it.
           "failed": the record AUTOMAT's memory keeps of that answer ends "tests-failed" (remember,
           tools/automat-memory.py trial), in the round's own copy at once, and the round asks the AIs as
           before. Nothing when it tells nothing (no trial, the branch went on since, the proof did not end or
           could not read its source): the round goes on as before

    automat-trial.py branch --branch BRANCH          (prints automation/trial/<name>; nothing: no trial beside it)
    automat-trial.py make --checkout SHA --beside SHA --branch BRANCH --patch FILE --answer FILE --status FILE
                          (prints its commit; --answer: the answer as the AI wrote it, whose fingerprint is kept)
    automat-trial.py proofs --commit SHA             (the workflows to start on the trial's branch)
    automat-trial.py read --repo OWNER/NAME --checkout SHA --branch BRANCH --workflow NAME --round N --out DIR
                          [--memory FILE] [--wait MINUTES]
    automat-trial.py provider --out DIR              (the round's one provider after "passed", as JSON)
    automat-trial.py answered --out DIR              (after "passed": the commit line of the errors the trial answered)
"""

import argparse
import contextlib
import importlib.util
import json
import re
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PREFIX = "automation/trial/"
# the branches a trial is made beside: the automatic fix's own and the components' candidates. Never a reserved
# part's repair (nothing of it runs before the owner's yes, rule 11), the weekly proof's own branch (rule 8) or a
# builder's (its own run moves the branch right after the fix)
BESIDE = ("automation/autofix-main", "automation/update/")
TRIAL = "Trial: tried beside %s on %s (tools/automat-trial.py): never merged"
TRIAL_LINE = re.compile(r"^Trial: tried beside ([0-9a-f]{40}) on (automation/[A-Za-z0-9._/-]{1,120}) \(", re.M)
AUTHOR = re.compile(r"^Author: ([A-Za-z.]{1,40}) / (\S.{0,100})$", re.M)
# the fingerprint AUTOMAT's memory keeps of the answer as the AI wrote it (the trial's own patch may be without a
# new test the judge dropped: another fingerprint, and its failure would end no record)
ANSWER = "Answer: %s"
ANSWER_LINE = re.compile(r"^Answer: ([0-9a-f]{16})$", re.M)
# the fix's proof and the trial's began together and fail at the same place: a trial still running when the round
# after the fix's failure begins got further than the fix, and a whole proof of a build takes about half an hour
WAIT_MINUTES = 45
BOT = ("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
       "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false")


def _tool(name):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), TOOLS / (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git(root, *args):
    """What git prints for a command in a checkout; RuntimeError when it fails."""
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError("git %s: %s" % (args[0], out.stderr.strip()[-300:]))
    return out.stdout


def trial_branch(branch):
    """automation/trial/<name>: where the second answer of a round on this branch is tried, or "" (BESIDE)."""
    if branch != BESIDE[0] and not branch.startswith(BESIDE[1:]):
        return ""
    return PREFIX + branch[len("automation/"):].replace("/", "-")


def proofs(message):
    """The workflows whose run on the trial's branch is its proof (the fix's own proof lines); none when one of them
    is a check every commit runs (Tests, Security, Arch Linux: their end starts the merge and the automatic fix,
    which a branch with no pull request must never do), so no trial is made then."""
    jobs = _tool("automat-rules").proof_jobs(message)
    names = sorted({Path(path).name for path, _job in jobs})
    return [] if set(names) & set(_tool("automerge").RUNS) else names


def make(root, checkout, beside, branch, patch, model, answer=None):
    """(the trial's commit, "") or ("", why none is made): the patch on the fix's parent (checkout), accepted by
    AUTOMAT's rules as the fix was (the error in YouTube's ad blocking or one of AUTOMAT's own tools; a workflow or
    an adapted test never: such an answer gets no trial), with the fix's subject, its proof lines, the errors
    it answers and the fingerprint of the answer as the AI wrote it (answer; the patch itself when the judge dropped
    nothing)."""
    beside = _git(root, "rev-parse", beside + "^{commit}").strip()
    message = _git(root, "log", "-1", "--format=%B", beside)
    if not trial_branch(branch) or not proofs(message):
        return "", "no trial beside %s, or its proof is one of the checks every commit runs" % branch
    if not AUTHOR.search("Author: " + model):
        return "", "the answer does not say who wrote it"
    if _git(root, "diff", "--diff-filter=AD", "--name-only", beside + "^", beside).strip():
        # taking the trial in the fix's place would remove or bring back that file: AUTOMAT's rules refuse it
        return "", "the fix made or removed a file"
    _git(root, "checkout", "-q", "-f", "--detach", checkout)
    judged = subprocess.run([sys.executable, "-I", str(TOOLS / "automat-rules.py"), "--repo", str(root), "--patch",
                             str(patch), "--youtube", "--own"], capture_output=True, text=True)
    if judged.returncode:
        return "", "AUTOMAT's rules refuse it: " + (judged.stdout + judged.stderr).strip()[-200:]
    created = re.findall(r"^ create mode 100644 (.+)$", _git(root, "apply", "--summary", str(patch)), re.M)
    _git(root, "add", "-u")
    if created:
        _git(root, "add", "--", *created)
    staged = _git(root, "diff", "--cached", "--name-only").split("\n")[:-1]
    if not staged or any(name.startswith((".github/", ".automat/")) for name in staged):
        return "", "it changes nothing, or what GitHub runs"
    rules = _tool("automat-rules")
    memory = _tool("automat-memory")
    lines = [ln for ln in message.splitlines() if ln.startswith(rules.PROOF_NEEDED) or memory.ANSWERED_LINE.match(ln)]
    written = memory.patch_hash(Path(answer or patch).read_text("utf-8", errors="replace"))
    text = "\n".join([message.splitlines()[0], "", TRIAL % (beside, branch), ANSWER % written] + lines
                     + ["Author: " + model]) + "\n"
    _git(root, *BOT, "commit", "-q", "-m", text)
    return _git(root, "rev-parse", "HEAD").strip(), ""


def _still_beside(root, checkout, beside, files):
    """Whether the branch is still where the trial was made: at the fix it was tried beside, or only brought up to
    date with main since (tools/automerge.py's refresh), main having left the trial's files alone."""
    if checkout == beside:
        return True
    since = _git(root, "log", "--first-parent", "--format=%s", beside + ".." + checkout).split("\n")[:-1]
    under = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", beside, checkout]).returncode == 0
    return under and bool(since) and all(map(_tool("automerge").is_refresh, since)) \
        and not _git(root, "diff", "--name-only", beside, checkout, "--", *files).strip()


def _found(root, checkout, branch, workflow):
    """(the trial's commit, its message, the files a round would take from it) for a trial that still stands beside
    this commit of the branch and answers the workflow that failed again; None when there is none, the branch went
    on since, or another workflow failed now."""
    probe = subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", "+refs/heads/%s:refs/trial" %
                            trial_branch(branch)], capture_output=True)
    if probe.returncode:
        return None
    tip = _git(root, "rev-parse", "refs/trial^{commit}").strip()
    message = _git(root, "log", "-1", "--format=%B", tip)
    said, answers = TRIAL_LINE.search(message), _tool("automerge").FAILED_IN.match(message)
    if not said or said.group(2) != branch or not AUTHOR.search(message) or not answers or answers.group(1) != workflow:
        return None
    beside = said.group(1)
    if _git(root, "rev-parse", tip + "^").strip() != _git(root, "rev-parse", beside + "^").strip():
        return None
    # what the round takes: the trial's own files, and the fix's taken back (never the version the fix raised)
    version = _tool("automerge").VERSION_FILES
    fixed = _git(root, "diff", "--name-only", beside + "^", beside).split("\n")[:-1]
    files = sorted(set(_git(root, "diff", "--name-only", tip + "^", tip).split("\n")[:-1])
                   | {name for name in fixed if name not in version})
    return (tip, message, files) if _still_beside(root, checkout, beside, files) else None


def _failed(merge, runs, wanted):
    """[(the run, the job)] of the proof's jobs that failed or ran out of time themselves in these runs."""
    return [(run, job) for name, run, _found in runs for path, job in wanted
            if Path(path).name == name and merge.own_failure(run, job)]


def result(repo, tip, message, wait=WAIT_MINUTES, sleep=time.sleep):
    """What the proof on the trial's commit shows (tools/automerge.py proof_runs): "passed" (every job it had to
    make pass did), "failed" (one of those jobs failed or ran out of time itself: the answer's own failure, never a
    run cancelled, lost or stopped before the job), or "" (not started, cut short, a source not read; or still
    running after wait minutes, asked twice a minute meanwhile)."""
    merge, commits = _tool("automerge"), [{"commit": {"message": message}}]
    wanted = merge.proof_jobs(commits)
    for last in [False] * int(wait * 2) + [True]:
        try:
            runs = merge.proof_runs(repo, tip, commits)
        except merge.PROOF_UNREAD:
            return ""
        if runs and all(found == "success" for _name, _run, found in runs):
            return "passed"
        if _failed(merge, runs, wanted):
            return "failed"
        if last or not any(run and not found for _name, run, found in runs):
            return ""
        sleep(30)


def failure(repo, sha, message):
    """What the failed proof on this commit says: the logs of its jobs that failed themselves, as the plan keeps
    them (tools/autofix-plan.py job_log). "" when none failed there or a log cannot be read: nothing is known
    then, and nothing is concluded from it."""
    merge, plan, commits = _tool("automerge"), _tool("autofix-plan"), [{"commit": {"message": message}}]
    try:
        failed = _failed(merge, merge.proof_runs(repo, sha, commits), merge.proof_jobs(commits))
    except merge.PROOF_UNREAD:
        return ""
    logs = []
    for run, job in failed:
        jobs = run.get("jobs") or {}
        for name in [job] if job else sorted(n for n in jobs if merge.own_failure(run, n)):
            with contextlib.redirect_stdout(sys.stderr):          # the plan's warning is no line of a command's answer
                logs.append(plan.job_log(repo, {"id": (jobs.get(name) or {}).get("id"), "name": name}))
    return "\n".join(logs) if logs and None not in logs else ""


def shown(repo, sha, message):
    """The errors the failed proof on this commit shows: the marks (tools/automat-memory.py marks) of what it says
    (failure), in the logs' order."""
    return _tool("automat-memory").marks(failure(repo, sha, message))


def further(root, beside, message, fix_log, trial_log):
    """Whether the trial, its proof failed as the fix's did, got past where the fix did not (trial_log, fix_log: what
    the two failed proofs say, failure): the trial's failure shows errors, none of them one the branch's fixes
    were written for (tools/automat-repair.py asked_under: the fix's own too), and the fix's failure does not say
    the same of the fix (a fix that got past stays on the branch by itself, tools/automat-repair.py failed_fixes).
    A build stops at its first error: the next one is seen only by the answer that got past (2026-12-20, PR #550:
    the link repaired, the packaging then failed, and that answer was thrown away as failed while the fix beside
    it had changed nothing, docs/automat/JAMS.md 69). What the trial stopped at instead is the next round's
    failure, whatever it is."""
    memory = _tool("automat-memory")
    if not memory.asked(message):
        return False                         # the fix does not say what it answered: nothing to get past
    under = _tool("automat-repair").asked_under(beside, root)
    its, mine = set(memory.marks(fix_log)), set(memory.marks(trial_log))
    return bool(mine) and not under & mine and (not its or bool(under & its))


def read(repo, root, checkout, branch, workflow, out, wait=WAIT_MINUTES, sleep=time.sleep, memory=None):
    """The command "read": "passed", "failed" or "" (result) for the trial that stands beside this commit of the
    branch, whose own proof failed (the trial's proof lines are the fix's: another job of the workflow failing,
    the fix's proof passed, is no question for the trial); "passed" too for a trial that failed further on than
    the fix (further). What the round needs of it goes in out:
    trial.json (who wrote it, its answer's fingerprint, the errors it answered, where its failed proof stopped);
    after "passed" fix.patch (the branch's code to the
    trial's, in the trial's files) and reserve.json (the answer's status, marked "trial": nobody was asked for
    it); after "failed" the round's copy of AUTOMAT's memory is told at once (remember)."""
    try:
        found = _found(root, checkout, branch, workflow) if trial_branch(branch) else None
        if not found:
            return ""
        tip, message, files = found
        # the fix's own proof: on the branch's commit; where it has not ended there (the branch was only brought
        # up to date and the round went on at once, tools/automat-fix.py left_by_main), on the fix itself
        beside = TRIAL_LINE.search(message).group(1)
        own = result(repo, checkout, message, 0)
        at = checkout if own else beside
        said = result(repo, tip, message, wait, sleep) if (own or result(repo, beside, message, 0)) == "failed" else ""
        if not said:
            return ""
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        provider, model = AUTHOR.search(message).groups()
        mem, answer = _tool("automat-memory"), ANSWER_LINE.search(message)
        errors, mine = mem.ANSWERED_LINE.search(message), failure(repo, tip, message) if said == "failed" else ""
        # a trial that failed further on than the fix is taken as one that passed: its change is the round's answer
        past = bool(mine) and further(root, beside, message, failure(repo, at, message), mine)
        who = {"result": "passed" if past else said, "provider": provider, "model": "%s / %s" % (provider, model),
               "answer": answer.group(1) if answer else "", "answered": errors.group(0) if errors else "",
               "stopped": mem.stopped_at(mine)}
        (out / "trial.json").write_text(json.dumps(who, indent=1) + "\n", "utf-8")
        if who["result"] == "failed":
            remember(memory, branch, out)
            return "failed"
        (out / "fix.patch").write_text(_git(root, "diff", "--binary", checkout, tip, "--", *files), "utf-8")
        (out / "reserve.json").write_text(json.dumps({"model": who["model"], "result": "patched", "trial": tip},
                                                     indent=1) + "\n", "utf-8")
        return "passed"
    except RuntimeError as e:
        print("the trial could not be read: %s" % str(e)[:200])
        return ""


def told(out):
    """What read wrote of the trial (trial.json), {} when there is none."""
    try:
        said = json.loads((Path(out or "-") / "trial.json").read_text("utf-8"))
    except (OSError, ValueError):
        return {}
    return said if isinstance(said, dict) else {}


def remember(memory, component, out):
    """A trial that read found failed, into AUTOMAT's memory (tools/automat-memory.py trial): the round's own copy
    as soon as it is read (what the AIs of this round are shown of the failures before is made from it), and the
    memory's branch when the round is recorded (tools/automat-fix.py record). Nothing after any other ending. It
    prints how many records ended: none means the memory did not know that answer."""
    said = told(out)
    if memory and said.get("result") == "failed" and said.get("answer"):
        done = subprocess.run([sys.executable, "-I", str(TOOLS / "automat-memory.py"), "trial", "--memory",
                               str(memory), "--component", component, "--hash", said["answer"], "--detail",
                               "its proof %s, tried beside the fix a round took (%s)" % (
                                   "stopped at: " + said["stopped"] if said.get("stopped") else "failed",
                                   said.get("model"))],
                              capture_output=True, text=True)
        print((done.stdout or done.stderr).strip()[-200:])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("branch", "make", "proofs", "read", "provider", "answered"))
    ap.add_argument("--repo", default="")
    ap.add_argument("--root", default=".")
    ap.add_argument("--checkout", default="")
    ap.add_argument("--beside", default="", help="make: the round's fix, whose parent and proof lines the trial takes")
    ap.add_argument("--commit", default="", help="proofs: the trial's commit")
    ap.add_argument("--branch", default="")
    ap.add_argument("--workflow", default="", help="read: the workflow whose failure this round answers")
    ap.add_argument("--round", type=int, default=1, help="read: the round of that failure (only its first reads)")
    ap.add_argument("--patch")
    ap.add_argument("--answer", help="make: the answer as the AI wrote it (its fingerprint in AUTOMAT's memory)")
    ap.add_argument("--status", help="make: the answer's reserve.json (who wrote it)")
    ap.add_argument("--out")
    ap.add_argument("--memory", help="read: the round's copy of AUTOMAT's memory, told of a failed trial")
    ap.add_argument("--wait", type=float, default=WAIT_MINUTES)
    a = ap.parse_args(argv)
    if a.cmd == "branch":
        print(trial_branch(a.branch))
    elif a.cmd == "make":
        commit, why = make(a.root, a.checkout, a.beside, a.branch, a.patch,
                           _tool("automat-fix").answer_model(a.status), a.answer)
        print(commit or why)
    elif a.cmd == "proofs":
        print("\n".join(proofs(_git(a.root, "log", "-1", "--format=%B", a.commit))))
    elif a.cmd == "read":
        print(read(a.repo, a.root, a.checkout, a.branch, a.workflow, a.out, a.wait, memory=a.memory)
              if a.round == 1 else "")
    elif a.cmd == "provider":
        print(json.dumps([told(a.out)["provider"]] if told(a.out).get("result") == "passed" else []))
    else:        # the errors the trial's answer was written for are the round's before, not this round's failure
        print(told(a.out).get("answered", "") if told(a.out).get("result") == "passed" else "")
    return 0


if __name__ == "__main__":
    sys.exit(main())
