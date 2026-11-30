#!/bin/bash
cd /opt/audit; mkdir -p results/ui1; chmod 777 results/ui1
for r in 1 2; do
for a in svg136 ui1; do
python3 bin/bench.py ike results/ui1/${a}_$r.json --app /opt/audit/apps/$a --settle 90 --hook /opt/audit/hooks/settings_prof.py --env REPS=8 > results/ui1/${a}_$r.txt 2>&1
done; done
echo done > results/ui1/DONE
