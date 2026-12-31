#!/bin/bash
# Backs up every save file and memory card on the card into /roms/backups (keeps the newest 7).
# Usage: backup-saves.sh [quiet]
DEST=/roms/backups
# a missed backup runs at the next start: give the menu four quiet minutes first
if [ "$1" = quiet ]; then up=$(cut -d. -f1 /proc/uptime); [ "$up" -lt 240 ] && sleep $((240 - up)); fi
mkdir -p "$DEST"
STAMP=$(date +%Y-%m-%d_%H%M)
LIST=$(mktemp)
for R in /roms /roms2; do
  [ -d "$R" ] || continue
  find "$R" -xdev -path "$DEST" -prune -o -type f \( -iname '*.srm' -o -iname '*.sav' -o -iname '*.state' -o -iname '*.state[0-9]*' -o -iname '*.state.auto' \
    -o -iname '*.mcd' -o -iname '*.mcr' -o -iname '*.dsv' -o -iname '*.eep' -o -iname '*.fla' -o -iname '*.sra' -o -iname '*.mpk' \
    -o -iname '*.nv' -o -iname '*.rtc' -o -iname '*.vmu' -o -iname '*.vms' -o -iname '*.bin.sav' \) -print 2>/dev/null >> "$LIST"
  # PSP saves live in folders
  for d in "$R"/psp/PSP/SAVEDATA "$R"/psp/ppsspp/PSP/SAVEDATA; do [ -d "$d" ] && find "$d" -type f >> "$LIST"; done
done
for d in /home/ark/.config/retroarch/saves /home/ark/.config/retroarch32/saves /home/ark/.config/retroarch/states; do
  [ -d "$d" ] && find "$d" -type f >> "$LIST"
done
N=$(wc -l < "$LIST")
if [ "$N" -eq 0 ]; then echo "  no save files found"; rm -f "$LIST"; exit 0; fi
OUT="$DEST/saves-$STAMP.tar.gz"
tar -czf "$OUT" -T "$LIST" 2>/dev/null
rm -f "$LIST"
# keep the newest 7 backups
ls -1t "$DEST"/saves-*.tar.gz 2>/dev/null | tail -n +8 | while read -r old; do rm -f "$old"; done
echo "  backed up $N save files -> backups/$(basename "$OUT") ($(du -h "$OUT" | cut -f1))"
