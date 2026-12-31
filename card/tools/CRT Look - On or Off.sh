#!/bin/bash
# Old-TV scanlines for home consoles and arcade (handhelds stay sharp). Run again to turn it off.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
if [ -f "$DIR/.r36s/crt-state.json" ]; then m=off; else m=on; fi
{ echo "  CRT LOOK"; echo "  ============================================"; $SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/extras.py" crt $m 2>&1; } > /tmp/r36s-crt.txt
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" 2>/dev/null
show_screen /tmp/r36s-crt.txt 8
