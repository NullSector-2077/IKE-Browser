#!/bin/bash
# a profile with the filter lists downloaded by I.K.E. itself (template for bench.py)
B=/opt/audit/profiles/ike-base; rm -rf $B; mkdir -p $B/.pki; cp -a /home/tester/.pki/nssdb $B/.pki/
set -a; . /opt/audit/env.sh; set +a
export HOME=$B XDG_CONFIG_HOME=$B/.config XDG_DATA_HOME=$B/.local/share XDG_CACHE_HOME=$B/.cache IKE_NO_SINGLE=1 IKE_TEST_NOASK=1
export IKE_TEST_HOOK=/usr/share/doc/ike-audit-harness.py IKE_TEST_SCRIPT=/opt/audit/hooks/getlists.py IKE_TEST_OUT=/tmp/getlists.json IKE_TEST_TIMEOUT=400
cd $B; timeout 420 python3 /work/ike/ike_boot.py about:blank > /tmp/mkbase.log 2>&1
ls -la $B/.local/share/ike-browser $B/.config/ike-browser | head -40
