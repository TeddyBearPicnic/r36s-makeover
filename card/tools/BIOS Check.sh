#!/bin/bash
# Checks the BIOS files your consoles need (only for consoles you actually have games for).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
say "Checking BIOS files..."
python3 "$DIR/.r36s/extras.py" bios > /tmp/r36s-bios.txt 2>&1
show_screen /tmp/r36s-bios.txt 20
