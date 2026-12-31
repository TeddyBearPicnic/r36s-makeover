#!/bin/bash
# Starts the game you played most recently, straight away.
DIR="$(cd "$(dirname "$0")" && pwd)"; R36="$DIR/.r36s"; [ -d "$R36" ] || R36="$(dirname "$DIR")/.r36s"
. "$R36/lib.sh"
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
IFS=$'\t' read -r rom name sys < <(python3 "$R36/picker.py" last "${roots[@]}" 2>/dev/null)
cls
if [ -z "$rom" ]; then say "  No recently played game yet - play something first!"; sleep 3; cls; exit 0; fi
say ""; say "  Continuing:  $name"; say "  ($sys)"; sleep 2
python3 "$R36/launcher.py" "$rom" || { say "  Couldn't start it from here - find it in Recently Played."; sleep 4; }
cls
