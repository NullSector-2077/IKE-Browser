#!/bin/bash
cd /opt/audit
P="c_heavy.html c_ticker.html c_known.html c_insert.html c_class.html c_style.html c_sheet.html c_anim.html iframes.html"
for r in 1 2; do
python3 bin/bench.py ike results/c4/syn_cB2_$r.json --app /opt/audit/apps/cB2 --settle 400 --hook /opt/audit/hooks/consent_prof.py --env "PAGES=$P" REPS=1 WAIT=21000 > results/c4/syn_cB2_$r.txt 2>&1
done
S="$(cat sites_urls.txt)"
python3 bin/bench.py ike results/c4/sites_cB2.json --app /opt/audit/apps/cB2 --settle 1800 --hook /opt/audit/hooks/consent_prof.py --env "PAGES=$S" REPS=1 WAIT=21000 > results/c4/sites_cB2.txt 2>&1
echo done > results/c4/DONE2
