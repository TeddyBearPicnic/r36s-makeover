#!/bin/bash
# R36S menu upgrade: install / remove / status.  Run as root with the menu stopped (except 'check').
#   menu.sh check     - test the upgraded menu on this R36S without changing anything
#   menu.sh install   - put it in place (keeps the original ArkOS menu next to it)
#   menu.sh remove    - put the original ArkOS menu back exactly as it was
HERE="$(cd "$(dirname "$0")" && pwd)"
ARK="${ARK_HOME:-/home/ark}"
CFG="$ARK/.config"
REPORT="$HERE/report.txt"

es_dir() {
  local d p e
  d="$(cat "$CFG/r36s-menu-dir" 2>/dev/null)"
  [ -n "$d" ] && [ -d "$d" ] && { echo "$d"; return; }
  for p in $(pidof emulationstation 2>/dev/null); do
    e="$(readlink -f "/proc/$p/exe" 2>/dev/null)"
    case "$e" in */bash|*/sh|"") ;; *) d="$(dirname "$e")"; [ "$(basename "$d")" = r36s ] || [ "$(basename "$d")" = arkos ] && d="$(dirname "$d")"; echo "$d"; return ;; esac
  done
  for d in /usr/bin/emulationstation /opt/emulationstation /usr/local/bin/emulationstation; do
    [ -f "$d/emulationstation" ] && { echo "$d"; return; }
  done
}

is_elf() { [ "$(head -c 4 "$1" 2>/dev/null | od -An -c | tr -d ' \n')" = '177ELF' ]; }

check() {
  local t=/tmp/r36s-es-test out
  : > "$REPORT"
  { echo "R36S menu upgrade - check $(date '+%F %T')"; uname -a; head -3 /etc/os-release 2>/dev/null; ldd --version 2>/dev/null | head -1; echo "menu folder: $(es_dir)"; } >> "$REPORT"
  cp -f "$HERE/emulationstation.r36s" "$t" && chmod 755 "$t" || { echo "copy failed" >> "$REPORT"; return 1; }
  if ldd "$t" 2>&1 | grep -q 'not found'; then
    { echo "MISSING LIBRARIES:"; ldd "$t" 2>&1 | grep 'not found'; } >> "$REPORT"; rm -f "$t"; return 1
  fi
  out="$(LD_BIND_NOW=1 "$t" --help 2>&1)"; local rc=$?
  { echo "test run exit code: $rc"; echo "$out" | head -3; } >> "$REPORT"
  rm -f "$t"
  [ $rc -eq 0 ] && echo "$out" | grep -q EmulationStation
}

install() {
  local d; d="$(es_dir)"
  [ -n "$d" ] && [ -d "$d" ] || { echo "Could not find the ArkOS menu program." | tee -a "$REPORT"; return 1; }
  mkdir -p "$d/arkos" "$d/r36s"
  if [ ! -f "$d/arkos/emulationstation" ]; then
    is_elf "$d/emulationstation" || { echo "The menu program is not what I expected - stopping." | tee -a "$REPORT"; return 1; }
    cp -a "$d/emulationstation" "$d/arkos/emulationstation" || return 1
  fi
  cp -f "$HERE/emulationstation.r36s" "$d/r36s/emulationstation" && chmod 755 "$d/r36s/emulationstation" || return 1
  # both copies read the shared resources folder next to the launcher
  for s in arkos r36s; do [ -e "$d/$s/resources" ] || ln -s ../resources "$d/$s/resources"; done
  # add any resource files the upgraded menu knows about but this ArkOS lacks (never overwrites)
  if command -v unzip >/dev/null 2>&1; then unzip -nq "$HERE/resources.zip" -d "$d"
  else python3 - "$HERE/resources.zip" "$d" <<'PY'
import sys, zipfile, os
z = zipfile.ZipFile(sys.argv[1])
for n in z.namelist():
    t = os.path.join(sys.argv[2], n)
    if n.endswith('/') or os.path.exists(t): continue
    os.makedirs(os.path.dirname(t), exist_ok=True); open(t, 'wb').write(z.read(n))
PY
  fi
  cp -f "$HERE/es-launcher.sh" "$d/emulationstation.new" && chmod 755 "$d/emulationstation.new" && mv -f "$d/emulationstation.new" "$d/emulationstation" || return 1
  mkdir -p "$CFG"; echo "$d" > "$CFG/r36s-menu-dir"; rm -f "$CFG/r36s-menu-crashes" "$CFG/r36s-menu-off"
  chown "$(stat -c %U "$ARK"):$(stat -c %G "$ARK")" "$CFG/r36s-menu-dir" 2>/dev/null
  echo "installed in $d" >> "$REPORT"
  [ -x /usr/local/bin/r36s-thememode ] && /usr/local/bin/r36s-thememode boot >/dev/null 2>&1   # falling snow etc.
}

remove() {
  local d; d="$(es_dir)"
  [ -n "$d" ] && [ -f "$d/arkos/emulationstation" ] || { echo "  menu upgrade was not installed"; return 0; }
  cp -a "$d/arkos/emulationstation" "$d/emulationstation.orig" && mv -f "$d/emulationstation.orig" "$d/emulationstation" || return 1
  rm -rf "$d/r36s" "$d/arkos"
  rm -f "$CFG/r36s-menu-dir" "$CFG/r36s-menu-crashes"
  [ -x /usr/local/bin/r36s-thememode ] && /usr/local/bin/r36s-thememode boot >/dev/null 2>&1
  echo "  original ArkOS menu restored"
}

case "$1" in
  check) check ;;
  install) install ;;
  remove) remove ;;
  dir) es_dir ;;
  *) echo "usage: $0 check|install|remove"; exit 2 ;;
esac
