#!/bin/bash
# Hides the text that scrolls at start-up (and the tone that comes with it). Run again to bring it back.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
m=on; for f in /boot/boot.ini /boot/boot/boot.ini /flash/boot.ini; do [ -f "$f" ] && grep -q "systemd.show_status=false" "$f" && m=off; done
{ echo "  QUIET BOOT"; echo "  ============================================"; $SUDO python3 "$DIR/.r36s/extras.py" quietboot $m 2>&1; } > /tmp/r36s-quietboot.txt
sync
show_screen /tmp/r36s-quietboot.txt 8
