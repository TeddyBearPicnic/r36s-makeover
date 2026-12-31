#!/bin/bash
# Saves every game (system, name, year, genre, players, rating, play count, minutes played, last played)
# to Tools/My Library.csv - open it in Excel, Numbers or Google Sheets.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
cls; say "  Exporting your library..."
n=$(python3 "$DIR/.r36s/library.py" "$DIR/My Library.csv" "${roots[@]}" 2>/dev/null)
say "  Saved $n games to Tools/My Library.csv"; sleep 4; cls
