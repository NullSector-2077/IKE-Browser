#!/usr/bin/env python3
"""What an AI's repair of uBlock Origin's Node builder may not do (no AI here).

One component is built by I.K.E.'s own Node program: uBlock Origin's scriptlets
(tools/build-ubo-scriptlets.mjs: it imports the library of the upstream
checkout). When a new upstream version moves or reshapes that library,
tools/check-components.py reports "builder refused" and the daily maintenance
has AUTOMAT's simple chain repair the builder on the isolated branch
``automation/builder/<id>``, every day until it accepts the new version (the
owner, 2026-12-07: an update found is integrated). The other builders are
Python programs of AUTOMAT's own (tools/build-*.py), repaired under rule 7 of
tools/automat-rules.py and its danger checks. This is the rule of the Node
builder, checked by tools/automat-rules.py on the change the chain commits:

- the danger checks of every change of I.K.E.'s code (tools/fix-guard.py
  danger_problems: nothing new that reaches the network or loads code, no new
  host);
- a Node program's own (NODE_RISKY): nothing new that runs a program, reads the
  environment, loads a module other than Node's files, paths and addresses, or
  reaches the network;
- the one load a builder needs is no danger: an import of a library of the
  upstream checkout (UPSTREAM_IMPORT: a .js file under it, never leaving it).
  Upstream code is never changed: it is only read.

Until 2026-12-07 only the path of that import could change, every other line
identical: no real restructuring upstream (an export renamed, the scriptlets
split into files) could ever pass, and the component stayed behind for good.

    builder-anchor.py check --id ID --old FILE --new FILE
"""

import argparse
import importlib.util
import re
import sys
from pathlib import Path

BUILDERS = {"ubo-scriptlets": "tools/build-ubo-scriptlets.mjs"}
UPSTREAM_IMPORT = re.compile(r"^const \w+ = await import\(pathToFileURL\(process\.cwd\(\) \+ "
                             r"'(/src/[A-Za-z0-9_./-]+\.js)'\)\.href\);$")
NODE_RISKY = re.compile(r"child_process|\b(?:exec|execSync|execFile|execFileSync|spawn|spawnSync|fork)\s*\("
                        r"|process\.env|\brequire\s*\(|\bfrom\s+['\"](?!node:(?:fs|path|url)['\"])"
                        r"|\bimport\s+['\"]|\bnode:(?:https?|http2|net|dgram|tls|dns|vm|worker_threads)\b")


def _danger_problems():
    """tools/fix-guard.py danger_problems, loaded from beside this file (automat-fix.yml copies both)."""
    sp = importlib.util.spec_from_file_location("anchor_fix_guard", Path(__file__).resolve().parent / "fix-guard.py")
    mod = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(mod)
    return mod.danger_problems


def _upstream(line):
    """The path an import of the upstream checkout's library loads, or None when the line is no such import."""
    m = UPSTREAM_IMPORT.match(line.strip())
    return m.group(1) if m else None


def problem(cid, old_src, new_src):
    """Why a change of the builder of cid is dangerous ("" when it is not); old_src and new_src are its text
    before and after (or the lines a patch removes and adds)."""
    if cid not in BUILDERS:
        return "no Node builder of I.K.E.'s for %s" % (cid or "?")
    old, new = (old_src or "").splitlines(), (new_src or "").splitlines()
    before = set(old)
    out = []
    for line in (ln for ln in new if ln not in before):
        path = _upstream(line)
        if path is not None and (".." in path or "//" in path):
            out.append("the import leaves the upstream checkout: %s" % path[:100])
        elif path is None and NODE_RISKY.search(line):
            out.append("a new line runs a program, reads the environment, loads a module or reaches the network: "
                       "%s" % line.strip()[:100])
    kept = ["\n".join(ln for ln in text if _upstream(ln) is None) for text in (old, new)]
    return "; ".join(out + _danger_problems()(BUILDERS[cid], *kept))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--id", required=True, choices=sorted(BUILDERS))
    c.add_argument("--old", required=True)
    c.add_argument("--new", required=True)
    a = ap.parse_args(argv)
    why = problem(a.id, Path(a.old).read_text("utf-8"), Path(a.new).read_text("utf-8"))
    print(why or "no danger: accepted")
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main())
