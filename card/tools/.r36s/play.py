#!/usr/bin/env python3
"""Play modes: starts games with a twist, cheats, a countdown, turns and so on.
The menu writes the job to /tmp/r36s-play/job.json and runs this. Everything is passed to RetroArch as a
temporary extra config, so your own settings are never changed."""
import os, re, sys, json, glob, time, shutil, socket, subprocess, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import launcher

ARK = os.environ.get("ARK_HOME", "/home/ark")
TOOLS = os.path.dirname(HERE)
TMP = os.environ.get("R36S_PLAY_TMP", "/tmp/r36s-play")
JOB, RESULT = TMP + "/job.json", TMP + "/result.json"
SCORES = os.path.join(TOOLS, "Score Attack")
PORT = 55355
TWISTS = {  # shader: (name, icon, colour, what it does)
    "mirror": ("Mirror World", "undo-2", "blue", "Everything is flipped. Levels you know by heart are new again"),
    "flip": ("Upside Down", "refresh-cw", "orange", "The ceiling is the floor"),
    "torch": ("Torchlight", "flame", "orange", "You only see what your torch lights up"),
    "neon": ("Neon", "zap", "pink", "Glowing outlines in the dark"),
    "peagreen": ("Pea Green", "gamepad-2", "green", "Any game as if it ran on the first Game Boy"),
    "film": ("Silent Film", "video", "gray", "Black and white, scratches and flicker"),
    "underwater": ("Underwater", "fish", "teal", "Waves and light from above"),
    "comic": ("Comic Book", "book-open", "yellow", "Ink lines and printed dots"),
    "redboy": ("Red and Black", "eye", "red", "Like a certain 1995 headache"),
    "bigpix": ("Giant Pixels", "grid-3x3", "indigo", "An 80 by 60 screen. Good luck"),
}
SPEEDS = {"train60": ("60%", 0.6), "train70": ("70%", 0.7), "train80": ("80%", 0.8), "train90": ("90%", 0.9), "slow": ("Slow motion", 0.7), "fast": ("Turbo", 1.3), "crazy": ("Crazy fast", 1.75)}
CORENAME = {"gambatte": "Gambatte", "mgba": "mGBA", "gpsp": "gpSP", "snes9x": "Snes9x", "snes9x2002": "Snes9x 2002", "snes9x2005": "Snes9x 2005", "snes9x2005_plus": "Snes9x 2005 Plus", "snes9x2010": "Snes9x 2010",
            "fceumm": "FCEUmm", "nestopia": "Nestopia", "quicknes": "QuickNES", "genesis_plus_gx": "Genesis Plus GX", "picodrive": "PicoDrive", "gearsystem": "Gearsystem", "smsplus": "SMS Plus GX", "pcsx_rearmed": "PCSX-ReARMed",
            "mednafen_pce_fast": "Beetle PCE Fast", "tgbdual": "TGB Dual", "prosystem": "ProSystem", "fbneo": "FinalBurn Neo", "mame2003_plus": "MAME 2003-Plus", "vba_next": "VBA Next", "vbam": "VBA-M"}
SMOOTH = {  # core options that take away the original hardware's flicker and slowdown
    "snes9x_reduce_sprite_flicker": "enabled", "snes9x_overclock_superfx": "200%", "snes9x_overclock_cycles": "compatible", "snes9x_2010_overclock": "20 MHz", "snes9x_2010_reduce_sprite_flicker": "enabled",
    "snes9x_2005_overclock_cycles": "compatible", "snes9x_2005_reduce_sprite_flicker": "enabled", "nestopia_nospritelimit": "enabled", "nestopia_overclock": "2x", "fceumm_nospritelimit": "enabled", "fceumm_overclocking": "2x-Postrender",
    "quicknes_no_sprite_limit": "enabled", "genesis_plus_gx_no_sprite_limit": "enabled", "genesis_plus_gx_overclock": "150%", "picodrive_sprlim": "enabled", "picodrive_overclk68k": "+50%",
    "sgx_nospritelimit": "enabled", "pce_fast_nospritelimit": "enabled", "pce_nospritelimit": "enabled", "smsplus_no_sprite_limit": "enabled"}
HD = {  # the emulators' own sharper 3D and full-size picture options
    "pcsx_rearmed_neon_enhancement_enable": "enabled", "pcsx_rearmed_neon_enhancement_no_main": "enabled", "pcsx_rearmed_dithering": "disabled", "pcsx_rearmed_show_overscan": "disabled",
    "parallel-n64-screensize": "640x480", "mupen64plus-43screensize": "640x480", "reicast_internal_resolution": "640x480", "flycast_internal_resolution": "640x480", "yabasanshiro_resolution_mode": "2x"}
CONF = ARK + "/.config"
ALWAYS, MIXES = CONF + "/r36s-always.txt", CONF + "/r36s-journal.json"
STARTS, NET, SWAP = CONF + "/r36s-starts", CONF + "/r36s-net", CONF + "/r36s-swap"
RID = {"b": 0, "y": 1, "select": 2, "start": 3, "up": 4, "down": 5, "left": 6, "right": 7, "a": 8, "x": 9, "l": 10, "r": 11, "l2": 12, "r2": 13, "l3": 14, "r3": 15}
HANDS = {"right": ({"r": 8, "r2": 0, "r3": 3}, 2), "left": ({"l": 8, "l2": 0, "l3": 3}, 1)}       # one hand: (extra buttons, which stick moves)
LOG = []


def log(*a):
    LOG.append(time.strftime("%H:%M:%S ") + " ".join(map(str, a)))


# ------------------------------------------------------------------ talking to RetroArch
def send(cmd, wait=0.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.settimeout(wait or 0.2); s.sendto((cmd + "\n").encode("utf-8"), ("127.0.0.1", PORT))
        if wait: return s.recv(4096).decode("utf-8", "replace")
    except OSError: pass
    finally: s.close()
    return ""


def status(): return send("GET_STATUS", 0.4)


# ------------------------------------------------------------------ one game
def command(rom):
    cmd, name, sysn = launcher.build(rom)
    m = re.search(r"(\S*/(retroarch(?:32)?))\s+-L\s+(\S+?/(\w+)_libretro\.so)", cmd or "")
    if not m: return None
    return dict(cmd=cmd, name=name, sys=sysn, bin=m.group(1), flavour=m.group(2), so=m.group(3), core=m.group(4), end=m.end())


def supports(rom):
    try: return command(rom) is not None
    except Exception: return False


def core_name(c):
    """The core's own name (RetroArch uses it for its folders)."""
    code = ("import ctypes,sys\nclass I(ctypes.Structure): _fields_=[('n',ctypes.c_char_p),('v',ctypes.c_char_p),('e',ctypes.c_char_p),('f',ctypes.c_bool),('b',ctypes.c_bool)]\n"
            "l=ctypes.CDLL(sys.argv[1]);i=I();l.retro_get_system_info(ctypes.byref(i));print(i.n.decode())")
    try:
        n = subprocess.run([sys.executable, "-c", code, c["so"]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=6, universal_newlines=True).stdout.strip().splitlines()
        if n and n[-1]: return n[-1]
    except Exception: pass
    return CORENAME.get(c["core"], c["core"])


def cfg_get(txt, k):
    m = re.findall(r'^\s*%s\s*=\s*"?([^"\n]*)"?' % re.escape(k), txt, re.M); return m[0].strip() if m else ""


def read(p):
    try: return open(p, encoding="utf-8", errors="replace").read()
    except OSError: return ""


def expand(p, base): return p.replace("~", ARK, 1) if p.startswith("~") else os.path.join(base, p[2:]) if p.startswith(":/") else p


def find_saves(rom, exts):
    """This game's own files, wherever this RetroArch keeps them (next to the game, in a folder per emulator, or in its own folders)."""
    d, stem = os.path.dirname(rom), os.path.splitext(os.path.basename(rom))[0]; out = []
    pl = [d, d + "/*"] + [ARK + "/.config/%s/%s%s" % (f, k, s) for f in ("retroarch", "retroarch32") for k in ("saves", "states") for s in ("", "/*")]
    for p in pl:
        for f in glob.glob(p.replace("[", "[[]") + "/" + glob.escape(stem) + ".*") if "[" in p else glob.glob(p + "/" + glob.escape(stem) + ".*"):
            if re.search(exts, f[len(os.path.dirname(f)) + 1 + len(stem):], re.I) and os.path.isfile(f): out.append(f)
    return sorted(set(out), key=lambda f: -os.path.getmtime(f))


def special(rom):
    """'mouse', 'scope' or 'zapper' for games that ignore normal buttons (mousegames.txt), else ''."""
    parts = [p.lower() for p in os.path.dirname(rom).split("/")]; stem = os.path.splitext(os.path.basename(rom))[0].lower()
    for l in read(HERE + "/mousegames.txt").splitlines():
        a = l.split("|", 2)
        if len(a) == 3 and not l.startswith("#") and set(a[0].split(",")) & set(parts) and re.search(a[2], stem, re.I): return a[1]
    return ""


# (port, device number, settings of the emulator) per emulator
GUNS = {("mouse", "snes9x"): (1, 2, {}), ("mouse", "snes9x2010"): (1, 2, {}), ("scope", "snes9x"): (2, 260, {"snes9x_lightgun_mode": "Lightgun", "snes9x_superscope_crosshair": "4", "snes9x_superscope_color": "Red"}),
        ("zapper", "fceumm"): (2, 258, {"fceumm_zapper_mode": "mouse", "fceumm_show_crosshair": "enabled"}), ("zapper", "nestopia"): (2, 262, {"nestopia_zapper_device": "lightgun", "nestopia_show_crosshair": "enabled"})}


def needs_remap(job): return any(job.get(k) for k in ("gun", "side", "pad", "stick", "hand", "fire", "combo", "zoom")) or job.get("twist") in ("mirror", "flip")


def remap(txt, job):
    """Your own button layout for this emulator, plus the changes for this game."""
    m = {b: int(cfg_get(txt, "input_player1_btn_" + b)) if re.match(r"-?\d+$", cfg_get(txt, "input_player1_btn_" + b)) else i for b, i in RID.items()}
    mode = cfg_get(txt, "input_player1_analog_dpad_mode") or "1"
    for on, b in ((job.get("fire") or job.get("combo"), "r2"), (job.get("combo"), "l2"), (job.get("zoom"), "r3")):       # these buttons get a new job, so the game must not see them
        if on: m[b] = -1
    if job.get("hand") in HANDS: m.update(HANDS[job["hand"]][0]); mode = str(HANDS[job["hand"]][1])
    for b, t in (job.get("pad") or {}).items():
        if b in RID and t in RID: m[b] = RID[t]
        elif b in RID and t == "none": m[b] = -1
    if job.get("stick"): mode = {"dpad": "1", "stick": "0", "right": "2"}.get(job["stick"], mode)
    turn = {}
    if job.get("side") == "cw": turn = {6: 4, 4: 7, 7: 5, 5: 6}          # held with the left side up
    if job.get("side") == "ccw": turn = {7: 4, 5: 7, 6: 5, 4: 6}         # held with the right side up
    if job.get("twist") == "mirror": turn = {6: 7, 7: 6}
    if job.get("twist") == "flip": turn = {6: 7, 7: 6, 4: 5, 5: 4}
    if job.get("gun"):
        port, dev = job["gun"][:2]
        if port == 1: mode = "0"
        txt = re.sub(r"(?m)^\s*input_libretro_device_p%d\s*=.*\n?" % port, "", txt + "\n") + 'input_libretro_device_p%d = "%d"\n' % (port, dev)
    rest = [l for l in txt.splitlines() if l.strip() and not re.match(r"\s*input_player1_(btn_(%s)|analog_dpad_mode)\s*=" % "|".join(RID), l)]
    return "\n".join(rest + ['input_player1_analog_dpad_mode = "%s"' % mode] + ['input_player1_btn_%s = "%d"' % (b, turn.get(i, i)) for b, i in m.items()]) + "\n"


def shader(job, T, zoom=True, name="look"):
    """Stacks the chosen looks into one preset. Colours first, then the twist, then the sharpest way to fill the screen."""
    tw = job.get("twist") if job.get("twist") in TWISTS else None; P = []; d = os.path.join(HERE, "twists") + "/"
    if job.get("true"): P.append((d + "look-true.glsl", "false", "source", "1.0"))
    if str(job.get("bright", "")) in ("1", "2"): P.append((d + "look-bright%s.glsl" % job["bright"], "false", "source", "1.0"))
    if str(job.get("cblind", "")) in ("1", "2", "3"): P.append((d + "look-cb%s.glsl" % job["cblind"], "false", "source", "1.0"))
    if job.get("side") == "ccw": P.append((d + "look-turn.glsl", "false", "source", "1.0"))
    if tw: P.append((d + tw + ".glsl", "true" if tw in ("film", "underwater", "comic", "bigpix") else "false", "viewport", "1.0"))
    z = float(job.get("zoom") or 1) if zoom else 1.0
    if job.get("clear") == "smooth" and not tw: P += [(d + "look-epx.glsl", "false", "source", "2.0")] * 2
    if z > 1 or not tw and (P or job.get("clear") or job.get("zoom")):
        x, y = {"top": (0.5, 0.0), "bottom": (0.5, 1.0), "left": (0.0, 0.5), "right": (1.0, 0.5)}.get(job.get("zpos"), (0.5, 0.5)); f = "%s/%s-clear.glsl" % (T, name)
        open(f, "w").write("#define ZOOM %.3f\n#define ZX %.2f\n#define ZY %.2f\n" % (z, x, y) + read(d + "look-clear.glsl")); P.append((f, "true", "viewport", "1.0"))
    if not P: return ""
    f = "%s/%s.glslp" % (T, name)
    open(f, "w").write('shaders = "%d"\n' % len(P) + "".join('shader%d = "%s"\nfilter_linear%d = "%s"\nscale_type%d = "%s"\nscale%d = "%s"\n' % (i, a, i, b, i, c, i, e) for i, (a, b, c, e) in enumerate(P)))
    return f


def state_home(rom, c):
    """Where this RetroArch keeps the save states of this game."""
    old = find_saves(rom, r"^\.state(\d*|\.auto)$")
    if old: return os.path.dirname(old[0])
    base = ARK + "/.config/" + c["flavour"]; own = read(base + "/retroarch.cfg")
    d = os.path.dirname(rom) if cfg_get(own, "savestates_in_content_dir") == "true" else expand(cfg_get(own, "savestate_directory") or "~/.config/%s/states" % c["flavour"], base)
    return os.path.join(d, core_name(c)) if cfg_get(own, "sort_savestates_enable") == "true" else d


def put_back(rom, c, T, skip_auto=False):
    """Save states made while playing go to their normal place."""
    stem = os.path.splitext(os.path.basename(rom))[0]; home = state_home(rom, c)
    for f in glob.glob(glob.escape(T + "/states/" + stem) + ".state*"):
        if skip_auto and ".state.auto" in f: continue
        t = os.path.join(home, os.path.basename(f))
        if not os.path.exists(t) or os.path.getmtime(f) > os.path.getmtime(t) + 1:
            try: os.makedirs(home, exist_ok=True); shutil.copy2(f, t)
            except OSError as e: log("could not keep", f, e)


class SafetyNet:
    """Every minute: a save state with a picture, kept apart from your own ones. The last 10 stay."""
    def __init__(self, run, every=int(os.environ.get("R36S_NET_EVERY", "60"))):
        self.r, self.every, self.next = run, every, time.time() + every; stem = os.path.splitext(os.path.basename(run.rom))[0]
        self.src = "%s/states/%s.state" % (run.T, stem); self.dst = "%s/%s/%s" % (NET, run.c["sys"], stem); os.makedirs(self.dst, exist_ok=True)

    def files(self): return {f: os.path.getmtime(f) for f in glob.glob(glob.escape(self.src) + "*") if re.search(r"\.state\d*(\.png)?$", f)}

    def tick(self):
        if time.time() < self.next: return
        self.next = time.time() + self.every; B = self.r.T + "/net"; shutil.rmtree(B, ignore_errors=True); os.makedirs(B); was = self.files()
        for f in was: shutil.copy2(f, B)
        send("SAVE_STATE"); t = time.time(); new = {}
        while time.time() - t < 4:
            time.sleep(0.25); new = {f: m for f, m in self.files().items() if was.get(f) != m}
            if any(not f.endswith(".png") for f in new) and any(f.endswith(".png") for f in new): break
        time.sleep(0.3); stamp = time.strftime("%Y%m%d-%H%M%S")
        for f in new:
            shutil.move(f, "%s/%s.state%s" % (self.dst, stamp, ".png" if f.endswith(".png") else "")); b = os.path.join(B, os.path.basename(f))
            if os.path.exists(b): shutil.copy2(b, f)                 # your own save in that slot comes back
        L = sorted(glob.glob(glob.escape(self.dst) + "/*.state"))
        for f in L[:-10]:
            for e in ("", ".png"):
                if os.path.exists(f + e): os.remove(f + e)


def prepare(c, rom, job, n=0):
    """Writes the temporary config. Returns the extra RetroArch arguments."""
    base = ARK + "/.config/" + c["flavour"]; own = read(base + "/retroarch.cfg"); T = "%s/%d" % (TMP, n)
    shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    stem = os.path.splitext(os.path.basename(rom))[0]; lib = core_name(c); x = []
    def put(k, v): x.append('%s = "%s"' % (k, v))
    for k, v in (("config_save_on_exit", "false"), ("network_cmd_enable", "true"), ("network_cmd_port", PORT), ("quit_press_twice", "false"), ("video_font_enable", "true"), ("menu_show_load_content_animation", "false")): put(k, v)
    args = []
    sh = shader(job, T)
    if sh: put("video_shader_enable", "true"); args.append("--set-shader=" + sh)
    if job.get("side"): put("video_allow_rotate", "false"); put("aspect_ratio_index", "0"); put("video_force_aspect", "true")
    if needs_remap(job):
        src = expand(cfg_get(own, "input_remapping_directory") or base + "/config/remaps", base); folder = os.path.basename(os.path.dirname(rom))
        t = remap(next((t for t in (read("%s/%s/%s.rmp" % (src, lib, z)) for z in (stem, folder, lib)) if t), ""), job)
        os.makedirs("%s/remaps/%s" % (T, lib)); open("%s/remaps/%s/%s.rmp" % (T, lib, stem), "w").write(t)
        put("input_remapping_directory", T + "/remaps"); put("input_remap_binds_enable", "true"); put("auto_remaps_enable", "true")
    if job.get("gun"):
        port, dev = job["gun"][:2]; put("input_libretro_device_p%d" % port, dev); put("input_player%d_mouse_index" % port, 0)
        for k, v in (("trigger", "1"), ("offscreen_shot", "nul"), ("aux_a", "2"), ("start", "nul")): put("input_player%d_gun_%s_mbtn" % (port, k), v)
        if cfg_get(own, "input_driver") not in ("udev", "x", "sdl2", "wayland"): put("input_driver", "udev")
    if job.get("speed") in SPEEDS:
        v = SPEEDS[job["speed"]][1]
        put("fastforward_ratio", "%.2f" % max(1.0, v)); put("slowmotion_ratio", "%.2f" % max(1.0, 1 / v)); put("fastforward_frameskip", "false")
    if job.get("quick"): put("run_ahead_enabled", "true"); put("run_ahead_frames", "1"); put("run_ahead_secondary_instance", "false")
    if job.get("smooth") or job.get("palette") or job.get("hd") or (job.get("gun") and job["gun"][2]):
        glob_opt = expand(cfg_get(own, "core_options_path"), base) if cfg_get(own, "core_options_path") else base + "/retroarch-core-options.cfg"
        o = {}
        for p in (glob_opt, "%s/config/%s/%s.opt" % (base, lib, lib), "%s/config/%s/%s.opt" % (base, lib, os.path.basename(os.path.dirname(rom))), "%s/config/%s/%s.opt" % (base, lib, stem)):
            o.update(re.findall(r'^\s*(\S+)\s*=\s*"?([^"\n]*?)"?\s*$', read(p), re.M))
        if job.get("smooth"): o.update(SMOOTH)
        if job.get("hd"): o.update(HD)
        if job.get("gun"): o.update(job["gun"][2])
        if job.get("palette"): o.update({"gambatte_gb_colorization": "internal", "gambatte_gb_internal_palette": job["palette"]})
        open(T + "/core.opt", "w").write("".join('%s = "%s"\n' % kv for kv in sorted(o.items())))
        put("global_core_options", "true"); put("core_options_path", T + "/core.opt"); put("game_specific_options", "false")
    if job.get("cheats"):
        os.makedirs("%s/cheats/%s" % (T, lib)); L = ["cheats = %d" % len(job["cheats"])]
        for i, (d, kv) in enumerate(job["cheats"]):
            L.append('cheat%d_desc = "%s"' % (i, d.replace('"', "'"))); L.append("cheat%d_enable = true" % i)
            L += ['cheat%d_%s = "%s"' % (i, k, v) for k, v in kv.items() if k not in ("desc", "enable")]
        open("%s/cheats/%s/%s.cht" % (T, lib, stem), "w").write("\n".join(L) + "\n")
        put("cheat_database_path", T + "/cheats"); put("apply_cheats_after_load", "true"); put("apply_cheats_after_toggle", "true")
    if job.get("cheats") or job.get("begin"):                            # a copy of the save from before, just in case
        for f in find_saves(rom, r"^\.(srm|sav|state|state\.auto)$")[:4]:
            keep = os.path.join(os.path.dirname(TOOLS), "backups/snapshots/%s/%s/%s-before" % (c["sys"], stem, time.strftime("%Y%m%d-%H%M%S")))
            try: os.makedirs(keep, exist_ok=True); shutil.copy2(f, keep)
            except OSError: pass
        for old in sorted(glob.glob(glob.escape(os.path.join(os.path.dirname(TOOLS), "backups/snapshots/%s/%s" % (c["sys"], stem))) + "/*-before*"))[:-5]: shutil.rmtree(old, ignore_errors=True)
    if job.get("isolate") or job.get("state"):
        for k in ("sort_savefiles_enable", "sort_savestates_enable", "sort_savefiles_by_content_enable", "sort_savestates_by_content_enable", "savefiles_in_content_dir", "savestates_in_content_dir", "savestate_auto_save"): put(k, "false")
        os.makedirs(T + "/saves"); os.makedirs(T + "/states"); put("savefile_directory", T + "/saves"); put("savestate_directory", T + "/states")
        sv = find_saves(rom, r"^\.(srm|sav)$")
        if sv: shutil.copy2(sv[0], "%s/saves/%s%s" % (T, stem, os.path.splitext(sv[0])[1]))
        put("savestate_auto_load", "true" if job.get("state") else "false")
        if job.get("state"):
            for e in (".state.auto", ".state"): shutil.copy2(job["state"], "%s/states/%s%s" % (T, stem, e))
    elif job.get("begin") or job.get("net") or job.get("setstart") or job.get("mode") == "swap":
        # the real saves are used; save states work on copies in a folder of ours and are put back afterwards
        os.makedirs(T + "/states")
        for k in ("sort_savestates_enable", "sort_savestates_by_content_enable", "savestates_in_content_dir"): put(k, "false")
        put("savestate_directory", T + "/states"); put("savestate_thumbnail_enable", "true"); put("block_sram_overwrite", "true")
        for f in find_saves(rom, r"^\.state(\d*|\.auto)(\.png)?$"):
            t = T + "/states/" + os.path.basename(f)
            if not os.path.exists(t): shutil.copy2(f, t)
        auto = "%s/states/%s.state.auto" % (T, stem)
        if job.get("begin") and os.path.exists(job["begin"]): shutil.copy2(job["begin"], auto); put("savestate_auto_load", "true")
        if job.get("setstart"): put("savestate_auto_save", "true"); put("savestate_auto_load", "false")
        if job.get("mode") == "swap":
            keep = "%s/%s-%s.state" % (SWAP, c["sys"], stem); put("savestate_auto_save", "true"); put("savestate_auto_load", "true")
            if os.path.exists(keep): shutil.copy2(keep, auto)
        if job.get("net"): put("notification_show_save_state", "false")
    if job.get("shotdir"):
        os.makedirs(job["shotdir"], exist_ok=True)
        for k in ("sort_screenshots_by_content_enable", "screenshots_in_content_dir"): put(k, "false")
        put("video_gpu_screenshot", "false"); put("notification_show_screenshot", "false"); put("screenshot_directory", job["shotdir"]); put("auto_screenshot_filename", "true")
    if job.get("mode") == "score":
        d = os.path.join(SCORES, stem); os.makedirs(d, exist_ok=True)
        for k in ("sort_screenshots_by_content_enable", "screenshots_in_content_dir"): put(k, "false")
        put("video_gpu_screenshot", "false"); put("notification_show_screenshot", "false"); put("screenshot_directory", d); put("auto_screenshot_filename", "true")
    open(T + "/extra.cfg", "w").write("\n".join(x) + "\n")
    return ["--appendconfig=" + T + "/extra.cfg"] + args


def hook(ev, rom):
    p = ARK + "/.emulationstation/scripts/game-%s/r36s.sh" % ev
    if os.path.isfile(p): subprocess.call(["/bin/bash", p, rom], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class Run:
    def __init__(self, rom, job, n=0):
        self.rom, self.job, self.c = rom, job, command(rom); self.ok = False
        if not self.c: raise RuntimeError("not a RetroArch game")
        kind = special(rom)
        if kind and (kind, self.c["core"]) not in GUNS:                  # this emulator has no mouse or light gun: use one that does
            for (k, core) in GUNS:
                so = os.path.join(os.path.dirname(self.c["so"]), core + "_libretro.so")
                if k == kind and os.path.exists(so.replace("~", ARK)):
                    c = self.c; d = len(so) - len(c["so"]); self.c = dict(c, cmd=c["cmd"].replace(c["so"], so, 1), so=so, core=core, end=c["end"] + d); break
        if (kind, self.c["core"]) in GUNS: job = self.job = dict(job, gun=GUNS[(kind, self.c["core"])], fire=None, combo=None)
        extra = prepare(self.c, rom, job, n); c = self.c; self.T = "%s/%d" % (TMP, n); self.net = None; self.hooks = not job.get("nohooks")
        extra += job.get("args", [])
        cmd = c["cmd"][:c["end"]] + "".join(" '%s'" % a.replace("'", "'\\''") for a in extra) + c["cmd"][c["end"]:]
        w = read(c["bin"])[:4000] if os.path.isfile(c["bin"]) and open(c["bin"], "rb").read(2) == b"#!" else ""      # a small script around the real program?
        if w and "$@" not in w and "$*" not in w:
            real = "/opt/%s/bin/%s" % (c["flavour"], c["flavour"])
            if os.path.exists(real): cmd = cmd.replace(c["bin"] + " -L", real + " -L", 1)
        log("start", cmd)
        if self.hooks: hook("start", rom)
        self.mouse_ok = False
        if job.get("gun"): self.mouse()
        self.t0 = time.time()
        self.p = subprocess.Popen(["/bin/bash", "-c", cmd], stdin=subprocess.DEVNULL)
        while time.time() - self.t0 < 40 and self.p.poll() is None:
            if "PLAYING" in status(): self.ok = True; break
            time.sleep(0.4)
        log("running" if self.ok else "did not answer", "after %.1fs" % (time.time() - self.t0))
        if self.ok:
            time.sleep(1.2)
            if job.get("gun"): send("SHOW_MSG " + "The stick mouse could not start - see tools/play-log.txt" if not self.mouse_ok else "SHOW_MSG " + {"mouse": "Stick or D-pad: move the mouse   A: click   B: right click", "scope": "Stick or D-pad: aim   A: shoot   B: second button"}.get(kind, "Stick or D-pad: aim   A: shoot   Start and Select work as usual"))
            if job.get("speed") in SPEEDS: send("FAST_FORWARD" if SPEEDS[job["speed"]][1] > 1 else "SLOWMOTION")
        elif self.p.poll() is not None and time.time() - self.t0 < 15:        # it closed straight away: start the game the normal way instead
            log("closed early with code", self.p.returncode, "- starting normally"); self.p = subprocess.Popen(["/bin/bash", "-c", c["cmd"]], stdin=subprocess.DEVNULL)
        self.t1 = time.time()
        if self.ok and job.get("net"): self.net = SafetyNet(self)
        if self.ok: self.helper()

    def mouse(self):
        """The stick becomes a mouse before the game starts, so the emulator finds it."""
        self.mf = self.T + "/mouse.json"; json.dump({"speed": 1}, open(self.mf, "w")); pre = [] if os.geteuid() == 0 else ["sudo", "-n"]
        try: subprocess.Popen(pre + [sys.executable, HERE + "/virtualmouse.py", self.mf], stdin=subprocess.DEVNULL, stdout=open(TMP + "/mouse.log", "w"), stderr=subprocess.STDOUT)
        except OSError as e: log("stick mouse", e); return
        t = time.time()
        while time.time() - t < 4 and not os.path.exists(self.mf + ".ready"): time.sleep(0.05)
        self.mouse_ok = bool(read(self.mf + ".ready")); log("stick mouse", read(self.mf + ".ready") or "not ready: " + read(TMP + "/mouse.log")[-300:])

    def helper(self):
        j = self.job; want = {k: j[k] for k in ("fire", "combo", "cbtn") if j.get(k)}
        if j.get("zoom"): want.update(zoom=1, shader_zoom=self.T + "/look.glslp", shader_plain=shader(j, self.T, False, "plain"))
        if j.get("mode") == "swap": want["swap"] = TMP + "/swap"
        self.hf = self.T + "/pad.json"
        if not want: return
        json.dump(want, open(self.hf, "w")); pre = [] if os.geteuid() == 0 else ["sudo", "-n"]
        try: subprocess.Popen(pre + [sys.executable, HERE + "/padhelper.py", self.hf], stdin=subprocess.DEVNULL, stdout=open(TMP + "/pad.log", "w"), stderr=subprocess.STDOUT)
        except OSError as e: log("button helper", e)

    def alive(self): return self.p.poll() is None
    def played(self): return time.time() - self.t1

    def wait(self, secs=None, tick=None):
        """Waits; returns True if the time ran out, False if the player quit."""
        while self.alive():
            if secs is not None and self.played() >= secs: return True
            if tick: tick(self.played())
            if self.net: self.net.tick()
            time.sleep(0.1)
        return False

    def stop(self):
        for _ in range(3):
            if not self.alive(): break
            send("QUIT"); t = time.time()
            while self.alive() and time.time() - t < 4: time.sleep(0.1)
        if self.alive():
            log("had to close it"); subprocess.call(["pkill", "-x", self.c["flavour"]])
            try: self.p.wait(6)
            except subprocess.TimeoutExpired: self.p.kill()

    def done(self):
        for a in ("hf", "mf"):
            try: os.remove(getattr(self, a))
            except (OSError, AttributeError): pass
        if os.path.isdir(self.T + "/states") and not (self.job.get("isolate") or self.job.get("state")) and self.job.get("mode") != "swap": put_back(self.rom, self.c, self.T, self.job.get("setstart"))
        if self.hooks: hook("end", self.rom)
        log("ended after %.0fs" % (time.time() - self.t0))


def countdown(total, label):
    said = set()
    def tick(t):
        left = total - t
        for at in (60, 30, 10, 5, 4, 3, 2, 1):
            if left <= at and at not in said and total > at + 4:
                said.update(a for a in (60, 30, 10, 5, 4, 3, 2, 1) if a >= at)
                send("SHOW_MSG " + (label % ("%d seconds" % at) if at >= 10 else "%d..." % at)); break
    return tick


# ------------------------------------------------------------------ the modes
def start_file(sysn, rom): return "%s/%s/%s.state" % (STARTS, sysn, os.path.splitext(os.path.basename(rom))[0])


def solo(job):
    rom = job["roms"][0]
    if job.get("start"):
        f = start_file(os.path.basename(os.path.dirname(rom)), rom)
        if os.path.exists(f) and not job.get("begin"): job["begin"] = f
    r = Run(rom, job)
    if job.get("say"): send("SHOW_MSG " + job["say"])
    r.wait(job.get("secs"), countdown(job["secs"], "%s left") if job.get("secs") else None)
    if r.alive(): r.stop()
    r.done(); res = dict(mins=int(r.played() // 60), ok=r.ok, secs=int(r.played()))
    if job.get("setstart"):
        a = "%s/states/%s.state.auto" % (r.T, os.path.splitext(os.path.basename(rom))[0]); f = start_file(os.path.basename(os.path.dirname(rom)), rom); res["set"] = os.path.exists(a)
        if res["set"]:
            os.makedirs(os.path.dirname(f), exist_ok=True); shutil.copy2(a, f)
            if os.path.exists(a + ".png"): shutil.copy2(a + ".png", f + ".png")
    return res


def train(job):
    """Practice that starts slow: three tries at each speed, then full speed for as long as you like."""
    T = job["secs"]; n = 0; full = 0; steps = ["train60", "train70", "train80", "train90", None]
    for i, sp in enumerate(steps):
        r = Run(job["roms"][0], dict(job, speed=sp, mode="practice"), 0); last = sp is None; k = 0; nxt = 0
        while r.alive():
            if r.played() >= nxt:
                if k == 3 and not last: break
                k += 1; n += 1; full += last
                if k > 1: send("LOAD_STATE"); time.sleep(0.2)
                send("SHOW_MSG " + ("Full speed! Try %d" % k if last else "%s speed, try %d of 3" % (SPEEDS[sp][0], k))); nxt = r.played() + T
            time.sleep(0.1)
        quit = not r.alive()
        if not quit: r.stop()
        r.done()
        if quit: break
    return dict(tries=n, full=full)


def showdown(job):
    """Everyone plays the same saved moment for the same time; a picture is taken at the end of each turn."""
    d = TMP + "/shots"; shutil.rmtree(d, ignore_errors=True); job = dict(job, shotdir=d); T, n = job["secs"], job["players"]; r = Run(job["roms"][0], job); shots = []
    for who in range(1, n + 1):
        if who > 1:
            send("LOAD_STATE"); time.sleep(0.2); send("PAUSE_TOGGLE"); send("SHOW_MSG Player %d, take it! Starting in 6" % who); t = time.time()
            while r.alive() and time.time() - t < 6: time.sleep(0.1)
            send("PAUSE_TOGGLE"); time.sleep(0.1)
        send("SHOW_MSG Player %d, go!" % who); t0 = r.played(); tick = countdown(T, "%s left")
        while r.alive() and r.played() - t0 < T: tick(r.played() - t0); time.sleep(0.1)
        if not r.alive(): break
        old = set(glob.glob(d + "/*.png")); send("SCREENSHOT"); time.sleep(0.8); new = set(glob.glob(d + "/*.png")) - old
        if new: f = "%s/player%d.png" % (d, who); os.replace(new.pop(), f); shots.append(f)
    r.stop(); r.done(); return dict(shots=shots, players=n)


def rush(job):
    """Your marked moments, one after the other. Quitting the game means: beaten, next one."""
    seen = []; stop = False
    for i, (rom, st) in enumerate(job["spots"]):
        if not os.path.exists(st): continue
        try: r = Run(rom, dict(job, state=st, isolate=True), i)
        except Exception as e: log("skipped", rom, e); continue
        send("SHOW_MSG Fight %d of %d. %s" % (i + 1, len(job["spots"]), "Beat it, then quit to go on" if i == 0 else "Go!"))
        r.wait(); t = r.played(); r.done()
        if t < 5: stop = True; break
        seen.append([rom, int(t)])
    return dict(seen=seen, total=sum(x[1] for x in seen), finished=not stop and len(seen) == len(job["spots"]))


def swap(job):
    """Two games, one button to jump between them. Both keep their place."""
    flag = TMP + "/swap"; i = job.get("first", 0); jumps = 0; os.makedirs(SWAP, exist_ok=True)
    while True:
        if os.path.exists(flag): os.remove(flag)
        rom = job["roms"][i]; r = Run(rom, job, i); send("SHOW_MSG " + ("Click both sticks to swap games" if jumps == 0 else "Welcome back"))
        while r.alive() and not os.path.exists(flag): time.sleep(0.1)
        go_on = os.path.exists(flag)
        if r.alive(): r.stop()
        stem = os.path.splitext(os.path.basename(rom))[0]; a = "%s/states/%s.state.auto" % (r.T, stem)
        if os.path.exists(a): shutil.copy2(a, "%s/%s-%s.state" % (SWAP, r.c["sys"], stem))
        put_back(rom, r.c, r.T, True); r.done()
        if not go_on: return dict(jumps=jumps)
        jumps += 1; i = 1 - i


def my_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError: return "127.0.0.1"
    finally: s.close()


BEACON = 55440


def wifi(job):
    """Two handhelds, one game. The host calls out on the Wi-Fi, the other one finds it."""
    host = job.get("role") == "host"; rom = job["roms"][0]
    a = (["--host"] if host else ["--connect=" + job["ip"]]) + ["--port=55435", "--nick=" + (job.get("nick") or "Player")]
    r = Run(rom, dict(job, isolate=True, args=a, nohooks=True)); s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    msg = json.dumps(dict(r36s=1, rom=os.path.basename(rom), sys=r.c["sys"], core=r.c["core"], nick=job.get("nick") or "Player")).encode(); nxt = 0
    send("SHOW_MSG " + ("Waiting for the other player: Wi-Fi co-op, Join" if host else "Joining..."))
    while r.alive():
        if host and time.time() > nxt:
            nxt = time.time() + 1
            for to in ("255.255.255.255", my_ip().rsplit(".", 1)[0] + ".255"):
                try: s.sendto(msg, (to, BEACON))
                except OSError: pass
        time.sleep(0.1)
    r.done(); return dict(secs=int(r.played()), ok=r.ok)


def find_hosts(secs=3.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); out = {}
    try: s.bind(("", BEACON))
    except OSError: return []
    t = time.time()
    while time.time() - t < secs:
        s.settimeout(max(0.05, secs - (time.time() - t)))
        try: d, a = s.recvfrom(2048); j = json.loads(d.decode("utf-8"))
        except (OSError, ValueError): continue
        if isinstance(j, dict) and j.get("r36s") == 1: out[a[0]] = j
    s.close(); return [dict(j, ip=ip) for ip, j in out.items()]


# ------------------------------------------------------------------ a clearer picture for every game (one preset per emulator)
CLEAR = os.path.join(CONF, "r36s-clear.json")


def clear_all(mode):
    try: st = json.load(open(CLEAR))
    except (OSError, ValueError): st = {}
    for f in st.get("made", []):
        try: os.remove(f)
        except OSError: pass
    if st: os.remove(CLEAR)
    if mode == "off": return 0
    made = []; os.makedirs(CONF, exist_ok=True)
    for fl in ("retroarch", "retroarch32"):
        base = CONF + "/" + fl
        if not os.path.isfile(base + "/retroarch.cfg"): continue
        for lib in sorted(set(CORENAME.values()) | {os.path.basename(d) for d in glob.glob(base + "/config/*") if os.path.isdir(d) and os.path.basename(d) != "remaps"}):
            f = "%s/config/%s/%s.glslp" % (base, lib, lib)
            if os.path.exists(f): continue
            os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w").write('#reference "%s/twists/clear-%s.glslp"\n' % (HERE, mode)); made.append(f)
        t = read(base + "/retroarch.cfg")
        for k, v in (("video_shader_enable", "true"), ("auto_shaders_enable", "true")):
            line = '%s = "%s"' % (k, v); t = re.sub(r"^\s*%s\s*=.*$" % k, line, t, flags=re.M) if re.search(r"^\s*%s\s*=" % k, t, re.M) else t.rstrip("\n") + "\n" + line + "\n"
        open(base + "/retroarch.cfg", "w").write(t)
    json.dump(dict(mode=mode, made=made), open(CLEAR, "w"))
    if os.geteuid() == 0:                       # set up by the installer: the files belong to the normal user, so the menu can change them later
        u = os.stat(ARK)
        for f in made + [os.path.dirname(f) for f in made] + [CLEAR]: os.chown(f, u.st_uid, u.st_gid)
    return len(made)


JOBKEYS = ("twist", "speed", "smooth", "quick", "palette", "cheats", "clear", "zoom", "zpos", "bright", "true", "cblind", "hd", "side", "fire", "combo", "cbtn", "pad", "stick", "hand", "net", "start")


def always(rom):
    """Started from the normal game list, for a game set to 'always start it like this'."""
    try: m = json.load(open(MIXES, encoding="utf-8")).get("mix", {}).get(os.path.basename(os.path.dirname(rom)) + "/" + os.path.basename(rom).replace(",", " "), {})
    except (OSError, ValueError): m = {}
    os.makedirs(TMP, exist_ok=True)
    return solo(dict({k: v for k, v in m.items() if k in JOBKEYS and v}, mode="solo", roms=[rom], nohooks=True))


def mixtape(job):
    seen, stop = [], False
    for i, rom in enumerate(job["roms"]):
        j = dict(job, isolate=True)
        if job.get("twists"): j["twist"] = job["twists"][i]
        try: r = Run(rom, j, i)
        except Exception as e: log("skipped", rom, e); continue
        send("SHOW_MSG Game %d of %d. %s" % (i + 1, len(job["roms"]), "Quit = next game. Quit twice quickly = stop" if i == 0 else "Go!"))
        over = r.wait(job["secs"], countdown(job["secs"], "%s to the next game")); t = r.played()
        if over: r.stop()
        r.done(); seen.append([rom, int(t)])
        if not over and t < 8 and i: stop = True
        if stop: break
    return dict(seen=seen, stopped=stop, finished=len(seen) == len(job["roms"]) and not stop)


def passpad(job):
    r = Run(job["roms"][0], dict(job, isolate=True)); n = job["players"]; who = 1; turns = 0; T = job["secs"]
    send("SHOW_MSG Player 1, go! %d seconds each" % T)
    nxt = [T]; said = [False]
    while r.alive():
        left = nxt[0] - r.played()
        if left <= 10 and not said[0] and T > 20: said[0] = True; send("SHOW_MSG Player %d, get ready. 10 seconds" % (who % n + 1))
        if left <= 0:
            who = who % n + 1; turns += 1; send("SHOW_MSG STOP! Pass it to player %d" % who); time.sleep(0.25); send("PAUSE_TOGGLE")
            t = time.time()
            while r.alive() and time.time() - t < 5: time.sleep(0.1)
            send("PAUSE_TOGGLE"); time.sleep(0.1); send("SHOW_MSG Player %d, go!" % who); nxt[0] = r.played() + T; said[0] = False
        time.sleep(0.1)
    r.done(); return dict(turns=turns, last=who, players=n)


def score(job):
    rom = job["roms"][0]; stem = os.path.splitext(os.path.basename(rom))[0]; d = os.path.join(SCORES, stem)
    before = set(glob.glob(glob.escape(d) + "/*.png")); r = Run(rom, dict(job, isolate=True))
    send("SHOW_MSG %d minutes. Highest score wins. Go!" % (job["secs"] // 60))
    over = r.wait(job["secs"], countdown(job["secs"], "%s left")); shot = ""
    if over:
        send("SCREENSHOT"); time.sleep(0.7); send("PAUSE_TOGGLE"); send("SHOW_MSG TIME!"); time.sleep(2.5); r.stop()
        new = sorted(set(glob.glob(glob.escape(d) + "/*.png")) - before, key=os.path.getmtime)
        if new: shot = os.path.join(d, time.strftime("%Y-%m-%d %H.%M.%S.png")); os.replace(new[-1], shot)
        for old in sorted(glob.glob(glob.escape(d) + "/2*.png"))[:-12]: os.remove(old)
    r.done(); return dict(over=over, shot=shot)


def practice(job):
    r = Run(job["roms"][0], job); T = job["secs"]; n = 1; nxt = T; send("SHOW_MSG Try 1. It starts over every %d seconds" % T)
    while r.alive():
        if r.played() >= nxt: n += 1; send("LOAD_STATE"); time.sleep(0.2); send("SHOW_MSG Try %d" % n); nxt = r.played() + T
        time.sleep(0.1)
    r.done(); return dict(tries=n)


MODES = dict(solo=solo, train=train, showdown=showdown, rush=rush, swap=swap, wifi=wifi, mixtape=mixtape, passpad=passpad, score=score, practice=practice)


def main():
    if sys.argv[1:2] == ["--clear-default"]:
        mark = CONF + "/r36s-clear-asked"
        if os.path.exists(mark) or os.path.exists(CLEAR) or os.path.exists(HERE + "/crt-state.json"): sys.exit(1)
        n = clear_all("crisp"); open(mark, "w").write("1"); os.chown(mark, os.stat(ARK).st_uid, os.stat(ARK).st_gid); sys.exit(0 if n else 1)
    if len(sys.argv) > 2 and sys.argv[1] == "--always":
        try: r = always(sys.argv[2]); log(r); code = 0
        except Exception:
            import traceback; log(traceback.format_exc()); code = 3        # the menu then starts the game the normal way
        try: open(os.path.join(TOOLS, "play-log.txt"), "w").write("\n".join(LOG) + "\n")
        except OSError: pass
        sys.exit(code)
    job = json.load(open(JOB)); res = {}
    try:
        res = MODES[job.get("mode", "solo")](job)
    except Exception as e:
        import traceback; log(traceback.format_exc()); res = dict(error="%s: %s" % (type(e).__name__, e))
    res["mode"] = job.get("mode", "solo")
    json.dump(res, open(RESULT, "w"))
    try: open(os.path.join(TOOLS, "play-log.txt"), "w").write("\n".join(LOG) + "\n" + json.dumps(res) + "\n")
    except OSError: pass


if __name__ == "__main__":
    main()
