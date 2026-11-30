#!/bin/bash
cd /opt/audit; mkdir -p results/ret; chmod 777 results/ret
export SITES=/opt/audit/sites5.txt GDBPROBE=1
for r in 1 2; do
  for v in default noadblock; do
    S='{}'; [ $v = noadblock ] && S='{"comp_adblock": false, "comp_consent": false}'
    rm -f /tmp/tour_done
    DONE_FILE=/tmp/tour_done HOOK_WAIT=1 python3 bin/bench.py ike results/ret/ike_${v}_$r.json --urls about:blank --settle 400 --timeline 2 --settings "$S" --hook /opt/audit/hooks/site_tour.py --env SITES=/opt/audit/sites5.txt DONE_FILE=/tmp/tour_done > results/ret/ike_${v}_$r.txt 2>&1
  done
  for b in falkon minimal; do
    python3 bin/site_tour_ext.py $b results/ret/${b}_$r.json > results/ret/${b}_$r.txt 2>&1
  done
done
echo done
