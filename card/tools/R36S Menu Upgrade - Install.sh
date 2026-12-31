#!/bin/bash
# Installs the upgraded menu program: the game-list highlight glides, long names scroll sooner,
# Lumen's home screen gently drifts, and seasons get falling snow, leaves, petals and more.
# Your original ArkOS menu stays on the R36S. If the upgrade ever crashes, the original starts
# instead by itself. "R36S Menu Upgrade - Undo" puts the original back for good.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
M="$DIR/.r36s/menu"
cls
say "R36S Menu Upgrade"
say ""
say "  Testing the upgraded menu on this R36S first..."
if ! $SUDO bash "$M/menu.sh" check; then
  say ""
  say "  The upgraded menu can't run on this ArkOS, so nothing was changed."
  say "  (Details are saved in tools/.r36s/menu/report.txt)"
  sleep 8; cls; exit 0
fi
say "  Test passed."
cat > /tmp/r36s-menu.sh <<EOJ
echo "R36S Menu Upgrade"
echo
if bash "$M/menu.sh" install; then
  echo "  upgraded menu installed - the original is kept as a fallback"
else
  echo "  something went wrong - nothing was switched over (see tools/.r36s/menu/report.txt)"
  sleep 5
fi
echo "Starting the menu..."
EOJ
say "  Closing the menu for a moment to switch it over..."
sleep 2
with_menu_stopped /tmp/r36s-menu.sh
exit 0
