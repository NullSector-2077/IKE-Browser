import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.environ["IKE_TEST_APP"] + "/tests")
import measure_perf as mp

out = {}
for v in ("", "A", "C", "", "A", "C"):
    os.environ["FONTX_VARIANT"] = v
    home = Path(tempfile.mkdtemp(prefix="ike-st-"))
    mp.make_home(home, {}, {"shield_level": "strict"})
    t = [round(mp.run(mp.START, home)["since_start"], 2) for _ in range(3)]
    out.setdefault(v or "base", []).append(t)
print(json.dumps(out))
