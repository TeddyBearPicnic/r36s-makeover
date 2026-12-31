#!/usr/bin/env python3
"""Exports every game to a spreadsheet-friendly CSV."""
import os, re, sys, html, csv
out = sys.argv[1]; roots = [r for r in sys.argv[2:] if os.path.isdir(r)]
cols = ["system", "name", "year", "genre", "players", "rating", "playcount", "minutes played", "last played", "file"]
n = 0
with open(out, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(cols)
    for root in roots:
        for sysn in sorted(os.listdir(root)):
            gl = os.path.join(root, sysn, "gamelist.xml")
            if not os.path.isfile(gl) or sysn in ("tools", "ports"): continue
            raw = open(gl, "rb").read().decode("utf-8", "replace")
            for g in re.findall(r"<game\b.*?</game>", raw, re.S):
                def t(k):
                    m = re.search(r"<%s>(.*?)</%s>" % (k, k), g, re.S)
                    return html.unescape(m.group(1).strip()) if m else ""
                lp = t("lastplayed"); lp = f"{lp[:4]}-{lp[4:6]}-{lp[6:8]}" if len(lp) >= 8 and lp[:4] > "2000" else ""
                try: rating = f"{float(t('rating')) * 5:.1f}" if t("rating") else ""
                except ValueError: rating = ""
                gt = t("gametime"); mins = str(int(gt) // 60) if gt.isdigit() else ""
                w.writerow([sysn, t("name"), t("releasedate")[:4], t("genre"), t("players"), rating, t("playcount"), mins, lp, os.path.basename(t("path"))])
                n += 1
print(n)
