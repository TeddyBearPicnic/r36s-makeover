#!/bin/bash
# Your year on the R36S: play time, top games, streaks - plus a full report on the card to open on a PC or phone.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
say "Counting up your year..."
python3 "$DIR/.r36s/extras.py" wrapped > /tmp/r36s-wrapped.txt 2>&1
show_screen /tmp/r36s-wrapped.txt 20
