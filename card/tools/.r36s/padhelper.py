#!/usr/bin/env python3
"""Runs beside a game (started by play.py). Watches the buttons and
  - auto-fire: hold R2 and the chosen button is pressed again and again
  - combos: R2 does the move facing right, L2 facing left
  - zoom: click the right stick to zoom in and out
  - quick swap: click both sticks together to jump to the other game
It adds button presses to the handheld's own controller, so every emulator understands them."""
import os, sys, json, time, struct, select, socket
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FMT = "llHHi"; SZ = struct.calcsize(FMT)
EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
ALIAS = {"a": ["a"], "b": ["b"], "x": ["x"], "y": ["y"], "l1": ["l1", "leftshoulder", "pageup", "l"], "r1": ["r1", "rightshoulder", "pagedown", "r"], "l2": ["l2", "lefttrigger"], "r2": ["r2", "righttrigger"],
         "l3": ["l3", "leftthumb"], "r3": ["r3", "rightthumb"], "up": ["up"], "down": ["down"], "left": ["left"], "right": ["right"]}
FALLBACK = {"a": [0x130], "b": [0x131], "x": [0x133], "y": [0x134], "l1": [0x136], "r1": [0x137], "l2": [0x138], "r2": [0x139], "l3": [0x13d, 0x2c1], "r3": [0x13e, 0x2c2], "up": [0x220], "down": [0x221], "left": [0x222], "right": [0x223]}
D, F, B, U = "down", "fwd", "back", "up"
MOVES = {  # (name, steps); every step is held for a moment, the button comes with the last one
    "fireball": ("Fireball", [[D], [D, F], [F]]), "uppercut": ("Rising uppercut", [[F], [D], [D, F]]), "spin": ("Spin kick", [[D], [D, B], [B]]),
    "half": ("Half circle", [[B], [D, B], [D], [D, F], [F]]), "dash": ("Dash attack", [[F], [], [F]]), "super": ("Super", [[D], [D, F], [F], [D], [D, F], [F]]), "slam": ("Full circle throw", [[F], [D, F], [D], [D, B], [B], [U, B], [U]])}


def codes(caps, mp):
    out = {}
    for k in ALIAS:
        c = next((mp[a] for a in ALIAS[k] if a in mp), None)
        if c is None: c = next((x for x in FALLBACK[k] if x in caps), None)
        if c is not None: out[k] = c
    return out


class Pad:
    def __init__(self, rfd, wfd, c, hat):
        self.rfd, self.wfd, self.c, self.hat, self.held, self.dirs = rfd, wfd, c, hat, set(), set()

    def put(self, *evs):
        t = time.time(); s, u = int(t), int(t % 1 * 1e6)
        os.write(self.wfd, b"".join(struct.pack(FMT, s, u, *e) for e in list(evs) + [(EV_SYN, 0, 0)]))

    def key(self, k, v): self.put((EV_KEY, self.c[k], v))

    def aim(self, dirs):
        """Point the D-pad at these directions (and nowhere else)."""
        dirs = set(dirs); ev = []
        if self.hat:
            ev = [(EV_ABS, 16, ("right" in dirs) - ("left" in dirs)), (EV_ABS, 17, ("down" in dirs) - ("up" in dirs))]
        else:
            for d in ("up", "down", "left", "right"):
                if (d in dirs) != (d in self.dirs) or not dirs: ev.append((EV_KEY, self.c[d], int(d in dirs)))
        self.dirs = dirs
        if ev: self.put(*ev)

    def read(self, wait):
        """[(button, pressed)] since last time"""
        r, _, _ = select.select([self.rfd], [], [], wait); out = []
        if not r: return out
        try: data = os.read(self.rfd, SZ * 64)
        except (BlockingIOError, OSError): return out
        rev = {v: k for k, v in self.c.items()}
        for i in range(0, len(data) - SZ + 1, SZ):
            _, _, t, code, v = struct.unpack(FMT, data[i:i + SZ])
            if t == EV_KEY and code in rev and v in (0, 1):
                k = rev[code]; (self.held.add if v else self.held.discard)(k); out.append((k, bool(v)))
        return out


def ra(cmd):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.sendto((cmd + "\n").encode(), ("127.0.0.1", 55355)); s.close()


def combo(pad, name, right, btn, step=0.05):
    way = {"fwd": "right" if right else "left", "back": "left" if right else "right"}; steps = MOVES[name][1]
    pad.aim([]); time.sleep(0.02)
    for i, st in enumerate(steps):
        pad.aim([way.get(d, d) for d in st])
        if i == len(steps) - 1: time.sleep(0.017); pad.key(btn, 1)
        time.sleep(step)
    pad.key(btn, 0); pad.aim([])


def loop(pad, job, alive):
    fire, mv = job.get("fire"), job.get("combo"); btn = job.get("cbtn") or "y"; firing = False; on = 0; nxt = 0; zoomed = True
    while alive():
        for k, down in pad.read(0.012 if firing else 0.25):
            if mv in MOVES and down and k in ("l2", "r2"): combo(pad, mv, k == "r2", btn)
            elif fire and k == "r2":
                firing = down; nxt = 0
                if not down and on: pad.key(fire, 0); on = 0
            if job.get("zoom") and down and k == "r3" and "l3" not in pad.held:
                zoomed = not zoomed; ra("SET_SHADER " + job["shader_zoom" if zoomed else "shader_plain"])
            if job.get("swap") and down and {"l3", "r3"} <= pad.held: open(job["swap"], "w").write("1")
        if firing and time.time() >= nxt: on ^= 1; pad.key(fire, on); nxt = time.time() + 0.033      # about 15 presses a second
    if on: pad.key(fire, 0)


def main():
    import padmap
    job = json.load(open(sys.argv[1])); g = padmap.gamepad_event()
    if not g: print("no controller found"); return
    ev, name, caps = g; c = codes(caps, padmap.mapping()); print("pad", name, {k: hex(v) for k, v in c.items()})
    fd = os.open("/dev/input/" + ev, os.O_RDWR | os.O_NONBLOCK)
    pad = Pad(fd, fd, c, not all(d in c and c[d] in caps for d in ("up", "down", "left", "right")))
    loop(pad, job, lambda: os.path.exists(sys.argv[1]))


if __name__ == "__main__":
    main()
