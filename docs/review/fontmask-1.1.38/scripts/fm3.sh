#!/bin/bash
cd /opt/audit; mkdir -p results/fm3
run() { n=$1; shift; python3 bin/bench.py minimal results/fm3/$n.json --settle 25 --env "QTWEBENGINE_CHROMIUM_FLAGS=--js-flags=--expose-gc" --urls "$@" > results/fm3/$n.txt 2>&1; grep -E "renderer" results/fm3/$n.txt | tr '\n' ' '; echo " <- $n"; }
U=http://127.0.0.1:8000/facemem.html
for r in 1 2; do
run none_$r "$U?mode=none&gc=1"
run blank_$r "$U?mode=add&n=5870&gc=1"
run new_$r "$U?mode=new&n=5870&gc=1"
run url_$r "$U?mode=url&n=5870&gc=1"
done
