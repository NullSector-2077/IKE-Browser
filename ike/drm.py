"""I.K.E. DRM: finds the Widevine module and hands its installation to the system's package manager.

Services such as Netflix or Prime Video only play through Google's Widevine module. Widevine is a
proprietary component of Google, separate from I.K.E. and under its own licence: I.K.E. neither ships
nor downloads it (1.1.49; until then it downloaded the module from Google itself). On Arch Linux the
module is the AUR package chromium-widevine, or a repository that builds it (CachyOS's, chaotic-aur):
with the user's consent I.K.E. opens a terminal where pacman or an AUR helper installs it, and asks for
the password there; I.K.E. itself never runs as administrator. The package manager keeps it up to
date. With no way to install it here, Settings shows the steps to do by hand.

A copy that an earlier I.K.E. downloaded into its data folder is still used while no system package
is there, and is deleted only when the user asks.
"""

import json
import os
import shlex
import shutil
from pathlib import Path

from .config import DATA_DIR

PACKAGE = "chromium-widevine"
AUR_GIT = "https://aur.archlinux.org/%s.git" % PACKAGE
# where the package puts Google's licence text
LICENCE = "/usr/share/licenses/%s/LICENSE" % PACKAGE
LIB_NAME = "libwidevinecdm.so"
# the copy an I.K.E. before 1.1.49 downloaded: used while there is no system package, never updated
OWN_DIR = DATA_DIR / "WidevineCdm"
OWN_LIB = OWN_DIR / "_platform_specific" / "linux_x64" / LIB_NAME
# copies installed by a distribution / AUR package (never another browser's); chromium-widevine's first
SYSTEM_LIBS = (
    "/usr/lib/chromium/WidevineCdm/_platform_specific/linux_x64/" + LIB_NAME,
    "/usr/lib/chromium/" + LIB_NAME,
    "/usr/lib/chromium-widevine/" + LIB_NAME,
    "/opt/WidevineCdm/_platform_specific/linux_x64/" + LIB_NAME,
    "/usr/lib/widevine/" + LIB_NAME,
)
# the AUR helpers that build a package as the user and ask for the password themselves
AUR_HELPERS = ("paru", "yay")
# terminals that run a command given after these words (KDE's first)
TERMINALS = (("konsole", "-e"), ("xdg-terminal-exec",), ("kitty",), ("alacritty", "-e"), ("xterm", "-e"))


def _manifest_version(lib):
    """Version from the manifest.json that belongs to a library, or ''."""
    lib = Path(lib)
    for folder in (lib.parent, lib.parent.parent.parent):
        try:
            data = json.loads((folder / "manifest.json").read_text("utf-8"))
            return str(data.get("version", ""))
        except (OSError, ValueError):
            continue
    return ""


def status():
    """{"path", "version", "source", "old"}: source is "system", "ike" (the old copy) or "" (none);
    old is True while the old copy is still in I.K.E.'s folder."""
    old = OWN_LIB.is_file()
    for path in SYSTEM_LIBS:
        if os.path.isfile(path):
            return {"path": path, "version": _manifest_version(path), "source": "system", "old": old}
    if old:
        return {"path": str(OWN_LIB), "version": _manifest_version(OWN_LIB), "source": "ike", "old": True}
    return {"path": "", "version": "", "source": "", "old": False}


def library_path():
    return status()["path"] or None


def remove_old_copy():
    """Delete the copy an earlier I.K.E. downloaded (a system package's copy is not touched)."""
    shutil.rmtree(OWN_DIR, ignore_errors=True)


def install_command():
    """The command that installs the package, as the user: ("repo", argv) when a repository pacman
    knows has it, ("aur", argv) with an AUR helper, or None (Settings then shows the steps by hand)."""
    import subprocess
    if shutil.which("pacman"):
        try:
            found = subprocess.run(["pacman", "-Si", PACKAGE], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, timeout=20).returncode == 0
        except (OSError, subprocess.SubprocessError):
            found = False
        if found:
            return "repo", ["sudo", "pacman", "-S", "--needed", PACKAGE]
    for helper in AUR_HELPERS:
        if shutil.which(helper):
            return "aur", [helper, "-S", "--needed", PACKAGE]
    return None


def manual_steps():
    """The commands that build and install the AUR package by hand."""
    return "git clone %s\ncd %s\nmakepkg -si" % (AUR_GIT, PACKAGE)


def run_in_terminal(argv, close_note):
    """Start argv in a terminal window the user sees, which stays open until Enter; False with no
    terminal here. The terminal is not I.K.E.'s child: closing I.K.E. does not stop an installation."""
    import subprocess
    script = "%s; echo; printf '%%s' %s; read _" % (shlex.join(argv), shlex.quote(close_note))
    for term in TERMINALS:
        if shutil.which(term[0]):
            try:
                subprocess.Popen([*term, "sh", "-c", script], start_new_session=True, stdin=subprocess.DEVNULL)
            except OSError:
                continue
            return True
    return False
