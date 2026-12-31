#!/bin/bash
# Moving extra copies of the same game out of the way (reversible)...
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
cat > /tmp/r36s-tidy.sh <<EOJ
echo "  Moving extra copies of the same game out of the way (reversible)..."
python3 "$DIR/.r36s/tidy.py" ${roots[*]}
echo "  The game lists refresh when the menu starts again."
sleep 4
EOJ
say "  Moving extra copies of the same game out of the way (reversible)..."
with_menu_stopped /tmp/r36s-tidy.sh
exit 0
