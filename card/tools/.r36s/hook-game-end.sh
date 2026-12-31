#!/bin/bash
# Menu hook: the game just closed. Logs the session and snapshots that game's saves (in the background).
ARK="${ARK_HOME:-/home/ark}"
# Wi-Fi back on if it was switched off for the game
[ -f /tmp/r36s-wifi-was-on ] && { rm -f /tmp/r36s-wifi-was-on; (sudo nmcli radio wifi on >/dev/null 2>&1 &); }
[ -f /tmp/r36s-current-game ] || exit 0
IFS=$'\t' read -r START ROM < /tmp/r36s-current-game
rm -f /tmp/r36s-current-game
END=$(date +%s); MIN=$(( (END - START) / 60 ))
[ $((END - START)) -lt 30 ] && exit 0
SYS=$(basename "$(dirname "$ROM")")
mkdir -p "$ARK/.config"
printf '%s,%s,%s,%s\n' "$START" "$MIN" "$SYS" "$(basename "$ROM" | tr ',' ' ')" >> "$ARK/.config/r36s-sessions.csv"
# summary pop-up when you are back in the menu ("Chrono Trigger · 42m this time · 12h in total") + fresh greeting
[ -f /usr/local/lib/r36s/extras.py ] && ARK_HOME="$ARK" python3 /usr/local/lib/r36s/extras.py after-game "$ROM" >/dev/null 2>&1
(
  DIR=$(dirname "$ROM"); STEM=$(basename "${ROM%.*}")
  # Play time for the game details (read by the R36S menu upgrade)
  awk -F, -v s="$SYS" -v g="$(basename "$ROM" | tr ',' ' ')" '$3==s && $4==g {m+=$2; n++} END {
      if (n == 0) exit 1
      t = (m >= 60) ? sprintf("%dh %02dm", m/60, m%60) : sprintf("%dm", m)
      printf " Played %s \xc2\xb7 %d session%s \n", t, n, (n == 1 ? "" : "s") }' "$ARK/.config/r36s-sessions.csv" > "/tmp/r36s-pt.$$" \
    && mkdir -p "$DIR/media/playtime" && cp -f "/tmp/r36s-pt.$$" "$DIR/media/playtime/$STEM.txt"
  rm -f "/tmp/r36s-pt.$$"
  # "Where you left off": the newest save-state screenshot RetroArch made for this game
  shot=$(ls -1t "$DIR/$STEM".state*.png "$ARK"/.config/retroarch/states/"$STEM".state*.png 2>/dev/null | head -1)
  if [ -n "$shot" ]; then mkdir -p "$DIR/media/resume" && cp -f "$shot" "$DIR/media/resume/$STEM.png"; fi
  DEST="/roms/backups/snapshots/$SYS/$STEM/$(date +%Y%m%d-%H%M%S)"
  found=0
  for f in "$DIR/$STEM".* "$ARK"/.config/retroarch/saves/"$STEM".* "$ARK"/.config/retroarch/states/"$STEM".*; do
    [ -f "$f" ] || continue
    case "${f,,}" in *.srm|*.sav|*.state|*.state[0-9]*|*.state.auto|*.mcd|*.mcr|*.dsv|*.eep|*.fla|*.sra|*.mpk|*.nv|*.rtc) ;; *) continue;; esac
    mkdir -p "$DEST"; cp -p "$f" "$DEST/"; found=1
  done
  if [ "$found" = 1 ]; then
    ls -1d "/roms/backups/snapshots/$SYS/$STEM"/*/ 2>/dev/null | sort -r | tail -n +6 | while read -r old; do rm -rf "$old"; done
  fi
) >/dev/null 2>&1 &
exit 0
