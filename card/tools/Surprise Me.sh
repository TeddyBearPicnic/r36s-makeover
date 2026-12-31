#!/bin/bash
# Picks a well-rated game you've never really played and starts it. Press it again for another.
DIR="$(cd "$(dirname "$0")" && pwd)"; R36="$DIR/.r36s"; [ -d "$R36" ] || R36="$(dirname "$DIR")/.r36s"
. "$R36/lib.sh"
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
IFS=$'\t' read -r rom name sys < <(python3 "$R36/picker.py" surprise "${roots[@]}" 2>/dev/null)
cls
if [ -z "$rom" ]; then say "  Couldn't find a game to suggest."; sleep 3; cls; exit 0; fi
say ""; say "  Surprise!  $name"; say "  ($sys)  - starting in 3 seconds..."; sleep 3
python3 "$R36/launcher.py" "$rom" || { say "  Couldn't start it from here."; sleep 4; }
cls
