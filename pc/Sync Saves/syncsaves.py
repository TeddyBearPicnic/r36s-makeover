#!/usr/bin/env python3
"""Sync Saves: keeps Steam game saves the same on the R36S and the PC.

  syncsaves.py r36s    the button on the R36S (talks to the PC over home Wi-Fi)
  syncsaves.py agent   the quiet helper on the PC (started when Windows starts)
  syncsaves.py card    the same sync with the R36S card plugged into the PC
  syncsaves.py setup / off    turn it on / off on the PC

- Only the PC reaches out (it looks for the R36S, then connects to it), so Windows needs no firewall change.
- Both sides prove they know the same secret key (made by setup, kept on the PC and on the card).
- Before any save is replaced, the old one is backed up on that side. If a copy is cut off, it is put back.
- Only one side changed: it is copied over. Both changed: the person picks. A whole save is copied, never a mix.
"""
import glob, hashlib, hmac, io, json, os, re, shutil, socket, struct, subprocess, sys, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 47836
WIN = os.name == "nt"
MAX = 200 * 1024 * 1024
j = os.path.join


class Oops(Exception):
    """A problem with a plain message for the screen."""


# ---------------------------------------------------------------- the games
def steam_dir():
    if os.environ.get("R36S_STEAM"): return os.environ["R36S_STEAM"]
    if WIN:
        import winreg
        for hive, key, val in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath"),
                               (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam", "InstallPath")):
            try:
                with winreg.OpenKey(hive, key) as k:
                    p = os.path.normpath(winreg.QueryValueEx(k, val)[0])
                    if os.path.isdir(p): return p
            except OSError: pass
    return r"C:\Program Files (x86)\Steam"


def steam_game(appid):
    """Install folder of a Steam game, or None."""
    root = steam_dir(); libs = [root]
    try:
        t = open(j(root, "steamapps", "libraryfolders.vdf"), encoding="utf-8", errors="replace").read()
        libs += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', t)]
    except OSError: pass
    for l in libs:
        try: t = open(j(l, "steamapps", "appmanifest_%s.acf" % appid), encoding="utf-8", errors="replace").read()
        except OSError: continue
        m = re.search(r'"installdir"\s+"([^"]+)"', t)
        if m and os.path.isdir(j(l, "steamapps", "common", m.group(1))): return j(l, "steamapps", "common", m.group(1))
    return None


def _env(name, *rest):
    b = os.environ.get(name)
    return j(b, *rest) if b else None


def _low(*rest):
    b = os.environ.get("USERPROFILE")
    return j(b, "AppData", "LocalLow", *rest) if b else None


def _txt(root, rel, n=400000):
    try:
        with open(j(root, rel), encoding="utf-8-sig", errors="replace") as f: return f.read(n)
    except OSError: return ""


def d_stardew(root, unit, files):
    t = _txt(root, unit + "/SaveGameInfo")
    g = lambda k: (re.search(r"<%s>([^<]*)</%s>" % (k, k), t) or [0, ""])[1]
    if not g("name"): return ""
    season = {"0": "spring", "1": "summer", "2": "fall", "3": "winter"}.get(g("seasonForSaveGame"), "")
    return "%s, year %s %s day %s" % (g("name"), g("yearForSaveGame") or "?", season, g("dayOfMonthForSaveGame") or "?")


def d_undertale(root, unit, files):
    l = _txt(root, "file0").splitlines()
    return "%s, LV %s" % (l[0].strip(), l[1].strip()) if len(l) > 1 else ""


GAMES = [
    dict(key="balatro", name="Balatro", appid=2379780, exe=["balatro.exe"], pc=lambda: _env("APPDATA", "Balatro"),
         port="balatro", look="saves", mark=r"^(settings\.jkr|[123]/(profile|meta|save)\.jkr)$",
         files=r"^([123])/(?:profile|meta|save)\.jkr$", unit=lambda m: "Profile " + m.group(1)),
    dict(key="undertale", name="Undertale", appid=391540, exe=["undertale.exe"], pc=lambda: _env("LOCALAPPDATA", "UNDERTALE"),
         port="undertale", look="save", flat=True, mark=r"^(undertale\.ini|file[089])$",
         files=r"^(?:file\d+|undertale\.ini|system_information_\d+)$", unit=lambda m: "Save", desc=d_undertale),
    dict(key="stardew", name="Stardew Valley", appid=413150, exe=["stardew valley.exe", "stardewmoddingapi.exe"],
         pc=lambda: _env("APPDATA", "StardewValley", "Saves"), port="stardewvalleymainline", look="savedata/Saves", mark=None,
         files=r"^([^/]+_\d+)/(?:SaveGameInfo|\1)$", unit=lambda m: m.group(1), desc=d_stardew),
    dict(key="hollowknight", name="Hollow Knight", appid=367520, exe=["hollow_knight.exe", "hollow knight.exe"],
         pc=lambda: _low("Team Cherry", "Hollow Knight"), port="hollowknight", look="data", mark=r"^user[1-4]\.dat$",
         files=r"^user([1-4])\.dat$", unit=lambda m: "Slot " + m.group(1), magic=b"\x00\x01\x00\x00\x00"),
    dict(key="sts", name="Slay the Spire", appid=646570, exe=["slaythespire.exe"], pc=lambda: steam_game(646570),
         port="slaythespire", look="", mark=r"^preferences/STS(Player|Unlocks|Achievements|SaveSlots)$", shallow=True, needmark=True,
         files=r"^(?:preferences/(?:\d_)?STS(?!Sound|InputSettings|GameplaySettings)\w+(?:\.backUp)?|saves/[^/]+\.autosave(?:\.backUp)?|runs/.+\.run)$",
         unit=lambda m: "Progress"),
]
BYKEY = {g["key"]: g for g in GAMES}


def walk(root):
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            p = j(dp, f); yield os.path.relpath(p, root).replace(os.sep, "/"), p


def tracked(g, root):
    """{unit: {relative file: full path}} - only real progress files, never settings or controls"""
    out = {}; rx = re.compile(g["files"])
    if g["key"] == "sts":
        src = [(d + "/" + r, p) for d in ("preferences", "saves", "runs") for r, p in walk(j(root, d))]
    elif g["key"] == "balatro":
        src = [("%s/%s" % (d, r), p) for d in "123" for r, p in walk(j(root, d))]
    elif g["key"] == "stardew":
        src = walk(root)
    else:
        src = [(f, j(root, f)) for f in sorted(os.listdir(root)) if os.path.isfile(j(root, f))]
    for rel, p in src:
        m = rx.match(rel)
        if m: out.setdefault(g["unit"](m), {})[rel] = p
    if g["key"] == "stardew":                       # a farm needs both of its files
        out = {u: f for u, f in out.items() if len(f) == 2}
    return out


def unit_ok(g, unit, rel):
    m = re.match(g["files"], rel)
    return bool(m) and g["unit"](m) == unit and ".." not in rel.split("/") and "\\" not in rel and ":" not in rel


def digest(files):
    h = hashlib.sha256()
    for rel in sorted(files):
        with open(files[rel], "rb") as f: h.update(("%s\0%s\n" % (rel, hashlib.sha256(f.read()).hexdigest())).encode())
    return h.hexdigest()


# ---------------------------------------------------------------- one side (the R36S card, or the PC)
class Side(object):
    def __init__(self, who, work, ports=None):
        self.who, self.work, self.ports = who, work, ports          # ports = the card's ports folder, None = this is the PC
        self.recovered = []

    def root(self, g):
        """-> (folder, None) or (None, why not)"""
        if self.ports is None:
            p = g["pc"]()
            ok = p and os.path.isdir(p) and (not g.get("needmark") or self._marked(g, p))
            return (p, None) if ok else (None, "openpc")
        base = j(self.ports, g["port"])
        if not os.path.isdir(base): return None, "notoncard"
        top = j(base, *[x for x in g["look"].split("/") if x]) if g["look"] else base
        if not os.path.isdir(top): return None, "openr36s"
        if g.get("flat"): return top, None                          # saves sit right here, so an empty folder is fine
        if not g["mark"]: return top, None
        if g.get("shallow"): return (top, None) if self._marked(g, top) else (None, "openr36s")
        for dp, dn, fn in os.walk(top):
            dn.sort()
            if self._marked(g, dp): return dp, None
        return None, "openr36s"

    @staticmethod
    def _marked(g, d):
        rx = re.compile(g["mark"])
        names = [n for n in os.listdir(d)]
        for n in names:
            if rx.match(n): return True
            if n in ("1", "2", "3", "preferences") and os.path.isdir(j(d, n)) and any(rx.match(n + "/" + x) for x in os.listdir(j(d, n))): return True
        return False

    def running(self, g):
        if self.ports is not None: return False
        if "R36S_FAKE_RUNNING" in os.environ: return g["exe"][0] in os.environ["R36S_FAKE_RUNNING"].split(",")
        if not WIN: return False
        try: t = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=0x08000000, timeout=30).stdout
        except Exception: raise Oops("Could not check whether %s is open on the PC." % g["name"])
        t = t.decode("utf-8", "replace").lower()
        return any('"%s"' % e in t for e in g["exe"])

    def look(self, key):
        self.recover()
        g = BYKEY[key]; root, why = self.root(g)
        if not root: return dict(state=why)
        if self.running(g): return dict(state="running")
        units = {}
        for u, files in tracked(g, root).items():
            t = max(os.path.getmtime(p) for p in files.values())
            bad = False
            if g.get("magic"):
                for p in files.values():
                    with open(p, "rb") as f: bad = bad or f.read(len(g["magic"])) != g["magic"]
            units[u] = dict(hash=digest(files), when=time.strftime("%d %b %Y, %H:%M", time.localtime(t)), size=sum(os.path.getsize(p) for p in files.values()),
                            about=(g["desc"](root, u, files) if g.get("desc") else "") or "", odd=bad)
        return dict(state="ok", units=units)

    def get(self, key, unit):
        g = BYKEY[key]; root, why = self.root(g)
        if self.running(g): raise Oops("%s is open on the PC. Close it first." % g["name"])
        files = tracked(g, root)[unit]
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            for rel in sorted(files): z.write(files[rel], rel)
        return b.getvalue()

    def put(self, key, unit, blob, expect, want):
        """Replace one whole save. expect = hash this side must still have (None = nothing there), want = hash after."""
        g = BYKEY[key]; root, why = self.root(g)
        if not root: raise Oops("%s has no save folder there yet." % g["name"])
        if self.running(g): raise Oops("%s is open on the PC. Close it first." % g["name"])
        cur = tracked(g, root).get(unit, {})
        if (digest(cur) if cur else None) != expect: raise Oops("The %s save just changed. Run Sync Saves again." % g["name"])
        z = zipfile.ZipFile(io.BytesIO(blob)); names = z.namelist()
        if not names or z.testzip() or sum(i.file_size for i in z.infolist()) > MAX or not all(unit_ok(g, unit, n) for n in names):
            raise Oops("The %s save did not arrive in one piece. Nothing was changed." % g["name"])
        need = sum(i.file_size for i in z.infolist()) * 2 + 5 * 1024 * 1024
        if shutil.disk_usage(self.work).free < need: raise Oops("Not enough free space on the %s." % self.who)
        safe = re.sub(r"[^\w -]", "_", unit)
        bak = j(self.work, "backups", g["name"], safe, time.strftime("%Y-%m-%d %H%M%S")); n = 2
        while os.path.exists(bak): bak = re.sub(r"( \(\d+\))?$", " (%d)" % n, bak, count=1); n += 1
        os.makedirs(bak)
        for rel, p in cur.items():
            os.makedirs(os.path.dirname(j(bak, rel)), exist_ok=True); shutil.copy2(p, j(bak, rel))
        if cur and digest({r: j(bak, r) for r in cur}) != expect: raise Oops("Could not back up the old save. Nothing was changed.")
        # the note that lets a cut-off copy be undone next time
        write(j(self.work, "unfinished.json"), json.dumps(dict(root=root, backup=bak, files=sorted(cur), new=names, key=key, unit=unit)).encode())
        try:
            for nme in names:
                write(j(root, *nme.split("/")), z.read(nme))
            for rel, p in cur.items():
                if rel not in names: os.remove(p)
            now = tracked(g, root).get(unit, {})
            if digest(now) != want: raise Oops("The %s save did not copy right. The old one was put back." % g["name"])
        except Exception:
            self.recover(); raise
        os.remove(j(self.work, "unfinished.json"))
        if not cur: shutil.rmtree(bak, ignore_errors=True)
        self.prune(os.path.dirname(bak))
        return True

    def recover(self):
        f = j(self.work, "unfinished.json")
        if not os.path.isfile(f): return
        try: d = json.loads(open(f, encoding="utf-8").read())
        except ValueError: os.remove(f); return                       # the note itself was cut off, so nothing had been touched yet
        if not os.path.isdir(d["root"]): raise Oops("A half-done copy of %s can't be put right yet." % d["key"])
        for rel in d["files"]:
            with open(j(d["backup"], *rel.split("/")), "rb") as h: write(j(d["root"], *rel.split("/")), h.read())
        for rel in d["new"]:
            p = j(d["root"], *rel.split("/"))
            if rel not in d["files"] and os.path.isfile(p): os.remove(p)
            if os.path.isfile(p + ".r36tmp"): os.remove(p + ".r36tmp")
        os.remove(f); self.recovered.append(d["key"])

    @staticmethod
    def prune(d, keep=20):
        if not os.path.isdir(d): return
        for o in sorted(os.listdir(d))[:-keep]: shutil.rmtree(j(d, o), ignore_errors=True)

    def achievements(self, key):
        if self.ports is not None: return None
        import steamach
        try: a = steamach.achievements(os.environ.get("R36S_STATS") or j(steam_dir(), "appcache", "stats"), BYKEY[key]["appid"])
        except Exception: return None
        return a


def write(path, data):
    """Write a file so it is either the old one or the whole new one."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".r36tmp", "wb") as f: f.write(data); f.flush(); os.fsync(f.fileno())
    os.replace(path + ".r36tmp", path)


# ---------------------------------------------------------------- talking over Wi-Fi
def mac(key, *parts): return hmac.new(key, b"|".join(parts), hashlib.sha256).digest()


class Line(object):
    """A checked line: every message is signed and numbered, so nothing can be changed, repeated or made up."""
    def __init__(self, sock, key, caller):
        self.s = sock; sock.settimeout(20)
        mine = os.urandom(32); sock.sendall(b"R36S" + mine)
        head = self._read(36)
        if head[:4] != b"R36S": raise Oops("Something else answered.")
        theirs = head[4:]; a, b = (mine, theirs) if caller else (theirs, mine)
        me, them = (b"pc", b"r36s") if caller else (b"r36s", b"pc")
        sock.sendall(mac(key, me, a, b))
        if not hmac.compare_digest(self._read(32), mac(key, them, a, b)): raise Oops("The PC and this R36S don't share the same key. Run Set Up Sync Saves on the PC again.")
        self.k = mac(key, b"session", a, b); self.me, self.them = me, them; self.n = self.m = 0; sock.settimeout(1800 if caller else 90)   # the PC waits while the person picks a save

    def _read(self, n):
        out = b""
        while len(out) < n:
            c = self.s.recv(min(65536, n - len(out)))
            if not c: raise OSError("closed")
            out += c
        return out

    def send(self, head, blob=b""):
        h = json.dumps(head).encode(); body = struct.pack(">I", len(h)) + h + blob
        self.s.sendall(struct.pack(">I", len(body)) + body + mac(self.k, self.me, str(self.n).encode(), body)); self.n += 1

    def recv(self):
        n = struct.unpack(">I", self._read(4))[0]
        if n > MAX or n < 4: raise OSError("bad size")
        body = self._read(n)
        if not hmac.compare_digest(self._read(32), mac(self.k, self.them, str(self.m).encode(), body)): raise OSError("bad signature")
        self.m += 1; h = struct.unpack(">I", body[:4])[0]
        return json.loads(body[4:4 + h].decode()), body[4 + h:]


class Remote(object):
    """The PC side, as seen from the R36S."""
    def __init__(self, line): self.l = line

    def _ask(self, do, blob=b"", **kw):
        kw["do"] = do; self.l.send(kw, blob); h, b = self.l.recv()
        if h.get("error"): raise Oops(h["error"])
        return h.get("ok"), b

    def look(self, key): return self._ask("look", key=key)[0]
    def get(self, key, unit): return self._ask("get", key=key, unit=unit)[1]
    def put(self, key, unit, blob, expect, want): return self._ask("put", blob, key=key, unit=unit, expect=expect, want=want)[0]
    def achievements(self, key): return self._ask("ach", key=key)[0]


def serve(line, side):
    """PC: answer the R36S until it hangs up."""
    while True:
        try: h, blob = line.recv()
        except OSError: return
        try:
            do, key = h.get("do"), h.get("key")
            if key not in BYKEY: raise Oops("Unknown game.")
            if do == "look": line.send(dict(ok=side.look(key)))
            elif do == "get": line.send(dict(ok=True), side.get(key, h["unit"]))
            elif do == "put": line.send(dict(ok=side.put(key, h["unit"], blob, h["expect"], h["want"])))
            elif do == "ach": line.send(dict(ok=side.achievements(key)))
            else: raise Oops("Unknown request.")
        except Oops as e: line.send(dict(error=str(e)))
        except OSError as e: note("problem: %r" % e); line.send(dict(error="The PC could not read or write that save."))
        except Exception as e: note("problem: %r" % e); line.send(dict(error="Something went wrong on the PC."))


# ---------------------------------------------------------------- the sync itself
def sync(r36, pc, state, ui, save):
    """state = {"games": {game: {unit: hash}}, "ach": {game: [...]}}; save() is called after every finished copy"""
    lines = []; todo = False
    for g in GAMES:
        ui.busy(g["name"])
        a = r36.look(g["key"])
        if a["state"] == "notoncard": continue
        b = pc.look(g["key"]); lines.append(("game", g["name"]))
        if b["state"] == "running": lines.append(("warn", "It is open on the PC. Close it, then sync again.")); continue
        if a["state"] != "ok": lines.append(("warn", "No save on the R36S yet. Open it there and save inside the game first.")); continue
        if b["state"] != "ok": lines.append(("warn", "No save folder on your PC yet. Open it there once, through Steam.")); continue
        last = state["games"].setdefault(g["key"], {}); same = 0; units = sorted(set(a["units"]) | set(b["units"]))
        for u in units:
            x, y = a["units"].get(u), b["units"].get(u); hx, hy = x and x["hash"], y and y["hash"]; tag = "" if len(units) == 1 else re.sub(r"_\d+$", "", u) + ": "
            if hx == hy: last[u] = hx; same += 1; continue
            if (x and x["odd"]) or (y and y["odd"]): lines.append(("warn", tag + "The two versions of the game save differently, so I left it alone.")); continue
            if not y: way = "pc"
            elif not x: way = "r36s"
            elif last.get(u) == hy: way = "pc"
            elif last.get(u) == hx: way = "r36s"
            else: way = ui.pick(g["name"], u, x, y)
            if way is None: lines.append(("warn", tag + "Skipped. Both saves are untouched.")); continue
            try:
                if way == "pc": pc.put(g["key"], u, r36.get(g["key"], u), hy, hx); last[u] = hx; lines.append(("ok", tag + "R36S save copied to your PC.")); todo = True
                else: r36.put(g["key"], u, pc.get(g["key"], u), hx, hy); last[u] = hy; lines.append(("ok", tag + "PC save copied to the R36S."))
            except Oops as e: lines.append(("warn", tag + str(e))); continue
            save()
        if not units: lines.append(("", "No saves on either side yet. Save inside the game first." + (" Undertale saves at the yellow stars." if g["key"] == "undertale" else "")))
        elif same == len(units): lines.append(("ok", "Already the same."))
        ach = pc.achievements(g["key"])
        if ach:
            old = {x[0] for x in state["ach"].get(g["key"], []) if x[3]}; new = [x[1] for x in ach if x[3] and x[0] not in old]
            lines.append(("ach", "Achievements: %d of %d" % (sum(1 for x in ach if x[3]), len(ach))))
            if new and g["key"] in state["ach"]: lines.append(("new", "New: " + ", ".join(new[:6]) + (" and %d more" % (len(new) - 6) if len(new) > 6 else "")))
            state["ach"][g["key"]] = ach
        elif ach == []: lines.append(("ach", "This game has no Steam achievements."))
        save()
    if not lines: lines.append(("warn", "None of the games this works with are on the R36S yet."))
    if todo: lines += [("", ""), ("next", "Now open those games once on your PC, through Steam. That sends the save to Steam, and the game gives you the achievements it can.")]
    return lines


def load_state(path, kid):
    try:
        s = json.loads(open(path, encoding="utf-8").read())
        if s.get("pc") == kid: s.setdefault("games", {}); s.setdefault("ach", {}); return s
    except (OSError, ValueError): pass
    return dict(pc=kid, games={}, ach={})


def key_id(key): return hashlib.sha256(b"id" + key).hexdigest()[:16]


def read_key(path):
    try: k = bytes.fromhex(open(path).read().strip())
    except (OSError, ValueError): k = b""
    if len(k) != 32: raise Oops("This isn't set up yet. Put the card in your PC and run Set Up Sync Saves.")
    return k


# ---------------------------------------------------------------- the PC helper
def appdir():
    d = os.environ.get("R36S_APP") or j(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "R36S Sync")
    os.makedirs(d, exist_ok=True); return d


def note(msg):
    try:
        p = j(appdir(), "log.txt")
        if os.path.isfile(p) and os.path.getsize(p) > 200000: os.replace(p, p + ".old")
        with open(p, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S  ") + msg + "\n")
    except OSError: pass


def pc_side():
    w = os.environ.get("R36S_WORK") or j(os.path.dirname(HERE), "Save Backups", "Steam Sync")
    os.makedirs(w, exist_ok=True); return Side("PC", w)


def my_ips():
    try: ips = socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: ips = []
    return [i for i in ips if not i.startswith(("127.", "169.254."))]


def beacon(key, wait=3.0):
    """Ask 'is my R36S there?' on every network this PC is on. -> its address or None"""
    import select
    nonce = os.urandom(16); msg = b"R36S?" + key_id(key).encode() + nonce; socks = []
    try:
        for ip in my_ips() + ([os.environ["R36S_TEST_IP"]] if "R36S_TEST_IP" in os.environ else []):
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); socks.append(s)
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1); s.bind((ip, 0))
                for to in (ip.rsplit(".", 1)[0] + ".255", "255.255.255.255") if not ip.startswith("127.") else (ip,): 
                    try: s.sendto(msg, (to, PORT))
                    except OSError: pass
            except OSError: pass
        end = time.time() + wait
        while socks and time.time() < end:
            r = select.select(socks, [], [], max(0, end - time.time()))[0]
            for s in r:
                try: d, a = s.recvfrom(200)
                except OSError: continue
                if d[:5] == b"R36S!" and hmac.compare_digest(d[5:37], mac(key, b"here", nonce)): return a[0]
        if not socks: time.sleep(wait)
    finally:
        for s in socks: s.close()
    return None


def agent():
    lock = socket.socket()
    try: lock.bind(("127.0.0.1", PORT + 2))
    except OSError: return                                       # already running
    stop = j(appdir(), "stop")
    if os.path.exists(stop): os.remove(stop)
    note("helper started")
    while not os.path.exists(stop):
        try:
            key = read_key(j(appdir(), "key.txt")); ip = beacon(key)
            if ip:
                note("R36S found at " + ip)
                with socket.create_connection((ip, PORT), timeout=10) as s: serve(Line(s, key, True), pc_side())
                note("done")
        except Oops as e: note(str(e)); time.sleep(20)
        except Exception as e: note("problem: %r" % e); time.sleep(5)
        time.sleep(1)
    note("helper stopped")


# ---------------------------------------------------------------- the R36S button
def wifi_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1", 9)); ip = s.getsockname()[0]     # nothing is sent, this only asks which address would be used
    except OSError: ip = None
    finally: s.close()
    return None if not ip or (ip.startswith("127.") and "R36S_TEST_IP" not in os.environ) else ip


def wait_for_pc(key, ui, secs=60):
    """Listen until our own PC finds us. -> a checked Line, or None if stopped"""
    import select
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); t = socket.socket(); kid = key_id(key).encode()
    try:
        for s in (u, t): s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(("", PORT))
        t.listen(2); end = time.time() + secs
        while time.time() < end:
            if ui.waiting(int(end - time.time())): return None
            for s in select.select([u, t], [], [], 0.2)[0]:
                if s is u:
                    d, a = u.recvfrom(200)
                    if d[:5] == b"R36S?" and d[5:21] == kid and len(d) == 37: u.sendto(b"R36S!" + mac(key, b"here", d[21:]), a)
                else:
                    c, a = t.accept()
                    try: return Line(c, key, False)
                    except (OSError, Oops): c.close()
        raise Oops("Could not find your PC.")
    finally: u.close(); t.close()


def r36s_main():
    from r36ui import Screen
    ui = Screen(); base = HERE; key = None
    try:
        while True:
            c = ui.menu("Sync Saves", ["Sync now", "My achievements", "Close"], "Keeps your Steam saves the same on this R36S and your PC.")
            sf = j(base, "state.json")
            try:
                if c in (None, 2): return
                key = read_key(j(base, "key.txt")); state = load_state(sf, key_id(key))
                if c == 1:
                    have = [g for g in GAMES if state["ach"].get(g["key"])]
                    if not have: ui.page("My achievements", [("", "Sync once first, then your list shows up here.")]); continue
                    while True:
                        n = ui.menu("My achievements", ["%s   %d of %d" % (g["name"], sum(1 for x in state["ach"][g["key"]] if x[3]), len(state["ach"][g["key"]])) for g in have], "From Steam, as of your last sync.")
                        if n is None: break
                        a = sorted(state["ach"][have[n]["key"]], key=lambda x: not x[3])
                        ui.page(have[n]["name"], [l for x in a for l in ((("ok", "[x] " + x[1]) if x[3] else ("game", "[ ] " + x[1])), ("", "    " + x[2]))])
                    continue
                ui.busy("Checking Wi-Fi"); time.sleep(2)              # "Wi-Fi Off During Games" may be switching it off right now
                if not wifi_ip() or os.path.exists("/tmp/r36s-wifi-was-on"):
                    ui.busy("Turning Wi-Fi on")
                    if shutil.which("nmcli"): subprocess.call(["nmcli", "radio", "wifi", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    time.sleep(3)
                    for _ in range(35):
                        if wifi_ip(): break
                        time.sleep(1)
                    else: raise Oops("This R36S isn't on Wi-Fi. Plug the dongle into the OTG port. Then go to Options, Wifi, and join the same Wi-Fi as your PC.")
                line = wait_for_pc(key, ui)
                if not line: continue
                side = Side("R36S", base, os.path.dirname(base))
                save = lambda: write(sf, json.dumps(state).encode())
                try: res = sync(side, Remote(line), state, ui, save)
                finally:
                    line.s.close()
                    if hasattr(os, "sync"): os.sync()
                ui.page("Sync finished", res)
            except Oops as e:
                m = [("warn", str(e))]
                if "find your PC" in str(e): m += [("", ""), ("", "1. Turn your PC on and sign in."), ("", "2. Put both on the same Wi-Fi (not the guest one)."), ("", "3. Try again."), ("", ""), ("", "Still nothing? Put the card in your PC and run Sync Saves With Card In PC.")]
                ui.page("Sync Saves", m)
            except OSError as e:
                ui.page("Sync Saves", [("warn", "The Wi-Fi dropped or a file could not be read."), ("", "Your saves are safe. Try again."), ("", ""), ("", "(%s)" % e)])
    finally: ui.close()


# ---------------------------------------------------------------- PC: setup, off, card in PC
class Console(object):
    def busy(self, what): print("  " + what + "...")
    def pick(self, game, unit, x, y):
        print("\n  %s (%s) changed on both. Which one do you want to keep?\n" % (game, unit))
        for n, (who, s) in enumerate((("R36S", x), ("PC", y)), 1): print("    %d. The %s one   %s  %s" % (n, who, s["about"], "(saved %s)" % s["when"]))
        print("    3. Skip for now\n")
        while True:
            a = input("  Type 1, 2 or 3 and press Enter: ").strip()
            if a in ("1", "2", "3"): return {"1": "pc", "2": "r36s", "3": None}[a]


def find_card():
    if os.environ.get("R36S_CARD"): return os.environ["R36S_CARD"]
    if WIN:
        for d in "DEFGHIJKLMNOPQRSTUVWXYZ":
            r = d + ":\\"
            if os.path.isdir(j(r, "ports")) and (os.path.isdir(j(r, "tools", ".r36s")) or os.path.isdir(j(r, "gba"))): return r
    raise Oops("The R36S card isn't in this PC. Put it in, wait a few seconds, and run this again.\n  (If Windows says \"scan and fix\", pick Continue without scanning. Never format it.)")


def eject(card):
    if not WIN or not re.match(r"^[A-Z]:\\$", card): return
    print("\n  Ejecting the card safely...")
    ps = "$s=New-Object -ComObject Shell.Application; $i=$s.Namespace(17).ParseName('%s'); if($i){$i.InvokeVerb('Eject')}; Start-Sleep 5" % card[:2]
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(8):
        if not os.path.isdir(card): print("  The card is out safely. You can pull it now."); return
        time.sleep(1)
    print("  Windows is still using the card. Click the USB icon by the clock, pick Eject, then pull it.")


def off():
    if WIN:
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE) as k: winreg.DeleteValue(k, "R36S Sync Saves")
        except OSError: pass
    open(j(appdir(), "stop"), "w").close()
    for _ in range(40):                                          # wait until the helper has really stopped
        t = socket.socket()
        try: t.bind(("127.0.0.1", PORT + 2)); return
        except OSError: time.sleep(1)
        finally: t.close()


def setup():
    card = find_card(); dst = j(card, "ports", "syncsaves"); kf = j(appdir(), "key.txt")
    try: key = read_key(kf)
    except Oops: key = os.urandom(32); write(kf, key.hex().encode())
    print("  Card found at %s" % card)
    for f in ("syncsaves.py", "steamach.py", "r36ui.py"): write(j(dst, f), open(j(HERE, f), "rb").read().replace(b"\r\n", b"\n"))
    write(j(dst, "key.txt"), key.hex().encode())
    write(j(card, "ports", "Sync Saves.sh"), open(j(HERE, "Sync Saves.sh"), "rb").read().replace(b"\r\n", b"\n"))
    print("  Sync Saves is on the card (in Ports).")
    if WIN:
        import winreg
        off()
        os.remove(j(appdir(), "stop"))
        pyw = j(os.path.dirname(sys.executable), "pythonw.exe")
        if not os.path.isfile(pyw): raise Oops("Python on this PC is missing a piece (pythonw.exe).")
        cmd = '"%s" "%s" agent' % (pyw, j(HERE, "syncsaves.py"))
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run") as k: winreg.SetValueEx(k, "R36S Sync Saves", 0, winreg.REG_SZ, cmd)
        subprocess.Popen([pyw, j(HERE, "syncsaves.py"), "agent"], cwd=HERE, creationflags=0x00000008, close_fds=True)
        time.sleep(3)
        t = socket.socket()
        try: t.bind(("127.0.0.1", PORT + 2)); ok = False
        except OSError: ok = True
        finally: t.close()
        if not ok: raise Oops("The helper did not start. See log.txt in the R36S Sync folder (type %LOCALAPPDATA% in the Start menu to find it).")
        print("  The PC helper is running, and will start with Windows.")
    eject(card)


def card_sync():
    card = find_card(); base = j(card, "ports", "syncsaves"); kf = j(appdir(), "key.txt"); key = read_key(kf)
    os.makedirs(base, exist_ok=True); sf = j(base, "state.json"); state = load_state(sf, key_id(key)); print("  Card found at %s\n" % card)
    res = sync(Side("card", base, j(card, "ports")), pc_side(), state, Console(), lambda: write(sf, json.dumps(state).encode()))
    print("")
    for k, t in res: print(("\n  " if k == "game" else "    " if t else "") + t)
    eject(card)


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "agent": return agent()
    if what == "r36s": return r36s_main()
    try:
        if what == "setup": setup()
        elif what == "card": card_sync()
        elif what == "off": off(); print("  Sync Saves is off on this PC. Your saves and backups are untouched.")
        else: print(__doc__)
    except Oops as e: print("\n  " + str(e)); return 1
    except (EOFError, KeyboardInterrupt): print("\n  Stopped. Nothing half-done is left behind."); return 1


if __name__ == "__main__": sys.exit(main())
