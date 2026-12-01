#!/bin/bash
# 1.1.36, 1.1.37, 1.1.37 without the backdrop probe, the fix: local pages, dark off, interleaved
O=/opt/audit/results/probe; mkdir -p $O; chmod 777 $O
for r in 1 2 3; do
  for c in 136:/work/ike-136 137:/work/ike-137 noprobe:/work/ike-noprobe fix:/work/ike fixnoprobe:/work/ike-fixnoprobe; do
    n=${c%%:*}; a=${c#*:}
    /opt/audit/bin/runload.sh $a balanced off /opt/audit/urls-local.txt $O/${n}_r$r.json 4
  done
done
echo DONE > $O/done
