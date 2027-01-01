#!/bin/bash
systemctl disable --now r36s-thememode.timer >/dev/null 2>&1
systemctl disable r36s-thememode-boot.service >/dev/null 2>&1
systemctl disable --now r36s-after.timer >/dev/null 2>&1
systemctl disable --now r36s-volume.service >/dev/null 2>&1; rm -f /etc/systemd/system/r36s-volume.service /tmp/r36s-volmap
systemctl disable --now r36s-keys.service >/dev/null 2>&1; rm -f /etc/systemd/system/r36s-keys.service
[ -f /usr/local/lib/r36s/keys.py ] && python3 /usr/local/lib/r36s/keys.py undo
systemctl disable --now r36s-look.path >/dev/null 2>&1; systemctl disable --now r36s-bye.service >/dev/null 2>&1; rm -f /etc/systemd/system/r36s-look.* /etc/systemd/system/r36s-bye.service
systemctl disable --now r36s-savebackup.timer >/dev/null 2>&1
rm -f "${ARK_HOME:-/home/ark}"/.emulationstation/scripts/game-start/r36s.sh "${ARK_HOME:-/home/ark}"/.emulationstation/scripts/game-end/r36s.sh
systemctl stop r36s-sleep.timer r36s-sleep.service >/dev/null 2>&1
[ -x /usr/local/bin/r36s-thememode ] && /usr/local/bin/r36s-thememode unui
[ -x /usr/local/bin/r36s-thememode ] && /usr/local/bin/r36s-thememode untrim
# RetroArch's own message look
if [ -f /usr/local/lib/r36s/ra.sh ]; then . /usr/local/lib/r36s/ra.sh; for kv in menu_enable_widgets=true video_font_path= video_font_size=32.000000 video_message_color=ffff00 video_msg_bgcolor_enable=false; do ra_set "${kv%%=*}" "${kv#*=}"; done; fi
rm -f "${ARK_HOME:-/home/ark}/.config/r36s-sun-default" "${ARK_HOME:-/home/ark}/.config/r36s-sun.txt"
rm -rf /usr/local/lib/r36s
rm -f /etc/systemd/system/r36s-thememode*.service /etc/systemd/system/r36s-thememode.timer /etc/systemd/system/r36s-savebackup.* /etc/systemd/system/r36s-after.* /usr/local/bin/r36s-thememode
systemctl daemon-reload
echo "  day/night schedule removed"
