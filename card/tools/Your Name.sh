#!/bin/bash
# Type your name for the hello when it starts and the goodbye when it goes off. Leave it empty for just "Hi!".
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cls
if $SUDO env ARK_HOME="$ARK" python3 "$DIR/.r36s/yourname.py" > /dev/tty1 2>/dev/null; then
  cls; say ""; say "  Saved. Writing your hello and goodbye..."
  $SUDO r36s-thememode look >/dev/null 2>&1
  say "  Done."; sleep 1
fi
cls
exit 0
