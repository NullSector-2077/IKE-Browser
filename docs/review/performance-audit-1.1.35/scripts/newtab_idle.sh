#!/bin/bash
cd /opt/audit; mkdir -p results/idle; chmod 777 results/idle
run() { name=$1; s=$2
  python3 bin/bench.py ike results/idle/$name.json --settle 600 --timeline 1 --hook /opt/audit/hooks/idle_newtab.py --settings "$s" --env PHASE_MS=${PHASE_MS:-40000} > results/idle/$name.txt 2>&1
  python3 bin/phases.py results/idle/$name.json > results/idle/$name.phases.txt 2>&1
}
run nt_default '{}'
run nt_noeffects '{"ui_effects": false}'
run nt_logooff '{"newtab_logo_fx": "off"}'
run nt_nobg '{"newtab_bg": ""}'
run nt_dark '{"dark_mode": "on"}'
echo done
