#!/bin/bash
# Copies every save file and memory card into the backups folder (the newest 7 are kept).
# This also happens automatically every evening at 8:10pm once the Makeover is installed.
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
cls; say "Backing up your saves..."
$SUDO bash "$DIR/.r36s/backup-saves.sh" > /tmp/r36s-backup.txt 2>&1
{ echo "  SAVE BACKUP"; echo "  ============================================"; cat /tmp/r36s-backup.txt
  echo; echo "  To restore one, copy the .tar.gz to your computer, open it, and put the"
  echo "  save back next to its game."; } > /tmp/r36s-backup-screen.txt
show_screen /tmp/r36s-backup-screen.txt 8
