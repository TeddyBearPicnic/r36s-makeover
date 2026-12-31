#!/usr/bin/env python3
import os, json, shutil
m = "/roms/backups/duplicates/moved.json"
if not os.path.exists(m): print("  Nothing to put back."); raise SystemExit
moved = json.load(open(m)); n = 0
for src, dst in moved:
    if os.path.exists(dst) and not os.path.exists(src):
        shutil.move(dst, src); n += 1
os.remove(m); print(f"  Put back {n} games.")
