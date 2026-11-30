#!/bin/bash
cd /opt/audit; mkdir -p results/webpx; chmod 777 results/webpx
while [ ! -f results/epl/DONE ]; do sleep 10; done
for r in 1 2; do for a in svg136 webpx; do
python3 bin/bench.py ike results/webpx/${a}_$r.json --app /opt/audit/apps/$a --settle 100 --timeline 1 --hook /opt/audit/hooks/newtab_anim.py --env SHOT=/opt/audit/results/webpx/${a}_$r > results/webpx/${a}_$r.txt 2>&1
python3 bin/phases.py results/webpx/${a}_$r.json > results/webpx/${a}_$r.phases.txt 2>&1
done; done
echo done > results/webpx/DONE
