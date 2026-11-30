#!/bin/bash
# Starts a headless KDE Plasma (KWin Wayland, virtual output 2560x1440) for user tester.
export XDG_RUNTIME_DIR=/run/user/1500
mkdir -p $XDG_RUNTIME_DIR; chmod 700 $XDG_RUNTIME_DIR
cd ~
pkill -u tester dbus-daemon; rm -f $XDG_RUNTIME_DIR/bus; dbus-daemon --session --address=unix:path=$XDG_RUNTIME_DIR/bus --fork --print-address > /tmp/dbus.addr
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus
export KWIN_COMPOSE=${KWIN_COMPOSE:-O2}
kwin_wayland --virtual --width 2560 --height 1440 --xwayland --socket wayland-ike > /tmp/kwin.log 2>&1 &
echo $! > /tmp/kwin.pid
sleep 4
WAYLAND_DISPLAY=wayland-ike wayland-info 2>/dev/null | grep -A3 wl_output | head -8
wait $(cat /tmp/kwin.pid) 2>/dev/null; while pgrep -x kwin_wayland >/dev/null; do sleep 30; done
