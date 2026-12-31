#!/bin/bash
set -eux
# Exercise real EWMH transitions on an isolated display without signing in.
openbox >/dev/null 2>&1 &
wm=$!
trap 'kill "$wm" "${app:-}" "${helper:-}" 2>/dev/null || true' EXIT
for i in {1..50}; do
    xprop -root _NET_SUPPORTING_WM_CHECK | grep -q 'window id' && break
    sleep .1
done
xmessage -title "Test TV" -geometry 640x400+80+80 "TV" &
app=$!
id=$(xdotool search --sync --name '^Test TV$' | head -1)
xdotool set_window --class yt-tv "$id"
xdotool windowactivate --sync "$id"
xdotool mousemove --window "$id" 300 200
events=$(mktemp)
"$1" > "$events" &
helper=$!
visible() { xdotool search --onlyvisible --name '^YT TV fullscreen control$' >/dev/null; }
full() { xprop -id "$id" _NET_WM_STATE | grep -q _NET_WM_STATE_FULLSCREEN; }
sleep .5
if visible; then exit 1; fi
for mode in enter leave; do
    xdotool mousemove --window "$id" 300 2
    for i in {1..30}; do visible && break; sleep .1; done
    visible
    xdotool click 1
    sleep 1
    if [ "$mode" = enter ]; then full; elif full; then exit 1; fi
    xdotool mousemove --window "$id" 300 200
    sleep .2
done
xdotool mousemove --window "$id" 1 180
sleep .4
visible
xdotool mousemove --window "$id" 320 200
sleep 3
if visible; then exit 1; fi
xdotool mousemove --window "$id" 300 2
sleep .4
visible
xdotool mousemove_relative -- 70 0 click 1
sleep .2
grep -qx settings "$events"
rm -f "$events"
xdotool mousemove --window "$id" 300 200
sleep .8
xdotool mousemove --window "$id" 300 2
sleep .4
visible
xdotool windowminimize "$id"
sleep .6
if visible; then exit 1; fi
echo "Edge overlay, fullscreen round trip, auto-hide and focus checks passed"
