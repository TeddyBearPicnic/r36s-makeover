#!/usr/bin/env python3
"""Fn shortcuts inside games (RetroArch). Runs all the time but sleeps until a button is pressed.
  Fn + R1 / R2 (hold)   2x / 4x faster
  Fn + L1 / L2 (hold)   2x / 4x back in time
  Fn + Y                which button does what (the game waits), any button closes it
  keys.py setup | undo  takes those buttons out of RetroArch's own shortcuts (and puts them back)
Saving, loading, menu and quit stay RetroArch's own shortcuts. Only RetroArch is told what to do, nothing is pressed for you."""
import os, re, sys, glob, json, time, struct, select, socket, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ARK = os.environ.get("ARK_HOME", "/home/ark"); PORT = int(os.environ.get("R36S_RA_PORT", "55355"))
CFGS = [ARK + "/.config/%s/retroarch.cfg" % f for f in ("retroarch", "retroarch32")]
STATE = ARK + "/.config/r36s-keys.json"
RATIO = 4.000123                          # an unusual number on purpose: it is how the setting is found again in the running program
FMT = "llHHi"; SZ = struct.calcsize(FMT); FN = 0x2c4      # the small Fn button
SPEED = {"r1": 2, "r2": 4, "l1": -2, "l2": -4}


# ------------------------------------------------------------------ settings
def cget(t, k):
    m = re.findall(r'(?m)^\s*%s\s*=\s*"?([^"\n]*?)"?\s*$' % re.escape(k), t); return m[-1] if m else None


def cput(t, k, v):
    line = '%s = "%s"' % (k, v)
    if re.search(r"(?m)^\s*%s\s*=" % re.escape(k), t): return re.sub(r"(?m)^\s*%s\s*=.*$" % re.escape(k), lambda m: line, t)
    return t.rstrip("\n") + "\n" + line + "\n"


def read(p):
    try: return open(p, encoding="utf-8", errors="surrogateescape").read()
    except OSError: return None


def write(p, t):
    st = os.stat(p); tmp = p + ".r36s-new"
    with open(tmp, "w", encoding="utf-8", errors="surrogateescape") as f: f.write(t); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp, st.st_mode & 0o777)
    try: os.chown(tmp, st.st_uid, st.st_gid)
    except OSError: pass
    os.replace(tmp, p)


HOT = re.compile(r"input_(?!player\d|enable_hotkey|libretro|overlay)\w+_btn$")
SET = {"input_save_state_btn": "up", "input_load_state_btn": "down", "input_state_slot_decrease_btn": "left", "input_state_slot_increase_btn": "right"}
PLAIN = {"fastforward_ratio": "%.6f" % RATIO, "fastforward_frameskip": "true", "network_cmd_enable": "true", "network_cmd_port": str(PORT), "notification_show_fast_forward": "false", "rewind_granularity": "2", "core_info_savestate_bypass": "true",
         "input_overlay_enable": "true", "input_overlay": "/tmp/r36s-guide/guide.cfg", "input_overlay_opacity": "1.000000", "input_overlay_hide_when_gamepad_connected": "false", "input_overlay_show_inputs": "0", "input_overlay_hide_in_menu": "true"}
REWIND = ["Snes9x", "Snes9x 2005", "Snes9x 2005 Plus", "Snes9x 2010", "FCEUmm", "Nestopia", "QuickNES", "Gambatte", "TGB Dual", "mGBA", "gpSP", "VBA Next", "VBA-M", "Genesis Plus GX", "PicoDrive", "Gearsystem", "SMS Plus GX", "Beetle PCE Fast", "Beetle NeoPop", "Stella", "Stella 2014", "ProSystem", "Handy", "Beetle WonderSwan"]
OVR = {"rewind_enable": "true", "rewind_granularity": "2"}


def setup():
    """Shoulders and Y are ours now; save and load move to Up and Down. What was there before is kept for undo."""
    try: st = json.load(open(STATE))
    except Exception: st = {"cfg": {}, "new": [], "ovr": {}}
    n = 0
    for p in CFGS:
        t = read(p)
        if t is None: continue
        n += 1; was = st["cfg"].setdefault(p, {}); pad = {b: cget(t, "input_player1_%s_btn" % b) for b in ("l", "r", "l2", "r2", "y", "up", "down", "left", "right")}
        ours = {pad[b] for b in ("l", "r", "l2", "r2", "y") if (pad[b] or "").isdigit()}; dirs = {pad[b] for b in ("up", "down", "left", "right") if (pad[b] or "").isdigit()}
        for k in [m for m in re.findall(r"(?m)^\s*(\w+)\s*=", t) if HOT.match(m)]:
            v = cget(t, k)
            if k in SET or v not in ours | dirs: continue
            was.setdefault(k, v); t = cput(t, k, "nul")
        for k, b in SET.items():
            if (pad[b] or "").isdigit(): was.setdefault(k, cget(t, k)); t = cput(t, k, pad[b])
        for k, v in PLAIN.items(): was.setdefault(k, cget(t, k)); t = cput(t, k, v)
        write(p, t); base = os.path.join(os.path.dirname(p), "config")
        for c in REWIND:
            o = os.path.join(base, c, c + ".cfg"); t2 = read(o)
            if t2 is None:
                if not os.path.isdir(base): continue
                os.makedirs(os.path.dirname(o), exist_ok=True); open(o, "w").write("".join('%s = "%s"\n' % kv for kv in OVR.items())); st["new"].append(o) if o not in st["new"] else None
            elif any(cget(t2, k) != v for k, v in OVR.items()):
                if o not in st["new"]: st["ovr"].setdefault(o, {k: cget(t2, k) for k in OVR})
                for k, v in OVR.items(): t2 = cput(t2, k, v)
                write(o, t2)
    json.dump(st, open(STATE, "w"))
    try:
        u = os.stat(ARK)
        for d in (STATE, *[os.path.join(os.path.dirname(p), "config") for p in CFGS]):
            if os.path.exists(d): subprocess.call(["chown", "-R", "%d:%d" % (u.st_uid, u.st_gid), d], stderr=subprocess.DEVNULL)
    except OSError: pass
    print("  Fn shortcuts: R1 2x, R2 4x, L1 and L2 back, Y shows the buttons, Up saves, Down loads" if n else "  RetroArch settings not found, Fn shortcuts left alone")


def undo():
    try: st = json.load(open(STATE))
    except Exception: print("  Fn shortcuts were not set up."); return
    for p, was in list(st["cfg"].items()) + list(st["ovr"].items()):
        t = read(p)
        if t is None: continue
        for k, v in was.items(): t = re.sub(r"(?m)^\s*%s\s*=.*\n?" % re.escape(k), "", t) if v is None else cput(t, k, v)
        write(p, t)
    for o in st["new"]:
        try: os.remove(o)
        except OSError: pass
    os.remove(STATE); print("  Fn shortcuts are off, your old ones are back.")


# ------------------------------------------------------------------ talking to RetroArch
class RA:
    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.s.settimeout(0.25); self.to = ("127.0.0.1", PORT); self.pid = self.addr = None

    def send(self, c):
        try: self.s.sendto((c + "\n").encode(), self.to)
        except OSError: pass

    def status(self):
        try:
            self.s.setblocking(False)
            try:
                while True: self.s.recv(4096)
            except OSError: pass
            self.s.settimeout(0.25); self.send("GET_STATUS"); return self.s.recv(4096).decode("utf-8", "replace")
        except OSError: return ""

    def find(self):
        """Where the running RetroArch keeps its speed setting. None when it can't be found for sure."""
        pid = None
        for d in glob.glob("/proc/[0-9]*/comm"):
            try: c = open(d).read().strip()
            except OSError: continue
            if c in ("retroarch", "retroarch32"): pid = int(d.split("/")[2])
        if pid is None: self.pid = self.addr = None; return
        if pid == self.pid: return
        self.pid, self.addr = pid, None; pat = struct.pack("<f", RATIO); hits = []
        try:
            with open("/proc/%d/mem" % pid, "rb", 0) as m:
                for l in open("/proc/%d/maps" % pid):
                    a = l.split(None, 5); name = a[5].strip() if len(a) > 5 else ""
                    if not a[1].startswith("rw") or not (name == "[heap]" or name.endswith(("/retroarch", "/retroarch32")) or not name): continue
                    lo, hi = [int(x, 16) for x in a[0].split("-")]
                    if hi - lo > (400 if name == "[heap]" else 32) << 20: continue
                    try: m.seek(lo); b = m.read(hi - lo)
                    except (OSError, ValueError): continue
                    i = b.find(pat)
                    while i >= 0:
                        if i % 4 == 0: hits.append(lo + i)
                        i = b.find(pat, i + 1)
        except OSError: return
        if 1 <= len(hits) <= 8: self.addr = hits

    def ratio(self, v):
        """Sets the top speed in the running program. False if that isn't possible."""
        if not self.addr: return False
        try:
            with open("/proc/%d/mem" % self.pid, "r+b", 0) as m:
                for a in self.addr:
                    m.seek(a); now = struct.unpack("<f", m.read(4))[0]
                    if not any(abs(now - x) < 0.001 for x in (RATIO, 2.0, 4.0)): self.addr = None; return False
                for a in self.addr: m.seek(a); m.write(struct.pack("<f", v))
            return True
        except (OSError, ValueError): self.addr = None; return False


class Keys:
    """What happens while Fn is held. `pressed` and `released` are called with button names."""
    def __init__(self, ra): self.ra, self.held = ra, set(); self.reset()

    def ff(self, on):
        """RetroArch only has a switch, and two flips inside one picture count as one: leave a gap."""
        if on == self.fast: return
        gap = self.last + 0.05 - time.monotonic()
        if gap > 0: time.sleep(gap)
        self.ra.send("FAST_FORWARD"); self.fast = on; self.last = time.monotonic()

    def speed(self, want):
        if want == self.mode: return
        ra = self.ra; self.ff(False); self.mode = want; self.back = want < 0; self.pulse = False; self.say = 0
        if not want: return
        if self.back and not self.can_rewind: self.mode = 0; self.back = False; ra.send("SHOW_MSG Going back doesn't work on this console"); return
        if want == -2: pass
        elif ra.ratio(2.0 if want in (2, -4) else 4.0): self.ff(True)
        elif want == -4: pass                                       # without the speed setting: 2x back is what we can do
        elif want == 2: self.pulse = True; self.flip = 0            # fast and normal in turns
        else: self.ff(True)
        ra.send("SHOW_MSG " + {2: ">>  2x", 4: ">>>>  4x", -2: "<<  2x back", -4: "<<<<  4x back"}[want])

    def tick(self):
        """keeps a held speed going; returns how long to wait for the next button"""
        if not self.mode: return None
        if self.back: self.ra.send("REWIND"); return 0.002
        if self.pulse:
            self.flip ^= 1; self.ff(bool(self.flip)); return 0.055 if self.flip else 0.110
        return None

    def fn(self, down):
        if down:
            s = self.ra.status(); self.game = "PLAYING" in s or "PAUSED" in s
            if self.game:
                was = self.ra.pid; self.ra.find(); self.can_rewind = can_rewind(self.ra.pid); self.busy = own_speed(self.ra.pid)
                if was != self.ra.pid: self.fast = False; self.mode = 0      # another game: nothing is fast yet
        else: self.speed(0)

    def button(self, k, down):
        if self.guide:                                                       # closes when the button is let go, so the game never sees it
            (self.held.add if down else self.held.discard)(k)
            if not down and k not in ("fn", "y") or down and k == "y": self.show(False)
            return
        (self.held.add if down else self.held.discard)(k)
        if k == "fn": self.fn(down); return
        if "fn" not in self.held or not self.game: return
        if k == "y" and down: self.speed(0); self.show(True); return
        if k in SPEED and not self.busy:
            now = [b for b in ("r2", "l2", "r1", "l1") if b in self.held]; self.speed(SPEED[k] if down else SPEED[now[0]] if now else 0)

    def show(self, on):
        if on and not os.path.exists("/tmp/r36s-guide/guide.png"): self.ra.send("SHOW_MSG No button page for this game"); return
        ra = self.ra; self.guide = on
        def until(word):                                                     # commands are only looked at once per picture: wait until it is so
            t = time.time()
            while time.time() - t < 0.6:
                if word in ra.status(): return True
                time.sleep(0.02)
            return False
        if on:
            if "PAUSED" in ra.status(): ra.send("PAUSE_TOGGLE"); until("PLAYING")
            ra.send("OVERLAY_NEXT"); time.sleep(0.12); ra.send("PAUSE_TOGGLE"); until("PAUSED")
        elif "PAUSED" in ra.status(): ra.send("PAUSE_TOGGLE"); until("PLAYING"); ra.send("OVERLAY_NEXT")      # (not when the game was closed from this page)

    def reset(self): self.last = 0; self.busy = self.can_rewind = self.back = self.pulse = False; self.held.clear(); self.fast = False; self.mode = 0; self.guide = False; self.game = False


def own_speed(pid):
    """Play It Differently can set its own speed for a game: then ours stay out of the way."""
    try: return b"--appendconfig" in open("/proc/%d/cmdline" % pid, "rb").read() and any("fastforward_ratio" in (read(f) or "") for f in glob.glob("/tmp/r36s-play/*/extra.cfg"))
    except (OSError, TypeError): return False


def can_rewind(pid):
    """Is going back turned on for the emulator that is running? Read from its own start-up settings."""
    try: cmd = open("/proc/%d/cmdline" % pid, "rb").read().decode("utf-8", "replace").split("\0")
    except (OSError, TypeError): return False
    so = next((c for c in cmd if c.endswith("_libretro.so")), ""); core = os.path.basename(so)[:-12]
    fam = {"snes9x": "Snes9x", "snes9x2005": "Snes9x 2005", "snes9x2005_plus": "Snes9x 2005 Plus", "snes9x2010": "Snes9x 2010", "fceumm": "FCEUmm", "nestopia": "Nestopia", "quicknes": "QuickNES", "gambatte": "Gambatte", "tgbdual": "TGB Dual", "mgba": "mGBA", "gpsp": "gpSP", "vba_next": "VBA Next",
           "vbam": "VBA-M", "genesis_plus_gx": "Genesis Plus GX", "picodrive": "PicoDrive", "gearsystem": "Gearsystem", "smsplus": "SMS Plus GX", "mednafen_pce_fast": "Beetle PCE Fast", "mednafen_ngp": "Beetle NeoPop", "stella": "Stella", "stella2014": "Stella 2014", "prosystem": "ProSystem", "handy": "Handy", "mednafen_wswan": "Beetle WonderSwan"}
    return core in fam


# ------------------------------------------------------------------ the pad
def pad():
    import padmap, padhelper
    g = padmap.gamepad_event()
    if not g: return None
    ev, name, caps = g; c = padhelper.codes(caps, padmap.mapping()); rev = {v: k for k, v in c.items()}
    if FN in caps: rev[FN] = "fn"
    hk = None                                     # the button RetroArch itself uses (SELECT on most images) works as well
    for p in CFGS:
        v = cget(read(p) or "", "input_enable_hotkey_btn")
        if v and v.isdigit():
            order = [x for x in caps if 0x67 <= x <= 0x6c] + [x for x in caps if x >= 0x100]; hk = order[int(v)] if int(v) < len(order) else None; break
    if hk is not None and hk not in (c.get("a"), c.get("b"), c.get("x"), c.get("y")): rev[hk] = "fn"
    return ev, rev, hk


def only_buttons(fd):
    """Ask the kernel for buttons only: the sticks would wake us hundreds of times a second."""
    import fcntl, ctypes
    try:
        none = (ctypes.c_ubyte * 8)()
        for typ in (3, 4):           # sticks, scan codes
            m = struct.pack("IIQ", typ, 8, ctypes.addressof(none)); fcntl.ioctl(fd, 0x40104593, m)
    except Exception: pass


def run():
    k = Keys(RA())
    while True:
        try: g = pad()
        except Exception as e: print("pad:", e, flush=True); g = None
        if not g: time.sleep(5); continue
        ev, rev, hk = g; multi = {FN, hk}; down = set()
        try: fd = os.open("/dev/input/" + ev, os.O_RDONLY | os.O_NONBLOCK)
        except OSError: time.sleep(5); continue
        only_buttons(fd); k.reset(); wait = None; looked = 0
        try:
            while True:
                r, _, _ = select.select([fd], [], [], wait)
                if r:
                    data = os.read(fd, SZ * 64)
                    for i in range(0, len(data) - SZ + 1, SZ):
                        _, _, t, code, v = struct.unpack(FMT, data[i:i + SZ])
                        if t != 1 or v > 1 or code not in rev: continue
                        (down.add if v else down.discard)(code); b = rev[code]
                        if b == "fn":                       # Fn and the other hotkey are one button: let go when both are up
                            on = bool(down & multi)
                            if on == ("fn" in k.held): continue
                            k.button("fn", on)
                        else: k.button(b, bool(v))
                if r and not k.held & {"fn"} and time.time() - looked > 5 and not (k.ra.pid and os.path.exists("/proc/%d" % k.ra.pid)):
                    looked = time.time(); k.ra.find()                        # a new game: look up its speed setting now, so Fn is instant later
                if k.mode and not os.path.exists("/proc/%s" % k.ra.pid): k.reset()
                wait = k.tick()
        except OSError: pass
        finally: os.close(fd)
        time.sleep(2)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"setup": setup, "undo": undo, "run": run}.get(a, run)()
