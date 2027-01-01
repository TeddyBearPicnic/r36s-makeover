#!/usr/bin/env python3
"""Menu Music: choose which menu songs play, with the d-pad.
  musicpick.py pick   -> the picker (exit 0 = chosen -> /tmp/r36s-music-choice, 2 = left without changing)
  musicpick.py apply  -> moves songs between bgmusic/ and bgmusic-off/ to match the choice
  musicpick.py boot   -> at start-up: re-applies "Match my theme" / "Time of day" (they change on their own)
Songs that are not ours (the stock song, anything you add) count as "Your own songs"."""
import os, sys, time, glob, shutil, select, struct, signal, subprocess, re

ROOTS = [r for r in os.environ.get("R36S_ROOTS", "/roms /roms2").split() if os.path.isdir(r)]
ROOT = next((r for r in ROOTS if os.path.isdir(os.path.join(r, "bgmusic"))), ROOTS[0] if ROOTS else "/roms")
ON, OFF = os.path.join(ROOT, "bgmusic"), os.path.join(ROOT, "bgmusic-off")
CHOICE = "/tmp/r36s-music-choice"
SAVED = os.path.join(ROOT, "tools", ".r36s", "music-choice.txt")
HOME = os.environ.get("ARK_HOME", "/home/ark")
EXT = (".ogg", ".mp3", ".wav", ".flac")

STYLES = {
    "Chiptune": ["Pixel Parade", "Coin Rush", "Castle Gate"],
    "Synthwave": ["Midnight Drive", "Neon Skyline", "Arcade After Dark"],
    "Lo-fi": ["Cozy Cafe", "Rainy Window", "Sunday Pages"],
    "Ambient": ["Starlight", "Northern Lights", "Deep Blue"],
    "Jazz": ["Noir Lounge", "Velvet Hour", "Blue Corner"],
    "Tropical": ["Sunny Shell", "Island Hop", "Lagoon Breeze"],
    "Funk": ["Pocket Change", "Rooftop Cookout", "Platform Shoes"],
    "Bossa Nova": ["Window Seat", "Paper Umbrella", "Tile Patio"],
    "Zen Garden": ["Stone Lantern", "Koi Pond", "Paper Cranes"],
    "Desert": ["Caravan Lights", "Spice Market", "Night Dunes"],
    "Celtic": ["Green Hills", "Harbour Mist", "Last Ferry Home"],
    "Western": ["High Noon Snack", "Tumbleweed", "Dusty Cartridge"],
    "Surf Rock": ["Board Wax", "Salt and Vinegar", "Moonlit Pier"],
    "Drum and Bass": ["Night Bus", "Rain on Neon", "Escape Velocity"],
    "Reggae": ["Hammock Time", "Slow Ferry", "Mango Season"],
    "Baroque Arcade": ["Powdered Wig", "Clockwork Court", "Minuet for Two Players"],
    "Spooky Waltz": ["Haunted Carousel", "Ghost in the Attic", "Candlewick"],
    "Vaporwave": ["Food Court 1994", "Mall Fountain", "Palm Screensaver"],
}
OURS = {t for v in STYLES.values() for t in v}
CHILL = [t for k in ("Lo-fi", "Ambient", "Jazz", "Bossa Nova", "Zen Garden", "Reggae", "Vaporwave") for t in STYLES[k]] + ["Harbour Mist", "Night Dunes"]
UPBEAT = [t for k in ("Chiptune", "Synthwave", "Tropical", "Funk", "Surf Rock", "Drum and Bass", "Celtic", "Western", "Baroque Arcade") for t in STYLES[k] if t != "Harbour Mist"] + ["Spice Market", "Caravan Lights"]
MINE = os.path.join(ROOT, "My Playlist")          # drop your own songs in this folder on the card
THEME_MUSIC = {  # each theme's own soundtrack
    "Lumen": STYLES["Synthwave"] + STYLES["Ambient"] + STYLES["Vaporwave"] + STYLES["Drum and Bass"], "Cozy": STYLES["Lo-fi"] + STYLES["Jazz"] + STYLES["Bossa Nova"] + STYLES["Celtic"],
    "Whiskers": STYLES["Chiptune"] + STYLES["Tropical"] + STYLES["Funk"] + STYLES["Spooky Waltz"], "Folio": STYLES["Ambient"] + STYLES["Lo-fi"] + STYLES["Zen Garden"] + STYLES["Baroque Arcade"],
    "Noir": STYLES["Jazz"] + STYLES["Western"] + STYLES["Spooky Waltz"] + ["Night Dunes"], "Aeolus": STYLES["Ambient"] + STYLES["Synthwave"] + STYLES["Surf Rock"] + STYLES["Desert"]}


def es_theme():
    try:
        m = re.search(r'name="ThemeSet" value="([^"]*)"', open(HOME + "/.emulationstation/es_settings.cfg").read())
        return m.group(1) if m else ""
    except OSError: return ""


def daytime(): return 7 <= time.localtime().tm_hour < 19


PRESETS = [  # name, sub-line, test(song) ; None test = opens the song list
    ("Everything", "every song, shuffled", lambda s: True),
    ("My playlist", "your songs from the My Playlist folder on the card, shuffled", lambda s: True),
    ("Match my theme", "each theme brings its own music", lambda s: s in THEME_MUSIC.get(es_theme(), OURS | {s})),
    ("Time of day", "upbeat by day, chill after 7 pm", lambda s: s in (UPBEAT if daytime() else CHILL)),
    ("Chill mix", "lo-fi, jazz, bossa nova, zen and more", lambda s: s in CHILL),
    ("Upbeat mix", "chiptune, funk, surf rock and more", lambda s: s in UPBEAT),
] + [(k, " / ".join(v), (lambda vv: lambda s: s in vv)(v)) for k, v in STYLES.items()] + [
    ("Your own songs", "the original song + any you add", lambda s: s not in OURS),
    ("One song...", "pick one song to play on repeat", None),
]
SETTINGS = lambda: HOME + "/.emulationstation/es_settings.cfg"


def titles_shown():
    try: return 'name="MusicTitles" value="false"' not in open(SETTINGS()).read()
    except OSError: return True


def set_titles(on):
    p = SETTINGS()
    try: t = open(p).read()
    except OSError: return
    v = "true" if on else "false"
    if 'name="MusicTitles"' in t: t = re.sub(r'name="MusicTitles" value="[^"]*"', 'name="MusicTitles" value="%s"' % v, t)
    elif "</config>" in t: t = t.replace("</config>", '<bool name="MusicTitles" value="%s" />\n</config>' % v)
    else: t += '<bool name="MusicTitles" value="%s" />\n' % v
    open(p, "w").write(t)
AUTO = ("Match my theme", "Time of day")


def playlist():
    out = {}
    for d, _, fs in os.walk(MINE):
        for f in fs:
            if f.lower().endswith((".mp3", ".ogg")) and not f.startswith("."): out[os.path.splitext(f)[0]] = os.path.join(d, f)
    return out


def songs():
    out = {}
    for d in (ON, OFF):
        for p in glob.glob(os.path.join(d, "*")):
            if p.lower().endswith(EXT): out[os.path.splitext(os.path.basename(p))[0]] = p
    return out


def selection(choice, all_):
    if choice == "My playlist": return sorted(playlist())
    if choice.startswith("song:"): want = lambda s: s == choice[5:]
    else: want = next((f for name, _, f in PRESETS if name == choice and f), None) or (lambda s: True)
    return [s for s in sorted(all_) if want(s)] or sorted(all_)      # never leave the menu silent


def apply(choice, save=True):
    if choice.startswith("titles:"):
        set_titles(choice == "titles:on"); return len([1 for p in glob.glob(os.path.join(ON, "*")) if p.lower().endswith(EXT)]), 0
    if choice == "My playlist":                                   # played straight from its own folder (the menu shuffles it)
        n = len(playlist())
        if n and save:
            try: open(SAVED, "w").write(choice + "\n")
            except OSError: pass
        return n, 0
    os.makedirs(OFF, exist_ok=True); os.makedirs(ON, exist_ok=True)
    all_ = songs(); keep = set(selection(choice, all_))
    moved = 0
    for s, p in all_.items():
        dest = os.path.join(ON if s in keep else OFF, os.path.basename(p))
        if os.path.abspath(p) != os.path.abspath(dest): shutil.move(p, dest); moved += 1
    if save:
        try: open(SAVED, "w").write(choice + "\n")
        except OSError: pass
    return len(keep), moved


def current():
    try: return open(SAVED).read().strip() or "Everything"
    except OSError: return "Everything"


# ------------------------------------------------------------------ preview (plays a few seconds, if a player exists)
PLAYERS = [["mpv", "--no-video", "--really-quiet", "--start=8", "--length=14"],
           ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-ss", "8", "-t", "14"],
           ["ogg123", "-q", "-k", "8", "-K", "22"], ["mpg123", "-q", "-k", "300", "-n", "500"]]
_prev = None


def player():
    for p in PLAYERS:
        if shutil.which(p[0]): return p
    return None


def preview(path):
    global _prev
    stop_preview()
    p = player()
    if not p or not path: return False
    if p[0] == "mpg123" and not path.lower().endswith(".mp3"): return False
    if p[0] == "ogg123" and not path.lower().endswith(".ogg"): return False
    try: _prev = subprocess.Popen(p + [path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError: return False
    return True


def stop_preview():
    global _prev
    if _prev and _prev.poll() is None:
        try: os.killpg(_prev.pid, signal.SIGTERM)
        except OSError: pass
    _prev = None


# ------------------------------------------------------------------ controller
EV_KEY, EV_ABS = 1, 3
FMT = "llHHi"; SZ = struct.calcsize(FMT)


def keymap():
    km = {0x13b: "OK", 0x13a: "BACK", 0x220: "UP", 0x221: "DOWN", 0x222: "LEFT", 0x223: "RIGHT"}  # START/SELECT always work
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import padmap
        m = padmap.mapping()
    except Exception:
        m = {}
    if m:
        km[m["a"]] = "OK"; km[m["b"]] = "BACK"
        if "x" in m: km[m["x"]] = "PLAY"
        if "y" in m: km[m["y"]] = "PLAY"
        for d in ("up", "down", "left", "right"):
            if d in m: km[m[d]] = d.upper()
        if "start" in m: km[m["start"]] = "OK"
        if "select" in m: km[m["select"]] = "BACK"
    return km, bool(m)


def devices():
    out = []
    for p in sorted(glob.glob("/dev/input/event*")):
        try: out.append(os.open(p, os.O_RDONLY | os.O_NONBLOCK))
        except OSError: pass
    return out


def read_button(devs, km, timeout):
    r, _, _ = select.select(devs, [], [], timeout)
    for fd in r:
        try: data = os.read(fd, SZ * 64)
        except OSError: continue
        for i in range(0, len(data) - SZ + 1, SZ):
            _, _, typ, code, val = struct.unpack(FMT, data[i:i + SZ])
            if typ == EV_KEY and val == 1 and code in km: return km[code]
            if typ == EV_ABS and code in (16, 17) and val:          # d-pad reported as a hat (sticks are ignored: no drift)
                return {(17, -1): "UP", (17, 1): "DOWN", (16, -1): "LEFT", (16, 1): "RIGHT"}[(code, 1 if val > 0 else -1)]
    return None


# ------------------------------------------------------------------ drawing (80 x 30 text screen, 640x480)
W, H = 80, 30
STYLE_COL = {"Chiptune": "32", "Synthwave": "35", "Lo-fi": "33", "Ambient": "36", "Jazz": "34", "Tropical": "92", "Funk": "33", "Bossa Nova": "32", "Zen Garden": "36", "Desert": "93", "Celtic": "92", "Western": "33", "Surf Rock": "96", "Drum and Bass": "95", "Reggae": "92", "Baroque Arcade": "94", "Spooky Waltz": "35", "Vaporwave": "95"}
ESC = "\033["


def at(r, c): return "%s%d;%dH" % (ESC, r, c)


def cut(t, n): return t if len(t) <= n else t[:n - 1] + "~"


def frame(title, sub):
    w = sys.stdout.write
    w(ESC + "?25l" + ESC + "0m" + ESC + "2J")
    w(at(1, 1) + ESC + "30;46m" + " " * W)                                       # title bar
    w(at(1, 3) + ESC + "1;30;46m" + title + ESC + "0;30;46m")
    w(at(1, W - len(sub) - 1) + sub + ESC + "0m")
    w(at(H, 1) + ESC + "0;2m" + "-" * W + ESC + "0m")


def hints(mapped):
    # coloured like the R36S buttons: A red, B yellow, X blue
    a = ESC + "1;31mA" + ESC + "0m" if mapped else ESC + "1;31mA" + ESC + "0m/START"
    b = ESC + "1;33mB" + ESC + "0m" if mapped else ESC + "1;33mB" + ESC + "0m/SELECT"
    x = ESC + "1;34mX" + ESC + "0m"
    return "  %s choose    %s listen    %s back    %sUp/Down move  Left/Right jump%s" % (a, x, b, ESC + "2m", ESC + "0m")


def songs_in(choice_idx, all_):
    if choice_idx < len(PRESETS) and PRESETS[choice_idx][0] == "My playlist": return sorted(playlist())
    f = PRESETS[choice_idx][2] if choice_idx < len(PRESETS) else None
    return sorted([s for s in all_ if f(s)]) if f else []


def style_tag(song):
    for k, v in STYLES.items():
        if song in v: return k
    return "Yours"


def draw(level, rows, sel, cur_name, note, mapped, all_, shown):
    w = sys.stdout.write
    frame("MENU MUSIC" if level == "main" else "MENU MUSIC  >  ONE SONG", "now: " + cut(cur_name, 30))
    # left: the list
    vis = H - 6; top = max(0, min(sel - vis // 2, len(rows) - vis))
    for i in range(top, min(len(rows), top + vis)):
        name, sub, active = rows[i]
        r = 3 + i - top
        dot = ESC + "1;32m*" + ESC + "0m" if active else " "
        if i == sel:
            w(at(r, 2) + dot + " " + ESC + "1;30;46m " + cut(name, 30).ljust(31) + ESC + "0m")
        else:
            col = STYLE_COL.get(name, "0") if level == "main" else STYLE_COL.get(style_tag(name), "0")
            w(at(r, 2) + dot + "  " + ESC + col + "m" + cut(name, 30) + ESC + "0m")
    if top > 0: w(at(2, 6) + ESC + "2m^ more" + ESC + "0m")
    if top + vis < len(rows): w(at(3 + vis, 6) + ESC + "2mv more" + ESC + "0m")
    # right: details of the highlighted choice (only if the text screen is wide enough)
    if W < 70:
        if note: w(at(H - 2, 2) + ESC + "1;36m" + cut(note, W - 3) + ESC + "0m")
        w(at(H - 1, 1) + cut("  A choose  X listen  B back", W)); sys.stdout.flush(); return
    x = 39
    for r in range(3, H - 1): w(at(r, x - 2) + ESC + "2m|" + ESC + "0m")
    name, sub, _ = rows[sel]
    import textwrap
    desc, _, count = sub.partition("  -  ")
    w(at(3, x) + ESC + "1;37m" + cut(name, W - x) + ESC + "0m")
    lines = textwrap.wrap(desc, W - x - 1)[:2]
    for j, ln in enumerate(lines): w(at(4 + j, x) + ESC + "36m" + ln + ESC + "0m")
    y = 5 + len(lines)
    if level == "main" and sel < len(PRESETS) and PRESETS[sel][2]:
        lst = songs_in(sel, all_)
        w(at(y, x) + ESC + "2m" + (count or "%d songs" % len(lst)) + ":" + ESC + "0m")
        room = max(1, H - y - 5)
        for j, s in enumerate(lst[:room]):
            tag = style_tag(s)
            w(at(y + 1 + j, x) + ESC + STYLE_COL.get(tag, "37") + "m" + "o " + ESC + "0m" + cut(s, 22).ljust(23) + ESC + "2m" + tag + ESC + "0m")
        if len(lst) > room: w(at(y + 1 + room, x) + ESC + "2m+ %d more" % (len(lst) - room) + ESC + "0m")
    elif level == "main" and sel < len(PRESETS):
        w(at(y, x) + "Opens a list of every song." + at(y + 1, x) + "The one you pick plays on repeat,")
        w(at(y + 2, x) + "looping with no gap.")
    elif level == "main":
        w(at(y + 1, x) + "Now: " + ESC + "1m" + ("shown" if shown else "hidden") + ESC + "0m   (A switches it)")
    else:
        tag = style_tag(name)
        w(at(y, x) + "Plays on repeat, looping with no gap.")
    if note: w(at(H - 2, x) + ESC + "1;36m" + cut(note, W - x) + ESC + "0m")
    w(at(H - 1, 1) + hints(mapped))
    sys.stdout.flush()


def pick():
    global W, H
    try:
        sz = os.get_terminal_size(sys.stdout.fileno()); W, H = max(40, min(sz.columns, 120)), max(16, min(sz.lines, 50))
    except OSError:
        pass
    devs = devices()
    if not devs: return 1
    km, mapped = keymap()
    all_ = songs(); cur = current()
    cur_name = cur[5:] if cur.startswith("song:") else cur
    style_of = {t: k for k, v in STYLES.items() for t in v}
    def count(f): return len([x for x in all_ if f(x)]) if f else len(all_)
    num = lambda n, f: len(playlist()) if n == "My playlist" else count(f)
    main = [(n, (s + "  -  %d song%s" % (num(n, f), "" if num(n, f) == 1 else "s")) if f else s, n == cur) for n, s, f in PRESETS]
    
    shown = titles_shown()
    main.append(("Song names: " + ("shown" if shown else "hidden"), "a small pop-up names each song as it starts", False))
    sel = next((i for i, r in enumerate(main) if r[0] == cur), 0)
    level, note, last = "main", "", time.time()
    song_rows = [(s, style_of.get(s, "your own song"), cur == "song:" + s) for s in sorted(all_)]
    try:
        while True:
            rows = main if level == "main" else song_rows
            left = 90 - int(time.time() - last)
            if left <= 0: break
            draw(level, rows, sel, cur_name, note or ("closing in %ds" % left if left <= 15 else ""), mapped, all_, shown)
            btn = read_button(devs, km, 1.0)
            if not btn: continue
            last = time.time(); note = ""
            if btn == "UP": sel = (sel - 1) % len(rows)
            elif btn == "DOWN": sel = (sel + 1) % len(rows)
            elif btn == "LEFT": sel = max(0, sel - 6)
            elif btn == "RIGHT": sel = min(len(rows) - 1, sel + 6)
            elif btn == "PLAY":
                if level == "songs": target = all_.get(rows[sel][0])
                elif sel >= len(PRESETS): target = None
                elif PRESETS[sel][0] == "My playlist": pl_ = playlist(); target = pl_[sorted(pl_)[int(time.time()) % len(pl_)]] if pl_ else None
                else:
                    f = PRESETS[sel][2]
                    picks = [s for s in sorted(all_) if f and f(s)] or sorted(all_)
                    target = all_.get(picks[int(time.time()) % len(picks)]) if picks else None
                note = "listening: %s   (X: another)" % os.path.splitext(os.path.basename(target or ""))[0] \
                    if preview(target) else "can't preview here - choose it to hear it"
            elif btn == "BACK":
                stop_preview()
                if level == "songs": level = "main"; sel = len(PRESETS) - 1
                else: break
            elif btn == "OK":
                stop_preview()
                if level == "main" and sel == len(main) - 1:          # the song-names switch
                    choice = "titles:" + ("off" if shown else "on")
                    open(CHOICE, "w").write(choice)
                    return 0
                if level == "main" and PRESETS[sel][2] is None:
                    if not song_rows: note = "no songs found"; continue
                    level = "songs"; sel = next((i for i, r in enumerate(song_rows) if r[2]), 0); continue
                choice = main[sel][0] if level == "main" else "song:" + song_rows[sel][0]
                if choice == "My playlist" and not playlist(): note = "put mp3 or ogg files in My Playlist first"; continue
                n = len(selection(choice, all_))
                open(CHOICE, "w").write(choice)
                frame("MENU MUSIC", "")
                sys.stdout.write(at(12, 6) + ESC + "1;37m" + choice.replace("song:", "") + ESC + "0m" +
                                 at(14, 6) + ESC + "36m%d song%s  -  the menu restarts with it in a moment...%s" % (n, "" if n == 1 else "s", ESC + "0m"))
                sys.stdout.flush(); time.sleep(1.2)
                return 0
    finally:
        stop_preview()
        sys.stdout.write("\033[H\033[2J\033[?25h"); sys.stdout.flush()
        for fd in devs:
            try: os.close(fd)
            except OSError: pass
    return 2


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "pick"
    if cmd == "pick": sys.exit(pick())
    if cmd == "set" and len(sys.argv) > 2: apply(sys.argv[2])          # from the Menu Music page
    if cmd == "apply":
        ch = open(CHOICE).read().strip() if os.path.exists(CHOICE) else (sys.argv[2] if len(sys.argv) > 2 else current())
        n, _ = apply(ch)
        if ch.startswith("titles:"): print("  Song names when a song starts: %s" % ("shown" if ch == "titles:on" else "hidden"))
        else: print("  Menu music: %s  (%d song%s)" % (ch.replace("song:", ""), n, "" if n == 1 else "s"))
        try: os.remove(CHOICE)
        except OSError: pass
    if cmd == "boot":
        ch = current()
        if ch in AUTO: apply(ch, save=False)
