#!/bin/bash
# runbench.sh BENCH(speedometer|jetstream|motionmark) OUTDIR "configs" "rounds"
# a config: <app>-<level>-<dark>, app = 137 | 136 | main | minimal ; e.g. 137-maximum-on
BENCH=$1; OUT=$2; CONFIGS=$3; ROUNDS=${4:-1}
mkdir -p $OUT; chmod 777 $OUT
pkill -f "[b]server.py /opt/www 8001"; (setsid -f python3 /opt/audit/bin/bserver.py /opt/www 8001 $OUT/results.jsonl >/dev/null 2>&1; sleep 1)
case $BENCH in
  speedometer) PATHQ="speedometer/index.html?startAutomatically=true&tag=" ; MAXW=900 ;;
  jetstream) PATHQ="jetstream2.2/index.html?tag=" ; MAXW=1500 ;;
  motionmark) PATHQ="motionmark/MotionMark/index.html?tag=" ; MAXW=1200 ;;
esac
for r in $ROUNDS; do
  for c in $CONFIGS; do
    IFS=- read app level dark <<< "$c"
    tag=${BENCH}_${c}_$r; done_f=/tmp/done-$tag; rm -f $done_f
    url="http://127.0.0.1:8001/$PATHQ$tag"
    case $app in 137) A=/work/ike-137 ;; 136) A=/work/ike-136 ;; main) A=/work/ike ;; esac
    if [ $app = minimal ]; then
      args="minimal --urls $url"
    else
      args="ike --app $A --hook /opt/audit/hooks/speedo2.py --urls about:blank --settings {\"shield_level\":\"$level\",\"dark_mode\":\"$dark\",\"dark_engine\":\"ike\"}"
    fi
    echo "$(date +%T) start $tag" >> $OUT/progress.txt
    SPEEDO_URL=$url DONE_FILE=$done_f python3 /opt/audit/bin/bench.py $args --settle $((MAXW+60)) $OUT/$tag.json --env SPEEDO_URL=$url DONE_FILE=$done_f > $OUT/$tag.txt 2>&1 &
    bp=$!
    for i in $(seq 1 $((MAXW/2))); do grep -q "\"tag\": \"$tag\"" $OUT/results.jsonl 2>/dev/null && break; sleep 2; done
    touch $done_f; wait $bp
    echo "$tag $(grep "\"tag\": \"$tag\"" $OUT/results.jsonl | python3 -c 'import sys,json;[print(json.loads(l)["score"], round(json.loads(l)["seconds"])) for l in sys.stdin]')" | tee -a $OUT/progress.txt
    sleep 3
  done
done
