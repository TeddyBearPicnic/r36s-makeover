#!/bin/bash
# R36S Control Fix - installs per-console / per-game control mappings.
# Run from ArkOS: Tools > "R36S Control Fix - Install"
# Undo anytime with "R36S Control Fix - Undo".

SRC="$(cd "$(dirname "$0")" && pwd)/.controlfix"
ARK="${ARK_HOME:-/home/ark}"
SUDO="sudo"; command -v sudo >/dev/null 2>&1 || SUDO=""
BK="$SRC/backup"
LOG="$SRC/installed.txt"

say() {
  echo "$1"
  [ -w /dev/tty1 ] && echo "$1" > /dev/tty1 2>/dev/null
}
$SUDO chmod 666 /dev/tty1 2>/dev/null
printf "\033c" > /dev/tty1 2>/dev/null
say "R36S Control Fix - installing..."

mkdir -p "$BK"
touch "$LOG"

# Back up a file once (keeps the very first original), then record it for undo.
backup_once() {
  local f="$1" b="$BK$1"
  if ! grep -qxF "$f" "$LOG"; then
    if [ -f "$f" ]; then
      mkdir -p "$(dirname "$b")"
      $SUDO cp -p "$f" "$b"
    fi
    echo "$f" >> "$LOG"
  fi
}

remap_dir_for() {
  local cfgdir="$1" rd=""
  [ -f "$cfgdir/retroarch.cfg" ] && rd=$(grep -E '^input_remapping_directory' "$cfgdir/retroarch.cfg" | head -1 | sed -E 's/^[^=]*=[[:space:]]*"?([^"]*)"?.*/\1/')
  case "$rd" in
    ""|default) rd="$cfgdir/config/remaps" ;;
    "~"*) rd="$ARK${rd#\~}" ;;
    ":"*) rd="$cfgdir${rd#:}" ;;
  esac
  echo "$rd"
}

count=0
for cfgdir in "$ARK/.config/retroarch" "$ARK/.config/retroarch32"; do
  [ -d "$cfgdir" ] || continue
  RD="$(remap_dir_for "$cfgdir")"
  say "RetroArch remaps -> $RD"
  for coredir in "$SRC/remaps"/*/; do
    core="$(basename "$coredir")"
    dest="$RD/$core"
    $SUDO mkdir -p "$dest"
    # Force mode: move aside any other remaps in this core folder so they can't override ours.
    for old in "$dest"/*.rmp; do
      [ -f "$old" ] || continue
      [ -f "$coredir$(basename "$old")" ] && continue
      backup_once "$old"
      $SUDO rm -f "$old"
    done
    for f in "$coredir"*.rmp; do
      t="$dest/$(basename "$f")"
      backup_once "$t"
      $SUDO cp "$f" "$t"
      count=$((count+1))
    done
  done
  $SUDO chown -R "$(stat -c %U "$ARK" 2>/dev/null || echo ark)":"$(stat -c %G "$ARK" 2>/dev/null || echo ark)" "$RD" 2>/dev/null
done
say "Installed $count RetroArch mappings."

# Standalone Mupen64Plus (ArkOS default N64 emulator): Z on L1, N64 L on L2, R on R1.
# Only the R36S pad section ("GO-Super Gamepad") is touched; other controllers keep their own layouts.
# Always works from the untouched original, so running this again never stacks changes.
for ini in "$ARK/.config/mupen64plus/InputAutoCfg.ini" "/opt/mupen64plus/InputAutoCfg.ini"; do
  [ -f "$ini" ] || continue
  backup_once "$ini"
  src="$BK$ini"; [ -f "$src" ] || src="$ini"
  tmp="/tmp/r36s-n64.$$"
  awk -v want="GO-Super Gamepad" '
    BEGIN { n = split(want, w, "|"); for (i = 1; i <= n; i++) ok["[" w[i] "]"] = 1 }
    /^\[/ { cur = $0; sub(/[ \t]+$/, "", cur) }
    (cur in ok) && /^Z Trig[ \t]*=/ { print "Z Trig = \"button(4)\""; next }
    (cur in ok) && /^L Trig[ \t]*=/ { print "L Trig = \"button(6)\""; next }
    (cur in ok) && /^R Trig[ \t]*=/ { print "R Trig = \"button(5)\""; next }
    { print }' "$src" > "$tmp" && $SUDO cp "$tmp" "$ini"
  rm -f "$tmp"
  say "Patched N64 standalone: $ini"
done

# PicoDrive (the other Mega Drive emulator): the same 6-button fighter layouts, with its 6-button pad switched on
for cfgdir in "$ARK/.config/retroarch" "$ARK/.config/retroarch32"; do
  [ -d "$cfgdir" ] || continue
  RD="$(remap_dir_for "$cfgdir")"
  for f in "$SRC/remaps/Genesis Plus GX"/*.rmp; do
    g="$(basename "$f" .rmp)"; [ "$g" = "Genesis Plus GX" ] && continue
    $SUDO mkdir -p "$RD/PicoDrive" "$cfgdir/config/PicoDrive"
    t="$RD/PicoDrive/$g.rmp"; backup_once "$t"
    grep -v '^input_libretro_device_p1' "$f" | $SUDO tee "$t" >/dev/null
    o="$cfgdir/config/PicoDrive/$g.opt"; backup_once "$o"
    echo 'picodrive_input1 = "6 button pad"' | $SUDO tee "$o" >/dev/null
  done
done

sync
say ""
say "Done. Launch a game to use the new controls."
say "To revert: Tools > R36S Control Fix - Undo"
sleep 4
printf "\033c" > /dev/tty1 2>/dev/null
exit 0
