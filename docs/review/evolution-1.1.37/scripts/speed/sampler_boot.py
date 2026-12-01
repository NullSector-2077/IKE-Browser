"""Run ike_boot.py with an in-process stack sampler (every 5 ms) for SAMPLE_S seconds; writes collapsed stacks."""
import collections
import os
import sys
import threading
import time

app = os.environ.get("IKE_APP", "/work/ike")
out = os.environ.get("SAMPLE_OUT", "/tmp/samples.txt")
dur = float(os.environ.get("SAMPLE_S", "40"))
main_id = threading.get_ident()
T0 = time.time()
stacks = collections.Counter(); marks = []
def run():
    end = T0 + dur
    while time.time() < end:
        f = sys._current_frames().get(main_id)
        if f is not None:
            st = []
            while f is not None:
                st.append("%s:%s:%d" % (os.path.basename(f.f_code.co_filename), f.f_code.co_name, f.f_lineno)); f = f.f_back
            t = int((time.time() - T0) * 10)   # 100 ms buckets
            stacks[";".join(reversed(st))] += 1
            marks.append((round(time.time() - T0, 3), st[0] if st else ""))
        time.sleep(0.005)
    with open(out, "w") as fh:
        for s, n in stacks.most_common():
            fh.write("%d %s\n" % (n, s))
    with open(out + ".timeline", "w") as fh:
        for t, top in marks:
            fh.write("%s %s\n" % (t, top))
threading.Thread(target=run, daemon=True).start()
sys.argv = [app + "/ike_boot.py"] + sys.argv[1:]
sys.path.insert(0, app)
import runpy

runpy.run_path(app + "/ike_boot.py", run_name="__main__")
