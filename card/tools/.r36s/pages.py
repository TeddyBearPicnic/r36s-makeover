#!/usr/bin/env python3
"""Pages for the R36S menu: this prints a simple description of a page, the menu draws it in your theme.
  pages.py hub | options | control | remix KEY | ...     pages.py tool '/roms/tools/.../Some Tool.sh'
Every item can carry an action: the arguments for the next page. '=' in front replaces the page, '~' refreshes it.
Works with plain Python 3.7+, no extra packages. Nothing here changes a save or a game file."""
import os, re, sys, json, glob, html, time, shlex, random, subprocess, datetime as dt

ARK = os.environ.get("ARK_HOME", "/home/ark")
CFG = os.path.join(ARK, ".config")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOTS = [r for r in os.environ.get("R36S_ROOTS", "/roms /roms2").split() if os.path.isdir(r)]
CARD = next((r for r in ROOTS if os.path.isdir(os.path.join(r, "tools"))), ROOTS[0] if ROOTS else "/roms")
TOOLS = os.path.join(CARD, "tools")
R36 = HERE if os.path.exists(os.path.join(HERE, "lib.sh")) else os.path.join(TOOLS, ".r36s")
OPT = os.environ.get("R36S_OPT", "/opt/system")
DATA = os.path.join(CFG, "r36s-journal.json")            # ratings, statuses, trophies, mixes, best scores
NOTES = os.path.join(TOOLS, "Game Notes")
SKIP = {"tools", "themes", "backups", "bios", "videos", "launchimages", "screenshots", "BGM", "ports", "bgmusic", "bgmusic-off", "options"}
TODAY = dt.date.today()
COLORS = ["indigo", "teal", "pink", "orange", "green", "blue", "purple", "red", "yellow"]

SYS = {"gb": "Game Boy", "gbc": "GB Color", "gba": "GBA", "nes": "NES", "famicom": "Famicom", "snes": "SNES", "sfc": "Super Famicom", "n64": "N64",
       "nds": "DS", "psx": "PlayStation", "psp": "PSP", "pspminis": "PSP Minis", "megadrive": "Mega Drive", "genesis": "Genesis", "mastersystem": "Master System",
       "gamegear": "Game Gear", "segacd": "Sega CD", "sega32x": "32X", "saturn": "Saturn", "dreamcast": "Dreamcast", "arcade": "Arcade", "mame": "MAME",
       "mame2003": "MAME 2003", "fbneo": "FBNeo", "neogeo": "Neo Geo", "ngp": "NG Pocket", "ngpc": "NGP Color", "neogeocd": "Neo Geo CD", "cps1": "CPS-1",
       "cps2": "CPS-2", "cps3": "CPS-3", "pcengine": "PC Engine", "tg16": "TurboGrafx", "pcenginecd": "PCE CD", "tg16cd": "TG-CD", "wonderswan": "WonderSwan",
       "wonderswancolor": "WS Color", "atari2600": "Atari 2600", "atari5200": "Atari 5200", "atari7800": "Atari 7800", "atarilynx": "Lynx", "virtualboy": "Virtual Boy",
       "pokemonmini": "Poke Mini", "dos": "DOS", "scummvm": "ScummVM", "amiga": "Amiga", "c64": "C64", "msx": "MSX", "msx2": "MSX2", "zxspectrum": "Spectrum",
       "pico-8": "PICO-8", "atomiswave": "Atomiswave", "naomi": "NAOMI", "fds": "Disk System", "sg-1000": "SG-1000", "3do": "3DO", "intellivision": "Intellivision",
       "coleco": "Coleco", "colecovision": "Coleco", "vectrex": "Vectrex", "supergrafx": "SuperGrafx", "satellaview": "Satellaview", "sufami": "Sufami"}


def sysname(s): return SYS.get(s, s.replace("_", " ").replace("-", " ").title() if len(s) > 4 else s.upper())


# ------------------------------------------------------------------ output
OUT = []


def cl(x): return re.sub(r"\s+", " ", str(x)).replace("|", "/").strip()
def out(kind, *f): OUT.append("|".join([kind] + [cl(x) for x in f]))
def title(t, sub="", badge=""):
    out("TITLE", t)
    if sub: out("SUB", sub)
    if badge: out("BADGE", badge)
def head(t): out("HEAD", t)
def card(icon, t, sub="", value="", progress="", action="", alt="", color=""): out("CARD", icon, t, sub, value, progress, action, alt, color)
def switch(icon, t, sub, on, action, color=""): out("SWITCH", icon, t, sub, 1 if on else 0, action, color)
def tile(icon, color, label, desc, action): out("TILE", icon, color, label, desc, action)
def text(t): out("TEXT", t)
def banner(kind, t): out("BANNER", kind, t)
def row(k, v): out("ROW", k, v)
def game(g, line, desc=""): out("GAME", g.get("img", ""), g["name"], line, desc)
def q(s): return shlex.quote(s)


def hm(m):
    h, mm = divmod(int(m), 60)
    return "%dh %02dm" % (h, mm) if h else "%dm" % mm


def plural(n, w, ws=None): return "%d %s" % (n, w if n == 1 else (ws or w + "s"))


# ------------------------------------------------------------------ data
def load():
    try: d = json.load(open(DATA, encoding="utf-8"))
    except (OSError, ValueError): d = {}
    if not isinstance(d, dict): d = {}
    for k in ("rating", "status", "trophies", "winners", "modes", "mix", "best"): d.setdefault(k, {})
    return d


def save(d):
    try:
        os.makedirs(CFG, exist_ok=True)
        tmp = DATA + ".%d.tmp" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, DATA)
        if os.geteuid() == 0:
            st = os.stat(ARK); os.chown(DATA, st.st_uid, st.st_gid)
    except OSError: pass


_S = None


def sessions():
    global _S
    if _S is None:
        _S = []
        try:
            for line in open(os.path.join(CFG, "r36s-sessions.csv"), encoding="utf-8", errors="replace"):
                p = line.rstrip("\n").split(",", 3)
                if len(p) == 4 and p[0].isdigit() and p[1].isdigit():
                    t = dt.datetime.fromtimestamp(int(p[0]))
                    if t.year >= 2025: _S.append(dict(t=t, day=t.date(), min=min(int(p[1]), 24 * 60), sys=p[2], game=p[3], key=p[2] + "/" + p[3]))
        except OSError: pass
        _S.sort(key=lambda s: s["t"])
    return _S


_G = None


def games():
    """Every game in the game lists. Kept in a small cache, re-read only for lists that changed."""
    global _G
    if _G is not None: return _G
    cf = os.path.join(CFG, "r36s-index.json")
    try: cache = json.load(open(cf, encoding="utf-8"))
    except (OSError, ValueError): cache = {}
    new = {}; dirty = False; _G = []
    for root in ROOTS:
        try: names = sorted(os.listdir(root))
        except OSError: continue
        for s in names:
            gl = os.path.join(root, s, "gamelist.xml")
            if s in SKIP or not os.path.isfile(gl): continue
            st = os.stat(gl); sig = "v1.%d.%d" % (st.st_size, st.st_mtime)
            c = cache.get(gl)
            if not c or c[0] != sig: c = [sig, read_list(root, s, gl)]; dirty = True
            new[gl] = c; _G += c[1]
    if dirty or len(new) != len(cache):
        try:
            os.makedirs(CFG, exist_ok=True)
            tmp = cf + ".%d.tmp" % os.getpid()
            with open(tmp, "w", encoding="utf-8") as f: json.dump(new, f, ensure_ascii=False)
            os.replace(tmp, cf)
            if os.geteuid() == 0:
                st = os.stat(ARK); os.chown(cf, st.st_uid, st.st_gid)
        except OSError: pass
    return _G


def read_list(root, s, gl):
    res = []; base = os.path.join(root, s)
    raw = open(gl, "rb").read().decode("utf-8", "replace")
    def full(p): return p if p.startswith("/") else os.path.normpath(os.path.join(base, p[2:] if p.startswith("./") else p))
    for m in re.finditer(r"<game\b.*?</game>", raw, re.S):
        g = {k: html.unescape(v.strip()) for k, v in re.findall(r"<(path|name|image|thumbnail|rating|releasedate|genre|players|playcount|lastplayed|hidden)>(.*?)</\1>", m.group(0), re.S)}
        p = g.get("path")
        if not p or g.get("hidden") == "true": continue
        p = full(p)
        if not os.path.isfile(p): continue
        img = g.get("image") or g.get("thumbnail") or ""
        img = full(img) if img else ""
        try: rating = float(g.get("rating") or 0)
        except ValueError: rating = 0
        rd = g.get("releasedate", ""); year = int(rd[:4]) if rd[:4].isdigit() else 0
        pl = re.findall(r"\d+", g.get("players", ""))
        res.append(dict(path=p, name=unnumber(g.get("name") or os.path.splitext(os.path.basename(p))[0]), sys=s, img=img if img and os.path.isfile(img) else "",
                        rating=rating, year=year if 1970 < year < 2026 else 0, md=rd[4:8] if len(rd) >= 8 else "", genre=g.get("genre", ""),
                        players=max(map(int, pl)) if pl else 1, pc=int(g["playcount"]) if g.get("playcount", "").isdigit() else 0,
                        lp=g.get("lastplayed", ""), key=s + "/" + os.path.basename(p).replace(",", " ")))
    return res


def desc(g):
    try: raw = open(os.path.join(os.path.dirname(g["path"]), "gamelist.xml"), "rb").read().decode("utf-8", "replace")
    except OSError: return ""
    bn = os.path.basename(g["path"])
    i = raw.find(html.escape(bn, quote=False))
    if i < 0: i = raw.find(bn)
    if i < 0: return ""
    a, b = raw.rfind("<game", 0, i), raw.find("</game>", i)
    m = re.search(r"<desc>(.*?)</desc>", raw[a:b], re.S)
    return cl(html.unescape(m.group(1))) if m else ""


def by_key(k): return next((g for g in games() if g["key"] == k), None)
def unnumber(n):
    """ "0827 Super Mario Bros. 3" -> "Super Mario Bros. 3" (years like 1942 and 007 stay) """
    return n if n.startswith("007") else re.sub(r"^(?!10[0-2] )(?:0\d{3}|\d{3})[ .]+(?=[^\s\-(\[])", "", n)


def nice(f): return unnumber(re.sub(r"\s*[\(\[].*?[\)\]]", "", os.path.splitext(f)[0]).strip()) or f
def played_keys(): return {s["key"] for s in sessions()} | {g["key"] for g in games() if g["pc"] > 0}


def minutes():
    m = {}
    for s in sessions(): m[s["key"]] = m.get(s["key"], 0) + s["min"]
    return m


def unique(gs):
    """The same game on two consoles or in two versions counts once."""
    seen, res = set(), []
    for g in gs:
        n = re.sub(r"[^a-z0-9]", "", nice(g["name"]).lower())
        if n not in seen: seen.add(n); res.append(g)
    return res


def streaks():
    days = sorted({s["day"] for s in sessions()})
    if not days: return 0, 0
    best = run = 1
    for a, b in zip(days, days[1:]):
        run = run + 1 if (b - a).days == 1 else 1; best = max(best, run)
    cur, d, have = 0, days[-1], set(days)
    if (TODAY - d).days > 1: return 0, best
    while d in have: cur += 1; d -= dt.timedelta(days=1)
    return cur, best


# ------------------------------------------------------------------ player level
RANKS = [(1, "Newcomer"), (3, "Rookie"), (5, "Player"), (8, "Regular"), (12, "Adventurer"), (16, "Veteran"), (21, "Expert"), (27, "Master"), (34, "Champion"), (42, "Legend"), (55, "Mythic")]


def level_of(xp):
    lv, need, left = 1, 300, xp                               # each level takes a little longer than the one before
    while left >= need: left -= need; lv += 1; need = int(300 + (lv - 1) * 90)
    return lv, left, need


def xp_parts(d=None):
    d = d or load(); S = sessions()
    fin = sum(1 for v in d["status"].values() if v == "finished")
    return [("Time played", sum(s["min"] for s in S) * 2, "2 XP a minute"), ("Different games", len({s["key"] for s in S}) * 40, "40 XP for each new game"),
            ("Days played", len({s["day"] for s in S}) * 30, "30 XP a day"), ("Games finished", fin * 300, "300 XP each"),
            ("Play modes", sum(v for k, v in d["modes"].items() if not k.startswith("_")) * 60, "60 XP for each mixtape, twist, score attack..."),
            ("Trophies", len(earned(d)) * 100, "100 XP each")]


def earned(d):
    ids = {t[0] for t in trophy_list(d)}; return {k: v for k, v in d["trophies"].items() if k in ids}


def level(d=None):
    xp = sum(p[1] for p in xp_parts(d)); lv, have, need = level_of(xp)
    return lv, have, need, xp, [n for l, n in RANKS if l <= lv][-1]


def p_level():
    d = load(); lv, have, need, xp, rank = level(d)
    title("Your level", "Everything you play adds up")
    out("HERO", "crown", "Level %d" % lv, "%s  ·  %d XP to level %d" % (rank, need - have, lv + 1), have * 100 // need)
    head("Where your XP comes from")
    for n, v, how in xp_parts(d): card({"Time played": "clock", "Different games": "gamepad-2", "Days played": "calendar-days", "Games finished": "flag", "Play modes": "swords", "Trophies": "trophy"}[n],
                                       n, how, format(v, ","), action={"Play modes": "hub", "Trophies": "trophies", "Games finished": "journal"}.get(n, "rhythm"),
                                       color=COLORS[len(n) % 9])
    nxt = next(((l, n) for l, n in RANKS if l > lv), None)
    if nxt: text("Next rank: %s, at level %d." % (nxt[1], nxt[0]))


def award(d=None):
    """Records new trophies. Returns the lines worth announcing."""
    d = d or load(); news = []; first = not d["trophies"] and not d.get("seen")
    for t in trophy_list(d):
        if t[4] >= t[5] and t[0] not in d["trophies"]:
            d["trophies"][t[0]] = TODAY.isoformat(); news.append("Trophy earned: %s" % t[1])
    if news or first:
        d["seen"] = 1; save(d)
    if first and len(news) > 3: news = ["%s waiting in My R36S" % plural(len(d["trophies"]), "trophy", "trophies")]
    return news


def gcard(g, value="", action=None, sub=None):
    card("gamepad-2", g["name"], sub if sub is not None else sysname(g["sys"]) + ("  ·  %d" % g["year"] if g["year"] else ""), value, "", action or "game " + q(g["key"]), "", COLORS[sum(map(ord, g["sys"])) % 9])


# ------------------------------------------------------------------ trophies
def trophy_list(d):
    S = sessions(); mins = sum(s["min"] for s in S); keys = {s["key"] for s in S}; syss = {s["sys"] for s in S}
    cur, best = streaks(); m = minutes(); fin = sum(1 for v in d["status"].values() if v == "finished")
    perday = {}
    for s in S: perday.setdefault(s["day"], set()).add(s["key"])
    night = sum(1 for s in S if s["t"].hour < 5); early = sum(1 for s in S if 5 <= s["t"].hour < 8)
    M = d["modes"]; tw = len(M.get("_twists", []))
    dec = {(g["year"] // 10) * 10 for g in games() if g["key"] in keys and g["year"]}
    wknd = {s["day"].isocalendar()[:2] for s in S if s["day"].weekday() == 5} & {s["day"].isocalendar()[:2] for s in S if s["day"].weekday() == 6}
    T = [("first", "Press Start", "Play your first game", "play", len(S), 1), ("h10", "Ten Hours In", "Play for 10 hours", "clock", mins // 60, 10),
         ("h50", "Fifty Strong", "Play for 50 hours", "flame", mins // 60, 50), ("h100", "Triple Digits", "Play for 100 hours", "medal", mins // 60, 100),
         ("g10", "Sampler", "Play 10 different games", "gamepad-2", len(keys), 10), ("g50", "Explorer", "Play 50 different games", "map", len(keys), 50),
         ("g100", "The Collector", "Play 100 different games", "library", len(keys), 100), ("s5", "World Tour", "Play on 5 consoles", "globe", len(syss), 5),
         ("s12", "Museum Curator", "Play on 12 consoles", "stamp", len(syss), 12), ("st3", "Warming Up", "Play 3 days in a row", "activity", best, 3),
         ("st7", "Whole Week", "Play 7 days in a row", "calendar-days", best, 7), ("st30", "Unstoppable", "Play 30 days in a row", "rocket", best, 30),
         ("love", "True Love", "Put 10 hours into one game", "heart", max(list(m.values()) or [0]) // 60, 10), ("fin1", "The End", "Finish a game", "flag", fin, 1),
         ("fin10", "Credits Roll", "Finish 10 games", "badge-check", fin, 10), ("marathon", "Marathon", "Play one game for 3 hours straight", "hourglass", max([s["min"] for s in S] or [0]), 180),
         ("owl", "Night Owl", "Play after midnight 5 times", "moon", night, 5), ("bird", "Early Bird", "Play before 8 am 5 times", "sun", early, 5),
         ("mix", "Variety Pack", "Play 5 games in one day", "layers", max([len(v) for v in perday.values()] or [0]), 5), ("time", "Time Traveller", "Play games from 3 decades", "history", len(dec), 3),
         ("wknd", "Weekend Plans", "Play both days of 4 weekends", "coffee", len(wknd), 4), ("rate", "The Critic", "Rate 10 games", "star", len(d["rating"]), 10),
         ("tw1", "Something's Different", "Play a game with a twist", "wand-sparkles", tw, 1), ("tw10", "Seen It Every Way", "Try all 10 twists", "palette", tw, 10),
         ("mix1", "Side A", "Get through a whole mixtape", "cassette-tape", M.get("mixtape", 0), 1), ("mix10", "Side B", "Get through 10 mixtapes", "disc-3", M.get("mixtape", 0), 10),
         ("pass", "Good Sport", "Pass the pad 10 times", "users", M.get("_passes", 0), 10), ("score", "Beat the Clock", "Finish 5 score attacks", "timer", M.get("score", 0), 5),
         ("prac", "One More Try", "Make 50 tries in practice loops", "repeat", M.get("_tries", 0), 50), ("myst", "Blind Date", "Play 5 mystery cartridges", "venetian-mask", M.get("mystery", 0), 5),
         ("rush", "Boss of Bosses", "Finish a boss rush", "swords", M.get("rush", 0), 1), ("show", "Settled", "Play 5 showdowns", "users", M.get("showdown", 0), 5), ("sab", "Partners in Crime", "Play 6 rounds of sabotage", "venetian-mask", M.get("sabotage", 0), 6),
         ("today", "Fresh Every Day", "Play today's remix on 5 days", "calendar-heart", len(M.get("_todays", [])), 5)]
    return T


def p_trophies():
    d = load(); award(d); T = trophy_list(d); got = [t for t in T if t[0] in d["trophies"]]
    title("Trophy room", "%d still to find" % (len(T) - len(got)), "%d / %d" % (len(got), len(T)))
    if got: head("Earned")
    for t in sorted(got, key=lambda t: d["trophies"][t[0]], reverse=True):
        day = dt.datetime.strptime(d["trophies"][t[0]], "%Y-%m-%d"); card(t[3], t[1], t[2], day.strftime("%b %d").replace(" 0", " "), color="yellow", action="trophies")
    head("Closest next")
    for t in sorted([t for t in T if t[0] not in d["trophies"]], key=lambda t: -t[4] / t[5]):
        v = "%d/%d" % (min(t[4], t[5]), t[5]) if t[0] != "marathon" else hm(t[4])
        card(t[3], t[1], t[2], v, min(100, t[4] * 100 // t[5]), "trophies", color="gray")


# ------------------------------------------------------------------ passport / calendar / rhythm
def p_passport():
    S = sessions(); have = {}
    for g in games(): have[g["sys"]] = have.get(g["sys"], 0) + 1
    first = {}
    for s in S: first.setdefault(s["sys"], s["day"])
    order = sorted(have, key=lambda s: (s not in first, first.get(s, TODAY), sysname(s)))
    got = [s for s in order if s in first]
    title("Console passport", "Play a console once to get its stamp", "%d / %d" % (len(got), len(order)))
    for i in range(0, len(order), 20):
        out("STAMPS", ";".join("%s:%d:%s" % (sysname(s).replace(":", " ").replace(";", " ")[:11], s in first, first[s].strftime("%d %b %y") if s in first else "not yet") for s in order[i:i + 20]))
    left = [s for s in order if s not in first]
    if left:
        head("Where to next?"); r = random.Random(TODAY.toordinal())
        for s in r.sample(left, min(4, len(left))):
            best = sorted([g for g in games() if g["sys"] == s], key=lambda g: (-g["rating"], not g["img"]))[:15]
            if best: g = r.choice(best); gcard(g, sub="Start your %s visit here" % sysname(s))
    else: banner("good", "Every console stamped. You've been everywhere!")


def p_rhythm():
    S = sessions(); title("Play rhythm", "When you play, and for how long")
    if not S: text("Play a few games first, then come back to see your rhythm."); return
    wd = [0] * 7; hr = [0] * 8
    for s in S: wd[s["day"].weekday()] += s["min"]; hr[s["t"].hour // 3] += s["min"]
    mon = TODAY - dt.timedelta(days=TODAY.weekday())
    this = sum(s["min"] for s in S if s["day"] >= mon); lastw = sum(s["min"] for s in S if mon - dt.timedelta(days=7) <= s["day"] < mon)
    out("STATS", hm(this), "this week", hm(lastw), "last week", hm(sum(s["min"] for s in S) / len(S)), "usual session")
    head("Days of the week"); out("BARS", ";".join("%s:%d" % (n, v) for n, v in zip("Mon Tue Wed Thu Fri Sat Sun".split(), wd)))
    head("Time of day"); out("BARS", ";".join("%s:%d" % (n, v) for n, v in zip(["12am", "3am", "6am", "9am", "12pm", "3pm", "6pm", "9pm"], hr)))
    dn = "Mondays Tuesdays Wednesdays Thursdays Fridays Saturdays Sundays".split()[wd.index(max(wd))]
    tn = ["after midnight", "in the small hours", "early in the morning", "in the morning", "around lunch", "in the afternoon", "in the evening", "late at night"][hr.index(max(hr))]
    text("You play most on %s and %s." % (dn, tn))


# ------------------------------------------------------------------ series tracker
SERIES = [("Mario", r"\bmario\b"), ("Zelda", r"zelda"), ("Sonic", r"\bsonic\b"), ("Mega Man", r"mega ?man|rockman"), ("Pokemon", r"pok[eé]mon"), ("Kirby", r"\bkirby"),
          ("Donkey Kong", r"donkey kong"), ("Metroid", r"metroid"), ("Castlevania", r"castlevania"), ("Final Fantasy", r"final fantasy"), ("Street Fighter", r"street fighter"),
          ("King of Fighters", r"king of fighters"), ("Metal Slug", r"metal slug"), ("Mortal Kombat", r"mortal kombat"), ("Contra", r"\bcontra\b"), ("Dragon Quest", r"dragon (quest|warrior)"),
          ("Fire Emblem", r"fire emblem"), ("Resident Evil", r"resident evil"), ("Crash Bandicoot", r"\bcrash\b.*(bandicoot|racing|bash)"), ("Tekken", r"tekken"), ("Bomberman", r"bomberman"),
          ("Wario", r"\bwario"), ("Star Wars", r"star wars"), ("Tetris", r"tetris"), ("Pac-Man", r"pac-?man"), ("Yoshi", r"yoshi"), ("Tony Hawk", r"tony hawk"), ("Harvest Moon", r"harvest moon"),
          ("Dragon Ball", r"dragon ?ball"), ("Spyro", r"\bspyro"), ("Double Dragon", r"double dragon"), ("Ninja Turtles", r"turtles|tmnt"), ("Need for Speed", r"need for speed"), ("Tomb Raider", r"tomb raider")]


def series_games(rx): return unique(sorted([g for g in games() if re.search(rx, g["name"], re.I)], key=lambda g: (g["key"] not in played_keys_c(), g["year"] or 9999)))


_pk = None
def played_keys_c():
    global _pk
    if _pk is None: _pk = played_keys()
    return _pk


def p_series(name=None):
    pk = played_keys_c()
    if name:
        gs = sorted(series_games(dict(SERIES)[name]), key=lambda g: (g["year"] or 9999, g["name"])); n = sum(1 for g in gs if g["key"] in pk)
        title(name, "In the order they came out", "%d / %d" % (n, len(gs)))
        nxt = next((g for g in gs if g["key"] not in pk), None)
        if nxt: head("Play next"); gcard(nxt, sub="%s  ·  %s" % (sysname(nxt["sys"]), nxt["year"] or "year unknown"))
        head("The whole series")
        for g in gs: card("circle-check" if g["key"] in pk else "circle-play", g["name"], "%s  ·  %s" % (sysname(g["sys"]), g["year"] or "year unknown"), "played" if g["key"] in pk else "", "", "game " + q(g["key"]), "", "green" if g["key"] in pk else "gray")
        return
    L = []
    for n, rx in SERIES:
        gs = series_games(rx)
        if len(gs) >= 3: L.append((n, sum(1 for g in gs if g["key"] in pk), len(gs)))
    title("Series tracker", "How much of each series have you played?")
    for n, a, b in sorted(L, key=lambda x: (-(x[1] > 0), -x[1] / x[2], -x[2])):
        card("puzzle", n, "All played!" if a == b else "", "%d / %d" % (a, b), a * 100 // b, "series " + q(n), "", COLORS[sum(map(ord, n)) % 9])
    if not L: text("No series with three or more games found yet.")


# ------------------------------------------------------------------ one game: status, stars, notes
STATUS = [("playing", "Playing now", "circle-play", "blue"), ("finished", "Finished", "flag", "green"), ("paused", "On pause", "pause", "orange"), ("dropped", "Not for me", "circle-x", "gray")]
QUICK = ["At a boss", "Stuck here", "Need to level up", "Looking for an item", "Good place to stop", "Start of a new area", "Try the other path", "Ask a friend"]


def note_file(g): return os.path.join(NOTES, re.sub(r'[\\/:*?"<>|]', "", nice(g["name"]))[:70] + ".txt")


def notes(g):
    try: return [l.strip() for l in open(note_file(g), encoding="utf-8", errors="replace") if l.strip() and not l.startswith("#")]
    except OSError: return []


def p_game(key, *do):
    g = by_key(key); d = load()
    if not g: title("Game not found"); text("It may have been moved or removed."); return
    if do:
        if do[0] == "rate": 
            n = int(do[1]); 
            if d["rating"].get(key) == n: d["rating"].pop(key); out("TOAST", "Rating removed")
            else: d["rating"][key] = n; out("TOAST", "%s  ·  %s out of 5" % (g["name"], plural(n, "star")))
        elif do[0] == "status":
            if d["status"].get(key) == do[1]: d["status"].pop(key)
            else:
                d["status"][key] = do[1]
                if do[1] == "finished": out("TOAST", "Congratulations! +300 XP")
        elif do[0] == "note":
            os.makedirs(NOTES, exist_ok=True); f = note_file(g); new = not os.path.exists(f)
            with open(f, "a", encoding="utf-8") as fh:
                if new: fh.write("# Notes for %s. Edit this on your PC if you like, one note per line.\n" % g["name"])
                fh.write("%s: %s\n" % (dt.datetime.now().strftime("%d %b"), QUICK[int(do[1])]))
            out("TOAST", "Note added")
        elif do[0] == "unnote":
            L = open(note_file(g), encoding="utf-8", errors="replace").read().splitlines()
            real = [i for i, l in enumerate(L) if l.strip() and not l.startswith("#")]
            if real: L.pop(real[-1]); open(note_file(g), "w", encoding="utf-8").write("\n".join(L) + "\n"); out("TOAST", "Last note removed")
        save(d); [out("TOAST", n) for n in award(d) if n.startswith("Trophy")]
    m = minutes().get(key, 0); n = sum(1 for s in sessions() if s["key"] == key); st = d["status"].get(key); r = d["rating"].get(key, 0)
    title(g["name"], "  ·  ".join(x for x in [sysname(g["sys"]), str(g["year"] or ""), g["genre"][:40]] if x), dict((a, b) for a, b, c, e in STATUS).get(st, ""))
    game(g, "%s over %s" % (hm(m), plural(n, "session")) if n else "Not played yet", desc(g))
    k = q(key); card("play", "Play it now", "", "", "", "!launch:" + g["path"], "", "green")
    if playable(g): card("wand-sparkles", "Play it differently", "Twists, speed, cheats and more", "", "", "remix " + k, "", "purple")
    head("Where are you with it?")
    for a, b, ic, co in STATUS: card(ic, b, "", "selected" if st == a else "", "", "~game %s status %s" % (k, a), "", co if st == a else "gray")
    head("Your stars")
    for i, w in ((5, "A favourite"), (4, "Really good"), (3, "Good"), (2, "Just okay"), (1, "Not great")): card("star", w, "", "%d / 5" % i, "", "~game %s rate %d" % (k, i), "", "yellow" if i == r else "gray")
    head("Notes to yourself")
    L = notes(g)
    for l in L[-6:]: text(l)
    card("notebook-pen", "Add a quick note", "Pick a line, or write your own on the PC", "", "", "note " + k, "", "purple")
    if L: card("undo-2", "Remove the last note", "", "", "", "~game %s unnote" % k, "", "gray")


def p_note(key):
    g = by_key(key); title("Quick note", g["name"] if g else "")
    for i, t in enumerate(QUICK): card("notebook-pen", t, "", "", "", "<game %s note %d" % (q(key), i), "", "purple")
    head("Longer notes"); text("On your PC, open tools / Game Notes on the card. Each game has its own text file and every line shows up here.")


def p_journal(which=None):
    d = load(); idx = {g["key"]: g for g in games()}; m = minutes()
    if which:
        name = {"unrated": "Not rated yet", "stars": "Your ratings"}.get(which) or dict((a, b) for a, b, c, e in STATUS)[which]
        if which == "unrated": ks = [k for k in sorted(m, key=lambda k: -m[k]) if k not in d["rating"]]
        elif which == "stars": ks = sorted(d["rating"], key=lambda k: -d["rating"][k])
        else: ks = [k for k, v in d["status"].items() if v == which]
        gs = [idx[k] for k in ks if k in idx][:80]; title(name, "", str(len(gs)))
        for g in gs: gcard(g, "%d / 5" % d["rating"][g["key"]] if g["key"] in d["rating"] else hm(m[g["key"]]) if g["key"] in m else "")
        if not gs: text("Nothing here yet.")
        return
    title("Game journal", "Keep track of what you're playing, finished and loved")
    c = {a: sum(1 for k, v in d["status"].items() if v == a and k in idx) for a, *_ in STATUS}
    out("STATS", c["playing"], "playing now", c["finished"], "finished", len(d["rating"]), "rated")
    seen, rec = set(), []
    for s in reversed(sessions()):
        if s["key"] not in seen and s["key"] in idx: seen.add(s["key"]); rec.append(s)
        if len(rec) == 6: break
    if rec:
        head("Played lately - open one to rate it or add a note")
        for s in rec: g = idx[s["key"]]; gcard(g, dict((a, b) for a, b, x, e in STATUS).get(d["status"].get(g["key"]), ""), sub="%s  ·  %s" % (sysname(g["sys"]), hm(m[g["key"]])))
    else: text("Play a game and it appears here, ready to rate.")
    head("Your lists")
    for a, b, ic, co in STATUS: card(ic, b, "", c[a], "", "journal " + a, "", co)
    card("star", "Your ratings", "", len(d["rating"]), "", "journal stars", "", "yellow"); card("circle-question-mark", "Not rated yet", "", "", "", "journal unrated", "", "gray")


# ------------------------------------------------------------------ games about games
def withart(): return unique([g for g in games() if g["img"]])


def p_duel(*a):
    """This or That: 8 games, 7 rounds, one winner."""
    f = "/tmp/r36s-duel.json"; d = load()
    if a and a[0] == "pick":
        try: st = json.load(open(f))
        except (OSError, ValueError): st = None
        if st and len(st["left"]) >= 2: w = st["left"].pop(int(a[1])); st["left"].pop(0) if int(a[1]) == 1 else st["left"].pop(0); st["next"].append(w)
        if st and len(st["left"]) < 2 and st["next"]: st["left"] = st["next"] + st["left"]; st["next"] = []
    else:
        G = withart(); top = [g for g in G if g["rating"] >= 0.7] or G
        if len(top) < 8: title("This or That"); text("This needs at least 8 games with box art."); return
        st = {"left": [g["key"] for g in random.sample(top, 8)], "next": []}
    if not st: p_duel(); return
    json.dump(st, open(f, "w"))
    n = len(st["left"]) + len(st["next"])
    if n == 1:
        g = by_key(st["left"][0]); d["winners"][g["key"]] = d["winners"].get(g["key"], 0) + 1; save(d)
        title("The winner!", "Out of 8 games, you chose this one"); game(g, "%s  ·  %s" % (sysname(g["sys"]), g["year"] or ""), desc(g))
        card("play", "Play it now", "", "", "", "!launch:" + g["path"], "", "green"); card("refresh-cw", "Go again", "8 new games", "", "", "=duel", "", "purple"); return
    size = 8 if n > 4 else 4 if n > 2 else 2
    title("This or That", "Which would you rather play right now?", {8: "Round 1", 4: "Semi-final", 2: "Final"}[size])
    for i in (0, 1):
        g = by_key(st["left"][i]); out("DUEL", g["img"], g["name"], "=duel pick %d" % i, "%s  ·  %s" % (sysname(g["sys"]), g["year"] or ""))
    text("Pair %d of %d" % (size // 2 - len(st["left"]) // 2 + 1, size // 2)); card("refresh-cw", "Different games", "", "", "", "=duel", "", "gray")


# ------------------------------------------------------------------ finding something to play
def p_surprise():
    pk = played_keys_c(); G = withart(); pool = [g for g in G if g["key"] not in pk and g["rating"] >= 0.7] or G or games()
    if not pool: title("Surprise me"); text("No games found."); return
    g = random.choice(pool); title("How about this?", "A good one you haven't played yet"); game(g, "%s  ·  %s" % (sysname(g["sys"]), g["year"] or ""), desc(g))
    card("play", "Play it now", "", "", "", "!launch:" + g["path"], "", "green"); card("dices", "Something else", "", "", "", "=surprise", "", "purple")


def p_continue():
    idx = {g["key"]: g for g in games()}; seen = []; m = minutes()
    for s in reversed(sessions()):
        if s["key"] in idx and s["key"] not in seen: seen.append(s["key"])
    if not seen: seen = [g["key"] for g in sorted([g for g in games() if g["lp"] > "2000"], key=lambda g: g["lp"], reverse=True)]
    title("Continue", "Pick up where you left off")
    if not seen: text("Play something first and it will be waiting here."); return
    g = idx[seen[0]]; game(g, "%s  ·  %s so far" % (sysname(g["sys"]), hm(m.get(g["key"], 0))), desc(g)); L = notes(g)
    if L: banner("info", "Your note: " + L[-1])
    card("play", "Keep playing", "", "", "", "!launch:" + g["path"], "", "green"); head("Or one of these")
    for k in seen[1:6]: gcard(idx[k], hm(m.get(k, 0)))


# ------------------------------------------------------------------ play modes (play.py runs them)
sys.path.insert(0, R36)
import play as pl

JOBDIR = pl.TMP
_ok = {}


def playable(g):
    """Does this console's emulator take twists, cheats and so on? (RetroArch does; the stand-alone ones don't.)"""
    if g["sys"] not in _ok:
        try: _ok[g["sys"]] = pl.supports(g["path"])
        except Exception: _ok[g["sys"]] = False
    return _ok[g["sys"]]


def pool(test=None, n=1, art=True):
    """n random games that can be played in a mode (well-rated first, each game once)."""
    G = [g for g in games() if (not art or g["img"]) and (not test or test(g))]
    top = [g for g in G if g["rating"] >= 0.7]; G = top if len(top) >= max(12, n * 2) else G or [g for g in games() if not test or test(g)]
    res, seen = [], set(); random.shuffle(G)
    for g in G:
        k = re.sub(r"[^a-z0-9]", "", nice(g["name"]).lower())
        if k in seen or not playable(g): continue
        seen.add(k); res.append(g)
        if len(res) == n: break
    return res


def go(job, after):
    os.makedirs(JOBDIR, exist_ok=True)
    json.dump(job, open(pl.JOB, "w"))
    if os.path.exists(pl.RESULT): os.remove(pl.RESULT)
    sh = JOBDIR + "/go.sh"; open(sh, "w").write("#!/bin/bash\nprintf '\\033c'\nARK_HOME=%s %s %s 2>&1\n" % (q(ARK), q(sys.executable), q(os.path.join(R36, "play.py"))))
    out("RUN", sh, after)


def result():
    try: return json.load(open(pl.RESULT))
    except (OSError, ValueError): return {}


def count(d, k, n=1): d["modes"][k] = d["modes"].get(k, 0) + n
def twist_img(t): return os.path.join(R36, "twists", (t or "none") + ".png")
def twist_name(t): return pl.TWISTS[t][0] if t in pl.TWISTS else "None"
def used_twist(d, t):
    if t and t not in d["modes"].setdefault("_twists", []): d["modes"]["_twists"].append(t)


PALETTES = [("GBC - " + a, b) for a, b in (("Blue", "Blue"), ("Red", "Red"), ("Green", "Green"), ("Orange", "Orange"), ("Yellow", "Yellow"), ("Brown", "Brown"), ("Pastel Mix", "Pastel"), ("Dark Green", "Forest"), ("Dark Blue", "Night"),
            ("Dark Brown", "Chocolate"), ("Inverted", "Inverted"), ("Grayscale", "Grey"))] + [("Special 1", "Surprise 1"), ("Special 2", "Surprise 2"), ("Special 3", "Surprise 3")]


def p_pick(mode, s=None, letter=None):
    """Choose a game for a mode: recent ones, then by console and letter."""
    to = {"remix": "remix ", "cheats": "cheats ", "pass": "passpad ", "score": "scoregame ", "sabotage": "sabotage ", "wifi": "wifi host ", "side": "picture "}[mode]
    name = {"remix": "Twists", "cheats": "Cheats", "pass": "Pass the pad", "score": "Score attack", "sabotage": "Sabotage", "wifi": "Start a Wi-Fi game", "side": "Sideways arcade"}[mode]
    ok = lambda g: playable(g) and (mode != "cheats" or g["sys"] in CHEATSYS) and (mode != "side" or g["sys"] in ARCADE)
    if s:
        G = sorted([g for g in games() if g["sys"] == s], key=lambda g: g["name"].lower())
        if mode == "cheats": have = cheat_names(s); G = [g for g in G if any(k in have for k in cheat_keys(g))]
        def ini(g): c = g["name"][:1].upper(); return c if "A" <= c <= "Z" else "#"
        title(sysname(s), {"cheats": "Games with cheats"}.get(mode, "Pick a game"), plural(len(G), "game"))
        if len(G) > 60 and not letter:
            for c in sorted({ini(g) for g in G}): tile("folder", COLORS[ord(c) % 9], c, plural(sum(1 for g in G if ini(g) == c), "game"), "pick %s %s %s" % (mode, q(s), q(c)))
            return
        for g in G:
            if not letter or ini(g) == letter: gcard(g, action=to + q(g["key"]), sub="  ·  ".join(x for x in (str(g["year"] or ""), g["genre"][:40]) if x))
        if not G: text("Nothing here for this one.")
        return
    title(name, {"remix": "Which game do you want to play differently?", "cheats": "Which game?", "pass": "Pick a game with quick rounds or lives", "score": "Pick a game with a score", "sabotage": "Which game?", "wifi": "Pick a game for two players", "side": "Tall games fill the screen when you turn the R36S"}[mode])
    if mode == "side":
        T = unique(sorted([g for g in games() if g["sys"] in ARCADE and rom_id(g) in TALL], key=lambda g: g["name"]))
        if T: head("Made for a tall screen")
        for g in T[:40]: gcard(g, action=to + q(g["key"]))
    idx = {g["key"]: g for g in games()}; seen = []
    for x in reversed(sessions()):
        if x["key"] in idx and x["key"] not in seen and ok(idx[x["key"]]): seen.append(x["key"])
        if len(seen) == 4: break
    if seen and mode != "score":
        head("Played lately")
        for k in seen: gcard(idx[k], action=to + q(k))
    if mode in ("pass", "score", "sabotage", "wifi"):
        rx = r"shoot|puzzle|pinball|platform|racing|run" if mode == "pass" else r"shoot|puzzle|pinball|breakout"
        g3 = pool(lambda g: g["players"] >= 2 and g["sys"] not in ("psx", "gba", "gb", "gbc", "gamegear"), 5) if mode == "wifi" else pool(lambda g: re.search(rx, g["genre"], re.I), 5)
        if g3:
            head("Good for this")
            for g in g3: gcard(g, action=to + q(g["key"]))
    c = {}
    for g in games(): c.setdefault(g["sys"], []).append(g)
    head("By console")
    for x in sorted(c, key=lambda x: sysname(x).lower()):
        if ok(c[x][0]): tile("gamepad-2", COLORS[sum(map(ord, x)) % 9], sysname(x), plural(len(c[x]), "game"), "pick %s %s" % (mode, q(x)))
    if not any(ok(v[0]) for v in c.values()): text("No games found that this works with.")


def by_path(p):
    g = next((g for g in games() if g["path"] == p), None)
    if g or not os.path.isfile(p): return g
    s = os.path.basename(os.path.dirname(p)); b = os.path.basename(p)         # not in a game list yet
    return dict(path=p, name=nice(b), sys=s, img="", rating=0, year=0, md="", genre="", players=1, pc=0, lp="", key=s + "/" + b.replace(",", " "))


def viapath(fn, p):
    g = by_path(p)
    if not g: title("Game not found"); return
    if not any(x["key"] == g["key"] for x in games()): games().append(g)
    fn(g["key"])


def p_remixpath(p): viapath(p_remix, p)
def p_cheatspath(p): viapath(p_cheats, p)
def p_gamepath(p): viapath(p_game, p)


def mix_job(m):
    j = {k: v for k, v in m.items() if k in pl.JOBKEYS and v}
    if not j.get("combo"): j.pop("cbtn", None)
    if not j.get("zoom"): j.pop("zpos", None)
    return j


CLEARS = [("off", "Original", "Soft and a little blurry"), ("crisp", "Crisp", "Every pixel sharp and even"), ("smooth", "Smooth HD", "Redraws the edges so they look drawn, not blocky")]
BUTTONS = [("a", "A"), ("b", "B"), ("x", "X"), ("y", "Y"), ("l", "L1"), ("r", "R1"), ("l2", "L2"), ("r2", "R2"), ("l3", "Left stick click"), ("r3", "Right stick click"), ("start", "Start"), ("select", "Select")]
ARCADE = {"arcade", "mame", "mame2003", "fbneo", "cps1", "cps2", "cps3", "neogeo"}
TALL = set("""pacman mspacman puckman pacplus jrpacman galaga galagao galaxian gaplus galaga88 digdug digdug2 dkong dkongjr dkong3 frogger centiped milliped invaders invadpt2 1941 1942 1943 1943kai 19xx varth xevious sxevious raiden raiden2 raidendx
    gunbird gunbird2 s1945 s1945ii s1945iii samuraia dodonpachi ddonpach ddonpchj donpachi dfeveron esprade guwange dogyuun batsugun truxton truxton2 tatsujin flyshark twincobr fshark outzone vimana kyukyoku ikaruga commando ikari mercs gunsmoke exedexes
    vulgus sonson pooyan gyruss timeplt junofrst scramble scobra zaxxon phoenix pleiads mrdo mrdocstl bombjack bagman qbert ladybug burgertime btime arkanoid arknoid2 rallyx newrally bosco mappy superpac grobda motos tutankhm amidar crush
    progear aerofgt fromance sngkace gunnail tdragon tdragon2 macross blkheart bjtwin strahl hachamf airduel terracre legion ufo warzard slapfigh tigerh getstar gwar guerrilla willow_""".split())


def rom_id(g): return os.path.splitext(os.path.basename(g["path"]))[0].lower()
def btn(b): return dict(BUTTONS).get(b, dict(up="Up", down="Down", left="Left", right="Right", none="Nothing").get(b, b))
def start_state(g): return pl.start_file(g["sys"], g["path"])


def summary(m):
    b = []
    if m.get("twist"): b.append(twist_name(m["twist"]))
    if m.get("speed"): b.append(pl.SPEEDS[m["speed"]][0])
    if m.get("cheats"): b.append(plural(len(m["cheats"]), "cheat"))
    look = [n for k, n in (("clear", "clearer"), ("zoom", "zoom"), ("bright", "brighter"), ("true", "true colours"), ("cblind", "colour help"), ("hd", "HD"), ("side", "sideways"), ("palette", "colours")) if m.get(k)]
    ctl = [n for k, n in (("fire", "auto-fire"), ("combo", "combo button"), ("pad", "own buttons"), ("stick", "stick"), ("hand", "one hand")) if m.get(k)]
    if len(look) > 2: look = ["own look"]
    if len(ctl) > 2: ctl = ["own controls"]
    b += look + ctl + [n for k, n in (("start", "skips intro"), ("net", "safety net"), ("smooth", "no slowdown"), ("quick", "quick buttons")) if m.get(k)]
    return "  ·  ".join(b[:5]) + (" ..." if len(b) > 5 else "")


def set_always(g, on):
    L = [l for l in fread(pl.ALWAYS).splitlines() if l.strip() and l != g["path"]] + ([g["path"]] if on else [])
    os.makedirs(CFG, exist_ok=True); open(pl.ALWAYS, "w").write("".join(l + "\n" for l in L))


def change(key, v):
    """One change to a game's set-up: name=value (none = off), or just a name for a switch."""
    d = load(); m = d["mix"].get(key, {}); a, eq, b = v.partition("="); g = by_key(key)
    if a.startswith("pad."):
        p = dict(m.get("pad") or {}); p[a[4:]] = b; m["pad"] = {k: t for k, t in p.items() if k != t}
    elif a == "clearpad": m["pad"] = {}
    elif eq: m[a] = "" if b == "none" else b
    else: m[a] = not m.get(a)
    if a == "combo" and m.get("combo"): m["fire"] = ""; m.setdefault("cbtn", "y")
    if a == "fire" and m.get("fire"): m["combo"] = ""
    d["mix"][key] = m
    if not mix_job(m):
        if m.get("always") and a != "always": m["always"] = False
        if not m.get("always"): d["mix"].pop(key, None)
    if g: set_always(g, bool(m.get("always")))
    save(d); return m


def noplay(g):
    title(g["name"] if g else "Game not found")
    if g: banner("info", "%s games run in their own emulator, which can't do this. It works with most 8 and 16-bit consoles, arcade and PlayStation." % sysname(g["sys"]))


def p_remix(key, do=None, v=None):
    g = by_key(key); d = load(); k = q(key)
    if not g or not playable(g): noplay(g); return
    m = d["mix"].get(key, {})
    if do == "go":
        used_twist(d, m.get("twist")); count(d, "remix") if mix_job(m) else None; save(d)
        title(g["name"], "Starting..."); go(dict(mix_job(m), mode="solo", roms=[g["path"]]), "after remix " + k); return
    if do == "setstart":
        title(g["name"], "Starting..."); go(dict(mode="solo", roms=[g["path"]], setstart=1, say="Play to where you want to begin, then quit the game"), "after setstart " + k); return
    if do == "clear": d["mix"].pop(key, None); save(d); set_always(g, False); m = {}; out("TOAST", "Back to normal")
    elif do == "set": m = change(key, v)
    j = mix_job(m); title(g["name"], summary(m) or "Change anything below, then start")
    card("play", "Start", "With your changes. The game itself is never altered" if j else "Nothing changed yet", "", "", "remix %s go" % k, "", "green")
    switch("bookmark-check", "Always start it like this", "Also when you open it from the normal game list", m.get("always"), "~remix %s set always" % k if j else "", "green")
    head("Change the world")
    card("wand-sparkles", "Twist", pl.TWISTS[m["twist"]][3] if m.get("twist") else "Mirror World, Torchlight, Neon...", twist_name(m.get("twist")), "", "twist " + k, "", "purple")
    card("gauge", "Speed", "Slow motion for hard parts, turbo for show-offs", pl.SPEEDS[m["speed"]][0] if m.get("speed") else "normal", "", "speed " + k, "", "orange")
    head("See and feel it better")
    look = summary({x: m[x] for x in ("clear", "zoom", "bright", "true", "cblind", "hd", "side", "palette") if m.get(x)}); ctl = summary({x: m[x] for x in ("fire", "combo", "pad", "stick", "hand") if m.get(x)})
    card("eye", "Picture", "Clearer, zoom, brighter, true colours, sideways", look or "normal", "", "picture " + k, "", "blue")
    card("gamepad-2", "Controls", "Auto-fire, combo button, your own layout, one hand", ctl or "normal", "", "controls " + k, "", "indigo")
    head("Make it easier"); C = cheat_sets(g); n = len(C[0][1]) if C else 0
    card("key-round", "Cheats", "%d ready for this game" % n if n else "None known for this game", plural(len(m["cheats"]), "on", "on") if m.get("cheats") else "", "", "cheats " + k if n else "", "", "yellow")
    if os.path.exists(start_state(g)): switch("fast-forward", "Skip the intro", "Opens at the start point you set", m.get("start"), "~remix %s set start" % k, "teal")
    card("flag", "Set a new start point" if os.path.exists(start_state(g)) else "Skip the intro", "Play past the logos and menus, then quit. It opens there from now on", "", "", "remix %s setstart" % k, "", "teal")
    switch("shield-check", "Safety net", "Saves your spot every minute. Go back to any of the last 10", m.get("net"), "~remix %s set net" % k, "green")
    if net_spots(g): card("history", "Go back to a spot", "", plural(len(net_spots(g)), "spot"), "", "net " + k, "", "green")
    switch("sparkles", "No slowdown or flicker", "Gives the old console more power than it had", m.get("smooth"), "~remix %s set smooth" % k, "teal")
    switch("zap", "Quicker buttons", "Takes a frame of delay off every press", m.get("quick"), "~remix %s set quick" % k, "blue")
    if j or m: head("Done with it?"); card("undo-2", "Back to normal", "", "", "", "~remix %s clear" % k, "", "gray")


def p_picture(key, v=None):
    g = by_key(key); k = q(key); m = change(key, v) if v else load()["mix"].get(key, {}); a = "~picture %s " % k
    title("Picture", g["name"]); head("How sharp?")
    for x, n, ds in CLEARS: out("PIC", look_img(x), n if x != "off" else "Default", ds if x != "off" else "Follows Clear Picture in My R36S", a + "clear=" + ("none" if x == "off" else x), 1 if (m.get("clear") or "off") == x else 0)
    head("Zoom - click the right stick in the game to switch it on and off")
    for z, n in (("none", "Off"), ("1.25", "A little"), ("1.5", "Half as big again"), ("2", "Twice as big")): card("search", n, "", "selected" if (m.get("zoom") or "none") == z else "", "", a + "zoom=" + z, "", "green" if (m.get("zoom") or "none") == z else "gray")
    if m.get("zoom"):
        for z, n in (("none", "Middle"), ("top", "Top"), ("bottom", "Bottom"), ("left", "Left side"), ("right", "Right side")): card("target", "Look at: " + n, "", "selected" if (m.get("zpos") or "none") == z else "", "", a + "zpos=" + z, "", "green" if (m.get("zpos") or "none") == z else "gray")
    head("Brighter dark games")
    for x, n in (("none", "Normal"), ("1", "Brighter"), ("2", "Much brighter")): out("PIC", look_img({"none": "off"}.get(x, "bright" + x)) if x != "none" else twist_img("none"), n, "", a + "bright=" + x, 1 if (m.get("bright") or "none") == x else 0)
    head("Colours")
    if g["sys"] in ("gb", "sgb"): card("palette", "Game Boy colours", "15 colour sets", dict(PALETTES).get(m.get("palette"), "normal"), "", "palette " + k, "", "green")
    switch("sun", "True colours", "GBA and Color games were made for a dim screen. This makes them look right on yours", m.get("true"), a + "true", "orange")
    for x, n in (("none", "Colour help off"), ("1", "Red looks dark"), ("2", "Red and green mix"), ("3", "Blue and yellow mix")): out("PIC", look_img("cb" + x) if x != "none" else twist_img("none"), n, "Shifts the colours that are hard to tell apart", a + "cblind=" + x, 1 if (m.get("cblind") or "none") == x else 0)
    if g["sys"] in ("psx", "n64", "dreamcast", "saturn"): head("3D"); switch("sparkles", "Sharper 3D", "Draws it in more detail. Turn it off if a game slows down", m.get("hd"), a + "hd", "purple")
    if g["sys"] in ARCADE:
        head("Turn the R36S on its side"); text("For tall arcade games. They fill the whole screen, and the D-pad turns with them.")
        for x, n, ds in (("none", "Normal", ""), ("cw", "Left side up", "Turn it so the D-pad is at the top"), ("ccw", "Right side up", "Turn it so the D-pad is at the bottom")): card("smartphone", n, ds, "selected" if (m.get("side") or "none") == x else "", "", a + "side=" + x, "", "green" if (m.get("side") or "none") == x else "gray")


def look_img(n): return os.path.join(R36, "twists", "look-%s.png" % n)


def p_controls(key, v=None):
    g = by_key(key); k = q(key); m = change(key, v) if v else load()["mix"].get(key, {}); a = "~controls %s " % k; P = m.get("pad") or {}
    title("Controls", g["name"]); head("Auto-fire - hold R2")
    for b, n in [("none", "Off")] + BUTTONS[:4]: card("zap", n if b == "none" else "R2 taps %s very fast" % n, "", "selected" if (m.get("fire") or "none") == b else "", "", a + "fire=" + b, "", "green" if (m.get("fire") or "none") == b else "gray")
    head("One-button move - R2 to the right, L2 to the left")
    import padhelper as ph
    for c, n in [("none", "Off")] + [(c, x[0]) for c, x in ph.MOVES.items()]: card("swords", n, "", "selected" if (m.get("combo") or "none") == c else "", "", a + "combo=" + c, "", "green" if (m.get("combo") or "none") == c else "gray")
    if m.get("combo"):
        for b, n in BUTTONS[:6]: card("circle-play", "Finish it with " + n, "", "selected" if m.get("cbtn") in (b, b + "1") else "", "", a + "cbtn=" + {"l": "l1", "r": "r1"}.get(b, b), "", "green" if m.get("cbtn") in (b, b + "1") else "gray")
    head("Your own layout")
    for b, n in BUTTONS: card("keyboard", n + (" works as " + btn(P[b]) if b in P else ""), "", "changed" if b in P else "", "", "button %s %s" % (k, b), "", "indigo" if b in P else "gray")
    if P: card("undo-2", "Put all buttons back", "", "", "", a + "clearpad", "", "gray")
    head("Move with")
    for x, n, ds in (("none", "Automatic", "The left stick works like the D-pad"), ("stick", "Real left stick", "For 3D games that understand a stick"), ("right", "Right stick", "Works like the D-pad"), ): card("joystick", n, ds, "selected" if (m.get("stick") or "none") == x else "", "", a + "stick=" + x, "", "green" if (m.get("stick") or "none") == x else "gray")
    head("One hand")
    for x, n, ds in (("none", "Two hands", ""), ("right", "Right hand only", "Right stick moves. R1 = A, R2 = B, click the stick = Start"), ("left", "Left hand only", "Left stick or D-pad moves. L1 = A, L2 = B, click the stick = Start")): card("user", n, ds, "selected" if (m.get("hand") or "none") == x else "", "", a + "hand=" + x, "", "green" if (m.get("hand") or "none") == x else "gray")


def p_button(key, b):
    P = load()["mix"].get(key, {}).get("pad") or {}; cur = P.get(b, b); title(btn(b) + " should work as...", by_key(key)["name"])
    for t, n in BUTTONS + [("up", "Up"), ("down", "Down"), ("left", "Left"), ("right", "Right"), ("none", "Nothing")]: card("keyboard", n, "Normal" if t == b else "", "selected" if t == cur else "", "", "<controls %s pad.%s=%s" % (q(key), b, t), "", "green" if t == cur else "gray")


def p_clear(v=None, big="", to=""):
    """The picture of every game at once."""
    import bigconsoles as bc
    if v == "big" and big in bc.RULES:
        pre = [] if os.geteuid() == 0 or os.environ.get("R36S_NOSUDO") else ["sudo", "-n", "env", "ARK_HOME=" + ARK]
        r = subprocess.run(pre + [sys.executable, os.path.join(HERE, "bigconsoles.py"), "set", big, to], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout.strip()
        out("TOAST", ("Sharper from the next game" if to == "sharp" else "Back to normal") if r.isdigit() and int(r) else "Nothing was changed"); v = None
    if v:
        if v != "off" and CTL["crt"][5](): out("TOAST", "CRT Look turned off, they don't mix"); flip("crt")
        n = pl.clear_all(v); os.makedirs(CFG, exist_ok=True); open(conf("r36s-clear-asked"), "w").write("1")
        out("TOAST", "Back to the original picture" if v == "off" else "Clear Picture is on for every game" if n else "No emulator settings found, nothing changed")
    try: cur = json.load(open(pl.CLEAR)).get("mode", "off")
    except (OSError, ValueError): cur = "off"
    title("Clear picture", "For every game that runs in RetroArch"); head("Pick a look")
    for x, n, ds in CLEARS: out("PIC", look_img(x), n, ds, "~clear " + x, 1 if x == cur else 0)
    head("N64, DS and PSP")
    for k, n, ic, co in (("n64", "Nintendo 64", "gamepad-2", "green"), ("ds", "Nintendo DS", "smartphone", "blue"), ("psp", "PSP", "gamepad-2", "purple")):
        s = bc.status(k)
        if s in ("sharp", "normal"): switch(ic, "Sharper " + n, "3D is drawn at twice the size" if k != "n64" else "Drawn at the full size of the screen", s == "sharp", "~clear big %s %s" % (k, "normal" if s == "sharp" else "sharp"), co)
        else: card(ic, n, "Already as sharp as it can be" if s == "best" else "Its settings were not found. Play one game first, then look again", "", "", "", "", "gray")
    text("These three have to work harder for it. If a game gets slow, switch it off again: everything goes back exactly as it was.")
    text("Crisp suits everything. Smooth HD works the screen harder, so if a game slows down, go back to Crisp."); text("Each game can also have its own look: open it, then Play It Differently, then Picture.")


def net_spots(g): return sorted(glob.glob(glob.escape("%s/%s/%s" % (pl.NET, g["sys"], os.path.splitext(os.path.basename(g["path"]))[0])) + "/*.state"), reverse=True)


def p_net(key):
    g = by_key(key); title("Go back to a spot", g["name"])
    for f in net_spots(g): t = dt.datetime.fromtimestamp(os.path.getmtime(f)); out("PIC", f + ".png", t.strftime("%H:%M"), t.strftime("%A %d %B").replace(" 0", " "), "moment %s %s" % (q(f + ".png"), q(key)), 0)
    if not net_spots(g): text("Turn on Safety net and play for a minute.")


def p_twist(key):
    m = load()["mix"].get(key, {}).get("twist") or "none"; title("Pick a twist", by_key(key)["name"] if by_key(key) else "")
    out("PIC", twist_img("none"), "Normal", "No twist", "<remix %s set twist=none" % q(key), 1 if m == "none" else 0)
    for t, (n, ic, co, ds) in pl.TWISTS.items(): out("PIC", twist_img(t), n, ds, "<remix %s set twist=%s" % (q(key), t), 1 if m == t else 0)


def p_speed(key):
    m = load()["mix"].get(key, {}).get("speed") or "none"; title("Speed", by_key(key)["name"] if by_key(key) else "")
    for a, n, ds, ic in (("none", "Normal", "", "play"), ("slow", "Slow motion", "70%. For that one impossible level", "bed"), ("fast", "Turbo", "130%. A little unfair", "fast-forward"), ("crazy", "Crazy fast", "175%. Why would you do this", "rocket")):
        card(ic, n, ds, "selected" if a == m else "", "", "<remix %s set speed=%s" % (q(key), a), "", "green" if a == m else "gray")


def p_palette(key):
    m = load()["mix"].get(key, {}).get("palette") or "none"; title("Game Boy colours", by_key(key)["name"] if by_key(key) else "")
    for a, n in [("none", "Normal")] + PALETTES: card("palette", n, "", "selected" if a == m else "", "", "<remix %s set %s" % (q(key), q("palette=" + a)), "", "green" if a == m else "gray")


# ---- cheats
CHEATSYS = {"gb": "gb", "sgb": "gb", "gbc": "gbc", "gba": "gba", "nes": "nes", "famicom": "nes", "fds": "fds", "snes": "snes", "sfc": "snes", "snes-hacks": "snes", "megadrive": "megadrive", "genesis": "megadrive", "mastersystem": "mastersystem",
            "gamegear": "gamegear", "psx": "psx", "pcengine": "pcengine", "turbografx": "pcengine", "tg16": "pcengine", "atari7800": "atari7800"}


def cheat_norm(n):
    n = re.sub(r"^\d{3,4} +", "", n); n = re.sub(r"\s*[\(\[].*", "", n); n = re.sub(r"^(.*), (The|A|An)\b", r"\2 \1", n)
    return re.sub(r"[^a-z0-9]", "", n.lower().replace("&", "and"))


def cheat_keys(g): return [k for k in (cheat_norm(os.path.splitext(os.path.basename(g["path"]))[0]), cheat_norm(g["name"])) if k]


def cheat_zip(s): return os.path.join(R36, "cheats", CHEATSYS.get(s, "-") + ".zip")
def cheat_names(s):
    import zipfile
    try:
        with zipfile.ZipFile(cheat_zip(s)) as z: return set(z.namelist())
    except (OSError, zipfile.BadZipFile): return set()


def cheat_sets(g):
    """[(label, [[description, code...]...]), ...] with the list that fits this copy of the game first."""
    import zipfile
    if not os.path.exists(cheat_zip(g["sys"])): return []
    try:
        with zipfile.ZipFile(cheat_zip(g["sys"])) as z:
            names = set(z.namelist()); k = next((k for k in cheat_keys(g) if k in names), None)
            if not k: return []
            L = json.loads(z.read(k).decode("utf-8"))
    except (OSError, ValueError, zipfile.BadZipFile): return []
    f = os.path.basename(g["path"]).lower(); rev = "rev" in f
    def fit(x):
        t = x[0].lower(); sc = 0
        for w in ("usa", "europe", "japan", "world", "australia"):
            if w in f and w in t: sc += 4
            elif w in t and w not in f: sc -= 1
        return -(sc - (2 if ("rev" in t) != rev else 0) - (3 if "diff" in t else 0) + min(len(x[1]), 40) / 40.0)
    return [(x[0].strip() or "Standard", x[1]) for x in sorted(L, key=fit)]


NICE = [r"infinite.*(li[fv]e|health|energy|hp\b)|invincib|(li[fv]es|health|energy).*infinite", r"infinite|unlimited|max|999|99\b", r"start with|level select|stage select|all levels|unlock|complete|all ", r"jump|run|fast|speed|moon"]


def p_cheats(key, do=None, v=None, st="0"):
    g = by_key(key); d = load(); k = q(key); S = cheat_sets(g) if g else []
    if not S: title(g["name"] if g else "Cheats"); text("No cheats are known for this game."); return
    si = min(int(st), len(S) - 1); L = S[si][1]; m = d["mix"].setdefault(key, {}); on = m.get("cheats", [])
    if do == "flip":
        c = L[int(v)]
        if c in on: on.remove(c)
        else: on.append(c)
        m["cheats"] = on; save(d)
    elif do == "off": m["cheats"] = on = []; save(d); out("TOAST", "All cheats off")
    elif do == "go": title(g["name"], "Starting..."); go(dict(mix_job(m), mode="solo", roms=[g["path"]]), "after cheats " + k); count(d, "cheats"); save(d); return
    title("Cheats", g["name"], "%d on" % len(on) if on else "")
    card("play", "Start with cheats" if on else "Start", "A copy of your save is kept first" if on else "Turn on what you want below. A few at a time works best", "", "", "cheats %s go" % k, "", "green")
    def rank(i): return next((n for n, rx in enumerate(NICE) if re.search(rx, L[i][0], re.I)), 9)
    order = sorted(range(len(L)), key=lambda i: (rank(i), i))
    if len(L) <= 12: order = list(range(len(L)))
    last = None
    for i in order[:80]:
        h = {0: "Stay alive", 1: "Never run out", 2: "Head start", 3: "Move differently"}.get(rank(i), "Everything else") if len(L) > 12 else None
        if h != last and h: head(h); last = h
        switch("key-round", L[i][0], "", L[i] in on, "~cheats %s flip %d %d" % (k, i, si), "yellow")
    card("undo-2", "Turn them all off", "", "", "", "~cheats %s off 0 %d" % (k, si), "", "gray")
    if len(S) > 1:
        head("Don't work? Try another list")
        for n, (lab, l2) in enumerate(S[:5]):
            if n != si: card("list-checks", lab[:50], plural(len(l2), "cheat"), "", "", "=cheats %s list 0 %d" % (k, n), "", "gray")


# ---- today / spin / mystery / mixtape / pass / score / practice
def today_mix():
    r = random.Random(TODAY.toordinal() * 7); G = sorted([g for g in games() if g["rating"] >= 0.75 and g["img"]] or games(), key=lambda g: g["key"]); r.shuffle(G)
    g = next((g for g in G[:400] if playable(g)), None); return g, twist_name(r.choice(sorted(pl.TWISTS)))


def offer(g, t, line, start, again):
    ds = pl.TWISTS[t][3]
    out("DUEL", g["img"], g["name"], "", sysname(g["sys"]) + ("  ·  %d" % g["year"] if g["year"] else "")); out("DUEL", twist_img(t), twist_name(t), "", "The twist")
    card("play", "Play it", ds, "", "", start, "", "green")
    if again: card("dices", "Spin again", "", "", "", again, "", "purple")
    text(line)


def p_today(do=None):
    g, tn = today_mix(); d = load()
    if not g: title("Today's remix"); text("No games found that this works with."); return
    t = next(k for k, x in pl.TWISTS.items() if x[0] == tn)
    if do == "go":
        used_twist(d, t); count(d, "remix"); L = d["modes"].setdefault("_todays", []); L.append(TODAY.isoformat()) if TODAY.isoformat() not in L else None; save(d)
        title("Today's remix", "Starting..."); go(dict(mode="solo", roms=[g["path"]], twist=t), "after today"); return
    title("Today's remix", TODAY.strftime("%A %d %B").replace(" 0", " "), "Played" if TODAY.isoformat() in d["modes"].get("_todays", []) else "")
    offer(g, t, "A new game and twist every day.", "today go", None)


def p_spin(key=None, t=None):
    d = load()
    if key:
        g = by_key(key); used_twist(d, t); count(d, "remix"); save(d); title("Spin", "Starting..."); go(dict(mode="solo", roms=[g["path"]], twist=t), "after spin"); return
    G = pool(None, 1)
    if not G: title("Spin"); text("No games found that this works with."); return
    t = random.choice(sorted(pl.TWISTS)); title("Spin", "A random game with a random twist"); offer(G[0], t, "Don't like it? Spin again.", "spin %s %s" % (q(G[0]["key"]), t), "=spin")


def p_mystery(do=None):
    d = load()
    if do == "go":
        pk = played_keys_c(); G = pool(lambda g: g["key"] not in pk, 1) or pool(None, 1)
        if not G: title("Mystery game"); text("No games found that this works with."); return
        title("Mystery game", "Starting..."); go(dict(mode="solo", roms=[G[0]["path"]]), "after mystery " + q(G[0]["key"])); return
    title("Mystery game", "No box, no name, just play"); out("HERO", "venetian-mask", "What will it be?", "A good game you haven't played. We'll tell you after", "")
    card("play", "Start", "", "", "", "mystery go", "", "green"); row("Mystery games played", d["modes"].get("mystery", 0))


TAPES = [("all", "The good stuff", "Well-rated games from everywhere", "star", None), ("arcade", "Arcade night", "Quick, loud and hard", "joystick", lambda g: g["sys"] in ("arcade", "mame", "mame2003", "fbneo", "cps1", "cps2", "cps3", "neogeo")),
         ("jump", "Jump!", "Platform games only", "footprints", lambda g: re.search("platform", g["genre"], re.I)), ("race", "Pedal down", "Racing games only", "flag", lambda g: re.search("rac|driv", g["genre"], re.I)),
         ("boom", "Shoot 'em all", "Shooters only", "rocket", lambda g: re.search("shoot", g["genre"], re.I)), ("pocket", "Pocket tape", "Game Boy, Color, Advance and Game Gear", "gamepad-2", lambda g: g["sys"] in ("gb", "gbc", "gba", "gamegear", "ngp", "ngpc", "wonderswan", "wonderswancolor")),
         ("fav", "Your games", "Games you've played before", "heart", lambda g: g["key"] in played_keys_c())]


def p_mixtape(kind=None, mins="3", tw="0", start=None):
    if not kind:
        title("Mixtape", "Six games, a few minutes each, no stopping")
        for k, n, ds, ic, f in TAPES: card(ic, n, ds, "", "", "mixtape " + k, "", COLORS[len(n) % 9])
        text("Nothing you do on a mixtape touches your real saves."); return
    n, ds, ic, f = next(x[1:] for x in TAPES if x[0] == kind)
    if start:
        G = pool(f, 6, art=False)
        if len(G) < 2: title(n); text("Not enough games for this tape."); return
        T = [random.choice(sorted(pl.TWISTS)) for _ in G]; job = dict(mode="mixtape", roms=[g["path"] for g in G], secs=int(mins) * 60)
        if tw == "1": job["twists"] = T
        title(n, "Starting..."); go(job, "after mixtape " + kind); return
    title(n, ds); card(ic, "Press play", "6 games, %s each" % plural(int(mins), "minute"), "", "", "mixtape %s %s %s go" % (kind, mins, tw), "", "green")
    head("How long each?")
    for m in ("1", "2", "3", "5"): card("timer", plural(int(m), "minute"), "", "selected" if m == mins else "", "", "=mixtape %s %s %s" % (kind, m, tw), "", "green" if m == mins else "gray")
    head("Extra"); switch("wand-sparkles", "Twist every game", "Each one gets a surprise twist", tw == "1", "=mixtape %s %s %s" % (kind, mins, "0" if tw == "1" else "1"), "purple")


def p_passpad(key, n="2", secs="60", start=None):
    g = by_key(key)
    if not g or not playable(g): p_remix(key); return
    k = q(key)
    if start: title("Pass the pad", "Starting..."); go(dict(mode="passpad", roms=[g["path"]], players=int(n), secs=int(secs)), "after passpad " + k); return
    title("Pass the pad", g["name"]); card("users", "Start", "The game pauses when it's time to swap", "", "", "passpad %s %s %s go" % (k, n, secs), "", "green")
    head("How many players?")
    for x in "234": card("user", "%s players" % x, "", "selected" if x == n else "", "", "=passpad %s %s %s" % (k, x, secs), "", "green" if x == n else "gray")
    head("How long is a turn?")
    for x, t in (("30", "30 seconds"), ("60", "1 minute"), ("120", "2 minutes"), ("300", "5 minutes")): card("timer", t, "", "selected" if x == secs else "", "", "=passpad %s %s %s" % (k, n, x), "", "green" if x == secs else "gray")


def shots_of(g): return sorted(glob.glob(glob.escape(os.path.join(pl.SCORES, os.path.splitext(os.path.basename(g["path"]))[0])) + "/2*.png"), reverse=True)


def p_score():
    d = load(); title("Score attack", "One game, one clock. The final screen is kept as proof"); card("search", "Pick a game", "", "", "", "pick score", "", "green")
    have = [g for g in games() if g["key"] in d["best"] and os.path.exists(d["best"][g["key"]])]
    if have:
        head("Scores to beat")
        for g in have[:30]: out("PIC", d["best"][g["key"]], g["name"], sysname(g["sys"]), "scoregame " + q(g["key"]), 0)
    else: text("Your best final screens will hang here.")


def p_scoregame(key, secs=None):
    g = by_key(key); d = load(); k = q(key)
    if not g or not playable(g): p_remix(key); return
    if secs: title("Score attack", "Starting..."); go(dict(mode="score", roms=[g["path"]], secs=int(secs)), "after score " + k); return
    title("Score attack", g["name"]); b = d["best"].get(key, "")
    if b and os.path.exists(b): out("GAME", b, "The one to beat", dt.datetime.fromtimestamp(os.path.getmtime(b)).strftime("%d %B %Y").lstrip("0"), "The clock starts as soon as the game does, so get through the title screen fast.")
    head("On the clock")
    for m, n in ((2, "Sprint"), (3, "Classic"), (5, "Long run")): card("timer", n, plural(m, "minute"), "", "", "scoregame %s %d" % (k, m * 60), "", "red")


def moments(n=36):
    """Save states that have a picture, newest first."""
    G = {}; dirs = set()
    for g in games(): G.setdefault((os.path.splitext(os.path.basename(g["path"]))[0]), []).append(g); dirs.add(os.path.dirname(g["path"]))
    L = []
    for d0 in sorted(dirs) + [os.path.join(ARK, ".config", f, "states") for f in ("retroarch", "retroarch32")]:
        for sub in ("", "/*"):
            for p in glob.glob(glob.escape(d0) + sub + "/*.state*.png"):
                m = re.match(r"(.*)\.state(\d*|\.auto)\.png$", os.path.basename(p))
                if not m or not os.path.exists(p[:-4]) or "/media/" in p or "/downloaded_images/" in p: continue
                c = G.get(m.group(1), []); g = next((x for x in c if os.path.dirname(p).startswith(os.path.dirname(x["path"]))), c[0] if c else None)
                if g: L.append((os.path.getmtime(p), p, g, m.group(2)))
    L.sort(key=lambda x: -x[0]); return L[:n]


def p_moments():
    title("Moments", "Every save you made, by picture"); L = moments()
    for t, p, g, slot in L: out("PIC", p, g["name"], "%s  ·  %s" % (sysname(g["sys"]), dt.datetime.fromtimestamp(t).strftime("%d %b %Y").lstrip("0")), "moment %s %s" % (q(p), q(g["key"])), 0)
    if not L: text("Save your spot in a game (hold Fn and press Up), and a picture of it appears here.")


def p_moment(p, key, do=None):
    g = by_key(key); a = "%s %s" % (q(p), q(key))
    if not g or not os.path.exists(p[:-4]): title("Moment"); text("That save isn't there any more."); return
    if not playable(g): p_remix(key); return
    d = load(); R = d.setdefault("rush", []); mine = [key, p[:-4]] in R
    if do == "rush": R.remove([key, p[:-4]]) if mine else R.append([key, p[:-4]]); mine = not mine; save(d); out("TOAST", "Added to your boss rush" if mine else "Taken out of your boss rush"); do = None
    if do == "carry":
        title(g["name"], "Starting..."); go(dict(mix_job(d["mix"].get(key, {})), mode="solo", roms=[g["path"]], begin=p[:-4]), "after game " + q(key)); return
    if do == "train" or (do or "").startswith("show"):
        title(g["name"], "Starting..."); job = dict(roms=[g["path"]], state=p[:-4])
        if do == "train": go(dict(job, mode="train", secs=30), "after practice " + a)
        else: go(dict(job, mode="showdown", players=int(do[4]), secs=60), "after showdown " + a)
        return
    if do:
        title(g["name"], "Starting..."); job = dict(roms=[g["path"]], state=p[:-4])
        go(dict(job, mode="solo") if do == "visit" else dict(job, mode="practice", secs=int(do)), "after %s %s" % ("moment" if do == "visit" else "practice", a)); return
    title(g["name"], "A copy is used, so your real save stays exactly as it is"); game(dict(g, img=p), dt.datetime.fromtimestamp(os.path.getmtime(p)).strftime("%d %B %Y").lstrip("0"), "Jump in for a quick go, or let it start over again and again until that boss goes down.")
    card("play", "Jump in", "Just a visit. Nothing is saved", "", "", "moment %s visit" % a, "", "green"); card("step-forward", "Carry on from here", "For real: your saves count again. A copy of the old one is kept", "", "", "moment %s carry" % a, "", "blue")
    head("With friends"); card("users", "Showdown: 2 players", "One minute each from this exact spot", "", "", "moment %s show2" % a, "", "pink"); card("users", "Showdown: 3 players", "", "", "", "moment %s show3" % a, "", "pink")
    head("Boss rush"); switch("swords", "In my boss rush", "Play all your marked spots in one go", mine, "~moment %s rush" % a, "red")
    head("Practise this bit"); card("gauge", "Training speed", "Starts at 60% speed and gets faster every 3 tries", "", "", "moment %s train" % a, "", "orange")
    for s, n in ((20, "Every 20 seconds"), (45, "Every 45 seconds"), (90, "Every 90 seconds"), (180, "Every 3 minutes")): card("repeat", n, "It starts over from this spot", "", "", "moment %s %d" % (a, s), "", "teal")


def p_after(what, *a):
    """What you see when you come back from a mode."""
    r = result(); d = load(); g = by_key(a[-1]) if a else None
    if r.get("error") or not r: title("That didn't start"); banner("bad", r.get("error") or "The game closed before it began."); text("The details are in tools / play-log.txt on the card."); return
    if what == "mixtape":
        idx = {x["path"]: x for x in games()}; done = r.get("finished"); count(d, "mixtape") if done else None; save(d)
        title("End of the tape" if done else "Tape stopped", "Which one deserves a proper go?", plural(len(r["seen"]), "game"))
        for p, t in r["seen"]:
            if p in idx: gcard(idx[p], hm(t // 60) if t >= 60 else "%ds" % t)
        card("cassette-tape", "Another tape", "", "", "", "=mixtape " + a[0], "", "purple")
    elif what == "passpad":
        count(d, "passpad"); count(d, "_passes", r.get("turns", 0)); save(d); title("Good game!", g["name"] if g else ""); out("STATS", r["players"], "players", r["turns"], "passes", "P%d" % r["last"], "had it last")
        card("swords", "Rematch", "", "", "", "=passpad " + q(a[0]), "", "green"); card("search", "Another game", "", "", "", "pick pass", "", "gray")
    elif what == "score":
        key = a[0]; best = d["best"].get(key, ""); shot = r.get("shot", ""); k = q(key)
        if not shot: title("No score this time", g["name"] if g else ""); text("You left before the clock ran out."); card("timer", "Try again", "", "", "", "scoregame " + k, "", "green"); return
        count(d, "score")
        if not best or not os.path.exists(best): d["best"][key] = shot; save(d); title("First score!", "This is the one to beat now"); out("GAME", shot, g["name"], sysname(g["sys"]), "Kept on the card in tools / Score Attack."); card("timer", "Go again", "", "", "", "scoregame " + k, "", "green")
        else:
            save(d); title("Time!", "Which score is higher? Pick the winner"); out("DUEL", shot, "Just now", "=best %s %s" % (k, q(shot)), "New"); out("DUEL", best, "Your best", "=best %s %s" % (k, q(best)), dt.datetime.fromtimestamp(os.path.getmtime(best)).strftime("%d %b %Y").lstrip("0"))
    elif what == "practice":
        count(d, "practice"); count(d, "_tries", r.get("tries", 0)); save(d); title("Practice over", g["name"] if g else ""); out("HERO", "repeat", plural(r.get("tries", 0), "try", "tries"), "%d of them at full speed!" % r["full"] if r.get("full") else "Got it? Load your real save and show it", "")
        if g: card("play", "Play it for real", "", "", "", "!launch:" + g["path"], "", "green")
        card("repeat", "Practise more", "", "", "", "=moment %s %s" % (q(a[0]), q(a[1])), "", "teal")
    elif what == "setstart":
        key = a[0]
        if r.get("set"): change(key, "start=1"); title("Start point set", g["name"]); out("GAME", start_state(g) + ".png", "It begins here now", sysname(g["sys"]), "Turn on Always Start It Like This to skip the intro from the normal game list too.")
        else: title("No start point", g["name"]); text("This game's emulator didn't save a spot, so the intro can't be skipped.")
        card("arrow-right", "Back to the game's page", "", "", "", "=remix " + q(key), "", "green")
    elif what == "showdown":
        S = r.get("shots", []); count(d, "showdown") if len(S) > 1 else None; save(d); title("Who did better?", "Pick the winner" if len(S) == 2 else g["name"] if g else ""); k2 = "%s %s" % (q(a[0]), q(a[1]))
        for i, f in enumerate(S): out("DUEL" if len(S) == 2 else "PIC", f, "Player %d" % (i + 1), *(["=winner %d %s" % (i + 1, k2), ""] if len(S) == 2 else ["", "=winner %d %s" % (i + 1, k2), 0]))
        if len(S) < 2: text("The game was closed before everyone had a turn.")
        card("swords", "Rematch", "", "", "", "=moment %s show%d" % (k2, r.get("players", 2)), "", "green")
    elif what == "rush":
        idx = {x["path"]: x for x in games()}; best = d["modes"].get("_rush", {}); key = str(len(r["seen"])); t = r.get("total", 0); rec = r.get("finished") and (key not in best or t < best[key])
        if r.get("finished"): count(d, "rush")
        if rec: best[key] = t; d["modes"]["_rush"] = best
        save(d); title("New record!" if rec else "Boss rush done" if r.get("finished") else "Boss rush stopped", "%s in %d:%02d" % (plural(len(r["seen"]), "fight"), t // 60, t % 60))
        for p, s2 in r["seen"]:
            if p in idx: gcard(idx[p], "%d:%02d" % (s2 // 60, s2 % 60))
        card("swords", "Again", "", "", "", "=rush go", "", "red")
    elif what == "sabotage":
        count(d, "sabotage"); save(d); title("Swap!", "Now the other player picks the trouble"); out("HERO", "venetian-mask", "%d:%02d" % (r.get("secs", 0) // 60, r.get("secs", 0) % 60), "That's how long you lasted", "")
        card("refresh-cw", "Switch sides", "Hand the R36S over first", "", "", "=sabotage " + q(a[0]), "", "purple")
    elif what == "swap": count(d, "swap"); save(d); title("Quick swap", "You jumped %s" % plural(r.get("jumps", 0), "time")); text("Both games keep their place for next time."); card("refresh-cw", "Carry on", "", "", "", "=swap %s %s go" % (q(a[0]), q(a[1])), "", "green")
    elif what == "wifi":
        title("Wi-Fi co-op", "Played %s" % hm(r.get("secs", 0) // 60) if r.get("secs", 0) > 60 else ""); text("If the other player couldn't get in: both need the same Wi-Fi and exactly the same game file.") ; card("wifi", "Again", "", "", "", "=wifi", "", "blue")
    elif what == "game": p_game(a[0])
    elif what == "mystery":
        count(d, "mystery"); save(d); title("It was...", "%s  ·  %s" % (sysname(g["sys"]), g["year"] or "")); game(g, g["genre"][:40], desc(g)); card("play", "Play it properly", "", "", "", "!launch:" + g["path"], "", "green"); card("venetian-mask", "Another mystery", "", "", "", "=mystery go", "", "indigo")
        card("star", "Rate it or save it for later", "", "", "", "game " + q(g["key"]), "", "yellow")
    else:
        fn = {"remix": p_remix, "cheats": p_cheats, "today": p_today, "spin": p_spin, "moment": lambda p, key: p_moment(p, key)}[what]; fn(*a)
    for n in award(load()): out("TOAST", n)


def p_winner(n, p, key):
    title("Player %s wins!" % n, by_key(key)["name"]); out("HERO", "trophy", "Player %s" % n, "Winner of the showdown", ""); card("swords", "Rematch", "", "", "", "=moment %s %s show2" % (q(p), q(key)), "", "green"); card("camera", "Another spot", "", "", "", "=moments", "", "teal")


def p_rush(do=None):
    d = load(); idx = {g["key"]: g for g in games()}; R = [(idx[k], st) for k, st in d.get("rush", []) if k in idx and os.path.exists(st)]
    if do and R: title("Boss rush", "Starting..."); go(dict(mode="rush", spots=[[g["path"], st] for g, st in R]), "after rush"); return
    best = d["modes"].get("_rush", {}).get(str(len(R))); title("Boss rush", "Your hardest spots, one after another", "Best %d:%02d" % (best // 60, best % 60) if best else "")
    if R: card("play", "Start", "Beat it, quit the game, and the next one begins", plural(len(R), "fight"), "", "rush go", "", "red"); head("In your boss rush")
    for g, st in R: out("PIC", st + ".png", g["name"], sysname(g["sys"]), "moment %s %s" % (q(st + ".png"), q(g["key"])), 0)
    if not R: text("Save right before a boss, then open that save in Moments and turn on In My Boss Rush. Add as many as you dare.")
    card("camera", "Add from Moments", "", "", "", "moments", "", "teal")


def p_sabotage(key, t=None, sp=None):
    g = by_key(key); k = q(key)
    if not g or not playable(g): noplay(g); return
    if not t:
        title("Sabotage", "Player 2: pick something nasty. No peeking!")
        for x, (n, ic, co, ds) in pl.TWISTS.items(): out("PIC", twist_img(x), n, ds, "sabotage %s %s" % (k, x), 0)
    elif not sp:
        title("And the speed?", "Still no peeking")
        for x, n, ic in (("normal", "Normal", "play"), ("fast", "Turbo", "fast-forward"), ("crazy", "Crazy fast", "rocket"), ("slow", "Slow motion", "bed")): card(ic, n, "", "", "", "=sabotage %s %s %s" % (k, t, x), "", "orange")
    elif sp.startswith("go"): title("Sabotage", "Starting..."); go(dict(mode="solo", roms=[g["path"]], twist=t, speed="" if sp[2:] == "normal" else sp[2:], secs=180, isolate=True, say="Survive! 3 minutes"), "after sabotage " + k)
    else: title("Hand it over", "Give the R36S to player 1"); out("HERO", "venetian-mask", "Ready?", "Three minutes. See how far you get", ""); card("play", "I'm player 1. Go!", "", "", "", "sabotage %s %s go%s" % (k, t, sp), "", "green")


def p_swap(a=None, b=None, do=None):
    d = load(); idx = {g["key"]: g for g in games()}; recent = []
    for x in reversed(sessions()):
        if x["key"] in idx and x["key"] not in recent and x["key"] != a and playable(idx[x["key"]]): recent.append(x["key"])
        if len(recent) == 12: break
    if do: d["pair"] = [a, b]; save(d); title("Quick swap", "Starting..."); go(dict(mode="swap", roms=[idx[a]["path"], idx[b]["path"]]), "after swap %s %s" % (q(a), q(b))); return
    if a and b:
        title("Quick swap", "Click both sticks together to jump between them")
        for k in (a, b): out("DUEL", idx[k]["img"], idx[k]["name"], "", sysname(idx[k]["sys"]))
        card("play", "Start", "Both games keep their place", "", "", "swap %s %s go" % (q(a), q(b)), "", "green"); return
    title("Quick swap", "Now pick the second game" if a else "Two games at once. Pick the first one"); P = d.get("pair") or []
    if not a and len(P) == 2 and all(k in idx for k in P): card("refresh-cw", "%s + %s" % (idx[P[0]]["name"], idx[P[1]]["name"]), "Your last pair", "", "", "swap %s %s" % (q(P[0]), q(P[1])), "", "green")
    if recent: head("Played lately")
    for k in recent: gcard(idx[k], action="swap %s" % ("%s %s" % (q(a), q(k)) if a else q(k)))
    more = pool(lambda g: g["key"] != a, 6); head("Or one of these")
    for g in more: gcard(g, action="swap %s" % ("%s %s" % (q(a), q(g["key"])) if a else q(g["key"])))


def p_wifi(do=None, *x):
    nick = (fread(os.path.join(TOOLS, "your-name.txt")).strip() or "Player")[:20]; on = fread("/sys/class/net/wlan0/operstate").strip() == "up" or os.environ.get("R36S_NOSUDO")
    if do == "host":
        g = by_key(x[0])
        if not g or not playable(g): noplay(g); return
        title("Wi-Fi co-op", "Starting..."); go(dict(mode="wifi", role="host", roms=[g["path"]], nick=nick), "after wifi"); return
    if do == "join":
        g = by_key(x[1]); title("Wi-Fi co-op", "Joining..."); go(dict(mode="wifi", role="join", ip=x[0], roms=[g["path"]], nick=nick), "after wifi"); return
    title("Wi-Fi co-op", "Two handhelds, one game")
    if not on: banner("bad", "This R36S isn't on Wi-Fi. Plug in the Wi-Fi adapter and connect it first."); card("wifi", "Wi-Fi settings", "", "", "", "!run:" + os.path.join(OPT, "Wifi.sh"), "", "blue"); return
    if do == "find":
        H = pl.find_hosts(); head("Games waiting for you")
        for h in H:
            g = next((g for g in games() if os.path.basename(g["path"]) == h.get("rom") and g["sys"] == h.get("sys")), None)
            if g: card("users", g["name"], "%s is waiting" % str(h.get("nick"))[:20], sysname(g["sys"]), "", "wifi join %s %s" % (q(h["ip"]), q(g["key"])), "", "green")
            else: card("circle-x", str(h.get("rom"))[:60], "You don't have this exact file", "", "", "", "", "gray")
        if not H: text("Nobody found. The other player has to start first, on the same Wi-Fi.")
        card("refresh-cw", "Look again", "", "", "", "=wifi find", "", "gray"); return
    card("radio", "Start a game", "You pick the game and wait", "", "", "pick wifi", "", "green"); card("search", "Join a game", "Looks for the other handheld", "", "", "wifi find", "", "blue")
    text("Both handhelds need this menu, the same Wi-Fi and exactly the same game. Simple 8 and 16-bit games work best.")


def p_best(key, shot):
    d = load(); new = shot == (shots_of(by_key(key)) or [""])[0]; d["best"][key] = shot; save(d)
    title("New best!" if new else "Still the champion", by_key(key)["name"]); out("GAME", shot, by_key(key)["name"], "The one to beat", "Kept on the card in tools / Score Attack."); card("timer", "Go again", "", "", "", "scoregame " + q(key), "", "green"); card("trophy", "All your scores", "", "", "", "score", "", "yellow")


# ------------------------------------------------------------------ switches
def root(cmd, **kw):
    pre = [] if os.geteuid() == 0 or os.environ.get("R36S_NOSUDO") else ["sudo", "-n"]
    return subprocess.run(pre + cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, **kw)


def conf(name): return os.path.join(CFG, name)
def fread(p, dflt=""):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return dflt
def es_get(name):
    m = re.search(r'name="%s" value="([^"]*)"' % name, fread(os.path.join(ARK, ".emulationstation/es_settings.cfg"))); return m.group(1) if m else ""
def night():
    m = re.findall(r"^NIGHT_DIM=(\d+)", fread(conf("r36s-thememode.conf")), re.M); return 0 < int(m[-1] if m else 70) < 100
def mode():
    m = re.findall(r"^MODE=(\w+)", fread(conf("r36s-thememode.conf")), re.M); return m[-1] if m else "auto"
def quiet_boot(): return any("systemd.show_status=false" in fread(p) for p in ("/boot/boot.ini", "/boot/boot/boot.ini", "/flash/boot.ini"))


CTL = {  # key: (icon, colour, name, what it does, script, is it on?)
    "crt": ("tv", "purple", "CRT Look", "Soft scanlines for the old TV consoles", "CRT Look - On or Off.sh", lambda: os.path.exists(R36 + "/crt-state.json")),
    "pixel": ("grid-3x3", "indigo", "Pixel Perfect", "Sharp, even pixels on Game Boy, GBA and Game Gear", "Pixel Perfect Handhelds - On or Off.sh", lambda: os.path.exists(R36 + "/pixelperfect.txt")),
    "sound": ("volume-2", "orange", "Steady Sound", "Fixes wobbly pitch and crackle in games", "Game Sound - Steady Pitch On or Off.sh", lambda: os.path.exists(R36 + "/sound-state.json")),
    "resume": ("play", "green", "Auto Resume", "Quitting a game remembers your exact spot", "Auto Resume - On or Off.sh", lambda: re.search(r'^savestate_auto_load *= *"true"', fread(ARK + "/.config/retroarch/retroarch.cfg"), re.M)),
    "wifi": ("wifi", "blue", "Wi-Fi Off in Games", "Saves battery, back on when you quit", "Wi-Fi Off During Games - On or Off.sh", lambda: os.path.exists(conf("r36s-wifi-games"))),
    "dim": ("moon", "indigo", "Night Dimming", "A softer screen after sunset", "Night Dimming - On or Off.sh", night),
    "shuffle": ("shuffle", "pink", "Theme Shuffle", "A different theme every day", "Theme Shuffle - Daily On or Off.sh", lambda: os.path.exists(conf("r36s-theme-shuffle"))),
    "bootscreens": ("image", "pink", "Themed Loading Screens", "Start-up and loading pictures follow your theme", "Boot and Loading Screens - Theme or Original.sh", lambda: os.path.exists(conf("r36s-bootscreens"))),
    "quietboot": ("power", "gray", "Quiet Boot", "No text or beep when it starts up", "Quiet Boot - On or Off.sh", quiet_boot),
}
GROUPS = [("Picture and sound", ["crt", "pixel", "sound"]), ("While you play", ["resume", "wifi"]), ("Look", ["dim", "shuffle", "bootscreens", "quietboot"])]


def find_tool(name):
    for d in [TOOLS] + sorted(glob.glob(TOOLS + "/*/")):
        if os.path.exists(os.path.join(d, name)): return os.path.join(d, name)
    return ""


def run_tool(path):
    env = dict(os.environ, R36S_PAGE="1")
    r = subprocess.run(["bash", path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, universal_newlines=True, errors="replace")
    return re.sub(r"\033\[[0-9;?]*[A-Za-z]|\033c", "", r.stdout)


def lines_of(t):
    return [l.rstrip() for l in t.splitlines() if l.strip() and not re.match(r"^\s*[=\-_*]{6,}\s*$", l)]


def flip(key):
    """Runs the on/off tool and returns its own words about what happened."""
    p = find_tool(CTL[key][4])
    if not p: return "That tool isn't on the card. Run Install Everything once."
    L = [l.strip() for l in lines_of(run_tool(p))]
    return next((l for l in L if not l.isupper()), "Done")


def quiet_hours():
    m = re.search(r"(\d+) (\d+) (\d+)", fread(conf("r36s-quiethours"))); return tuple(map(int, m.groups())) if m else None


def p_control(key=None, do=None):
    if key == "flip" and do in CTL: was = bool(CTL[do][5]()); msg = flip(do); out("TOAST", msg if bool(CTL[do][5]()) != was else "No change: " + msg)
    if key == "saver": saver_toggle()
    title("Quick settings", "Turn things on and off without hunting through menus")
    for name, ks in GROUPS:
        head(name)
        for k in ks: ic, co, n, s, f, on = CTL[k]; switch(ic, n, s, on(), "~control flip " + k, co)
        if name == "Look": switch("camera", "My Screenshots as Screensaver", "Your own best moments drift by when it's idle", saver_on(), "~control saver", "teal")
    head("Timers")
    slp = fread("/tmp/r36s-sleep").split(); lim = fread(conf("r36s-playlimit")).strip(); qh = quiet_hours()
    card("bed", "Sleep timer", "Saves your game and switches off", slp[0] + " min" if slp and slp[0] != "0" else "off", "", "choose sleep", "", "indigo")
    card("hourglass", "Daily play limit", "A heads-up 10 minutes before", "%dh" % (int(lim) // 60) if lim.isdigit() else "off", "", "choose limit", "", "orange")
    card("moon", "Quiet hours", "Keeps the volume low at night", "%d%%" % qh[2] if qh else "off", "", "choose quiet", "", "purple")
    head("Menu")
    card("sparkle", "Motion", "How the menu moves", fread(TOOLS + "/.controlfix/motion.txt", "glide").strip() or "glide", "", "choose motion", "", "pink")
    card("list-ordered", "Home screen order", "Which console comes first", fread(conf("r36s-order")).strip() or "original", "", "choose order", "", "teal")


def saver_on(): return es_get("ScreenSaverBehavior") == "slideshow" and es_get("SlideshowScreenSaverImageDir").endswith("/screenshots") or os.path.exists("/tmp/r36s-saver-on")


def saver_toggle():
    d = os.path.join(CARD, "screenshots"); flag = "/tmp/r36s-saver-on"
    if saver_on():
        out("SET", "string", "ScreenSaverBehavior", "dim"); out("SET", "string", "SlideshowScreenSaverImageDir", ARK + "/.emulationstation/slideshow/image"); out("SET", "bool", "SlideshowScreenSaverCustomImageSource", "false"); settle(flag, False)
        out("TOAST", "Screensaver: dim"); return
    subprocess.run([sys.executable, os.path.join(R36, "extras.py"), "shots"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n = len(glob.glob(d + "/**/*.png", recursive=True))
    if not n: out("TOAST", "No screenshots yet. Take one in a game first (see In-Game Shortcuts)"); return
    for t, k, v in (("string", "ScreenSaverBehavior", "slideshow"), ("bool", "SlideshowScreenSaverCustomImageSource", "true"), ("string", "SlideshowScreenSaverImageDir", d), ("bool", "SlideshowScreenSaverRecurse", "true"), ("bool", "SlideshowScreenSaverStretch", "false")): out("SET", t, k, v)
    settle(flag, True); out("TOAST", "%s ready for the screensaver" % plural(n, "screenshot"))


def settle(flag, on):
    # the menu saves its settings a moment after this page is drawn, so remember what we just asked for
    global saver_on
    saver_on = lambda: on


CHOICES = {
    "sleep": ("Sleep timer", "Your game is saved first, then the R36S switches off", "bed", [("0", "Off"), ("15", "15 minutes"), ("30", "30 minutes"), ("60", "1 hour")]),
    "limit": ("Daily play limit", "You get a message 10 minutes before", "hourglass", [("0", "No limit"), ("60", "1 hour a day"), ("120", "2 hours a day"), ("180", "3 hours a day")]),
    "quiet": ("Quiet hours", "From 10 pm to 7 am the volume never goes above your limit", "moon", [("0", "Off"), ("50", "Up to 50%"), ("35", "Up to 35%"), ("20", "Up to 20%")]),
    "motion": ("Motion", "Changes right away", "sparkle", [("glide", "Glide"), ("calm", "Calm"), ("snappy", "Snappy")]),
    "order": ("Home screen order", "The menu restarts to show it", "list-ordered", [("played", "Most played first"), ("az", "A to Z"), ("original", "Original")]),
}
WHY = {"glide": "Pages slide and games zoom open", "calm": "Soft cross-fades", "snappy": "No animation, the fastest", "played": "Your favourites are always close", "az": "Easy to find anything", "original": "The way ArkOS had it"}


def p_choose(k, v=None):
    t, sub, ic, opts = CHOICES[k]
    cur = {"sleep": lambda: (fread("/tmp/r36s-sleep").split() or ["0"])[0], "limit": lambda: fread(conf("r36s-playlimit")).strip() or "0", "quiet": lambda: str((quiet_hours() or (0, 0, 0))[2]),
           "motion": lambda: fread(TOOLS + "/.controlfix/motion.txt").strip() or "glide", "order": lambda: fread(conf("r36s-order")).strip() or "original"}[k]
    if v is not None and v in [o[0] for o in opts] and v != cur():
        os.makedirs(CFG, exist_ok=True)
        def put(p, s):
            if s: open(p, "w").write(s)
            elif os.path.exists(p): os.remove(p)
        if k == "sleep":            # the tool steps 0 > 15 > 30 > 60 > 0: set it one step before, then press it
            put("/tmp/r36s-sleep", {"15": "", "30": "15 x\n", "60": "30 x\n", "0": "60 x\n"}[v]); run_tool(find_tool("Sleep Timer - Off 15 30 or 60 min.sh"))
        elif k == "limit": put(conf("r36s-playlimit"), "" if v == "0" else v + "\n")
        elif k == "quiet": put(conf("r36s-quiethours"), "" if v == "0" else "22 7 %s\n" % v)
        elif k == "motion":
            a, b = {"glide": ("auto", "slide"), "calm": ("fade", "fade"), "snappy": ("instant", "instant")}[v]
            out("SET", "string", "TransitionStyle", a); out("SET", "string", "GameTransitionStyle", b); os.makedirs(TOOLS + "/.controlfix", exist_ok=True); open(TOOLS + "/.controlfix/motion.txt", "w").write(v + "\n")
        elif k == "order":
            put(conf("r36s-order"), {"played": "", "az": "played\n", "original": "az\n"}[v]); run_tool(find_tool("Home Screen Order - Played or A-Z or Original.sh")); restarting("Home screen order", dict(opts)[v]); return
        out("TOAST", "%s: %s" % (t, dict(opts)[v]))
    c = cur(); title(t, sub)
    for a, b in opts: card(ic, b, WHY.get(a, ""), "selected" if a == c else "", "", "~choose %s %s" % (k, a), "", "green" if a == c else "gray")
    if k == "sleep" and c != "0": banner("info", "Switches off at %s." % (fread("/tmp/r36s-sleep").split() + ["", ""])[1])


def restarting(t, what):
    title(t, what); banner("good", "Done. The menu restarts in a moment to show it.")


# ------------------------------------------------------------------ look
THEMES = [("Lumen", "Clean light and glass", "sun"), ("Cozy", "Warm paper and soft corners", "coffee"), ("Whiskers", "Playful cats", "heart"), ("Folio", "Magazine pages", "book-open"), ("Noir", "Black, gold and film grain", "moon"), ("Aeolus", "Box art up front", "image")]


def sun_times():
    """(sunrise, sunset) of today as text"""
    try: sys.path.insert(0, R36); import sun; return tuple("%d:%02d %s" % ((m // 60 - 1) % 12 + 1, m % 60, "am" if m < 720 else "pm") for m in sun.today())
    except Exception: return ("sunrise", "sunset")


def p_keys():
    title("Shortcuts", "Hold the small Fn button and press")
    head("In a game")
    for b, t, s in (("R1", "2x faster", "For as long as you hold it"), ("R2", "4x faster", ""), ("L1", "2x back in time", "8 and 16-bit consoles"), ("L2", "4x back in time", ""), ("Y", "Which button does what", "For this game or console. The game waits"), ("Up", "Save your spot", ""), ("Down", "Go back to your saved spot", ""), ("Left or Right", "Choose a save slot", ""), ("X", "Game menu", ""), ("Start", "Quit", "Press it twice")):
        card("keyboard", t, s, "Fn + " + b, "", "", "", "indigo")
    head("DS, PSP and N64 games")
    for b, x, s in (("R1 or R2", "As fast as it can", "For as long as you hold it"), ("Up, Down", "Save, go back to it", ""), ("Start", "Quit", "Press it once")): card("keyboard", x, s, "Fn + " + b, "", "", "", "purple")
    card("keyboard", "Swap the DS screens", "", "L2", "", "", "", "purple"); card("keyboard", "One or two DS screens", "", "Fn + X", "", "", "", "purple")
    head("In this menu")
    card("keyboard", "Which button does what", "On a console or in its game list", "Fn + Y", "", "", "", "teal"); card("keyboard", "Today's pick", "Takes you straight to it", "Fn + A", "", "", "", "teal")


def p_look(kind=None, v=None):
    if kind == "theme": run_tool(find_tool("Theme - %s.sh" % v)); restarting(v, "Your new theme"); return
    if kind == "mode":
        run_tool(find_tool({"auto": "Theme Mode - Auto (sunrise to sunset).sh", "light": "Theme Mode - Always Light.sh", "dark": "Theme Mode - Always Dark.sh"}[v])); restarting("Light and dark", {"auto": "Automatic", "light": "Always light", "dark": "Always dark"}[v]); return
    title("Look", "Pick a theme. The menu restarts with it"); cur = es_get("ThemeSet"); m = mode()
    head("Theme")
    for i, (n, s, ic) in enumerate(THEMES): card(ic, n, s, "in use" if n == cur else "", "", "" if n == cur else "=look theme " + n, "", "green" if n == cur else COLORS[i])
    head("Light or dark")
    for k, n, s, ic in (("auto", "Automatic", "Light from %s, dark from %s" % sun_times(), "sun-moon"), ("light", "Always light", "", "sun"), ("dark", "Always dark", "", "moon")): card(ic, n, s, "in use" if m == k else "", "", "" if m == k else "=look mode " + k, "", "green" if m == k else "gray")
    head("More")
    card("eye", "Clear picture", "Sharper games on every console", "", "", "clear", "", "teal")
    card("music", "Menu music", "Songs in every style, or your own playlist", "", "", "music", "", "pink"); card("sliders-horizontal", "Quick settings", "Loading screens, dimming, motion and more", "", "", "control", "", "gray")


# ------------------------------------------------------------------ menu music
def p_music(do=None, v=None):
    sys.path.insert(0, HERE if os.path.exists(HERE + "/musicpick.py") else R36)
    import musicpick as mp
    if do == "set":
        r = root(["env", "ARK_HOME=" + ARK, "R36S_ROOTS=" + " ".join(ROOTS), sys.executable, mp.__file__, "set", v]); out("MUSIC"); out("TOAST", "Menu music: " + v.replace("song:", ""))
    if do == "titles": on = v == "on"; out("SET", "bool", "MusicTitles", "true" if on else "false")
    all_ = mp.songs(); cur = mp.current()
    if do == "one":
        title("One song", "Plays on repeat with no gap")
        for s in sorted(all_): on = cur == "song:" + s; card("music", s, mp.style_tag(s), "playing" if on else "", "", "=music set " + q("song:" + s), "!play:" + all_[s], "green" if on else COLORS[list(mp.STYLES).index(mp.style_tag(s)) % 9 if mp.style_tag(s) in mp.STYLES else 8])
        return
    title("Menu music", "A chooses it, X lets you listen first", cur.replace("song:", "")[:22])
    ic = {"Everything": "shuffle", "Match my theme": "palette", "Time of day": "sun-moon", "Chill mix": "coffee", "Upbeat mix": "zap", "Chiptune": "gamepad-2", "Synthwave": "sunset", "My playlist": "folder", "Funk": "disc-3", "Bossa Nova": "coffee", "Zen Garden": "fish", "Desert": "sun", "Celtic": "flag", "Western": "flame", "Surf Rock": "sun", "Drum and Bass": "rocket", "Reggae": "volume-2", "Baroque Arcade": "crown", "Spooky Waltz": "moon", "Vaporwave": "sunset", "Lo-fi": "disc-3", "Ambient": "star", "Jazz": "music", "Tropical": "sun", "Your own songs": "folder"}
    head("Mixes")
    for i, (n, s, f) in enumerate(mp.PRESETS):
        if n == "Chiptune": head("Styles")
        if n == "Your own songs": head("More")
        if n == "My playlist":
            pl_ = mp.playlist()
            if pl_: card("folder", "My playlist", "Your own songs, shuffled", "in use" if n == cur else plural(len(pl_), "song"), "", "~music set " + q(n), "!play:" + pl_[random.choice(sorted(pl_))], "green" if n == cur else "orange")
            else: card("folder", "My playlist", "Put mp3 or ogg songs in the My Playlist folder on your SD card", "empty", "", "", "", "gray")
            continue
        if not f: card("list-ordered", "Just one song", "Pick one to play on repeat", cur[5:][:20] if cur.startswith("song:") else "", "", "music one", "", "purple"); continue
        sel = [x for x in sorted(all_) if f(x)]
        if not sel: continue
        card(ic.get(n, "music"), n, s, "in use" if n == cur else plural(len(sel), "song"), "", "~music set " + q(n), "!play:" + all_[random.choice(sel)], "green" if n == cur else COLORS[i % 9])
    shown = mp.titles_shown() if do != "titles" else on
    switch("tag", "Show song names", "A small pop-up when a song starts", shown, "~music titles " + ("off" if shown else "on"), "teal")


# ------------------------------------------------------------------ hub and options
def p_hub():
    d = load(); award(d); lv, have, need, xp, rank = level(d); cur, best = streaks(); tg, tt = today_mix()
    title("My R36S", rank + ("  ·  %d-day streak" % cur if cur > 1 else "") + ("  ·  %d XP to level %d" % (need - have, lv + 1)), "Level %d" % lv)
    head("Play something different")
    tile("wand-sparkles", "purple", "Your way", "Change the look, speed, controls and rules of any game", "pick remix"); tile("key-round", "yellow", "Cheats", "Infinite lives, all levels... thousands of games, built in", "pick cheats")
    tile("cassette-tape", "pink", "Mixtape", "A new game every few minutes, one after another", "mixtape"); tile("calendar-heart", "red", "Today's remix", ("%s, %s" % (tg["name"], tt)) if tg else "A new one every day", "today")
    tile("dices", "orange", "Spin", "A random game with a random twist", "spin"); tile("venetian-mask", "indigo", "Mystery game", "It starts without telling you what it is", "mystery")
    tile("timer", "red", "Score attack", "Beat your best against the clock", "score"); tile("swords", "red", "Boss rush", "Your hardest spots, one after another", "rush"); tile("repeat", "teal", "Practice", "Replay one tough spot, slow at first, until you beat it", "moments"); tile("refresh-cw", "blue", "Quick swap", "Two games at once. Jump between them", "swap")
    head("With other people")
    tile("users", "green", "Pass the pad", "2 to 4 players take turns on one R36S", "pick pass"); tile("trophy", "yellow", "Showdown", "Same spot, one minute each. Who does better?", "moments"); tile("bomb", "purple", "Sabotage", "The other player picks your trouble", "pick sabotage")
    tile("wifi", "blue", "Wi-Fi co-op", "Two handhelds, one game", "wifi"); tile("swords", "blue", "This or That", "Eight games enter, one gets played", "duel")
    head("Better picture")
    tile("eye", "teal", "Clear picture", "Sharper games on every console", "clear"); tile("smartphone", "orange", "Sideways arcade", "Turn it on its side and fill the screen", "pick side")
    head("Carry on"); tile("play", "green", "Continue", "Pick up where you left off", "continue"); tile("camera", "teal", "Moments", "Jump back into any save, by picture", "moments"); tile("dices", "purple", "Surprise me", "A good one you haven't played", "surprise")
    tile("notebook-pen", "purple", "Journal", "Playing, finished, stars and notes", "journal"); tile("puzzle", "green", "Series", "Which Mario, Zelda or Sonic is next?", "series")
    head("You")
    tile("crown", "yellow", "Level %d" % lv, "%d XP to level %d" % (need - have, lv + 1), "level"); tile("trophy", "orange", "Trophies", "%d earned of %d" % (len(earned(d)), len(trophy_list(d))), "trophies"); tile("stamp", "teal", "Passport", "A stamp for every console you play", "passport")
    tile("sliders-horizontal", "gray", "Quick settings", "Turn things on and off: picture, sound, rewind, timers", "control"); tile("wrench", "gray", "All tools", "Looks, stats, saves and health", "tools")


ARKOS = {  # ArkOS's own entries: (icon, colour, what it does)
    "wifi": ("wifi", "blue", "Connect to a wireless network"), "bluetooth": ("radio", "indigo", "Pair a headset or controller"), "change time": ("clock", "orange", "Set your time zone"), "change password": ("key-round", "yellow", "The password for remote access"),
    "enable remote services": ("network", "teal", "Reach the card from your PC over Wi-Fi"), "disable remote services": ("network", "gray", "Stop remote access"), "network info": ("info", "blue", "Your address on the network"), "update": ("download", "green", "Check for a new ArkOS"),
    "backup arkos settings": ("save", "green", "Keep a copy of your ArkOS settings"), "restore arkos settings": ("archive-restore", "orange", "Bring back a settings backup"), "advanced": ("settings", "gray", "More ArkOS settings"), "file manager": ("folder", "yellow", "Copy, move and delete files"),
    "usb drive mount": ("usb", "teal", "Use a USB drive"), "usb drive unmount": ("usb", "gray", "Eject the USB drive safely"), "tools": ("wrench", "purple", "Your tools"), "ptmanager": ("disc-3", "purple", "PortMaster: get more ports"), "portmaster": ("package", "purple", "Get more ports"), "reboot": ("refresh-cw", "orange", "Restart"),
    "power off": ("power", "red", "Switch off"), "retroarch": ("joystick", "indigo", "Emulator settings"), "screen": ("monitor", "blue", "Screen settings")}


def ark_icon(n):
    l = n.lower()
    if l in ARKOS: return ARKOS[l]
    for rx, v in ((r"wi-?fi|network", ("wifi", "blue")), (r"351files|file manager", ("folder", "yellow")), (r"port ?master", ("package", "purple")), (r"launchimage", ("image", "pink")), (r"m3u", ("disc-3", "indigo")), (r"device", ("gamepad-2", "teal")), (r"backup", ("save", "green")), (r"restore|default", ("archive-restore", "orange")), (r"theme|screen|led|light|bright|panel|video", ("monitor", "indigo")), (r"sound|audio|speaker|headphone|volume", ("volume-2", "orange")),
                  (r"remove|delete|clean|clear", ("trash-2", "red")), (r"retroarch|core|emul|governor|overclock|cpu|perf", ("cpu", "purple")), (r"sd|card|usb|mount|drive|roms|storage", ("hard-drive", "teal")), (r"game|play|quick|collection", ("gamepad-2", "pink")), (r"sleep|suspend|power|batt", ("battery-medium", "green")), (r"control|button|joystick|key", ("keyboard", "indigo"))):
        if re.search(rx, l): return v + (n,)
    return ("settings", "gray", n)


def entries(d):
    try: L = sorted(os.listdir(d), key=str.lower)
    except OSError: return [], []
    L = [x for x in L if not x.startswith(".")]
    return [x for x in L if os.path.isdir(os.path.join(d, x))], [x for x in L if x.lower().endswith(".sh") and not os.path.isdir(os.path.join(d, x))]


def nm(f): return re.sub(r"\s+", " ", os.path.splitext(f)[0].replace("_", " ")).strip()


def p_options(sub=None):
    base = sub or OPT; dirs, files = entries(base)
    if sub: title(nm(os.path.basename(sub) + ".x"), "ArkOS settings")
    else:
        now = dt.datetime.now(); title("Options", now.strftime("%A %d %B").replace(" 0", " "))
        head("Your R36S")
        d = load(); tile("sparkles", "purple", "My R36S", "Twists, cheats, mixtapes, score attack, trophies", "hub"); tile("palette", "pink", "Look", "Themes, light and dark", "look"); tile("music", "orange", "Menu music", "Mixes, styles or one song", "music")
        tile("sliders-horizontal", "blue", "Quick settings", "Turn things on and off: picture, sound, rewind, timers", "control"); tile("wrench", "teal", "All tools", "Looks, stats, saves and health", "tools")
        head("ArkOS")
    for x in dirs:
        if not sub and x == "Tools": continue
        ic, co, ds = ark_icon(x); tile(ic if x.lower() in ARKOS else "folder", co, x, ds if ds != x else "Open this folder", "options " + q(os.path.join(base, x)))
    for f in files: n = nm(f); ic, co, ds = ark_icon(n); tile(ic, co, n, ds, "!run:" + os.path.join(base, f))
    if not dirs and not files: text("Nothing here.")


# tool file name: (icon, colour, short name, how it opens)   auto = run it and show what it says; ask = explain first, then run
TOOLMAP = {
    "Continue Last Game.sh": ("play", "green", "Continue", "continue"), "Surprise Me.sh": ("dices", "purple", "Surprise me", "surprise"), "Menu Music.sh": ("music", "pink", "Menu music", "music"), "Play Stats.sh": ("chart-column", "blue", "Play stats", "auto"),
    "Year in Review.sh": ("gift", "pink", "Year in review", "auto"), "In-Game Shortcuts.sh": ("keyboard", "indigo", "Shortcuts", "keys"), "Library Catalog for PC.sh": ("library", "teal", "PC catalog", "auto"), "Export Library List.sh": ("list-checks", "teal", "Library list", "auto"),
    "Collect Screenshots.sh": ("camera", "orange", "Screenshots", "auto"), "RetroAchievements - Sign In.sh": ("award", "yellow", "Achievements", "auto"), "Sleep Timer - Off 15 30 or 60 min.sh": ("bed", "indigo", "Sleep timer", "choose sleep"),
    "Play Time Limit - Off 1h 2h 3h.sh": ("hourglass", "orange", "Play limit", "choose limit"), "Motion Style - Glide or Calm or Snappy.sh": ("sparkle", "pink", "Motion", "choose motion"), "Home Screen Order - Played or A-Z or Original.sh": ("list-ordered", "teal", "Home order", "choose order"),
    "Backup Saves Now.sh": ("save", "green", "Back up saves", "auto"), "Restore Saves.sh": ("archive-restore", "orange", "Restore saves", "ask"), "Undo Last Save.sh": ("undo-2", "blue", "Undo last save", "ask"), "Battery and Storage.sh": ("hard-drive", "teal", "Battery and storage", "auto"),
    "Tidy Duplicates.sh": ("copy", "purple", "Tidy duplicates", "ask"), "Undo Tidy Duplicates.sh": ("undo-2", "gray", "Undo tidy", "ask"), "BIOS Check.sh": ("shield-check", "green", "BIOS check", "auto"), "Game File Check.sh": ("file-search", "blue", "File check", "auto"),
    "Favourites - Backup.sh": ("heart", "pink", "Save favourites", "auto"), "Favourites - Restore.sh": ("heart", "gray", "Restore favourites", "ask"), "Missing Box Art Report.sh": ("image", "orange", "Missing art", "auto"),
    "Shelves on Home Screen - On or Off.sh": ("layers", "indigo", "Home shelves", "ask"), "Button Tester.sh": ("gamepad-2", "red", "Button tester", "classic"), "R36S Menu Upgrade - Install.sh": ("download", "green", "Menu upgrade", "classic"), "R36S Menu Upgrade - Undo.sh": ("undo-2", "gray", "Undo upgrade", "classic"),
    "R36S Makeover - Install.sh": ("sparkles", "purple", "Makeover", "classic"), "R36S Makeover - Undo.sh": ("undo-2", "gray", "Undo makeover", "classic"), "R36S Control Fix - Install.sh": ("gamepad-2", "indigo", "Control fix", "classic"), "R36S Control Fix - Undo.sh": ("undo-2", "gray", "Undo control fix", "classic"),
}
for _k, _v in CTL.items(): TOOLMAP[_v[4]] = (_v[0], _v[1], _v[2], "one " + _k)
for _n, _s, _i in THEMES: TOOLMAP["Theme - %s.sh" % _n] = (_i, "pink", _n, "=look theme " + _n)
for _f, _k in (("Theme Mode - Auto (sunrise to sunset).sh", "auto"), ("Theme Mode - Always Light.sh", "light"), ("Theme Mode - Always Dark.sh", "dark")): TOOLMAP[_f] = ("sun-moon", "indigo", _k.title(), "=look mode " + _k)


def tool_action(f):
    t = TOOLMAP.get(f); p = find_tool(f)
    if not p: return ""
    if not t or t[3] == "classic": return "!run:" + p
    if t[3] in ("auto", "ask"): return "%s %s" % ("tool" if t[3] == "auto" else "ask", q(p))
    return t[3].lstrip("=")


def about(p):
    for l in fread(p).splitlines()[1:6]:
        if l.startswith("#") and len(l) > 4: return l.lstrip("# ").strip()
    return ""


def p_tools():
    title("All tools", "Everything on this R36S")
    seen = set()
    for d in ["Play and Stats", "Saves and Health", "Looks and Modes", ""]:
        fs = entries(os.path.join(TOOLS, d))[1]
        fs = [f for f in fs if f not in seen and not re.match(r"Theme( Mode)? - ", f)]
        if not fs: continue
        head(d or "Setup")
        if d.startswith("Looks"): tile("palette", "pink", "Themes", "Six themes, light and dark", "look")
        for f in fs:
            seen.add(f); t = TOOLMAP.get(f) or ark_icon(nm(f))[:2] + (nm(f), "classic"); a = tool_action(f)
            if a: tile(t[0], t[1], t[2], about(find_tool(f)) if f in TOOLMAP else ark_icon(nm(f))[2], a)


def p_one(k):
    p_onedo(k, False)


def p_onedo(k, do=True):
    ic, co, n, s, f, on = CTL[k]; msg = flip(k) if do else ""
    title(n, s); switch(ic, n, "On" if on() else "Off", on(), "~onedo " + k, co)
    if msg: text(msg)
    text(about(find_tool(f)).replace("Run again to undo.", "").replace("Run again to turn it off.", "")); card("sliders-horizontal", "All switches", "", "", "", "control", "", "gray")


def p_ask(path):
    t = TOOLMAP.get(os.path.basename(path), ("wrench", "gray", nm(os.path.basename(path)), "")); title(t[2]); banner("info", about(path) or "Ready when you are.")
    card(t[0], "Do it", "", "", "", "=tool " + q(path), "", "green"); card("x", "Not now", "", "", "", "!back", "", "gray")


def p_tool(path):
    f = os.path.basename(path); t = TOOLMAP.get(f, ("wrench", "gray", nm(f), "auto")); src = fread(path)
    if not src: title(t[2]); banner("bad", "That tool isn't on the card any more."); return
    L = [l for l in lines_of(run_tool(path)) if not l.rstrip().endswith("...") or "with_menu_stopped" in src]
    sub = re.split(r"(?<=\w)(?:[:.(]| - )(?=\s|$)|\s\(", about(path))[0].strip(" .:("); title(t[2], sub if len(sub) < 70 else "")
    if L and L[0].strip().isupper() and len(L[0].strip()) > 3: L = L[1:]
    restart = "with_menu_stopped" in src; n = 0
    for l in L:
        s = re.sub(r"(\s*[|·]\s*)+", "  ·  ", l.strip()).strip(" ·"); n += 1
        lead = re.match(r"^([A-Z][\w '\-]{2,15}):\s+(\S.{0,60})$", s)
        if "  ·  " in s and not lead: text(s); continue
        if lead and len(L) > 3: row(lead.group(1), lead.group(2)); continue
        kv = re.match(r"^(.+?)\s{2,}(\S.*)$", s)
        if s.isupper() and len(s) > 3 and not kv: head(s.capitalize()); continue
        b = re.match(r"^(\S+)\s+\[([#=]*)[.\- ]*\]\s*(.*)$", s)
        if b: v = re.search(r"(\d+)%", b.group(3)); card("battery-medium" if "att" in b.group(1) else "gauge", b.group(1), "", b.group(3)[:24], v.group(1) if v else "", color="green"); continue
        if kv and len(kv.group(1)) < 46: row(re.sub(r"\s{2,}", "  ·  ", kv.group(1)), re.sub(r"\s{2,}", "  ·  ", kv.group(2)))
        elif len(L) <= 3 and not restart and n == 1: banner("info", s)
        elif OUT and OUT[-1].startswith("TEXT|") and re.match(r"[a-z(]", s): OUT[-1] += " " + cl(s)      # a sentence that was wrapped for the text screen
        else: text(s)
    if restart: banner("good", "The menu restarts in a moment.")
    elif not L: banner("good", "Done.")


# ------------------------------------------------------------------ for the background helpers
def shelves_extra():
    """Extra shelves for the home screen, made from your journal."""
    d = load(); idx = {g["key"]: g["path"] for g in games()}
    L = {"My Five Stars": [idx[k] for k, v in d["rating"].items() if v == 5 and k in idx], "Playing Now": [idx[k] for k, v in d["status"].items() if v == "playing" and k in idx],
         "Finished": [idx[k] for k, v in d["status"].items() if v == "finished" and k in idx]}
    return {k: v for k, v in L.items() if v}


def quiet_volume(now=None, get=None, put=None):
    """Quiet hours: called every 5 minutes. Turns the volume down to the limit, never up."""
    qh = quiet_hours()
    if not qh: return None
    h = (now or dt.datetime.now()).hour; a, b, cap = qh
    if not (h >= a or h < b): return None
    names = ["Playback", "Master", "PCM"]
    get = get or (lambda n: subprocess.run(["amixer", "get", n], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout)
    put = put or (lambda n, v: subprocess.run(["amixer", "-q", "set", n, "%d%%" % v], stderr=subprocess.DEVNULL))
    for n in names:
        try: m = re.search(r"\[(\d+)%\]", get(n))
        except OSError: return None
        if m:
            if int(m.group(1)) > cap: put(n, cap); return cap
            return None
    return None


HOLD = {"duel", "swap", "surprise", "spin", "tool", "look", "after"}      # going back shows these again as they were
PAGES = {k[2:]: v for k, v in list(globals().items()) if k.startswith("p_") and callable(v)}


def main(a):
    if a and a[0] == "map":
        for f, t in sorted(TOOLMAP.items()):
            if t[3] != "classic": print("%s|%s" % (f, t[3].lstrip("=")))
        return
    if a and a[0] == "award": [print(n) for n in award()]; return
    if a and a[0] == "quiet": quiet_volume(); return
    if a and a[0] == "shelves":
        for k, v in shelves_extra().items(): print("%s\t%s" % (k, "\t".join(v)))
        return
    try:
        PAGES[a[0] if a else "hub"](*a[1:])
        if a and a[0] in HOLD: out("HOLD")
    except Exception as e:
        import traceback; traceback.print_exc()
        del OUT[:]; title("That didn't work"); banner("bad", "%s: %s" % (type(e).__name__, e)); text("Press B to go back. The details are in tools / page-error.txt.")
        try: open(os.path.join(TOOLS, "page-error.txt"), "w").write(" ".join(a) + "\n" + traceback.format_exc())
        except OSError: pass
    sys.stdout.buffer.write(("\n".join(OUT) + "\n").encode("utf-8", "replace"))


if __name__ == "__main__":
    main(sys.argv[1:])
