#!/bin/bash
# Rewind for 8- and 16-bit games: hold the hotkey + a spare button to step back a few seconds.
# It picks a button that no other shortcut uses, and shows you which one. Run again to turn it off.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
if [ -f "$DIR/.r36s/rewind-state.json" ]; then m=off; else m=on; fi
{ echo "  REWIND"; echo "  ============================================"; $SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/rewind.py" $m 2>&1; } > /tmp/r36s-rewind.txt
fix_owner
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" "$ARK/.config/retroarch32" 2>/dev/null
show_screen /tmp/r36s-rewind.txt 8
