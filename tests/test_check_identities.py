"""tools/check-identities.py: no personal identity in a pull request's commits."""
import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "check-identities.py"


def commit(sha, author, committer=None):
    def who(email):
        return {"name": "Someone", "email": email, "date": "2026-12-04T00:00:00Z"}
    return {"sha": sha, "commit": {"author": who(author), "committer": who(committer or author)}}


def run(commits):
    done = subprocess.run([sys.executable, str(TOOL)], input=json.dumps(commits),
                          capture_output=True, text=True, timeout=30)
    return done.returncode, done.stdout


def test_the_anonymous_identities_pass():
    code, out = run([
        commit("a" * 40, "noreply@anthropic.com"),
        commit("b" * 40, "codex@openai.com"),
        commit("c" * 40, "356352232+NullSector-2077@users.noreply.github.com", "noreply@github.com"),
        commit("d" * 40, "41898282+github-actions[bot]@users.noreply.github.com"),
    ])
    assert code == 0, out
    assert "4 commit(s)" in out


def test_a_personal_address_stops_the_check_without_being_printed():
    code, out = run([commit("e" * 40, "codex@openai.com", "a.person@example.org")])
    assert code == 1
    assert "eeeeeeee: the committer's e-mail address is not an anonymous one" in out
    assert "a.person" not in out and "example.org" not in out


def test_a_look_alike_address_is_not_anonymous():
    for email in ("codex@openai.com.example.org", "x@users.noreply.github.com.evil", "", None):
        code, _ = run([commit("f" * 40, email)])
        assert code == 1, email


def test_a_list_that_cannot_be_read_fails():
    done = subprocess.run([sys.executable, str(TOOL)], input="{", capture_output=True, text=True, timeout=30)
    assert done.returncode == 1
    assert run({"message": "Not Found"})[0] == 1
