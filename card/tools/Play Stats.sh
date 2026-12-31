#!/bin/bash
# Your most played and recently played games, total play time, biggest libraries.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
if command -v python3 >/dev/null 2>&1; then
  python3 "$DIR/.r36s/playstats.py" "${roots[@]}" > "$DIR/Play Stats.txt" 2>&1
else
  echo "  Play Stats needs python3, which this system doesn't have." > "$DIR/Play Stats.txt"
fi
show_screen "$DIR/Play Stats.txt" 25
