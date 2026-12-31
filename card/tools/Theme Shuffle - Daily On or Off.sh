#!/bin/bash
# A different one of the R36S themes every day. Run again to stay on today's theme.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
F="$ARK/.config/r36s-theme-shuffle"
if [ -f "$F" ]; then rm -f "$F"; msg="Theme Shuffle is OFF - you keep today's theme."; else touch "$F"; msg="Theme Shuffle is ON - a new theme every day, chosen when the R36S starts."; fi
printf "  THEME SHUFFLE\n  ============================================\n  %s\n" "$msg" > /tmp/r36s-shuffle.txt
show_screen /tmp/r36s-shuffle.txt 6
