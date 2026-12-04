"""Confronto di codifica e decodifica sequenziale con Pillow di sistema."""
import csv
import io
import json
from pathlib import Path
import statistics
import subprocess
import time

from PIL import Image

ROOT = Path(__file__).resolve().parent
RENDER = """
import json, sys
from PyQt6.QtCore import QByteArray, QBuffer, QIODevice
from PyQt6.QtGui import QGuiApplication, QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer
app=QGuiApplication([])
w,h,frames=json.load(sys.stdin)
for frame in frames:
    renderer=QSvgRenderer(QByteArray(frame.encode()))
    im=QImage(w,h,QImage.Format.Format_ARGB32_Premultiplied)
    im.fill(0)
    with QPainter(im) as p:
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(p)
    b=QBuffer()
    b.open(QIODevice.OpenModeFlag.WriteOnly)
    im.save(b,'PNG')
    print(bytes(b.data()).hex())
"""
SCRIPT = """
const {catalog,svg}=require('./effects.js');
console.log(JSON.stringify(catalog.map(([id,,ms])=>
  [id,ms,Array.from({length:Math.ceil(ms*(id==='H'?18:30)/1000)+1},(_,i)=>i)]
).map(([id,ms,steps])=>[id, ms, steps.map(i=>svg(id,i/(steps.length-1)))])));
"""


def encode(frames, fmt, duration):
    stream = io.BytesIO()
    opts = {"lossless": True, "method": 1} if fmt == "WEBP" else {}
    frames[0].save(stream, fmt, save_all=True, append_images=frames[1:],
                   duration=duration, loop=0, **opts)
    return stream.getvalue()


def timed_decode(data):
    start = time.process_time_ns()
    with Image.open(io.BytesIO(data)) as decoded:
        count = decoded.n_frames
        for index in range(count):
            decoded.seek(index)
            decoded.convert("RGBA").load()
    return count, (time.process_time_ns()-start)/1e6


with (ROOT / "bench-codecs.csv").open("w", newline="") as output:
    rows = csv.writer(output,lineterminator="\n")
    rows.writerow(["id","width_px","height_px","format","bytes","frames_encoded",
                   "frames_source","cpu_ms_decode_median","cpu_ms_decode_max"])
    for identifier, ms, source in json.loads(subprocess.check_output(["node","-e",SCRIPT],cwd=ROOT)):
        width,height = (640,360) if identifier == "H" else (320,120)
        raw = subprocess.check_output([ROOT.parent.parent/".venv/bin/python","-c",RENDER],
                                      input=json.dumps([width,height,source]).encode())
        frames = [Image.open(io.BytesIO(bytes.fromhex(line.decode()))).convert("RGBA")
                  for line in raw.splitlines()]
        for fmt in ("WEBP","PNG","GIF"):
            interval = ms/(len(frames)-1)
            duration = round(interval/10)*10 if fmt=="GIF" else round(interval)
            data = encode(frames,fmt,duration)
            results = [timed_decode(data) for _ in range(12)]
            elapsed = [t for _,t in results]
            rows.writerow([identifier,width,height,"APNG" if fmt=="PNG" else fmt,len(data),results[0][0],
                           len(frames),round(statistics.median(elapsed),3),round(max(elapsed),3)])
