#!/bin/bash
# System tidy-up, run as root with the menu stopped.
R36="$(cd "$(dirname "$0")" && pwd)"
REPORT="$R36/last-optimize.txt"
echo "R36S Optimize - $(date)" > "$REPORT"
log() { echo "$1"; echo "$1" >> "$REPORT"; }
log "Cleaning up the SD card..."
n=0; bytes=0
for R in /roms /roms2; do
  [ -d "$R" ] || continue
  # macOS AppleDouble "._" files (only real ones: magic 00 05 16 07) - they show up as broken games
  while IFS= read -r -d '' f; do
    if [ "$(head -c 4 "$f" 2>/dev/null | od -An -tx1 | tr -d ' \n')" = "00051607" ]; then
      bytes=$((bytes + $(stat -c %s "$f" 2>/dev/null || echo 0))); rm -f "$f" && n=$((n+1))
    fi
  done < <(find "$R" -xdev -type f -name '._*' -print0 2>/dev/null)
  while IFS= read -r -d '' f; do
    bytes=$((bytes + $(stat -c %s "$f" 2>/dev/null || echo 0))); rm -f "$f" && n=$((n+1))
  done < <(find "$R" -xdev -type f \( -name '.DS_Store' -o -name 'Thumbs.db' -o -name 'ehthumbs.db' \) -print0 2>/dev/null)
  for d in .Spotlight-V100 .fseventsd .TemporaryItems; do
    [ -d "${R:?}/$d" ] && rm -rf "${R:?}/$d" && n=$((n+1))
  done
  [ -d "$R/.Trashes" ] && log "  note: $R/.Trashes (Mac trash) left alone - empty the Trash on your Mac to free that space"
done
# the start-up partition: Mac leftovers and old disk-check fragments (never system files)
if [ -d /boot ] && [ -w /boot ]; then
  for f in /boot/._* /boot/FSCK[0-9][0-9][0-9][0-9].REC; do
    [ -f "$f" ] || continue
    case "$f" in /boot/._*) [ "$(head -c 4 "$f" 2>/dev/null | od -An -tx1 | tr -d ' \n')" = "00051607" ] || continue ;; esac
    bytes=$((bytes + $(stat -c %s "$f" 2>/dev/null || echo 0))); rm -f "$f" && n=$((n+1))
  done
  [ -f /boot/.Spotlight-V100 ] && rm -f /boot/.Spotlight-V100 && n=$((n+1))
fi
log "  removed $n junk files ($((bytes/1024)) KB)"
if command -v python3 >/dev/null 2>&1; then
  log "Fixing game lists (names, artwork, broken links)..."
  roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
  python3 "$R36/fix_gamelists.py" "${roots[@]}" | tee -a "$REPORT"
  chown -R "$(stat -c %U /home/ark):$(stat -c %G /home/ark)" /roms/*/gamelist.xml 2>/dev/null
else
  log "  (python3 not found - game list fixes skipped)"
fi
# trim old logs
for f in /home/ark/.emulationstation/es_log.txt.bak /home/ark/.config/retroarch/retroarch.log /home/ark/.config/retroarch32/retroarch.log; do
  [ -f "$f" ] && [ "$(stat -c %s "$f")" -gt 1048576 ] && : > "$f" && log "  trimmed $(basename "$f")"
done
log "Optimize finished."
