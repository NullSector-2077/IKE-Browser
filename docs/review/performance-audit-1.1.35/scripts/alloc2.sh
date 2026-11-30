#!/bin/bash
cd /opt/audit; mkdir -p results/alloc; chmod 777 results/alloc
export GDBPROBE=1
run() { # name env...
  name=$1; shift
  rm -f /tmp/tour_done
  DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/alloc/${name}.json --urls about:blank --settle 400 --timeline 2 --hook /opt/audit/hooks/site_tour.py ${XS:+--settings "$XS"} --env SITES=/opt/audit/sites5.txt DONE_FILE=/tmp/tour_done "$@" > results/alloc/${name}.txt 2>&1
}
for r in 1 2; do
  run mmapthr_$r GLIBC_TUNABLES=glibc.malloc.mmap_threshold=262144
  XS='{"ui_effects": false}' run noeffects_$r
done
for r in; do
  run arena2_$r GLIBC_TUNABLES=glibc.malloc.arena_max=2
  run trimsite_$r TRIM_EVERY_SITE=1
  run jemalloc_$r LD_PRELOAD=/usr/lib/libjemalloc.so.2
  run mimalloc_$r LD_PRELOAD=/usr/lib/libmimalloc.so
done
echo done
