#!/bin/bash
# Keeps your Steam saves the same on this R36S and your PC, over Wi-Fi. Shows your Steam achievements too.
DIR="$(cd "$(dirname "$0")" && pwd -P)/syncsaves"
SUDO="sudo"; [ "$(id -u)" = "0" ] && SUDO=""
$SUDO chmod 666 /dev/tty1 2>/dev/null
printf "\033c" > /dev/tty1
$SUDO env PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8 python3 "$DIR/syncsaves.py" r36s > /dev/tty1 2> "$DIR/log.txt"
printf "\033c" > /dev/tty1
sync
exit 0
