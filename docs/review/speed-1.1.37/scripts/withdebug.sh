#!/bin/bash
# withdebug.sh APP LEVEL DARK SCRIPT ARGS...   start I.K.E. with remote debugging on 9222, run SCRIPT 9222 ARGS
APP=$1; LEVEL=$2; DARK=$3; SCRIPT=$4; shift 4
python3 /opt/audit/bin/bench.py ike /tmp/wd.bench.json --app $APP --urls about:blank --settle 600 \
  --settings "{\"shield_level\":\"$LEVEL\",\"dark_mode\":\"$DARK\",\"dark_engine\":\"ike\"}" \
  --env QTWEBENGINE_REMOTE_DEBUGGING=9222 IKE_ALLOW_UNSAFE_ENGINE=1 https_proxy=$https_proxy HTTPS_PROXY=$HTTPS_PROXY > /tmp/wd.bench.txt 2>&1 &
BP=$!
sleep 8
no_proxy=127.0.0.1 python3 $SCRIPT 9222 "$@"
kill $BP; pkill -f "$APP/ike_boot.py"; wait $BP 2>/dev/null
