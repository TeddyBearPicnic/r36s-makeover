#!/bin/bash
# Each press moves the sleep timer on: Off -> 15 min -> 30 min -> 60 min -> Off.
# When it runs out, your game is saved (save state), closed, and the R36S switches off.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cur="$(cat /tmp/r36s-sleep 2>/dev/null | cut -d' ' -f1)"
case "$cur" in 15) next=30 ;; 30) next=60 ;; 60) next=0 ;; *) next=15 ;; esac
$SUDO systemctl stop r36s-sleep.timer r36s-sleep.service >/dev/null 2>&1
LIB=/usr/local/lib/r36s; [ -f "$LIB/sleepnow.sh" ] || LIB="$DIR/.r36s"
cls
if [ "$next" = 0 ]; then
  rm -f /tmp/r36s-sleep
  say "  Sleep timer: OFF"
else
  $SUDO systemd-run --quiet --unit=r36s-sleep --on-active="${next}m" /bin/bash "$LIB/sleepnow.sh" >/dev/null 2>&1
  echo "$next $(date -d "+${next} min" +%H:%M)" > /tmp/r36s-sleep
  say "  Sleep timer: ${next} minutes (switches off at $(date -d "+${next} min" +%H:%M))"
  say "  Your game will be saved first. Press this tool again to change it."
fi
sleep 3; cls
exit 0
