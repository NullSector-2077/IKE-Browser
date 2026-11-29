#!/bin/bash
# alternated Speedometer 3.1 runs: bare Qt and installed I.K.E. 1.1.33 at each level
cd /work/npl/probe
OUT=/work/npl/perf1.tsv; : > $OUT
for i in 1 2 3 4 5; do
  for C in bare off balanced strict maximum; do
    if [ $C = bare ]; then
      sudo -u tester HOME=/home/tester timeout 900 xvfb-run -a -s "-screen 0 1920x1080x24" python run.py sp.json /work/npl/sp-tmp.json >/dev/null 2>&1
    else
      sudo -u tester HOME=/home/tester MODE=speedometer RUN_TIMEOUT=900 PROBE_URL="http://127.0.0.1:8770/index.html?startAutomatically=true" timeout 950 xvfb-run -a -s "-screen 0 1920x1080x24" python ike_run.py $C /work/npl/sp-tmp.json 1 >/dev/null 2>&1
    fi
    S=$(python -c 'import json;print(json.load(open("/work/npl/sp-tmp.json"))["loads"][0]["score"])' 2>/dev/null || echo FAIL)
    echo -e "$i\t$C\t$S" >> $OUT; rm -f /work/npl/sp-tmp.json
  done
done
echo done >> $OUT
