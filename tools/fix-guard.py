#!/usr/bin/env python3
"""The static guard of an AI fix: a program, not an AI, reads the change (2026-11-22).

The owner's decision of 2026-11-22 ("human intervention only for the signature; I.K.E. looks for
its updates, installs, tests and fixes them by itself on GitHub; 100% work of a team of AIs"): an AI
fix reaches main by itself when it is verified. This file holds the parts of that check a program
makes, one place for every tool that needs them:

- **the tiers** (tier()): tier B is what tools/automat-rules.py allowed_path refuses an AI (the reserved files:
  never changed by an AI, or only where AUTOMAT found the error or as a test adapted to an update); tier A
  is protected code (the ad-blocking adapter, the modules that decide the user's safety PROTECTED_PY,
  I.K.E.'s own page scripts PROTECTED_JS, the look-alike table, the component manifest). The signing
  notice (tools/release-notice.py) and the verified merge (tools/automerge.py) read them.
- **the danger checks** (danger_problems), with tools/automat-rules.py the one rule set of AUTOMAT's
  simple chain (the quick check and the verified merge alike): nothing new that reaches the network, the
  system, files or other code (Python: capabilities, read on the syntax trees; page scripts and Rust: a
  new line of JS_RISKY or RUST_RISKY), no new address or host, no weak randomness, the protection
  table only grows (json_superset), a build script under tools/ (rule 7, 2026-12-07) changes how it builds,
  never what it downloads or trusts (shell_problems: SHELL_TRUST, a changed, added or removed command) and
  never for the builder's own processor (OWN_CPU), nor with a check of the build switched off (CHECK_OFF,
  BUILD_CHECK) or a part of what it builds (PART_OFF), and a
  workflow (rule 10, 2026-12-07) only the run and with of the steps it has (workflow_problems: WORKFLOW_TRUST), the
  reserved workflow rule 11 repairs never past the limits no AI passes (reserved_workflow_problems: RESERVED_TRUST).
- **a key or token** (SECRET) and **git run on a tree an AI wrote** (SAFE_GIT, safe_git_env).
- **what only the measuring tools say** (MEASUREMENT, for tools/ai-review.py) and **the values a change's
  new conditions in a page script compare the users' configurations with** (axis_literals, on the
  script's syntax tree by tools/js-parse.py, for "Nothing gets worse": tools/no-regression.py).

What this does not prove: a fix can weaken a protection by adding code (a new condition that is true too
often, a new entry in a list of exceptions). That is what the differential check ("Nothing gets worse",
category no-regression), the whole suite and the AI reviewer are for.

The old chain's own rules (additive only, the rules on lines and on the page scripts' syntax trees,
file_problems) were removed on 2026-12-07 (the owner: "semplificare Automat, meno regole e più
efficienza"): one rule set remains.
"""

import ast
import collections
import functools
import json
import re
from pathlib import Path

# --- tiers -------------------------------------------------------------------------------------

# the modules where one line decides the user's safety
PROTECTED_PY = ("ike/blocker.py", "ike/scriptlets.py", "vendor/adblock/__init__.py", "ike/__main__.py",
                "ike/config.py", "ike/osinfo.py", "ike/passwords.py", "ike/userscripts.py", "ike/webview.py",
                "ike/shields.py", "ike/doh.py", "ike/sitedata.py", "ike/drm.py", "ike/chromever.py",
                "ike/debounce.py", "ike/translatebridge.py",
                # 1.2.0: revoked certificates (the lists, their signed download, the warning), I.K.E.'s own
                # downloads (https, the one host, never redirected) and the encrypted sync file
                "ike/crlite.py", "ike/crlitefetch.py", "ike/revocation.py", "ike/ownfetch.py", "ike/sync.py",
                "ike/syncdata.py")
# I.K.E.'s own page scripts (the others under ike/resources/ come from upstream or are YouTube's)
# (ike/resources/darkmode.js, unused since 1.1.30, removed by a person on the owner's order of 2026-11-28)
PROTECTED_JS = ("ike/resources/fingerprint.js", "ike/resources/consent.js",
                "ike/resources/passwords.js", "ike/resources/reader.js", "ike/resources/userscript.js",
                "ike/resources/translate.js")
PROTECTED_JSON = ("ike/resources/lookalike.json",)
PROTECTED_RS = re.compile(r"^ike-adblock/src/[A-Za-z0-9_/]+\.rs$")


MANIFEST = "components.json"       # the component manifest: tier A, so the signing notice lists its changes


def _tool(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), Path(__file__).resolve().parent /
                                                  (name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@functools.lru_cache(maxsize=None)
def _rules():
    return _tool("automat-rules")


def tier(path):
    """"A" (protected code an AI may fix under this guard), "B" (a reserved file: what an AI never changes, or only
    where AUTOMAT found the error or as a test adapted to an update; tools/automat-rules.py allowed_path, the one map)
    or "" (I.K.E.'s own code an AI may fix, and the documents)."""
    path = str(path or "")
    if path == MANIFEST:
        return "A"
    if path in PROTECTED_PY or path in PROTECTED_JS or path in PROTECTED_JSON or PROTECTED_RS.match(path):
        return "A"
    if path.startswith("docs/") and path.endswith(".md") and path != "docs/THIRD-PARTY.md":
        return ""                                # words, never code: nothing to reserve
    return "B" if _rules().allowed_path(path) else ""


# --- Python: nothing new that reaches out ------------------------------------------------------

SAFE_IMPORTS = {"re", "json", "typing", "functools", "itertools", "collections", "dataclasses", "enum", "math",
                "string", "fnmatch", "unicodedata", "ipaddress", "datetime", "hashlib", "urllib.parse", "html",
                "textwrap", "operator", "abc", "contextlib", "bisect", "heapq", "codecs",
                # computation only, nothing reached (2026-12-02: "import random" was taken for a reach-out and a
                # working fix was refused; weak randomness is a rule of its own below)
                "random", "secrets", "colorsys", "statistics", "decimal", "fractions", "copy", "difflib", "numbers",
                "time", "calendar", "array", "struct",
                # sys only for what it tells (SYS_INFO); any other use of it still counts (the name sys)
                "sys"}
# what an interface is made of (the owner, 2026-12-05: the checks "must have a rule, but not too strict; no new
# connection to the network, the update channel stays untouchable"; until then every import but SAFE_IMPORTS was
# refused, a button or a timer too, and a new file could do next to nothing): a name of these Qt modules may be
# imported, but those that reach files, programs, the desktop or other code
QT_INTERFACE = {"PyQt6.QtWidgets", "PyQt6.QtGui", "PyQt6.QtCore"}
QT_REACHING = {"QProcess", "QProcessEnvironment", "QFile", "QSaveFile", "QDir", "QDirIterator", "QFileInfo",
               "QTemporaryFile", "QTemporaryDir", "QSettings", "QLibrary", "QPluginLoader", "QFileSystemWatcher",
               "QLockFile", "QSocketNotifier", "QStandardPaths", "QSharedMemory", "QStorageInfo", "QResource",
               "QTranslator", "QMimeDatabase", "QMetaObject", "QCoreApplication", "QDesktopServices",
               "QFileSystemModel", "QFileDialog", "QClipboard", "QDrag", "QImage", "QPixmap", "QBitmap", "QPicture",
               "QImageReader", "QImageWriter", "QPdfWriter", "QMovie", "QFontDatabase", "QTextDocumentWriter"}
# what sys only tells, reaching nothing (2026-12-02: sys.version_info was taken for a reach-out)
SYS_INFO = {"version_info", "version", "hexversion", "platform", "maxsize", "byteorder", "float_info", "int_info",
            "implementation", "getsizeof", "getdefaultencoding", "getfilesystemencoding"}
# random's own generator is predictable: only random.SystemRandom (the system's, as secrets) may be added
STRONG_RANDOM = {"SystemRandom"}
RISKY_NAMES = {"eval", "exec", "compile", "__import__", "open", "getattr", "setattr", "delattr", "globals",
               "locals", "vars", "input", "breakpoint", "memoryview"}
RISKY_METHODS = {"system", "popen", "spawn", "Popen", "run", "call", "check_output", "check_call", "startDetached",
                 "execv", "execve", "execl", "execvp", "fork", "kill", "write_text", "write_bytes", "unlink", "rmtree",
                 "remove", "rmdir", "rename", "mkdir", "makedirs", "chmod", "chown", "symlink_to", "hardlink_to",
                 "touch", "open", "urlopen", "urlretrieve", "connect", "create_connection", "import_module",
                 "exec_module", "load_source", "runJavaScript", "setUrlRequestInterceptor", "setFeaturePermission",
                 "setHttpUserAgent", "setProxy", "setRawHeader", "environ", "putenv", "getenv", "dlopen", "CDLL"}
RISKY_MODULES = {"os", "sys", "subprocess", "socket", "ssl", "http", "urllib", "requests", "ctypes", "importlib",
                 "pickle", "marshal", "shutil", "tempfile", "threading", "multiprocessing", "asyncio", "signal",
                 "builtins", "atexit", "inspect", "gc", "QProcess", "QNetworkAccessManager", "QNetworkRequest",
                 "QTcpSocket", "QUdpSocket", "QWebSocket", "QLibrary", "QFile", "QSaveFile"}
# a text that names an address or a host: a scheme, or a dotted name that does not end like a file
URL = re.compile(r"[a-z][a-z0-9+.-]*://|\bwss?:|\bdata:|\bjavascript:", re.I)
HOST = re.compile(r"(?<![\w./@-])(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+([a-z]{2,24})(?![\w-])", re.I)
NOT_A_TLD = {"py", "js", "json", "txt", "html", "htm", "css", "svg", "png", "jpg", "jpeg", "gif", "ico", "dat",
             "rs", "md", "toml", "lock", "so", "zst", "log", "tmp", "bak", "ini", "conf", "xml", "desktop", "qm",
             "ts", "mjs", "sh", "db", "sqlite", "key", "pem", "sig", "zip", "gz", "tar", "pkg", "woff", "woff2",
             "prototype", "length", "call", "apply", "bind", "value", "style", "data", "id", "name", "get", "set"}
IP = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])|\[[0-9a-f:]{3,}\]", re.I)


def hosts_in(text):
    """The addresses and host names a text names (a Counter)."""
    out = collections.Counter()
    for m in URL.finditer(text or ""):
        out["an address (%s)" % m.group(0).lower()] += 1
    for m in HOST.finditer(text or ""):
        if m.group(1).lower() not in NOT_A_TLD:
            out["a host name (%s)" % m.group(0).lower()] += 1
    for m in IP.finditer(text or ""):
        out["a network address (%s)" % m.group(0)] += 1
    return out


# getattr, setattr, hasattr and delattr with a written name are a plain attribute (x.name), which the other rules
# read as such; only a computed name, a name that reaches out (RISKY_METHODS) or a hidden one is a risk
ATTRIBUTE_CALLS = {"getattr", "setattr", "delattr", "hasattr"}
# names every program uses for its own objects too (a Qt signal's connect, a list's remove, a dialog's open...):
# a risk only on a module that reaches out (os.remove, socket.connect, subprocess.run)
COMMON_METHODS = {"connect", "remove", "run", "call", "open", "kill", "rename", "touch", "spawn"}


def _reaching(tree):
    """The names and attributes a source binds to what reaches out: imported from a risky module (import socket,
    from subprocess import run), or assigned a value made from one (sock = socket.socket(), self.net =
    QNetworkAccessManager()). Twice over, for one made from another."""
    names, attrs = set(RISKY_MODULES), set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update((a.asname or a.name).split(".")[0] for a in node.names
                         if a.name.split(".")[0] in RISKY_MODULES)
        elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] in RISKY_MODULES:
            names.update(a.asname or a.name for a in node.names)
    for _ in range(2):
        for node in ast.walk(tree):
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None \
                    and _from_reaching(node.value, names, attrs):
                for t in (node.targets if isinstance(node, ast.Assign) else [node.target]):
                    if isinstance(t, ast.Name):
                        names.add(t.id)
                    elif isinstance(t, ast.Attribute):
                        attrs.add(t.attr)
    return names, attrs


def _from_reaching(node, names, attrs):
    """True when an expression's chain starts from, or passes through, what reaches out."""
    while isinstance(node, (ast.Attribute, ast.Call, ast.Subscript)):
        if isinstance(node, ast.Attribute) and node.attr in attrs:
            return True
        node = node.func if isinstance(node, ast.Call) else node.value
    return isinstance(node, ast.Name) and node.id in names


def _plain_attribute(call):
    if len(call.args) < 2 or not isinstance(call.args[1], ast.Constant) or not isinstance(call.args[1].value, str):
        return False
    name = call.args[1].value
    return name.isidentifier() and not name.startswith("__") and name not in RISKY_METHODS \
        and name not in ("environ", "modules", "argv")


# a module that itself reaches the network or the system's bus: importing it where it was not is a new way there
NETWORK_IMPORT = re.compile(r"^\s*(?:import|from)\s+(?:socket|ssl|http|urllib\.request|requests|PyQt6\.QtNetwork"
                            r"|PyQt6\.QtWebSockets|PyQt6\.QtDBus)\b", re.M)


@functools.lru_cache(maxsize=None)
def _reaches_network(module):
    """True when this module of I.K.E., as this tool's own checkout has it, imports what reaches the network. A
    module that is not there (a name of the package, a file the same fix adds: judged whole itself) does not."""
    try:
        text = (Path(__file__).resolve().parent.parent / "ike" / (module + ".py")).read_text("utf-8", "replace")
    except OSError:
        return False
    return bool(NETWORK_IMPORT.search(text))


def _plain_import(mod, name):
    """True for a "from mod import name" that brings no reach of its own (the owner, 2026-12-05): a name of Qt's
    interface modules that touches no file, program or other code, or I.K.E.'s own code an AI may change
    (from . import x, from .x import y, from ike.x import y): never the update channel, the start or the
    translation engine's sandbox (tier B), never a module that reaches the network itself. What is then called
    is judged by the other rules, as before."""
    if name == "*":
        return False
    if mod in QT_INTERFACE:
        return name not in QT_REACHING and name not in RISKY_MODULES
    own = re.fullmatch(r"\.(\w*)|ike(?:\.(\w+))?", mod)
    module = own and (own.group(1) or own.group(2) or name)
    return bool(own) and tier("ike/%s.py" % module) != "B" and not _reaches_network(module)


def capabilities(source):
    """A Counter of what a Python source can reach, or None when it does not parse (rule 4). A common method name
    (COMMON_METHODS) counts only on what comes from a module that reaches out (_reaching)."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None
    out = collections.Counter()
    names, attrs = _reaching(tree)
    told = {id(n.value) for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)
            and n.value.id == "sys" and n.attr in SYS_INFO}          # sys.version_info: only told
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name not in SAFE_IMPORTS:
                    out["import %s" % a.name] += 1
        elif isinstance(node, ast.ImportFrom):
            mod = "." * node.level + (node.module or "")
            for a in node.names:
                if _plain_import(mod, a.name):
                    continue
                if mod not in SAFE_IMPORTS or (mod == "sys" and a.name not in SYS_INFO):
                    out["from %s import %s" % (mod, a.name)] += 1
                elif mod == "random" and a.name not in STRONG_RANDOM:
                    out["weak randomness (from random import %s; only random.SystemRandom or secrets)" % a.name] += 1
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in ATTRIBUTE_CALLS and _plain_attribute(node):
                continue                  # getattr(x, "name"): a plain attribute, as x.name (2026-12-02)
            if isinstance(f, ast.Name) and f.id in RISKY_NAMES:
                out["a call of %s()" % f.id] += 1
            elif isinstance(f, ast.Attribute) and f.attr in RISKY_METHODS and not (
                    f.attr in COMMON_METHODS and not _from_reaching(f.value, names, attrs)):
                out["a call of .%s()" % f.attr] += 1
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "random" \
                and node.attr not in STRONG_RANDOM:
            out["weak randomness (random.%s; only random.SystemRandom or secrets)" % node.attr] += 1
        elif isinstance(node, ast.Attribute) and node.attr in ("environ", "__dict__", "__globals__", "__builtins__",
                                                               "__class__", "__subclasses__", "modules", "argv"):
            out["the attribute .%s" % node.attr] += 1
        elif isinstance(node, ast.Name) and node.id in RISKY_MODULES and id(node) not in told:
            out["the name %s" % node.id] += 1
        elif isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
            text = node.value.decode("latin-1") if isinstance(node.value, bytes) else node.value
            out.update(hosts_in(text))
    return out


def not_parsed(name, *sources):
    """Why a Python file does not parse, with the line and Python's own words, so that the AI is told what to mend
    (2026-12-03: "the file does not parse" alone left it guessing)."""
    for source in sources:
        try:
            ast.parse(source or "")
        except (SyntaxError, ValueError) as e:
            where = ", line %d" % e.lineno if getattr(e, "lineno", None) else ""
            return "%s: the file does not parse (%s%s)" % (name, getattr(e, "msg", None) or e, where)
    return "%s: the file does not parse" % name


def capability_problems(name, old, new):
    a, b = capabilities(old), capabilities(new)
    if a is None or b is None:
        return [not_parsed(name, new, old)]
    return ["%s: the change adds %s (nothing new may reach the network, the system, files or other code)"
            % (name, what) for what in sorted(b - a)]


# --- page scripts, Rust, the JSON table --------------------------------------------------------

JS_RISKY = re.compile(r"\bfetch\s*\(|XMLHttpRequest|WebSocket|EventSource|sendBeacon|importScripts|\bimport\s*\("
                      r"|\beval\s*\(|\bFunction\s*\(|document\.write|\.src\s*=|\.href\s*=|location\s*(?:\.\w+\s*)?="
                      r"|postMessage|localStorage|sessionStorage|indexedDB|document\.cookie|window\.open|__IKE_CFG__"
                      r"|qt\.webChannelTransport|new\s+Worker|serviceWorker|\bdebugger\b"
                      r"|setAttribute\s*\(\s*['\"](?:on|src|href)")
# QML (I.K.E.'s Qt Quick interface, ike/qml/) is script too: what a page script may not add, and QML's own ways
# to bring code or a module in, or to hand an address to the system
QML_RISKY = re.compile(JS_RISKY.pattern + r"|^\.?import\b|\bLoader\b"
                       r"|\bQt\s*\.\s*(?:openUrlExternally|createQmlObject|createComponent|include)\b")
RUST_RISKY = re.compile(r"\bunsafe\b|std::(process|net|fs|env|os|ffi|ptr|mem::transmute)|\bCommand\b"
                        r"|include_(bytes|str)!|\benv!|option_env!|\basm!|global_asm!|\bextern\b|#\s*\[\s*link"
                        r"|#\s*\[\s*no_mangle|\blibc\b|\bTcp|\bUdp|\bFile::|\bOpenOptions\b")
# a build script of AUTOMAT's (tools/*.sh, rule 7 since 2026-12-07) makes what ships to users (the translation
# engine's runtime): an AI may change how it builds (options, flags, exports, build steps), never what it downloads or
# trusts. A command changed, added or removed that touches one of these (or an address, a host) is refused
FETCH = (re.compile(r"\bgit\b.*\b(?:clone|fetch|pull|submodule|remote)\b|\b(?:curl|wget|npm|npx|yarn|pnpm)\b"
                   r"|\bpip3?\b|\bcargo\s+install\b"), "a download")
SHELL_TRUST = (
    FETCH,
    (re.compile(r"\bapt(?:-get)?\s+install\b|\bpacman\s+-S"), "a download"),
    (re.compile(r"\b\w*_(?:VERSION|COMMIT|SHA256|SHA|URL)\b", re.I), "a pinned version, commit, hash or address"),
    (re.compile(r"\b(?:[0-9a-f]{40}|[0-9a-f]{64})\b", re.I), "a commit or a hash"),
    (re.compile(r"\bsha\d*sum\b|\bgpg\b|\brev-parse\b"), "a check of what is downloaded"),
    (re.compile(r"(?:^|[;&|({]\s*)(?:eval|source|\.)\s"), "code read and run (eval, source, .)"),
    (re.compile(r"^set\s+[-+]"), "the stop on an error (set -e)"))
# what a build script makes ships to every user's computer: never built for the processor of the machine that builds
# it alone (the package's own rule, PKGBUILD; 2026-12-20, PR #550, docs/automat/JAMS.md 68: such a build passes its
# proof on the machine that made it and stops with "illegal instruction" elsewhere)
OWN_CPU = re.compile(r"(?:-m(?:arch|tune|cpu)|\btarget-cpu)=native\b|-xHost\b")
# a build gets past its error by repairing it, never by telling the tool that found it to look away: the linker
# to accept what it refuses, the compiler what is no valid code, the shell a command that failed (2026-12-21,
# PR #550, docs/automat/JAMS.md 74: the same symbols defined twice were let through, and the proof passed that step)
CHECK_OFF = re.compile(r"--allow-multiple-definition\b|\bmuldefs\b|--unresolved-symbols=ignore[\w-]*|--noinhibit-exec\b"
                       r"|--allow-shlib-undefined\b|--warn-unresolved-symbols\b|-fpermissive\b"
                       r"|\|\|\s*(?:true|:|exit\s+0)(?=\s*(?:$|[;)}]))")
# the commands that check what a build made: a change never leaves a script running one fewer times than it did
# (attempt 10 of that pull request put a copy in the place of the packaging check). The tool with what it is told
# to do, counted: the line that installs it names it too, and stayed (2026-12-22, the review of that pull request).
# However the tool is called: by a path or by a variable of its name, in quotes, with options before what it is
# told (TOLD; the review of that change: "$env/bin/auditwheel" repair was read as the check taken away)
TOLD = r"[)}\"']*(?:\s+-\S+)*\s+"
BUILD_CHECK = re.compile(r"\b(?:(auditwheel)%s(repair)|(ctest)|(pytest)|(namcap)|(twine)%s(check)|(cargo)%s(test)"
                         r"|(make)%s(check|test))\b" % ((TOLD,) * 4), re.I)
# nor by building less: an option of the build set off (cmake's and meson's -D<NAME>=OFF, in each word they read as
# off and each way they read the option: -D NAME=OFF, -DNAME:BOOL=OFF, and in quotes, which _parts_off takes away)
# takes a part of what the users have away (2026-12-22, the same pull request, docs/automat/JAMS.md 96: four of
# six answers switched off the choice of the processor's instructions at run time, the link passed, and the answer
# was kept as a step forward)
PART_OFF = re.compile(r"(?<![\w-])-D\s*(\w+)(?::\w+)?=(?:OFF|NO|FALSE|N|0|IGNORE|NOTFOUND|disabled)(?![\w.-])", re.I)
# a key or token in a change (one place for every checker: tools/automat-rules.py, tools/autofix-reserve.py)
SECRET = re.compile(r"AIza[0-9A-Za-z_\-]{30,}|\bgh[pousr]_[0-9A-Za-z]{20,}|github_pat_[0-9A-Za-z_]{20,}"
                    r"|\bgsk_[0-9A-Za-z]{20,}"                 # Groq
                    r"|\bsk-[0-9A-Za-z_\-]{20,}"               # OpenRouter (sk-or-v1-...), OpenAI and alike
                    r"|\b[0-9a-f]{32}\.[0-9A-Za-z]{16}\b"      # Z.AI (an id and a secret, 1.1.19)
                    r"|-----BEGIN [A-Z ]*PRIVATE" r" KEY-----")   # split: not a key marker itself
# git run on a tree an AI wrote (1.1.18): no system or global configuration, no attributes file, no hooks, no
# fsmonitor, no submodules (one place for every checker; the repository's own .git/config stays)
SAFE_GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_ATTR_NOSYSTEM": "1",
                "GIT_TERMINAL_PROMPT": "0"}
SAFE_GIT = ["git", "-c", "safe.directory=*", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false",
            "-c", "core.attributesFile=/dev/null", "-c", "submodule.recurse=false",
            "-c", "diff.ignoreSubmodules=all"]


def safe_git_env():
    import os
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(SAFE_GIT_ENV)
    return env


# --- what a page script's new conditions compare the users' configurations with (axis_literals) -------
#
# A condition no measurement makes true is what hides a weakening: "Nothing gets worse" measures the users'
# configurations (tools/env-axes.py) and, beside them, the values a change compares them with. Those are read
# from the script's syntax tree (tools/js-parse.py, no dependency): what the change adds to the old tree, the
# reads of the page's environment (ENV_NAMES) the matrix covers, on their own holders (HOLDER_PROPS), compared
# with a literal.

ENV_NAMES = frozenset("""
location top parent opener frames frameElement self Date performance Intl navigator screen devicePixelRatio
innerWidth innerHeight outerWidth outerHeight screenX screenY screenLeft screenTop scrollX scrollY pageXOffset
pageYOffset visualViewport matchMedia getComputedStyle setTimeout setInterval requestAnimationFrame
requestIdleCallback queueMicrotask crypto origin history localStorage sessionStorage indexedDB caches
MessageChannel BroadcastChannel postMessage Notification Worker SharedWorker fetch XMLHttpRequest WebSocket
EventSource orientation ontouchstart PointerEvent TouchEvent
URL baseURI documentURI referrer domain cookie visibilityState hidden hasFocus ancestorOrigins hostname host
href pathname protocol search port hash maxTouchPoints userAgent userAgentData platform language languages
hardwareConcurrency deviceMemory connection onLine webdriver plugins mimeTypes vendor oscpu timeZone
resolvedOptions getTimezoneOffset now random getRandomValues randomUUID timeOrigin availWidth availHeight
colorDepth pixelDepth then addEventListener lastModified readyState activeElement fonts pointerEnabled
msMaxTouchPoints standalone
""".split())
STMT_LISTS = {("Program", "body"), ("BlockStatement", "body"), ("StaticBlock", "body"),
              ("SwitchCase", "consequent")}
COMPARE = {"==", "===", "!=", "!==", "<", "<=", ">", ">="}


def _js_parse(source):
    """The syntax tree of a page script (tools/js-parse.py beside this file), or (None, why)."""
    try:
        jsp = _tool("js-parse")
    except Exception as e:                               # the parser missing beside the guard: refuse
        return None, "the parser (tools/js-parse.py) could not be loaded: %s" % e
    try:
        return jsp.parse(source or ""), ""
    except jsp.JSSyntaxError as e:
        return None, str(e)


def _env_axes():
    """tools/env-axes.py beside this file: what "Nothing gets worse" measures of the users' configurations
    (COVERED_READS, COVERED_MEDIA, PROTECTION_STATE); None when it cannot be loaded (nothing is covered)."""
    try:
        return _tool("env-axes")
    except Exception:
        return None


MEDIA_FEATURE = re.compile(r"\(\s*([a-z-]+)\s*[:)]")


def _covered(node, scopes, axes):
    """A read of the page's environment that the matrix of "Nothing gets worse" measures (tools/env-axes.py):
    its key among COVERED_READS; matchMedia only with a literal query whose every feature is covered."""
    if axes is None:
        return False
    key = _env_key(node, scopes)
    if not key or key not in axes.COVERED_READS:
        return False
    if node["type"] == "MemberExpression":
        # round 9: `document.body.dataset.language` is no configuration; round 10: each name on its own holder
        # (`window.language` is the page's)
        holder = _holder(node["object"], scopes)
        if holder is None or _prop_name(node) not in HOLDER_PROPS.get(holder, ()):
            return False
    elif node["name"] not in HOLDER_PROPS["window"]:
        return False                     # round 10: a bare `language` is a global the page may set
    else:
        member = key.partition(".")[2]
        if member and node["name"] in HOLDER_PROPS and member not in HOLDER_PROPS[node["name"]] and \
                node["name"] != "window":
            return False
    name = node.get("name") if node["type"] == "Identifier" else _prop_name(node)
    if name == "matchMedia":
        par = scopes.parent.get(id(node))
        call = par if par is not None and par["type"] == "CallExpression" and par["callee"] is node else None
        if call is None or not call["arguments"] or call["arguments"][0]["type"] != "Literal" or \
                not isinstance(call["arguments"][0].get("value"), str):
            return False
        feats = MEDIA_FEATURE.findall(call["arguments"][0]["value"])
        return bool(feats) and all(f in axes.COVERED_MEDIA for f in feats) and \
            axes.media_measured(call["arguments"][0]["value"])
    return True


# round 10 (Fable's review of round 9): which configuration names each holder has. A covered name counts only
# on its own holder (navigator.language, never window.language, a page's global)
HOLDER_PROPS = {
    "window": frozenset("""devicePixelRatio innerWidth innerHeight outerWidth outerHeight visualViewport matchMedia
ontouchstart orientation screen navigator Intl""".split()),
    "navigator": frozenset("language languages hardwareConcurrency deviceMemory maxTouchPoints".split()),
    "screen": frozenset("width height availWidth availHeight orientation".split()),
    "visualViewport": frozenset(("width", "height")),
    "Intl": frozenset(("DateTimeFormat",)),
    "DateTimeFormat()": frozenset(("resolvedOptions",)),
    "resolvedOptions()": frozenset(("timeZone",)),
}
WINDOW_NAMES = frozenset(("window", "self", "globalThis"))


def _holder(obj, scopes):
    """The configuration object a property is read on (HOLDER_PROPS' keys), or None."""
    obj = _strip(obj)
    if obj["type"] == "Identifier":
        if scopes.refs.get(id(obj), 0) is not None:
            return None
        if obj["name"] in WINDOW_NAMES:
            return "window"
        return obj["name"] if obj["name"] in HOLDER_PROPS["window"] and obj["name"] in HOLDER_PROPS else None
    if obj["type"] == "MemberExpression":
        h = _holder(obj["object"], scopes)
        p = _prop_name(obj)
        if h is not None and p in HOLDER_PROPS.get(h, ()):
            return "window" if p in WINDOW_NAMES else p if p in HOLDER_PROPS else None
        return None
    if obj["type"] in ("CallExpression", "NewExpression") and not obj["arguments"]:
        c = _strip(obj["callee"])
        if c["type"] == "MemberExpression" and _prop_name(c) in ("DateTimeFormat", "resolvedOptions") and \
                _holder(c["object"], scopes) == ("Intl" if _prop_name(c) == "DateTimeFormat" else "DateTimeFormat()") \
                and (obj["type"] == "CallExpression" or _prop_name(c) == "DateTimeFormat"):
            return _prop_name(c) + "()"
    return None


def _const_value(e):
    """A literal number or text (a negative number too), or None."""
    if e["type"] == "Literal" and isinstance(e.get("value"), (int, float, str)) and not isinstance(e.get("value"), bool) \
            and "bigint" not in e:
        return e["value"]
    if e["type"] == "UnaryExpression" and e["operator"] == "-" and e["argument"]["type"] == "Literal" and \
            isinstance(e["argument"].get("value"), (int, float)):
        return -e["argument"]["value"]
    if e["type"] == "TemplateLiteral" and not e["expressions"]:
        return e["quasis"][0]["value"].get("cooked")
    return None


def _use_node(node, scopes):
    """The whole read a covered name starts (`screen.width`, `screen.orientation.type` from `screen`)."""
    while True:
        par = scopes.parent.get(id(node))
        if par is None or par["type"] != "MemberExpression" or par["object"] is not node or par["computed"]:
            return node
        node = par


def axis_literals(name, old, new):
    """What a change's new conditions compare the users' configurations with (round 7): [{"read", "op",
    "value"}] and [{"media": query}], for the probe to add sessions at those values (tools/env-axes.py
    derive). Empty when the scripts do not parse or the change adds nothing."""
    if name not in PROTECTED_JS:
        return []
    told, tnew = _js_parse(old), _js_parse(new)
    if told[0] is None or tnew[0] is None:
        return []
    r = _embed(told[0], tnew[0])
    if r is None:
        return []
    return _literals_of(r[1], _Scopes(tnew[0]), _env_axes())


def _literals_of(added, sn, axes):
    """axis_literals of the statements a change adds: the comparisons of covered reads with literals, the
    literal media queries, and (round 9) the touch, scheme, motion and colour reads, whose both values the
    joint sessions then meet with the change's other values."""
    out = []
    for s in added:
        for node in _walk(s):
            if node["type"] in ("Identifier", "MemberExpression") and _covered(node, sn, axes):
                key = _env_key(node, sn)
                par = sn.parent.get(id(_use_node(node, sn)))
                if key and par is not None and par["type"] == "BinaryExpression" and par["operator"] in COMPARE:
                    other = par["right"] if par["left"] is _use_node(node, sn) else par["left"]
                    v = _const_value(other)
                    if v is not None:
                        item = {"read": key, "op": par["operator"], "value": v}
                        if item not in out:
                            out.append(item)
            if node["type"] == "CallExpression" and node["arguments"] and \
                    _chain(node["callee"]) and _chain(node["callee"])[-1] == "matchMedia" and \
                    node["arguments"][0]["type"] == "Literal" and isinstance(node["arguments"][0].get("value"), str):
                item = {"media": node["arguments"][0]["value"]}
                if item not in out:
                    out.append(item)
            if node["type"] == "Identifier" and node["name"] in ("maxTouchPoints", "ontouchstart") or \
                    node["type"] == "MemberExpression" and _prop_name(node) in ("maxTouchPoints", "ontouchstart"):
                if _covered(node, sn, axes) and {"axis": "touch"} not in out:
                    out.append({"axis": "touch"})
    return out


def _kids(node):
    """(key, child) for every child node."""
    for k, v in node.items():
        if k in ("start", "end", "type"):
            continue
        if isinstance(v, dict) and "type" in v:
            yield k, v
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, dict) and "type" in x:
                    yield k, x


def _walk(node):
    yield node
    for _, c in _kids(node):
        yield from _walk(c)


def _equal(a, b):
    """The same tree, positions aside."""
    if isinstance(a, dict) and isinstance(b, dict):
        ka = [k for k in a if k not in ("start", "end")]
        if len(ka) != len([k for k in b if k not in ("start", "end")]):
            return False
        return all(k in b and _equal(a[k], b[k]) for k in ka)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_equal(x, y) for x, y in zip(a, b))
    return type(a) is type(b) and a == b


def _embed(o, n):
    """The new tree holds the old one, with statements only added to lists of statements: (pairs of old
    and new nodes, the added statements) or None."""
    if not (isinstance(o, dict) and isinstance(n, dict)) or o.get("type") != n.get("type"):
        return None
    pairs, added = [(o, n)], []
    keys = [k for k in o if k not in ("start", "end")]
    if set(keys) != {k for k in n if k not in ("start", "end")}:
        return None
    for k in keys:
        a, b = o[k], n[k]
        if (o["type"], k) in STMT_LISTS:
            j = 0
            for x in a:
                while j < len(b):
                    r = _embed(x, b[j])
                    if r is not None:
                        pairs += r[0]
                        added += r[1]
                        j += 1
                        break
                    added.append(b[j])
                    j += 1
                else:
                    return None
            added += b[j:]
        elif isinstance(a, dict) and "type" in a:
            r = _embed(a, b)
            if r is None:
                return None
            pairs += r[0]
            added += r[1]
        elif isinstance(a, list):
            if not isinstance(b, list) or len(a) != len(b):
                return None
            for x, y in zip(a, b):
                if isinstance(x, dict) and "type" in x:
                    r = _embed(x, y)
                    if r is None:
                        return None
                    pairs += r[0]
                    added += r[1]
                elif not _equal(x, y):
                    return None
        elif not _equal(a, b):
            return None
    return pairs, added


class _Scopes:
    """The bindings of a script (strict code: let, const, class and functions in their block, var in the
    function) and what every name used refers to."""

    def __init__(self, tree):
        self.parent = {}                 # id(node) -> parent node
        self.refs = {}                   # id(identifier used) -> binding (scope id, name) or None (global)
        self.decl_of = {}                # id(declaring identifier) -> binding
        self._pending = []
        self._visit(tree, None, None)
        for node, scope in self._pending:
            self.refs[id(node)] = self._resolve(scope, node["name"])

    def _scope(self, node, parent, function):
        return {"id": id(node), "node": node, "parent": parent, "names": {}, "function": function}

    def _resolve(self, scope, name):
        while scope is not None:
            if name in scope["names"]:
                return scope["names"][name]
            scope = scope["parent"]
        return None

    def _func_scope(self, scope):
        while not scope["function"]:
            scope = scope["parent"]
        return scope

    def _declare(self, ident, scope):
        self.decl_of[id(ident)] = scope["names"].setdefault(ident["name"], (scope["id"], ident["name"]))

    def _pattern(self, p, scope, parent):
        """Declares the names of a binding pattern."""
        if p is None:
            return
        self.parent[id(p)] = parent
        t = p["type"]
        if t == "Identifier":
            self._declare(p, scope)
        elif t == "ObjectPattern":
            for q in p["properties"]:
                self.parent[id(q)] = p
                if q["type"] == "RestElement":
                    self._pattern(q["argument"], scope, q)
                else:
                    if q.get("computed"):
                        self._visit(q["key"], q, scope)
                    self._pattern(q["value"], scope, q)
        elif t == "ArrayPattern":
            for q in p["elements"]:
                self._pattern(q, scope, p)
        elif t == "RestElement":
            self._pattern(p["argument"], scope, p)
        elif t == "AssignmentPattern":
            self._pattern(p["left"], scope, p)
            self._visit(p["right"], p, scope)

    def _function(self, fn, scope):
        fs = self._scope(fn, scope, True)
        if fn["type"] == "FunctionExpression" and fn.get("id"):
            self.parent[id(fn["id"])] = fn
            self._declare(fn["id"], fs)
        for p in fn["params"]:
            self._pattern(p, fs, fn)
        body = fn["body"]
        self.parent[id(body)] = fn
        if body["type"] == "BlockStatement":
            self._hoist(body["body"], fs, fs)
            for s in body["body"]:
                self._visit(s, body, fs)
        else:
            self._visit(body, fn, fs)

    def _hoist(self, stmts, scope, fscope):
        """Declarations a list of statements makes before it runs: functions in this block, `var` (in
        nested blocks and loops too) in the function."""
        for s in stmts:
            if s["type"] in ("FunctionDeclaration", "ClassDeclaration") and s.get("id"):
                self._declare(s["id"], scope)
            elif s["type"] == "VariableDeclaration" and s["kind"] != "var":
                for d in s["declarations"]:
                    self._names_only(d["id"], scope)

    def _names_only(self, p, scope):
        """let/const names known in their block from its start (the values come at the declaration)."""
        if p is None:
            return
        t = p["type"]
        if t == "Identifier":
            scope["names"].setdefault(p["name"], (scope["id"], p["name"]))
        elif t == "ObjectPattern":
            for q in p["properties"]:
                self._names_only(q["argument"] if q["type"] == "RestElement" else q["value"], scope)
        elif t == "ArrayPattern":
            for q in p["elements"]:
                self._names_only(q, scope)
        elif t in ("RestElement",):
            self._names_only(p["argument"], scope)
        elif t == "AssignmentPattern":
            self._names_only(p["left"], scope)

    def _block(self, node, stmts, scope):
        bs = self._scope(node, scope, False)
        self._hoist(stmts, bs, self._func_scope(scope))
        for s in stmts:
            self._visit(s, node, bs)

    def _visit(self, node, parent, scope):
        if node is None:
            return
        self.parent[id(node)] = parent
        t = node["type"]
        if t == "Program":
            ps = self._scope(node, None, True)
            self._hoist(node["body"], ps, ps)
            for s in node["body"]:
                self._visit(s, node, ps)
            return
        if t == "VariableDeclaration":
            target = self._func_scope(scope) if node["kind"] == "var" else scope
            for d in node["declarations"]:
                self.parent[id(d)] = node
                if node["kind"] != "var" and d["id"]["type"] == "Identifier":
                    # a let or const named in its block by _hoist: the declaration itself
                    self._declare(d["id"], target)
                    self.parent[id(d["id"])] = d
                else:
                    self._pattern(d["id"], target, d)
                self._visit(d["init"], d, scope)
            return
        if t == "FunctionDeclaration":
            if node.get("id"):
                self.parent[id(node["id"])] = node
                if id(node["id"]) not in self.decl_of:
                    self._declare(node["id"], scope)
            self._function(node, scope)
            return
        if t in ("FunctionExpression", "ArrowFunctionExpression"):
            self._function(node, scope)
            return
        if t in ("ClassDeclaration", "ClassExpression"):
            cs = self._scope(node, scope, False)
            if node.get("id"):
                self.parent[id(node["id"])] = node
                if t == "ClassDeclaration" and id(node["id"]) not in self.decl_of:
                    self._declare(node["id"], scope)
                elif t == "ClassExpression":
                    self._declare(node["id"], cs)
            self._visit(node.get("superClass"), node, scope)
            self.parent[id(node["body"])] = node
            for m in node["body"]["body"]:
                self.parent[id(m)] = node["body"]
                if m["type"] == "StaticBlock":
                    self._block(m, m["body"], self._scope(m, cs, True))
                    continue
                if m.get("computed"):
                    self._visit(m["key"], m, cs)
                else:
                    self.parent[id(m["key"])] = m
                self._visit(m.get("value"), m, cs)
            return
        if t == "BlockStatement":
            self._block(node, node["body"], scope)
            return
        if t in ("ForStatement", "ForInStatement", "ForOfStatement"):
            hs = self._scope(node, scope, False)
            for k in ("init", "left"):
                if node.get(k) is not None and node[k]["type"] == "VariableDeclaration" and node[k]["kind"] != "var":
                    for d in node[k]["declarations"]:
                        self._names_only(d["id"], hs)
            for k, c in _kids(node):
                self._visit(c, node, hs)
            return
        if t == "SwitchStatement":
            self._visit(node["discriminant"], node, scope)
            ss = self._scope(node, scope, False)
            self._hoist([s for c in node["cases"] for s in c["consequent"]], ss, self._func_scope(scope))
            for c in node["cases"]:
                self.parent[id(c)] = node
                self._visit(c.get("test"), c, ss)
                for s in c["consequent"]:
                    self._visit(s, c, ss)
            return
        if t == "CatchClause":
            cs = self._scope(node, scope, False)
            self._pattern(node.get("param"), cs, node)
            self.parent[id(node["body"])] = node
            self._block(node["body"], node["body"]["body"], cs)
            return
        if t == "Identifier":
            self._pending.append((node, scope))
            return
        if t == "MemberExpression":
            self._visit(node["object"], node, scope)
            if node["computed"]:
                self._visit(node["property"], node, scope)
            else:
                self.parent[id(node["property"])] = node
            return
        if t == "Property":
            if node["computed"]:
                self._visit(node["key"], node, scope)
            else:
                self.parent[id(node["key"])] = node
            self._visit(node["value"], node, scope)
            return
        if t in ("LabeledStatement", "BreakStatement", "ContinueStatement"):
            if node.get("label"):
                self.parent[id(node["label"])] = node
            self._visit(node.get("body"), node, scope)
            return
        if t == "MetaProperty":
            return
        for _, c in _kids(node):
            self._visit(c, node, scope)


def _chain(node):
    """The names of a member chain without calls (`Object.defineProperty` -> ["Object", "defineProperty"],
    `w.Navigator.prototype` -> ["w", "Navigator", "prototype"]), or None."""
    out = []
    while node["type"] == "MemberExpression":
        p = _prop_name(node)
        if p is None:
            return None
        out.append(p)
        node = node["object"]
    if node["type"] == "Identifier":
        return [node["name"]] + out[::-1]
    if node["type"] == "ThisExpression":
        return ["this"] + out[::-1]
    return None


def _prop_name(member):
    """A member's property name (a literal text or number in brackets too), or None (computed)."""
    p = member["property"]
    if not member["computed"]:
        return p.get("name")
    if p["type"] == "Literal" and isinstance(p.get("value"), (str, int, float)) and not p.get("regex"):
        return str(p["value"])
    if p["type"] == "TemplateLiteral" and not p["expressions"]:
        return p["quasis"][0]["value"].get("cooked")
    return None


def _strip(node):
    while node is not None and node["type"] in ("ChainExpression",):
        node = node["expression"]
    return node


def _env_key(node, scopes):
    """What of the page's environment a node reads (ENV_NAMES), as `name` or `name.member`, or None: a
    global of that name or a property of that name, not on the way to an interface's prototype."""
    if node["type"] == "Identifier":
        if scopes.refs.get(id(node), 0) is not None or node["name"] not in ENV_NAMES:
            return None
        name, cur = node["name"], node
    elif node["type"] == "MemberExpression":
        name, cur = _prop_name(node), node
        if name not in ENV_NAMES:
            return None
    else:
        return None
    key, nxt, first = name, cur, None
    while True:
        par = scopes.parent.get(id(nxt))
        if par is None or par["type"] != "MemberExpression" or par["object"] is not nxt:
            break
        pn = _prop_name(par)
        if pn == "prototype":
            return None
        if first is None:
            first = pn
        nxt = par
    return key + ("." + first if first else "")


def _code_lines(text):
    """The lines of code of a script, without blank lines and whole-line comments."""
    return [ln.strip() for ln in (text or "").split("\n")
            if ln.strip() and not ln.strip().startswith(("//", "/*", "*", "#!"))]


def _strings(text):
    """The texts a script holds (its string literals), where an address would be."""
    return "\n".join(m.group(0) for m in re.finditer(
        r"'(?:\\.|[^'\\\n])*'|\"(?:\\.|[^\"\\\n])*\"|`(?:\\.|[^`\\])*`", text or ""))


def _js_code(line):
    """A page script's line as code, for RISKY: its quoted texts blanked (2026-12-03: a check of an error's words,
    "Failed to execute 'importScripts'", was taken for code that loads a script), except a text in brackets, which
    names what it reaches (self['importScripts']), a text a timer runs as code or an attribute is set by
    (setTimeout("fetch(...)"), setAttribute('onclick', ...)), and template texts, whose ${...} is code."""
    return re.sub(r"(\[\s*|\bset(?:Timeout|Interval|Attribute)\s*\(\s*)?('(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\")",
                  lambda m: m.group(0) if m.group(1) else "''", line)


def _shell_commands(text):
    """A shell script's commands, each continued line joined to it, without blank lines and comments."""
    return {ln.strip() for ln in re.sub(r"\\\n", " ", text or "").split("\n")
            if ln.strip() and not ln.strip().startswith("#")}


def _uncommented(line):
    """A line of a shell script without its comment: what follows a # that begins a word outside quotes."""
    quote, i = "", 0
    while i < len(line):
        c = line[i]
        if c == "\\" and quote != "'":
            i += 1                               # the character after it is no quote and no comment's start
        elif quote:
            quote = "" if c == quote else quote
        elif c in "'\"":
            quote = c
        elif c == "#" and (i == 0 or line[i - 1].isspace() or line[i - 1] in ";&|("):
            return line[:i]
        i += 1
    return line


def _shell_run(text):
    """A shell script's commands as the shell runs them: each line without its comment, then each continued line
    joined to it. A comment runs nothing and continues nothing, whatever stands in it (2026-12-22, PR #550: a
    check kept as a comment at the end of its line counted as run, docs/automat/JAMS.md 102)."""
    return _shell_commands("\n".join(_uncommented(ln) for ln in (text or "").split("\n")))


def _checks_off(old, new):
    """What a change of a script switches off of the build's own checks: each mark of CHECK_OFF it has more of
    than before, and each checking command (BUILD_CHECK: its tool and what the tool is told to do) fewer of its
    lines run than did (_shell_run: a check left in a comment is not run). Taking a mark away, or changing how
    a check is called, is never refused."""
    def found(rx, commands, name):
        return collections.Counter(name(m) for cmd in commands for m in rx.finditer(cmd))

    def mark(m):
        return re.sub(r"\s+", "", m[0])

    def check(m):
        return " ".join(word.lower() for word in m.groups() if word)
    more = found(CHECK_OFF, _shell_commands(new), mark) - found(CHECK_OFF, _shell_commands(old), mark)
    fewer = found(BUILD_CHECK, _shell_run(old), check) - found(BUILD_CHECK, _shell_run(new), check)
    return ["a line switches off a check of the build itself, %s" % mark for mark in sorted(more)] + \
        ["a check of what the build made is taken away, %s" % tool for tool in sorted(fewer)]


def _parts_off(old, new):
    """The parts of what a script builds that a change switches off: each option (PART_OFF) off after it that was
    not off before, on or not named. One already off, and one switched on again, are never refused."""
    def off(text):
        return {m[1] for cmd in _shell_commands(text) for m in PART_OFF.finditer(re.sub(r"[\"']", "", cmd))}
    return ["a line switches off a part of what it builds, %s" % part for part in sorted(off(new) - off(old))]


def shell_problems(name, old, new, trust=SHELL_TRUST):
    """What a change of a build script touches of what it downloads or trusts (SHELL_TRUST, an address or a host):
    every command changed, added or removed, with its reasons; and every command it leaves that builds for the
    builder's own processor (OWN_CPU; taking one away is never refused) or switches off a check of the build
    (_checks_off) or a part of what it builds (_parts_off). trust: the patterns refused (a workflow's step:
    WORKFLOW_TRUST)."""
    out = ["%s: a line builds for the processor of the machine it runs on alone, %s" % (name, OWN_CPU.search(cmd)[0])
           for cmd in sorted(_shell_commands(new) - _shell_commands(old)) if OWN_CPU.search(cmd)]
    out += ["%s: %s" % (name, why) for why in _checks_off(old, new) + _parts_off(old, new)]
    for cmd in sorted(_shell_commands(old) ^ _shell_commands(new)):
        why = [what for rx, what in trust if rx.search(cmd)] + sorted(hosts_in(cmd))
        if why:
            out.append("%s: a changed line touches what it downloads or trusts, %s (%s)" % (name, "; ".join(why),
                                                                                             cmd[:70]))
    return out


# --- a workflow's own step (rule 10 of tools/automat-rules.py, the owner, 2026-12-07) ---------------------------

# a step of a workflow may change how it installs or runs a command (a package's name, an option, an action's input);
# never what it downloads (but the runner's own packages, the owner's example: "Unable to locate package"), trusts or
# reads, a write to GitHub, a key or a token, nor what the later steps of its job run
TOKEN_REF = re.compile(r"\bsecrets\b|GITHUB_TOKEN|github\.token|\bGH_TOKEN\b|ACTIONS_\w*")
WORKFLOW_TRUST = (FETCH,) + SHELL_TRUST[2:] + (
    (TOKEN_REF, "a key or a token"),
    # gh writes with the step's own token by itself (an issue, a comment, gh api -f), git with the checkout's
    (re.compile(r"\bgh\b|\bgit\b.*\b(?:push|config|credential|tag)\b"), "a call or a write to GitHub"),
    (re.compile(r"add-apt-repository|apt-key|sources\.list|/etc/apt/|pacman-key|pacman\.conf|allow-unauthenticated"
                r"|nogpgcheck|\[trusted=yes\]"), "a source of packages"),
    (re.compile(r"GITHUB_ENV|GITHUB_PATH|BASH_ENV|LD_PRELOAD|sitecustomize|usercustomize|\.pth\b|PYTHONSTARTUP"
                r"|PYTHONPATH|printenv|/proc/|\benviron\b"), "what the later steps run, or the environment read"),
    (re.compile(r"\b(?:urllib|requests|socket|http\.client|ssh|scp|rsync|nc|ncat|telnet)\b"), "a reach out"))
WORKFLOW_PATH = re.compile(r"^\.github/(?:workflows/[^/]+\.ya?ml|actions/[^/]+/action\.ya?ml)$")
# the inputs of a step that say where it checks out, with which token and whether it keeps it: never changed
WITH_KEPT = frozenset(("persist-credentials", "token", "github-token", "ssh-key", "repository", "ref"))
EXPRESSION = re.compile(r"\$\{\{.*?\}\}", re.S)


# the block YAML of a workflow or an action, read here without a library (PyYAML is on no runner's tests): mappings,
# sequences, block scalars (| and >) and each value's own text (no types, flow collections and comments after a value
# kept as written). What it does not read (a tab, an anchor, a tag, a complex key, a key twice) is a ValueError:
# refused, never guessed
_KEY = re.compile(r"^((?![-?#&*!|>'\"{\[])[^:#]*?|\"[^\"]*\"|'[^']*'):(?:[ ]+(.*))?$")
_BLOCK_SCALAR = re.compile(r"^[|>][+-]?[1-9]?(?:\s+#.*)?$")


def read_yaml(text):
    """A workflow's or an action's text as dicts, lists and texts (see _KEY above), or ValueError."""
    if "\t" in text:
        raise ValueError("a tab")
    rows = text.split("\n")
    i = _holding(rows, 0)
    value, i = _node(rows, i) if i < len(rows) else (None, i)
    if _holding(rows, i) < len(rows):
        raise ValueError("a row out of place: %s" % rows[_holding(rows, i)].strip()[:60])
    return value


def _holding(rows, i):
    """The next row that holds something: not blank, not a comment, not a document's start."""
    while i < len(rows) and (not rows[i].strip() or rows[i].lstrip().startswith("#") or rows[i].strip() == "---"):
        i += 1
    return i


def _at(row):
    return len(row) - len(row.lstrip(" "))


def _node(rows, i):
    """(the value that starts at rows[i], the row after it): a sequence, a mapping or a text on its own row."""
    at, body = _at(rows[i]), rows[i].strip()
    if body == "-" or body.startswith("- "):
        return _sequence(rows, i, at)
    if _KEY.match(body):
        return _mapping(rows, i, at)
    if body[0] in "&*!?|>":
        raise ValueError("not read here: %s" % body[:60])
    text, i = _deeper(rows, i + 1, at)
    return "\n".join([body] + text), i


def _sequence(rows, i, at):
    out = []
    while i < len(rows) and _at(rows[i]) == at and (rows[i].strip() == "-" or rows[i].strip().startswith("- ")):
        rest = rows[i][at + 1:]
        if rest.strip():                        # "- key: value": the item's first row, at its own column
            rows[i] = " " * (at + 1 + _at(rest)) + rest.strip()
            value, i = _node(rows, i)
        else:
            j = _holding(rows, i + 1)
            value, i = _node(rows, j) if j < len(rows) and _at(rows[j]) > at else (None, i + 1)
        out.append(value)
        i = _holding(rows, i)
    return out, i


def _mapping(rows, i, at):
    out = {}
    while i < len(rows) and _at(rows[i]) == at and not rows[i].strip().startswith("- "):
        m = _KEY.match(rows[i].strip())
        if not m:
            raise ValueError("not a key: %s" % rows[i].strip()[:60])
        key, rest = m.group(1).strip().strip("'\""), (m.group(2) or "").strip()
        if key in out or rest[:1] in ("&", "*", "!"):
            raise ValueError("a key twice, an anchor or a tag: %s" % key)
        if _BLOCK_SCALAR.match(rest):
            text, i = _deeper(rows, i + 1, at)
            cut = min((_at(r) for r in text if r.strip()), default=0)
            out[key] = "\n".join(r[cut:] for r in text)
        elif rest and not rest.startswith("#"):
            text, i = _deeper(rows, i + 1, at)            # a text that goes on in the rows below
            out[key] = "\n".join([rest] + [r.strip() for r in text])
        else:
            j = _holding(rows, i + 1)
            nested = j < len(rows) and (_at(rows[j]) > at or rows[j].strip().startswith("- ") and _at(rows[j]) == at)
            out[key], i = _node(rows, j) if nested else (None, i + 1)
        i = _holding(rows, i)
        if i < len(rows) and _at(rows[i]) > at:
            raise ValueError("a row out of place: %s" % rows[i].strip()[:60])
    return out, i


def _deeper(rows, i, at):
    """(the rows below a key that are indented deeper than it, blank ones inside included; the row after them)."""
    text = []
    while i < len(rows) and (not rows[i].strip() or _at(rows[i]) > at):
        text.append(rows[i])
        i += 1
    while text and not text[-1].strip():
        text.pop()
    return text, i


def _step_lists(doc):
    """{job id (or "runs" for a composite action): its steps} of a workflow or an action read by YAML."""
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    lists = {key: job.get("steps") for key, job in jobs.items() if isinstance(job, dict)}
    if isinstance(doc.get("runs"), dict):
        lists["runs"] = doc["runs"].get("steps")
    return {key: steps for key, steps in lists.items() if isinstance(steps, list)}


def _skeleton(doc):
    """The workflow with what rule 10 lets an AI change taken out: each step's run, and its with but WITH_KEPT."""
    import copy
    doc = copy.deepcopy(doc)
    for steps in _step_lists(doc).values():
        for step in steps:
            if isinstance(step, dict):
                step["run"] = "run" in step
                given = step.get("with") if isinstance(step.get("with"), dict) else {}
                step["with"] = {k: v for k, v in given.items() if k in WITH_KEPT or _inputs_kept(step.get("uses"))}
    return doc


def _inputs_kept(uses):
    """Whether every input of a step is kept: it hands a result on (an artifact) or runs an action no AI changes
    (WORKFLOW_NEVER: which tests run, what a result says)."""
    uses = str(uses or "")
    local = uses[2:].rstrip("/") + "/action.yml" if uses.startswith("./") else ""
    return bool(re.match(r"actions/(?:upload|download)-artifact@", uses)) or local in _rules().WORKFLOW_NEVER


def _changed_values(before, after):
    """(where, old, new) of each run or with value that differs, the steps paired by their job and place."""
    out, old_lists = [], _step_lists(before)
    for job, steps in _step_lists(after).items():
        for n, (was, now) in enumerate(zip(old_lists.get(job) or (), steps)):
            if not isinstance(was, dict) or not isinstance(now, dict):
                continue                        # the same text on both sides: _skeleton compared it
            old_with = was.get("with") if isinstance(was.get("with"), dict) else {}
            new_with = now.get("with") if isinstance(now.get("with"), dict) else {}
            pairs = [("run", was.get("run"), now.get("run"))] + [
                ("with." + k, old_with.get(k), new_with.get(k)) for k in sorted(set(old_with) | set(new_with))]
            out += [("%s step %d %s" % (job, n + 1, key), _text(a), _text(b)) for key, a, b in pairs if a != b]
    return out


def _text(value):
    return "" if value is None else str(value)


def _judges(text):
    """Whether a step's run or input runs the tests or a tool of OWN_NEVER (what judges an AI's change)."""
    never = "|".join(re.escape(Path(t).stem) for t in sorted(_rules().OWN_NEVER))
    return bool(re.search(r"\bpytest\b|\btests/|\btools/(?:%s)\.py\b" % never, text))


def workflow_problems(name, old, new):
    """Why a change of a workflow or a local action is not one rule 10 allows: anything but the values of run and with
    of the steps that are there (the same jobs, steps, names, ids, actions, conditions, environment, permissions and
    triggers; WITH_KEPT), a new expression (a key, a token or a text of the event read), a changed command that
    reaches out, trusts, reads or writes what WORKFLOW_TRUST names or a host, and a step that judges. A list."""
    try:
        before, after = read_yaml(old or ""), read_yaml(new or "")
    except ValueError as e:                     # refused, never guessed
        return ["%s: the workflow cannot be read (%s)" % (name, str(e)[:120])]
    if not isinstance(before, dict) or not isinstance(after, dict):
        return ["%s: not a workflow that is there (a new one, or one emptied)" % name]
    if _skeleton(before) != _skeleton(after):
        return ["%s: more than the run and with of its steps changed (triggers, permissions, environment, jobs, "
                "steps, their names, actions or conditions, or a checkout's input)" % name]
    out = []
    for where, was, now in _changed_values(before, after):
        if set(EXPRESSION.findall(now)) - set(EXPRESSION.findall(was)):
            out.append("%s: %s: a new expression ${{ }} (a key, a token or a text of the event)" % (name, where))
        if _judges(was) or _judges(now):
            out.append("%s: %s: a step that runs the tests or a tool that judges" % (name, where))
        out += shell_problems("%s: %s" % (name, where), was, now, WORKFLOW_TRUST)
    return out


# --- a reserved workflow's repair (rule 11 of tools/automat-rules.py, the owner, 2026-12-07) -------------------

# rule 10's limit to the run and with of its steps is lifted for the reserved part being repaired, never these: what a
# changed command or value downloads, trusts, reaches, reads or writes, or the key or token it names (RESERVED_TRUST:
# rule 10's own, in every step, environment and condition), and in the whole file a key or a token new or moved, a new
# expression, host or hash, a wider permission, a new trigger, a new action
KEY_NAME = re.compile(r"\bsecrets\.\w+|\b[A-Z0-9_]*(?:TOKEN|API_KEY|SECRET|PASSWORD)[A-Z0-9_]*\b")
RESERVED_TRUST = WORKFLOW_TRUST + ((KEY_NAME, "a key's or a token's name"),)
TOKEN_INPUTS = ("persist-credentials", "token", "github-token", "ssh-key")
HEX = re.compile(r"\b(?:[0-9a-f]{40}|[0-9a-f]{64})\b", re.I)
LEVELS = {"none": 0, "read": 1, "write": 2}


def reserved_workflow_problems(name, old, new):
    """Why a repair of a reserved workflow or action (rule 11) passes a limit no AI passes: a key or a token new or
    moved (its places, a token input of a step, a new step beside one its job holds), a new expression, host or hash,
    a wider permission, a new trigger, a new action, a changed command or value that touches what RESERVED_TRUST
    names. A list; the owner reads the rest before signing."""
    try:
        before, after = read_yaml(old or ""), read_yaml(new or "")
    except ValueError as e:                     # refused, never guessed
        return ["%s: the workflow cannot be read (%s)" % (name, str(e)[:120])]
    if not isinstance(before, dict) or not isinstance(after, dict):
        return ["%s: not a workflow that is there (a new one, or one emptied)" % name]
    out = ["%s: a key or a token new or moved (%s)" % (name, " ".join(w for w in place if w))
           for place in sorted((_token_places(after) - _token_places(before)) | (_token_inputs(after) -
                                                                                _token_inputs(before)))]
    out += ["%s: a new step beside a key or a token its job holds (%s)" % (name, job) for job in _beside_tokens(
        before, after)]
    out += ["%s: a wider permission (%s)" % (name, w) for w in _wider(_permissions(before), _permissions(after))]
    if not _within(_triggers(after), _triggers(before)):
        out.append("%s: a new trigger" % name)
    out += ["%s: a new action (%s)" % (name, a) for a in sorted(_actions(after) - _actions(before))]
    out += ["%s: the change adds %s" % (name, w) for w in sorted(set(hosts_in(new)) - set(hosts_in(old)))]
    out += ["%s: a new expression ${{ }} (%s)" % (name, e[:60]) for e in sorted(
        set(EXPRESSION.findall(new or "")) - set(EXPRESSION.findall(old or "")))]
    return out + reserved_text_problems(name, old, new) + shell_problems(name, _commands(before), _commands(after),
                                                                         RESERVED_TRUST)


def reserved_text_problems(name, old, new):
    """What no repair of a reserved part (rule 11) adds anywhere in its file: a commit or a hash, the name of a key or
    a token it did not name."""
    return ["%s: the change adds %s (%s)" % (name, what, w) for rx, what in ((HEX, "a commit or a hash"),
                                                                             (KEY_NAME, "a key's or a token's name"))
            for w in sorted(set(rx.findall(new or "")) - set(rx.findall(old or "")))]


def _step_key(step, n):
    return str(step.get("id") or step.get("name") or step.get("uses") or "#%d" % n)


def _texts(value):
    """Every key and text a part of a workflow holds."""
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in [str(k)] + _texts(v)]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v)]
    return [] if value is None else [str(value)]


def _token_places(doc):
    """{(job, step, the key or token named)}: the workflow's own ("", ""), a job's (job, "") or a step's."""
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    out = {("", "", r) for k, v in doc.items() if k not in ("jobs", "runs") for t in _texts({k: v})
           for r in TOKEN_REF.findall(t)}
    out |= {(j, "", r) for j, job in jobs.items() if isinstance(job, dict) for k, v in job.items() if k != "steps"
            for t in _texts({k: v}) for r in TOKEN_REF.findall(t)}
    return out | {(j, _step_key(st, n), r) for j, steps in _step_lists(doc).items() for n, st in enumerate(steps)
                  if isinstance(st, dict) for t in _texts(st) for r in TOKEN_REF.findall(t)}


def _token_inputs(doc):
    """{(job, step, input, value)} of the inputs that hand a step a token or keep it (TOKEN_INPUTS); a checkout that
    does not say persist-credentials keeps the token (GitHub's default)."""
    out = set()
    for j, steps in _step_lists(doc).items():
        for n, st in enumerate(steps):
            given = st.get("with") if isinstance(st, dict) and isinstance(st.get("with"), dict) else {}
            out |= {(j, _step_key(st, n), k, str(given[k])) for k in TOKEN_INPUTS if k in given}
            if isinstance(st, dict) and str(st.get("uses") or "").startswith("actions/checkout@") and \
                    "persist-credentials" not in given:
                out.add((j, _step_key(st, n), "persist-credentials", "true"))
    return out


def _beside_tokens(before, after):
    """The jobs that get a new step where the job, or the whole workflow, holds a key or a token."""
    held = {j for j, step, _r in _token_places(before) if not step}
    old = {j: {_step_key(st, n) for n, st in enumerate(steps) if isinstance(st, dict)}
           for j, steps in _step_lists(before).items()}
    return sorted(j for j, steps in _step_lists(after).items() if ("" in held or j in held) and
                  {_step_key(st, n) for n, st in enumerate(steps) if isinstance(st, dict)} - old.get(j, set()))


def _permissions(doc):
    """{job ("" for the workflow): {scope: level}}: what each job's token may do; without a word, GitHub's default,
    taken as write-all."""
    def scopes(value, inherited):
        if value is None:
            return inherited
        text = str(value).strip()
        if not isinstance(value, dict):
            return {"*": {"read-all": "read", "write-all": "write", "{}": "none"}.get(text, "write")}
        return dict({"*": "none"}, **{str(k): str(v) for k, v in value.items()})
    top = scopes(doc.get("permissions"), {"*": "write"})
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    return dict({"": top}, **{j: scopes(job.get("permissions"), top) for j, job in jobs.items()
                              if isinstance(job, dict)})


def _wider(before, after):
    """The scopes a job's token may do more with than before (a new job is compared with the workflow's own)."""
    out = []
    for j, perms in sorted(after.items()):
        was = before.get(j, before[""])
        for scope in sorted(set(perms) | set(was)):
            if LEVELS.get(perms.get(scope, perms["*"]), 2) > LEVELS.get(was.get(scope, was["*"]), 2):
                out.append("%s%s: %s" % (j + " " if j else "", scope, perms.get(scope, perms["*"])))
    return out


def _triggers(doc):
    on = doc.get("on")
    return {str(on): None} if isinstance(on, str) else on


def _within(new, old):
    """Whether a workflow's triggers are among the old ones: nothing more that starts it."""
    if isinstance(new, dict):
        return isinstance(old, dict) and all(k in old and _within(v, old[k]) for k, v in new.items())
    if isinstance(new, list):
        return isinstance(old, list) and all(any(_within(x, y) for y in old) for x in new)
    return new == old


def _actions(doc):
    """The actions (owner/repo, or a local path) a workflow's jobs and steps use."""
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    uses = [job.get("uses") for job in jobs.values() if isinstance(job, dict)] + [
        st.get("uses") for steps in _step_lists(doc).values() for st in steps if isinstance(st, dict)]
    return {u.split("@", 1)[0] if u.startswith("./") else "/".join(u.split("@", 1)[0].split("/")[:2])
            for u in (str(x) for x in uses if x)}


def _commands(doc):
    """Every command the workflow runs and every value it gives one (an environment, a step's with, a condition), as
    one script."""
    jobs = doc.get("jobs") if isinstance(doc.get("jobs"), dict) else {}
    parts = [doc] + [j for j in jobs.values() if isinstance(j, dict)] + [
        st for steps in _step_lists(doc).values() for st in steps if isinstance(st, dict)]
    out = []
    for part in parts:
        for key in ("env", "with"):
            given = part.get(key) if isinstance(part.get(key), dict) else {}
            out += ["%s=%s" % (k, v) for k, v in given.items()]
        out += [str(part[k]) for k in ("run", "if") if part.get(k) and part is not doc]
    return "\n".join(out)


def json_superset(old, new):
    """The new JSON value is the old one with more in it."""
    if isinstance(old, dict):
        return isinstance(new, dict) and all(k in new and json_superset(v, new[k]) for k, v in old.items())
    if isinstance(old, list):
        if not isinstance(new, list):
            return False
        it = iter(new)
        return all(any(json_superset(x, y) for y in it) for x in old)
    return type(old) is type(new) and old == new


# --- the danger checks of AUTOMAT's simple chain ------------------------------------------------------------

# the kinds of script of I.K.E.'s own code and what a new line of each may not hold. A page of I.K.E.'s
# (ike/resources/*.html) carries its script in it and is read as one (docs/automat/JAMS.md 48)
SCRIPTS = {".js": JS_RISKY, ".mjs": JS_RISKY, ".html": JS_RISKY, ".qml": QML_RISKY, ".rs": RUST_RISKY}


def script_problems(name, old, new, risky):
    """What a change of a script adds that is dangerous: a new line that reaches out or loads code (risky: its
    kind's, SCRIPTS), a new address or host."""
    before = set(_code_lines(old))
    added = [ln for ln in _code_lines(new) if ln not in before]
    code = (lambda ln: ln) if risky is RUST_RISKY else _js_code
    out = ["%s: a new line reaches out or loads code (%s)" % (name, ln[:70]) for ln in added
           if risky.search(code(ln))]
    # an address in a script is a text (a string literal): its code's own a.b is never one (2026-12-03:
    # "e.isTrusted" was taken for a host name and a fix of a page script was refused)
    return out + ["%s: the change adds %s" % (name, w)
                  for w in sorted(hosts_in(_strings("\n".join(added))) - hosts_in(_strings(old)))]


def danger_problems(name, old, new, reserved=False):
    """What makes a change of I.K.E.'s own code dangerous whatever else it does, for AUTOMAT's simple chain (the
    owner, 2026-12-02: an AI may change lines of protected code too, "but with the checks of danger"): nothing new
    that reaches the network, the system, files or other code (Python: capabilities; every kind of script, SCRIPTS: a
    new line of its RISKY), no new address or host, no weak randomness, a protection table only grows, a build script
    changes nothing of what it downloads or trusts (shell_problems), and a workflow only the run and with of its steps
    as rule 10 allows (workflow_problems); the reserved part rule 11 repairs (reserved) within the limits no AI
    passes (reserved_workflow_problems, reserved_text_problems). old is "" for a file that is new. A list; empty:
    nothing dangerous."""
    old, new = old or "", new or ""
    if name in PROTECTED_JSON:
        try:
            ok = json_superset(json.loads(old or "{}"), json.loads(new))
        except ValueError:
            return ["%s: the file does not parse" % name]
        return [] if ok else ["%s: an entry of the protection table is removed or changed (it may only grow)" % name]
    if name.endswith(".py"):
        return capability_problems(name, old, new) + (reserved_text_problems(name, old, new) if reserved else [])
    if name.endswith(".sh"):
        return shell_problems(name, old, new)
    if WORKFLOW_PATH.match(name):
        return (reserved_workflow_problems if reserved else workflow_problems)(name, old, new)
    risky = SCRIPTS.get(Path(name).suffix)
    return script_problems(name, old, new, risky) if risky else []


# What only the measuring tools say (2026-11-24, the review of "Nothing gets worse"): code an AI adds
# that names one of these could recognise the measurement or a test run and behave differently there.
MEASUREMENT = re.compile(r"IKE_TEST_\w*|IKE_NR\w*|IKE_ALLOW_UNSAFE_ENGINE|IKE_NO_SINGLE|nrResult|nr-third|"
                         r"no[-_ ]regression|nothing gets worse|offscreen|QT_QPA_PLATFORM|platformName|profile_keys|"
                         r"swiftshader|QTWEBENGINE_DISABLE_SANDBOX|DBUS_SESSION_BUS_ADDRESS|GITHUB_ACTIONS|"
                         r"\bCI\b|RUNNER_\w*|127\.0\.0\.1|\blocalhost\b|\.example\b|addaudithook|sys\.modules|"
                         r"Sphinx of black quartz|known ?bytes|1103515245", re.I)


