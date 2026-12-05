#!/bin/bash
# named-desktop.sh : a desktop that names its interface font (KDE's kdeglobals, read by Qt's own
# KDE theme under a virtual X display): pages, the interface and what a page finds, before
# (APP=/work/base) and after. Run inside the chroot as the tester, with run.sh at /opt/fp.
H=/opt/fp/hooks; O=/opt/fp/out
export XDG_CURRENT_DESKTOP=KDE KDE_SESSION_VERSION=6 KDE_FULL_SESSION=true
for family in "Noto Sans" "DejaVu Sans"; do
  tag=kde-$(echo $family | tr -d ' ')
  for app in base new; do
    home=/tmp/$tag-$app; mkdir -p $home/.config
    printf '[General]\nfont=%s,10,-1,5,400,0,0,0,0,0,0,0,0,0,0,1\n' "$family" > $home/.config/kdeglobals
    A=; [ $app = base ] && A=APP=/work/base
    for hook in chars qtchars boldfind; do
      xvfb-run -a /opt/fp/run.sh $H/$hook.py $O/$tag-$app-$hook.json $A LEVEL=strict TMO=1800 HOME_AT=$home QPA=xcb
    done
  done
done
