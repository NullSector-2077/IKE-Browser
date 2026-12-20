"""Use the graphics card for everything possible (1.1.46, the owner; it takes in 1.1.16's video decoding
with the graphics card). Off, the default, the engine chooses its own way and nothing is asked of it;
on, it is asked to use the card where it would not by itself, and the switch turns itself off when
I.K.E. did not close normally while it was on. Settings says, for each thing it concerns, who draws
it and why, from the web engine's own report (chrome://gpu) read here for real: this computer has no
graphics card the engine can use."""

import json

import pytest

from ike import app, gpustatus
from ike.config import Config

GONE = "999999999 1\n"       # the trial mark of an I.K.E. that runs no more
ASKED = ["--ignore-gpu-blocklist", "--enable-gpu-rasterization", "--enable-features=" + ",".join(app.VIDEO_ON)]


class Cfg(dict):
    saved = 0

    def __init__(self, **values):
        super().__init__({"gpu_nvidia_video": True, "gpu_nvidia_video_fell_back": False, **values})

    def save(self):
        self.saved += 1


def test_features_join_the_switches_the_engine_reads():
    flags = ["--enable-smooth-scrolling", "--enable-features=A,B", "--disable-features=C,AcceleratedVideoDecoder"]
    out = app._feature_flags(flags, enable=app.VIDEO_ON)
    assert out[0] == "--enable-smooth-scrolling"
    assert [f for f in out if f.startswith("--enable-features=")] == [
        "--enable-features=A,B," + ",".join(app.VIDEO_ON)]
    assert [f for f in out if f.startswith("--disable-features=")] == ["--disable-features=C"]
    out = app._feature_flags(["--enable-features=AcceleratedVideoDecoder"],
                             disable=("AcceleratedVideoDecoder",))
    assert out == ["--disable-features=AcceleratedVideoDecoder"]
    assert app._feature_flags(["--x"]) == ["--x"]


def card_of(tmp_path, monkeypatch, maker):
    """A computer that shows a graphics card (its render node and its PCI maker), as the kernel shows one."""
    dri, sys_drm = tmp_path / "dri", tmp_path / "sys" / "renderD128" / "device"
    dri.mkdir()
    sys_drm.mkdir(parents=True)
    (dri / "renderD128").touch()
    (sys_drm / "vendor").write_text(maker + "\n")
    monkeypatch.setattr(app, "DRI", str(dri))
    monkeypatch.setattr(app, "SYS_DRM", str(tmp_path / "sys"))
    monkeypatch.delenv(app.FORCE_GBM, raising=False)
    monkeypatch.delenv(app.GBM_OURS, raising=False)
    (tmp_path / "nvidia-drm_gbm.so").touch()             # NVIDIA's GBM piece, as its driver installs it
    monkeypatch.setattr(app, "NVIDIA_GBM", str(tmp_path / "nvidia-drm_gbm.so"))
    return dri


@pytest.fixture
def a_card(tmp_path, monkeypatch):
    return card_of(tmp_path, monkeypatch, "0x8086")


def test_off_asks_nothing_on_asks_and_the_safety_net(tmp_path, a_card):
    trial = tmp_path / app.GPU_TRIAL
    cfg = Cfg(gpu_all=False, gpu_all_fell_back=False)
    assert app._gpu_flags(["--x"], cfg, tmp_path) == ["--x"] and not trial.exists()
    cfg["gpu_all"] = True
    assert app._gpu_flags(["--x"], cfg, tmp_path) == ["--x"] + ASKED and trial.exists()
    app._trials_done(tmp_path)                       # a normal exit
    assert not trial.exists()
    # on again at the next start; the user's own word wins: a switch turned off in the environment stays off
    assert app._gpu_flags(["--disable-gpu-rasterization"], cfg, tmp_path) == [
        "--disable-gpu-rasterization", "--ignore-gpu-blocklist", ASKED[2]]
    # ... and this time I.K.E. did not close normally (the mark of an I.K.E. that runs no more): off, said once
    trial.write_text(GONE)
    assert app._gpu_flags([], cfg, tmp_path) == []
    assert cfg["gpu_all"] is False and cfg["gpu_all_fell_back"] is True and cfg.saved == 1
    assert not trial.exists()


def test_the_mark_of_an_ike_still_running_is_no_bad_end(tmp_path, a_card):
    # an I.K.E. still closing, or a second start that only hands its pages over to the one running
    trial = tmp_path / app.GPU_TRIAL
    mine = app._process_mark(app.os.getpid())
    trial.write_text(mine + "\n")
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    assert app._gpu_flags([], cfg, tmp_path) == ASKED and cfg["gpu_all"] is True and cfg.saved == 0
    assert trial.read_text().strip() == mine
    # a number given again to another process: not the I.K.E. that wrote the mark
    trial.write_text("1 0\n")
    assert app._gpu_flags([], cfg, tmp_path) == [] and cfg["gpu_all"] is False
    # the end of one I.K.E. leaves another's mark alone
    trial.write_text("1 0\n")
    app._trials_done(tmp_path)
    assert trial.exists()


def test_nvidia_is_asked_for_gbm(tmp_path, monkeypatch, capsys):
    # Qt leaves GBM off for NVIDIA's cards, and the frames their decoder made never reached the screen
    card_of(tmp_path, monkeypatch, "0x10de")
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    assert app._gpu_flags([], cfg, tmp_path)[-1] == "--enable-features=" + ",".join(app.VIDEO_ON)
    assert app.os.environ[app.FORCE_GBM] == "1" and app.FORCE_GBM + "=1" in capsys.readouterr().err
    # a restarted I.K.E. inherits the value: I.K.E.'s own, it is decided again (here: the switch off)
    app._trials_done(tmp_path)
    app._gpu_flags([], Cfg(gpu_all=False, gpu_all_fell_back=False), tmp_path)
    assert app.FORCE_GBM not in app.os.environ and app.GBM_OURS not in app.os.environ
    monkeypatch.setenv(app.FORCE_GBM, "0")                # the user's own word stays
    app._gpu_flags([], cfg, tmp_path)
    assert app.os.environ[app.FORCE_GBM] == "0"


def test_an_nvidia_driver_without_gbm_leaves_videos_to_the_processor(tmp_path, monkeypatch, capsys):
    # an old NVIDIA driver has no GBM piece: the card's frames could not be drawn, so videos are not asked
    card_of(tmp_path, monkeypatch, "0x10de")
    (tmp_path / "nvidia-drm_gbm.so").unlink()
    out = app._gpu_flags([], Cfg(gpu_all=True, gpu_all_fell_back=False), tmp_path)
    assert out == ASKED[:2] and app.FORCE_GBM not in app.os.environ
    assert "no GBM" in capsys.readouterr().err
    app._trials_done(tmp_path)                       # a normal exit
    monkeypatch.setenv(app.FORCE_GBM, "1")                # the user's own word: videos asked again
    assert app._gpu_flags([], Cfg(gpu_all=True, gpu_all_fell_back=False), tmp_path)[-1] == ASKED[2]


def test_nvidia_video_decoding_is_watched_for_the_whole_run(tmp_path, monkeypatch, capsys):
    # 1.1.48: NVIDIA's decoding goes through a translator the engine does not support, and an
    # I.K.E. was seen stopping itself after more than an hour with videos open: its mark outlives the half hour
    card_of(tmp_path, monkeypatch, "0x10de")
    trial, video = tmp_path / app.GPU_TRIAL, tmp_path / app.NVIDIA_TRIAL
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    app._gpu_flags([], cfg, tmp_path)
    assert trial.exists() and video.exists()
    app._trials_done(tmp_path, (app.GPU_TRIAL,))       # half an hour without trouble
    assert not trial.exists() and video.exists()
    video.write_text(GONE)                                # ... and later a bad end: only the videos go off
    assert app._gpu_flags([], cfg, tmp_path) == ASKED[:2] and app.FORCE_GBM not in app.os.environ
    assert cfg["gpu_all"] is True and cfg["gpu_all_fell_back"] is False
    assert cfg["gpu_nvidia_video"] is False and cfg["gpu_nvidia_video_fell_back"] is True and cfg.saved == 1
    assert "off in Settings" in capsys.readouterr().err and trial.exists() and not video.exists()
    # a bad end soon after, with the videos already off: now the whole switch
    trial.write_text(GONE)
    assert app._gpu_flags([], cfg, tmp_path) == [] and cfg["gpu_all"] is False and cfg["gpu_all_fell_back"]
    # a bad end in the first half hour while the card decoded: the videos are the likelier cause
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    trial.write_text(GONE)
    video.write_text(GONE)
    app._gpu_flags([], cfg, tmp_path)
    assert cfg["gpu_all"] is True and cfg["gpu_nvidia_video"] is False and cfg.saved == 1
    app._trials_done(tmp_path)                         # a normal exit takes both marks of this run
    assert not trial.exists() and not video.exists()


def test_another_card_has_no_video_mark(tmp_path, a_card):
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False, gpu_nvidia_video=False)
    assert app._gpu_flags([], cfg, tmp_path) == ASKED             # NVIDIA's choice changes nothing here
    assert (tmp_path / app.GPU_TRIAL).exists() and not (tmp_path / app.NVIDIA_TRIAL).exists()


def test_not_asked_for_another_card_or_switched_off(tmp_path, a_card, capsys):
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    app._gpu_flags([], cfg, tmp_path)
    assert app.FORCE_GBM not in app.os.environ and app.FORCE_GBM not in capsys.readouterr().err
    (a_card.parent / "sys" / "renderD128" / "device" / "vendor").write_text("0x10de\n")
    app._trials_done(tmp_path)
    app._gpu_flags([], Cfg(gpu_all=False, gpu_all_fell_back=False), tmp_path)
    assert app.FORCE_GBM not in app.os.environ


def test_nothing_is_forced_without_a_card(tmp_path, monkeypatch, capsys):
    # the engine's way round its list would put its drawing on OpenGL done by the processor: slower
    monkeypatch.setattr(app, "DRI", str(tmp_path / "none"))
    cfg = Cfg(gpu_all=True, gpu_all_fell_back=False)
    assert app._gpu_flags(["--x"], cfg, tmp_path) == ["--x"] and not (tmp_path / app.GPU_TRIAL).exists()
    assert cfg["gpu_all"] is True and "shows no graphics card" in capsys.readouterr().err


@pytest.mark.parametrize("video, on", [("on", True), ("auto", False), ("off", False), (None, False)])
def test_video_decoding_on_becomes_the_switch(tmp_path, video, on):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({} if video is None else {"video_hw": video}), "utf-8")
    cfg = Config(path)
    assert cfg["gpu_all"] is on and "video_hw" not in cfg.data and "video_hw_fell_back" not in cfg.data
    cfg["gpu_all"] = not on                             # the user's later choice stays
    cfg.save()
    assert Config(path)["gpu_all"] is (not on)


# the web engine's report on a computer with a card (its words as chrome://gpu writes them)
RENDERER = ["H3|Driver Information ==================", "TR|GL_RENDERER :\tANGLE (AMD, AMD Radeon Graphics, OpenGL 4.6)"]
CARD = RENDERER + ["H3|Graphics Feature Status =======================",
        "LI|* Compositing: Hardware accelerated", "LI|* Rasterization: Hardware accelerated on all pages",
        "LI|* Video Decode: Hardware accelerated", "LI|* WebGL: Hardware accelerated",
        "H3|Video Acceleration Information ==============================",
        "TR|Decode h264 baseline\t16x16 to 4096x2304 pixels", "TR|Decode vp9 profile0\t16x16 to 4096x2304 pixels",
        "TR|Encode h264 baseline\t16x16 to 4096x2304 pixels"]
# ... and one whose driver the engine turned off, with no video driver
OFF = RENDERER + ["H3|Graphics Feature Status =======================",
       "LI|* Compositing: Software only. Hardware acceleration disabled", "LI|* Rasterization: Software only",
       "LI|* Video Decode: Software only. Hardware acceleration disabled", "LI|* WebGL: Unavailable",
       "H3|Problems Detected =================",
       "LI|* Gpu compositing has been disabled, either via blocklist, about:flags or the command line. "
       "Disabled Features: gpu_compositing",
       "LI|* WebGL has been disabled via blocklist or the command line. Disabled Features: webgl",
       "LI|* Accelerated video decode has been disabled. Disabled Features: video_decode"]


def test_the_engines_report_read():
    card = gpustatus.parse(CARD)
    assert [gpustatus.verdict(card, item, False) for item in ("pages", "newtab", "video")] == [
        (True, "", ""), (True, "", ""), (True, "codecs", "H.264, VP9")]
    off = gpustatus.parse(OFF)
    assert [gpustatus.verdict(off, item, False)[:2] for item in ("pages", "newtab", "video")] == [
        (False, "turned_off"), (False, "turned_off"), (False, "turned_off")]
    assert [gpustatus.verdict(off, item, True)[:2] for item in ("pages", "newtab", "video")] == [
        (False, "refused"), (False, "refused"), (False, "no_driver")]
    assert gpustatus.verdict(gpustatus.parse(None), "pages", False) == (False, "unread", "")
    # the processor in a card's place, which the engine calls a card once its list is set aside
    soft = gpustatus.parse(CARD + ["H3|Driver Information =", "TR|GL_RENDERER :\tANGLE (Mesa, llvmpipe (LLVM 20))"])
    assert {gpustatus.verdict(soft, item, True) for item in ("pages", "newtab", "video")} == {(False, "soft", "")}
    # a card the engine would decode videos with, with no video driver for it
    assert gpustatus.verdict(gpustatus.parse(CARD[:-3]), "video", True) == (False, "no_driver", "")


def test_in_the_browser(run_ike, tmp_path, a_card):
    marker = tmp_path / "home" / ".config" / "ike-browser" / app.GPU_TRIAL
    out = run_ike("""
        import os
        from PyQt6.QtWidgets import QLabel
        def steps(ike, qapp, out):
            yield 300
            import signal                       # Ctrl+C, a closed terminal, a shutdown: a normal close
            asked, ike.quit = [], lambda: asked.append(1)
            os.kill(os.getpid(), signal.SIGTERM)
            yield 500
            out["signal"] = asked
            del ike.quit
            out["flags"] = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
            out["trial"] = os.path.exists(os.path.join(os.environ["XDG_CONFIG_HOME"], "ike-browser", "video-gpu-trial"))
            dlg = ike.windows[0].open_settings("appearance")
            out["shown"] = dlg.gpu_all.isChecked()
            for _ in range(100):                # the web engine's report, read in a hidden page
                yield 200
                texts = [w.text() for w in dlg.findChildren(QLabel)]
                if "Asking the web engine…" not in texts:
                    break
            out["texts"] = texts
            dlg.gpu_all.setChecked(False)
            dlg.apply()
            out["saved"] = ike.config["gpu_all"]
            dlg.close()
    """, settings={"gpu_all": True}, env={"IKE_TEST_DRI": str(a_card)})
    assert all(flag in out["flags"] for flag in ASKED[:2]) and "AcceleratedVideoDecodeLinuxGL" in out["flags"]
    assert out["trial"] is True and out["shown"] is True and out["saved"] is False and out["signal"] == [1]
    assert "I.K.E.: the graphics card for everything is on: asked of the engine: " in out["_stderr"]
    # the lines, in this computer's truth: no card for the engine (Mesa draws OpenGL with the processor)
    texts = out["texts"]
    i = texts.index("Bars' lights")
    assert texts[i:i + 8:2] == ["Bars' lights", "New tab page: logo, name and planet", "Videos", "Web pages"], texts
    assert texts[i + 1].startswith("Processor: ") and all(
        text == "Processor: the web engine has no graphics card it can use" for text in texts[i + 3:i + 8:2]), texts
    assert not marker.exists()                          # closed normally

    # a start after one that ended badly while it was on
    marker.write_text("on\n")
    out = run_ike("""
        import os
        def steps(ike, qapp, out):
            yield 300
            out["flags"] = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
            out["on"] = ike.config["gpu_all"]
            told = []
            ike._desktop_notify = lambda text: told.append(text)
            ike._healthy()
            out["told"] = told
            out["once"] = ike.config["gpu_all_fell_back"]
    """, settings={"gpu_all": True}, env={"IKE_TEST_DRI": str(a_card)})
    assert "ignore-gpu-blocklist" not in out["flags"] and "AcceleratedVideoDecoder" not in out["flags"]
    assert out["on"] is False and len(out["told"]) == 1 and "turned off" in out["told"][0] and out["once"] is False
    assert "the graphics card for everything is off again" in out["_stderr"]


def test_the_interface_of_a_run_and_its_safety_net(tmp_path):
    """Cyber QML's trial mark (cyber-qml-trial), as the switch's: held while it runs, a bad end brings the
    classic interface back."""
    trial = tmp_path / app.QML_TRIAL
    cfg = Cfg(interface="classic", interface_fell_back=False)
    assert app.interface_of_run(cfg, tmp_path) == "classic" and not trial.exists()
    cfg["interface"] = "cyber-qml"
    assert app.interface_of_run(cfg, tmp_path) == "cyber-qml" and trial.exists()
    app._trials_done(tmp_path)                      # a normal exit takes the mark away
    assert not trial.exists()
    # the last run with it did not close normally: the classic interface, said once at the next start
    trial.write_text(GONE)
    assert app.interface_of_run(cfg, tmp_path) == "classic"
    assert cfg["interface"] == "classic" and cfg["interface_fell_back"] is True and cfg.saved == 1
    assert not trial.exists()
