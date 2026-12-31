#!/bin/bash
# R36S menu upgrade launcher (sits where the ArkOS menu program used to be).
# Runs the upgraded menu; if it ever crashes it starts the original ArkOS menu instead,
# and after two crashes it stops trying the upgrade until it is installed again.
# Emergency switch: create a file called MENU-UPGRADE-OFF in the tools folder of the card.
D="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
NEW="$D/r36s/emulationstation"
ORIG="$D/arkos/emulationstation"
CFG="${ARK_HOME:-/home/ark}/.config"
FAILS="$CFG/r36s-menu-crashes"
n=$(cat "$FAILS" 2>/dev/null); case "$n" in ''|*[!0-9]*) n=0 ;; esac
off=0
for f in /roms/tools/MENU-UPGRADE-OFF /roms/tools/MENU-UPGRADE-OFF.txt /roms2/tools/MENU-UPGRADE-OFF "$CFG/r36s-menu-off"; do [ -e "$f" ] && off=1; done
if [ -x "$NEW" ] && [ "$n" -lt 2 ] && [ "$off" = 0 ]; then
  "$NEW" "$@"; rc=$?
  case $rc in
    127|132|134|135|136|139)   # could not start, or crashed: fall back to the original menu right away
      echo $((n + 1)) > "$FAILS" 2>/dev/null
      echo "$(date '+%F %T') upgraded menu stopped with code $rc - using the original menu" >> "$CFG/r36s-menu.log" 2>/dev/null
      exec "$ORIG" "$@" ;;
  esac
  exit $rc
fi
exec "$ORIG" "$@"
