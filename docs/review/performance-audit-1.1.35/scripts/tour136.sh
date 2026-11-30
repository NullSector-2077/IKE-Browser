#!/bin/bash
cd /opt/audit; mkdir -p results/t136; chmod 777 results/t136
run() { n=$1; app=$2; rm -f /tmp/tour_done
  DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/t136/$n.json --app $app --urls about:blank --settle 2400 --timeline 2 --settings '{"shield_level": "maximum"}' --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done DARK=ike > results/t136/$n.txt 2>&1
}
run v135_1 /usr/lib/ike-browser
run v136_1 /opt/audit/apps/v136full
run v135_2 /usr/lib/ike-browser
run v136_2 /opt/audit/apps/v136full
python3 bin/sumsites.py v135_1=results/t136/v135_1.json v136_1=results/t136/v136_1.json v135_2=results/t136/v135_2.json v136_2=results/t136/v136_2.json > results/t136/summary.txt 2>&1
cp results/sites_summary.json results/t136/sites_summary.json
echo done > results/t136/DONE
