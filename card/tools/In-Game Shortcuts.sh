#!/bin/bash
# Every RetroArch shortcut on this R36S, read from its own settings (so it is always right).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
python3 "$DIR/.r36s/extras.py" hotkeys > /tmp/r36s-hotkeys.txt 2>&1
show_screen /tmp/r36s-hotkeys.txt 20
