#!/bin/bash
cd /opt/audit; mkdir -p results/alloc3; chmod 777 results/alloc3
export GDBPROBE=1
run() { name=$1; app=$2; shift 2
  rm -f /tmp/tour_done
  DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/alloc3/${name}.json --app $app --urls about:blank --settle 400 --timeline 2 --hook /opt/audit/hooks/site_tour.py --env SITES=/opt/audit/sites5.txt DONE_FILE=/tmp/tour_done "$@" > results/alloc3/${name}.txt 2>&1
}
for r in 1 2 3; do
  run default_$r /usr/lib/ike-browser
  run mallopt_$r /opt/audit/apps/mallopt
  run trimsite_$r /usr/lib/ike-browser TRIM_EVERY_SITE=1
done
echo done
