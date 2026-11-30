#!/bin/bash
cd /opt/audit; mkdir -p results/epl; chmod 777 results/epl
while [ ! -f results/ui1/DONE ]; do sleep 10; done
for r in 1 2; do for a in eplA eplB; do
python3 bin/bench.py ike results/epl/${a}_$r.json --app /opt/audit/apps/$a --settle 120 --hook /opt/audit/hooks/fpprof.py --env REPS=5 "LEVELS=balanced strict" > results/epl/${a}_$r.txt 2>&1
done; done
echo done > results/epl/DONE
