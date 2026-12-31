#!/bin/bash
# Called every 5 minutes by the scheduler: battery history (for the time-left estimate) and
# one daily snapshot of total play time (for Play Stats' week and streak).
ARK="${ARK_HOME:-/home/ark}"; D="$ARK/.config"; mkdir -p "$D"
for b in /sys/class/power_supply/*; do
  [ -f "$b/capacity" ] || continue
  echo "$(date +%s),$(cat "$b/capacity"),$(cat "$b/status" 2>/dev/null)" >> "$D/r36s-battery.csv"
  break
done
[ -f "$D/r36s-battery.csv" ] && [ "$(wc -l < "$D/r36s-battery.csv")" -gt 3000 ] && sed -i '1,1000d' "$D/r36s-battery.csv"
today=$(date +%F)
if ! grep -q "^$today," "$D/r36s-playlog.csv" 2>/dev/null; then
  total=0
  for g in /roms/*/gamelist.xml /roms2/*/gamelist.xml; do
    [ -f "$g" ] || continue
    s=$(grep -o '<gametime>[0-9]*</gametime>' "$g" | grep -o '[0-9]*' | awk '{s+=$1} END{print s+0}')
    total=$((total + s))
  done
  echo "$today,$total" >> "$D/r36s-playlog.csv"
fi

# Battery rescue: at 8% or less while a game is running, save the game's state once and say so.
# Bedtime nudge: one gentle message at 11pm if you're still playing.
SRC="$(cd "$(dirname "$0")" && pwd)"; . "$SRC/ra.sh" 2>/dev/null
if pgrep -x retroarch >/dev/null 2>&1 || pgrep -x retroarch32 >/dev/null 2>&1; then
  cap=""; st=""
  for b in /sys/class/power_supply/*; do [ -f "$b/capacity" ] && { cap=$(cat "$b/capacity"); st=$(cat "$b/status" 2>/dev/null); break; }; done
  if [ -n "$cap" ] && [ "$cap" -le 8 ] && [ "$st" != Charging ] && [ ! -f /tmp/r36s-rescued ]; then
    ra_cmd "SAVE_STATE"; sleep 1; ra_cmd "SHOW_MSG Battery ${cap}% - your game was saved (save state)"
    touch /tmp/r36s-rescued
  fi
  [ "$st" = Charging ] && rm -f /tmp/r36s-rescued
  if [ "$(date +%H)" = 23 ] && [ ! -f "/tmp/r36s-nudge-$(date +%F)" ]; then
    ra_cmd "SHOW_MSG It's 11pm - a good moment to save and rest"; touch "/tmp/r36s-nudge-$(date +%F)"
  fi
fi

# Milestones ("10 hours of Chrono Trigger!") and the daily play-time limit (extras.py tick)
if [ -f "$SRC/extras.py" ] && { pgrep -x retroarch >/dev/null 2>&1 || pgrep -x retroarch32 >/dev/null 2>&1; }; then
  ARK_HOME="$ARK" python3 "$SRC/extras.py" tick 2>/dev/null | while IFS= read -r m; do
    case "$m" in SAVE\|*) ra_cmd "SAVE_STATE"; sleep 1; ra_cmd "SHOW_MSG ${m#SAVE|}" ;; ?*) ra_cmd "SHOW_MSG $m" ;; esac
    sleep 3
  done
fi

# Break reminder: after every full hour of non-stop play, one friendly message.
if pgrep -x retroarch >/dev/null 2>&1 || pgrep -x retroarch32 >/dev/null 2>&1; then
  [ -f /tmp/r36s-play-start ] || date +%s > /tmp/r36s-play-start
  ps0=$(cat /tmp/r36s-play-start); hrs=$(( ($(date +%s) - ps0) / 3600 ))
  if [ "$hrs" -ge 1 ] && [ ! -f "/tmp/r36s-break-$ps0-$hrs" ]; then
    if [ "$hrs" = 1 ]; then msg="You've played for an hour - stretch, blink and sip some water"
    else msg="That's $hrs hours of play - time for a little break?"; fi
    ra_cmd "SHOW_MSG $msg"; touch "/tmp/r36s-break-$ps0-$hrs"
  fi
else
  rm -f /tmp/r36s-play-start
fi

# Menu pop-ups (R36S menu upgrade): low battery and "fully charged"; plus the rotating home-screen greeting
if [ -f "$SRC/extras.py" ]; then
  cap=""; st=""
  for b in /sys/class/power_supply/*; do [ -f "$b/capacity" ] && { cap=$(cat "$b/capacity"); st=$(cat "$b/status" 2>/dev/null); break; }; done
  if [ -n "$cap" ]; then
    if [ "$st" != Charging ] && [ "$st" != Full ] && [ "$cap" -le 15 ] && [ ! -f /tmp/r36s-lowbat-told ]; then
      ARK_HOME="$ARK" python3 "$SRC/extras.py" notify "Battery ${cap}% - time to plug in soon"; touch /tmp/r36s-lowbat-told
    fi
    { [ "$st" = Charging ] || [ "$st" = Full ]; } && rm -f /tmp/r36s-lowbat-told
    if [ "$st" = Charging ]; then touch /tmp/r36s-was-charging
    elif [ "$st" = Full ] && [ -f /tmp/r36s-was-charging ]; then
      rm -f /tmp/r36s-was-charging; ARK_HOME="$ARK" python3 "$SRC/extras.py" notify "Fully charged - unplug any time"
    fi
  fi
  ARK_HOME="$ARK" python3 "$SRC/extras.py" greeting >/dev/null 2>&1
  chmod 666 /tmp/r36s-notify.txt /tmp/r36s-greeting.txt 2>/dev/null
fi

# Battery saver: at 20% or less (not charging) the screen dims a notch; it goes back when you charge.
BL=""; for f in ${R36S_BACKLIGHT:-} /sys/class/backlight/*/brightness; do [ -n "$f" ] && [ -w "$f" ] && { BL="$f"; break; }; done
if [ -n "$BL" ]; then
  cap=""; st=""
  for b in /sys/class/power_supply/*; do [ -f "$b/capacity" ] && { cap=$(cat "$b/capacity"); st=$(cat "$b/status" 2>/dev/null); break; }; done
  cur=$(cat "$BL")
  if [ -n "$cap" ] && [ "$cap" -le 20 ] && [ "$st" != Charging ] && [ ! -f /tmp/r36s-bsave ]; then
    new=$(( cur * 6 / 10 )); [ "$new" -lt 1 ] && new=1
    echo "$cur $new" > /tmp/r36s-bsave; echo "$new" > "$BL"
  elif [ -f /tmp/r36s-bsave ] && { [ "$st" = Charging ] || [ "${cap:-0}" -ge 25 ]; }; then
    read -r was set < /tmp/r36s-bsave
    [ "$cur" = "$set" ] && echo "$was" > "$BL"     # only if you haven't changed it yourself
    rm -f /tmp/r36s-bsave
  fi
fi

# Quiet hours: keeps the volume at or below your limit at night (Control Center)
[ -f "$ARK/.config/r36s-quiethours" ] && [ -f "$SRC/pages.py" ] && ARK_HOME="$ARK" python3 "$SRC/pages.py" quiet >/dev/null 2>&1
