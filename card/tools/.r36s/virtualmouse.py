#!/usr/bin/env python3
"""Turns the R36S sticks and D-pad into a mouse for games that only understand a mouse or a light gun (Mario Paint, Super Scope 6, Duck Hunt).
Started by play.py as root, before the game; stops when the job file disappears.
  left stick  move          D-pad       move, slowly at first
  right stick move slowly   A or R1     left click / shoot      B or L1   right click"""
import os, sys, json, time, struct, fcntl, select, math, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FMT = "llHHi"; SZ = struct.calcsize(FMT)
EV_SYN, EV_KEY, EV_REL, EV_ABS = 0, 1, 2, 3
BTN_LEFT, BTN_RIGHT = 0x110, 0x111
SET_EV, SET_KEY, SET_REL, CREATE, DESTROY = 0x40045564, 0x40045565, 0x40045566, 0x5501, 0x5502
NAME = "R36S stick mouse"


def make():
    """A mouse that exists only while the game runs."""
    if not os.path.exists("/dev/uinput") and not os.path.exists("/dev/input/uinput"):
        import subprocess; subprocess.call(["modprobe", "uinput"], stderr=subprocess.DEVNULL); time.sleep(0.3)
    fd = os.open("/dev/uinput" if os.path.exists("/dev/uinput") else "/dev/input/uinput", os.O_WRONLY | os.O_NONBLOCK)
    for e in (EV_KEY, EV_REL): fcntl.ioctl(fd, SET_EV, e)
    for b in (BTN_LEFT, BTN_RIGHT, 0x112): fcntl.ioctl(fd, SET_KEY, b)
    for r in (0, 1, 8): fcntl.ioctl(fd, SET_REL, r)
    os.write(fd, struct.pack("80sHHHHI", NAME.encode(), 3, 0x1209, 0x3635, 1, 0) + b"\0" * 1024)
    fcntl.ioctl(fd, CREATE); return fd


def node():
    for p in glob.glob("/sys/class/input/event*/device/name"):
        try:
            if open(p).read().strip() == NAME: return "/dev/input/" + p.split("/")[4]
        except OSError: pass
    return ""


def curve(v, dead=0.16):
    """Small pushes are precise, full pushes are quick."""
    a = abs(v)
    return 0.0 if a < dead else math.copysign(((a - dead) / (1 - dead)) ** 1.9, v)


class Mover:
    """Sticks and D-pad in, whole mouse steps out."""
    def __init__(self, speed=1.0): self.fast, self.rx, self.ry, self.since = 250.0 * speed, 0.0, 0.0, 0.0

    def step(self, left, right, pad, dt):
        n = math.hypot(*left)
        k = curve(n) / n * self.fast if n else 0; x, y = left[0] * k, left[1] * k
        n = math.hypot(*right); k = curve(n) / n * self.fast * 0.3 if n else 0; x += right[0] * k; y += right[1] * k
        if pad[0] or pad[1]:
            self.since += dt; v = min(self.fast * 0.8, 38 + 190 * max(0.0, self.since - 0.18)); d = 0.7071 if pad[0] and pad[1] else 1
            x += pad[0] * v * d; y += pad[1] * v * d
        else: self.since = 0.0
        self.rx += x * dt; self.ry += y * dt; mx, my = int(self.rx), int(self.ry); self.rx -= mx; self.ry -= my
        return mx, my


def axis(fd, code):
    """(lowest, highest) of a stick, or None if there is no such stick"""
    try:
        b = bytearray(24); fcntl.ioctl(fd, 0x80184540 + code, b); _, lo, hi, _, _, _ = struct.unpack("6i", b)
        return (lo, hi) if hi > lo else None
    except OSError: return None


def main():
    import padmap, padhelper
    job = json.load(open(sys.argv[1])); alive = lambda: os.path.exists(sys.argv[1])
    out = make(); t = time.time(); n = ""
    while not n and time.time() - t < 2: time.sleep(0.05); n = node()
    if n:                                                         # the game does not run as root: let it read the mouse
        time.sleep(0.25)
        try: os.chmod(n, 0o666)
        except OSError: pass
    open(sys.argv[1] + ".ready", "w").write(n); print("mouse", n)
    g = padmap.gamepad_event()
    if not g: print("no controller found"); return
    ev, name, caps = g; c = padhelper.codes(caps, padmap.mapping()); rev = {v: k for k, v in c.items()}; print("pad", name, {k: hex(v) for k, v in c.items()})
    fd = os.open("/dev/input/" + ev, os.O_RDONLY | os.O_NONBLOCK)
    ax = {a: axis(fd, a) for a in (0, 1, 2, 5, 3, 4)}; two = (2, 5) if ax[2] and ax[5] else (3, 4); print("sticks", ax)
    pos, held, mv, was = {}, set(), Mover(float(job.get("speed", 1))), time.time()

    def put(*evs): os.write(out, b"".join(struct.pack(FMT, 0, 0, *e) for e in list(evs) + [(EV_SYN, 0, 0)]))
    clicks = {"a": BTN_LEFT, "r1": BTN_LEFT, "b": BTN_RIGHT, "l1": BTN_RIGHT}; down = {BTN_LEFT: 0, BTN_RIGHT: 0}
    while alive():
        busy = held or any(abs(v) > 0.1 for v in pos.values())
        r, _, _ = select.select([fd], [], [], 0.008 if busy else 0.25)
        if r:
            try: data = os.read(fd, SZ * 64)
            except BlockingIOError: data = b""
            for i in range(0, len(data) - SZ + 1, SZ):
                _, _, ty, code, v = struct.unpack(FMT, data[i:i + SZ])
                if ty == EV_KEY and code in rev:
                    k = rev[code]; (held.add if v else held.discard)(k)
                    if k in clicks and v in (0, 1):
                        b = clicks[k]; now = int(any(clicks.get(h) == b for h in held))
                        if now != down[b]: down[b] = now; put((EV_KEY, b, now))
                elif ty == EV_ABS and code in (16, 17):
                    lo, hi = ("left", "right") if code == 16 else ("up", "down"); held -= {lo, hi}
                    if v: held.add(lo if v < 0 else hi)
                elif ty == EV_ABS and ax.get(code): lo, hi = ax[code]; pos[code] = max(-1.0, min(1.0, (v - (lo + hi) / 2) / ((hi - lo) / 2)))
        now = time.time(); dt = min(0.05, now - was)
        if dt < 0.007: continue
        was = now; f = lambda a: pos.get(a, 0.0)
        mx, my = mv.step((f(0), f(1)), (f(two[0]), f(two[1])), (("right" in held) - ("left" in held), ("down" in held) - ("up" in held)), dt)
        if mx or my: put((EV_REL, 0, mx), (EV_REL, 1, my))
    fcntl.ioctl(out, DESTROY)


if __name__ == "__main__":
    main()
