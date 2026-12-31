#!/bin/bash
# Puts your favourite stars back from favourites-backup.txt.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cat > /tmp/r36s-favr.sh <<EOJ
. "$DIR/.r36s/lib.sh"
python3 "$DIR/.r36s/extras.py" favs-restore
chown "\$(stat -c %U "$ARK"):\$(stat -c %G "$ARK")" /roms/*/gamelist.xml 2>/dev/null
EOJ
say "Restoring favourites..."
with_menu_stopped /tmp/r36s-favr.sh
