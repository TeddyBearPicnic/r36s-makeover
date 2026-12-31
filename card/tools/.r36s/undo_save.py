#!/usr/bin/env python3
"""Undo Last Save - a little time machine for the game you played last.
First press: puts its saves back to how they were before your latest session.
Press again within 15 minutes: goes one more session back (up to 5).
Your newest saves are always kept in a before-undo folder, so nothing is ever lost."""
import os, sys, shutil, time, json
ark = os.environ.get("ARK_HOME", "/home/ark")
log = ark + "/.config/r36s-sessions.csv"
posf = ark + "/.config/r36s-undo-pos.json"
if not os.path.exists(log): print("  No sessions recorded yet - play a game first."); sys.exit()
last = open(log).read().strip().splitlines()[-1].split(",", 3)
sysn, rom = last[2], last[3]; stem = os.path.splitext(rom)[0]
base = f"/roms/backups/snapshots/{sysn}/{stem}"
snaps = sorted([s for s in (os.listdir(base) if os.path.isdir(base) else []) if not s.startswith("before-undo")], reverse=True)
if len(snaps) < 2: print(f"  {stem}: no earlier save to go back to yet."); sys.exit()
try: pos = json.load(open(posf))
except Exception: pos = {}
step = 1
if pos.get("game") == f"{sysn}/{stem}" and time.time() - pos.get("t", 0) < 900 and pos.get("latest") == snaps[0]:
    step = pos.get("step", 1) + 1
if step >= len(snaps):
    print(f"  {stem}\n  That's as far back as the snapshots go ({len(snaps) - 1} sessions)."); sys.exit()
dirs = (ark + "/.config/retroarch/saves", ark + "/.config/retroarch/states")
if step == 1:   # keep today's files safe before touching anything
    keep = f"{base}/before-undo-{time.strftime('%Y%m%d-%H%M%S')}"
    os.makedirs(keep, exist_ok=True)
    for f in os.listdir(f"{base}/{snaps[0]}"):
        for d in (f"/roms/{sysn}",) + dirs:
            p = os.path.join(d, f)
            if os.path.exists(p): shutil.copy2(p, keep)
target = snaps[step]; n = 0
for f in os.listdir(f"{base}/{target}"):
    dst = f"/roms/{sysn}/{f}"
    for d in dirs:
        if os.path.exists(os.path.join(d, f)): dst = os.path.join(d, f)
    shutil.copy2(f"{base}/{target}/{f}", dst); n += 1
json.dump({"game": f"{sysn}/{stem}", "step": step, "t": time.time(), "latest": snaps[0]}, open(posf, "w"))
when = f"{target[6:8]}/{target[4:6]} at {target[9:11]}:{target[11:13]}"
print(f"  {stem}\n  Went back {step} session{'s' if step > 1 else ''}: saves are now as they were on {when} ({n} files).")
left = len(snaps) - 1 - step
print(f"  Press again to go back further ({left} more)." if left else "  That's the oldest snapshot.")
print(f"  Your newest saves are kept in backups/snapshots/{sysn}/{stem}/before-undo-...")
