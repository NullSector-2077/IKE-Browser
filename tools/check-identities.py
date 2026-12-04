#!/usr/bin/env python3
"""No personal identity in a pull request's commits (1.1.44).

The repository is public and holds no information about its owner (CLAUDE.md,
AGENTS.md). Git writes into every commit the author's and the committer's name
and e-mail address, taken from the computer's own settings: an agent working
with them puts a person's real name and address on GitHub for good.

Reads the commits of a range with git (a pull request's: its base..its head,
without any token or right of the job) and fails when any author or committer
uses an address that is not one of the anonymous ones below, or a name that is
not an anonymous one (the account's own GitHub name for its noreply address, or
an agent's or service's name, NAMES): a real name with an anonymous address is
still a person's name. The rule names no address or name it refuses: it only
lists those it accepts.

    python3 tools/check-identities.py BASE..HEAD
"""
import re
import subprocess
import sys

# the addresses that describe no person: GitHub's private addresses (the
# account's own "noreply" one included), its bots, and the agents' own
ANONYMOUS = (
    re.compile(r"[0-9]+\+[A-Za-z0-9-]+(\[bot\])?@users\.noreply\.github\.com"),
    re.compile(r"[A-Za-z0-9-]+(\[bot\])?@users\.noreply\.github\.com"),
    re.compile(r"noreply@github\.com"),
    re.compile(r"noreply@anthropic\.com"),
    re.compile(r"codex@openai\.com"),
)


# the names that describe no person: the agents and services that commit here (a GitHub account's
# own name is accepted with its own noreply address, below)
NAMES = frozenset(("claude", "codex", "chatgpt", "github", "automat", "i.k.e. runtime packaging"))
NOREPLY_LOGIN = re.compile(r"(?:[0-9]+\+)?([A-Za-z0-9-]+(?:\[bot\])?)@users\.noreply\.github\.com")


def anonymous(email):
    return any(pattern.fullmatch((email or "").strip().lower()) for pattern in ANONYMOUS)


def anonymous_name(name, email):
    """True for an agent's or service's name, or a GitHub account's own name with its noreply address."""
    name = (name or "").strip().lower()
    if name in NAMES:
        return True
    login = NOREPLY_LOGIN.fullmatch((email or "").strip().lower())
    return bool(login) and name == login.group(1)


def commits(span, cwd=None):
    """(sha, author's address, committer's address, author's name, committer's name) of every commit
    of the range, or None."""
    done = subprocess.run(["git", "log", "--format=%H%x00%ae%x00%ce%x00%an%x00%cn", span, "--"],
                          capture_output=True, text=True, cwd=cwd, timeout=120)
    if done.returncode:
        return None
    return [tuple(line.split("\0")) for line in done.stdout.splitlines() if line.count("\0") == 4]


def problems(listed):
    found = []
    for sha, author_email, committer_email, author_name, committer_name in listed:
        for role, email, name in (("author", author_email, author_name),
                                  ("committer", committer_email, committer_name)):
            # neither the address nor the name is ever printed: the log of a public run is public too
            if not anonymous(email):
                found.append("%s: the %s's e-mail address is not an anonymous one" % (sha[:8], role))
            if not anonymous_name(name, email):
                found.append("%s: the %s's name is not an anonymous one" % (sha[:8], role))
    return found


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or ".." not in argv[0] or argv[0].startswith("-"):
        print("::error::usage: check-identities.py BASE..HEAD")
        return 1
    listed = commits(argv[0])
    if listed is None:
        print("::error::the commits of %s cannot be read" % argv[0])
        return 1
    found = problems(listed)
    for line in found:
        print("::error::%s" % line)
    if found:
        print("Commit again with an anonymous identity, for example "
              "git -c user.name=Codex -c user.email=codex@openai.com commit --amend --reset-author "
              "(AGENTS.md), or with the account's GitHub name and its noreply address.")
        return 1
    print("identities: %d commit(s), every author and committer anonymous" % len(listed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
