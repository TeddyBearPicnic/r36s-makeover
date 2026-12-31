#!/bin/bash
# Fixes wobbly pitch and crackle in games (audio sync + gentle rate control). Run again to undo.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
if [ -f "$DIR/.r36s/sound-state.json" ]; then m=off; else m=on; fi
{ echo "  GAME SOUND"; echo "  ============================================"; $SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/extras.py" sound $m 2>&1; } > /tmp/r36s-sound.txt
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" "$ARK/.config/retroarch32" 2>/dev/null
show_screen /tmp/r36s-sound.txt 8
