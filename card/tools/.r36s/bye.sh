#!/bin/bash
# The R36S is going off: says bye in the look of the theme (only when it really goes off, not on a restart).
LIB="${R36S_LIB:-/usr/local/lib/r36s}"; ARK="${ARK_HOME:-/home/ark}"
[ -f "$ARK/.config/r36s-bootscreens" ] || exit 0
jobs="$(systemctl list-jobs --no-legend 2>/dev/null)"
case "$jobs" in *poweroff.target*|*halt.target*) off=1 ;; *reboot.target*) off=0 ;; *) exit 0 ;; esac
"${R36S_MODE:-/usr/local/bin/r36s-thememode}" off >/dev/null 2>&1
if [ "$off" = 1 ]; then
  th=$(grep -o 'name="ThemeSet" value="[^"]*"' "$ARK/.emulationstation/es_settings.cfg" 2>/dev/null | head -1 | sed 's/.*value="//;s/"$//')
  [ -d "$LIB/boot/$th" ] && [ -f "$LIB/made/bye.avi" ] && timeout 5 ffplay -loglevel quiet -autoexit "$LIB/made/bye.avi" >/dev/null 2>&1
fi
exit 0
