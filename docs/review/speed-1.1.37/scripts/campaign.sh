#!/bin/bash
# The page-load campaign: every level x Dark Engine off/on, 1.1.37 and 1.1.36 back to back
# (the network's drift shared), main for four of them, the bare engine at the start and the end.
O=/opt/audit/results/load; mkdir -p $O; U=/opt/audit/urls-main.txt
run() { echo "$(date +%T) $*" >> $O/progress.txt; /opt/audit/bin/runload.sh "$@"; }
run minimal - off $U $O/minimal_a.json 2
for L in off compatibility balanced strict maximum; do
  for D in off on; do
    run /work/ike-137 $L $D $U $O/137_${L}_${D}.json 2
    run /work/ike-136 $L $D $U $O/136_${L}_${D}.json 2
    case "$L$D" in balancedoff|balancedon|maximumoff|maximumon) run /work/ike $L $D $U $O/main_${L}_${D}.json 2 ;; esac
  done
done
run minimal - off $U $O/minimal_b.json 2
echo "$(date +%T) DONE" >> $O/progress.txt
