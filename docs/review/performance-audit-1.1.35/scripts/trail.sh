#!/bin/bash
cd /opt/audit; mkdir -p results/trail; chmod 777 results/trail
while [ ! -f results/webp/DONE ]; do sleep 10; done
for r in 1 2; do
  python3 bin/bench.py ike results/trail/trail$r.json --app /opt/audit/apps/svg136 --settle 400 --timeline 1 --hook /opt/audit/hooks/trail.py --env PHASE_MS=30000 > results/trail/trail$r.txt 2>&1
  python3 bin/phases.py results/trail/trail$r.json > results/trail/trail$r.phases.txt 2>&1
done
echo done > results/trail/DONE
