#!/bin/bash
# Puts back saves from the newest backup. Files you've saved since then are kept (only older/missing ones come back).
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
B=$(ls -1t /roms/backups/saves-*.tar.gz 2>/dev/null | head -1)
cls
if [ -z "$B" ]; then say "  No save backups yet. Run 'Backup Saves Now' first."; sleep 4; cls; exit 0; fi
say "  Restoring from $(basename "$B")..."
n=$($SUDO tar -xzvf "$B" -C / --keep-newer-files 2>/dev/null | wc -l)
$SUDO chown -R "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$ARK/.config/retroarch" 2>/dev/null
say "  Done - $n files checked. Newer saves were left as they are."; sleep 5; cls
