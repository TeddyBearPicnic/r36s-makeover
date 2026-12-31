#!/usr/bin/env python3
"""Play Stats: most played, recently played and total play time from the game lists."""
import os, re, sys, html, datetime as dt

roots = [r for r in sys.argv[1:] if os.path.isdir(r)]
games = []
per_sys = {}
for root in roots:
    for sysn in sorted(os.listdir(root)):
        gl = os.path.join(root, sysn, "gamelist.xml")
        if not os.path.isfile(gl):
            continue
        raw = open(gl, "rb").read().decode("utf-8", "replace")
        n = 0
        for g in re.findall(r"<game\b.*?</game>", raw, re.S):
            n += 1
            def tag(t):
                m = re.search(r"<%s>(.*?)</%s>" % (t, t), g, re.S)
                return html.unescape(m.group(1).strip()) if m else ""
            pc = int(tag("playcount") or 0) if tag("playcount").isdigit() else 0
            gt = int(tag("gametime") or 0) if tag("gametime").isdigit() else 0
            lp = tag("lastplayed")
            name = tag("name") or os.path.splitext(os.path.basename(tag("path")))[0]
            if pc or gt or lp:
                games.append(dict(sys=sysn, name=name, pc=pc, gt=gt, lp=lp))
        per_sys[sysn] = n


def hm(s):
    h, m = divmod(s // 60, 60)
    return f"{h}h {m:02d}m" if h else f"{m}m"


def when(lp):
    try:
        t = dt.datetime.strptime(lp[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return "?"
    if t.year < 2000:
        return "a while ago"
    d = (dt.datetime.now() - t).days
    return "today" if d <= 0 else ("yesterday" if d == 1 else f"{d} days ago")


total_games = sum(per_sys.values())
total_time = sum(g["gt"] for g in games)
out = []
out.append("  PLAY STATS")
out.append("  " + "=" * 44)
out.append(f"  {total_games} games on {len([s for s in per_sys if per_sys[s]])} systems   |   {len(games)} played   |   {hm(total_time)} total")
out.append("")
out.append("  MOST PLAYED")
for g in sorted(games, key=lambda g: (g["gt"], g["pc"]), reverse=True)[:6]:
    extra = hm(g["gt"]) if g["gt"] else f'{g["pc"]}x'
    out.append(f"   {g['name'][:30]:30} {g['sys'][:9]:9} {extra:>7}")
out.append("")
out.append("  RECENTLY PLAYED")
for g in sorted([g for g in games if g["lp"]], key=lambda g: g["lp"], reverse=True)[:5]:
    out.append(f"   {g['name'][:30]:30} {g['sys'][:9]:9} {when(g['lp']):>11}")
out.append("")
out.append("  BIGGEST LIBRARIES")
top = sorted(per_sys.items(), key=lambda kv: kv[1], reverse=True)[:5]
out.append("   " + "   ".join(f"{k} {v}" for k, v in top))
# this week, streak (from the daily play-time snapshots) and achievements
import os as _os
log = _os.environ.get("ARK_HOME", "/home/ark") + "/.config/r36s-playlog.csv"
days = []
if _os.path.exists(log):
    for line in open(log):
        try:
            d, tot = line.strip().split(","); days.append((dt.date.fromisoformat(d), int(tot)))
        except ValueError:
            pass
if len(days) >= 2:
    days.sort(); played = {days[i][0] for i in range(1, len(days)) if days[i][1] > days[i - 1][1]}
    wk = [x for x in days if x[0] >= dt.date.today() - dt.timedelta(days=7)]
    week = days[-1][1] - (wk[0][1] if wk else days[-1][1])
    streak = 0; d = dt.date.today()
    if d not in played: d -= dt.timedelta(days=1)
    while d in played: streak += 1; d -= dt.timedelta(days=1)
    out.insert(3, f"  This week: {hm(max(0, week))} played   |   streak: {streak} day{'s' if streak != 1 else ''}")
# exact sessions recorded by the menu hooks
ses = []
slog = _os.environ.get("ARK_HOME", "/home/ark") + "/.config/r36s-sessions.csv"
if _os.path.exists(slog):
    for line in open(slog):
        try:
            st, mins, sy, rom = line.strip().split(",", 3); ses.append((int(st), int(mins), sy, rom))
        except ValueError:
            pass
if ses:
    today0 = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    tday = [s for s in ses if s[0] >= today0]
    longest = max(ses, key=lambda s: s[1])
    out.insert(4, f"  Today: {sum(s[1] for s in tday)}m in {len(tday)} session{'s' if len(tday) != 1 else ''}   |   longest ever: {longest[1]}m ({_os.path.splitext(longest[3])[0][:24]})")
if ses:   # this week's favourites
    wk0 = (dt.datetime.now() - dt.timedelta(days=7)).timestamp(); agg = {}
    for st, mins, sy, rom in ses:
        if st >= wk0: agg[rom] = agg.get(rom, 0) + mins
    top = sorted(agg.items(), key=lambda kv: -kv[1])[:3]
    if top:
        out.insert(5, "  Top this week: " + "  ·  ".join(f"{_os.path.splitext(r)[0][:20]} {hm(m * 60) if m >= 60 else str(m) + 'm'}" for r, m in top))
night = any(dt.datetime.fromtimestamp(s[0]).hour in (0, 1, 2, 3, 4) for s in ses)
early = any(dt.datetime.fromtimestamp(s[0]).hour in (5, 6) for s in ses)
marathon = any(s[1] >= 120 for s in ses)
systems_played = len({g["sys"] for g in games if g["pc"] or g["gt"]})
badges = []
for ok, name in [(len(games) >= 1, "First Steps (played a game)"), (systems_played >= 5, "Explorer (5 systems)"),
                 (systems_played >= 10, "Globetrotter (10 systems)"), (len(games) >= 50, "Collector (50 games played)"),
                 (total_time >= 36000, "Dedicated (10 hours)"), (total_time >= 360000, "Legend (100 hours)"),
                 (any(g["gt"] >= 3 * 3600 for g in games), "Deep Dive (3h in one game)"),
                 (night, "Night Owl (played after midnight)"), (early, "Early Bird (played before 7am)"),
                 (marathon, "Marathon (2h in one sitting)")]:
    badges.append(("[x] " if ok else "[ ] ") + name)
out.append("")
out.append("  ACHIEVEMENTS")
for i in range(0, len(badges), 2):
    out.append("   " + "   ".join(f"{b:34}" for b in badges[i:i + 2]))
print("\n".join(out))
