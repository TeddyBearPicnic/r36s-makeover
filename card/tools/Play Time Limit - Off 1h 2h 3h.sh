#!/bin/bash
# A daily play-time budget: a heads-up 10 minutes before, then your game is saved and you get a reminder. Cycles Off, 1h, 2h, 3h.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
F="$ARK/.config/r36s-playlimit"; cur=$(cat "$F" 2>/dev/null)
case "$cur" in "") n=60;; 60) n=120;; 120) n=180;; *) n="";; esac
if [ -n "$n" ]; then echo "$n" > "$F"; msg="Daily play time limit: $((n/60)) hour(s). You get a heads-up 10 minutes before."; else rm -f "$F"; msg="Daily play time limit is OFF."; fi
printf "  PLAY TIME LIMIT\n  ============================================\n  %s\n  (Run this tool again to change it.)\n" "$msg" > /tmp/r36s-limit.txt
show_screen /tmp/r36s-limit.txt 6
