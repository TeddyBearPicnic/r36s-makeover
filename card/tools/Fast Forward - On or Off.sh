#!/bin/bash
# Fast forward through slow parts: hotkey + a spare button toggles 3x speed. Run again to turn it off.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
if [ -f "$DIR/.r36s/ff-state.json" ]; then m=off; else m=on; fi
{ echo "  FAST FORWARD"; echo "  ============================================"; $SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/extras.py" ff $m 2>&1; } > /tmp/r36s-ff.txt
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" "$ARK/.config/retroarch32" 2>/dev/null
show_screen /tmp/r36s-ff.txt 8
