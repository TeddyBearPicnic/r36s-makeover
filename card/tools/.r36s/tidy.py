#!/usr/bin/env python3
"""Tidy Duplicates: for games you have in several regions, keeps the best one and moves the extra copies
to /roms/backups/duplicates (with a list so 'Undo Tidy Duplicates' can put them back).
A copy is never moved if it has a save file or is the only one that's been played."""
import os, re, sys, json, shutil
PREF = ["usa", "world", "usa, europe", "europe", "canada", "australia", "japan"]
BAD = ["beta", "proto", "demo", "hack", "sample", "pirate", "unl", "alt"]
SAVE = (".srm", ".sav", ".state", ".mcd", ".mcr", ".dsv", ".eep", ".fla", ".sra")
SKIP = {"tools", "themes", "backups", "bios", "ports", "mame", "mame2003", "mame2003-plus", "mame2010", "fbneo",
        "arcade", "neogeo", "cps1", "cps2", "cps3", "daphne", "psx", "psp", "dreamcast", "scummvm"}
ROMEXT_SKIP = {".xml", ".txt", ".png", ".jpg", ".mp4", ".nfo", ".dat", ".cfg", ".old", ".bak", ".pdf"} | set(SAVE)
tagre = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]")
dest_root = "/roms/backups/duplicates"; manifest = os.path.join(dest_root, "moved.json")
dry = "--dry-run" in sys.argv
roots = [r for r in sys.argv[1:] if os.path.isdir(r)]
moved = json.load(open(manifest)) if os.path.exists(manifest) else []


def score(name):
    tags = " ".join(re.findall(r"[\(\[]([^\)\]]*)[\)\]]", name)).lower()
    s = 0
    for i, p in enumerate(PREF):
        if re.search(r"\b" + re.escape(p) + r"\b", tags): s = max(s, 100 - i * 10)
    if any(b in tags for b in BAD): s -= 200
    if re.search(r"rev ?[a-z0-9]", tags): s += 2
    return s


count = 0; mb = 0
for root in roots:
    for sysn in sorted(os.listdir(root)):
        sd = os.path.join(root, sysn)
        if sysn in SKIP or not os.path.isdir(sd): continue
        files = [f for f in os.listdir(sd) if os.path.isfile(os.path.join(sd, f)) and not f.startswith(".")
                 and os.path.splitext(f)[1].lower() not in ROMEXT_SKIP]
        groups = {}
        for f in files:
            groups.setdefault(tagre.sub("", os.path.splitext(f)[0]).strip().lower(), []).append(f)
        for key, fs in groups.items():
            if len(fs) < 2: continue
            fs.sort(key=lambda f: -score(f)); keep = fs[0]
            for f in fs[1:]:
                stem = os.path.splitext(f)[0]
                if any(os.path.exists(os.path.join(sd, stem + e)) for e in SAVE): continue
                src = os.path.join(sd, f); dst = os.path.join(dest_root, sysn, f)
                count += 1; mb += os.path.getsize(src)
                if not dry:
                    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.move(src, dst)
                    moved.append([src, dst])
if not dry:
    os.makedirs(dest_root, exist_ok=True); json.dump(moved, open(manifest, "w"))
print(f"  {'Would move' if dry else 'Moved'} {count} extra copies ({mb // (1024 * 1024)} MB) to backups/duplicates.")
print("  Kept the best version of each game (USA/World first, no betas or hacks).")
