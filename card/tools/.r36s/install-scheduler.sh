#!/bin/bash
# Installs the light/dark scheduler (run as root).
SRC="$(cd "$(dirname "$0")" && pwd)"
install -m 755 "$SRC/thememode.sh" /usr/local/bin/r36s-thememode
mkdir -p /usr/local/lib/r36s
for f in logger.sh refresh-shelves.sh shelves.py ra.sh sleepnow.sh extras.py musicpick.py padmap.py pages.py play.py launcher.py padhelper.py virtualmouse.py bigconsoles.py volume.py keys.py sun.py guide.sh bye.sh hello.py mousegames.txt; do install -m 755 "$SRC/$f" /usr/local/lib/r36s/; done
# start-up pictures: the same picture from power-on to the menu
if [ -f "$SRC/bootpack.zip" ]; then
  rm -rf /usr/local/lib/r36s/boot.new; mkdir -p /usr/local/lib/r36s/boot.new
  if python3 -m zipfile -e "$SRC/bootpack.zip" /usr/local/lib/r36s/boot.new && ls /usr/local/lib/r36s/boot.new/*/plain.jpg >/dev/null 2>&1; then
    rm -rf /usr/local/lib/r36s/boot; mv /usr/local/lib/r36s/boot.new /usr/local/lib/r36s/boot; echo "  start-up pictures installed"
  else rm -rf /usr/local/lib/r36s/boot.new; fi
fi
# menu hooks: log play sessions and snapshot each game's saves right after you quit it
ARKH="${ARK_HOME:-/home/ark}"
for ev in game-start game-end; do
  mkdir -p "$ARKH/.emulationstation/scripts/$ev"
  install -m 755 "$SRC/hook-$ev.sh" "$ARKH/.emulationstation/scripts/$ev/r36s.sh"
done
chown -R "$(stat -c %U "$ARKH"):$(stat -c %G "$ARKH")" "$ARKH/.emulationstation/scripts" 2>/dev/null
echo "  session tracking + save snapshots after every game installed"
cat > /etc/systemd/system/r36s-thememode-boot.service <<'U'
[Unit]
Description=R36S theme mode (set light/dark before the menu starts)
Before=emulationstation.service
After=local-fs.target

[Service]
Type=oneshot
ExecStart=/usr/local/bin/r36s-thememode boot

[Install]
WantedBy=multi-user.target
U
cat > /etc/systemd/system/r36s-thememode.service <<'U'
[Unit]
Description=R36S theme mode check

[Service]
Type=oneshot
ExecStart=/usr/local/bin/r36s-thememode check
U
cat > /etc/systemd/system/r36s-thememode.timer <<'U'
[Unit]
Description=R36S theme mode: light from sunrise to sunset, dark at night

[Timer]
OnBootSec=2min
OnCalendar=*:0/5

[Install]
WantedBy=timers.target
U
cat > /etc/systemd/system/r36s-after.service <<'U'
[Unit]
Description=R36S slow jobs, after the menu is up (shelves, pictures, start-up report)

[Service]
Type=oneshot
Nice=15
IOSchedulingClass=idle
ExecStart=/usr/local/bin/r36s-thememode after
U
cat > /etc/systemd/system/r36s-after.timer <<'U'
[Unit]
Description=R36S slow jobs, a little after start-up

[Timer]
OnBootSec=70s

[Install]
WantedBy=timers.target
U
cat > /etc/systemd/system/r36s-savebackup.service <<U
[Unit]
Description=R36S daily save backup
RequiresMountsFor=/roms

[Service]
Type=oneshot
Nice=15
IOSchedulingClass=idle
ExecStart=/bin/bash $SRC/backup-saves.sh quiet
U
cat > /etc/systemd/system/r36s-savebackup.timer <<'U'
[Unit]
Description=R36S daily save backup (8:10pm, or at next start if missed)

[Timer]
OnCalendar=*-*-* 20:10:00
Persistent=true

[Install]
WantedBy=timers.target
U
cat > /etc/systemd/system/r36s-volume.service <<'U'
[Unit]
Description=R36S even volume steps
After=sound.target local-fs.target

[Service]
Nice=5
ExecStart=/usr/bin/python3 /usr/local/lib/r36s/volume.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
U
cat > /etc/systemd/system/r36s-keys.service <<'U'
[Unit]
Description=R36S Fn shortcuts in games
After=local-fs.target

[Service]
Nice=-5
ExecStart=/usr/bin/python3 /usr/local/lib/r36s/keys.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
U
# a new theme: its power-on, loading and game pictures follow right away
cat > /etc/systemd/system/r36s-look.service <<'U'
[Unit]
Description=R36S pictures that go with the theme

[Service]
Type=oneshot
Nice=15
ExecStart=/usr/local/bin/r36s-thememode look
U
cat > /etc/systemd/system/r36s-look.path <<U
[Unit]
Description=R36S: the menu saved its settings

[Path]
PathChanged=$ARKH/.emulationstation/es_settings.cfg

[Install]
WantedBy=multi-user.target
U
# "Bye" when it goes off: stops after the menu has let go of the screen
cat > /etc/systemd/system/r36s-bye.service <<'U'
[Unit]
Description=R36S goodbye picture
Before=emulationstation.service
After=local-fs.target

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/bin/true
ExecStop=/bin/bash /usr/local/lib/r36s/bye.sh
TimeoutStopSec=20

[Install]
WantedBy=multi-user.target
U
# light and dark follow the sun from now on (once: a choice you make after this is kept)
if [ ! -f "$ARKH/.config/r36s-sun-default" ]; then
  [ -f "$ARKH/.config/r36s-thememode.conf" ] && sed -i '/^MODE=/d;/^LIGHT_START=/d;/^DARK_START=/d' "$ARKH/.config/r36s-thememode.conf"
  mkdir -p "$ARKH/.config"; touch "$ARKH/.config/r36s-sun-default"
fi
systemctl daemon-reload
systemctl enable r36s-thememode-boot.service >/dev/null 2>&1
systemctl enable --now r36s-thememode.timer >/dev/null 2>&1
systemctl enable r36s-after.timer >/dev/null 2>&1
systemctl enable --now r36s-look.path >/dev/null 2>&1
systemctl enable --now r36s-bye.service >/dev/null 2>&1
/usr/local/bin/r36s-thememode off >/dev/null 2>&1
systemctl enable r36s-volume.service >/dev/null 2>&1; systemctl restart r36s-volume.service >/dev/null 2>&1
echo "  volume buttons: 16 even steps"
# the older Rewind and Fast Forward tools used the same buttons: give those back first
[ -f "$SRC/rewind-state.json" ] && ARK_HOME="$ARKH" python3 "$SRC/rewind.py" off >/dev/null 2>&1
[ -f "$SRC/ff-state.json" ] && ARK_HOME="$ARKH" python3 "$SRC/extras.py" ff off >/dev/null 2>&1
ARK_HOME="$ARKH" python3 "$SRC/keys.py" setup
systemctl enable r36s-keys.service >/dev/null 2>&1; systemctl restart r36s-keys.service >/dev/null 2>&1
systemctl enable --now r36s-savebackup.timer >/dev/null 2>&1
echo "  day/night schedule installed (light from sunrise to sunset, dark at night, screen dims at night)"
echo "  daily save backup installed (8:10pm, keeps 7)"
