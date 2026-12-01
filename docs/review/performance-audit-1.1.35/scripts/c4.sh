#!/bin/bash
cd /opt/audit; mkdir -p results/c4; chmod 777 results/c4
while [ ! -f results/t136/DONE ]; do sleep 20; done
P="c_heavy.html c_ticker.html c_known.html c_insert.html c_class.html c_style.html c_sheet.html c_anim.html iframes.html"
for r in 1 2; do for a in cA cB; do
python3 bin/bench.py ike results/c4/syn_${a}_$r.json --app /opt/audit/apps/$a --settle 400 --hook /opt/audit/hooks/consent_prof.py --env "PAGES=$P" REPS=1 WAIT=21000 > results/c4/syn_${a}_$r.txt 2>&1
done; done
S="$(cat sites_urls.txt)"
for a in cA cB; do
python3 bin/bench.py ike results/c4/sites_${a}.json --app /opt/audit/apps/$a --settle 1800 --hook /opt/audit/hooks/consent_prof.py --env "PAGES=$S" REPS=1 WAIT=21000 > results/c4/sites_${a}.txt 2>&1
done
echo done > results/c4/DONE
