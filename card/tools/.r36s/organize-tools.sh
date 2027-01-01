#!/bin/bash
# Sorts the R36S tools into three folders so the Tools list stays short.
T="$(dirname "$(cd "$(dirname "$0")" && pwd)")"
mv_to() { local d="$T/$1"; shift; mkdir -p "$d"; for f in "$@"; do [ -f "$T/$f" ] && mv -f "$T/$f" "$d/$f"; done; }
mv_to "Looks and Modes" "Theme - Lumen.sh" "Theme - Cozy.sh" "Theme - Whiskers.sh" "Theme - Folio.sh" "Theme - Noir.sh" "Theme - Aeolus.sh" "Theme Mode - Auto (sunrise to sunset).sh" \
  "Theme Mode - Always Light.sh" "Theme Mode - Always Dark.sh" "Night Dimming - On or Off.sh" \
  "Shelves on Home Screen - On or Off.sh" "Pixel Perfect Handhelds - On or Off.sh" "Auto Resume - On or Off.sh" \
  "Motion Style - Glide or Calm or Snappy.sh" "R36S Menu Upgrade - Install.sh" "R36S Menu Upgrade - Undo.sh" \
  "Boot and Loading Screens - Theme or Original.sh" \
  "Home Screen Order - Played or A-Z or Original.sh" "Theme Shuffle - Daily On or Off.sh" "CRT Look - On or Off.sh" "Quiet Boot - On or Off.sh" "Menu Music.sh" "Your Name.sh"
mv_to "Play and Stats" "Continue Last Game.sh" "Surprise Me.sh" "Play Stats.sh" "Export Library List.sh" \
  "Sleep Timer - Off 15 30 or 60 min.sh" "Rewind - On or Off.sh" "RetroAchievements - Sign In.sh" \
  "Year in Review.sh" "Library Catalog for PC.sh" "Collect Screenshots.sh" "In-Game Shortcuts.sh" "Fast Forward - On or Off.sh" "Play Time Limit - Off 1h 2h 3h.sh"
mv_to "Saves and Health" "Backup Saves Now.sh" "Restore Saves.sh" "Undo Last Save.sh" "Battery and Storage.sh" "Tidy Duplicates.sh" "Undo Tidy Duplicates.sh" \
  "BIOS Check.sh" "Game File Check.sh" "Favourites - Backup.sh" "Favourites - Restore.sh" "Button Tester.sh" "Wi-Fi Off During Games - On or Off.sh" \
  "Missing Box Art Report.sh" "Game Sound - Steady Pitch On or Off.sh"
# retired: Tidy Duplicates finds the same copies and can also tidy (and undo) them
rm -f "$T/Find Duplicate Games.sh" "$T/Play and Stats/Find Duplicate Games.sh" "$T/Saves and Health/Find Duplicate Games.sh"
echo "  tools sorted into: Looks and Modes / Play and Stats / Saves and Health"
# replaced in round 12: the sun decides light and dark, and Fn + the shoulder buttons do fast forward and rewind
for f in "Theme Mode - Auto (light 8am-8pm).sh" "Rewind - On or Off.sh" "Fast Forward - On or Off.sh"; do rm -f "$T/$f" "$T/Looks and Modes/$f" "$T/Play and Stats/$f" "$(dirname "$T")/ports/R36S Tools/Looks and Modes/$f" "$(dirname "$T")/ports/R36S Tools/Play and Stats/$f"; done
# descriptions for every tool, and the R36S Tools folder in Ports (the menu skips Ports sub-folders it is not told about)
[ -f "$(dirname "$0")/toolsmenu.py" ] && python3 "$(dirname "$0")/toolsmenu.py" 2>/dev/null
chown "$(stat -c %U /home/ark 2>/dev/null || echo ark):$(stat -c %G /home/ark 2>/dev/null || echo ark)" /roms/ports/gamelist.xml /opt/system/gamelist.xml 2>/dev/null
