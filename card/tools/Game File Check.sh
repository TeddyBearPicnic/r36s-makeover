#!/bin/bash
# Finds empty or damaged game files (broken zips and 7z files) so you know what to re-copy. Changes nothing.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
say "Checking your game files (this can take a minute)..."
python3 "$DIR/.r36s/extras.py" romcheck > /tmp/r36s-romcheck.txt 2>&1
show_screen /tmp/r36s-romcheck.txt 20
