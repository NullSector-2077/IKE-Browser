#!/usr/bin/env python3
"""An answer nothing can test is proven before it reaches the branch (the owner, 2026-12-20 and 2026-12-21). No AI.

Where no test can judge a failure (a build, a builder), every answer of a round is "untested": only the failed job,
done again on the answer's own commit, says whether it works. Until 2026-12-21 the round pushed its chosen answer to
the fix's branch before that proof, tried one more beside it, and a fix whose proof failed had to be taken back
before the next answer could be asked for (docs/automat/JAMS.md 59, 67, 75). Now nothing untested reaches the branch
first: the round's chosen answer and its next one that does something else (tools/automat-fix.py choose, second) are
each one commit on the branch's commit, on branches of their own (automation/trial/<the branch>, and
automation/trial/second-<the branch>), where that proof runs, and the round starts the next at once:

    make   the round's job decide, before its answers are recorded: the answer as one commit on the branch's commit,
           under AUTOMAT's rules (never a workflow, never an adapted test), with the proof lines and the errors of the
           round's failure and the round's number. The workflow pushes it with the job's own token and starts that
           proof there (proofs). A trial has no pull request and is never merged. None for a branch not in BESIDE, nor
           when the proof is one of the checks every commit runs: then the answer goes to the branch as before
    read   the next round's job prep (the round after the trials', or a first round), its failure the same on the
           same commit (or that commit only brought up to date with main since): what the trials' proofs showed,
           waited for while one still runs (WAIT_MINUTES).
           The first trial that passed, else the first whose proof failed further on than the error it answered (it
           got past it: further), is the round's one answer (fix.patch, reserve.json in --out): nobody is asked, and
           it is judged, committed on the branch with its proof lines, proven there on its own commit, reviewed and
           merged by the same rules as any answer. A trial that failed: the record AUTOMAT's memory keeps of that
           answer ends "tests-failed" (remember), in the round's own copy at once, and with no trial taken the round
           asks the AIs. Nothing when they tell nothing (none made, the branch went on since, the proofs did not end
           or could not read their source): the AIs are asked

    automat-trial.py branch --branch BRANCH          (prints the two trials' branches; nothing: no trial for it)
    automat-trial.py make --root DIR --checkout SHA --branch BRANCH --round N --subject TEXT --failure FILE
                          --patch FILE --answer FILE --status FILE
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
SECOND = "second-"                         # the second trial's name: no first trial's begins so (BESIDE)
# the branches whose answers are tried: the automatic fix's own and the components' candidates. Never a reserved
# part's repair (nothing of it runs before the owner's yes, rule 11), the weekly proof's own branch (rule 8) or a
# builder's (its own run moves the branch right after the fix)
BESIDE = ("automation/autofix-main", "automation/update/")
TRIAL = "Trial: tried beside %s on %s (tools/automat-trial.py, round %d): never merged"
# the round is not said by the trials made before 2026-12-21 (on a fix's parent): those are never read
TRIAL_LINE = re.compile(r"^Trial: tried beside ([0-9a-f]{40}) on (automation/[A-Za-z0-9._/-]{1,120}) "
                        r"\((?:tools/automat-trial\.py, round (\d{1,3})\))?", re.M)
AUTHOR = re.compile(r"^Author: ([A-Za-z.]{1,40}) / (\S.{0,100})$", re.M)
# the fingerprint AUTOMAT's memory keeps of the answer as the AI wrote it (the trial's own patch may be without a
# new test the judge dropped: another fingerprint, and its failure would end no record)
ANSWER = "Answer: %s"
ANSWER_LINE = re.compile(r"^Answer: ([0-9a-f]{16})$", re.M)
# the round after the trials starts at once and waits for their proofs: a whole proof of a build takes about half
# an hour
WAIT_MINUTES = 45
TOLD = "trial.json"                        # in --out: what read found of each trial
ON_TRIAL = "on-trial.txt"                  # beside it, written by the round's job decide: the providers it tried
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


def trial_branches(branch):
    """The branches where a round on this branch tries its two answers, the chosen one's first; () for a branch
    whose answers are never tried (BESIDE)."""
    if branch != BESIDE[0] and not branch.startswith(BESIDE[1:]):
        return ()
    name = branch[len("automation/"):].replace("/", "-")
    return PREFIX + name, PREFIX + SECOND + name


def proofs(message):
    """The workflows whose run on the trial's branch is its proof (its proof lines); none when one of them is a
    check every commit runs (Tests, Security, Arch Linux: their end starts the merge and the automatic fix, which a
    branch with no pull request must never do), so no trial is made then."""
    jobs = _tool("automat-rules").proof_jobs(message)
    names = sorted({Path(path).name for path, _job in jobs})
    return [] if set(names) & set(_tool("automerge").RUNS) else names


def _message(checkout, branch, round_, subject, failure, written, model):
    """The trial's commit message: the fix's own subject, whose failed workflow the next round reads, the trial's
    line, the answer's fingerprint, the round's failure's proof lines (tools/automat-rules.py proof_lines: the job
    that must pass there, read from main's own workflows beside these tools) and its errors (tools/automat-memory.py
    answered), and who wrote it."""
    text = Path(failure).read_text("utf-8", errors="replace")
    lines = _tool("automat-rules").proof_lines(text, TOOLS.parent / ".github" / "workflows") \
        + [_tool("automat-memory").answered(text)]
    return "\n".join([subject, "", TRIAL % (checkout, branch, round_), ANSWER % written] + [ln for ln in lines if ln]
                     + ["Author: " + model]) + "\n"


def make(root, checkout, branch, patch, model, failure, subject, round_, answer=None):
    """(the trial's commit, "") or ("", why none is made): the patch on the branch's commit (checkout), in the
    checkout root, accepted by AUTOMAT's rules (the error in YouTube's ad blocking or one of AUTOMAT's own tools; a
    workflow or an adapted test never: such an answer goes to the branch as before), with the round's failure's
    proof lines and errors and the fingerprint of the answer as the AI wrote it (answer; the patch itself when the
    judge dropped nothing)."""
    checkout = _git(root, "rev-parse", checkout + "^{commit}").strip()
    written = _tool("automat-memory").patch_hash(Path(answer or patch).read_text("utf-8", errors="replace"))
    message = _message(checkout, branch, int(round_), subject, failure, written, model)
    if not trial_branches(branch) or not proofs(message):
        return "", "no trial for %s, or its proof is one of the checks every commit runs" % branch
    if not AUTHOR.search("Author: " + model):
        return "", "the answer does not say who wrote it"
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
    _git(root, *BOT, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD").strip(), ""


def _still_beside(root, checkout, on, files):
    """Whether the branch is still where the trial was made: at its commit, or only brought up to date with main
    since (tools/automerge.py's refresh), main having left the trial's files alone."""
    if checkout == on:
        return True
    since = _git(root, "log", "--first-parent", "--format=%s", on + ".." + checkout).split("\n")[:-1]
    under = subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", on, checkout]).returncode == 0
    return under and bool(since) and all(map(_tool("automerge").is_refresh, since)) \
        and not _git(root, "diff", "--name-only", on, checkout, "--", *files).strip()


def _found(root, checkout, name, branch, workflow, round_):
    """(the trial's commit, its message, its files) for a trial on this branch name that still answers the round:
    made on this commit of the branch (or one it was only brought up to date from since), for the workflow that
    failed again, in the round before or read by a first round (a round started again on another day, or a new
    failure's); None otherwise."""
    probe = subprocess.run(["git", "-C", str(root), "fetch", "-q", "origin", "+refs/heads/%s:refs/trial" % name],
                           capture_output=True)
    if probe.returncode:
        return None
    tip = _git(root, "rev-parse", "refs/trial^{commit}").strip()
    message = _git(root, "log", "-1", "--format=%B", tip)
    said, answers = TRIAL_LINE.search(message), _tool("automerge").FAILED_IN.match(message)
    if not said or said.group(2) != branch or not said.group(3) or not AUTHOR.search(message) or not answers \
            or answers.group(1) != workflow or int(round_) not in (int(said.group(3)) + 1, 1):
        return None
    if _git(root, "rev-parse", tip + "^").strip() != said.group(1):
        return None
    files = _git(root, "diff", "--name-only", tip + "^", tip).split("\n")[:-1]
    return (tip, message, files) if _still_beside(root, checkout, said.group(1), files) else None


def _failed(merge, runs, wanted):
    """[(the run, the job)] of the proof's jobs that failed or ran out of time themselves in these runs."""
    return [(run, job) for name, run, _found in runs for path, job in wanted
            if Path(path).name == name and merge.own_failure(run, job)]


def result(repo, tip, message):
    """What the proof on the trial's commit shows now (tools/automerge.py proof_runs): "passed" (every job it had to
    make pass did), "failed" (one of those jobs failed or ran out of time itself: the answer's own failure, never a
    run cancelled, lost or stopped before the job), None while it still runs, or "" (not started, cut short, a
    source not read)."""
    merge, commits = _tool("automerge"), [{"commit": {"message": message}}]
    try:
        runs = merge.proof_runs(repo, tip, commits)
    except merge.PROOF_UNREAD:
        return ""
    if runs and all(found == "success" for _name, _run, found in runs):
        return "passed"
    if _failed(merge, runs, merge.proof_jobs(commits)):
        return "failed"
    return None if any(run and not found for _name, run, found in runs) else ""


def results(repo, trials, wait=WAIT_MINUTES, sleep=time.sleep):
    """What each trial's proof showed (result), [(its commit, its message)] read together twice a minute while one
    still runs, for wait minutes at most: a proof still running then tells nothing ("")."""
    said = [None] * len(trials)
    for last in [False] * int(wait * 2) + [True]:
        said = [now if now is not None else result(repo, *trial) for now, trial in zip(said, trials)]
        if last or None not in said:
            return [now or "" for now in said]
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


def further(root, checkout, message, log):
    """Whether a trial whose proof failed got past the error it answered (log: what that failure says): it shows
    errors, none of them one the trial or the branch's own AI fixes were written for, and no command refused as it
    was called (tools/automat-memory.py past). A build stops at its first error: the next one is seen only by the
    answer that got past (2026-12-20, PR #550: the link repaired, the packaging then failed, and that answer was
    thrown away as failed, docs/automat/JAMS.md 69). What it stopped at instead is the next round's failure."""
    memory, merge = _tool("automat-memory"), _tool("automerge")
    if not memory.asked(message):
        return False                         # the trial does not say what it answered: nothing to get past
    fixes = _git(root, "log", "--first-parent", "--format=%B%x00", "origin/main.." + checkout).split("\0")
    under = set(memory.asked(message)).union(*(memory.asked(m) for m in fixes if merge.AUTOFIX_COMMIT.match(m.strip())))
    return memory.past(log, under)


def _told(repo, root, checkout, tip, message, said):
    """What the round keeps of one trial: who wrote it, its answer's fingerprint, the errors it answered, how its
    proof ended ("further": failed past its error) and where a failed one stopped."""
    memory, answer, errors = _tool("automat-memory"), ANSWER_LINE.search(message), _tool("automat-memory") \
        .ANSWERED_LINE.search(message)
    log = failure(repo, tip, message) if said == "failed" else ""
    provider, model = AUTHOR.search(message).groups()
    return {"result": "further" if log and further(root, checkout, message, log) else said, "provider": provider,
            "model": "%s / %s" % (provider, model), "answer": answer.group(1) if answer else "",
            "answered": errors.group(0) if errors else "", "stopped": memory.stopped_at(log), "trial": tip}


def read(repo, root, checkout, branch, workflow, round_, out, wait=WAIT_MINUTES, sleep=time.sleep, memory=None):
    """The command "read": "passed" when a trial that still answers the round passed or failed further on (taken),
    "failed" when none did and one failed, "" when they tell nothing. What the round needs of them goes in out:
    trial.json (_told, each trial); after "passed" fix.patch (the branch's code to the trial's, in the trial's
    files) and reserve.json (the answer's status, marked "trial": nobody was asked for it; "further" when its proof
    failed further on); the round's copy of AUTOMAT's memory is told at once of the ones that failed (remember)."""
    try:
        found = [f for f in (_found(root, checkout, name, branch, workflow, round_) for name in trial_branches(branch))
                 if f]
        if not found:
            return ""
        shown = results(repo, [(tip, message) for tip, message, _files in found], wait, sleep)
        told_ = [_told(repo, root, checkout, tip, message, said) for (tip, message, _files), said in zip(found, shown)]
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        (out / TOLD).write_text(json.dumps(told_, indent=1) + "\n", "utf-8")
        remember(memory, branch, out)
        one = taken(out)
        if not one:
            return "failed" if any(t["result"] == "failed" for t in told_) else ""
        tip, _message, files = found[told_.index(one)]
        (out / "fix.patch").write_text(_git(root, "diff", "--binary", checkout, tip, "--", *files), "utf-8")
        status = {"model": one["model"], "result": "patched", "trial": tip}
        (out / "reserve.json").write_text(json.dumps(dict(status, **({"further": True} if one["result"] == "further"
                                                                      else {})), indent=1) + "\n", "utf-8")
        return "passed"
    except RuntimeError as e:
        print("the trials could not be read: %s" % str(e)[:200])
        return ""


def told(out):
    """What read wrote of the trials (trial.json), [] when nothing."""
    try:
        said = json.loads((Path(out or "-") / TOLD).read_text("utf-8"))
    except (OSError, ValueError):
        return []
    return [t for t in said if isinstance(t, dict)] if isinstance(said, list) else []


def taken(out):
    """The trial read took as the round's answer: the first that passed, else the first that failed further on;
    {} for none."""
    return next((t for result_ in ("passed", "further") for t in told(out) if t.get("result") == result_), {})


def on_trial(out):
    """The providers whose answers this round put on trial (ON_TRIAL, beside trial.json): nothing of theirs is on the
    branch, so AUTOMAT's memory keeps them as candidates (tools/automat-fix.py record_round)."""
    try:
        return set((Path(out or "-") / ON_TRIAL).read_text("utf-8").split())
    except OSError:
        return set()


def remember(memory, component, out):
    """The trials read found failed, into AUTOMAT's memory (tools/automat-memory.py trial): the round's own copy as
    soon as they are read (what the AIs of this round are shown of the failures before is made from it), and the
    memory's branch when the round is recorded (tools/automat-fix.py record). Nothing of any other ending. It
    prints how many records ended: none means the memory did not know that answer."""
    for said in told(out):
        if memory and said.get("result") == "failed" and said.get("answer"):
            done = subprocess.run([sys.executable, "-I", str(TOOLS / "automat-memory.py"), "trial", "--memory",
                                   str(memory), "--component", component, "--hash", said["answer"], "--detail",
                                   "its proof %s, tried on its own branch before the fix's (%s)" % (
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
    ap.add_argument("--commit", default="", help="proofs: the trial's commit")
    ap.add_argument("--branch", default="")
    ap.add_argument("--workflow", default="", help="read: the workflow whose failure this round answers")
    ap.add_argument("--round", type=int, default=1, help="make: this round; read: the round that reads")
    ap.add_argument("--subject", default="", help="make: the subject the fix's commit would have")
    ap.add_argument("--failure", help="make: the round's failure (its proof lines and errors)")
    ap.add_argument("--patch")
    ap.add_argument("--answer", help="make: the answer as the AI wrote it (its fingerprint in AUTOMAT's memory)")
    ap.add_argument("--status", help="make: the answer's reserve.json (who wrote it)")
    ap.add_argument("--out")
    ap.add_argument("--memory", help="read: the round's copy of AUTOMAT's memory, told of a failed trial")
    ap.add_argument("--wait", type=float, default=WAIT_MINUTES)
    a = ap.parse_args(argv)
    if a.cmd == "branch":
        print("\n".join(trial_branches(a.branch)))
    elif a.cmd == "make":
        commit, why = make(a.root, a.checkout, a.branch, a.patch, _tool("automat-fix").answer_model(a.status),
                           a.failure, a.subject, a.round, a.answer)
        print(commit or why)
    elif a.cmd == "proofs":
        print("\n".join(proofs(_git(a.root, "log", "-1", "--format=%B", a.commit))))
    elif a.cmd == "read":
        print(read(a.repo, a.root, a.checkout, a.branch, a.workflow, a.round, a.out, a.wait, memory=a.memory))
    elif a.cmd == "provider":
        print(json.dumps([taken(a.out)["provider"]] if taken(a.out) else []))
    else:        # the errors the trial's answer was written for are the round's before, not this round's failure
        print(taken(a.out).get("answered", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
