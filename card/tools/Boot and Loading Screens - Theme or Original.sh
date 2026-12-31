#!/bin/bash
# Switches between the theme's own boot video + game-loading picture and your original ones.
# Each press flips it. Your originals are kept and put back when you switch to Original.
# (The boot video only changes if your ArkOS plays a logo.mp4 at start-up.)
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
FLAG="$ARK/.config/r36s-bootscreens"
cls
if [ -f "$FLAG" ]; then
  $SUDO rm -f "$FLAG"
  $SUDO r36s-thememode unscreens 2>/dev/null || $SUDO bash "$DIR/.r36s/thememode.sh" unscreens
  say "  Boot and loading screens: ORIGINAL (yours are back)"
else
  $SUDO touch "$FLAG"; fix_owner
  $SUDO r36s-thememode screens 2>/dev/null || $SUDO bash "$DIR/.r36s/thememode.sh" screens
  say "  Boot and loading screens: THEME"
  say "  They follow your theme from now on (all six R36S themes)."
  [ -f /boot/logo.mp4 ] || say "  (This ArkOS doesn't play a boot video, so only the loading picture changes.)"
fi
sleep 4
cls
exit 0
