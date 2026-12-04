"""Superficie raster 1080p/4K e prova temporizzata di Network, senza compositore."""
import json
from pathlib import Path
import resource
import subprocess
import time

from PyQt6.QtCore import QByteArray, QEventLoop, QRect, QRectF, Qt, QTimer
from PyQt6.QtGui import QGuiApplication, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
APP = QGuiApplication([])
FRAMES = subprocess.check_output(["node","-e", """
const {svg}=require('./effects.js');
console.log(JSON.stringify(Array.from({length:24},(_,i)=>svg('H',i/23))));
"""], cwd=ROOT)
VECTORS = [QSvgRenderer(QByteArray(s.encode())) for s in json.loads(FRAMES)]


def counters():
    totals = resource.getrusage(resource.RUSAGE_SELF)
    return time.process_time_ns(), totals.ru_nvcsw, totals.ru_nivcsw, totals.ru_maxrss


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def reference():
    before = counters()
    wait(1250)
    return summarize(before)


def summarize(before):
    cpu, voluntary, involuntary, peak = counters()
    return {"cpu_ms": round((cpu-before[0])/1e6,3), "voluntary_switches":voluntary-before[1],
            "involuntary_switches":involuntary-before[2], "rss_process_hwm_kib":peak}


def trial(width,height,bounded):
    target = QImage(width,height,QImage.Format.Format_ARGB32_Premultiplied)
    target.fill(0)
    clip = QRect(0,0,width,height)
    drawing = QRectF(clip)
    if bounded:
        # Estimate of a UI budget, tested with a small rendering of the entire vector.
        # This is intentionally a different design extent from the full-window replay.
        clip = QRect(0,0,width//3,height//3)
        drawing = QRectF(clip)
    timings, stamp = [], []
    timer = QTimer()
    timer.setTimerType(Qt.TimerType.PreciseTimer)
    loop = QEventLoop()
    before = counters()
    start = time.perf_counter_ns()

    def frame():
        index = len(timings)
        t0 = time.process_time_ns()
        with QPainter(target) as painter:
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            painter.fillRect(clip,Qt.GlobalColor.transparent)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            VECTORS[index].render(painter,drawing)
        timings.append((time.process_time_ns()-t0)/1e6)
        stamp.append(time.perf_counter_ns())
        if index+1 == len(VECTORS):
            timer.stop()
            loop.quit()

    timer.timeout.connect(frame)
    timer.start(55)
    frame()
    loop.exec()
    result = summarize(before)
    result.update({"mode":"1/9" if bounded else "full", "px":[width,height],
                   "damage_px":clip.width()*clip.height(), "frames":len(stamp),
                   "wall_ms":round((stamp[-1]-start)/1e6,2),
                   "frame_cpu_peak_ms":round(max(timings),3),
                   "fps":round((len(stamp)-1)*1e9/(stamp[-1]-stamp[0]),2)})
    return result


result = {"idle_before":reference(),
          "active":[trial(w,h,b) for w,h in ((1920,1080),(3840,2160)) for b in (True,False)],
          "idle_after":reference()}
(ROOT/"bench-network.json").write_text(json.dumps(result,indent=2)+"\n")
