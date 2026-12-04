"""tools/check-identities.py: no personal identity in a pull request's commits."""
import os
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent / "tools" / "check-identities.py"


def git(repo, *args, name="Claude", email="noreply@anthropic.com", committer=None, committer_name=None):
    env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=email,
               GIT_COMMITTER_NAME=committer_name or name, GIT_COMMITTER_EMAIL=committer or email,
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(["git", *args], cwd=repo, env=env, check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(repo, **who):
    git(repo, "commit", "-q", "--allow-empty", "-m", "change", **who)
    return git(repo, "rev-parse", "HEAD")


def repo_with(tmp_path, *identities):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    base = commit(repo, name="A Person", email="a.person@example.org")  # before the range: never read
    for who in identities:
        commit(repo, **who)
    return repo, base


def run(repo, span):
    done = subprocess.run([sys.executable, str(TOOL), span], cwd=repo,
                          capture_output=True, text=True, timeout=60)
    return done.returncode, done.stdout


def test_the_anonymous_identities_pass(tmp_path):
    repo, base = repo_with(tmp_path,
                           {"email": "noreply@anthropic.com"},
                           {"name": "Codex", "email": "codex@openai.com"},
                           {"name": "NullSector-2077", "email": "356352232+NullSector-2077@users.noreply.github.com",
                            "committer": "noreply@github.com", "committer_name": "GitHub"},
                           {"name": "github-actions[bot]",
                            "email": "41898282+github-actions[bot]@users.noreply.github.com"})
    code, out = run(repo, base + "..HEAD")
    assert code == 0, out
    assert "4 commit(s)" in out


def test_a_personal_address_stops_the_check_without_being_printed(tmp_path):
    repo, base = repo_with(tmp_path, {"name": "Codex", "email": "codex@openai.com",
                                      "committer": "a.person@example.org"})
    sha = git(repo, "rev-parse", "HEAD")
    code, out = run(repo, base + "..HEAD")
    assert code == 1
    assert "%s: the committer's e-mail address is not an anonymous one" % sha[:8] in out
    assert "the author's" not in out
    assert "a.person" not in out and "example.org" not in out


def test_a_look_alike_address_is_not_anonymous(tmp_path):
    repo, base = repo_with(tmp_path, {"name": "Codex", "email": "codex@openai.com.example.org"},
                           {"name": "x", "email": "x@users.noreply.github.com.example.org"})
    code, out = run(repo, base + "..HEAD")
    assert code == 1 and out.count("e-mail address is not an anonymous one") == 4


def test_a_range_that_cannot_be_read_fails(tmp_path):
    repo, _ = repo_with(tmp_path)
    assert run(repo, "0000000..HEAD")[0] == 1
    assert run(repo, "HEAD")[0] == 1
    assert run(repo, "--all..HEAD")[0] == 1


def test_a_real_name_with_an_anonymous_address_stops_the_check_without_being_printed(tmp_path):
    """A person's name is personal too: with an anonymous address it is still refused, and never printed."""
    repo, base = repo_with(tmp_path,
                           {"name": "Jane Example", "email": "356352232+NullSector-2077@users.noreply.github.com"},
                           {"name": "Jane Example", "email": "noreply@anthropic.com"},
                           {"name": "Claude", "email": "noreply@anthropic.com", "committer_name": "Jane Example"})
    code, out = run(repo, base + "..HEAD")
    assert code == 1
    assert out.count("name is not an anonymous one") == 5
    assert "e-mail address is not" not in out
    assert "Jane" not in out and "Example" not in out


def test_an_account_name_counts_only_with_its_own_noreply_address(tmp_path):
    repo, base = repo_with(tmp_path,
                           {"name": "nullsector-2077", "email": "NullSector-2077@users.noreply.github.com"},
                           {"name": "someone-else", "email": "356352232+NullSector-2077@users.noreply.github.com"})
    sha = git(repo, "rev-parse", "HEAD")
    code, out = run(repo, base + "..HEAD")
    assert code == 1
    assert out.count("name is not an anonymous one") == 2 and out.count(sha[:8]) == 2
