#!/bin/bash
cd /opt/audit; mkdir -p results/fm6; chmod 777 results/fm6
run() { n=$1; app=$2; page=$3; rm -f /tmp/nav_done
  DONE_FILE=/tmp/nav_done python3 bin/bench.py ike results/fm6/$n.json --app $app --settle 300 --settings '{"shield_level": "maximum"}' --hook /opt/audit/hooks/navretain.py --env PAGE=$page NAV=20 DONE_FILE=/tmp/nav_done --urls http://127.0.0.1:8000/light.html > results/fm6/$n.txt 2>&1
  grep -E "renderer" results/fm6/$n.txt | tr '\n' ' ' | tr -s ' '; echo " <- $n"; }
for r in 1 2; do
run light_max_$r /opt/audit/apps/v137 light.html
run light_nomask_$r /opt/audit/apps/v137nomask light.html
run iframes_max_$r /opt/audit/apps/v137 iframes.html
run iframes_nomask_$r /opt/audit/apps/v137nomask iframes.html
done
