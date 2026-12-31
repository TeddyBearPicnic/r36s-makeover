#!/bin/bash
n=0
for R in /roms /roms2; do
  [ -d "$R" ] || continue
  for b in "$R"/*/gamelist.xml.r36s-bak; do
    [ -f "$b" ] || continue
    cp -f "$b" "${b%.r36s-bak}" && rm -f "$b" && n=$((n+1))
  done
done
echo "  restored $n game lists"
