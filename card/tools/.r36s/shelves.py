#!/usr/bin/env python3
"""Smart Shelves: builds custom collections from your game lists.
Genre shelves, Hidden Gems, Couch Co-op, Top Rated, Quick Plays, Forgotten Favourites, Game of the Day (daily) and more.
Writes ~/.emulationstation/collections/custom-<Name>.cfg and prints the shelf names (comma list)."""
import os, re, sys, html, random, datetime as dt
HOME = os.environ.get("ARK_HOME", "/home/ark")
OUT = os.environ.get("R36S_SHELF_OUT") or HOME + "/.emulationstation/collections"
SKIP = {"tools", "ports", "themes", "backups", "bios", "videos"}
GENRES = [  # shelf name, words found in the <genre> field
    ("Fighting", ["fight", "versus", "vs."]), ("Platform", ["platform"]), ("RPG", ["rpg", "role"]),
    ("Shoot em up", ["shoot", "shmup", "shooter"]), ("Racing", ["racing", "race", "driving"]),
    ("Puzzle", ["puzzle"]), ("Sports", ["sport", "soccer", "football", "golf", "tennis", "baseball", "basket", "hockey"]),
    ("Beat em up", ["beat", "brawler"]), ("Adventure", ["adventure"]),
]
roots = [r for r in sys.argv[1:] if os.path.isdir(r)]
games = []
for root in roots:
    for sysn in sorted(os.listdir(root)):
        if sysn in SKIP: continue
        gl = os.path.join(root, sysn, "gamelist.xml")
        if not os.path.isfile(gl): continue
        raw = open(gl, "rb").read().decode("utf-8", "replace")
        for g in re.findall(r"<game\b.*?</game>", raw, re.S):
            def t(n):
                m = re.search(r"<%s>(.*?)</%s>" % (n, n), g, re.S)
                return html.unescape(m.group(1).strip()) if m else ""
            p = t("path")
            if not p or t("hidden") == "true": continue
            full = p if p.startswith("/") else os.path.normpath(os.path.join(root, sysn, p[2:] if p.startswith("./") else p))
            if not os.path.isfile(full): continue
            try: rating = float(t("rating") or 0)
            except ValueError: rating = 0
            pl = re.findall(r"\d+", t("players")); players = max(map(int, pl)) if pl else 1
            yr = t("releasedate")[:4]
            games.append(dict(path=full, genre=t("genre").lower(), rating=rating, players=players,
                              pc=int(t("playcount")) if t("playcount").isdigit() else 0, img=bool(t("image")),
                              year=int(yr) if yr.isdigit() else 0, lp=t("lastplayed"),
                              gt=int(t("gametime")) if t("gametime").isdigit() else 0, mtime=os.path.getmtime(full)))
shelves = {}
for name, words in GENRES:
    sel = [g for g in games if any(w in g["genre"] for w in words)]
    if len(sel) >= 5: shelves[name] = sel
top = sorted([g for g in games if g["rating"] >= 0.8], key=lambda g: -g["rating"])[:300]
if len(top) >= 5: shelves["Top Rated"] = top
gems = [g for g in games if g["rating"] >= 0.75 and g["pc"] == 0 and g["img"]]
if len(gems) >= 5: shelves["Hidden Gems"] = random.Random(dt.date.today().isocalendar()[1]).sample(gems, min(60, len(gems)))
coop = [g for g in games if g["players"] >= 2 and g["img"]]
if len(coop) >= 5: shelves["Couch Co-op"] = coop
cut = (dt.datetime.now() - dt.timedelta(days=30)).strftime("%Y%m%dT")
back = [g for g in games if 1 <= g["pc"] <= 3 and g["lp"][:4] > "2000" and g["lp"] < cut]
if len(back) >= 3: shelves["Pick Back Up"] = sorted(back, key=lambda g: g["lp"], reverse=True)[:80]
mine = sorted([g for g in games if g["gt"] or g["pc"]], key=lambda g: (g["gt"], g["pc"]), reverse=True)[:25]
if len(mine) >= 5: shelves["Your Top 25"] = mine
new = [g for g in games if g["mtime"] >= (dt.datetime.now() - dt.timedelta(days=30)).timestamp()]
if 3 <= len(new) < len(games) * 0.5: shelves["Whats New"] = new
for name, lo, hi in (("The 80s", 1980, 1989), ("The 90s", 1990, 1999), ("The 2000s", 2000, 2012)):
    sel = [g for g in games if lo <= g["year"] <= hi]
    if len(sel) >= 10: shelves[name] = sel
# Series shelves: the same franchise across every console (needs 4+ games)
SERIES = [("Mario", r"\bmario\b"), ("Zelda", r"zelda"), ("Sonic", r"\bsonic\b"), ("Mega Man", r"mega ?man|rockman"),
          ("Street Fighter", r"street fighter"), ("King of Fighters", r"king of fighters|\bkof ?\d|^kof"), ("Metal Slug", r"metal ?slug|^mslug"),
          ("Castlevania", r"castlevania|akumajou|dracula"), ("Final Fantasy", r"final fantasy"), ("Mortal Kombat", r"mortal kombat"),
          ("Pokemon", r"pok[eé]mon"), ("Kirby", r"\bkirby"), ("Donkey Kong", r"donkey kong"), ("Metroid", r"metroid"), ("Contra", r"\bcontra\b|probotector")]
for name, rx in SERIES:
    sel = [g for g in games if re.search(rx, os.path.splitext(os.path.basename(g["path"]))[0], re.I)]
    if len(sel) >= 4: shelves[name] = sel
# Trending: what you played most in the last 7 days
week = {}
try:
    cut7 = (dt.datetime.now() - dt.timedelta(days=7)).timestamp()
    for line in open(HOME + "/.config/r36s-sessions.csv", encoding="utf-8", errors="replace"):
        p = line.rstrip("\n").split(",", 3)
        if len(p) == 4 and p[0].isdigit() and p[1].isdigit() and int(p[0]) >= cut7:
            week[(p[2], p[3])] = week.get((p[2], p[3]), 0) + int(p[1])
except OSError:
    pass
trend = sorted([g for g in games if (os.path.basename(os.path.dirname(g["path"])), os.path.basename(g["path"]).replace(",", " ")) in week],
               key=lambda g: -week[(os.path.basename(os.path.dirname(g["path"])), os.path.basename(g["path"]).replace(",", " "))])
if len(trend) >= 3: shelves["Trending"] = trend[:20]
# Quick Plays: games your sessions are usually short with (15 min or less), plus well-rated arcade games
sess = {}
try:
    for line in open(HOME + "/.config/r36s-sessions.csv", encoding="utf-8", errors="replace"):
        parts = line.rstrip("\n").split(",", 3)
        if len(parts) == 4 and parts[1].isdigit():
            k = (parts[2], parts[3]); m, n = sess.get(k, (0, 0)); sess[k] = (m + int(parts[1]), n + 1)
except OSError:
    pass
ARCADE = {"arcade", "mame", "mame2003", "mame2010", "fbneo", "cps1", "cps2", "cps3", "neogeo", "atomiswave", "naomi"}
def skey(g): return (os.path.basename(os.path.dirname(g["path"])), os.path.basename(g["path"]).replace(",", " "))
quick = [g for g in games if skey(g) in sess and sess[skey(g)][1] >= 2 and sess[skey(g)][0] / sess[skey(g)][1] <= 15]
quick += [g for g in games if skey(g)[0] in ARCADE and g["rating"] >= 0.7 and g["img"]]
if len(quick) >= 5: shelves["Quick Plays"] = quick
# Forgotten Favourites: played a lot before, but not in the last 60 days
cut60 = (dt.datetime.now() - dt.timedelta(days=60)).strftime("%Y%m%dT")
forgot = [g for g in games if (g["pc"] >= 5 or g["gt"] >= 3 * 3600 or sess.get(skey(g), (0, 0))[1] >= 5) and "2000" < g["lp"][:4] and g["lp"] < cut60]
if len(forgot) >= 3: shelves["Forgotten Favourites"] = sorted(forgot, key=lambda g: g["lp"], reverse=True)

# From your journal: five-star games, playing now, finished, and today's game birthdays
JOURNAL = ["Playing Now", "My Five Stars", "Born Today", "Finished"]  # Born Today: retired, its file is removed
try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import pages
    have = {g["path"]: g for g in games}
    for name, ps in pages.shelves_extra().items():
        sel = [have[p] for p in ps if p in have]
        if sel: shelves[name] = sel
except Exception:
    pass
for name in JOURNAL:                                  # yesterday's birthdays must not stay
    f = os.path.join(OUT, "custom-%s.cfg" % name)
    if name not in shelves and os.path.exists(f): os.remove(f)

pool = [g for g in games if g["img"] and g["rating"] >= 0.6] or [g for g in games if g["img"]]
if pool:
    shelves["Game of the Day"] = [random.Random(dt.date.today().toordinal()).choice(pool)]
os.makedirs(OUT, exist_ok=True)
for name, sel in shelves.items():
    seen = set(); lines = []
    for g in sorted(sel, key=lambda g: g["path"].lower()) if name not in ("Hidden Gems", "Trending") else sel:
        if g["path"] not in seen: seen.add(g["path"]); lines.append(g["path"])
    with open(os.path.join(OUT, "custom-%s.cfg" % name), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
order = ["Game of the Day", "Playing Now", "Trending", "My Five Stars", "Born Today", "Finished", "Pick Back Up", "Forgotten Favourites", "Quick Plays", "Whats New", "Your Top 25", "Hidden Gems", "Couch Co-op", "Top Rated",
         "The 80s", "The 90s", "The 2000s"] + [n for n, _ in SERIES] + [n for n, _ in GENRES]
print(",".join(n for n in order if n in shelves))
