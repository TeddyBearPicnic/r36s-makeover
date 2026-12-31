#!/bin/bash
# R36S Makeover: console-correct controls, the themes, the day/night schedule and a clean-up - one press.
# Run from ArkOS: Tools > "R36S Makeover - Install". Undo with "R36S Makeover - Undo".
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
STATE="$DIR/.controlfix"; mkdir -p "$STATE"

# 1) controls
bash "$DIR/R36S Control Fix - Install.sh"
cls
say "R36S Makeover - themes, day/night mode and clean-up..."

# 2) remember the current theme once, so Undo can put it back
if [ -f "$SET" ] && [ ! -f "$STATE/prev_theme.txt" ]; then
  get_setting ThemeSet > "$STATE/prev_theme.txt"
  get_setting GamelistViewStyle > "$STATE/prev_view.txt"
fi
if [ -f "$SET" ] && [ ! -f "$STATE/prev_motion.txt" ]; then
  for k in TransitionStyle GameTransitionStyle PowerSaverMode; do v="$(get_setting $k)"; printf '%s ' "${v:--}"; done > "$STATE/prev_motion.txt"
fi

# 3) the rest runs with the menu closed (it would otherwise overwrite the changes)
cat > /tmp/r36s-makeover.sh <<EOJ
. "$DIR/.r36s/lib.sh"
echo "R36S Makeover"
echo
ensure_themes
# keep the R36S menu upgrade current (only if you installed it): new builds are tested before they go in
if [ -f /home/ark/.config/r36s-menu-dir ]; then
  md="\$(cat /home/ark/.config/r36s-menu-dir)"
  if ! cmp -s "$DIR/.r36s/menu/emulationstation.r36s" "\$md/r36s/emulationstation"; then
    bash "$DIR/.r36s/menu/menu.sh" check && bash "$DIR/.r36s/menu/menu.sh" install && echo "  menu upgrade updated"
  fi
fi
bash "$DIR/.r36s/install-scheduler.sh"
bash "$DIR/.r36s/optimize.sh"
case "\$(get_setting ThemeSet)" in
  Cozy|Whiskers) ;;
  *) set_setting ThemeSet Cozy; set_setting GamelistViewStyle automatic ;;
esac
bash "$DIR/.r36s/refresh-shelves.sh"
. "$DIR/.r36s/ra.sh"; ra_set network_cmd_enable true; ra_set savestate_thumbnail_enable true; echo "  battery rescue, reminders and save-state pictures turned on in RetroArch"
# attract-mode screensaver: a slideshow of your game art (only if you never changed the screensaver)
if [ -z "\$(get_setting ScreenSaverBehavior)" ] || [ "\$(get_setting ScreenSaverBehavior)" = dim ]; then
  set_setting ScreenSaverBehavior slideshow; echo "  screensaver: game-art slideshow after 5 minutes"
fi
# Glide motion (smooth sliding pages + zoom-in launch) unless you picked a style with the Motion Style tool
if [ ! -f "$STATE/motion.txt" ]; then
  set_setting TransitionStyle auto; set_setting GameTransitionStyle slide
  [ "\$(get_setting PowerSaverMode)" = instant ] && set_setting PowerSaverMode default
  echo glide > "$STATE/motion.txt"; echo "  motion: Glide (change it with Tools > Motion Style)"
fi
# play modes: looks, twists and cheat lists come in one file
if [ -f "$DIR/.r36s/playpack.zip" ]; then python3 -m zipfile -e "$DIR/.r36s/playpack.zip" "$DIR/.r36s/" && echo "  play modes, looks and cheats unpacked"; fi
# Clear Picture: sharper games on every console, unless you chose something else (My R36S > Clear picture)
python3 "$DIR/.r36s/play.py" --clear-default && echo "  Clear Picture turned on"
bash "$DIR/.r36s/organize-tools.sh"
# menu music dips while a game's video preview plays; Recently Played shelf on (keeps your other shelves)
[ "\$(get_setting VideoLowersMusic)" = false ] && set_setting VideoLowersMusic true && echo "  menu music dips while video previews play"
c="\$(get_setting CollectionSystemsAuto)"; case ",\$c," in *,recent,*|,,) ;; *) set_setting CollectionSystemsAuto "\$c,recent"; echo "  Recently Played shelf turned on" ;; esac
[ -z "\$(get_setting CollectionSystemsAuto)" ] && set_setting CollectionSystemsAuto "favorites,recent" && echo "  Favourites and Recently Played shelves turned on"
# one picture from power-on to the menu (switch back any time: Looks and Modes > Boot and Loading Screens)
if [ ! -f "$STATE/bootlook.txt" ]; then touch /home/ark/.config/r36s-bootscreens; echo on > "$STATE/bootlook.txt"; fi
/usr/local/bin/r36s-thememode boot
/usr/local/bin/r36s-thememode screens && echo "  new start-up look: power-on picture, short film and loading screen"
fix_owner
echo
echo "All done - starting the menu..."
EOJ
say "Closing the menu for a moment to apply everything..."
sleep 2
with_menu_stopped /tmp/r36s-makeover.sh
exit 0
