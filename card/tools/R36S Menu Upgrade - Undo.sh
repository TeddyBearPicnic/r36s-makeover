#!/bin/bash
# Puts the original ArkOS menu program back exactly as it was.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cat > /tmp/r36s-menu-undo.sh <<EOJ
echo "R36S Menu Upgrade - Undo"
bash "$DIR/.r36s/menu/menu.sh" remove
echo "Starting the menu..."
EOJ
cls; say "Putting the original ArkOS menu back..."
sleep 2
with_menu_stopped /tmp/r36s-menu-undo.sh
exit 0
