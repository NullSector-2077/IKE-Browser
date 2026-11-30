#!/bin/bash
# perf of the busiest renderer of a 1-tab Kontrol iframes run. usage: perfk.sh LEVEL PAGE
cd /opt/audit; rm -f /tmp/tabs_done3
nohup python3 bin/bench.py ike results/tabs2/perf_$1.json --urls about:blank --settle 100 --settings "{\"shield_level\": \"$1\"}" --hook /opt/audit/hooks/tabs_scale.py --env NTABS=1 PAGES=$2 DONE_FILE=/tmp/tabs_done3 > /tmp/perfk_bench.out 2>&1 &
sleep 45
M=$(pgrep -n -f "ike_boot.py about:blank")
R=$(python3 -c "
import sys; sys.path.insert(0,'bin'); import procmem
print(max((procmem.cpu_ctx(p)['cpu_s'],p) for p in procmem.tree($M) if procmem.kind(p)=='renderer')[1])")
echo "main $M renderer $R"
perf record -q -g -p $R -o /tmp/perf_$1.data -- sleep 8 > /dev/null 2>&1
perf report -i /tmp/perf_$1.data --stdio --no-children --sort dso,sym 2>/dev/null | grep -E "^\s+[0-9.]+%" | head -25
