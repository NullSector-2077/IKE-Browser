#!/bin/bash
cd /opt/audit; mkdir -p results/fm1
run() { n=$1; shift; python3 bin/bench.py minimal results/fm1/$n.json --settle 25 --urls "$@" > results/fm1/$n.txt 2>&1; grep -E "renderer|^minimal" results/fm1/$n.txt | tr '\n' ' '; echo " <- $n"; }
for r in 1 2; do
run none_$r "http://127.0.0.1:8000/facemem.html?mode=none"
run add6k_$r "http://127.0.0.1:8000/facemem.html?mode=add&n=5870"
run new6k_$r "http://127.0.0.1:8000/facemem.html?mode=new&n=5870"
run one6k_$r "http://127.0.0.1:8000/facemem.html?mode=onename&n=5870"
run fr10_$r "http://127.0.0.1:8000/facemem.html?mode=add&n=587&frames=10"
run fr10none_$r "http://127.0.0.1:8000/facemem.html?mode=none&frames=10"
done
