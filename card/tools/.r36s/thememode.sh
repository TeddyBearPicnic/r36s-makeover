#!/bin/bash
# r36s-thememode: light theme from sunrise to sunset, dark at night (or always light / always dark).
#   r36s-thememode boot   - before the menu starts: just set the mode
#   r36s-thememode check  - every 5 min: switch if needed, never while a game is running
#   r36s-thememode apply  - switch now (used by the Theme Mode tools)
#   r36s-thememode after  - about a minute after the menu is up: the slow jobs, ready for the next start
#   r36s-thememode look   - the menu saved its settings: if the theme is another one now, change the pictures that go with it
#   r36s-thememode off    - going off: the power-on picture is right for next time
#   r36s-thememode unui   - put back the normal boot splash and spinner
ARK="${ARK_HOME:-/home/ark}"
SET="$ARK/.emulationstation/es_settings.cfg"
CONF="$ARK/.config/r36s-thememode.conf"
LIBDIR="${R36S_LIB:-/usr/local/lib/r36s}"
[ "$1" = check ] && [ -f "$LIBDIR/logger.sh" ] && bash "$LIBDIR/logger.sh" >/dev/null 2>&1

# ---- start-up extras (all quick) -------------------------------------------------------------
# Clock rescue: without a clock battery the R36S can wake up in the past, which muddles "last played"
# and play stats. If the clock is more than an hour behind the newest file we wrote, move it forward.
clockfix() {
  # 1) The PC left the right time on the card (Copy-to-card / Save Sync write it): use it once, if it is fresh
  local pc="/roms/tools/.r36s/clock-from-pc.txt" now t newest=0 f
  now=$(date +%s)
  if [ -f "$pc" ]; then
    t=$(tr -dc '0-9' < "$pc" | head -c 12)
    if [ -n "$t" ] && [ "$t" -gt 1700000000 ]; then
      # only if the R36S is more than 5 minutes off
      if [ $((now - t)) -gt 300 ] || [ $((t - now)) -gt 300 ]; then date -s "@$((t + 120))" >/dev/null 2>&1 && hwclock -w >/dev/null 2>&1; fi
    fi
    mv -f "$pc" "$pc.used" 2>/dev/null
    return 0
  fi
  # 2) Rescue only a clock that was reset (no battery: it starts in an old year). A clock that is merely
  #    off is left alone - pushing it forward from file dates kept a fast clock fast for good.
  [ "$(date +%Y)" -ge 2025 ] && return 0
  for f in "$ARK/.config/r36s-sessions.csv" "$ARK/.config/r36s-playlog.csv" "$ARK/.config/r36s-battery.csv" "$SET" /roms/tools/.r36s/*.sh; do
    [ -f "$f" ] || continue; t=$(stat -c %Y "$f" 2>/dev/null || echo 0); [ "$t" -gt "$newest" ] && newest=$t
  done
  [ "$newest" -gt 0 ] && date -s "@$((newest + 60))" >/dev/null 2>&1 && hwclock -w >/dev/null 2>&1
}
# Theme Shuffle: a different R36S theme each day
shuffle() {
  [ -f "$ARK/.config/r36s-theme-shuffle" ] || return 0
  local stamp="$ARK/.config/r36s-shuffle-day" today pool=() t d n
  today=$(date +%F); [ "$(cat "$stamp" 2>/dev/null)" = "$today" ] && return 0
  for t in Lumen Cozy Whiskers Folio Noir Aeolus; do
    for d in "$ARK/.emulationstation/themes" /roms/themes /roms2/themes; do [ -f "$d/$t/theme.xml" ] && { pool+=("$t"); break; }; done
  done
  [ ${#pool[@]} -gt 1 ] || return 0
  local cur; cur=$(grep -o 'name="ThemeSet" value="[^"]*"' "$SET" 2>/dev/null | head -1 | sed 's/.*value="//;s/"$//')
  n=$(( 10#$(date +%j) % ${#pool[@]} )); [ "${pool[$n]}" = "$cur" ] && n=$(( (n + 1) % ${#pool[@]} ))
  sed -i "s|name=\"ThemeSet\" value=\"[^\"]*\"|name=\"ThemeSet\" value=\"${pool[$n]}\"|" "$SET"
  echo "$today" > "$stamp"
}
# Home Screen Order: rebuilt from ArkOS's console list each start, so ArkOS updates still come through
order() {
  local m; m=$(cat "$ARK/.config/r36s-order" 2>/dev/null)
  [ -n "$m" ] && [ -f "$LIBDIR/extras.py" ] && ARK_HOME="$ARK" python3 "$LIBDIR/extras.py" order "$m" >/dev/null 2>&1
  chown "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.emulationstation/es_systems.cfg" 2>/dev/null
}
# Shelves made after the last start are waiting in ~/.config/r36s-next: copying them takes a moment, making them takes a while
NEXT="$ARK/.config/r36s-next"
shelves_ready() {
  [ -s "$NEXT/names.txt" ] || return 0
  local n; n=$(head -1 "$NEXT/names.txt")
  mkdir -p "$ARK/.emulationstation/collections"
  cp -f "$NEXT"/collections/custom-*.cfg "$ARK/.emulationstation/collections/" 2>/dev/null
  local old; for old in "Playing Now" "My Five Stars" "Born Today" "Finished"; do [ -f "$NEXT/collections/custom-$old.cfg" ] || rm -f "$ARK/.emulationstation/collections/custom-$old.cfg"; done
  [ -f "$LIBDIR/refresh-shelves.sh" ] && ARK_HOME="$ARK" bash "$LIBDIR/refresh-shelves.sh" --names "$n" >/dev/null 2>&1
  rm -rf "$NEXT"
}
if [ "$1" = boot ]; then
  # Only quick things may run here: the menu waits for this script. Everything slow is in "after".
  T0=$(date +%s%N); clockfix; shuffle; shelves_ready
  case "$(cat /roms/tools/.r36s/music-choice.txt 2>/dev/null)" in   # only these two change by themselves
    "Match my theme"|"Time of day") [ -f "$LIBDIR/musicpick.py" ] && ARK_HOME="$ARK" python3 "$LIBDIR/musicpick.py" boot >/dev/null 2>&1 ;;
  esac
fi
PHASE="$1"
MODE=auto; LIGHT_START=""; DARK_START=""; NIGHT_DIM=70      # LIGHT_START and DARK_START (hours) in the settings file win over the sun
if [ -f "$CONF" ]; then   # read KEY=value lines without executing the file
  v=$(sed -n 's/^MODE=\([a-z]*\).*/\1/p' "$CONF" | tail -1); [ -n "$v" ] && MODE="$v"
  v=$(sed -n 's/^LIGHT_START=\([0-9]*\).*/\1/p' "$CONF" | tail -1); [ -n "$v" ] && LIGHT_START="$v"
  v=$(sed -n 's/^DARK_START=\([0-9]*\).*/\1/p' "$CONF" | tail -1); [ -n "$v" ] && DARK_START="$v"
  v=$(sed -n 's/^NIGHT_DIM=\([0-9]*\).*/\1/p' "$CONF" | tail -1); [ -n "$v" ] && NIGHT_DIM="$v"
fi
THEME=$(grep -o 'name="ThemeSet" value="[^"]*"' "$SET" 2>/dev/null | head -1 | sed 's/.*value="//;s/"$//')
RES="$ARK/.emulationstation/resources"
UIFILES="splash.svg busy_0.svg busy_1.svg busy_2.svg busy_3.svg"

# Themed boot splash + loading spinner. The menu reads these from ~/.emulationstation/resources,
# so the files of whichever theme is active (and today's holiday splash) are copied there.
# Anything that was there before is kept in resources/.r36s-orig and put back by unui / Undo.
ui() {
  local src="" d f season
  for d in "$ARK/.emulationstation/themes" /roms/themes /roms2/themes; do
    [ -d "$d/$THEME/_inc/ui" ] && { src="$d/$THEME/_inc/ui"; break; }
  done
  [ -n "$src" ] || { unui; return 0; }
  mkdir -p "$RES/.r36s-orig"
  for f in $UIFILES; do
    if [ -f "$RES/$f" ] && ! grep -qx "$f" "$RES/.r36s-placed" 2>/dev/null; then cp -f "$RES/$f" "$RES/.r36s-orig/$f"; fi
  done
  season=$(grep -o 'name="subset.season" value="[^"]*"' "$SET" 2>/dev/null | sed 's/.*value="//;s/"$//')
  if [ -n "$season" ] && [ -f "$src/splash-$season.svg" ]; then cp -f "$src/splash-$season.svg" "$RES/splash.svg"
  else cp -f "$src/splash.svg" "$RES/splash.svg"; fi
  for f in busy_0.svg busy_1.svg busy_2.svg busy_3.svg; do cp -f "$src/$f" "$RES/$f"; done
  printf '%s\n' $UIFILES > "$RES/.r36s-placed"
  if [ -f "$BOOTS/$THEME/plain.jpg" ]; then local k; k=$(bootkey); cmp -s "$BOOTS/$THEME/$k.jpg" "$RES/r36s-boot.jpg" || cp -f "$BOOTS/$THEME/$k.jpg" "$RES/r36s-boot.jpg"
  else rm -f "$RES/r36s-boot.jpg"; fi
  if [ "$PHASE" != boot ]; then screens; ramenu; fi      # these write to the card: after the menu is up
  chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$RES" 2>/dev/null
}
# Boot video + game-loading picture that match the theme (only after you turn it on with the
# "Boot and Loading Screens" tool). Your own files are kept as logo-original.mp4 / .r36s-orig/loading.jpg.
BOOTFLAG="$ARK/.config/r36s-bootscreens"
BOOTS="$LIBDIR/boot"      # one picture per theme and season: power-on picture, 1.5 s film, menu loading screen
bootkey() {
  local sea; sea=$(grep -o 'name="subset.season" value="[^"]*"' "$SET" 2>/dev/null | sed 's/.*value="//;s/"$//;s/-motion$//')
  if [ -n "$sea" ] && [ -f "$BOOTS/$THEME/$sea.jpg" ]; then echo "$sea"; else echo plain; fi
}
# The power-on picture (logo.bmp) and film (logo.mp4) on the boot partition
bootlook() {
  [ -w /boot ] && [ -f "$BOOTS/$THEME/plain.mp4" ] || return 1
  local k film r pic="$LIBDIR/made/hello.bmp"; k=$(bootkey); film="$BOOTS/$THEME/$k.mp4"
  # the hello and the goodbye, with the name from tools/your-name.txt
  if python3 "$LIBDIR/hello.py" make "$THEME" "$k" >/dev/null 2>&1; then [ -n "$(python3 "$LIBDIR/hello.py" name 2>/dev/null)" ] && film="$LIBDIR/made/hello.avi"
  else gzip -dc "$BOOTS/$THEME/$k.bmp.gz" > /tmp/r36s-logo.bmp 2>/dev/null; pic=/tmp/r36s-logo.bmp; fi
  for r in /roms /roms2; do [ -s "$r/tools/start-video.mp4" ] && { film="$r/tools/start-video.mp4"; break; }; done      # your own start-up film wins, in every theme
  if [ -f /boot/logo.mp4 ]; then
    [ -f /boot/logo-original.mp4 ] || cp -f /boot/logo.mp4 /boot/logo-original.mp4
    cmp -s "$film" /boot/logo.mp4 || { cp -f "$film" /boot/logo.mp4.new && mv -f /boot/logo.mp4.new /boot/logo.mp4; }
  fi
  if [ -f /boot/logo.bmp ] && [ "$(stat -c %s "$pic" 2>/dev/null)" = 921654 ]; then
    [ -f /boot/logo-original.bmp ] || cp -f /boot/logo.bmp /boot/logo-original.bmp
    cmp -s "$pic" /boot/logo.bmp || { cp -f "$pic" /boot/logo.bmp.new && mv -f /boot/logo.bmp.new /boot/logo.bmp; }
  fi
  rm -f /tmp/r36s-logo.bmp; return 0
}
screens() {
  [ -f "$BOOTFLAG" ] || return 0
  local src="" d li
  for d in "$ARK/.emulationstation/themes" /roms/themes /roms2/themes; do
    [ -d "$d/$THEME/_inc/boot" ] && { src="$d/$THEME/_inc/boot"; break; }
  done
  [ -n "$src" ] || return 0
  for li in /roms/launchimages /roms2/launchimages; do
    [ -d "$li" ] || continue
    mkdir -p "$li/.r36s-orig"
    [ -f "$li/loading.jpg" ] && [ ! -f "$li/.r36s-orig/loading.jpg" ] && cp -f "$li/loading.jpg" "$li/.r36s-orig/loading.jpg"
    local lo="$src/loading.jpg"; [ -f "$BOOTS/$THEME/loading/loading.jpg" ] && lo="$BOOTS/$THEME/loading/loading.jpg"
    cmp -s "$lo" "$li/loading.jpg" || cp -f "$lo" "$li/loading.jpg"
  done
  if bootlook; then :
  elif [ -f /boot/logo.mp4 ] && [ -w /boot ]; then
    local sea vid
    sea=$(grep -o 'name="subset.season" value="[^"]*"' "$SET" 2>/dev/null | sed 's/.*value="//;s/"$//;s/-motion$//')
    vid="$src/logo.mp4"; [ -n "$sea" ] && [ -f "$src/logo-$sea.mp4" ] && vid="$src/logo-$sea.mp4"   # snow, pumpkins-glow, hearts...
    [ -f /boot/logo-original.mp4 ] || cp -f /boot/logo.mp4 /boot/logo-original.mp4
    cmp -s "$vid" /boot/logo.mp4 || cp -f "$vid" /boot/logo.mp4
  fi
  sync
}
# RetroArch's own in-game menu picks colours that suit the theme and the light/dark mode
ramenu() {
  [ -f "$LIBDIR/ra.sh" ] || return 0
  . "$LIBDIR/ra.sh"
  local m oz rg
  m="${WANT:-}"; [ -n "$m" ] || m=$(grep -o 'name="ThemeColorSet" value="[^"]*"' "$SET" 2>/dev/null | sed 's/.*value="//;s/"$//')
  case "$THEME/$m" in
    Lumen/light) oz=0; rg=19 ;;  Lumen/*) oz=6; rg=26 ;;
    Cozy/light) oz=9; rg=21 ;;   Cozy/*) oz=3; rg=20 ;;
    Whiskers/light) oz=9; rg=18 ;; Whiskers/*) oz=4; rg=17 ;;
    Folio/light) oz=0; rg=19 ;;   Folio/*) oz=1; rg=26 ;;
    Noir/light) oz=0; rg=19 ;;    Noir/*) oz=1; rg=26 ;;
    Aeolus/light) oz=0; rg=19 ;;  Aeolus/*) oz=6; rg=26 ;;
    *) return 0 ;;
  esac
  ra_set ozone_menu_color_theme "$oz" >/dev/null 2>&1
  ra_set rgui_menu_color_theme "$rg" >/dev/null 2>&1
  # The bubbles over a game ("Press again to quit"): the theme's own font, light letters on its accent colour: games sit on black, and RetroArch always adds a dark shadow
  local font size ink r g b d f=""
  case "$THEME" in
    Lumen) font=Poppins-Medium.ttf; size=19; ink=ffffff; r=68; g=83; b=214 ;;
    Cozy) font=VT323-Regular.ttf; size=26; ink=fff6e6; r=190; g=78; b=36 ;;
    Whiskers) font=VT323-Regular.ttf; size=26; ink=ffffff; r=104; g=82; b=160 ;;
    Folio) font=Oxygen-Regular.ttf; size=19; ink=ffffff; r=58; g=58; b=66 ;;
    Noir) font=Poppins-Regular.ttf; size=19; ink=fbf6ee; r=163; g=36; b=42 ;;
    Aeolus) font=Poppins-Regular.ttf; size=19; ink=ffffff; r=18; g=101; b=140 ;;
  esac
  for d in "$ARK/.emulationstation/themes" /roms/themes /roms2/themes; do [ -f "$d/$THEME/_inc/fonts/$font" ] && { f="$d/$THEME/_inc/fonts/$font"; break; }; done
  [ -n "$f" ] || return 0
  local kv; for kv in menu_enable_widgets=false video_font_enable=true "video_font_path=$f" video_font_size=$size.000000 video_message_color=$ink video_msg_bgcolor_enable=true video_msg_bgcolor_red=$r video_msg_bgcolor_green=$g video_msg_bgcolor_blue=$b \
    video_msg_bgcolor_opacity=1.000000 video_message_pos_x=0.050123 video_message_pos_y=0.060321; do ra_set "${kv%%=*}" "${kv#*=}" >/dev/null 2>&1; done
}
unscreens() {
  local li
  for li in /roms/launchimages /roms2/launchimages; do
    [ -f "$li/.r36s-orig/loading.jpg" ] && mv -f "$li/.r36s-orig/loading.jpg" "$li/loading.jpg"
    rmdir "$li/.r36s-orig" 2>/dev/null
  done
  [ -f /boot/logo-original.mp4 ] && [ -w /boot ] && mv -f /boot/logo-original.mp4 /boot/logo.mp4
  [ -f /boot/logo-original.bmp ] && [ -w /boot ] && mv -f /boot/logo-original.bmp /boot/logo.bmp
  sync
}
unui() {
  rm -f "$RES/r36s-boot.jpg"
  [ -f "$RES/.r36s-placed" ] || return 0
  local f
  while read -r f; do [ -n "$f" ] && rm -f "$RES/$f"; done < "$RES/.r36s-placed"
  for f in "$RES"/.r36s-orig/*; do [ -f "$f" ] && mv -f "$f" "$RES/"; done
  rm -rf "$RES/.r36s-orig" "$RES/.r36s-placed"
}
[ "$1" = unui ] && { unui; unscreens; exit 0; }
[ "$1" = unscreens ] && { unscreens; exit 0; }

# A few Ubuntu jobs only slow the start-up of a handheld: waiting for the internet, app-store checks, news. Recorded, and put back by Undo.
TRIMMED="$ARK/.config/r36s-trimmed.txt"
trim() {
  [ -f "$TRIMMED" ] && return 0
  : > "$TRIMMED"; local u
  for u in NetworkManager-wait-online.service systemd-networkd-wait-online.service apt-daily.timer apt-daily-upgrade.timer motd-news.timer man-db.timer; do
    [ "$(systemctl is-enabled "$u" 2>/dev/null)" = enabled ] && systemctl disable "$u" >/dev/null 2>&1 && echo "$u" >> "$TRIMMED"
  done
}
untrim() { [ -f "$TRIMMED" ] || return 0; local u; while read -r u; do [ -n "$u" ] && systemctl enable "$u" >/dev/null 2>&1; done < "$TRIMMED"; rm -f "$TRIMMED"; }
[ "$1" = untrim ] && { untrim; exit 0; }

if [ "$1" = look ] || [ "$1" = off ]; then
  NOW="$THEME|$(grep -o 'name="ThemeColorSet" value="[^"]*"' "$SET" 2>/dev/null)|$(grep -o 'name="subset.season" value="[^"]*"' "$SET" 2>/dev/null)|$(cat /roms/tools/your-name.txt /roms2/tools/your-name.txt 2>/dev/null)"; LAST=/run/r36s-look
  [ "$1" = look ] && [ "$(cat "$LAST" 2>/dev/null)" = "$NOW" ] && exit 0
  echo "$NOW" > "$LAST" 2>/dev/null
  case "$THEME" in Lumen|Cozy|Whiskers|Folio|Noir|Aeolus) if [ "$1" = off ]; then screens; else ui; fi ;; *) unui; unscreens ;; esac
  exit 0
fi

# only our themes have light/dark modes; leave any other theme alone (and give back the normal splash)
case "$THEME" in Lumen|Cozy|Whiskers|Folio|Noir|Aeolus) ;; *) unui; unscreens; exit 0 ;; esac

if [ "$MODE" = light ] || [ "$MODE" = dark ]; then
  WANT="$MODE"
else
  # sunrise and sunset, worked out once a day
  SUN="$ARK/.config/r36s-sun.txt"; TODAY="$(date +%F)"; read -r sday rise set < <(cat "$SUN" 2>/dev/null)
  if [ "$sday" != "$TODAY" ] || [ -z "$set" ] || [ /roms/tools/my-place.txt -nt "$SUN" ] || [ /etc/localtime -nt "$SUN" ]; then
    read -r rise set < <(python3 "$LIBDIR/sun.py" 2>/dev/null)
    case "$rise$set" in ''|*[!0-9]*) rise=480; set=1200 ;; esac
    echo "$TODAY $rise $set" > "$SUN" 2>/dev/null; chown "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$SUN" 2>/dev/null
  fi
  [ -n "$LIGHT_START" ] && rise=$((LIGHT_START * 60)); [ -n "$DARK_START" ] && set=$((DARK_START * 60))
  M=$(( $(date +%-H) * 60 + $(date +%-M) ))
  if [ "$M" -ge "$rise" ] && [ "$M" -lt "$set" ]; then WANT=light; else WANT=dark; fi
fi
CUR=$(grep -o 'name="ThemeColorSet" value="[^"]*"' "$SET" 2>/dev/null | head -1 | sed 's/.*value="//;s/"$//')

# Night Comfort: dim the screen when the dark look starts, put it back in the morning.
dim() {
  [ "$NIGHT_DIM" -gt 0 ] 2>/dev/null && [ "$NIGHT_DIM" -lt 100 ] || return 0
  local b; b="${R36S_BACKLIGHT:-$(ls -d /sys/class/backlight/*/ 2>/dev/null | head -1)}"; [ -n "$b" ] || return 0
  local cur saved="$ARK/.config/r36s-daybright"
  cur=$(cat "$b/brightness" 2>/dev/null) || return 0
  if [ "$WANT" = dark ]; then
    [ -f "$saved" ] || echo "$cur" > "$saved"
    local n=$(( cur * NIGHT_DIM / 100 )); [ "$n" -lt 1 ] && n=1
    echo "$n" > "$b/brightness" 2>/dev/null
  elif [ -f "$saved" ]; then
    cat "$saved" > "$b/brightness" 2>/dev/null; rm -f "$saved"
  fi
}

season() {
  local m s cur; m=$(date +%-m)
  case $m in 12|1|2) s=winter;; 3|4|5) s=spring;; 6|7|8) s=summer;; *) s=autumn;; esac
  local md; md=$((10#$(date +%m%d)))
  if   [ "$md" -ge 1020 ] && [ "$md" -le 1031 ]; then s=halloween
  elif [ "$md" -ge 1215 ] && [ "$md" -le 1231 ]; then s=festive
  elif [ "$md" -ge 101 ] && [ "$md" -le 103 ]; then s=newyear
  elif [ "$md" -ge 207 ] && [ "$md" -le 214 ]; then s=valentine; fi
  # with the menu upgrade, winter uses falling snow instead of the still snowflakes (no doubling up)
  [ "$s" = winter ] && [ -f "$ARK/.config/r36s-menu-dir" ] && s=winter-motion
  cur=$(grep -o 'name="subset.season" value="[^"]*"' "$SET" | sed 's/.*value="//;s/"$//')
  [ "$cur" = off ] && return 0          # you turned seasons off in the menu: leave it
  if grep -q 'name="subset.season"' "$SET"; then
    sed -i "s|name=\"subset.season\" value=\"[^\"]*\"|name=\"subset.season\" value=\"$s\"|" "$SET"
  else
    sed -i "s|</config>|<string name=\"subset.season\" value=\"$s\" />\n</config>|" "$SET"
  fi
}

# Smart Shelves change once a day (Game of the Day), so rebuilding them on every start only slows the boot down
# - and they are made after the menu is up, for the next start (making them reads the whole library).
shelves_daily() {
  local stamp="$ARK/.config/r36s-shelves-day" today; today=$(date +%F)
  [ "$(cat "$stamp" 2>/dev/null)" = "$today" ] && return 0
  [ -f "$LIBDIR/refresh-shelves.sh" ] || return 0
  rm -rf "$NEXT.tmp"; mkdir -p "$NEXT.tmp/collections"
  R36S_SHELF_OUT="$NEXT.tmp/collections" nice -n 19 ionice -c3 bash "$LIBDIR/refresh-shelves.sh" --stage > "$NEXT.tmp/names.txt" 2>/dev/null
  if [ -s "$NEXT.tmp/names.txt" ]; then rm -rf "$NEXT"; mv "$NEXT.tmp" "$NEXT"; echo "$today" > "$stamp"; chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$NEXT" "$stamp" 2>/dev/null; else rm -rf "$NEXT.tmp"; fi
}

# How long the last start took, written to the card (tools/boot-report.txt) so it can be read on the PC
bootreport() {
  local out=/roms/tools/boot-report.txt; [ -d /roms/tools ] || return 0
  { echo "R36S start-up report - $(date)"; systemd-analyze 2>/dev/null; echo; echo "MENU"; cat /tmp/r36s-menu-times.txt 2>/dev/null; echo "quick jobs before the menu: $(cat /tmp/r36s-boot-ms 2>/dev/null) ms"
    echo; echo "SLOWEST"; systemd-analyze blame --no-pager 2>/dev/null | head -25; echo; echo "WHAT THE MENU WAITED FOR"; systemd-analyze critical-chain emulationstation.service --no-pager 2>/dev/null | head -20
    echo; echo "WHO SHOWS THE START-UP PICTURE AND FILM"; grep -rIlE 'logo\.(bmp|mp4)|/boot/BMPs' /usr/local/bin /etc/systemd/system /lib/systemd/system /home/ark/*.sh /opt/system /usr/bin/emulationstation 2>/dev/null | head -20
    echo; echo "TURNED OFF TO START FASTER"; cat "$TRIMMED" 2>/dev/null
    echo; echo "SETTINGS FILES OF THE BIG CONSOLES"; ls -la /opt/mupen64plus /opt/drastic /opt/ppsspp /home/ark/.config/mupen64plus /home/ark/.config/ppsspp/PSP/SYSTEM /opt/drastic/config /roms/psp/ppsspp/PSP/SYSTEM 2>/dev/null
  } > "$out" 2>/dev/null
}

write() {
  season
  ui
  touch "$SET"
  if grep -q 'name="ThemeColorSet"' "$SET"; then
    sed -i "s|name=\"ThemeColorSet\" value=\"[^\"]*\"|name=\"ThemeColorSet\" value=\"$WANT\"|" "$SET"
  elif grep -q "</config>" "$SET"; then
    sed -i "s|</config>|<string name=\"ThemeColorSet\" value=\"$WANT\" />\n</config>|" "$SET"
  else
    echo "<string name=\"ThemeColorSet\" value=\"$WANT\" />" >> "$SET"
  fi
  chown "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$SET" 2>/dev/null
}

if [ "$1" = after ]; then
  greet() { [ -f "$LIBDIR/extras.py" ] && ARK_HOME="$ARK" python3 "$LIBDIR/extras.py" greeting >/dev/null 2>&1 && chmod 666 /tmp/r36s-greeting.txt 2>/dev/null; }
  greet; order; screens
  pgrep -x 'retroarch|retroarch32' >/dev/null 2>&1 || ramenu
  bootreport; trim; shelves_daily
  exit 0
fi
[ "$1" = screens ] && { season; ui; exit 0; }
done_ms() { [ -n "$T0" ] && echo $(( ($(date +%s%N) - T0) / 1000000 )) > /tmp/r36s-boot-ms; }

if [ "$CUR" = "$WANT" ]; then
  # nothing to switch; still refresh the daily bits before the menu starts
  if [ "$1" = boot ]; then season; ui; done_ms; fi
  exit 0
fi
# an empty setting already shows the first mode (dark): no need to restart the menu for that
[ -z "$CUR" ] && [ "$WANT" = dark ] && [ "$1" != boot ] && exit 0
if [ "$1" = boot ] || ! systemctl is-active --quiet emulationstation; then
  write; dim; done_ms; exit 0
fi
if [ "$1" != apply ]; then
  # a running game is a child of the menu process: leave it alone and try again in 5 minutes
  for p in $(pidof emulationstation); do
    pgrep -P "$p" >/dev/null 2>&1 && exit 0
  done
  pgrep -f -i 'retroarch|ppsspp|drastic|mupen64plus|scummvm|openbor|pico8|hypseus|solarus|amiberry|dosbox' >/dev/null 2>&1 && exit 0
fi
systemctl stop emulationstation
sleep 1
write
dim
sync
systemctl start emulationstation
