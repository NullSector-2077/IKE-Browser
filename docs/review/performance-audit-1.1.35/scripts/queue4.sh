#!/bin/bash
# the 5-site tour of every browser back to back (same hour), I.K.E. with and without mallopt
cd /opt/audit; L=results/queue4.log; mkdir -p results/final5; chmod 777 results/final5; echo "start $(date)" >> $L
export GDBPROBE=1 SITES=/opt/audit/sites5.txt
for b in chromium falkon minimal; do python3 bin/site_tour_ext.py $b results/final5/$b.json > results/final5/$b.txt 2>&1; done
for a in /usr/lib/ike-browser /opt/audit/apps/mallopt; do n=$(basename $a); rm -f /tmp/tour_done
  DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/final5/ike_$n.json --app $a --urls about:blank --settle 400 --timeline 2 --hook /opt/audit/hooks/site_tour.py --env SITES=/opt/audit/sites5.txt DONE_FILE=/tmp/tour_done > results/final5/ike_$n.txt 2>&1; done
unset GDBPROBE
for r in 1 2 3; do python3 bin/speedo_ext.py chromium results/speedo/chromium_$r.json > results/speedo/chromium_$r.txt 2>&1; RUNS=$((10+r)) CONFIGS=default bin/speedo.sh > /dev/null 2>&1; done
echo "queue4 finished $(date)" >> $L
