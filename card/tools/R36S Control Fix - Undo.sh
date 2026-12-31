#!/bin/bash
# R36S Control Fix - restores everything the installer changed.

SRC="$(cd "$(dirname "$0")" && pwd)/.controlfix"
SUDO="sudo"; command -v sudo >/dev/null 2>&1 || SUDO=""
BK="$SRC/backup"
LOG="$SRC/installed.txt"

say() {
  echo "$1"
  [ -w /dev/tty1 ] && echo "$1" > /dev/tty1 2>/dev/null
}
$SUDO chmod 666 /dev/tty1 2>/dev/null
printf "\033c" > /dev/tty1 2>/dev/null

if [ ! -s "$LOG" ]; then
  say "Nothing to undo."
  sleep 3; printf "\033c" > /dev/tty1 2>/dev/null; exit 0
fi

n=0
while IFS= read -r f; do
  [ -n "$f" ] || continue
  if [ -f "$BK$f" ]; then
    $SUDO cp -p "$BK$f" "$f"     # put the original back
  else
    $SUDO rm -f "$f"             # file didn't exist before: remove it
  fi
  n=$((n+1))
done < "$LOG"

rm -rf "$BK"; rm -f "$LOG"
sync
say "Restored $n files. Controls are back to how they were."
sleep 4
printf "\033c" > /dev/tty1 2>/dev/null
exit 0
