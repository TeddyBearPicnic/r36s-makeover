#!/bin/bash
# Changes how the menu moves. Each press goes to the next style:
#   Glide  - home-screen pages slide with a soft ease, games zoom open when you launch them (default)
#   Calm   - gentle cross-fades everywhere
#   Snappy - no animation at all (fastest, saves a little battery)
DIR="$(cd "$(dirname "$0")" && pwd)"
[ -d "$DIR/.r36s" ] || DIR="$(dirname "$DIR")"   # works from a Tools sub-folder too
. "$DIR/.r36s/lib.sh"
STATE="$DIR/.controlfix"; mkdir -p "$STATE"

cur="$(cat "$STATE/motion.txt" 2>/dev/null)"
if [ -z "$cur" ]; then
  case "$(get_setting TransitionStyle)/$(get_setting GameTransitionStyle)" in
    instant/*) cur=snappy ;; fade/*) cur=calm ;; *) cur=glide ;;
  esac
fi
case "$cur" in glide) next=calm ;; calm) next=snappy ;; *) next=glide ;; esac

cat > /tmp/r36s-motion.sh <<EOJ
. "$DIR/.r36s/lib.sh"
case "$next" in
  glide)  set_setting TransitionStyle auto;    set_setting GameTransitionStyle slide ;;
  calm)   set_setting TransitionStyle fade;    set_setting GameTransitionStyle fade ;;
  snappy) set_setting TransitionStyle instant; set_setting GameTransitionStyle instant ;;
esac
# the 'instant' power saver switches every animation off: lift it for Glide and Calm
[ "$next" != snappy ] && [ "\$(get_setting PowerSaverMode)" = instant ] && set_setting PowerSaverMode default
echo "$next" > "$STATE/motion.txt"
fix_owner
EOJ
case "$next" in
  glide)  msg="Motion: GLIDE - pages slide smoothly and games zoom open." ;;
  calm)   msg="Motion: CALM - soft cross-fades." ;;
  snappy) msg="Motion: SNAPPY - no animations, fastest." ;;
esac
cls; say "  $msg"; sleep 2
with_menu_stopped /tmp/r36s-motion.sh
exit 0
