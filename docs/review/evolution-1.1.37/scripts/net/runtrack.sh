#!/bin/bash
# Real sites through the logging proxy: every host each browser contacts.
# usage: runtrack.sh OUTDIR "configs" "rounds"
OUT=${1:-/opt/audit/results/track}; CONFIGS=${2:-"ike137 ike137-max chromium brave firefox librewolf mullvad falkon"}; ROUNDS=${3:-"1"}
mkdir -p $OUT; chmod 777 $OUT
SITES="https://www.repubblica.it/ https://www.corriere.it/ https://www.ilfattoquotidiano.it/ https://www.tgcom24.mediaset.it/ https://www.ilsole24ore.com/ https://www.bbc.com/news https://www.theguardian.com/international https://edition.cnn.com/ https://www.spiegel.de/ https://www.lemonde.fr/ https://www.amazon.it/ https://www.ebay.it/"
for r in $ROUNDS; do for c in $CONFIGS; do
  pkill -f "[l]ogproxy.py 8898"; rm -f $OUT/${c}_$r.hosts.jsonl
  setsid -f python3 /opt/audit/bin/logproxy.py 8898 $OUT/${c}_$r.hosts.jsonl 127.0.0.1:${UPPORT:-34727} >/dev/null 2>&1; sleep 1
  XENV=""
  case $c in
    ike137) args="ike --app /work/ike" ;;
    ike137-max) args="ike --app /work/ike --settings {\"shield_level\":\"maximum\"}" ;;
    ike136) args="ike --app /work/ike-old" ;;
    chromium|brave) export CHROME_OZONE=--ozone-platform=x11; args="$c" ;;
    firefox|librewolf|mullvad|tor) args="$c"; XENV=MOZ_ENABLE_WAYLAND=0 ;;
    falkon) args="falkon" ;;
  esac
  BENCH_PROXY=127.0.0.1:8898 python3 /opt/audit/bin/bench.py $args $OUT/${c}_$r.json --settle ${SETTLE:-75} --env $XENV --urls $SITES > $OUT/${c}_$r.txt 2>&1
  echo "$c r=$r hosts=$(python3 -c "import json;print(len({json.loads(l)['host'] for l in open('$OUT/${c}_$r.hosts.jsonl')}))" 2>/dev/null)"
  sleep 2
done; done
pkill -f "[l]ogproxy.py 8898"
