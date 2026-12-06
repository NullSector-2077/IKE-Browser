"""Operating-system details (ike/osinfo.py) and Widevine, a system package (ike/drm.py)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import ROOT

from ike import drm, osinfo


def test_folders(monkeypatch):
    for v in ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME"):
        monkeypatch.delenv(v, raising=False)
    home = Path.home()
    assert osinfo.app_dir("config") == home / ".config" / "ike-browser"
    assert osinfo.app_dir("data") == home / ".local/share" / "ike-browser"
    assert osinfo.app_dir("cache") == home / ".cache" / "ike-browser"


def test_folders_follow_xdg(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "xdg"))
    assert osinfo.app_dir("data") == tmp_path / "xdg" / "ike-browser"


def test_update_folder_agrees(tmp_path):
    """ike_boot.py (a system part, which cannot import ike/) and the updater
    must use the same folder for updates."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("XDG_")}
    code = ("import sys; sys.path.insert(0, %r); import ike_boot, ike.updater; "
            "print(ike_boot.UPDATES == ike.updater.UPDATES, ike_boot.UPDATES)" % str(ROOT))
    env["QT_QPA_PLATFORM"] = "offscreen"
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert res.stdout.startswith("True"), res.stdout + res.stderr


def test_identity():
    ident = osinfo.identity()
    assert osinfo.chrome_user_agent(140) == (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/140.0.0.0 Safari/537.36")
    # 1.1.25: no kernel version, as the engine itself gives it to service and shared workers
    assert (ident["platform"], ident["platform_version"]) == ("Linux", "")


# ---- Widevine: a system package, installed by the package manager (1.1.49) ----------------

@pytest.fixture
def widevine(tmp_path, monkeypatch):
    """A system copy and an old copy of I.K.E.'s own, in a temporary folder; neither there at first."""
    system = tmp_path / "usr" / drm.LIB_NAME
    monkeypatch.setattr(drm, "SYSTEM_LIBS", (str(system),))
    monkeypatch.setattr(drm, "OWN_DIR", tmp_path / "data" / "WidevineCdm")
    monkeypatch.setattr(drm, "OWN_LIB", drm.OWN_DIR / "_platform_specific" / "linux_x64" / drm.LIB_NAME)

    def put(lib, version):
        lib.parent.mkdir(parents=True, exist_ok=True)
        lib.write_bytes(b"\x7fELF")
        (lib.parent / "manifest.json").write_text(json.dumps({"version": version}))
    return system, put


def test_widevine_the_system_package_first_the_old_copy_kept(widevine):
    system, put = widevine
    assert drm.status() == {"path": "", "version": "", "source": "", "old": False} and drm.library_path() is None
    # an old copy an earlier I.K.E. downloaded: still used while there is no system package
    put(drm.OWN_LIB, "4.10.2891.0")
    assert drm.status() == {"path": str(drm.OWN_LIB), "version": "4.10.2891.0", "source": "ike", "old": True}
    # the system package installed: used instead, the old copy left where it is until the user asks
    put(system, "4.10.3112.0")
    assert drm.status() == {"path": str(system), "version": "4.10.3112.0", "source": "system", "old": True}
    assert drm.OWN_LIB.is_file()
    drm.remove_old_copy()
    assert not drm.OWN_DIR.exists() and system.is_file()
    assert drm.status() == {"path": str(system), "version": "4.10.3112.0", "source": "system", "old": False}


def test_widevine_found_where_chromium_widevine_puts_it():
    # the AUR package's PKGBUILD (read on 2026-12-06): the library, its manifest and a link for older paths
    assert drm.SYSTEM_LIBS[:2] == ("/usr/lib/chromium/WidevineCdm/_platform_specific/linux_x64/libwidevinecdm.so",
                                   "/usr/lib/chromium/libwidevinecdm.so")
    assert drm.PACKAGE == "chromium-widevine" and drm.LICENCE == "/usr/share/licenses/chromium-widevine/LICENSE"


def _commands(monkeypatch, have, in_repo=False):
    """install_command() with only the programs in have, pacman's repositories holding the package or not."""
    import shutil
    asked = []
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/" + name if name in have else None)

    def run(argv, **kw):
        asked.append(argv)
        return subprocess.CompletedProcess(argv, 0 if in_repo else 1)
    monkeypatch.setattr(subprocess, "run", run)
    return drm.install_command(), asked


def test_widevine_installed_by_the_package_manager_as_the_user(monkeypatch):
    plan, asked = _commands(monkeypatch, {"pacman", "paru"}, in_repo=True)
    assert plan == ("repo", ["sudo", "pacman", "-S", "--needed", "chromium-widevine"])
    assert asked == [["pacman", "-Si", "chromium-widevine"]]
    # not in a repository: an AUR helper, which builds as the user and asks for the password itself
    assert _commands(monkeypatch, {"pacman", "paru", "yay"})[0] == ("aur", ["paru", "-S", "--needed", "chromium-widevine"])
    assert _commands(monkeypatch, {"pacman", "yay"})[0] == ("aur", ["yay", "-S", "--needed", "chromium-widevine"])
    # nothing that can install it: Settings shows the steps by hand
    assert _commands(monkeypatch, {"pacman"})[0] is None and _commands(monkeypatch, set())[0] is None
    assert drm.manual_steps() == ("git clone https://aur.archlinux.org/chromium-widevine.git\n"
                                  "cd chromium-widevine\nmakepkg -si")


def test_widevine_installs_in_a_terminal_the_user_sees(monkeypatch):
    import shlex
    import shutil
    started = []
    monkeypatch.setattr(subprocess, "Popen", lambda argv, **kw: started.append((argv, kw)))
    monkeypatch.setattr(shutil, "which", lambda name: "/usr/bin/konsole" if name == "konsole" else None)
    assert drm.run_in_terminal(["paru", "-S", "--needed", "chromium-widevine"], "Press Enter; it's done.")
    [(argv, kw)] = started
    assert argv[:4] == ["konsole", "-e", "sh", "-c"] and kw["start_new_session"]
    assert argv[4] == ("paru -S --needed chromium-widevine; echo; printf '%s' "
                       + shlex.quote("Press Enter; it's done.") + "; read _")
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert not drm.run_in_terminal(["paru"], "x") and len(started) == 1


def test_widevine_is_never_downloaded_by_ike():
    """No network, no archive, no administrator: drm.py imports nothing that could fetch or unpack."""
    import ast
    tree = ast.parse((ROOT / "ike" / "drm.py").read_text("utf-8"))
    imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    imported |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and not n.level}
    assert imported == {"json", "os", "shlex", "shutil", "subprocess", "pathlib"}, imported
    assert not any(hasattr(drm, gone) for gone in ("download", "Installer", "install_from_zip", "update_available"))
    assert "pkexec" not in (ROOT / "ike" / "drm.py").read_text("utf-8")


def test_widevine_in_settings(run_ike):
    """The button asks first: the notice says what Widevine is and its licence; without an explicit yes
    nothing starts; with it, the terminal; with nothing that can install it, the steps by hand."""
    out = run_ike("""
        def steps(ike, qapp, out):
            from ike import drm
            dlg = ike.show_settings(ike.windows[0])
            yield 300
            started, manual = [], []
            drm.run_in_terminal = lambda argv, note: started.append((argv, note)) or True
            dlg._drm_manual = lambda: manual.append(1)
            out["button"] = [dlg.drm_install.text(), dlg.drm_install.isEnabled(), dlg.drm_remove.isEnabled()]
            box = dlg._drm_notice("aur")
            out["notice"] = box.text() + "\\n" + box.informativeText()
            out["default_is_cancel"] = box.defaultButton() is not box.yes
            out["repo_notice"] = dlg._drm_notice("repo").informativeText()
            out["manual_notice"] = dlg._drm_notice(None).informativeText()
            drm.install_command = lambda: ("aur", ["paru", "-S", "--needed", drm.PACKAGE])
            dlg._drm_consent = lambda how: False
            dlg._drm_install()
            out["refused"] = [len(started), len(manual)]
            dlg._drm_consent = lambda how: True
            dlg._drm_install()
            out["accepted"] = [started[-1][0], len(manual), dlg._drm_wait.isActive()]
            drm.install_command = lambda: None
            dlg._drm_install()
            out["by_hand"] = [len(started), len(manual)]
            dlg._drm_wait.stop()
            dlg.close()
            yield 200
    """, settings={"language": "en"})
    assert out["button"] == ["Install with the package manager…", True, False]
    notice = out["notice"]
    for words in ("proprietary component of Google", "separate from I.K.E.", "its own licence terms",
                  "does not download it", "may not be used, modified, sold or distributed without a separate "
                  "licence agreement with Google", "cannot tell you whether your use is allowed", "the AUR",
                  "never runs as administrator"):
        assert words in notice, words
    assert out["default_is_cancel"]
    assert "AUR" not in out["repo_notice"] and "administrator" in out["repo_notice"]
    assert "administrator" not in out["manual_notice"] and "licence agreement" in out["manual_notice"]
    assert out["refused"] == [0, 0]
    assert out["accepted"] == [["paru", "-S", "--needed", "chromium-widevine"], 0, True]
    assert out["by_hand"] == [1, 1]


# ---- in the browser -----------------------------------------------------------

def test_look_and_settings(run_ike, tmp_path):
    """The window and Settings. With IKE_TEST_SHOTS=<folder> they are saved
    as pictures, to check them by eye."""
    shots = os.environ.get("IKE_TEST_SHOTS", "")
    out = run_ike("""
        import os
        SHOTS = %r

        def save(widget, name):
            if SHOTS:
                widget.grab().save(os.path.join(SHOTS, "look-%%s.png" %% name))

        def steps(ike, qapp, out):
            win = ike.windows[0]
            win.resize(1000, 700)
            yield 800
            save(win, "window")
            out["title"] = win.windowTitle()
            dlg = ike.show_settings(win)
            yield 400
            for name in dlg.PAGES:
                dlg.show_page(name)
                yield 150
                save(dlg, "settings-" + name)
            out["desktop_switches"] = sorted(dlg.di)
            dlg.close()
            yield 200
    """ % shots, settings={"language": "it"})
    assert out["title"]
    assert out["desktop_switches"] == ["di_downloads", "di_kdeconnect", "di_krunner", "di_media"]
