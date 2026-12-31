#!/bin/bash
# Sleep timer went off: save the game, say goodnight, close it, then switch the R36S off.
SRC="$(cd "$(dirname "$0")" && pwd)"; . "$SRC/ra.sh" 2>/dev/null
rm -f /tmp/r36s-sleep
if pgrep -x retroarch >/dev/null 2>&1 || pgrep -x retroarch32 >/dev/null 2>&1; then
  ra_cmd "SAVE_STATE"; sleep 1
  ra_cmd "SHOW_MSG Sleep timer: your game is saved. Goodnight - switching off in 15 seconds"
  sleep 15
  ra_cmd "QUIT"; sleep 6
fi
sync
systemctl poweroff
