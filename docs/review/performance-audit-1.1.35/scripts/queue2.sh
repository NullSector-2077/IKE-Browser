#!/bin/bash
# long queue, run detached; progress in /opt/audit/results/queue2.log
cd /opt/audit; L=results/queue2.log; echo "start $(date)" >> $L
mkdir -p results/idle results/tabs results/sites results/stress; chmod 777 results/idle results/tabs results/sites results/stress
for v in default noeffects; do
  S='{}'; [ $v = noeffects ] && S='{"ui_effects": false}'
  python3 bin/bench.py ike results/idle/tabs_$v.json --settle 600 --timeline 1 --hook /opt/audit/hooks/idle_tabs.py --settings "$S" > results/idle/tabs_$v.txt 2>&1
  python3 bin/phases.py results/idle/tabs_$v.json > results/idle/tabs_$v.phases.txt 2>&1; echo "idle_tabs $v done $(date)" >> $L
done
# UI stress (twice: effects on / off)
for v in default noeffects; do
  S='{}'; [ $v = noeffects ] && S='{"ui_effects": false}'
  python3 bin/bench.py ike results/stress/ui_$v.json --settle 1500 --timeline 2 --hook /opt/audit/hooks/ui_stress.py --settings "$S" > results/stress/ui_$v.txt 2>&1
  python3 bin/phases.py results/stress/ui_$v.json > results/stress/ui_$v.phases.txt 2>&1; echo "ui_stress $v done $(date)" >> $L
done
# tab scaling
for n in 1 5 10 20 50; do
  rm -f /tmp/tabs_done
  DONE_FILE=/tmp/tabs_done python3 bin/bench.py ike results/tabs/ike_$n.json --urls about:blank --settle $((60 + n * 2)) --idle 15 --hook /opt/audit/hooks/tabs_scale.py --env NTABS=$n DONE_FILE=/tmp/tabs_done > results/tabs/ike_$n.txt 2>&1
  sleep 1
  for b in falkon minimal; do python3 bin/tabs_ext.py $b $n results/tabs/${b}_$n.json > results/tabs/${b}_$n.txt 2>&1; done
  echo "tabs $n done $(date)" >> $L
done
# 55 real sites
for c in ike falkon minimal ike_maximum ike_off ike_dark; do
  rm -f /tmp/tour_done
  case $c in
    ike) DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/sites/$c.json --urls about:blank --settle 2400 --timeline 2 --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done > results/sites/$c.txt 2>&1 ;;
    ike_maximum) DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/sites/$c.json --urls about:blank --settle 2400 --timeline 2 --settings '{"shield_level": "maximum"}' --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done > results/sites/$c.txt 2>&1 ;;
    ike_off) DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/sites/$c.json --urls about:blank --settle 2400 --timeline 2 --settings '{"shield_level": "off"}' --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done > results/sites/$c.txt 2>&1 ;;
    ike_dark) DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/sites/$c.json --urls about:blank --settle 2400 --timeline 2 --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done DARK=ike > results/sites/$c.txt 2>&1 ;;
    falkon|minimal) python3 bin/site_tour_ext.py $c results/sites/$c.json > results/sites/$c.txt 2>&1 ;;
  esac
  echo "sites $c done $(date)" >> $L
done
echo "queue2 finished $(date)" >> $L
