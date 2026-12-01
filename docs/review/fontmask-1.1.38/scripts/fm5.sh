#!/bin/bash
cd /opt/audit; mkdir -p results/fm5; chmod 777 results/fm5
run() { n=$1; app=$2; lvl=$3; url=$4; python3 bin/bench.py ike results/fm5/$n.json --app $app --settle 40 --settings "{\"shield_level\": \"$lvl\"}" --urls "$url" > results/fm5/$n.txt 2>&1; grep -E "renderer|^ike" results/fm5/$n.txt | tr '\n' ' ' | tr -s ' '; echo " <- $n"; }
for r in 1 2; do
for p in light iframes; do
run ${p}_max_$r /opt/audit/apps/v137 maximum http://127.0.0.1:8000/$p.html
run ${p}_nomask_$r /opt/audit/apps/v137nomask maximum http://127.0.0.1:8000/$p.html
run ${p}_bal_$r /opt/audit/apps/v137 balanced http://127.0.0.1:8000/$p.html
done; done
