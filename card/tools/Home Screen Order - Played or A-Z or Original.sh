#!/bin/bash
# Orders the consoles on the home screen: most played first, A to Z, or the ArkOS order. Consoles listed in hidden-consoles.txt are hidden. Each run moves to the next option.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
F="$ARK/.config/r36s-order"; cur=$(cat "$F" 2>/dev/null)
case "$cur" in played) n=az;; az) n=original;; *) n=played;; esac
cat > /tmp/r36s-order.sh <<EOJ
. "$DIR/.r36s/lib.sh"
echo "$n" > "$F"; [ "$n" = original ] && rm -f "$F"
python3 "$DIR/.r36s/extras.py" order $n
chown "\$(stat -c %U "$ARK"):\$(stat -c %G "$ARK")" "$ARK/.emulationstation/es_systems.cfg" "$F" "$DIR/hidden-consoles.txt" 2>/dev/null
sleep 3
EOJ
say "Re-ordering the home screen..."
with_menu_stopped /tmp/r36s-order.sh
