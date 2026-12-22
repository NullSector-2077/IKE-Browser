#!/usr/bin/env python3
"""Nothing of the machine that builds a release stays in what is published.

The package and the self-update are built on one computer and downloaded by everyone (the owner's order of
2026-12-01: nothing about that computer is published). A build leaves its machine in what it makes unless it is
told otherwise: a compiler writes the folders it read (Rust: the folder of each crate's source, under the
builder's home), and makepkg adds to every package a file of its own, .BUILDINFO, with the build's folders and
every package installed there. The recipe gives the compilers fixed names for the folders (PKGBUILD build);
here is the rest:

    build-traces.py FILE... [--trace FOLDER...] [--neutral]

--neutral   first takes .BUILDINFO out of each FILE, a package as makepkg leaves it, with its line of .MTREE;
            every other member stays as makepkg wrote it (pacman reads neither to install)
then        exit 1, one finding a line, when a FILE holds a FOLDER of the build, a .BUILDINFO, a packager's
            name or a member owned by a named user; an archive is read member by member

tools/publish.py does both before anything is signed, with the home folder and the clone; arch.yml does both on
the package GitHub's machine builds, with that machine's own folders, and installs the result.
"""

import argparse
import gzip
import io
import re
import subprocess
import sys
import tarfile
from pathlib import Path

BUILDINFO, MTREE, PKGINFO = ".BUILDINFO", ".MTREE", ".PKGINFO"
PACKAGER = "Unknown Packager"       # makepkg's own word for nobody: the signature builds with it
NOBODY = ("", "root")               # the owner a member may name: none (the self-update), root (makepkg's fakeroot)
SAID = {"folder": "holds a folder of the machine that built it",
        "buildinfo": "is makepkg's own list of the build's folders and of every package installed on that machine",
        "packager": "names who packaged it",
        "owner": "is recorded as a named user's"}


def neutral(tar):
    """A package's tar (bytes) without makepkg's .BUILDINFO and without its line of .MTREE: every other member,
    its order, owner, mode and time as they were."""
    out = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(tar)) as old, \
            tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as new:
        for member in old:
            if member.name == BUILDINFO:
                continue
            data = old.extractfile(member).read() if member.isreg() else None
            if member.name == MTREE:
                lines = gzip.decompress(data).split(b"\n")
                data = gzip.compress(b"\n".join(ln for ln in lines if not ln.startswith(b"./.BUILDINFO ")), mtime=0)
                member.size = len(data)
            new.addfile(member, io.BytesIO(data) if data is not None else None)
    return out.getvalue()


def _zstd(*options, data=None):
    """zstd's output: makepkg's own tool for a package, so it is wherever a package was just built."""
    return subprocess.run(["zstd", "-q", "-c", *options], input=data, capture_output=True, check=True).stdout


def neutral_package(path):
    """The package at this path, as makepkg leaves it, made neutral in its place."""
    Path(path).write_bytes(_zstd("-19", "-T0", data=neutral(_zstd("-d", str(path)))))


def members(path):
    """What a file to publish holds, [(member, named owner, bytes)]: of an archive each member, with its name and
    its link among its bytes (a package's tar read through zstd, its .MTREE opened); of any other file, itself."""
    path = Path(path)
    raw = _zstd("-d", str(path)) if path.name.endswith(".zst") else path.read_bytes()
    try:
        tar = tarfile.open(fileobj=io.BytesIO(raw))
    except tarfile.ReadError:
        yield "", "", raw
        return
    with tar:
        for member in tar:
            body = tar.extractfile(member).read() if member.isreg() else b""
            if member.name == MTREE:
                body = gzip.decompress(body)
            named = " ".join(sorted({member.uname, member.gname} - set(NOBODY)))
            yield member.name, named, ("%s\n%s\n" % (member.name, member.linkname)).encode() + body


def traces(files, folders):
    """[(file, member, what, times)] of everything of the build's machine in these files; what is a key of SAID:
    a folder of the build (folders, as their text; times: how often; the folder itself or what is in it, never
    another name that only begins the same), makepkg's .BUILDINFO, a packager's name in .PKGINFO, a member owned
    by a named user."""
    texts = sorted({str(f).rstrip("/").encode() for f in folders} - {b""}, key=len, reverse=True)
    folder = re.compile(b"(?:%s)(?![\\w.-])" % b"|".join(map(re.escape, texts))) if texts else None
    found = []
    for path in files:
        for member, named, data in members(path):
            times = len(folder.findall(data)) if folder else 0
            packager = re.search(rb"^packager = (.*)$", data, re.M) if member == PKGINFO else None
            for what, there in (("folder", times), ("buildinfo", member == BUILDINFO), ("owner", bool(named)),
                                ("packager", bool(packager) and packager.group(1).decode().strip() != PACKAGER)):
                if there:
                    found.append((Path(path).name, member, what, times if what == "folder" else 0))
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="+", metavar="FILE")
    ap.add_argument("--trace", action="append", default=[], metavar="FOLDER", help="a folder of the build")
    ap.add_argument("--neutral", action="store_true", help="first take .BUILDINFO out of each FILE (a package)")
    a = ap.parse_args(argv)
    if a.neutral:
        for path in a.files:
            neutral_package(path)
    found = traces(a.files, a.trace)
    for name, member, what, times in found:
        print(": ".join(filter(None, (name, member, SAID[what] + (", %d time(s)" % times if times else "")))))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
