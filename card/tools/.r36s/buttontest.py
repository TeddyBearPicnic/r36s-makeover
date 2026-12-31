#!/usr/bin/env python3
"""Button Tester: shows every button and stick of the R36S as you press it (reads the controller directly).
Hold START + SELECT for a second, or leave it alone for 20 seconds, to go back to the menu."""
import os, sys, struct, select, time, glob

EV_KEY, EV_ABS = 1, 3
FMT = "llHHi"; SZ = struct.calcsize(FMT)
NAMES = {0x130: "A", 0x131: "B", 0x133: "X", 0x134: "Y", 0x136: "L1", 0x137: "R1", 0x138: "L2", 0x139: "R2",
         0x13a: "SELECT", 0x13b: "START", 0x13c: "MODE", 0x13d: "L3", 0x13e: "R3", 0x220: "UP", 0x221: "DOWN",
         0x222: "LEFT", 0x223: "RIGHT", 0x2c0: "FN", 0x2c1: "L3", 0x2c2: "R3", 0x2c3: "FN", 0x72: "VOL -", 0x73: "VOL +", 0x74: "POWER"}
ORDER = ["UP", "DOWN", "LEFT", "RIGHT", "A", "B", "X", "Y", "L1", "R1", "L2", "R2", "L3", "R3", "SELECT", "START", "FN", "VOL -", "VOL +"]
try:  # real A/B/X/Y for this handheld (from the menu's controller config)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import padmap
    for _nm, _code in padmap.mapping().items():
        if _nm in ("a", "b", "x", "y", "l1", "r1", "l2", "r2", "start", "select", "l3", "r3"):
            NAMES[_code] = {"l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "l3": "L3", "r3": "R3"}.get(_nm, _nm.upper())
except Exception:
    pass
AXES = {0: "LX", 1: "LY", 3: "RX", 4: "RY", 2: "RX", 5: "RY", 16: "HATX", 17: "HATY"}


def devices():
    out = []
    for p in sorted(glob.glob("/dev/input/event*")):
        try: name = open("/sys/class/input/%s/device/name" % os.path.basename(p)).read().strip()
        except OSError: name = ""
        try: out.append((os.open(p, os.O_RDONLY | os.O_NONBLOCK), name))
        except OSError: pass
    return out


def draw(seen, held, axes, name):
    w = sys.stdout.write
    w("\033[?25l\033[H\033[2J\033[30;46m%s\033[1;3H\033[1;30;46mBUTTON TESTER\033[0;30;46m   %s\033[0m\n\n\n" % (" " * 80, name[:40]))
    row = "  "
    for i, b in enumerate(ORDER):
        if b in held: cell = "\033[30;47m %-6s\033[0m" % b
        elif b in seen: cell = "\033[32m %-6s\033[0m" % (b + "*")
        else: cell = "\033[2m %-6s\033[0m" % b
        row += cell + " "
        if i % 6 == 5: w(row + "\n\n"); row = "  "
    w(row + "\n\n")
    for k in ("LX", "LY", "RX", "RY"):
        v = axes.get(k)
        if v is None: continue
        bar = int((v + 1) * 10); w("  %s [%s|%s]\n" % (k, "#" * min(bar, 20), " " * max(0, 20 - bar)))
    w("\n  \033[32m*\033[0m\033[2m = works      press a button: it lights up      hold \033[0mSTART + SELECT\033[2m to leave\033[0m\n")
    sys.stdout.flush()


def main(limit=20.0):
    devs = devices()
    if not devs: print("  No controller found."); return 1
    names = " / ".join(n for _, n in devs if n and "gpio" not in n.lower())[:40]
    seen, held, axes, rng = set(), set(), {}, {}
    last = time.time(); both = None
    draw(seen, held, axes, names)
    while time.time() - last < limit:
        r, _, _ = select.select([d for d, _ in devs], [], [], 0.25)
        changed = False
        for fd in r:
            try: data = os.read(fd, SZ * 64)
            except OSError: continue
            for i in range(0, len(data) - SZ + 1, SZ):
                _, _, typ, code, val = struct.unpack(FMT, data[i:i + SZ])
                if typ == EV_KEY and code in NAMES:
                    b = NAMES[code]; last = time.time(); changed = True
                    if val: held.add(b); seen.add(b)
                    else: held.discard(b)
                elif typ == EV_ABS and code in AXES:
                    k = AXES[code]
                    if k.startswith("HAT"):
                        d = {("HATX", -1): "LEFT", ("HATX", 1): "RIGHT", ("HATY", -1): "UP", ("HATY", 1): "DOWN"}
                        for s in (-1, 1): held.discard(d[(k, s)])
                        if val: held.add(d[(k, 1 if val > 0 else -1)]); seen.add(d[(k, 1 if val > 0 else -1)])
                    else:
                        lo, hi = rng.get(k, (min(val, -1), max(val, 1))); lo, hi = min(lo, val), max(hi, val); rng[k] = (lo, hi)
                        axes[k] = (2.0 * (val - lo) / max(1, hi - lo)) - 1.0
                        if abs(axes[k]) > 0.6: seen.add("STICK " + k)
                    last = time.time(); changed = True
        if "START" in held and "SELECT" in held:
            both = both or time.time()
            if time.time() - both > 1.0: break
        else: both = None
        if changed: draw(seen, held, axes, names)
    sys.stdout.write("\033[H\033[2J"); sys.stdout.flush()
    for fd, _ in devs: os.close(fd)
    return 0


if __name__ == "__main__":
    sys.exit(main(float(sys.argv[1]) if len(sys.argv) > 1 else 20.0))
