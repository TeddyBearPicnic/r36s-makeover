#!/bin/bash
# One press: controls fix, Quiet Boot, then the latest makeover (menu, themes, tools, music picker).
T=/roms/tools; [ -d "$T/.r36s" ] || T=/roms2/tools
# 1) console-correct controls (safe to run again - it always starts from your original settings)
[ -f "$T/R36S Control Fix - Install.sh" ] && bash "$T/R36S Control Fix - Install.sh"
# 2) Quiet Boot - only turns it on, never off
Q="$T/Looks and Modes/Quiet Boot - On or Off.sh"; [ -f "$Q" ] || Q="$T/Quiet Boot - On or Off.sh"
grep -qs "systemd.show_status=false" /boot/boot.ini || bash "$Q"
# 3) the makeover closes the menu to apply everything, so it goes last
exec bash "$T/R36S Makeover - Install.sh"
