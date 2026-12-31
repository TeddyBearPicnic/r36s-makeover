#!/bin/bash
# Puts back the original controls, theme and game lists, and removes the day/night schedule.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
STATE="$DIR/.controlfix"
bash "$DIR/R36S Control Fix - Undo.sh"
cls
PT=""; PV=""
[ -f "$STATE/prev_theme.txt" ] && PT="$(cat "$STATE/prev_theme.txt")"
[ -f "$STATE/prev_view.txt" ] && PV="$(cat "$STATE/prev_view.txt")"
PM=""; [ -f "$STATE/prev_motion.txt" ] && PM="$(cat "$STATE/prev_motion.txt")"
cat > /tmp/r36s-undo.sh <<EOJ
. "$DIR/.r36s/lib.sh"
echo "R36S Makeover - Undo"
python3 "$DIR/.r36s/bigconsoles.py" off >/dev/null 2>&1 && echo "  N64, DS and PSP settings put back"
bash "$DIR/.r36s/remove-scheduler.sh"
[ -f "$DIR/.r36s/menu/menu.sh" ] && bash "$DIR/.r36s/menu/menu.sh" remove
bash "$DIR/.r36s/restore-gamelists.sh"
[ -n "$PT" ] && set_setting ThemeSet "$PT"
[ -n "$PV" ] && set_setting GamelistViewStyle "$PV"
set -- $PM
# '-' means it was never set: go back to the menu's own default
if [ -n "\$1" ]; then
  [ "\$1" = - ] && set_setting TransitionStyle auto || set_setting TransitionStyle "\$1"
  [ "\$2" = - ] && set_setting GameTransitionStyle fade || set_setting GameTransitionStyle "\$2"
  [ "\$3" = - ] || set_setting PowerSaverMode "\$3"
fi
fix_owner
rm -f "$STATE/prev_theme.txt" "$STATE/prev_view.txt" "$STATE/prev_motion.txt" "$STATE/motion.txt" "$STATE/bootlook.txt"
echo "Undo finished - starting the menu..."
EOJ
say "Closing the menu for a moment..."
sleep 2
with_menu_stopped /tmp/r36s-undo.sh
exit 0
