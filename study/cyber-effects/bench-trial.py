"""Measure offscreen QWidget overlays without loading the browser."""
import json
import os
import statistics
import time

from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtWidgets import QApplication, QWidget

from ike.cybereffects import play

os.environ.setdefault("IKE_REDUCED_MOTION", "0")


def wait(duration):
    loop = QEventLoop()
    QTimer.singleShot(duration, loop.quit)
    loop.exec()


def window_sample(anchor, config, key):
    start = time.process_time_ns()
    if key is not None:
        assert play(anchor, config, key)
        pulse = anchor._cyber_pulse
        duration = pulse.duration
    else:
        pulse = None
        duration = 1250
    wait(duration + 60)
    assert getattr(anchor, "_cyber_pulse", None) is None
    return (time.process_time_ns() - start) / 1e6


def main():
    qt = QApplication(["cyber-trial-benchmark"])
    result = {}
    for width, height in ((1920, 1080), (3840, 2160)):
        win = QWidget()
        win.resize(width, height)
        win.show()
        qt.processEvents()
        wait(100)
        cfg = {"ui_effects": True, "cyber_A": True, "cyber_H": True}
        result[f"{width}x{height}"] = {}
        for label, key in (("idle", None), ("purge", "A"), ("network", "H")):
            samples = [round(window_sample(win, cfg, key), 3) for _ in range(3)]
            result[f"{width}x{height}"][label] = {"samples_cpu_ms": samples,
                                                "median_cpu_ms": statistics.median(samples)}
        win.close()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
