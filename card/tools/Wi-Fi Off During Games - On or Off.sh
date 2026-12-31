#!/bin/bash
# Saves battery: Wi-Fi switches off while a game runs and comes back when you quit (leave it off if you use RetroAchievements).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
F="$ARK/.config/r36s-wifi-games"
if [ -f "$F" ]; then rm -f "$F"; msg="Wi-Fi stays as it is during games."; else touch "$F"; msg="Wi-Fi turns off while you play and back on when you quit."; fi
printf "  WI-FI DURING GAMES\n  ============================================\n  %s\n" "$msg" > /tmp/r36s-wifig.txt
show_screen /tmp/r36s-wifig.txt 6
