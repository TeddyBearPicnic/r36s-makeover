#!/bin/bash
# Press any button or move a stick to see that it works. Hold START + SELECT (or wait 20 s) to leave.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
$SUDO python3 "$DIR/.r36s/buttontest.py" > /dev/tty1 2>&1 || { echo "  Could not open the controller." > /tmp/r36s-bt.txt; show_screen /tmp/r36s-bt.txt 4; }
cls
