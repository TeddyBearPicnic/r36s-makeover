#!/bin/bash
# Turns on RetroAchievements (trophies for retro games) in RetroArch.
# 1. Make a free account at retroachievements.org.
# 2. On your PC, open tools/retroachievements.txt on the card and fill in your username and password.
# 3. Run this. Achievements need Wi-Fi, so the R36S needs a USB Wi-Fi adapter plugged in when you play.
# Run it with the file empty (or deleted) to switch achievements off again.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"; . "$DIR/.r36s/ra.sh"
F="$DIR/retroachievements.txt"
U=$(grep -i '^ *username *=' "$F" 2>/dev/null | head -1 | sed 's/^[^=]*= *//;s/[[:space:]]*$//')
P=$(grep -i '^ *password *=' "$F" 2>/dev/null | head -1 | sed 's/^[^=]*= *//;s/[[:space:]]*$//')
cls
if [ -z "$U" ]; then
  ra_set cheevos_enable false
  say "  RetroAchievements: OFF"
  say "  (To turn it on, fill in tools/retroachievements.txt on your PC first.)"
else
  ra_set cheevos_enable true; ra_set cheevos_username "$U"
  [ -n "$P" ] && ra_set cheevos_password "$P"
  ra_set cheevos_hardcore_mode_enable false
  # the password has been handed to RetroArch - don't leave it lying on the card
  [ -n "$P" ] && sed -i 's/^\( *[Pp]assword *=\).*/\1 (saved in RetroArch - you can leave this empty)/' "$F"
  say "  RetroAchievements: ON for $U"
  say "  Plug in a USB Wi-Fi adapter and connect to Wi-Fi - RetroArch"
  say "  signs you in when a game starts and pops up each achievement you unlock."
fi
fix_owner
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" "$ARK/.config/retroarch32" 2>/dev/null
sleep 6; cls
exit 0
