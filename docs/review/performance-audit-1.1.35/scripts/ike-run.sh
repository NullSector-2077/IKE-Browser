#!/bin/bash
# ike-run.sh HOOKSCRIPT OUTJSON [PROFILE_TEMPLATE] -- runs the official I.K.E. 1.1.35 with a diagnostic hook
source /opt/audit/env.sh
H=$(mktemp -d /tmp/ikehome.XXXX)
if [ -n "$3" ] && [ -d "$3" ]; then cp -a "$3"/. "$H"/; fi
export HOME=$H XDG_CONFIG_HOME=$H/.config XDG_DATA_HOME=$H/.local/share XDG_CACHE_HOME=$H/.cache
mkdir -p $H/.pki; cp -a /home/tester/.pki/nssdb $H/.pki/ 2>/dev/null
export IKE_NO_SINGLE=1 IKE_TEST_NOASK=1 IKE_TEST_HOOK=/usr/share/doc/ike-audit-harness.py IKE_TEST_SCRIPT=$1 IKE_TEST_OUT=$2
[ -n "$IKE_EXTRA_ENV" ] && eval "export $IKE_EXTRA_ENV"
cd $H
timeout ${IKE_TIMEOUT:-900} python3 /usr/lib/ike-browser/ike_boot.py ${IKE_ARGS:-} > $2.log 2>&1
echo "rc=$?" >> $2.log
[ -n "$KEEP_HOME" ] && echo "$H" > $2.home || rm -rf $H
