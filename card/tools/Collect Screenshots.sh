#!/bin/bash
# Copies your in-game screenshots into a 'screenshots' folder on the card, one folder per game, so you can grab them from a PC.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
$SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/extras.py" shots > /tmp/r36s-shots.txt 2>&1
show_screen /tmp/r36s-shots.txt 8
