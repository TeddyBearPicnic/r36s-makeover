#!/bin/bash
# Oops button: puts the last game's saves back one session; press again to go further back (up to 5).
# (Every session is snapshotted automatically; the newer save is kept too, so nothing is lost.)
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
$SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/undo_save.py" > /tmp/r36s-undo-save.txt 2>&1
{ echo "  UNDO LAST SAVE"; echo "  ============================================"; cat /tmp/r36s-undo-save.txt; } > /tmp/r36s-undo-screen.txt
show_screen /tmp/r36s-undo-screen.txt 8
