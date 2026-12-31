#!/bin/bash
# Light from 8am to 8pm, dark from 8pm to 8am.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cat > /tmp/r36s-mode.sh <<EOJ
. "$DIR/.r36s/lib.sh"
[ -x /usr/local/bin/r36s-thememode ] || bash "$DIR/.r36s/install-scheduler.sh"
mkdir -p "$ARK/.config"
touch "$ARK/.config/r36s-thememode.conf"
sed -i '/^MODE=/d' "$ARK/.config/r36s-thememode.conf"
echo "MODE=auto" >> "$ARK/.config/r36s-thememode.conf"
chown "\$(stat -c %U $ARK):\$(stat -c %G $ARK)" "$ARK/.config/r36s-thememode.conf" 2>/dev/null
/usr/local/bin/r36s-thememode boot
fix_owner
echo "Theme mode: Auto (light 8am-8pm)"
EOJ
say "Theme mode: Auto (light 8am-8pm)"
with_menu_stopped /tmp/r36s-mode.sh
exit 0
