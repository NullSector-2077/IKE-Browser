#!/bin/bash
cd /opt/audit; mkdir -p results/fm2
run() { n=$1; shift; python3 bin/bench.py minimal results/fm2/$n.json --settle 25 --urls "$@" > results/fm2/$n.txt 2>&1; grep -E "renderer" results/fm2/$n.txt | tr '\n' ' '; echo " <- $n"; }
U=http://127.0.0.1:8000/facemem.html
for r in 1 2; do
run none_$r "$U?mode=none"
run blank_$r "$U?mode=add&n=5870&font=f_blank.ttf"
run big_$r "$U?mode=add&n=5870&font=f_big.ttf"
run tiny_$r "$U?mode=add&n=5870&font=f_tiny.ttf"
run bad_$r "$U?mode=add&n=5870&font=f_bad.bin"
run url_$r "$U?mode=url&n=5870"
done
