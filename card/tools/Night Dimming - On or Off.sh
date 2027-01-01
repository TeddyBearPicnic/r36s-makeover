#!/bin/bash
# Turns Night Comfort on or off: when the dark look starts at sunset the screen dims to 70%,
# and it goes back to your normal brightness at sunrise.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
CONF="$ARK/.config/r36s-thememode.conf"
mkdir -p "$ARK/.config"; touch "$CONF"
cur=$(sed -n 's/^NIGHT_DIM=\([0-9]*\).*/\1/p' "$CONF" | tail -1); [ -z "$cur" ] && cur=70
if [ "$cur" -gt 0 ] && [ "$cur" -lt 100 ]; then new=0; msg="Night dimming is now OFF."; else new=70; msg="Night dimming is now ON (70% brightness from sunset to sunrise)."; fi
sed -i '/^NIGHT_DIM=/d' "$CONF"; echo "NIGHT_DIM=$new" >> "$CONF"
grep -q '^MODE=' "$CONF" || echo "MODE=auto" >> "$CONF"
chown "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$CONF" 2>/dev/null
cls; say "  $msg"; sleep 3; cls
