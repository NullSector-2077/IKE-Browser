#!/usr/bin/env python3
"""No personal identity in a pull request's commits (1.1.44).

The repository is public and holds no information about its owner (CLAUDE.md,
AGENTS.md). Git writes into every commit the author's and the committer's name
and e-mail address, taken from the computer's own settings: an agent working
with them puts a person's real name and address on GitHub for good.

Reads the commits of a range with git (a pull request's: its base..its head,
without any token or right of the job) and fails when any author or committer
uses an address that is not one of the anonymous ones below. The rule names no
address it refuses: it only lists those it accepts.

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


def anonymous(email):
    return any(pattern.fullmatch((email or "").strip().lower()) for pattern in ANONYMOUS)


def commits(span, cwd=None):
    """(sha, author's address, committer's address) of every commit of the range, or None."""
    done = subprocess.run(["git", "log", "--format=%H%x00%ae%x00%ce", span, "--"],
                          capture_output=True, text=True, cwd=cwd, timeout=120)
    if done.returncode:
        return None
    return [tuple(line.split("\0")) for line in done.stdout.splitlines() if line.count("\0") == 2]


def problems(listed):
    found = []
    for sha, *addresses in listed:
        for role, email in zip(("author", "committer"), addresses):
            if not anonymous(email):
                # the address itself is never printed: the log of a public run is public too
                found.append("%s: the %s's e-mail address is not an anonymous one" % (sha[:8], role))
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
              "(AGENTS.md), or with the account's GitHub noreply address.")
        return 1
    print("identities: %d commit(s), every author and committer anonymous" % len(listed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
