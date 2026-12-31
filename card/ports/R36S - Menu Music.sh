#!/bin/bash
T="/roms/tools/Looks and Modes/Menu Music.sh"; [ -f "$T" ] || T="/roms/tools/Menu Music.sh"; [ -f "$T" ] || T="/roms2/tools/Looks and Modes/Menu Music.sh"
exec bash "$T"
