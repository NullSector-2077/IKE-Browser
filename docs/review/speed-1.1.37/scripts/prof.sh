#!/bin/bash
# prof.sh APP LEVEL DARK OUT.json URL...   CPU profile of page loads in I.K.E.
APP=$1; LEVEL=$2; DARK=$3; OUT=$4; shift 4
python3 /opt/audit/bin/bench.py ike $OUT.bench.json --app $APP --urls about:blank --settle 400 \
  --settings "{\"shield_level\":\"$LEVEL\",\"dark_mode\":\"$DARK\",\"dark_engine\":\"ike\"}" \
  --env QTWEBENGINE_REMOTE_DEBUGGING=9222 IKE_ALLOW_UNSAFE_ENGINE=1 https_proxy=$https_proxy HTTPS_PROXY=$HTTPS_PROXY > $OUT.bench.txt 2>&1 &
BP=$!
sleep 8
no_proxy=127.0.0.1 python3 /opt/audit/bin/deprof.py 9222 $OUT "$@" > $OUT.txt 2>&1
kill $BP; pkill -f "$APP/ike_boot.py"; wait $BP
