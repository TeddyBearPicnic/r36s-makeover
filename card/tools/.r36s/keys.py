#!/usr/bin/env python3
"""Fn shortcuts inside games (RetroArch). Runs all the time but sleeps until a button is pressed.
  Fn + R1 / R2 (hold)   2x / 4x faster
  Fn + L1 / L2 (hold)   2x / 4x back in time
  Fn + Y                which button does what (the game waits), any button closes it
  DS, PSP and N64 games run in other programs: Fn + R1 or R2 goes as fast as it can, Up saves, Down loads, Start quits
  keys.py setup | undo  gives those buttons to these shortcuts (and puts the old ones back)
RetroArch does not listen to commands from outside while its own hotkey button (Fn) is held down. So R1, L1 and Y are
RetroArch's own shortcuts. This program only sets how fast "fast" is, and presses R1 / L1 for you when you hold R2 / L2."""
import os, re, sys, glob, json, time, signal, struct, select, socket, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ARK = os.environ.get("ARK_HOME", "/home/ark"); PORT = int(os.environ.get("R36S_RA_PORT", "55355"))
CFGS = [ARK + "/.config/%s/retroarch.cfg" % f for f in ("retroarch", "retroarch32")]
STATE = ARK + "/.config/r36s-keys.json"
RATIO = 4.000123                          # an unusual number on purpose: it is how the setting is found again in the running program
FMT = "llHHi"; SZ = struct.calcsize(FMT); FN = 0x2c4      # the small Fn button
SPEED = {"r1": 2, "r2": 4, "l1": -2, "l2": -4}
POS = {"video_message_pos_x": 0.050123, "video_message_pos_y": 0.060321}       # unusual for the same reason; where messages sit: low on the left
BADGE = {"video_message_pos_x": 0.895, "video_message_pos_y": 0.925}             # the speed square: top right
LOG = os.environ.get("R36S_KEYS_LOG", "/roms/tools/keys-log.txt")


def log(*a):
    """A short note on the card, so a problem can be looked up on the PC. The same note is not written twice in a row."""
    if a == log.last: return
    log.last = a
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 40000: os.replace(LOG, LOG + ".old")
        with open(LOG, "a") as f: f.write(time.strftime("%d %b %H:%M:%S ") + " ".join(map(str, a)) + "\n")
    except OSError: pass


log.last = None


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
PLAIN = {"fastforward_ratio": "%.6f" % RATIO, "fastforward_frameskip": "true", "network_cmd_enable": "true", "network_cmd_port": str(PORT), "notification_show_fast_forward": "true", "rewind_granularity": "2", "core_info_savestate_bypass": "true", "video_message_pos_x": "%.6f" % POS["video_message_pos_x"], "video_message_pos_y": "%.6f" % POS["video_message_pos_y"],
         "input_overlay_enable": "true", "input_overlay": "/tmp/r36s-guide/guide.cfg", "input_overlay_opacity": "1.000000", "input_overlay_hide_when_gamepad_connected": "false", "input_overlay_show_inputs": "0", "input_overlay_hide_in_menu": "true"}
REWIND = ["Snes9x", "Snes9x 2005", "Snes9x 2005 Plus", "Snes9x 2010", "FCEUmm", "Nestopia", "QuickNES", "Gambatte", "TGB Dual", "mGBA", "gpSP", "VBA Next", "VBA-M", "Genesis Plus GX", "PicoDrive", "Gearsystem", "SMS Plus GX", "Beetle PCE Fast", "Beetle NeoPop", "Stella", "Stella 2014", "ProSystem", "Handy", "Beetle WonderSwan"]
OVR = {"rewind_enable": "true", "rewind_granularity": "2"}


OURS = {"input_hold_fast_forward_btn": "r1", "input_rewind_btn": "l1", "input_overlay_next_btn": "y", "input_pause_toggle_btn": "y"}


def numbers():
    """RetroArch's number for each real button. (A settings file may have L1 and L2 swapped for games, so those are not used.)"""
    n = dict(b="0", a="1", x="2", y="3", l1="4", r1="5", l2="6", r2="7", up="8", down="9", left="10", right="11", fn="16")
    try:
        import padmap, padhelper
        g = padmap.gamepad_event()
        if g:
            order = [x for x in g[2] if 0x67 <= x <= 0x6c] + [x for x in g[2] if x >= 0x100]; c = padhelper.codes(g[2], padmap.mapping()); c["fn"] = FN
            n.update({k: str(order.index(v)) for k, v in c.items() if v in order})
            if FN not in order: n["fn"] = None
    except Exception as e: log("numbers:", e)
    return n


DS = ["/opt/drastic/config/drastic.cfg"]
PSP = ["/roms/psp/ppsspp/PSP/SYSTEM/controls.ini", "/roms2/psp/ppsspp/PSP/SYSTEM/controls.ini"]


def others(st):
    """DS: Fn alone no longer swaps the screens (L2 does), and the single / double view is on Fn + X. PSP: F5 and F7 save and load."""
    root = os.environ.get("R36S_ROOT", ""); keep = st.setdefault("other", {})
    for p in [root + x for x in DS]:
        t = read(p)
        if t is None: continue
        fn = re.search(r"(?m)^controls_b\[CONTROL_INDEX_SWAP_SCREENS\]\s*=\s*1040\b", t)           # only when Fn (1024 + 16) really is the swap button
        for k, v in ((("controls_b[CONTROL_INDEX_SWAP_SCREENS]", "1030"), ("controls_b[CONTROL_INDEX_SWAP_ORIENTATION_B]", "65535")) if fn else ()) + (("controls_a[CONTROL_INDEX_SWAP_ORIENTATION_B]", "100"), ("controls_a[CONTROL_INDEX_FAST_FORWARD]", "8"), ("controls_a[CONTROL_INDEX_SAVE_STATE]", "318"), ("controls_a[CONTROL_INDEX_LOAD_STATE]", "320")):
            m = re.search(r"(?m)^(%s\s*=\s*)(\d+)" % re.escape(k), t)
            if m and m[2] != v: keep.setdefault(p, {}).setdefault(k, m[2]); t = t[:m.start(2)] + v + t[m.end(2):]
        write(p, t)
    for p in [root + x for x in PSP]:
        t = read(p)
        if t is None: continue
        for k, v in (("Save State", "1-135"), ("Load State", "1-137"), ("Unthrottle", "1-61")):
            m = re.search(r"(?m)^(%s\s*=[ \t]*)([^\r\n]*)" % k, t)
            if not m: t = t.rstrip("\r\n") + "\n%s = %s\n" % (k, v); keep.setdefault(p, {}).setdefault(k, None)
            elif v not in m[2].split(","): keep.setdefault(p, {}).setdefault(k, m[2]); t = t[:m.end(2)] + ("," if m[2] else "") + v + t[m.end(2):]
        write(p, t)


def setup():
    """Shoulders and Y are ours now; save and load move to Up and Down. What was there before is kept for undo."""
    num = numbers()
    try: st = json.load(open(STATE))
    except Exception: st = {"cfg": {}, "new": [], "ovr": {}}
    n = 0
    for p in CFGS:
        t = read(p)
        if t is None: continue
        n += 1; was = st["cfg"].setdefault(p, {}); taken = {num[b] for b in ("l1", "r1", "l2", "r2", "y", "up", "down", "left", "right")}
        if num["fn"]: was.setdefault("input_enable_hotkey_btn", cget(t, "input_enable_hotkey_btn")); t = cput(t, "input_enable_hotkey_btn", num["fn"]); taken.add(num["fn"])
        mine = dict(SET, **OURS)
        for k in [m for m in re.findall(r"(?m)^\s*(\w+)\s*=", t) if HOT.match(m)]:
            v = cget(t, k)
            if k in mine or v not in taken: continue
            was.setdefault(k, v); t = cput(t, k, "nul")
        for k, b in mine.items(): was.setdefault(k, cget(t, k)); t = cput(t, k, num[b])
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
    try: others(st)
    except Exception as e: log("others:", repr(e))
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
    for p, was in st.get("other", {}).items():
        t = read(p)
        if t is None: continue
        for k, v in was.items(): t = re.sub(r"(?m)^%s\s*=.*\n?" % re.escape(k), lambda m: "" if v is None else "%s = %s\n" % (k, v), t)
        write(p, t)
    for o in st["new"]:
        try: os.remove(o)
        except OSError: pass
    os.remove(STATE); print("  Fn shortcuts are off, your old ones are back.")


# ------------------------------------------------------------------ talking to RetroArch
class RA:
    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); self.s.settimeout(0.25); self.to = ("127.0.0.1", PORT); self.pid = None; self.at = {}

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
        """Where the running RetroArch keeps its speed, the place of its messages and two of its words. Missing ones are left alone."""
        pid = program(("retroarch", "retroarch32"))
        if pid == self.pid: return
        self.pid = pid; self.at = {}
        if pid is None: return
        t0 = time.time(); want = {"speed": struct.pack("<f", RATIO), "x": struct.pack("<f", POS["video_message_pos_x"]), "y": struct.pack("<f", POS["video_message_pos_y"])}
        words = {"fast": b"\0Fast-Forward.\0", "back": b"\0Rewinding.\0"}; hits = {k: [] for k in list(want) + list(words)}
        try:
            with open("/proc/%d/mem" % pid, "rb", 0) as m:
                for l in open("/proc/%d/maps" % pid, encoding="latin-1"):
                    a = l.split(None, 5); name = a[5].strip() if len(a) > 5 else ""; prog = name.endswith(("/retroarch", "/retroarch32"))
                    look = want if a[1].startswith("rw") and (name == "[heap]" or prog or not name) else {}
                    if prog and a[1].startswith("r") and "w" not in a[1]: look = words
                    if not look: continue
                    lo, hi = [int(x, 16) for x in a[0].split("-")]
                    if hi - lo > (400 if name == "[heap]" else 32) << 20: continue
                    try: m.seek(lo); b = m.read(hi - lo)
                    except (OSError, ValueError, MemoryError): continue
                    for k, pat in look.items():
                        i = b.find(pat)
                        while i >= 0:
                            if look is words: hits[k].append(lo + i + 1)
                            elif i % 4 == 0: hits[k].append(lo + i)
                            i = b.find(pat, i + 1)
        except OSError as e: log("look:", e)
        self.at = {k: v for k, v in hits.items() if 1 <= len(v) <= 8}
        log("looked", "%.1fs" % (time.time() - t0), {k: len(v) for k, v in hits.items()})

    def poke(self, k, data, ok):
        """Writes to every place found for k, but only if what is there now is what we expect."""
        if k not in self.at: return False
        try:
            with open("/proc/%d/mem" % self.pid, "r+b", 0) as m:
                for a in self.at[k]:
                    m.seek(a)
                    if not ok(m.read(len(data))): del self.at[k]; log("changed:", k); return False
                for a in self.at[k]: m.seek(a); m.write(data)
            return True
        except (OSError, ValueError) as e: log("write", k, e); self.at.pop(k, None); return False

    def ratio(self, v):
        """Sets the top speed in the running program. False if that isn't possible."""
        return self.poke("speed", struct.pack("<f", v), lambda b: any(abs(struct.unpack("<f", b)[0] - x) < 0.001 for x in (RATIO, 2.0, 4.0)))

    def badge(self, text):
        """RetroArch shows a word while it goes fast or back: make that word the speed, in the top right corner. None: messages go back to their place."""
        for k, n in (("x", "video_message_pos_x"), ("y", "video_message_pos_y")):
            self.poke(k, struct.pack("<f", BADGE[n] if text else POS[n]), lambda b, n=n: any(abs(struct.unpack("<f", b)[0] - w[n]) < 0.0001 for w in (POS, BADGE)))
        if text:
            b = (" " + text + " ").encode() + b"\0"
            for k in ("fast", "back"): self.poke(k, b, lambda now: now.startswith((b" ", b"Fast", b"Rewi")))


# ------------------------------------------------------------------ the other emulators
def program(names):
    """The number of a running program, or None. Names are read as plain bytes: one of ArkOS's own has a broken letter in it."""
    for d in glob.glob("/proc/[0-9]*/comm"):
        try:
            with open(d, "rb") as f: c = f.read().strip().decode("latin-1")
            if c not in names: continue
            with open(d[:-4] + "cmdline", "rb") as f:
                if f.read(1): return int(d.split("/")[2])          # one that has just ended has no command line any more
        except OSError: continue
    return None


BACKSPACE, TAB, KEY_D, KEY_F, F5, F7 = 14, 15, 32, 33, 63, 65
OTHERS = {"drastic": dict(fast=BACKSPACE, toggle=True, up=F5, down=F7, x=KEY_D), "PPSSPPSDL": dict(fast=TAB, up=F5, down=F7), "mupen64plus": dict(fast=KEY_F, up=F5, down=F7),
          "flycast": {}, "retrorun": {}, "retrorun32": {}, "duckstation-nog": {}}


def keyboard():
    """A keyboard made of air, for the emulators that only know fast forward as a key. It has all the usual keys, or they don't take it for one."""
    import fcntl
    try:
        if not os.path.exists("/dev/uinput"): subprocess.call(["modprobe", "uinput"], stderr=subprocess.DEVNULL); time.sleep(0.3)
        fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK); fcntl.ioctl(fd, 0x40045564, 1)
        for k in range(1, 89): fcntl.ioctl(fd, 0x40045565, k)
        os.write(fd, struct.pack("80sHHHHI", b"R36S Fn keys", 3, 0x1209, 0x3636, 1, 0) + b"\0" * 1024); fcntl.ioctl(fd, 0x5501); return fd
    except OSError as e: log("keyboard:", e); return None


class Other:
    """DS, PSP, N64: presses the emulator's own keys."""
    def __init__(self, kb): self.kb, self.pid, self.name, self.fast, self.asked = kb, None, None, False, False

    def look(self):
        self.pid = None
        for n in OTHERS:
            self.pid = program((n,))
            if self.pid:
                if n != self.name: self.fast = False
                self.name = n; return True
        self.fast = False; self.name = None; return False

    def key(self, k, v):
        if self.kb is None: return
        try: os.write(self.kb, struct.pack(FMT, 0, 0, 1, k, v) + struct.pack(FMT, 0, 0, 0, 0, 0))
        except OSError as e: log("key:", e)

    def tap(self, k): self.key(k, 1); time.sleep(0.06); self.key(k, 0)

    def speed(self, on):
        c = OTHERS.get(self.name, {})
        if on == self.fast or "fast" not in c: return
        self.fast = on
        if c.get("toggle"): self.tap(c["fast"])
        else: self.key(c["fast"], int(on))

    def button(self, k, down, held):
        c = OTHERS.get(self.name, {})
        if k in ("r1", "r2", "fn"): self.speed("fn" in held and bool(held & {"r1", "r2"})); return
        if not down or "fn" not in held: return
        if k == "start":
            log("quit", self.name, self.pid)
            try: os.kill(self.pid, signal.SIGKILL if self.asked == self.pid else signal.SIGTERM); self.asked = self.pid      # a second press insists
            except OSError as e: log("quit:", e)
        elif k in c: self.tap(c[k])


class Keys:
    """Buttons are `down` when the pad says so. R2 and L2 are turned into RetroArch's own R1 and L1 shortcuts."""
    def __init__(self, ra, press=None, other=None): self.ra, self.press, self.other, self.held = ra, press, other, set(); self.reset()

    def reset(self): self.held.clear(); self.dev = {"r1": False, "l1": False}; self.echo = []; self.mode = 0; self.top = 2.0; self.guide = False; self.note = None; self.seen = None; self.due = None; self.else_ = False

    def game(self):
        """A RetroArch game is running. The first time: 2x is made the normal top speed."""
        self.ra.find(); pid = self.ra.pid
        if pid != self.seen:
            self.seen = pid; self.guide = False; self.top = 2.0
            if pid:
                self.can_rewind = can_rewind(pid); self.busy = own_speed(pid); ok = self.busy or self.ra.ratio(2.0)
                log("game", pid, "speed setting", "found" if ok else "NOT found", "back", self.can_rewind, "own speed", self.busy)
        return pid is not None

    def put(self, k, on):
        """Press or let go of a button for RetroArch, unless it is like that already."""
        if self.dev[k] == on or not self.press: return
        self.dev[k] = on; self.echo.append((k, on))
        try: self.press(k, on)
        except OSError as e: self.echo.pop(); log("press", k, e)

    def speed(self):
        now = [b for b in ("r2", "l2", "r1", "l1") if b in self.held] if "fn" in self.held and not self.guide else []
        want = SPEED[now[0]] if now else 0
        if want == self.mode: return
        self.mode = want; top = 4.0 if want == 4 else 2.0
        if want < 0 and not self.can_rewind: self.note = "Going back doesn't work on this console"
        if not self.busy and top != self.top:
            if self.dev["r1"]: self.put("r1", False); time.sleep(0.06)      # RetroArch reads the speed at the moment it starts
            self.ra.ratio(top); self.top = top
        if want and (want > 0 or self.can_rewind) and not self.busy: self.ra.badge("%dx" % want); self.due = None
        elif self.due is None: self.due = time.monotonic() + 0.7            # the last word stays for half a second: move it back after that
        if want: self.put("l1", want < 0); self.put("r1", want in (2, 4, -4))
        else:
            for k in ("r1", "l1"): self.put(k, k in self.held)

    def button(self, k, down):
        if (k, down) in self.echo: self.echo.remove((k, down)); return       # that was us
        if k in self.dev: self.dev[k] = down
        (self.held.add if down else self.held.discard)(k)
        if k == "fn":
            if down:
                self.on = self.game(); self.else_ = not self.on and self.other is not None and self.other.look()
            else:
                if self.asked:                                               # ask RetroArch whether the page is open: a very quick tap can be missed
                    time.sleep(0.05); self.guide = "PAUSED" in self.ra.status(); self.asked = False
                if self.note: self.ra.send("SHOW_MSG " + self.note); self.note = None
        if self.else_:
            self.other.button(k, down, self.held)
            if k == "fn" and not down: self.else_ = False
            return
        if "fn" in self.held:
            if k == "y" and down and self.on: self.guide = not self.guide; self.asked = True      # RetroArch opens and closes the page itself
        elif self.guide and not down and k not in ("fn", "y"): self.close(); return
        if k == "fn" or k in SPEED:
            if self.on or self.mode: self.speed()

    def later(self):
        """What is still to do, and when: seconds to wait, or None"""
        if self.due is None: return None
        left = self.due - time.monotonic()
        if left > 0: return left
        self.due = None
        if self.ra.pid: self.ra.badge(None)
        return None

    def close(self):
        """Closes when the button is let go, so the game never sees it."""
        ra = self.ra; self.guide = False
        if "PAUSED" not in ra.status(): return
        ra.send("PAUSE_TOGGLE"); t = time.time()
        while time.time() - t < 0.6 and "PLAYING" not in ra.status(): time.sleep(0.02)
        ra.send("OVERLAY_NEXT")

    on = busy = can_rewind = asked = False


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
    st = padmap.mapping().get("start") or (0x2c1 if 0x2c1 in caps else 0x13b)
    rev.setdefault(st, "start")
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
    ra = RA(); kb = False; log("started")
    while True:
        try: g = pad()
        except Exception as e: log("pad:", repr(e)); g = None
        if not g: time.sleep(5); continue
        ev, rev, hk = g; code = {v: c for c, v in rev.items() if v in ("r1", "l1")}; multi = {FN, hk}; down = set()
        try: fd = os.open("/dev/input/" + ev, os.O_RDWR | os.O_NONBLOCK)
        except OSError as e: log("open:", e); time.sleep(5); continue
        def press(b, on): os.write(fd, struct.pack(FMT, 0, 0, 1, code[b], int(on)) + struct.pack(FMT, 0, 0, 0, 0, 0))
        if kb is False: kb = keyboard()                # after the pad, so the pad keeps its place in the list
        k = Keys(ra, press, Other(kb)); only_buttons(fd); looked = 0; log("pad", ev, {v: hex(c) for c, v in rev.items()})
        try:
            while True:
                if not select.select([fd], [], [], k.later())[0]: continue
                data = os.read(fd, SZ * 64)
                for i in range(0, len(data) - SZ + 1, SZ):
                    _, _, t, c, v = struct.unpack(FMT, data[i:i + SZ])
                    if t != 1 or v > 1 or c not in rev: continue
                    (down.add if v else down.discard)(c); b = rev[c]
                    if b == "fn":                       # Fn and the other hotkey are one button: let go when both are up
                        on = bool(down & multi)
                        if on == ("fn" in k.held): continue
                        k.button("fn", on)
                    else: k.button(b, bool(v))
                if "fn" not in k.held and time.time() - looked > 5 and not (ra.pid and os.path.exists("/proc/%d" % ra.pid)):
                    looked = time.time(); k.game()      # a new game: set its speed now, so the first Fn is instant
        except OSError as e: log("read:", e)
        except Exception as e: log("problem:", repr(e))
        finally: os.close(fd)
        time.sleep(2)


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"setup": setup, "undo": undo, "run": run}.get(a, run)()
