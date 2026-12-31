#!/bin/bash
# Switches the menu to the Whiskers theme (keeps your light/dark mode).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cat > /tmp/r36s-theme.sh <<EOJ
. "$DIR/.r36s/lib.sh"
ensure_themes
set_setting ThemeSet Whiskers
set_setting GamelistViewStyle automatic
[ -x /usr/local/bin/r36s-thememode ] && /usr/local/bin/r36s-thememode boot
fix_owner
echo "Switching to Whiskers..."
EOJ
say "Switching to Whiskers..."
with_menu_stopped /tmp/r36s-theme.sh
exit 0
