#!/bin/bash
# interleaved: base, A, C; 4 rounds, a fresh profile each round (2 starts each: the font cache made at the first)
cd /tmp
for r in 1 2 3 4; do for v in base A C; do
  vv=$v; [ $v = base ] && vv=
  IKE_TEST_APP=/work/ike-font FONTX_VARIANT=$vv STARTS=2 timeout 600 python3 /opt/audit/fontexp/frames.py /opt/audit/fontexp/s_${v}_$r.json > /opt/audit/fontexp/s_${v}_$r.txt 2>&1
  echo "$(date +%T) $v $r $(tail -1 /opt/audit/fontexp/s_${v}_$r.txt)" >> /opt/audit/fontexp/series.log
done; done
echo DONE >> /opt/audit/fontexp/series.log
