"""Screens and buttons for Sync Saves on the R36S (text screen, 640x480)."""
import glob, os, select, struct, sys, textwrap, time

ESC = "\033["; FMT = "llHHi"; SZ = struct.calcsize(FMT)
COL = {"ok": "32", "warn": "33", "game": "1;37", "ach": "36", "new": "1;35", "next": "1;33", "": "0"}


class Screen(object):
    def __init__(self):
        try: s = os.get_terminal_size(sys.stdout.fileno()); self.W, self.H = max(40, min(s.columns, 120)), max(16, min(s.lines, 50))
        except OSError: self.W, self.H = 80, 30
        self.km = {0x130: "B", 0x131: "A", 0x13b: "B", 0x220: "UP", 0x221: "DOWN", 0x222: "LEFT", 0x223: "RIGHT"}
        for d in ("/roms/tools/.r36s", "/roms2/tools/.r36s", "/usr/local/lib/r36s"):
            if os.path.isfile(d + "/padmap.py"):
                sys.path.append(d)
                try:
                    import padmap
                    for k, c in padmap.mapping().items():
                        if k in ("a", "b", "up", "down", "left", "right"): self.km[c] = k.upper()
                        elif k == "start": self.km[c] = "A"
                except Exception: pass
                break
        self.devs = []
        for p in sorted(glob.glob("/dev/input/event*")):
            try: self.devs.append(os.open(p, os.O_RDONLY | os.O_NONBLOCK))
            except OSError: pass
        self._drain()

    def close(self):
        self._w(ESC + "0m" + ESC + "2J" + ESC + "H" + ESC + "?25h")
        for d in self.devs:
            try: os.close(d)
            except OSError: pass

    def _w(self, t): sys.stdout.write(t); sys.stdout.flush()

    def _drain(self):
        while self.button(0): pass

    def button(self, timeout):
        if not self.devs: time.sleep(timeout); return None
        for fd in select.select(self.devs, [], [], timeout)[0]:
            try: data = os.read(fd, SZ * 64)
            except OSError: continue
            for i in range(0, len(data) - SZ + 1, SZ):
                _, _, typ, code, val = struct.unpack(FMT, data[i:i + SZ])
                if typ == 1 and val == 1 and code in self.km: return self.km[code]
                if typ == 3 and code in (16, 17) and val: return {(17, -1): "UP", (17, 1): "DOWN", (16, -1): "LEFT", (16, 1): "RIGHT"}[(code, 1 if val > 0 else -1)]
        return None

    def draw(self, title, rows, foot):
        o = [ESC + "?25l" + ESC + "0m" + ESC + "2J" + ESC + "1;1H" + ESC + "1;30;46m" + ("  " + title).ljust(self.W)[:self.W] + ESC + "0m"]
        for i, (c, t) in enumerate(rows[:self.H - 4]): o.append("%s%d;3H%s%sm%s%s0m" % (ESC, i + 3, ESC, c, t[:self.W - 4], ESC))
        o.append("%s%d;3H%s%s0m" % (ESC, self.H, foot, ESC)); self._w("".join(o))

    def wrap(self, lines):
        out = []
        for k, t in lines:
            if k == "game" and out and not t.startswith("["): out.append(("0", ""))
            pad = len(t) - len(t.lstrip()) if t.startswith("    ") else 0 if k == "game" else 2
            for p in textwrap.wrap(t.strip(), self.W - 6 - pad) or [""]: out.append((COL.get(k, "0"), " " * pad + p))
        return out

    def menu(self, title, options, about=""):
        n = 0; top = [("0", x) for x in textwrap.wrap(about, self.W - 6)] + [("0", "")]
        while True:
            self.draw(title, top + [("30;47" if i == n else "0", "  %s  " % o) for i, o in enumerate(options)], "A choose    B back    Up/Down move")
            b = None
            while not b: b = self.button(1.0)
            if b == "A": return n
            if b == "B": return None
            if b in ("UP", "DOWN"): n = (n + (1 if b == "DOWN" else -1)) % len(options)

    def page(self, title, lines):
        rows = self.wrap(lines); body = self.H - 4; top = 0; end = max(0, len(rows) - body)
        while True:
            self.draw(title, rows[top:], "A or B close" + ("    Up/Down scroll    %d of %d" % (top // body + 1 if top < end else (len(rows) - 1) // body + 1, (len(rows) - 1) // body + 1) if end else ""))
            b = None
            while not b: b = self.button(1.0)
            if b in ("A", "B"): return
            top = max(0, min(end, top + {"UP": -1, "DOWN": 1, "LEFT": -body, "RIGHT": body}[b]))

    def busy(self, what): self.draw("Sync Saves", [("0", ""), ("1;37", what + "..."), ("0", ""), ("2", "Please don't turn the R36S off.")], "")

    def waiting(self, left):
        if getattr(self, "_left", None) != left:
            self._left = left; self.draw("Sync Saves", [("0", ""), ("1;37", "Looking for your PC..."), ("0", ""), ("0", "Your PC needs to be on, and on the same Wi-Fi.")], "B stop    %ds" % left)
        return self.button(0) == "B"

    def pick(self, game, unit, x, y):
        name = unit.rsplit("_", 1)[0] if unit.rsplit("_", 1)[-1].isdigit() else unit
        opts = []
        for who, s in (("R36S", x), ("PC", y)): opts.append("Keep the %s one   %s" % (who, s["about"] or "(saved %s)" % s["when"]))
        n = self.menu(game, opts + ["Skip for now"], "%s is different on each side. Which one do you want? The other one is backed up first. PC save from: %s." % (name, y["when"]))
        return {0: "pc", 1: "r36s"}.get(n)
