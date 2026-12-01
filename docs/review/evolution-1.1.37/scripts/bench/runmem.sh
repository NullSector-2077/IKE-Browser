#!/bin/bash
# Memory with N tabs of the audit's local pages, each browser with a fresh profile.
# usage: runmem.sh OUTDIR "configs" "Ns" "rounds"
OUT=${1:-/opt/audit/results/mem}; CONFIGS=${2:-"ike137 ike137-max ike136 chromium firefox falkon"}; NS=${3:-"5 20"}; ROUNDS=${4:-"1 2"}
mkdir -p $OUT; chmod 777 $OUT
pkill -f "[b]server.py /opt/audit/www"; (setsid -f python3 /opt/audit/bin/bserver.py /opt/audit/www 8000 $OUT/posts.jsonl >/dev/null 2>&1; sleep 1)
PAGES="light images heavy-dom iframes bigcss requests"
for r in $ROUNDS; do for n in $NS; do for c in $CONFIGS; do
  urls=""; i=0; while [ $i -lt $n ]; do for p in $PAGES; do [ $i -lt $n ] && urls="$urls http://127.0.0.1:8000/pages/$p.html?t=$i"; i=$((i+1)); done; done
  XENV=""
  case $c in
    ike136) args="ike --app /work/ike-old" ;;
    ike137) args="ike --app /work/ike" ;;
    ike137-max) args="ike --app /work/ike --settings {\"shield_level\":\"maximum\"}" ;;
    chromium|brave) export CHROME_OZONE=--ozone-platform=x11; args="$c" ;;
    firefox|librewolf) args="$c"; XENV=MOZ_ENABLE_WAYLAND=0 ;;
    falkon) args="falkon" ;;
  esac
  python3 /opt/audit/bin/bench.py $args $OUT/${c}_n${n}_$r.json --settle ${SETTLE:-45} --samples 3 --env $XENV --urls $urls > $OUT/${c}_n${n}_$r.txt 2>&1
  echo "$c n=$n r=$r $(head -1 $OUT/${c}_n${n}_$r.txt)"
  sleep 3
done; done; done
