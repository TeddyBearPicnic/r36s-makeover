#!/usr/bin/env python3
"""R36S extras - one file, many small tools (called by the .sh tools and the background helpers).

  extras.py wrapped [YEAR]        Year in Review: on-screen summary + an HTML report on the card
  extras.py catalog               Library catalog (HTML with box art) to open on a PC or phone
  extras.py bios                  which BIOS files are missing / unexpected for the consoles you have
  extras.py romcheck              quick health check of the game files (empty, broken zips, odd files)
  extras.py favs-backup|favs-restore
  extras.py ff on|off             fast forward on a spare button (like Rewind)
  extras.py hotkeys               every RetroArch shortcut, read from your settings
  extras.py welcome ROM           "welcome back" line for a game that is starting
  extras.py tick                  every 5 min while a game runs: milestones + daily play limit
  extras.py order MODE            home screen order: played | az | original  (writes ~/.emulationstation/es_systems.cfg)
  extras.py streak                days in a row you have played (for Play Stats)
"""
import os, re, sys, html, json, glob, zipfile, hashlib, datetime as dt, collections

ARK = os.environ.get("ARK_HOME", "/home/ark")
CFG = os.path.join(ARK, ".config")
SESS = os.path.join(CFG, "r36s-sessions.csv")
HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.dirname(HERE)
ROOTS = [r for r in os.environ.get("R36S_ROOTS", "/roms /roms2").split() if os.path.isdir(r)]
SKIP = {"tools", "themes", "backups", "bios", "videos", "launchimages", "screenshots", "BGM", "ports"}


def hm(m):
    m = int(m); h, mm = divmod(m, 60)
    return f"{h}h {mm:02d}m" if h else f"{mm}m"


def sessions():
    out = []
    try:
        for line in open(SESS, encoding="utf-8", errors="replace"):
            p = line.rstrip("\n").split(",", 3)
            if len(p) < 4 or not p[0].isdigit(): continue
            try: out.append(dict(start=int(p[0]), min=int(p[1]), sys=p[2], game=p[3]))
            except ValueError: pass
    except OSError: pass
    return out


def nice(game):
    return re.sub(r"\s*[\(\[].*?[\)\]]", "", os.path.splitext(game)[0]).strip() or game


def gamelists():
    for root in ROOTS:
        for sysn in sorted(os.listdir(root)):
            gl = os.path.join(root, sysn, "gamelist.xml")
            if sysn in SKIP or not os.path.isfile(gl): continue
            raw = open(gl, "rb").read().decode("utf-8", "replace")
            yield root, sysn, raw


def tag(g, t):
    m = re.search(r"<%s>(.*?)</%s>" % (t, t), g, re.S)
    return html.unescape(m.group(1).strip()) if m else ""


# ------------------------------------------------------------------ Year in Review
def wrapped(year=None):
    year = int(year or dt.date.today().year)
    S = [s for s in sessions() if dt.datetime.fromtimestamp(s["start"]).year == year]
    lines = [f"  YOUR {year} ON THE R36S", "  " + "=" * 44]
    if not S:
        lines += ["", "  No play sessions recorded for this year yet.", "  (They're logged every time you quit a game.)"]
        return "\n".join(lines), None
    tot = sum(s["min"] for s in S)
    per_game = collections.Counter(); per_sys = collections.Counter(); per_day = collections.Counter(); per_month = collections.Counter()
    for s in S:
        per_game[(s["sys"], nice(s["game"]))] += s["min"]; per_sys[s["sys"]] += s["min"]
        d = dt.datetime.fromtimestamp(s["start"]); per_day[d.date()] += s["min"]; per_month[d.strftime("%B")] += s["min"]
    longest = max(S, key=lambda s: s["min"])
    first = min(S, key=lambda s: s["start"])
    days = sorted(per_day); best_run = run = 1
    for a, b in zip(days, days[1:]):
        run = run + 1 if (b - a).days == 1 else 1; best_run = max(best_run, run)
    lines += ["", f"  Total play time     {hm(tot)}  over {len(S)} sessions",
              f"  Games played        {len(per_game)}   on {len(per_sys)} consoles",
              f"  Days you played     {len(per_day)}   (longest streak: {best_run} days in a row)",
              f"  Busiest month       {per_month.most_common(1)[0][0]}",
              f"  Longest session     {hm(longest['min'])} of {nice(longest['game'])}",
              f"  First game of {year}  {nice(first['game'])}", "", "  TOP 5 GAMES"]
    for i, ((sy, g), m) in enumerate(per_game.most_common(5), 1):
        lines.append(f"  {i}. {g[:34]:<34} {hm(m):>8}  ({sy})")
    lines += ["", "  TOP CONSOLES"]
    for sy, m in per_sys.most_common(3):
        lines.append(f"     {sy:<14} {hm(m):>8}")
    top = per_game.most_common(1)[0][0][1]
    persona = ("The Completionist" if per_game.most_common(1)[0][1] > tot * 0.4 else
               "The Explorer" if len(per_game) >= 25 else "The Arcade Regular" if any(k in per_sys for k in ("cps1", "cps2", "neogeo", "mame", "fbneo", "arcade")) and sum(per_sys[k] for k in ("cps1", "cps2", "cps3", "neogeo", "mame", "mame2003", "mame2003-plus", "fbneo", "arcade") if k in per_sys) > tot * 0.4 else "The Collector")
    lines += ["", f"  Your player type: {persona}  -  your #1 was {top}."]
    # HTML version for the PC / phone
    rows = "".join(f"<li><b>{html.escape(g)}</b><span>{hm(m)} · {html.escape(sy)}</span></li>" for (sy, g), m in per_game.most_common(10))
    months = [dt.date(year, m, 1).strftime("%B") for m in range(1, 13)]
    mx = max(per_month.values()) or 1
    bars = "".join(f'<div class="bar"><i style="height:{int(100 * per_month.get(mo, 0) / mx)}%"></i><em>{mo[:3]}</em></div>' for mo in months)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R36S - {year} in review</title><style>
body{{margin:0;font:16px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0d0f16;color:#eef0f6}}
main{{max-width:760px;margin:0 auto;padding:48px 24px}} h1{{font-size:56px;line-height:1;margin:0 0 8px;letter-spacing:-1px}}
.k{{color:#8f9ab3;text-transform:uppercase;letter-spacing:.12em;font-size:12px}} .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:14px;margin:32px 0}}
.c{{background:#161a26;border-radius:16px;padding:18px}} .c b{{display:block;font-size:30px}} ol{{padding:0;list-style:none;counter-reset:n}}
li{{display:flex;justify-content:space-between;gap:12px;padding:12px 0;border-bottom:1px solid #222839;counter-increment:n}} li b:before{{content:counter(n) ". ";color:#7c8cff}}
li span{{color:#8f9ab3;white-space:nowrap}} .bars{{display:flex;align-items:flex-end;height:140px;gap:6px;margin-top:16px}}
.bar{{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center}} .bar i{{width:100%;background:linear-gradient(#a3afff,#6d5cff);border-radius:6px 6px 2px 2px;min-height:2px}}
.bar em{{font-style:normal;font-size:11px;color:#8f9ab3;margin-top:6px}} .p{{font-size:22px;margin-top:28px}}</style></head><body><main>
<div class="k">R36S · year in review</div><h1>{year}</h1><div class="p">You're <b>{persona}</b>.</div>
<div class="grid"><div class="c"><span class="k">Played</span><b>{hm(tot)}</b></div><div class="c"><span class="k">Sessions</span><b>{len(S)}</b></div>
<div class="c"><span class="k">Games</span><b>{len(per_game)}</b></div><div class="c"><span class="k">Best streak</span><b>{best_run} days</b></div></div>
<div class="k">Month by month</div><div class="bars">{bars}</div>
<h2>Your top 10</h2><ol>{rows}</ol></main></body></html>"""
    return "\n".join(lines), page


# ------------------------------------------------------------------ library catalog (HTML)
def catalog():
    played = collections.Counter()
    for s in sessions(): played[(s["sys"], s["game"])] += s["min"]
    cards = []; nsys = 0; total = 0
    for root, sysn, raw in gamelists():
        nsys += 1
        for g in re.findall(r"<game\b.*?</game>", raw, re.S):
            if tag(g, "hidden") == "true": continue
            p = tag(g, "path"); name = tag(g, "name") or os.path.splitext(os.path.basename(p))[0]
            img = tag(g, "image") or tag(g, "thumbnail")
            rel = ""
            if img:
                full = img if img.startswith("/") else os.path.normpath(os.path.join(root, sysn, img[2:] if img.startswith("./") else img))
                if os.path.isfile(full) and full.startswith(root + "/"):
                    rel = os.path.relpath(full, root)
            fav = tag(g, "favorite") == "true"; mins = played.get((sysn, os.path.basename(p)), 0)
            yr = tag(g, "releasedate")[:4]
            cards.append((sysn, name, rel, fav, mins, yr, tag(g, "genre")))
            total += 1
    cards.sort(key=lambda c: (c[0], c[1].lower()))
    systems = sorted({c[0] for c in cards})
    def esc(s): return html.escape(s, quote=True)
    items = "".join(
        f'<a class="g" data-s="{esc(c[0])}" data-n="{esc(c[1].lower())}" data-f="{int(c[3])}" data-p="{int(c[4] > 0)}">'
        + (f'<img loading="lazy" src="{esc(c[2]).replace(chr(92), "/")}" alt="">' if c[2] else f'<div class="ph">{esc(c[1][:1].upper())}</div>')
        + f'<b>{esc(c[1])}</b><span>{esc(c[0])}{" · " + esc(c[5]) if c[5] else ""}{" · ★" if c[3] else ""}{" · " + hm(c[4]) if c[4] else ""}</span></a>'
        for c in cards)
    opts = "".join(f'<option>{esc(s)}</option>' for s in systems)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>R36S library</title><style>
body{{margin:0;font:14px/1.4 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#0d0f16;color:#eef0f6}}
header{{position:sticky;top:0;background:#0d0f16ee;backdrop-filter:blur(8px);padding:16px 20px;display:flex;flex-wrap:wrap;gap:10px;align-items:center;z-index:2;border-bottom:1px solid #1f2433}}
h1{{font-size:20px;margin:0 12px 0 0}} input,select,button{{background:#161a26;color:#eef0f6;border:1px solid #2a3042;border-radius:10px;padding:8px 12px;font:inherit}}
button.on{{background:#6d5cff;border-color:#6d5cff}} #n{{color:#8f9ab3;margin-left:auto}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:14px;padding:20px}}
.g{{background:#161a26;border-radius:12px;overflow:hidden;text-decoration:none;color:inherit;display:flex;flex-direction:column}}
.g img,.ph{{width:100%;aspect-ratio:4/3;object-fit:cover;background:#1d2232}} .ph{{display:grid;place-items:center;font-size:40px;color:#4a5370}}
.g b{{padding:8px 10px 0;font-weight:600}} .g span{{padding:2px 10px 10px;color:#8f9ab3;font-size:12px}}</style></head><body>
<header><h1>R36S library</h1><input id="q" placeholder="Search {total} games" autofocus>
<select id="s"><option value="">All consoles</option>{opts}</select><button id="f">★ Favourites</button><button id="p">Played</button><span id="n"></span></header>
<main id="m">{items}</main><script>
const G=[...document.querySelectorAll('.g')],q=document.getElementById('q'),s=document.getElementById('s'),f=document.getElementById('f'),p=document.getElementById('p'),n=document.getElementById('n');
let F=0,P=0;function go(){{const t=q.value.toLowerCase();let c=0;for(const g of G){{const v=(!t||g.dataset.n.includes(t))&&(!s.value||g.dataset.s==s.value)&&(!F||g.dataset.f=='1')&&(!P||g.dataset.p=='1');g.style.display=v?'':'none';c+=v}}n.textContent=c+' games'}}
q.oninput=go;s.onchange=go;f.onclick=()=>{{F^=1;f.classList.toggle('on');go()}};p.onclick=()=>{{P^=1;p.classList.toggle('on');go()}};go();
</script></body></html>"""
    return page, total, nsys


# ------------------------------------------------------------------ BIOS check
BIOS = {  # system folder: [(file, required?, known good md5s, what for)]
    "psx": [("scph5501.bin", False, {"490f666e1afb15b7362b406ed1cea246"}, "PS1 (USA) - better compatibility than the built-in BIOS"),
            ("scph5500.bin", False, {"8dd7d5296a650fac7319bce665a6a53c"}, "PS1 (Japan)"),
            ("scph5502.bin", False, {"32736f17079d0b2b7024407c39bd3050"}, "PS1 (Europe)")],
    "fds": [("disksys.rom", True, {"ca30b50f880eb660a320674ed365ef7a"}, "Famicom Disk System")],
    "segacd": [("bios_CD_U.bin", True, {"2efd74e3232ff260e371b99f84024f7f"}, "Sega CD (USA)")],
    "megacd": [("bios_CD_E.bin", True, {"e66fa1dc5820d254611fdcdba0662372"}, "Mega CD (Europe)")],
    "pcenginecd": [("syscard3.pce", True, {"38179df8f4ac870017db21ebcbf53114"}, "PC Engine CD")],
    "tg-cd": [("syscard3.pce", True, {"38179df8f4ac870017db21ebcbf53114"}, "TurboGrafx-CD")],
    "gba": [("gba_bios.bin", False, {"a860e8c0b6d573d191e4ec7db1b1e4f6"}, "GBA - optional, only a few games need it")],
    "atarilynx": [("lynxboot.img", True, {"fcd403db69f54290b51035d82f835e7b"}, "Atari Lynx")],
    "dreamcast": [("dc/dc_boot.bin", True, {"e10c53c2f8b90bab96ead2d368858623"}, "Dreamcast"), ("dc/dc_flash.bin", True, set(), "Dreamcast")],
    "nds": [("bios7.bin", False, {"df692a80a5b1bc90728bc3dfc76cd948"}, "DS - optional (DraStic has its own)"), ("bios9.bin", False, {"a392174eb3e572fed6447e956bde4b25"}, "DS - optional")],
    "neogeo": [("neogeo.zip", True, set(), "Neo Geo (in the bios folder or next to the games)")],
    "pokemini": [("bios.min", False, {"1e4fb124a3a886865acb574f388c803d"}, "Pokemon Mini - optional")],
    "colecovision": [("colecovision.rom", True, {"2c66f5911e5b42b8ebe113403548eee7"}, "ColecoVision")],
    "msx": [("MSX.ROM", False, set(), "MSX - blueMSX/fMSX ship their own")],
}


def md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def bios():
    bdirs = [os.path.join(r, "bios") for r in ROOTS] + [os.path.join(ARK, ".config/retroarch/system")]
    have_sys = set()
    for r in ROOTS:
        for d in os.listdir(r):
            p = os.path.join(r, d)
            if os.path.isdir(p) and any(not f.startswith(".") and not f.endswith((".xml", ".txt")) for f in os.listdir(p)[:50]): have_sys.add(d)
    out = ["  BIOS CHECK", "  " + "=" * 44, ""]
    miss = 0
    for sysn, files in BIOS.items():
        if sysn not in have_sys: continue
        for fn, req, good, what in files:
            cands = [os.path.join(b, fn) for b in bdirs] + [os.path.join(r, sysn, fn) for r in ROOTS]
            found = next((c for c in cands if os.path.isfile(c)), None)
            if not found:
                if req: miss += 1
                out.append(f"  {'MISSING ' if req else 'optional'}  {fn:<18} {what}")
            elif good and md5(found) not in good:
                out.append(f"  unusual   {fn:<18} found, but not the usual version - may still work")
            else:
                out.append(f"  ok        {fn:<18} {what.split(' - ')[0]}")
    if len(out) == 3: out.append("  None of your consoles need a BIOS file. All good!")
    out += ["", f"  {miss} required file(s) missing." if miss else "  Nothing required is missing.",
            "  BIOS files go in the 'bios' folder of the card (EASYROMS/bios)."]
    return "\n".join(out)


# ------------------------------------------------------------------ ROM health
ROM_IGNORE = (".xml", ".txt", ".png", ".jpg", ".jpeg", ".mp4", ".srm", ".sav", ".state", ".auto", ".nfo", ".dat", ".cfg", ".old",
              ".bak", ".pdf", ".fs", ".rtc", ".eep", ".mpk", ".sra", ".fla", ".dsv", ".mcd", ".mcr", ".ini", ".json", ".r36s-bak", ".lst", ".db")


def romcheck():
    bad = []; n = 0
    for root in ROOTS:
        for sysn in sorted(os.listdir(root)):
            sd = os.path.join(root, sysn)
            if sysn in SKIP or not os.path.isdir(sd) or sysn.startswith("."): continue
            for dp, dns, fns in os.walk(sd):
                dns[:] = [d for d in dns if not d.startswith(".") and d not in ("media", "images", "videos", "downloaded_images", "downloaded_videos", "boxart", "cartart", "wheel", "snap", "manuals")]
                for f in fns:
                    low = f.lower()
                    if f.startswith(".") or low.endswith(ROM_IGNORE) or re.search(r"\.state\d*$", low): continue
                    p = os.path.join(dp, f); n += 1
                    try: sz = os.path.getsize(p)
                    except OSError: continue
                    rel = os.path.relpath(p, root)
                    if sz == 0: bad.append(("empty file", rel)); continue
                    if low.endswith(".zip"):
                        try:
                            with zipfile.ZipFile(p) as z:
                                if not z.namelist(): bad.append(("empty zip", rel))
                        except (zipfile.BadZipFile, OSError): bad.append(("damaged zip", rel))
                    elif low.endswith(".7z"):
                        with open(p, "rb") as fh:
                            if fh.read(6) != b"7z\xbc\xaf\x27\x1c": bad.append(("damaged 7z", rel))
    out = ["  GAME FILE CHECK", "  " + "=" * 44, f"  Checked {n} game files.", ""]
    if not bad: out.append("  Everything looks healthy.")
    else:
        out.append(f"  {len(bad)} file(s) need a look (full list in romcheck.txt):")
        for why, rel in bad[:12]: out.append(f"   - {why}: {rel[:52]}")
    return "\n".join(out), bad


# ------------------------------------------------------------------ favourites backup / restore
FAVF = os.path.join(TOOLS, "favourites-backup.txt")


def favs_backup():
    lines = []
    for root, sysn, raw in gamelists():
        for g in re.findall(r"<game\b.*?</game>", raw, re.S):
            if tag(g, "favorite") == "true": lines.append(f"{sysn}\t{tag(g, 'path')}\t{tag(g, 'name')}")
    with open(FAVF, "w", encoding="utf-8") as f:
        f.write("# R36S favourites backup - system, game file, name. 'Favourites - Restore' puts the stars back.\n")
        f.write("\n".join(lines) + "\n")
    return len(lines)


def favs_restore():
    want = collections.defaultdict(set)
    try:
        for line in open(FAVF, encoding="utf-8"):
            if line.startswith("#") or "\t" not in line: continue
            s, p, _ = (line.rstrip("\n").split("\t") + ["", ""])[:3]
            want[s].add(p)
    except OSError: return -1
    n = 0
    for root in ROOTS:
        for sysn, paths in want.items():
            gl = os.path.join(root, sysn, "gamelist.xml")
            if not os.path.isfile(gl): continue
            raw = open(gl, "rb").read().decode("utf-8", "replace")
            def fix(m):
                g = m.group(0)
                if html.unescape((re.search(r"<path>(.*?)</path>", g, re.S) or [None, ""])[1].strip()) not in paths or "<favorite>true</favorite>" in g: return g
                fix.count += 1
                g = re.sub(r"\s*<favorite>.*?</favorite>", "", g)
                return g.replace("</game>", "\t\t<favorite>true</favorite>\n\t</game>")
            fix.count = 0
            new = re.sub(r"<game\b.*?</game>", fix, raw, flags=re.S)
            if fix.count:
                open(gl + ".r36s-fav", "w", encoding="utf-8").write(raw)
                open(gl, "w", encoding="utf-8").write(new); n += fix.count
    return n


# ------------------------------------------------------------------ fast forward (hotkey + spare button, like Rewind)
FF_STATE = os.path.join(HERE, "ff-state.json")
NAMES = {"l2": "L2", "r2": "R2", "l3": "L3 (press left stick)", "r3": "R3 (press right stick)", "x": "X", "y": "Y",
         "select": "SELECT", "start": "START", "l": "L1", "r": "R1", "a": "A", "b": "B"}


def _get(txt, k):
    m = re.search(r'^\s*%s\s*=\s*"?([^"\n]*)"?' % re.escape(k), txt, re.M); return m.group(1).strip() if m else None


def _put(txt, k, v):
    line = '%s = "%s"' % (k, v)
    if re.search(r'^\s*%s\s*=' % re.escape(k), txt, re.M): return re.sub(r'^\s*%s\s*=.*$' % re.escape(k), line, txt, flags=re.M)
    return txt.rstrip("\n") + "\n" + line + "\n"


def ff(mode):
    cfgs = [p for p in (ARK + "/.config/retroarch/retroarch.cfg", ARK + "/.config/retroarch32/retroarch.cfg") if os.path.isfile(p)]
    if not cfgs: return "  RetroArch settings not found - nothing changed."
    if mode == "off":
        try: st = json.load(open(FF_STATE))
        except Exception: return "  Fast forward was not set up by this tool."
        for f, (b, r) in st.items():
            t = open(f).read()
            t = _put(t, "input_toggle_fast_forward_btn", b) if b is not None else re.sub(r'^\s*input_toggle_fast_forward_btn\s*=.*\n?', "", t, flags=re.M)
            t = _put(t, "fastforward_ratio", r) if r is not None else t
            open(f, "w").write(t)
        os.remove(FF_STATE); return "  Fast forward is OFF."
    st = {}; msg = "  No spare button found - nothing changed."
    for f in cfgs:
        t = open(f).read()
        used = {v.strip() for k, v in re.findall(r'^\s*(input_(?!player)\w+_btn)\s*=\s*"?([^"\n]*)"?', t, re.M)
                if k != "input_toggle_fast_forward_btn" and v.strip().isdigit()}
        pick = None
        for name in ("r2", "l2", "r3", "l3", "x", "y"):
            v = _get(t, "input_player1_%s_btn" % name)
            if v and v.isdigit() and v not in used: pick = (name, v); break
        if not pick: continue
        st[f] = (_get(t, "input_toggle_fast_forward_btn"), _get(t, "fastforward_ratio"))
        t = _put(_put(t, "input_toggle_fast_forward_btn", pick[1]), "fastforward_ratio", "3.000000")
        open(f, "w").write(t)
        hk = _get(t, "input_enable_hotkey_btn")
        hkname = next((NAMES[n] for n in NAMES if _get(t, "input_player1_%s_btn" % n) == hk), "the hotkey")
        msg = f"  Press {hkname} + {NAMES[pick[0]]} to speed up (3x).\n  Press it again to go back to normal speed."
    if st: json.dump(st, open(FF_STATE, "w"))
    return msg


# ------------------------------------------------------------------ hotkey guide
HK = [("input_exit_emulator_btn", "Quit the game"), ("input_menu_toggle_btn", "RetroArch menu"), ("input_save_state_btn", "Save state"),
      ("input_load_state_btn", "Load state"), ("input_state_slot_increase_btn", "Next save slot"), ("input_state_slot_decrease_btn", "Previous save slot"),
      ("input_rewind_btn", "Rewind (hold)"), ("input_toggle_fast_forward_btn", "Fast forward on/off"), ("input_hold_fast_forward_btn", "Fast forward (hold)"),
      ("input_screenshot_btn", "Screenshot"), ("input_pause_toggle_btn", "Pause"), ("input_reset_btn", "Reset the game"),
      ("input_shader_next_btn", "Next shader"), ("input_toggle_slowmotion_btn", "Slow motion"), ("input_fps_toggle_btn", "Show FPS")]


def hotkeys():
    f = ARK + "/.config/retroarch/retroarch.cfg"
    try: t = open(f).read()
    except OSError: return "  RetroArch settings not found."
    rev = {}
    for n in NAMES:
        v = _get(t, "input_player1_%s_btn" % n)
        if v and v.isdigit(): rev.setdefault(v, NAMES[n])
    for n, lab in (("up", "UP"), ("down", "DOWN"), ("left", "LEFT"), ("right", "RIGHT")):
        v = _get(t, "input_player1_%s_btn" % n)
        if v and v.isdigit(): rev.setdefault(v, lab)
    hk = rev.get(_get(t, "input_enable_hotkey_btn") or "", "HOTKEY")
    out = ["  IN-GAME SHORTCUTS", "  " + "=" * 44, f"  Hold {hk} and press:", ""]
    for k, lab in HK:
        v = _get(t, k)
        if v and v.isdigit() and v in rev: out.append(f"   {rev[v]:<22} {lab}")
    out += ["", "  In the menu:  START = main menu   SELECT = options", "  Y = favourite   X = random game   L1/R1 = jump a page"]
    return "\n".join(out)


# ------------------------------------------------------------------ welcome back / milestones / daily limit
def game_minutes(sysn, game):
    return sum(s["min"] for s in sessions() if s["sys"] == sysn and s["game"] == game)


def welcome(rom):
    sysn = os.path.basename(os.path.dirname(rom)); game = os.path.basename(rom)
    S = [s for s in sessions() if s["sys"] == sysn and s["game"] == game]
    if not S: return f"First time playing {nice(game)} - have fun!"
    last = dt.datetime.fromtimestamp(max(s["start"] for s in S)).date()
    days = (dt.date.today() - last).days
    when = "earlier today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago" if days < 60 else last.strftime("%b %Y")
    return f"Welcome back! Last played {when} - {hm(sum(s['min'] for s in S))} so far"


MILESTONES = [60, 300, 600, 1500, 3000, 6000]


def tick():
    """Run every 5 minutes. Prints RetroArch messages to show (one per line)."""
    msgs = []
    try: start, rom = open("/tmp/r36s-current-game").read().rstrip("\n").split("\t", 1)
    except (OSError, ValueError): return msgs
    rom = rom.replace("\\", ""); sysn = os.path.basename(os.path.dirname(rom)); game = os.path.basename(rom)
    now_min = (int(dt.datetime.now().timestamp()) - int(start)) // 60
    prev = game_minutes(sysn, game); tot = prev + now_min
    seen = os.path.join(CFG, "r36s-milestones.txt")
    done = set(open(seen).read().split("\n")) if os.path.exists(seen) else set()
    # milestones you passed before this feature existed are noted quietly - only new ones get a message
    quiet = [f"{sysn}/{game}/{m}" for m in MILESTONES if prev >= m and f"{sysn}/{game}/{m}" not in done]
    if quiet:
        with open(seen, "a") as f: f.write("\n".join(quiet) + "\n")
        done.update(quiet)
    for m in MILESTONES:
        key = f"{sysn}/{game}/{m}"
        if tot >= m and key not in done:
            msgs.append(f"Milestone: {m // 60} hour{'s' if m > 60 else ''} of {nice(game)}!")
            notify(f"Milestone unlocked: {m // 60} hour{'s' if m > 60 else ''} of {nice(game)}")
            with open(seen, "a") as f: f.write(key + "\n")
            break
    lim_f = os.path.join(CFG, "r36s-playlimit")
    if os.path.exists(lim_f):
        lim = int(open(lim_f).read().strip() or 0)
        today = dt.date.today()
        played = sum(s["min"] for s in sessions() if dt.datetime.fromtimestamp(s["start"]).date() == today) + now_min
        flag = f"/tmp/r36s-limit-{today}"
        if lim and played >= lim:
            last = int(open(flag).read()) if os.path.exists(flag) else 0
            if played - last >= 15 or not last:
                msgs.append(f"SAVE|Daily play time reached ({hm(lim)}) - your game was saved")
                open(flag, "w").write(str(played))
        elif lim and played >= lim - 10 and not os.path.exists(flag + "-warn"):
            msgs.append(f"10 minutes of today's play time left"); open(flag + "-warn", "w").close()
    return msgs


def streak():
    days = sorted({dt.datetime.fromtimestamp(s["start"]).date() for s in sessions()})
    if not days: return 0, 0
    best = run = 1
    for a, b in zip(days, days[1:]):
        run = run + 1 if (b - a).days == 1 else 1; best = max(best, run)
    cur = 0; d = dt.date.today()
    if days[-1] < d - dt.timedelta(days=1): return 0, best
    s = set(days); d = days[-1]
    while d in s: cur += 1; d -= dt.timedelta(days=1)
    return cur, best


# ------------------------------------------------------------------ home screen order / hidden consoles
HIDDEN = os.path.join("/roms/tools" if os.path.isdir("/roms/tools") and not os.environ.get("R36S_ROOTS") else TOOLS, "hidden-consoles.txt")
ORDER_MARK = "<!-- written by the R36S tools: Home Screen Order. Delete this file to go back to ArkOS's list. -->"


def order(mode, src="/etc/emulationstation/es_systems.cfg", dst=None):
    dst = dst or os.path.join(ARK, ".emulationstation/es_systems.cfg")
    if mode == "original":
        if os.path.exists(dst) and ORDER_MARK in open(dst, encoding="utf-8", errors="replace").read(): os.remove(dst)
        return "  Home screen is back to the ArkOS order."
    if os.path.exists(dst) and ORDER_MARK not in open(dst, encoding="utf-8", errors="replace").read():
        return "  You already have your own es_systems.cfg - left it alone."
    raw = open(src, encoding="utf-8", errors="replace").read()
    head, body_tail = raw.split("<systemList>", 1)
    blocks = re.findall(r"<system>.*?</system>", body_tail, re.S)
    hidden = set()
    if os.path.exists(HIDDEN):
        hidden = {l.strip().lower() for l in open(HIDDEN, encoding="utf-8", errors="replace") if l.strip() and not l.startswith("#")}
    else:
        open(HIDDEN, "w").write("# One console folder name per line (e.g. snes, gba). Listed consoles are hidden from the home screen\n"
                                "# while 'Home Screen Order' is not on Original. Run the tool again after editing.\n")
    play = collections.Counter()
    for s in sessions(): play[s["sys"]] += s["min"]

    def name(b): return (re.search(r"<name>(.*?)</name>", b, re.S) or [None, ""])[1].strip()
    def full(b): return (re.search(r"<fullname>(.*?)</fullname>", b, re.S) or [None, name(b)])[1].strip()
    keep = [b for b in blocks if name(b).lower() not in hidden]
    idx = {b: i for i, b in enumerate(keep)}
    pinned = ("options", "retropie", "tools", "ports", "retroarch")      # settings stay at the end
    if mode == "played":
        keep.sort(key=lambda b: (name(b) in pinned, -play.get(name(b), 0), idx[b]))
    elif mode == "az":
        keep.sort(key=lambda b: (name(b) in pinned, full(b).lower()))
    out = head + "<systemList>\n" + ORDER_MARK + "\n" + "\n".join(keep) + "\n</systemList>\n"
    open(dst + ".tmp", "w", encoding="utf-8").write(out); os.replace(dst + ".tmp", dst)
    n_h = len(blocks) - len(keep)
    return f"  Home screen order: {'most played first' if mode == 'played' else 'A to Z'}." + (f"\n  {n_h} console(s) hidden (see hidden-consoles.txt)." if n_h else "")


# ------------------------------------------------------------------ home-screen greeting (shown by the R36S menu upgrade)
def greeting():
    now = dt.datetime.now(); h = now.hour
    hello = "Good morning" if 5 <= h < 12 else "Good afternoon" if h < 17 else "Good evening" if h < 22 else "Late-night session"
    try: name = open(os.path.join("/roms/tools" if os.path.isdir("/roms/tools") else TOOLS, "your-name.txt"), encoding="utf-8").readline().strip()[:16]
    except OSError: name = ""
    if name and not name.startswith("#"): hello += f", {name}"
    S = sessions(); bits = []
    cur, best = streak()
    if cur >= 2: bits.append(f"{cur}-day streak")
    if S:
        last = max(S, key=lambda s: s["start"])
        if (now - dt.datetime.fromtimestamp(last["start"])).days < 14: bits.append(f"pick up {nice(last['game'])[:28]}")
    wk = sum(s["min"] for s in S if (now - dt.datetime.fromtimestamp(s["start"])).days < 7)
    if wk >= 30: bits.append(f"{hm(wk)} played this week")
    try:
        gotd = open(os.path.join(ARK, ".emulationstation/collections/custom-Game of the Day.cfg"), encoding="utf-8").readline().strip()
        if gotd: bits.append(f"today's pick: {nice(os.path.basename(gotd))[:28]}")
    except OSError: pass
    line = hello
    if bits: line += "  ·  " + bits[(now.hour * 12 + now.minute // 5) % len(bits)]
    try:
        open("/tmp/r36s-greeting.txt.tmp", "w", encoding="utf-8").write(line + "\n"); os.replace("/tmp/r36s-greeting.txt.tmp", "/tmp/r36s-greeting.txt")
    except OSError: pass
    return line


def notify(*lines):
    try:
        with open("/tmp/r36s-notify.txt", "a", encoding="utf-8") as f:
            for l in lines: f.write(l.replace("\n", " ") + "\n")
        os.chmod("/tmp/r36s-notify.txt", 0o666)
    except OSError: pass


def after_game(rom):
    """Right after a game closes: a short summary pop-up in the menu, and a fresh greeting."""
    sysn = os.path.basename(os.path.dirname(rom)); game = os.path.basename(rom)
    S = [s for s in sessions() if s["sys"] == sysn and s["game"] == game]
    if S:
        last = max(S, key=lambda s: s["start"]); tot = sum(s["min"] for s in S)
        if (dt.datetime.now() - dt.datetime.fromtimestamp(last["start"])).total_seconds() < 6 * 3600 and last["min"] >= 1:
            notify(f"{nice(game)[:34]}  ·  {hm(last['min'])} this time  ·  {hm(tot)} in total")
    try:                                              # quests finished and trophies earned with this session
        import pages
        for line in pages.award()[:3]: notify(line)
    except Exception: pass
    greeting()


# ------------------------------------------------------------------ missing box art report
def missingart():
    rows = []; tot_m = tot = 0
    for root, sysn, raw in gamelists():
        games = re.findall(r"<game\b.*?</game>", raw, re.S); m = []
        for g in games:
            if tag(g, "hidden") == "true": continue
            img = tag(g, "image") or tag(g, "thumbnail")
            full = img if img.startswith("/") else os.path.normpath(os.path.join(root, sysn, img[2:] if img.startswith("./") else img)) if img else ""
            if not img or not os.path.isfile(full): m.append(tag(g, "name") or os.path.basename(tag(g, "path")))
        tot += len(games); tot_m += len(m)
        if m: rows.append((sysn, len(m), len(games), m))
    rows.sort(key=lambda r: -r[1])
    out = ["  MISSING BOX ART", "  " + "=" * 44, f"  {tot - tot_m} of {tot} games have a picture.", ""]
    for sysn, n, t, _ in rows[:12]: out.append(f"   {sysn:<16} {n:>5} missing of {t}")
    if not rows: out.append("  Every game has a picture. Beautiful.")
    else: out += ["", "  Full list: missing-art.txt in the tools folder.", "  Scrape them from START > Scraper (needs Wi-Fi)."]
    with open(os.path.join(TOOLS, "missing-art.txt"), "w", encoding="utf-8") as f:
        for sysn, n, t, names in rows: f.write(f"[{sysn}] {n} missing\n" + "".join(f"  {x}\n" for x in names))
    return "\n".join(out)


# ------------------------------------------------------------------ CRT look for home consoles (shader presets)
CRT_CORES = ["Snes9x", "Snes9x 2005", "Snes9x 2005 Plus", "Snes9x 2010", "Genesis Plus GX", "PicoDrive", "FCEUmm", "Nestopia", "QuickNES",
             "PCSX-ReARMed", "Beetle PCE Fast", "SMS Plus GX", "Gearsystem", "FinalBurn Neo", "MAME 2003-Plus", "MAME 2003 (0.78)", "MAME 2010"]
CRT_STATE = os.path.join(HERE, "crt-state.json")


def crt(mode):
    base = ARK + "/.config/retroarch"
    if mode == "off":
        try: st = json.load(open(CRT_STATE))
        except Exception: return "  The CRT look was not set up by this tool."
        for p in st.get("presets", []):
            try: os.remove(p)
            except OSError: pass
        os.remove(CRT_STATE); return "  CRT look is OFF - sharp pixels again."
    cands = []
    for sd in (base + "/shaders", "/usr/share/libretro/shaders", "/opt/retroarch/shaders"):
        for rel in ("shaders_glsl/crt/zfast-crt.glslp", "glsl/crt/zfast-crt.glslp", "crt/zfast-crt.glslp", "shaders_glsl/crt/crt-pi.glslp",
                    "glsl/crt/crt-pi.glslp", "shaders_glsl/crt/fakelottes.glslp", "glsl/crt/fakelottes.glslp"):
            if os.path.isfile(os.path.join(sd, rel)): cands.append(os.path.join(sd, rel))
    if not cands: return "  No CRT shader was found on this R36S - nothing changed.\n  (RetroArch > Online Updater > Update GLSL Shaders adds them.)"
    shader = cands[0]; made = []
    for c in CRT_CORES:
        d = os.path.join(base, "config", c); p = os.path.join(d, c + ".glslp")
        if os.path.exists(p): continue          # your own preset for this emulator wins
        os.makedirs(d, exist_ok=True)
        open(p, "w").write(f'#reference "{shader}"\n'); made.append(p)
    cfg = base + "/retroarch.cfg"
    if os.path.isfile(cfg):
        t = open(cfg).read(); t = _put(t, "video_shader_enable", "true"); open(cfg, "w").write(t)
    json.dump({"presets": made}, open(CRT_STATE, "w"))
    return f"  CRT look is ON for home consoles and arcade\n  ({os.path.basename(shader).replace('.glslp', '')}). Handhelds stay pixel-sharp.\n  Run again to turn it off."


# ------------------------------------------------------------------ game sound: steady pitch and no crackle
SOUND_KEYS = {"audio_sync": "true", "audio_rate_control": "true", "audio_rate_control_delta": "0.005000",
              "audio_resampler": "sinc", "audio_resampler_quality": "2", "audio_latency": "64", "video_frame_delay": "0"}
SOUND_STATE = os.path.join(HERE, "sound-state.json")


def sound(mode):
    cfgs = [p for p in (ARK + "/.config/retroarch/retroarch.cfg", ARK + "/.config/retroarch32/retroarch.cfg") if os.path.isfile(p)]
    if not cfgs: return "  RetroArch settings not found."
    if mode == "off":
        try: st = json.load(open(SOUND_STATE))
        except Exception: return "  Game sound was not changed by this tool."
        for f, old in st.items():
            t = open(f).read()
            for k, v in old.items():
                t = _put(t, k, v) if v is not None else re.sub(r'^\s*%s\s*=.*\n?' % re.escape(k), "", t, flags=re.M)
            open(f, "w").write(t)
        os.remove(SOUND_STATE); return "  Game sound settings are back to how they were."
    st = {}; changed = []
    for f in cfgs:
        t = open(f).read(); st[f] = {}
        for k, v in SOUND_KEYS.items():
            if _get(t, k) != v:
                st[f][k] = _get(t, k); t = _put(t, k, v); changed.append(k)
        open(f, "w").write(t)
    json.dump(st, open(SOUND_STATE, "w"))
    if not changed: return "  Your game sound settings were already the steady ones.\n  If the pitch still wobbles, open an issue on GitHub and say which console and game."
    return "  Game sound: steadier pitch, less crackle.\n  (sync on, gentle rate control, better resampler.)\n  Run again to undo."


# ------------------------------------------------------------------ quiet boot: no scrolling text, no tone while it scrolls
QB_TOKENS = ["quiet", "loglevel=0", "vt.global_cursor_default=0", "systemd.show_status=false",
             "rd.udev.log_level=0", "udev.log_priority=0", "logo.nologo"]
QB_UNIT = "/etc/systemd/system/r36s-quietamp.service"
QB_SYSCTL = "/etc/sysctl.d/90-r36s-quiet.conf"


def _bootini():
    for f in ("/boot/boot.ini", "/boot/boot/boot.ini", "/flash/boot.ini"):
        if os.path.isfile(f): return f
    return None


def quietboot(mode, bootini=None, root=""):
    f = bootini or _bootini()
    if not f: return "  Could not find the boot settings (boot.ini) - nothing changed."
    orig = f + ".r36s-orig"; txt = open(f, encoding="latin-1", newline="").read()
    if mode == "off":
        if os.path.isfile(orig):
            open(f, "w", encoding="latin-1", newline="").write(open(orig, encoding="latin-1", newline="").read())
        for x in (root + QB_UNIT, root + QB_SYSCTL):
            try: os.remove(x)
            except OSError: pass
        try: os.remove(root + "/etc/systemd/system/sysinit.target.wants/r36s-quietamp.service")
        except OSError: pass
        return "  Quiet boot is OFF - the start-up text is back.\n  Takes effect next time you turn it on."
    lines = txt.split("\n"); hit = 0
    for i, ln in enumerate(lines):
        m = re.match(r'^(\s*setenv\s+bootargs\s+")([^"]*)("\s*)$', ln.rstrip("\r"))
        if not m: continue
        args = m.group(2).split()
        args = [a for a in args if not a.startswith("loglevel=")]       # ours wins
        args += [t for t in QB_TOKENS if t not in args]
        lines[i] = m.group(1) + " ".join(args) + m.group(3) + ("\r" if ln.endswith("\r") else ""); hit += 1
    if not hit: return "  The boot settings look unusual (no bootargs line) - nothing changed, to be safe."
    new = "\n".join(lines)
    if new.count('"') != txt.count('"'): return "  Safety check failed - nothing changed."
    if not os.path.isfile(orig): open(orig, "w", encoding="latin-1", newline="").write(txt)
    open(f + ".tmp", "w", encoding="latin-1", newline="").write(new); os.replace(f + ".tmp", f)
    try:
        os.makedirs(os.path.dirname(root + QB_SYSCTL), exist_ok=True)
        open(root + QB_SYSCTL, "w").write("kernel.printk = 0 0 0 0\n")
    except OSError:
        pass
    return "  Quiet boot is ON:\n   - no scrolling text at start-up, so no tone with it\n   - a little faster to start\n  Turn the R36S off and on to see it. Run again to undo."


# ------------------------------------------------------------------ screenshots -> card (to see them on a PC)
def shots():
    import shutil
    src = []
    for d in (ARK + "/.config/retroarch/screenshots", ARK + "/.config/retroarch32/screenshots", "/roms/screenshots/.incoming"):
        if os.path.isdir(d): src += [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".png")]
    dest = os.path.join(ROOTS[0] if ROOTS else TOOLS, "screenshots"); n = 0
    for p in src:
        base = os.path.basename(p)
        game = re.sub(r"-\d{6}-\d{6}$", "", os.path.splitext(base)[0]) or "Other"   # RetroArch adds -YYMMDD-HHMMSS
        tgt = os.path.join(dest, nice(game)[:60] or "Other")
        os.makedirs(tgt, exist_ok=True)
        if not os.path.exists(os.path.join(tgt, base)): shutil.copy2(p, os.path.join(tgt, base)); n += 1
    return n, len(src), dest


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    a = sys.argv[2:]
    if cmd == "wrapped":
        txt, page = wrapped(a[0] if a else None)
        print(txt)
        if page:
            p = os.path.join(ROOTS[0] if ROOTS else TOOLS, f"R36S {a[0] if a else dt.date.today().year} in Review.html")
            open(p, "w", encoding="utf-8").write(page); print(f"\n  Full report on the card: {os.path.basename(p)}")
    elif cmd == "catalog":
        page, n, ns = catalog(); p = os.path.join(ROOTS[0] if ROOTS else TOOLS, "R36S Library.html")
        open(p, "w", encoding="utf-8").write(page)
        print(f"  LIBRARY CATALOG\n  {'=' * 44}\n  {n} games on {ns} consoles.\n\n  Open 'R36S Library.html' on the card from a PC\n  or phone: search, filter by console, favourites.")
    elif cmd == "bios": print(bios())
    elif cmd == "romcheck":
        txt, bad = romcheck(); print(txt)
        open(os.path.join(TOOLS, "romcheck.txt"), "w").write("\n".join(f"{w}\t{r}" for w, r in bad) + "\n")
    elif cmd == "favs-backup": print(f"  Saved {favs_backup()} favourites to favourites-backup.txt.")
    elif cmd == "favs-restore":
        n = favs_restore(); print("  No backup found - run 'Favourites - Backup' first." if n < 0 else f"  Restored {n} favourite stars.")
    elif cmd == "ff": print(ff(a[0] if a else "on"))
    elif cmd == "hotkeys": print(hotkeys())
    elif cmd == "welcome": print(welcome(a[0]))
    elif cmd == "tick":
        for m in tick(): print(m)
    elif cmd == "streak": c, b = streak(); print(f"{c} {b}")
    elif cmd == "order": print(order(a[0] if a else "played"))
    elif cmd == "greeting": print(greeting())
    elif cmd == "missingart": print(missingart())
    elif cmd == "crt": print(crt(a[0] if a else "on"))
    elif cmd == "sound": print(sound(a[0] if a else "on"))
    elif cmd == "quietboot": print(quietboot(a[0] if a else "on"))
    elif cmd == "after-game": after_game(a[0])
    elif cmd == "notify": notify(" ".join(a))
    elif cmd == "shots":
        n, tot, dest = shots()
        print(f"  SCREENSHOTS\n  {'=' * 44}\n  Copied {n} new screenshot(s) ({tot} in total)\n  into the 'screenshots' folder on the card,\n  one folder per game - easy to grab from a PC.\n\n  Take one in a game: hotkey + the screenshot button\n  (see 'In-Game Shortcuts').")
    else: print(__doc__)
