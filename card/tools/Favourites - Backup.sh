#!/bin/bash
# Saves your favourite stars to favourites-backup.txt (they can be lost when game lists are re-scraped).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
python3 "$DIR/.r36s/extras.py" favs-backup > /tmp/r36s-favs.txt 2>&1
show_screen /tmp/r36s-favs.txt 5
