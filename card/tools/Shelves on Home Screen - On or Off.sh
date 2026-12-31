#!/bin/bash
# Shows Smart Shelves (Game of the Day, Hidden Gems, genres...) as their own entries on the home screen,
# each with its own artwork - or tucks them back inside Collections.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cur=$(grep -o 'name="UseCustomCollectionsSystem" value="[^"]*"' "$SET" | sed 's/.*value="//;s/"$//')
new=false; msg="Shelves will now appear on the home screen."
[ "$cur" = false ] && { new=true; msg="Shelves are back inside Collections."; }
cat > /tmp/r36s-shelfhome.sh <<EOJ
. "$DIR/.r36s/lib.sh"
set_bool UseCustomCollectionsSystem $new
fix_owner
echo "$msg"
EOJ
say "  $msg"
with_menu_stopped /tmp/r36s-shelfhome.sh
exit 0
