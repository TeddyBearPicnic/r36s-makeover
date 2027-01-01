#!/bin/bash
# Menu hook: a game is starting. Must be quick.
ROM="${1//\\/}"
case "$ROM" in */tools/*|"") exit 0;; esac
printf '%s\t%s\n' "$(date +%s)" "$ROM" > /tmp/r36s-current-game
# The button page for this game or console (Fn + Y): a ready-made picture in the theme's look. RetroArch loads it when it starts.
[ -f /usr/local/lib/r36s/guide.sh ] && . /usr/local/lib/r36s/guide.sh "$ROM" 2>/dev/null
# "Have a good game", "Good luck!"...: another picture each time, in the look of the theme you have now
ES="${ARK_HOME:-/home/ark}"
if [ -f "$ES/.config/r36s-bootscreens" ]; then
  th=""; while IFS= read -r line; do case "$line" in *'"ThemeSet"'*) th="${line#*value=\"}"; th="${th%%\"*}" ;; esac; done < "$ES/.emulationstation/es_settings.cfg"
  pics=("${R36S_LIB:-/usr/local/lib/r36s}/boot/$th/game/"*.jpg)
  if [ -f "${pics[0]}" ]; then
    for r in "${R36S_ROOT:-}/roms" "${R36S_ROOT:-}/roms2"; do [ -d "$r/launchimages" ] && cp -f "${pics[RANDOM % ${#pics[@]}]}" "$r/launchimages/loading.jpg" 2>/dev/null; done
  fi
fi
# R36S extras (in the background so the game starts at full speed):
#  "welcome back" line once RetroArch is up, and Wi-Fi off during games if you turned that on
LIB=/usr/local/lib/r36s
(
  if [ -f "${ARK_HOME:-/home/ark}/.config/r36s-wifi-games" ] && command -v nmcli >/dev/null 2>&1; then
    if [ "$(nmcli radio wifi 2>/dev/null)" = enabled ]; then touch /tmp/r36s-wifi-was-on; sudo nmcli radio wifi off >/dev/null 2>&1; fi
  fi
  [ -f "$LIB/extras.py" ] && [ -f "$LIB/ra.sh" ] || exit 0
  msg="$(python3 "$LIB/extras.py" welcome "$ROM" 2>/dev/null)"; [ -n "$msg" ] || exit 0
  . "$LIB/ra.sh"
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do sleep 1; pgrep -x retroarch >/dev/null 2>&1 || pgrep -x retroarch32 >/dev/null 2>&1 && break; done
  sleep 4; ra_cmd "SHOW_MSG $msg"
) >/dev/null 2>&1 &
exit 0
