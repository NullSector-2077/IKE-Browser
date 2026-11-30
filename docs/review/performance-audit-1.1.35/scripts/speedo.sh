#!/bin/bash
# Speedometer 3.1 series
cd /opt/audit; mkdir -p results/speedo; chmod 777 results/speedo
sp() { # name app dark extra-env
  name=$1; app=$2; dark=$3; shift 3
  HOOK_WAIT=1 python3 bin/bench.py ike results/speedo/$name.json --app $app --urls about:blank --settle 1600 --hook /opt/audit/hooks/speedometer.py --env DARK=$dark "$@" > results/speedo/$name.txt 2>&1
  python3 -c "import json;d=json.load(open('results/speedo/$name.json.hook.json'));print('$name', d.get('score'), d.get('seconds'), (d.get('error') or '')[-200:])"
}
for r in ${RUNS:-1 2 3}; do
  for c in ${CONFIGS:-default dark135 dark134 darkchr off falkon minimal}; do
    case $c in
      default) sp default_$r /usr/lib/ike-browser "" ;;
      off) sp off_$r /usr/lib/ike-browser "" --settings '{"shield_level": "off"}' ;;
      dark135) sp dark135_$r /usr/lib/ike-browser ike ;;
      dark134) sp dark134_$r /opt/audit/apps/de134 ike ;;
      darkchr) sp darkchr_$r /usr/lib/ike-browser engine ;;
      prof135) sp prof135_$r /opt/audit/apps/de135prof ike ;;
      prof134) sp prof134_$r /opt/audit/apps/de134prof ike ;;
      falkon|minimal) python3 bin/speedo_ext.py $c results/speedo/${c}_$r.json ;;
    esac
  done
done
echo done
