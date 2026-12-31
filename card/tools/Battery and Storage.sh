#!/bin/bash
# Battery level and health, temperature, and what is filling the SD card.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
OUT=/tmp/r36s-health.txt
{
  echo "  BATTERY & STORAGE"
  echo "  ============================================"
  for b in /sys/class/power_supply/*; do
    [ -f "$b/capacity" ] || continue
    cap=$(cat "$b/capacity"); st=$(cat "$b/status" 2>/dev/null)
    v=$(cat "$b/voltage_now" 2>/dev/null); [ -n "$v" ] && v=" - $(awk "BEGIN{printf \"%.2f\", $v/1000000}")V"
    bar=$(printf '%*s' $((cap / 5)) '' | tr ' ' '#'); pad=$(printf '%*s' $((20 - cap / 5)) '' | tr ' ' '.')
    echo "  Battery   [$bar$pad] $cap%  ($st$v)"
  done
  [ -f "$ARK/.config/r36s-battery.csv" ] && python3 "$DIR/.r36s/battery_eta.py" "$ARK/.config/r36s-battery.csv" 2>/dev/null
  t=$(cat /sys/class/thermal/thermal_zone0/temp 2>/dev/null); [ -n "$t" ] && echo "  CPU temp  $((t / 1000))°C"
  echo
  for R in /roms /roms2; do
    [ -d "$R" ] || continue
    df -h "$R" | awk -v r="$R" 'NR==2{printf "  SD card %s: %s used of %s  (%s free)\n", r, $3, $2, $4}'
  done
  echo
  echo "  BIGGEST FOLDERS"
  du -sm /roms/*/ 2>/dev/null | sort -rn | head -8 | awk '{n=$2; sub("/roms/","",n); sub("/$","",n); printf "   %-16s %6.1f GB\n", n, $1/1024}'
  echo
  [ -d /roms/backups ] && echo "  Save backups: $(ls /roms/backups/saves-*.tar.gz 2>/dev/null | wc -l) kept in backups/ (latest: $(ls -1t /roms/backups/saves-*.tar.gz 2>/dev/null | head -1 | xargs -r basename))"
} > "$OUT" 2>/dev/null
cp "$OUT" "$DIR/Battery and Storage.txt"
show_screen "$OUT" 20
