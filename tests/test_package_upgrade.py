"""The package can always be upgraded with pacman (1.1.38).

Up to 1.1.36 the install script compiled the Python files on the computer
(post_install: python3 -m compileall /usr/lib/ike-browser): the .pyc files are
there, owned by no package. 1.1.37 carried the same .pyc files inside the
package, at the same paths: pacman found them in the file system and refused
the upgrade ("exists in filesystem ... no packages were upgraded"; measured in
an Arch chroot, 1.1.36 -> 1.1.37). The package must never hold a file the
install script makes, so that an upgrade from any earlier version goes through.

The package's own package() is run here (the AdBlock engine and the launcher
replaced by empty stand-ins), then the install script's compilation on a copy
of what it installed.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def install_script():
    return (ROOT / "ike-browser.install").read_text("utf-8")


def function(text, name):
    m = re.search(r"^%s\(\)\s*\{(.*?)^\}" % re.escape(name), text, re.S | re.M)
    assert m, name
    return m.group(1)


@pytest.fixture(scope="module")
def packaged(tmp_path_factory):
    """The file tree package() makes ($pkgdir)."""
    if not shutil.which("bash"):
        pytest.skip("no bash")
    tmp = tmp_path_factory.mktemp("pkg")
    src, pkg, bindir = tmp / "src", tmp / "pkg", tmp / "bin"
    (src / "target" / "release").mkdir(parents=True)
    (src / "target" / "release" / "libike_adblock.so").write_bytes(b"")
    (src / "ike-browser-launcher").write_bytes(b"")
    bindir.mkdir()
    (bindir / "rustc").write_text("#!/bin/sh\necho /nonexistent\n")      # the Rust notice: the repository's copy
    os.chmod(bindir / "rustc", 0o755)
    script = 'set -e\nsource ./PKGBUILD\nstartdir="$1"; srcdir="$2"; pkgdir="$3"\npackage\n'
    env = dict(os.environ, PATH="%s:%s" % (bindir, os.environ.get("PATH", "")))
    r = subprocess.run(["bash", "-c", script, "pkgbuild", str(ROOT), str(src), str(pkg)],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    return pkg


def test_the_package_holds_no_compiled_python(packaged):
    lib = packaged / "usr" / "lib" / "ike-browser"
    assert (lib / "ike" / "app.py").is_file() and (lib / "ike_boot.py").is_file()
    compiled = [str(p.relative_to(packaged)) for p in packaged.rglob("*")
                if p.name == "__pycache__" or p.suffix in (".pyc", ".pyo")]
    assert not compiled, compiled[:5]


def test_the_install_script_compiles_after_installing_and_upgrading():
    text = install_script()
    assert "compileall" in function(text, "post_install")
    assert "/usr/lib/ike-browser" in function(text, "post_install")
    assert "post_install" in function(text, "post_upgrade")


def test_what_the_install_script_makes_never_meets_the_next_package(packaged, tmp_path):
    """pacman's rule: a file of the new package found in the file system and owned by no
    package stops the upgrade. The install script's files (an earlier version installed and
    compiled on the computer) and the package's files must not share a single path."""
    installed = tmp_path / "root"
    shutil.copytree(packaged, installed, symlinks=True)
    r = subprocess.run([sys.executable, "-m", "compileall", "-q", str(installed / "usr" / "lib" / "ike-browser")],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    made = {p.relative_to(installed) for p in installed.rglob("*.pyc")}
    assert len(made) > 50                                     # the script did compile them
    owned = {p.relative_to(packaged) for p in packaged.rglob("*") if p.is_file()}
    assert not made & owned, sorted(map(str, made & owned))[:5]
    assert not [p for p in owned if "__pycache__" in p.parts]
