"""The code kept in order (the owner's rule of 2026-12-04, for every change from now on:
CLAUDE.md, "Clean code"; the review: docs/review/code-order.md).

What a reader, or the next change, trips over is refused here, read from the source itself:

- a module that does not say what it is;
- something defined and never used (dead code);
- the same function written twice;
- a new function longer than a screen can follow, or an old long one growing further.

Nothing is run: the files of `ike/` and AUTOMAT's tools (`tools/*.py`, since 2026-12-06) are parsed, so the
check is the same on every computer.
"""

import ast
import re

from conftest import APP, ROOT

TOOLS = sorted((ROOT / "tools").glob("*.py"))           # AUTOMAT's: the repository's only, an installed copy has none
CODE = sorted((APP / "ike").glob("*.py")) + [APP / "ike_boot.py"] + TOOLS
# where a name may be used: the code itself, its tests and tools, the pages and scripts that call
# back into it by name, and the workflows that run the tools (the tests, tools, launcher and
# workflows are the repository's: an installed copy has none)
READERS = sorted(set(CODE + sorted((ROOT / "tests").glob("*.py")) + sorted((ROOT / "launcher").rglob("*"))
                     + sorted((APP / "ike" / "resources").glob("*.*")) + sorted((ROOT / ".github").rglob("*.yml"))))
WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _trees():
    return {path: ast.parse(path.read_text(encoding="utf-8")) for path in CODE}


def _name(path):
    if path.parent == ROOT / "tools":
        return "tools." + path.stem
    return path.stem if path.parent == APP else "ike." + path.stem


def _functions(tree):
    """[(qualified name, node)] of every function and method of a module."""
    found = []

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                found.append((prefix + child.name, child))
                walk(child, prefix + child.name + ".")
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + ".")
            else:
                walk(child, prefix)
    walk(tree, "")
    return found


def test_every_module_says_what_it_is():
    silent = [_name(path) for path, tree in _trees().items() if not (ast.get_docstring(tree) or "").strip()]
    assert not silent, "modules without a docstring: %s" % silent


# ----------------------------------------------------------------------
# dead code
# ----------------------------------------------------------------------
def _qt_names():
    """Every name Qt's own classes have: a method of that name answers Qt, whoever calls it."""
    import PyQt6.QtCore
    import PyQt6.QtGui
    import PyQt6.QtNetwork
    import PyQt6.QtOpenGLWidgets
    import PyQt6.QtWebEngineCore
    import PyQt6.QtWidgets
    names = set()
    for module in (PyQt6.QtCore, PyQt6.QtGui, PyQt6.QtNetwork, PyQt6.QtWidgets, PyQt6.QtWebEngineCore,
                   PyQt6.QtOpenGLWidgets):
        for cls in vars(module).values():
            if isinstance(cls, type):
                names.update(dir(cls))
    return names


# called by name from outside Python's own text: by the standard library's classes they extend
CALLED_BY_OTHERS = {
    "do_GET", "do_POST", "do_HEAD", "log_message",          # http.server's handlers
    "handle_starttag", "handle_endtag", "handle_data",      # html.parser's
    "http_open", "https_open",                              # urllib's
    "do_CONNECT",                                           # http.server's (tools/no-regression.py's proxy)
}


def _defined(tree):
    """[(name, line)] of what a module defines by name: functions, classes, methods and
    its own constants."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            found.append((node.name, node.lineno))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            found.extend((t.id, node.lineno) for t in node.targets if isinstance(t, ast.Name))
    return found


def test_nothing_is_defined_and_never_used():
    """A function, class, method or constant of ike/ whose name is written nowhere else, in
    the code, its tests, its tools or the pages that call back into it: dead code, to be
    removed with the change that leaves it so."""
    seen = {}
    for path in READERS:
        if path.is_file():
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for word in WORD.findall(text):
                seen[word] = seen.get(word, 0) + 1
    qt = _qt_names()
    dead = []
    for path, tree in _trees().items():
        counts = {}
        for name, _line in _defined(tree):
            counts[name] = counts.get(name, 0) + 1
        for name, line in _defined(tree):
            if name.startswith("__") or name in qt or name in CALLED_BY_OTHERS or name.startswith("visit_"):
                continue
            if seen.get(name, 0) <= counts[name]:           # written only where it is defined
                dead.append("%s:%d %s" % (_name(path), line, name))
    assert not dead, "defined and never used:\n  " + "\n  ".join(sorted(dead))


# ----------------------------------------------------------------------
# the same function twice
# ----------------------------------------------------------------------
SAME_SIZE = 4            # statements: below this two functions may well read alike

# pairs that stay, each with its reason
TWICE_ALLOWED = {
    # the two warning bars (a look-alike address, a page without https) each show themselves
    # and tell the shield: four lines, kept whole in each of two modules that decide a warning
    frozenset({"ike.lookalikebar:", "ike.securebar:"}),
    # ike/passwords.py is a file of the signing notice's red list: it is not touched to share
    # the six lines that check a redirect with the userscripts' downloads
    frozenset({"ike.passwords:", "ike.userscripts:"}),
    # each tool runs alone (`python3 -I tools/x.py`, which imports nothing from tools/): one that uses
    # another loads it by its path, with a loader of its own
    frozenset({"tools.ai-review:", "tools.ai-work:", "tools.autofix-plan:", "tools.maintenance-ledger:",
               "tools.provider-check:", "tools.release-notice:", "tools.upstream-diff:"}),
    frozenset({"tools.fix-guard:", "tools.sign-light:"}),
    frozenset({"tools.autofix-plan:", "tools.inventory:"}),
    frozenset({"tools.inventory:", "tools.maintenance-report:"}),
    # tools/publish.py runs on the owner's computer to sign and publish: it loads no other tool
    frozenset({"tools.publish:", "tools.translate-models:"}),
    # copied between tools that load nothing of each other before the rule reached tools/ (2026-12-06):
    # shared when one of them next changes, never copied again
    frozenset({"tools.filter-lists:", "tools.provider-check:"}),
    frozenset({"tools.release-notice:", "tools.update-candidates:"}),
    frozenset({"tools.release-round:", "tools.same-tree:"}),
    frozenset({"tools.inventory:", "tools.maintenance-ledger:"}),
    frozenset({"tools.no-regression:", "tools.test-categories:"}),
}


def _body(node):
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    return body, "\n".join(ast.dump(stmt) for stmt in body)


def test_no_function_is_written_twice():
    """Two functions with the same body, statement for statement: one of them goes, and both
    places call the one that stays."""
    by_body = {}
    for path, tree in _trees().items():
        for qual, node in _functions(tree):
            body, text = _body(node)
            if sum(1 for stmt in body for _n in ast.walk(stmt) if isinstance(_n, ast.stmt)) >= SAME_SIZE:
                by_body.setdefault(text, []).append("%s:%s" % (_name(path), qual))
    twice = []
    for names in by_body.values():
        if len(names) > 1:
            modules = frozenset(n.split(":")[0] + ":" for n in names)
            if modules not in TWICE_ALLOWED:
                twice.append(" = ".join(sorted(names)))
    assert not twice, "the same function written twice:\n  " + "\n  ".join(sorted(twice))


# ----------------------------------------------------------------------
# long functions
# ----------------------------------------------------------------------
LONG = 100               # lines: a new function stays under this
ROOM = 10                # lines an old long function may still take before it must be split

# the functions that were longer when the rule was written, with their length then: none may
# grow past it by more than ROOM, none may be added, and one that is split leaves the list
LONG_KNOWN = {
    "ike.app:IkeApp.__init__": 111,
    "ike.app:main": 161,
    "ike.config:Config.load": 132,
    "ike.contextmenu:build": 231,
    "ike.darkenginepanel:EnginePanel.__init__": 119,
    "ike.dialogs:SettingsDialog.apply": 164,
    "ike.printpreview:PrintPreview.__init__": 205,
    "ike.shieldpanel:ShieldPanel.__init__": 153,
    "ike.shields:IkeSchemeHandler.requestStarted": 116,
    "ike.shields:Interceptor._intercept": 220,
    "ike.shields:Shields.apply_settings": 120,
    "ike.translatepanel:TranslatePanel.__init__": 125,
    "ike.uistyle:IkeStyle._own_menu_item": 117,
    "ike.welcome:WelcomeDialog.__init__": 108,
    "ike.window:BrowserWindow._build_central": 133,
    "ike.window:BrowserWindow._build_menus": 235,
    "ike.window:BrowserWindow._build_toolbar_buttons": 258,
    # AUTOMAT's tools, when the rule reached them (2026-12-06)
    "tools.ai-work:merge": 159,
    "tools.autofix-plan:decide": 215,
    "tools.autofix-plan:main": 151,
    "tools.autofix-reserve:main": 236,
    "tools.autofix-reserve:one_model": 167,
    "tools.automat-drill:gather": 137,
    "tools.automation-health:main": 103,
    "tools.automerge:decide": 126,
    "tools.automerge:main": 161,
    "tools.check-components:check_filter_lists": 101,
    "tools.check-components:main": 112,
    "tools.fix-guard:_Scopes._visit": 132,
    "tools.fix-guard:page_tree_problems": 802,
    "tools.fix-guard:page_tree_problems.visit": 282,
    "tools.inventory:discover": 293,
    "tools.js-parse:Parser.statement": 103,
    "tools.maintenance-ledger:update": 237,
    "tools.no-regression:_judge_part": 113,
    "tools.no-regression:compare": 114,
    "tools.no-regression:observations": 220,
    "tools.no-regression:run_browser": 108,
    "tools.publish:publish": 133,
    "tools.shard-tests:verify": 131,
}


def _lengths():
    found = {}
    for path, tree in _trees().items():
        for qual, node in _functions(tree):
            found["%s:%s" % (_name(path), qual)] = node.end_lineno - node.lineno + 1
    return found


def test_long_functions_do_not_grow_and_none_is_added():
    lengths = _lengths()
    new = sorted("%s (%d lines)" % (n, v) for n, v in lengths.items() if v > LONG and n not in LONG_KNOWN)
    assert not new, "longer than %d lines, to be split into named steps:\n  %s" % (LONG, "\n  ".join(new))
    grown = sorted("%s (%d lines, %d when listed)" % (n, lengths[n], was) for n, was in LONG_KNOWN.items()
                   if lengths.get(n, 0) > was + ROOM)
    assert not grown, "a long function grew, split it instead:\n  " + "\n  ".join(grown)
    gone = sorted(n for n in LONG_KNOWN if lengths.get(n, 0) <= LONG)
    assert not gone, "no longer long (or renamed): take it off LONG_KNOWN:\n  " + "\n  ".join(gone)
