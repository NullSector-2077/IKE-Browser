#!/bin/bash
cd /opt/audit; mkdir -p results/masks; chmod 777 results/masks
[ -e /dev/null ] || exit 1
run() { n=$1; app=$2; lvl=$3; rm -f /tmp/tabs_done
  DONE_FILE=/tmp/tabs_done python3 bin/bench.py ike results/masks/$n.json --app $app --settle 400 --settings "{\"shield_level\": \"$lvl\"}" --hook /opt/audit/hooks/tabs_scale.py --env NTABS=20 DONE_FILE=/tmp/tabs_done > results/masks/$n.txt 2>&1
}
for r in 1 2; do
run bal_$r /opt/audit/apps/v137 balanced
run max_$r /opt/audit/apps/v137 maximum
run maxnomask_$r /opt/audit/apps/v137nomask maximum
done
echo done > results/masks/DONE
