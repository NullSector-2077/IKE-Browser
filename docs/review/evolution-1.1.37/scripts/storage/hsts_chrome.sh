#!/bin/bash
# HSTS identifier in a Chromium-family browser (headless): $1 = binary
H=$(mktemp -d /tmp/hc-XXXX); mkdir -p $H/.pki/nssdb; certutil -d sql:$H/.pki/nssdb -N --empty-password; certutil -d sql:$H/.pki/nssdb -A -t C,, -n s -i /tmp/hsts-certs/ca.crt; chown -R tester $H
: > /tmp/hsts.jsonl
run() { su tester -c "HOME=$H timeout 8 $1 --headless=new --no-first-run --no-proxy-server --user-data-dir=$H/ud '--host-resolver-rules=MAP *.test 127.0.0.1' $2" >/dev/null 2>&1; }
run "$1" "https://a.test/write?bits=10110010"
run "$1" "http://b.test/read"
python3 -c "
import json
rows=[json.loads(x) for x in open('/tmp/hsts.jsonl')]
p={r['host'].split('.')[0]:r['scheme'] for r in rows if r['path']=='/probe'}
print('$1'.split('/')[-1], 'written 10110010 read', ''.join('1' if p.get('b%d'%i)=='https' else ('0' if p.get('b%d'%i) else '?') for i in range(8)), 'sets', len([r for r in rows if r['path']=='/set']))"
rm -rf $H
