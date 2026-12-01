#!/bin/bash
# make the base profile: a first start of I.K.E. that downloads its lists and runs its font check
H=/tmp/basehome; rm -rf $H; mkdir -p $H/.pki; cp -a /home/tester/.pki/nssdb $H/.pki/
. /opt/audit/env.sh
export HOME=$H XDG_CONFIG_HOME=$H/.config XDG_DATA_HOME=$H/.local/share XDG_CACHE_HOME=$H/.cache IKE_NO_SINGLE=1 IKE_TEST_NOASK=1
python3 /usr/lib/ike-browser/ike_boot.py > /tmp/basehome.log 2>&1 &
P=$!
sleep ${1:-150}
kill $P; sleep 5; kill -9 $P 2>/dev/null
rm -rf /opt/audit/profiles/ike-base; mkdir -p /opt/audit/profiles; cp -a $H /opt/audit/profiles/ike-base; rm -rf /opt/audit/profiles/ike-base/.pki
find /opt/audit/profiles/ike-base -maxdepth 4 | head -50
