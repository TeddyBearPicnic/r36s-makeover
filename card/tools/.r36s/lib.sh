#!/bin/bash
# Shared helpers for the R36S tools. Sourced, not run.
ARK="${ARK_HOME:-/home/ark}"
SET="$ARK/.emulationstation/es_settings.cfg"
SUDO="sudo"; command -v sudo >/dev/null 2>&1 || SUDO=""
[ "$(id -u)" = "0" ] && SUDO=""
R36="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"   # real path, even when run through Options > Tools (a link)
TOOLS="$(dirname "$R36")"
$SUDO chmod 666 /dev/tty1 2>/dev/null

say() { echo "$1"; [ -w /dev/tty1 ] && echo "$1" > /dev/tty1 2>/dev/null; }
# The black text screens take the theme's colours: paper with dark letters while the theme is light, dark with light letters at night.
tty_colors() {
  [ -w /dev/tty1 ] || return 0
  local t m bg fg hi ac dim
  t="$(get_setting ThemeSet)"; m="$(get_setting ThemeColorSet)"; [ "$m" = light ] || m=dark
  case "$t/$m" in
    Lumen/light) bg=f4f5fa fg=3d4350 hi=15171e ac=4453d6 ;; Lumen/dark) bg=10131c fg=aeb6c6 hi=f2f4f8 ac=7c8cff ;;
    Cozy/light) bg=f3e8d6 fg=4a4250 hi=2a2430 ac=c9562a ;; Cozy/dark) bg=221f2d fg=d8cebe hi=f4ecdc ac=f2a65a ;;
    Whiskers/light) bg=f3eff8 fg=4a4452 hi=26222c ac=8a5a00 ;; Whiskers/dark) bg=1c1f36 fg=d4cee0 hi=f2eef8 ac=f5c04a ;;
    Folio/light) bg=f3f3f4 fg=3a3a40 hi=18181b ac=18181b ;; Folio/dark) bg=111113 fg=c9c9cf hi=f1f1f3 ac=f1f1f3 ;;
    Noir/light) bg=efebe4 fg=2e2c2a hi=141414 ac=a3242a ;; Noir/dark) bg=0c0c0c fg=cfcac2 hi=f4f1ec ac=e0464c ;;
    Aeolus/light) bg=eaf2f8 fg=27303f hi=0e1420 ac=12658c ;; Aeolus/dark) bg=0e1420 fg=d6dce6 hi=ffffff ac=5bc0eb ;;
    *) return 0 ;;
  esac
  { printf '\033]P0%s\033]P7%s\033]PF%s\033]P6%s\033]PE%s' $bg $fg $hi $ac $ac
    if [ "$m" = light ]; then printf '\033]P1b3261e\033]P2256b3a\033]P38a5a00\033]P42f56b0\033]P58a3ea8\033]P8%s\033]P9b3261e\033]PA256b3a\033]PB8a5a00\033]PC2f56b0\033]PD8a3ea8' $fg; fi
    printf '\033[0m\033[2J\033[H'; } > /dev/tty1 2>/dev/null
}
cls() { printf "\033c" > /dev/tty1 2>/dev/null; tty_colors; }

get_setting() { grep -o "name=\"$1\" value=\"[^\"]*\"" "$SET" 2>/dev/null | head -1 | sed 's/.*value="//;s/"$//'; }

# set_setting NAME VALUE  (string settings in es_settings.cfg)
set_setting() {
  touch "$SET"
  if grep -q "name=\"$1\"" "$SET"; then
    sed -i "s|name=\"$1\" value=\"[^\"]*\"|name=\"$1\" value=\"$2\"|" "$SET"
  elif grep -q "</config>" "$SET"; then
    sed -i "s|</config>|<string name=\"$1\" value=\"$2\" />\n</config>|" "$SET"
  else
    echo "<string name=\"$1\" value=\"$2\" />" >> "$SET"
  fi
}

fix_owner() { chown "$(stat -c %U "$ARK" 2>/dev/null || echo ark):$(stat -c %G "$ARK" 2>/dev/null || echo ark)" "$SET" 2>/dev/null; }

rom_roots() { for r in /roms /roms2; do [ -d "$r" ] && echo "$r"; done; }

# with_menu_stopped SCRIPTFILE : runs a script as root while EmulationStation is stopped, then restarts it.
# The job runs detached (systemd-run) so it survives the menu closing this tool.
with_menu_stopped() {
  local job="$1"
  cat > /tmp/r36s-job-wrap.sh <<EOW
#!/bin/bash
sleep 1
systemctl stop emulationstation
sleep 1
. "$R36/lib.sh" 2>/dev/null; cls
/bin/bash "$job" > /dev/tty1 2>&1
sync
sleep 2
printf "\033c" > /dev/tty1 2>/dev/null
systemctl start emulationstation
EOW
  chmod +x /tmp/r36s-job-wrap.sh "$job"
  if command -v systemd-run >/dev/null 2>&1 && $SUDO systemd-run --no-block --unit="r36s-job-$$" /bin/bash /tmp/r36s-job-wrap.sh >/dev/null 2>&1; then
    return 0
  fi
  # fallback: run in place; changes show after the next restart
  $SUDO /bin/bash "$job"
  say "Done. Restart the R36S to see the changes."; sleep 3
}

# ensure_themes: unpacks the bundled themes onto the card (only when the bundle changed)
ensure_themes() {
  local dest z name ver ok
  dest="$(dirname "$TOOLS")/themes"
  [ -d /roms/themes ] && case "$TOOLS" in /roms/*|/roms2/*) ;; *) dest=/roms/themes ;; esac
  mkdir -p "$dest"
  # an earlier version could unpack into /opt/system/themes when started from Options > Tools - tidy that up
  local stray
  for stray in /opt/system/themes /opt/system/Tools/../themes; do
    [ -f "$stray/Lumen/.r36s-version" ] || [ -d "$stray/Cozy/_inc" ] || [ -d "$stray/Whiskers/_inc" ] || continue
    [ "$(cd "$stray" 2>/dev/null && pwd -P)" = "$(cd "$dest" && pwd -P)" ] && continue
    echo "  removing a misplaced copy of the themes from $stray"
    $SUDO rm -rf "$stray/Lumen" "$stray/Cozy" "$stray/Whiskers"; $SUDO rmdir "$stray" 2>/dev/null
  done
  for z in "$R36"/theme-*.zip; do
    [ -f "$z" ] || continue
    name="$(basename "$z" .zip)"; name="${name#theme-}"
    ver="$(stat -c %s.%Y "$z")"
    [ "$(cat "$dest/$name/.r36s-version" 2>/dev/null)" = "$ver" ] && continue
    echo "  installing theme $name..."
    # start clean so files from an older version can't linger (only for folders we put there ourselves)
    [ -f "$dest/$name/.r36s-version" ] && $SUDO rm -rf "${dest:?}/$name"
    ok=1
    if command -v unzip >/dev/null 2>&1; then unzip -oq "$z" -d "$dest" || ok=0
    else python3 -m zipfile -e "$z" "$dest" || ok=0; fi
    if [ "$ok" = 1 ]; then echo "$ver" > "$dest/$name/.r36s-version"; else echo "  could not unpack $name (card full?)"; fi
  done
}

# show_screen FILE SECONDS : full-screen text page on the handheld (while a tool runs the menu is hidden)
show_screen() {
  cls
  # the styled, scrollable page (any of A / B / START closes it early); the plain page if that can't run
  if command -v python3 >/dev/null 2>&1 && [ -f "$R36/screen.py" ] && [ -w /dev/tty1 ]; then
    $SUDO python3 "$R36/screen.py" "$1" "$2" > /dev/tty1 2>/dev/null && { cls; return 0; }
  fi
  { printf "\033[1;37m"; cat "$1"; printf "\033[0m\n\n  \033[2m(back to the menu in %ss - saved in Tools as a .txt)\033[0m\n" "$2"; } > /dev/tty1 2>/dev/null || cat "$1"
  sleep "$2"
  cls
}

# set_bool NAME true|false  (bool settings in es_settings.cfg)
set_bool() {
  touch "$SET"
  if grep -q "name=\"$1\"" "$SET"; then
    sed -i "s|<[a-z]* name=\"$1\" value=\"[^\"]*\"|<bool name=\"$1\" value=\"$2\"|" "$SET"
  elif grep -q "</config>" "$SET"; then
    sed -i "s|</config>|<bool name=\"$1\" value=\"$2\" />\n</config>|" "$SET"
  else
    echo "<bool name=\"$1\" value=\"$2\" />" >> "$SET"
  fi
}

# Opened as a page inside the menu (R36S menu upgrade): print plain text only, the menu draws it. No waiting, no black screen.
if [ -n "$R36S_PAGE" ]; then
  say() { echo "$1"; }
  cls() { :; }
  sleep() { :; }
  show_screen() { cat "$1"; }
fi
