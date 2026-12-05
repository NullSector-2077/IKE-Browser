#!/bin/bash
# run.sh HOOK OUT [VAR=VALUE...] : I.K.E. from /work/ike (or $APP) with a hook, offscreen, a fresh profile
# (HOME_AT=folder: that profile, kept for the next run)
HOOK=$1; OUT=$2; shift 2
for kv in "$@"; do export "$kv"; done
H=${HOME_AT:-$(mktemp -d /tmp/ikehome.XXXX)}; mkdir -p $H
export HOME=$H XDG_CONFIG_HOME=$H/.config XDG_DATA_HOME=$H/.local/share XDG_CACHE_HOME=$H/.cache XDG_RUNTIME_DIR=$H/run
mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
FLAGS="--no-sandbox"
if [ -n "$NET" ]; then      # real sites: through the proxy at $NET, whose certificate authority ($NET_CA) the profile trusts
  FLAGS="$FLAGS --proxy-server=$NET"
  mkdir -p $H/.pki/nssdb; certutil -d sql:$H/.pki/nssdb -N --empty-password 2>/dev/null
  certutil -d sql:$H/.pki/nssdb -A -t "C,," -n test-proxy -i $NET_CA
fi
export QT_QPA_PLATFORM=${QPA:-offscreen} QTWEBENGINE_CHROMIUM_FLAGS="$FLAGS" QTWEBENGINE_DISABLE_SANDBOX=1 IKE_ALLOW_UNSAFE_ENGINE=1
export LANG=C.UTF-8 PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 DBUS_SESSION_BUS_ADDRESS=
export IKE_NO_SINGLE=1 IKE_TEST_NOASK=1 IKE_TEST_HOOK=${APP:-/work/ike}/tests/harness.py IKE_TEST_SCRIPT=$HOOK IKE_TEST_OUT=$OUT
[ -z "$SETTINGS" ] && SETTINGS="{}"; python3 /opt/fp/prep.py $H ${LEVEL:-balanced} "$SETTINGS"
cd $H
timeout ${TMO:-600} python3 ${APP:-/work/ike}/ike_boot.py > $OUT.log 2>&1
echo "rc=$?" >> $OUT.log
[ -n "$HOME_AT" ] || rm -rf $H
