#!/bin/bash
cd /opt/audit; L=results/queue3.log; echo "start $(date)" >> $L
mkdir -p results/tabs3 results/final results/misc; chmod 777 results/tabs3 results/final results/misc
# 1. tab scaling, the same settle for every browser (no early stop)
for n in 1 5 10 20 50; do
  python3 bin/bench.py ike results/tabs3/ike_$n.json --urls about:blank --settle $((40 + n * 2)) --idle 15 --hook /opt/audit/hooks/tabs_scale.py --env NTABS=$n DONE_FILE=/tmp/q3_none > results/tabs3/ike_$n.txt 2>&1
  python3 bin/tabs_ext.py falkon $n results/tabs3/falkon_$n.json > results/tabs3/falkon_$n.txt 2>&1
  python3 bin/tabs_ext.py minimal $n results/tabs3/minimal_$n.json > results/tabs3/minimal_$n.txt 2>&1
  echo "tabs3 $n done $(date)" >> $L
done
# 2. 20 tabs of 30-frame pages, after 120 s
for v in balanced off strict; do
  python3 bin/bench.py ike results/tabs3/iframes20_$v.json --urls about:blank --settle 120 --idle 20 --settings "{\"shield_level\": \"$v\"}" --hook /opt/audit/hooks/tabs_scale.py --env NTABS=20 PAGES=iframes.html DONE_FILE=/tmp/q3_none > results/tabs3/iframes20_$v.txt 2>&1
done
PAGES=iframes.html python3 bin/bench.py minimal results/tabs3/iframes20_minimal.json --settle 120 --idle 20 --urls $(for i in $(seq 0 19); do printf "http://127.0.0.1:8000/iframes.html?t=%d " $i; done) > results/tabs3/iframes20_minimal.txt 2>&1
echo "iframes20 done $(date)" >> $L
# 3. light page, every browser maximized, 3 rounds
for r in 1 2 3; do
  for b in ike falkon minimal; do GDBPROBE=1 python3 bin/bench.py $b results/final/light_${b}_$r.json --urls http://127.0.0.1:8000/light.html --settle 30 --idle 15 > results/final/light_${b}_$r.txt 2>&1; done
  GDBPROBE=1 python3 bin/bench.py ike results/final/light_nospare_$r.json --urls http://127.0.0.1:8000/light.html --settle 30 --idle 15 --env QTWEBENGINE_CHROMIUM_FLAGS=--disable-features=SpareRendererForSitePerProcess > results/final/light_nospare_$r.txt 2>&1
done
echo "final light done $(date)" >> $L
# 4. falkon 5-site retention, maximized
for r in 1 2; do SITES=/opt/audit/sites5.txt GDBPROBE=1 python3 bin/site_tour_ext.py falkon results/final/ret_falkon_$r.json > results/final/ret_falkon_$r.txt 2>&1; done
echo "falkon retention done $(date)" >> $L
# 5. font check of a first start (no cached answer): its off-the-record profile after the check
rm -rf /tmp/tpl_nofont; cp -a profiles/ike-base /tmp/tpl_nofont; rm -f /tmp/tpl_nofont/.cache/ike-browser/fonts-findable.json; chmod -R a+rX /tmp/tpl_nofont
python3 bin/bench.py ike results/misc/fontcheck_first.json --template /tmp/tpl_nofont --urls http://127.0.0.1:8000/light.html --settle 60 --hook /opt/audit/hooks/anatomy.py --env SETTLE_MS=50000 > results/misc/fontcheck_first.txt 2>&1
python3 bin/bench.py ike results/misc/fontcheck_cached.json --urls http://127.0.0.1:8000/light.html --settle 60 --hook /opt/audit/hooks/anatomy.py --env SETTLE_MS=50000 > results/misc/fontcheck_cached.txt 2>&1
echo "queue3 finished $(date)" >> $L
# 6. the 55-site tours of falkon and minimal again (the CDP driver now reconnects after a dropped connection)
for c in falkon minimal; do python3 bin/site_tour_ext.py $c results/sites/${c}_v2.json > results/sites/${c}_v2.txt 2>&1; echo "sites $c v2 done $(date)" >> results/queue3.log; done
rm -f /tmp/tour_done; DONE_FILE=/tmp/tour_done python3 bin/bench.py ike results/sites/ike_v2.json --urls about:blank --settle 2400 --timeline 2 --hook /opt/audit/hooks/site_tour.py --env DONE_FILE=/tmp/tour_done > results/sites/ike_v2.txt 2>&1; echo "sites ike v2 done $(date)" >> results/queue3.log
# 6b. synthetic local pages at every level and with the Dark Engine
mkdir -p results/synth; chmod 777 results/synth
for v in off compatibility balanced strict maximum dark; do
  S="{\"shield_level\": \"$v\"}"; E=""; [ $v = dark ] && S="{}" && E="DARK=ike"
  python3 bin/bench.py ike results/synth/$v.json --urls about:blank --settle 600 --timeline 1 --settings "$S" --hook /opt/audit/hooks/synth.py --env $E ROUNDS=2 > results/synth/$v.txt 2>&1
  python3 bin/phases.py results/synth/$v.json > results/synth/$v.phases.txt 2>&1
done
echo "synth done $(date)" >> results/queue3.log
# 6c. new tab page with the photo decoded at the screen's size (an experimental copy with a 2560x1440 file)
cat > /tmp/hold_nt.py <<'EOP'
import os
def steps(ike, qapp, out):
    yield 40000
EOP
chmod 644 /tmp/hold_nt.py
for r in 1 2; do
  for a in /usr/lib/ike-browser /opt/audit/apps/bg1440; do
    n=$(basename $a); python3 bin/bench.py ike results/misc/ntbg_${n}_$r.json --app $a --settle 35 --settings '{"newtab_logo_fx": "off"}' > results/misc/ntbg_${n}_$r.txt 2>&1
  done
done
echo "ntbg done $(date)" >> results/queue3.log
# 6d. interface stress with a plain page in front (no new tab animation behind the menus), effects on and off
for v in on off; do
  S='{}'; [ $v = off ] && S='{"ui_effects": false}'
  python3 bin/bench.py ike results/stress/uifront_$v.json --settle 1500 --timeline 2 --hook /opt/audit/hooks/ui_stress.py --settings "$S" --env FRONT_LIGHT=1 PHASES=shield,darkpanel,burger,refresh,newtabs,resize,levels,dark,settings,private > results/stress/uifront_$v.txt 2>&1
  python3 bin/phases.py results/stress/uifront_$v.json > results/stress/uifront_$v.phases.txt 2>&1
done
echo "uifront done $(date)" >> results/queue3.log
# 7. Chromium 158 (native, its own engine) for reference: light page x3, 5 real sites x1
for r in 1 2 3; do python3 bin/bench.py chromium results/final/light_chromium_$r.json --urls http://127.0.0.1:8000/light.html --settle 30 --idle 15 > results/final/light_chromium_$r.txt 2>&1; done
SITES=/opt/audit/sites5.txt python3 bin/site_tour_ext.py chromium results/final/ret_chromium_1.json > results/final/ret_chromium_1.txt 2>&1
echo "chromium done $(date)" >> results/queue3.log
# 8. a long rest: 15 minutes with two tabs (local page + Wikipedia), memory every 30 s, then 60 s of measured idle
for b in ike falkon minimal; do
  python3 bin/bench.py $b results/final/long_$b.json --urls http://127.0.0.1:8000/light.html https://en.wikipedia.org/wiki/Linux --settle 900 --timeline 30 --idle 60 > results/final/long_$b.txt 2>&1
done
echo "long idle done $(date)" >> results/queue3.log
echo "queue3 really finished $(date)" >> results/queue3.log
