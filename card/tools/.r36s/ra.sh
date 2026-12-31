#!/bin/bash
# RetroArch helpers. Sourced.
RA_CFGS=("${ARK_HOME:-/home/ark}/.config/retroarch/retroarch.cfg" "${ARK_HOME:-/home/ark}/.config/retroarch32/retroarch.cfg")
# ra_set KEY VALUE [FILE...]  - set key = "value" in RetroArch config files (adds it if missing)
ra_set() {
  local k="$1" v="$2"; shift 2; local files=("$@"); [ ${#files[@]} -eq 0 ] && files=("${RA_CFGS[@]}")
  for f in "${files[@]}"; do
    [ -f "$f" ] || continue
    if grep -q "^$k *=" "$f"; then sed -i "s|^$k *=.*|$k = \"$v\"|" "$f"; else echo "$k = \"$v\"" >> "$f"; fi
  done
}
ra_get() { grep -h "^$1 *=" "${RA_CFGS[0]}" 2>/dev/null | head -1 | sed 's/.*= *"\{0,1\}\([^"]*\)"\{0,1\}/\1/'; }
# ra_cmd "SAVE_STATE" - send a command to a running RetroArch (needs network_cmd_enable = true)
ra_cmd() { printf '%s\n' "$1" > /dev/udp/127.0.0.1/55355 2>/dev/null; }
