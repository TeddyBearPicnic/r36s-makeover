# guide.sh ROM (sourced by the game-start hook): picks the button page for this game. Plain bash, because the game is waiting.
# Works out: theme, light or dark, console folder, and whether this game has a page of its own (guide/games.txt: consoles|page|name).
_g() {
  local rom="$1" G="" r sys name th mo pg="" s p rx no out=/tmp/r36s-guide
  for r in /roms /roms2; do [ -d "$r/tools/.r36s/guide" ] && { G="$r/tools/.r36s/guide"; break; }; done
  [ -n "$R36S_GUIDE" ] && G="$R36S_GUIDE"; [ -n "$G" ] || return 0
  local set="${ARK_HOME:-/home/ark}/.emulationstation/es_settings.cfg" line
  while IFS= read -r line; do case "$line" in *'"ThemeSet"'*) th="${line#*value=\"}"; th="${th%%\"*}" ;; *'"ThemeColorSet"'*) mo="${line#*value=\"}"; mo="${mo%%\"*}" ;; esac; done < "$set"
  [ "$mo" = light ] || mo=dark; [ -d "$G/$th/$mo" ] || th=Lumen
  sys="${rom#/roms/}"; sys="${sys#/roms2/}"; sys="${sys%%/*}"; name="${rom##*/}"; name="${name%.*}"; name="${name,,}"
  while [[ "$name" =~ ^[0-9]{3,4}[\ ._-]+(.+)$ ]]; do name="${BASH_REMATCH[1]}"; done
  while IFS=$'\t' read -r s p rx no; do
    case ",$s," in *",$sys,"*) if [[ "$name" =~ $rx ]] && { [ "$no" = - ] || [[ ! "$name" =~ $no ]]; }; then pg="$p"; break; fi ;; esac
  done < "$G/games.sh.txt"
  if [ -z "$pg" ]; then while read -r s p; do [ "$s" = "$sys" ] && { pg="$p"; break; }; done < "$G/systems.txt"; fi
  [ -f "$G/$th/$mo/$pg.png" ] || pg=other
  mkdir -p "$out"; cp -f "$G/$th/$mo/$pg.png" "$out/guide.png.new" && mv -f "$out/guide.png.new" "$out/guide.png"
  [ -f "$out/guide.cfg" ] || printf 'overlays = 2\noverlay0_full_screen = true\noverlay0_normalized = true\noverlay0_name = "off"\noverlay0_descs = 0\noverlay1_full_screen = true\noverlay1_normalized = true\noverlay1_name = "guide"\noverlay1_overlay = "guide.png"\noverlay1_descs = 0\n' > "$out/guide.cfg"
  chmod -R a+rwX "$out" 2>/dev/null
}
_g "$1"
