#!/bin/bash
cd /opt/audit; mkdir -p results/rk1; chmod 777 results/rk1
run() { name=$1; app=$2; shift 2
  python3 bin/bench.py ike results/rk1/$name.json --app $app --settle 90 --timeline 1 --hook /opt/audit/hooks/frames_load.py --env "$@" > results/rk1/$name.txt 2>&1
  python3 bin/phases.py results/rk1/$name.json > results/rk1/$name.phases.txt 2>&1
}
for r in 1 2 3; do
  run before_$r /opt/audit/apps/svg136 LEVEL=strict
  run after_$r /opt/audit/apps/rk1 LEVEL=strict
done
echo done > results/rk1/DONE
