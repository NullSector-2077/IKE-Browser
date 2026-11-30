#!/bin/bash
# CPU% per 5 s window of a 1-tab run (level $1, page $2, N tabs $3)
cd /opt/audit
python3 bin/bench.py ike results/tabs2/cot_$1_$3.json --urls about:blank --settle ${4:-150} --timeline 5 --settings "{\"shield_level\": \"$1\"}" --hook /opt/audit/hooks/tabs_scale.py --env NTABS=$3 PAGES=$2 DONE_FILE=/tmp/cot_none > /dev/null 2>&1
python3 -c "
import json; d=json.load(open('results/tabs2/cot_$1_$3.json')); p=None; out=[]
for x in d['timeline']:
  if p: out.append('%d:%.0f' % (x['t'], (x['cpu_s']-p['cpu_s'])/(x['abs']-p['abs'])*100))
  p=x
print('$1 $2 x$3 cpu% per 5s:', ' '.join(out)); print('   pss end %.0f MB' % (d['timeline'][-1]['pss']/1024))"
