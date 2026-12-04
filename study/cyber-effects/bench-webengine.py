"""A/B della galleria locale in Qt WebEngine, senza avviare I.K.E. Browser."""
import argparse
import json
import os
from pathlib import Path
import statistics
import time

from PyQt6.QtCore import QCoreApplication, QEvent, QEventLoop, QTimer, QUrl, Qt
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEngineUrlRequestInterceptor
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWidgets import QApplication

STUDY = Path(__file__).resolve().parent
PID = int(os.readlink("/proc/self"))
CLOCK = os.sysconf("SC_CLK_TCK")
INTERVAL_MS = 100
WINDOW_MS = 1600


class LocalOnly(QWebEngineUrlRequestInterceptor):
    blocked = 0

    def interceptRequest(self, info):
        if info.requestUrl().scheme() not in ("file", "data", "about", "blob"):
            self.blocked += 1
            info.block(True)


def process_tree(renderer_pid):
    by_parent = {}
    for entry in Path("/proc").glob("[0-9]*/stat"):
        try:
            parent = int(entry.read_text().rsplit(")",1)[1].split()[1])
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        by_parent.setdefault(parent,[]).append(int(entry.parent.name))
    pending = [PID, int(renderer_pid)]
    matched = set()
    while pending:
        process = pending.pop()
        if process > 0 and process not in matched:
            matched.add(process)
            pending.extend(by_parent.get(process,[]))
    return sorted(matched)


def sample(pids, memory=False):
    cpu_ticks = rss = pss = shared = shared_shm = count = mem_count = 0
    for pid in pids:
        try:
            proc = Path(f"/proc/{pid}")
            stat = (proc/"stat").read_text().rsplit(")",1)[1].split()
            cpu_ticks += int(stat[11]) + int(stat[12])
            count += 1
            if memory:
                rollup = (proc/"smaps_rollup").read_text().splitlines()
                fields = {line.split(":")[0]:int(line.split()[1])
                          for line in rollup if line.endswith(" kB")}
                mem_count += 1
                rss += fields["Rss"]
                pss += fields["Pss"]
                shared += fields["Shared_Dirty"] + fields["Shared_Clean"]
                shared_shm += fields.get("Pss_Shmem", 0)
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    return {"cpu_s_tree":cpu_ticks/CLOCK,"rss_sum_kib":rss,"pss_sum_kib":pss,
            "shared_sum_kib":shared,"pss_shmem_kib":shared_shm,
            "cpu_processes":count,"memory_processes":mem_count}


def calculate(before, readings, js):
    after = readings[-1][1]
    wall = readings[-1][0]
    by_interval = []
    step_delays = []
    for (a,start),(b,end) in zip(readings,readings[1:]):
        by_interval.append(100*(end["cpu_s_tree"]-start["cpu_s_tree"])/(b-a))
        step_delays.append(max(0,(b-a)*1000-INTERVAL_MS))
    cpu = after["cpu_s_tree"]-before["cpu_s_tree"]
    return {"wall_ms":round(wall*1000,2),"cpu_ms_tree":round(cpu*1000,2),
            "cpu_percent_of_one_core":round(100*cpu/wall,2),
            "peak_100ms_cpu_percent_of_one_core":round(max(by_interval),2),
            "sample_late_ms_max":round(max(step_delays),2),
            "pss_delta_kib":after["pss_sum_kib"]-before["pss_sum_kib"],
            "pss_peak_kib":max(item["pss_sum_kib"] for _,item in readings),
            "rss_peak_sum_kib":max(item["rss_sum_kib"] for _,item in readings),
            "pss_shmem_peak_kib":max(item["pss_shmem_kib"] for _,item in readings),
            "shared_peak_sum_kib":max(item["shared_sum_kib"] for _,item in readings),
            "cpu_processes":after["cpu_processes"], "memory_processes":after["memory_processes"], **js}


def evaluate(page, source):
    loop = QEventLoop()
    value = []

    def result(data):
        value.append(data)
        loop.quit()

    page.runJavaScript(source,result)
    loop.exec()
    return value[0]


def run_window(page, active):
    loop = QEventLoop()
    evaluate(page,"window.ikeStudyReset()")
    pids = process_tree(page.renderProcessPid())
    before = sample(pids,memory=True)
    time0 = time.perf_counter()
    if active:
        page.runJavaScript("document.querySelector('#CE-H .play').click()")
    readings = [(0,before)]
    ticker = QTimer()
    ticker.setTimerType(Qt.TimerType.PreciseTimer)
    ticker.setInterval(INTERVAL_MS)
    def tick():
        elapsed = time.perf_counter()-time0
        readings.append((elapsed,sample(pids,memory=True)))
        if elapsed*1000 >= WINDOW_MS:
            ticker.stop()
            loop.quit()

    ticker.timeout.connect(tick)
    ticker.start()
    loop.exec()
    return calculate(before,readings,evaluate(page,"window.ikeStudyRead()"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width",type=int,required=True)
    parser.add_argument("--height",type=int,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    app = QApplication(["ike-study-webengine"])
    profile = QWebEngineProfile(app)
    interceptor = LocalOnly(profile)
    profile.setUrlRequestInterceptor(interceptor)
    view = QWebEngineView(profile)
    view.resize(args.width,args.height)
    view.show()
    load = QEventLoop()
    statuses = []
    def loaded(ok):
        statuses.append(ok)
        load.quit()

    view.loadFinished.connect(loaded)
    view.load(QUrl.fromLocalFile(str(STUDY/"index.html")))
    QTimer.singleShot(10000,load.quit)
    load.exec()
    if statuses != [True]:
        raise RuntimeError(f"Galleria non caricata: {statuses}")
    page = view.page()
    layout = evaluate(page,"""
        (() => {
          document.querySelectorAll('header,nav,article:not(#CE-H)').forEach(e=>e.hidden=true);
          document.querySelector('main').style.cssText='width:90vw; max-width:76vw; padding:0';
          document.querySelector('#gallery').style.display='block';
          const card = document.querySelector('#CE-H');
          const stage = card.querySelector('.scene');
          let times = [];
          new MutationObserver(()=>times.push(performance.now())).observe(
            card.querySelector('.drawing'), {childList:true});
          window.ikeStudyReset=()=>{times=[]};
          window.ikeStudyRead=()=>({svg_writes:times.length,
            write_hz:times.length>1 ? 1000*(times.length-1)/(times.at(-1)-times[0]) : 0,
            still_running:stages.get(card).running()});
          return {device_pixel_ratio:devicePixelRatio, css_width:stage.clientWidth,
                  css_height:stage.clientHeight, hidden:document.hidden};
        })()
    """)
    results = [{"kind":kind, **run_window(page,kind=="active")}
               for kind in ("warmup","active","static","active","static","active","static")]
    summary = {k:{field:statistics.median(r[field] for r in results if r["kind"]==k)
                  for field in ("cpu_ms_tree","pss_peak_kib","pss_shmem_peak_kib","svg_writes","write_hz")}
               for k in ("active","static")}
    args.output.write_text(json.dumps({"viewport":[args.width,args.height],"layout":layout,
                                      "blocked_requests":interceptor.blocked,
                                      "summary":summary,"windows":results},indent=2)+"\n")
    view.close()
    view.deleteLater()
    QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
    profile.deleteLater()
    QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
    app.processEvents()


if __name__ == "__main__":
    main()
