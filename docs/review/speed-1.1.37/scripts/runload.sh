#!/bin/bash
# runload.sh APP|minimal LEVEL DARK(on|off) URLS_FILE OUT.json [ROUNDS]   (inside the chroot, as root)
APP=$1; LEVEL=$2; DARK=$3; URLS=$4; OUT=$5; ROUNDS=${6:-3}
B=ike; [ "$APP" = minimal ] && B=minimal
python3 /opt/audit/bin/bench.py $B $OUT --app $APP --hook /opt/audit/hooks/pageload.py --urls about:blank --settle 3000 \
  --settings "{\"shield_level\":\"$LEVEL\",\"dark_mode\":\"$DARK\",\"dark_engine\":\"ike\"}" \
  --env URLS_FILE=$URLS ROUNDS=$ROUNDS SETTLE=${SETTLE:-1500} https_proxy=$https_proxy HTTPS_PROXY=$HTTPS_PROXY > $OUT.txt 2>&1
