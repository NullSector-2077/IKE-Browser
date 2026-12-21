"""AUTOMAT's weekly scoreboard (tools/automat-scoreboard.py, 2026-11-27): a few numbers, read with GET calls only,
in one issue in Italian. Offline: GitHub's answers stood in."""

import base64
import datetime as dt
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOW = dt.datetime(2026, 11, 30, 7, 41, tzinfo=dt.timezone.utc)
REPO = "o/r"
# AUTOMAT's memory: Groq's pushed fix failed its tests, one patch refused by the judge, one answer with no patch;
# Z.AI's fix of the day before merged and proven on main, another merged that main has not judged yet, one proven and
# not chosen; an old merge and a record with no provider count for nobody, and a name that is no provider's is never
# a row of the issue
MEMORY = {"attempts": {"automation/update/crates@s1": [
    {"provider": "Groq", "date": "2026-11-29", "ph": "a", "proof": "untested", "outcome": "tests-failed"},
    {"provider": "Groq", "date": "2026-11-29", "ph": "b", "proof": "start", "outcome": "tests-failed"},
    {"provider": "Groq", "date": "2026-11-29", "proof": "no-patch", "outcome": "no-fix"},
    {"provider": "Z.AI", "date": "2026-11-20", "ph": "c", "proof": "solved", "outcome": "merged",
     "merged_at": "2026-11-29T10:00:00Z", "verified": "proven"},
    {"provider": "Z.AI", "date": "2026-11-21", "ph": "g", "proof": "solved", "outcome": "merged",
     "merged_at": "2026-11-29T12:00:00Z", "verified": "pending"},
    {"provider": "Z.AI", "date": "2026-11-29", "ph": "d", "proof": "progress", "outcome": "candidate"},
    {"provider": "www.evil.example", "date": "2026-11-29", "ph": "h", "proof": "solved", "outcome": "candidate"},
    {"provider": "Kilo", "date": "2026-11-01", "ph": "e", "proof": "solved", "outcome": "merged",
     "merged_at": "2026-11-02T10:00:00Z", "verified": "failed"},
    {"provider": "", "date": "2026-11-29", "ph": "f", "proof": "solved", "outcome": "candidate"}]}}
FIX_COMMIT = ("autofix: attempt 2\n\nProof: the failed job must pass on this commit: "
              ".github/workflows/daily-maintenance.yml, job candidate (crates)\nAuthor: Groq / m1\n")


def _job(name, minutes):
    return {"name": name, "started_at": "2026-11-29T10:00:00Z", "completed_at": "2026-11-29T10:%02d:00Z" % minutes}


def _encoded(data):
    return {"content": base64.b64encode(json.dumps(data).encode()).decode()}


def board():
    spec = importlib.util.spec_from_file_location("scoreboard", ROOT / "tools" / "automat-scoreboard.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fake_api(path):
    if path.startswith("repos/o/r/pulls?state=closed"):
        return [{"number": 5, "title": "Update: crates", "merged_at": "2026-11-28T10:00:00Z", "merge_commit_sha": "a",
                 "head": {"ref": "automation/update/crates"}},
                {"number": 6, "title": "Update: test-qt", "merged_at": "2026-11-29T10:00:00Z", "merge_commit_sha": "b",
                 "head": {"ref": "automation/update/test-qt"}},
                {"number": 7, "title": "AUTOMAT: a fix", "merged_at": "2026-11-29T10:00:00Z", "merge_commit_sha": "c",
                 "head": {"ref": "automat/playbook"}},
                {"number": 8, "title": "Old", "merged_at": "2026-11-01T10:00:00Z", "merge_commit_sha": "d",
                 "head": {"ref": "automation/update/old"}},
                {"number": 10, "title": "The proof's fix", "merged_at": "2026-11-29T11:00:00Z", "merge_commit_sha": "e",
                 "head": {"ref": "automation/autofix-proof"}}]
    if path == "repos/o/r/commits/a":
        return {"commit": {"message": "Merge pull request #5 (merged by itself: fully verified)"}}
    if path == "repos/o/r/commits/f1":
        return {"commit": {"message": FIX_COMMIT}}
    if path.startswith("repos/o/r/commits/"):
        return {"commit": {"message": "Merge pull request"}}
    if path.startswith("repos/o/r/pulls?state=open"):
        return [{"number": 9, "title": "Update: darkreader", "created_at": "2026-11-27T07:00:00Z",
                 "head": {"ref": "automation/update/darkreader"}},
                {"number": 11, "title": "A trial", "created_at": "2026-11-20T07:00:00Z",
                 "head": {"ref": "automation/trial/autofix-main"}}]
    if path.startswith("repos/o/r/contents/quota.json"):
        groq = {"requests": 4, "tokens": 900, "rounds": {"patch": 1, "no-patch": 1, "error:cutoff": 2,
                                                         "check": 9, "error:<b>": 1, "@someone": 5}}
        return _encoded({"days": {
            "2026-11-29": {"runs": 3, "answered": 2, "no_provider": 1, "providers": {"Groq": groq,
                                                                                    "Z.AI": {"requests": 2}}},
            "2026-11-28": {"providers": {"Groq": {"requests": 1, "tokens": 100, "rounds": {
                "patch": 1, "error:cutoff": 1, "error:timeout": 1, "quota:429": 1}}}},
            "2026-11-10": {"runs": 50, "answered": 0, "no_provider": 50, "providers": {"Groq": groq}}}})
    if path.startswith("repos/o/r/contents/memory.json"):
        return _encoded(MEMORY)
    if "/workflows/automat-fix.yml/runs?event=workflow_dispatch" in path:        # two pages: the round on the second
        assert "&created=%3E%3D2026-11-24" in path
        return {"workflow_runs": [{"id": 51, "display_title": "AUTOMAT resume (clock)"}] * 100 if "&page=1&" in path
                else [{"id": 50, "display_title": "AUTOMAT fix automation/update/crates round 2"}]}
    if path.startswith("repos/o/r/actions/runs/50/jobs"):
        return {"jobs": [_job("ask (Groq)", 3), _job("check (Groq)", 1), _job("ask (Z.AI)", 2), _job("decide", 9),
                         {"name": "ask (Kilo)", "started_at": None, "completed_at": None}]}     # still waiting
    if path.startswith("repos/o/r/actions/runs?branch=automation/update/crates&per_page=100&page=1&"):
        daily, tests = ".github/workflows/daily-maintenance.yml", ".github/workflows/tests.yml"
        return {"workflow_runs": [{"id": 60, "head_sha": "f1", "path": daily, "created_at": "2026-11-29T11:00:00Z"},
                                  {"id": 61, "head_sha": "f1", "path": tests, "created_at": "2026-11-29T11:00:00Z"},
                                  {"id": 62, "head_sha": "f1", "path": tests, "conclusion": "action_required"},
                                  {"id": 63, "head_sha": "d", "path": tests, "created_at": "2026-11-29T09:00:00Z"}]}
    if path.startswith("repos/o/r/actions/runs/60/jobs"):
        return {"jobs": [_job("candidate (crates)", 17)]}
    if path.startswith("repos/o/r/actions/runs/61/jobs"):
        return {"jobs": [_job("tests shard 1/2", 10), _job("tests shard 2/2", 20)]}
    if path.startswith("repos/o/r/actions/runs/62/jobs"):
        return {"jobs": [_job("tests shard 1/2", 40)]}
    if path.startswith("repos/o/r/actions/runs/63/jobs"):
        return {"jobs": [_job("tests shard 1/2", 7)]}
    if "/workflows/tests.yml/runs?per_page=100" in path:
        return {"workflow_runs": [{"id": 1, "name": "Tests", "head_branch": "main", "run_attempt": 2,
                                   "conclusion": "success"},
                                  {"id": 2, "name": "Tests", "head_branch": "x", "run_attempt": 1,
                                   "conclusion": "success"}]}
    if "/workflows/arch.yml/runs?per_page=100" in path:
        return {"workflow_runs": []}
    if path == "repos/o/r/actions/runs/1/attempts/1/jobs?per_page=100":
        return {"jobs": [{"name": "tests shard 4/4", "conclusion": "failure"}, {"name": "tests plan",
                                                                               "conclusion": "success"}]}
    if "/workflows/tests.yml/runs?status=success&per_page=30" in path:
        return {"workflow_runs": [{"id": 31, "name": "Tests"}, {"id": 32, "name": "Tests"}, {"id": 33, "name": "Tests"}]}
    if "/workflows/arch.yml/runs?status=success&per_page=30" in path:
        return {"workflow_runs": [{"id": 41, "name": "Arch Linux"}]}
    if path.startswith("repos/o/r/actions/runs/3") and "/jobs?filter=latest" in path:
        longest = {"31": 14, "32": 19, "33": 15}[path.split("/")[5]]
        return {"jobs": [{"name": "tests shard 1/6", "started_at": "2026-11-29T10:00:00Z",
                          "completed_at": "2026-11-29T10:%02d:00Z" % longest},
                         {"name": "tests plan", "started_at": "2026-11-29T09:00:00Z",
                          "completed_at": "2026-11-29T10:59:00Z"}]}             # not a part: never counted
    if path.startswith("repos/o/r/actions/runs/41/jobs"):
        return {"jobs": [{"name": "Arch Linux styles", "started_at": "2026-11-29T10:00:00Z",
                          "completed_at": "2026-11-29T10:25:00Z"}]}
    if "/workflows/tests.yml/runs?branch=main" in path:
        return {"workflow_runs": [{"name": "Tests", "conclusion": "cancelled"}, {"name": "Tests", "conclusion": "success"}]}
    if "/workflows/arch.yml/runs?branch=main" in path:
        return {"workflow_runs": [{"name": "Arch Linux", "conclusion": "failure"}]}
    raise RuntimeError("unexpected " + path)


def test_the_numbers_of_the_week():
    b = board()
    info = b.gather(REPO, fake_api, NOW)
    assert info["missing"] == []
    # not Claude's, not old; the proof's fix is AUTOMAT's own too (tools/automat-rules.py own_branch)
    assert info["merged"] == [(5, "Update: crates", True), (6, "Update: test-qt", False), (10, "The proof's fix", False)]
    assert info["open"] == [(9, "Update: darkreader", 3)]
    # of the rounds' record only the closed list of tools/ai-quota.py is read: any other key is skipped
    assert info["ai"] == {"runs": 3, "answered": 2, "no_provider": 1, "providers": {
        "Groq": {"requests": 5, "tokens": 1000, "rounds": {"patch": 2, "no-patch": 1, "error:cutoff": 3, "error": 1,
                                                           "error:timeout": 1, "quota:429": 1}},
        "Z.AI": {"requests": 2, "tokens": 0, "rounds": {}}}}
    # what AUTOMAT's memory says of the week's answers, and of the fixes merged in it
    assert info["merit"] == {"Groq": {"patches": 2, "untested": 1, "pushed": 1, "refused": 1},
                             "Z.AI": {"patches": 1, "progress": 1, "merged": 2, "proven": 1, "pending": 1},
                             "www.evil.example": {"patches": 1, "solved": 1}}
    # the machine minutes: each provider's own jobs of the round, and the runs its pushed answer started (the
    # proof's workflow apart); the runs of a commit no AI wrote are the others'; a run nobody started and a job still
    # waiting count nothing
    assert info["minutes"] == {"providers": {"Groq": {"asking": 4.0, "proof": 17.0, "tests": 30.0},
                                             "Z.AI": {"asking": 2.0}},
                               "others": 7.0, "rounds": (1, 1), "commits": (2, 2), "cut": 0}
    assert info["rerun"] == [("Tests", "main", ["tests shard 4/4"])]
    assert info["main"] == {"Tests": "success", "Arch Linux": "failure"}
    body = b.text(info)
    assert "**3, di cui **1 da soli**" in body.replace("** 3", "**3") or "3, di cui **1 da soli**" in body
    assert "ROSSO" in body and "tests shard 4/4" in body and "3 tentativi; in 2 ha risposto" in body
    # one table, a row per provider AUTOMAT knows: counts only, each cell what its header says, then the legend
    rows = [line for line in body.splitlines() if line.startswith("| ")]
    assert rows[0].count("|") == rows[1].count("|") == len(b.COLUMNS) + 1 and "Disponibilità" in rows[0]
    assert rows[2:] == [GROQ % (AVAILABLE, "2 | " + JUDGED, "4 / 17 + 30", "5 | 1.000"),
                        "| Z.AI | — | 1 | 1 (1 migliora) | unite 2 / verificate 1; in attesa 1 | 2 / 0 + 0 | 2 | 0 |"]
    assert "evil" not in body and b.LEGEND in body and "letti solo sui più recenti" not in body
    assert "non di un'AI (riallineamenti con main, commit dell'automazione): 7." in body
    # only the newest rounds and commits are read, and the text says how many of how many
    b.MAX_ROUNDS, b.MAX_COMMITS = 0, 1
    capped = b.gather(REPO, fake_api, NOW)
    assert capped["minutes"] == {"providers": {"Groq": {"proof": 17.0, "tests": 30.0}}, "others": 0.0,
                                 "rounds": (0, 1), "commits": (1, 2), "cut": 0}
    assert "Minuti macchina letti solo sui più recenti: 0 giri di 1, 1 commit di 2." in b.text(capped)
    # a listing GitHub's pages did not end is said too: what came after was not read
    b.PAGES = 1
    cut = b.gather(REPO, fake_api, NOW)
    assert cut["minutes"] == {"providers": {}, "others": 0.0, "rounds": (0, 0), "commits": (0, 0), "cut": 1}
    assert "letti solo sui più recenti: elenchi di GitHub fermati a 100 esecuzioni: 1." in b.text(cut)


# Groq's row of the week above: its availability and what the judge said of its patches
GROQ = "| Groq | %s | %s | unite 0 / verificate 0 | %s | %s |"
AVAILABLE = "3/9 (nessuna risposta: 5, per lo più risposta troncata dal ragionamento)"
JUDGED = "0 (senza prova 1; rifiutate 1; messe sul ramo 1)"


def test_a_part_not_read_hides_nothing_else():
    b = board()
    # the AIs' table too: each of its three sources alone leaves the other columns filled, and its own "—" (never 0);
    # the minutes are "—" as soon as one read of theirs fails, never a smaller sum
    no_minutes = GROQ % (AVAILABLE, "2 | " + JUDGED, "—", "5 | 1.000")
    for gone, key, row in (("quota.json", "ai", GROQ % ("—", "2 | " + JUDGED, "4 / 17 + 30", "— | —")),
                           ("memory.json", "merit", "| Groq | %s | — | — | — | 4 / 17 + 30 | 5 | 1.000 |" % AVAILABLE),
                           ("automat-fix.yml", "minutes", no_minutes), ("runs/61/jobs", "minutes", no_minutes),
                           ("commits/f1", "minutes", no_minutes)):
        def broken(path, gone=gone):
            if gone in path:
                raise RuntimeError("not read")
            return fake_api(path)
        info = b.gather(REPO, broken, NOW)
        assert [k for k, v in info.items() if v is None] == [key] and info["missing"] == ["%s (RuntimeError)" % key]
        assert info["merged"] and "Non letto questa volta" in b.text(info) and row in b.text(info)


def test_the_weekly_check_runs_it_with_a_read_token():
    text = (ROOT / ".github" / "workflows" / "health.yml").read_text("utf-8")
    step = text.split("- name: AUTOMAT's weekly scoreboard", 1)[1].split("- name:", 1)[0]
    assert "tools/automat-scoreboard.py" in step and "secrets." not in step


def test_the_tests_that_grew_are_said_and_a_claude_session_is_asked(monkeypatch):
    """The owner's alarm (2026-11-30): the work is split evenly by itself; when the whole grows (a round's longest part
    over its limit, the median of the week), an issue names the owner with the words to paste into a Claude session (an
    AI never changes a test). Under the limits, nothing is said and an open alarm closes."""
    b = board()
    info = b.gather(REPO, fake_api, NOW)
    assert info["times"] == {"Tests": (15.0, "tests shard 1/6"), "Arch Linux": (25.0, "Arch Linux styles")}
    over = b.slow(info["times"])
    assert over == [("Arch Linux", 25.0, b.PART_LIMITS["Arch Linux"], "Arch Linux styles")]
    assert "TROPPO LUNGA" in b.text(info) and "Tests 15.0 min" in b.text(info)
    alarm = b.slow_text(over, "NullSector-2077")
    assert alarm.startswith("@NullSector-2077:") and "Claude Code" in alarm and "tests plan" in alarm
    assert "docs/TESTING.md" in alarm and "non toccano mai le prove" in alarm
    assert b.slow({"Tests": (12.0, "x"), "Arch Linux": (20.0, "y")}) == []
    # the run: the alarm is told the times the board read, and nothing when they were not read
    done = []
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    monkeypatch.setenv("GITHUB_REPOSITORY_OWNER", "someone")
    monkeypatch.setattr(b, "gather", lambda repo: info)
    monkeypatch.setattr(b, "publish", lambda repo, body: done.append(body))
    monkeypatch.setattr(b, "alarm", lambda repo, over, owner: done.append((over, owner)))
    assert b.main(["--repo", REPO]) == 0 and done == [b.text(info), (over, "someone")]
    info["times"] = None
    assert b.main(["--repo", REPO]) == 0 and done[2:] == [b.text(info)]
