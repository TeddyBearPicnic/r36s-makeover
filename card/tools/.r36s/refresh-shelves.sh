#!/bin/bash
# Rebuilds the Smart Shelves (menu must be stopped). Keeps any collections you made yourself.
ARK="${ARK_HOME:-/home/ark}"; SET="$ARK/.emulationstation/es_settings.cfg"
SRC="$(cd "$(dirname "$0")" && pwd)"
command -v python3 >/dev/null 2>&1 || exit 0
roots=(); for r in /roms /roms2; do [ -d "$r" ] && roots+=("$r"); done
if [ "$1" = --stage ]; then ARK_HOME="$ARK" python3 "$SRC/shelves.py" "${roots[@]}" 2>/dev/null; exit; fi   # made now, shown at the next start
if [ "$1" = --names ]; then ours="$2"; else ours=$(ARK_HOME="$ARK" python3 "$SRC/shelves.py" "${roots[@]}" 2>/dev/null) || exit 0; fi
[ -n "$ours" ] || exit 0
cur=$(grep -o 'name="CollectionSystemsCustom" value="[^"]*"' "$SET" 2>/dev/null | sed 's/.*value="//;s/"$//')
merged=$(python3 - "$cur" "$ours" <<'PY'
import sys
cur=[c for c in sys.argv[1].split(",") if c]; ours=sys.argv[2].split(",")
gone={"Playing Now","My Five Stars","Born Today","Finished"}
print(",".join(ours + [c for c in cur if c not in ours and c not in gone]))
PY
)
if grep -q 'name="CollectionSystemsCustom"' "$SET"; then
  sed -i "s|name=\"CollectionSystemsCustom\" value=\"[^\"]*\"|name=\"CollectionSystemsCustom\" value=\"$merged\"|" "$SET"
else
  sed -i "s|</config>|<string name=\"CollectionSystemsCustom\" value=\"$merged\" />\n</config>|" "$SET"
fi
chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.emulationstation/collections" "$SET" 2>/dev/null
echo "  smart shelves: $ours"
