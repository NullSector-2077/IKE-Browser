#!/bin/bash
cd /opt/audit; mkdir -p results/webp2; chmod 777 results/webp2
run() { name=$1; app=$2; s=$3
  python3 bin/bench.py ike results/webp2/$name.json --app $app --settle 600 --timeline 1 --hook /opt/audit/hooks/idle_newtab.py --settings "$s" --env PHASE_MS=30000 > results/webp2/$name.txt 2>&1
  python3 bin/phases.py results/webp2/$name.json > results/webp2/$name.phases.txt 2>&1
}
for r in 1 2; do
  for v in $VARIANTS; do run ${v}_$r /opt/audit/apps/$v '{}'; done
done
echo done > results/webp2/DONE
