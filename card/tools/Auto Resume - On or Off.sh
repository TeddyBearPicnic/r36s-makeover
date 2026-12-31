#!/bin/bash
# Auto Resume: games save their exact spot when you quit and pick up right there next time.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"; . "$DIR/.r36s/ra.sh"
if [ "$(ra_get savestate_auto_load)" = true ]; then
  ra_set savestate_auto_save false; ra_set savestate_auto_load false; msg="Auto Resume is now OFF."
else
  ra_set savestate_auto_save true; ra_set savestate_auto_load true; msg="Auto Resume is now ON - quitting a game remembers your exact spot."
fi
cls; say "  $msg"; sleep 4; cls
