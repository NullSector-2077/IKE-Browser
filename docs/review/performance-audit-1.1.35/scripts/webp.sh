#!/bin/bash
cd /opt/audit; mkdir -p results/webp; chmod 777 results/webp
run() { name=$1; app=$2; s=$3
  python3 bin/bench.py ike results/webp/$name.json --app $app --settle 600 --timeline 1 --hook /opt/audit/hooks/idle_newtab.py --settings "$s" --env PHASE_MS=30000 > results/webp/$name.txt 2>&1
  python3 bin/phases.py results/webp/$name.json > results/webp/$name.phases.txt 2>&1
}
for r in 1 2; do
  run svg_pulse$r /opt/audit/apps/svg136 '{"newtab_logo_calm": false}'
  run webp$r /opt/audit/apps/webp '{}'
done
run svg_default /opt/audit/apps/svg136 '{}'
run svg_off /opt/audit/apps/svg136 '{"newtab_logo_fx": "off"}'
echo done > results/webp/DONE
