#!/usr/bin/env python3
"""Find Duplicate Games: same game in several regions/versions, per system. Report only - nothing is deleted."""
import os, re, sys
ROM_SKIP = {".xml", ".txt", ".png", ".jpg", ".jpeg", ".mp4", ".srm", ".sav", ".state", ".nfo", ".dat", ".cfg", ".old", ".bak", ".pdf"}
tagre = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]")
out = []; total = 0; wasted = 0
for root in [r for r in sys.argv[1:] if os.path.isdir(r)]:
    for sysn in sorted(os.listdir(root)):
        sd = os.path.join(root, sysn)
        if not os.path.isdir(sd) or sysn in ("tools", "themes", "backups", "bios", "ports"):
            continue
        groups = {}
        for f in os.listdir(sd):
            p = os.path.join(sd, f)
            ext = os.path.splitext(f)[1].lower()
            if f.startswith(".") or not os.path.isfile(p) or ext in ROM_SKIP or ext.startswith(".state"):
                continue
            key = tagre.sub("", os.path.splitext(f)[0]).strip().lower()
            groups.setdefault(key, []).append((f, os.path.getsize(p)))
        dup = {k: v for k, v in groups.items() if len(v) > 1}
        if not dup:
            continue
        out.append(f"[{sysn}] {len(dup)} games with more than one copy")
        for k, v in sorted(dup.items()):
            total += 1
            v.sort(key=lambda x: -x[1])
            wasted += sum(s for _, s in v[1:])
            out.append("   " + " | ".join(n for n, _ in v))
print(f"  DUPLICATES: {total} games have more than one version ({wasted // (1024 * 1024)} MB in extra copies)")
print("  Nothing was deleted. Keep the region you like and remove the rest from your computer.\n")
print("\n".join(out[:400]))
