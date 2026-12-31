#!/usr/bin/env python3
"""Picks a game from the game lists.
   picker.py last ROOTS...     -> most recently played game
   picker.py surprise ROOTS... -> a random well-rated game you haven't played (or barely played)
Prints: full rom path <TAB> name <TAB> system"""
import os, re, sys, html, random
mode = sys.argv[1]; roots = [r for r in sys.argv[2:] if os.path.isdir(r)]
SKIP = {"tools", "ports", "themes", "backups", "bios", "videos"}
cands = []
for root in roots:
    for sysn in os.listdir(root):
        if sysn in SKIP: continue
        gl = os.path.join(root, sysn, "gamelist.xml")
        if not os.path.isfile(gl): continue
        raw = open(gl, "rb").read().decode("utf-8", "replace")
        for g in re.findall(r"<game\b.*?</game>", raw, re.S):
            def t(n):
                m = re.search(r"<%s>(.*?)</%s>" % (n, n), g, re.S)
                return html.unescape(m.group(1).strip()) if m else ""
            p = t("path")
            if not p: continue
            full = os.path.normpath(os.path.join(root, sysn, p[2:] if p.startswith("./") else p)) if not p.startswith("/") else p
            if not os.path.isfile(full): continue
            if t("hidden") == "true": continue
            try: rating = float(t("rating") or 0)
            except ValueError: rating = 0
            pc = int(t("playcount")) if t("playcount").isdigit() else 0
            cands.append(dict(path=full, name=t("name") or os.path.splitext(os.path.basename(full))[0], sys=sysn,
                              lp=t("lastplayed"), pc=pc, rating=rating, img=bool(t("image"))))
pick = None
if mode == "last":
    played = [c for c in cands if c["lp"] and c["lp"][:4] > "2000"]
    if played: pick = max(played, key=lambda c: c["lp"])
else:
    pool = [c for c in cands if c["pc"] <= 1 and c["rating"] >= 0.7 and c["img"]]
    if len(pool) < 20: pool = [c for c in cands if c["pc"] <= 1 and c["img"]] or cands
    if pool: pick = random.choice(pool)
if pick:
    print("\t".join([pick["path"], pick["name"], pick["sys"]]))
