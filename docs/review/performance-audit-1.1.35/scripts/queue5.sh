#!/bin/bash
cd /opt/audit; mkdir -p results/q5; chmod 777 results/q5
while [ ! -f results/rk1/DONE ]; do sleep 10; done
python3 bin/bench.py ike results/q5/epl_frames.json --app /opt/audit/apps/prof2 --settle 120 --hook /opt/audit/hooks/fpprof.py --env REPS=4 "LEVELS=off balanced strict" > results/q5/epl_frames.txt 2>&1
python3 bin/bench.py ike results/q5/settings.json --app /opt/audit/apps/svg136 --settle 90 --hook /opt/audit/hooks/settings_prof.py --env REPS=6 > results/q5/settings.txt 2>&1
python3 bin/bench.py ike results/q5/grab.json --app /opt/audit/apps/svg136 --settle 80 --hook /opt/audit/hooks/grab_prof.py --env REPS=15 > results/q5/grab.txt 2>&1
echo done > results/q5/DONE
