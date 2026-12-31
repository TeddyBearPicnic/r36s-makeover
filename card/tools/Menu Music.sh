#!/bin/bash
# Choose the menu music: a mix, a style, music that matches your theme or the time of day, or one song.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
# keep the start-up helper current (it re-applies "Match my theme" / "Time of day" each time the R36S starts)
if [ -d /usr/local/lib/r36s ]; then
  $SUDO install -m 755 "$DIR/.r36s/musicpick.py" "$DIR/.r36s/padmap.py" /usr/local/lib/r36s/ 2>/dev/null
  cmp -s "$DIR/.r36s/thememode.sh" /usr/local/bin/r36s-thememode || $SUDO install -m 755 "$DIR/.r36s/thememode.sh" /usr/local/bin/r36s-thememode 2>/dev/null
fi
cls
$SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/musicpick.py" pick > /dev/tty1 2>&1
rc=$?
cls
[ $rc -eq 0 ] || exit 0
cat > /tmp/r36s-music-job.sh <<EOJ
ARK_HOME="$ARK" python3 "$DIR/.r36s/musicpick.py" apply
EOJ
with_menu_stopped /tmp/r36s-music-job.sh
exit 0
