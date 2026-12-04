"""Microbenchmark CPU offscreen. Avviare dalla radice con QT_QPA_PLATFORM=offscreen."""
import csv
import json
from math import ceil, pi, sin
from pathlib import Path
import statistics
import subprocess
import sys
import time

from PyQt6.QtCore import QByteArray, QRect, QRectF, Qt
from PyQt6.QtGui import QColor, QGuiApplication, QImage, QImageReader, QMovie, QPainter, QPen
from PyQt6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parent
FRAMES = subprocess.check_output(["node", "-e", """
const {catalog,svg}=require('./effects.js');
console.log(JSON.stringify(catalog.map(([id,,ms])=>{
  const count=Math.ceil(ms*(id==='H'?18:30)/1000)+1;
  return [id, ms, Array.from({length:count},(_,i)=>svg(id,i/(count-1)))];
})));
"""], cwd=ROOT)
APP = QGuiApplication([])
FORMAT = QImage.Format.Format_ARGB32_Premultiplied


def image(w, h):
    result = QImage(w, h, FORMAT)
    result.fill(0)
    return result


def proc_memory():
    lines = Path("/proc/self/smaps_rollup").read_text().splitlines()
    values = {line.split(":")[0]: int(line.split()[1]) for line in lines[1:] if line.endswith(" kB")}
    return values["Rss"], values["Pss"], values["Shared_Clean"] + values["Shared_Dirty"]


def measure(draw, count, repeats=35):
    samples, peaks = [], []
    before = proc_memory()
    for _ in range(repeats):
        start = time.process_time_ns()
        peak = 0
        for index in range(count):
            frame_start = time.process_time_ns()
            draw(index)
            peak = max(peak, time.process_time_ns() - frame_start)
        samples.append((time.process_time_ns() - start) / 1e6)
        peaks.append(peak / 1e6)
    return [round(statistics.median(samples), 3), round(max(peaks), 3), *before, *proc_memory()]


def trials(writer):
    for identifier, ms, source in json.loads(FRAMES):
        for scale in (1, 1.5, 2):
            width, height = (640, 360) if identifier == "H" else (320, 120)
            width, height = round(width*scale), round(height*scale)
            target = image(width, height)
            renderers = [QSvgRenderer(QByteArray(s.encode())) for s in source]

            def vector(i):
                target.fill(0)
                with QPainter(target) as painter:
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    renderers[i].render(painter)

            def raster(i):
                target.fill(0)
                with QPainter(target) as painter:
                    painter.drawImage(0, 0, frames[i])

            def sprite(i):
                target.fill(0)
                with QPainter(target) as painter:
                    painter.drawImage(target.rect(), atlas, rectangles[i])

            def native(i):
                t = i/(len(source)-1)
                light = sin(pi*t)
                target.fill(0)
                with QPainter(target) as painter:
                    painter.scale(scale, scale)
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    colour = QColor("#65c2ef")
                    colour.setAlphaF(light)
                    painter.setPen(QPen(colour, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                    x = 38+143*t
                    painter.drawLine(QRectF(x, 61, 24*light, 0).topLeft(),
                                     QRectF(x, 61, 24*light, 0).topRight())

            def record(tech, storage, decoded, draw):
                writer.writerow([identifier, scale, width, height, len(source), ms, tech,
                                 storage, decoded, *measure(draw, len(source))])

            record("QtSvg_preparsed", sum(len(s.encode()) for s in source), 0, vector)
            if identifier == "I":
                record("QPainter", 0, 0, native)
            frames = []
            for i in range(len(source)):
                vector(i)
                frames.append(target.copy())
            from PyQt6.QtCore import QBuffer, QIODevice
            def png_bytes(frame):
                buffer = QBuffer()
                buffer.open(QIODevice.OpenModeFlag.WriteOnly)
                frame.save(buffer, "PNG")
                return len(buffer.data())

            record("PNG_predecoded", sum(map(png_bytes, frames)), sum(f.sizeInBytes() for f in frames), raster)
            atlas = image(width*5, height*ceil(len(source)/5))
            rectangles = [QRect((i%5)*width, (i//5)*height, width, height) for i in range(len(source))]
            with QPainter(atlas) as painter:
                for frame, rect in zip(frames, rectangles):
                    painter.drawImage(rect, frame)
            record("sprite_PNG_predecoded", png_bytes(atlas), atlas.sizeInBytes(), sprite)


with (ROOT / "bench-raster.csv").open("w", newline="") as output:
    writer = csv.writer(output,lineterminator="\n")
    writer.writerow("id,dpr,width_px,height_px,frames,nominal_ms,tech,bytes_asset,bytes_decoded,"
                    "cpu_ms_sequence_median,cpu_ms_frame_max,rss_before_kib,pss_before_kib,"
                    "shared_before_kib,rss_after_kib,pss_after_kib,shared_after_kib".split(","))
    trials(writer)

print("QImageReader:", [bytes(fmt).decode() for fmt in QImageReader.supportedImageFormats()])
print("QMovie:", [bytes(fmt).decode() for fmt in QMovie.supportedFormats()])
