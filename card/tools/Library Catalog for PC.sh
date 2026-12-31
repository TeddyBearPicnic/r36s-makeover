#!/bin/bash
# Makes 'R36S Library.html' on the card: every game with its box art, searchable, to browse on a PC or phone.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
say "Building your library catalog..."
python3 "$DIR/.r36s/extras.py" catalog > /tmp/r36s-catalog.txt 2>&1
show_screen /tmp/r36s-catalog.txt 10
