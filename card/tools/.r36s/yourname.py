#!/usr/bin/env python3
"""Type a name with the D-pad. It is saved in tools/your-name.txt and used for the hello and the goodbye."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import musicpick as mp
from musicpick import at, ESC
PAGES = [("ABC", ["ABCDEFGHIJ", "KLMNOPQRST", "UVWXYZ'-.!"]), ("abc", ["abcdefghij", "klmnopqrst", "uvwxyz'-.!"]), ("123", ["1234567890", "&+*#@%$=/?", "()<>:;,_~^"]), ("ÀÉÑ", ["ÀÁÂÃÄÅÆÇÈÉ", "ÊËÌÍÎÏÑÒÓÔ", "ÕÖØÙÚÛÜÝŁŠ"]), ("àéñ", ["àáâãäåæçèé", "êëìíîïñòóô", "õöøùúûüýłš"])]
MAX = 16


def keys():
    import padmap
    m = padmap.mapping(); km = {0x220: "UP", 0x221: "DOWN", 0x222: "LEFT", 0x223: "RIGHT", m.get("start", 0x2c1): "DONE", m.get("select", 0x2c0): "QUIT"}
    for k, v in (("a", "ADD"), ("b", "DEL"), ("x", "SPACE"), ("y", "PAGE"), ("up", "UP"), ("down", "DOWN"), ("left", "LEFT"), ("right", "RIGHT")):
        if k in m: km[m[k]] = v
    if "a" not in m: km.update({0x131: "ADD", 0x130: "DEL", 0x133: "SPACE", 0x134: "PAGE"})
    return km


def draw(s, page, r, c):
    w = sys.stdout.write; mp.frame("YOUR NAME", "for the hello and the goodbye"); left = max(2, (mp.W - 60) // 2)
    shown = s + ("_" if len(s) < MAX else ""); w(at(5, max(2, (mp.W - len(shown) - 3) // 2)) + "Hi " + ESC + "1;36m" + shown + ESC + "0m")
    for i, row in enumerate(PAGES[page][1]):
        for j, ch in enumerate(row):
            here = (i, j) == (r, c); w(at(10 + i * 3, left + j * 6) + (ESC + "1;30;46m" if here else "") + "  %s  " % ch + ESC + "0m")
    w(at(20, left) + "  ".join((ESC + "1;36m[%s]" % n + ESC + "0m") if k == page else n for k, (n, _) in enumerate(PAGES)))
    w(at(mp.H - 4, left) + "A add    B delete    X space    Y other letters"); w(at(mp.H - 2, left) + "START save    SELECT leave it as it was"); sys.stdout.flush()


def edit(s, devs, km, idle=120):
    """The new name, or None"""
    page, r, c, last = (0 if not s or s[-1] == " " else 1), 0, 0, time.time()
    while time.time() - last < idle:
        draw(s, page, r, c); b = mp.read_button(devs, km, 2.0)
        while b is None and time.time() - last < idle: b = mp.read_button(devs, km, 2.0)
        if b is None: break
        last = time.time(); rows = PAGES[page][1]
        if b == "UP": r = (r - 1) % 3
        elif b == "DOWN": r = (r + 1) % 3
        elif b == "LEFT": c = (c - 1) % 10
        elif b == "RIGHT": c = (c + 1) % 10
        elif b == "PAGE": page = (page + 1) % len(PAGES)
        elif b == "ADD" and len(s) < MAX:
            s += rows[r][c]
            if page == 0: page = 1                       # a capital first, then small letters
        elif b == "SPACE" and s and s[-1] != " " and len(s) < MAX: s += " "; page = 0
        elif b == "DEL": s = s[:-1]; page = 0 if not s or s[-1] == " " else page
        elif b == "DONE": return s.strip()
        elif b == "QUIT": return None
    return None


if __name__ == "__main__":
    import hello
    try: z = os.get_terminal_size(sys.stdout.fileno()); mp.W, mp.H = max(62, min(z.columns, 120)), max(26, min(z.lines, 50))
    except OSError: pass
    devs = mp.devices(); new = edit(hello.name(), devs, keys()) if devs else None
    if new is None: sys.exit(1)
    f = os.path.join("/roms/tools" if os.path.isdir("/roms/tools") else "/roms2/tools", "your-name.txt")
    with open(f, "w", encoding="utf-8") as o: o.write(new + "\n")
