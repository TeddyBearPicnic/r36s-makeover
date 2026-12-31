#!/bin/bash
# Sharp, evenly sized pixels for Game Boy, Game Boy Color, Game Boy Advance and Game Gear
# (whole-number scaling, so no shimmering or uneven pixels). Run again to turn it off.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"; . "$DIR/.r36s/ra.sh"
STATE="$DIR/.r36s/pixelperfect.txt"
FILES=()
for base in "$ARK/.config/retroarch/config" "$ARK/.config/retroarch32/config"; do
  [ -d "$(dirname "$base")" ] || continue
  for c in Gambatte mGBA gpSP "VBA Next" "VBA-M"; do FILES+=("$base/$c/$c.cfg"); done
  FILES+=("$base/Genesis Plus GX/gamegear.cfg")
done
if [ -f "$STATE" ]; then
  while IFS= read -r line; do
    f="${line#* }"
    case "$line" in new\ *) rm -f "$f";; old\ *) sed -i '/^video_scale_integer *=/d' "$f";; esac
  done < "$STATE"
  rm -f "$STATE"; msg="Pixel Perfect is OFF - handhelds fill the screen again."
else
  : > "$STATE"
  for f in "${FILES[@]}"; do
    if [ -f "$f" ]; then
      grep -q '^video_scale_integer' "$f" && continue
      echo "old $f" >> "$STATE"; echo 'video_scale_integer = "true"' >> "$f"
    else
      mkdir -p "$(dirname "$f")"; echo 'video_scale_integer = "true"' > "$f"; echo "new $f" >> "$STATE"
    fi
  done
  chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch/config" "$ARK/.config/retroarch32/config" 2>/dev/null
  msg="Pixel Perfect is ON for GB, GBC, GBA and Game Gear (sharp, even pixels)."
fi
cls; say "  $msg"; sleep 4; cls
