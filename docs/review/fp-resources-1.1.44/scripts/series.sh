#!/bin/bash
# series.sh : the final series. The 30-frame page at each level, the insertions of a frame's
# script, and the start, before (APP=/work/base, the commit without the change) and after,
# interleaved. Run from outside the chroot; fprun is: chroot ... su tester -c "/opt/fp/run.sh $*".
H=/opt/fp/hooks; O=/opt/fp/out
for i in 1 2 3; do
  for level in strict maximum; do
    fprun $H/mem.py $O/res-$level-base-$i.json APP=/work/base LEVEL=$level REPS=5
    fprun $H/mem.py $O/res-$level-new-$i.json LEVEL=$level REPS=5
  done
done
fprun $H/mem.py $O/res-balanced-base-1.json APP=/work/base LEVEL=balanced REPS=5
fprun $H/mem.py $O/res-balanced-new-1.json LEVEL=balanced REPS=5
for level in strict maximum; do
  fprun $H/prof.py $O/prof2-base-$level.json APP=/work/base LEVEL=$level REPS=4
  fprun $H/prof.py $O/prof2-new-$level.json LEVEL=$level REPS=4
done
for i in 1 2 3 4 5; do
  fprun $H/dom.py $O/dom-base-$i.json APP=/work/base LEVEL=balanced
  fprun $H/dom.py $O/dom-new-$i.json LEVEL=balanced
done
for level in strict balanced; do
  for i in 1 2 3; do
    for which in base new; do
      app=/work/ike; [ $which = base ] && app=/work/base
      # the first start of a profile (fontconfig's cache is made), then two more with it
      home=/tmp/ike-start-$level-$which-$i
      for k in first 2 3; do
        fprun $H/start.py $O/start-$level-$which-$i-$k.json APP=$app LEVEL=$level HOME_AT=$home
      done
      archrun rm -rf $home
    done
  done
done
