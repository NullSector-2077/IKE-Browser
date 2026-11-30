#!/bin/bash
# Speedometer 3.1, interleaved rounds. usage: runspeedo.sh OUTDIR "configs" "rounds"
OUT=${1:-/opt/audit/results/speedo}; CONFIGS=${2:-"ike136 ike137 chromium firefox falkon"}; ROUNDS=${3:-"1 2 3"}
mkdir -p $OUT; chmod 777 $OUT
pkill -f "[b]server.py /opt/audit/www"; (setsid -f python3 /opt/audit/bin/bserver.py /opt/audit/www 8000 $OUT/results.jsonl >/dev/null 2>&1; sleep 1)
for r in $ROUNDS; do
  for c in $CONFIGS; do
    tag=${c}_$r; done_f=/tmp/done-$tag; rm -f $done_f
    url="http://127.0.0.1:8000/speedometer/index.html?startAutomatically=true&tag=$tag"
    XENV=""
    case $c in
      ike136) args="ike --app /work/ike-old --hook /opt/audit/hooks/speedo2.py --urls about:blank" ;;
      ike137) args="ike --app /work/ike --hook /opt/audit/hooks/speedo2.py --urls about:blank" ;;
      ike137-off) args="ike --app /work/ike --hook /opt/audit/hooks/speedo2.py --urls about:blank --settings {\"shield_level\":\"off\"}" ;;
      ike137-kontrol) args="ike --app /work/ike --hook /opt/audit/hooks/speedo2.py --urls about:blank --settings {\"shield_level\":\"strict\"}" ;;
      ike137-max) args="ike --app /work/ike --hook /opt/audit/hooks/speedo2.py --urls about:blank --settings {\"shield_level\":\"maximum\"}" ;;
      ike137-maxdark) args="ike --app /work/ike --hook /opt/audit/hooks/speedo2.py --urls about:blank --settings {\"shield_level\":\"maximum\"}"; XENV=DARK=ike ;;
      chromium|brave) export CHROME_OZONE=--ozone-platform=x11; args="$c --urls $url" ;;
      firefox|librewolf|mullvad|tor) args="$c --urls $url"; XENV=MOZ_ENABLE_WAYLAND=0 ;;
      falkon) args="falkon --urls $url" ;;
    esac
    SPEEDO_URL=$url DONE_FILE=$done_f python3 /opt/audit/bin/bench.py $args --settle 600 $OUT/$tag.json --env SPEEDO_URL=$url DONE_FILE=$done_f $XENV > $OUT/$tag.txt 2>&1 &
    bp=$!
    for i in $(seq 1 280); do grep -q "\"tag\": \"$tag\"" $OUT/results.jsonl 2>/dev/null && break; sleep 2; done
    touch $done_f; wait $bp
    echo "$tag $(grep "\"tag\": \"$tag\"" $OUT/results.jsonl | python3 -c 'import sys,json;[print(json.loads(l)["score"], round(json.loads(l)["seconds"])) for l in sys.stdin]')"
    sleep 3
  done
done
