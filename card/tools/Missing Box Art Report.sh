#!/bin/bash
# Shows which consoles have games with no picture, and writes the full list to missing-art.txt.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
say "Looking for games without pictures..."
python3 "$DIR/.r36s/extras.py" missingart > /tmp/r36s-missingart.txt 2>&1
show_screen /tmp/r36s-missingart.txt 20
