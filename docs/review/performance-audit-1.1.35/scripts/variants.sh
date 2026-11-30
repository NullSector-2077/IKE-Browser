#!/bin/bash
# memory/CPU of I.K.E. variants on one light page, 3 runs each (+ falkon, minimal)
cd /opt/audit; mkdir -p results/var; chmod 777 results/var
URL=${URL:-http://127.0.0.1:8000/light.html}
TAG=${TAG:-light}
declare -A V
V[default]='{}'
V[noadblock]='{"comp_adblock": false, "comp_consent": false}'
V[off]='{"shield_level": "off"}'
V[compat]='{"shield_level": "compatibility"}'
V[kontrol]='{"shield_level": "strict"}'
V[maximum]='{"shield_level": "maximum"}'
V[dark]='{"dark_mode": "on"}'
V[darkchromium]='{"dark_mode": "on", "dark_engine": "engine"}'
V[noeffects]='{"ui_effects": false}'
for r in 1 2 3; do
  for k in ${VARIANTS:-default noadblock off compat kontrol maximum dark darkchromium noeffects}; do
    GDBPROBE=1 python3 bin/bench.py ike results/var/${TAG}_${k}_$r.json --urls $URL --settle ${SETTLE:-30} --idle ${IDLE:-15} --settings "${V[$k]}" > results/var/${TAG}_${k}_$r.txt 2>&1
  done
  for b in ${OTHERS:-falkon minimal}; do
    GDBPROBE=1 python3 bin/bench.py $b results/var/${TAG}_${b}_$r.json --urls $URL --settle ${SETTLE:-30} --idle ${IDLE:-15} > results/var/${TAG}_${b}_$r.txt 2>&1
  done
done
echo done
