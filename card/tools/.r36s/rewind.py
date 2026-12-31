#!/usr/bin/env python3
"""Rewind for 8- and 16-bit games: hold the hotkey (usually SELECT) + a free button to go back in time.
   rewind.py on | off      (finds a button that no other hotkey uses, so nothing you rely on changes)"""
import os, re, sys, json
ARK = os.environ.get("ARK_HOME", "/home/ark")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rewind-state.json")
CORES = ["FCEUmm", "Nestopia", "QuickNES", "Snes9x", "Snes9x 2005", "Snes9x 2005 Plus", "Snes9x 2010", "Genesis Plus GX",
         "PicoDrive", "Gambatte", "mGBA", "gpSP", "VBA Next", "VBA-M", "Beetle PCE Fast", "Stella", "Stella 2014", "ProSystem",
         "Handy", "Beetle Lynx", "Beetle NeoPop", "Beetle WonderSwan", "SMS Plus GX", "Gearboy", "Gearsystem", "blueMSX", "fMSX"]
OVR = ['rewind_enable = "true"', 'rewind_granularity = "2"']
NAMES = {"l2": "L2", "r2": "R2", "l3": "L3 (press left stick)", "r3": "R3 (press right stick)", "x": "X", "y": "Y",
         "select": "SELECT", "start": "START", "l": "L1", "r": "R1", "a": "A", "b": "B"}


def read(f):
    try: return open(f, encoding="utf-8", errors="replace").read()
    except OSError: return None


def get(txt, key):
    m = re.search(r'^\s*%s\s*=\s*"?([^"\n]*)"?' % re.escape(key), txt, re.M)
    return m.group(1).strip() if m else None


def put(txt, key, val):
    line = '%s = "%s"' % (key, val)
    if re.search(r'^\s*%s\s*=' % re.escape(key), txt, re.M):
        return re.sub(r'^\s*%s\s*=.*$' % re.escape(key), line, txt, flags=re.M)
    return txt.rstrip("\n") + "\n" + line + "\n"


def pick(txt):
    """first of L2/R2/L3/R3/X/Y whose button number no hotkey uses"""
    used = set()
    for k, v in re.findall(r'^\s*(input_(?!player)\w+_btn)\s*=\s*"?([^"\n]*)"?', txt, re.M):
        if k not in ("input_rewind_btn",) and v.strip().lstrip("-").isdigit(): used.add(v.strip())
    for name in ("l2", "r2", "l3", "r3", "x", "y"):
        v = get(txt, "input_player1_%s_btn" % name)
        if v and v.isdigit() and v not in used: return name, v
    return None, None


def label(txt, idx):
    for name, nice in NAMES.items():
        if get(txt, "input_player1_%s_btn" % name) == idx: return nice
    return "button %s" % idx


cfgs = [p for p in (ARK + "/.config/retroarch/retroarch.cfg", ARK + "/.config/retroarch32/retroarch.cfg") if os.path.isfile(p)]
if not cfgs: print("  RetroArch settings not found - nothing changed."); sys.exit()
mode = sys.argv[1] if len(sys.argv) > 1 else "on"
if mode == "off":
    try: st = json.load(open(STATE))
    except Exception: print("  Rewind was not set up by this tool."); sys.exit()
    for f, old in st.get("btn", {}).items():
        t = read(f)
        if t is None: continue
        t = put(t, "input_rewind_btn", old) if old is not None else re.sub(r'^\s*input_rewind_btn\s*=.*\n?', "", t, flags=re.M)
        open(f, "w").write(t)
    for f in st.get("new", []):
        try: os.remove(f)
        except OSError: pass
    for f in st.get("appended", []):
        t = read(f)
        if t is not None: open(f, "w").write("".join(l for l in t.splitlines(True) if l.strip() not in OVR))
    os.remove(STATE); print("  Rewind is OFF."); sys.exit()

st = {"btn": {}, "new": [], "appended": []}
msg = None
for f in cfgs:
    t = read(f); name, idx = pick(t)
    if not idx: continue
    st["btn"][f] = get(t, "input_rewind_btn")
    open(f, "w").write(put(t, "input_rewind_btn", idx))
    hk = get(t, "input_enable_hotkey_btn")
    msg = msg or "  Hold %s + %s to rewind." % (label(t, hk) if hk else "the hotkey", NAMES.get(name, name))
    base = os.path.join(os.path.dirname(f), "config")
    for c in CORES:
        o = os.path.join(base, c, c + ".cfg")
        if os.path.exists(o):
            t2 = read(o) or ""
            if "rewind_enable" in t2: continue
            open(o, "a").write("".join(l + "\n" for l in OVR)); st["appended"].append(o)
        elif os.path.isdir(os.path.dirname(o)) or c in ("Snes9x", "FCEUmm", "Gambatte", "mGBA", "gpSP", "Genesis Plus GX", "PicoDrive", "Nestopia"):
            os.makedirs(os.path.dirname(o), exist_ok=True); open(o, "w").write("".join(l + "\n" for l in OVR)); st["new"].append(o)
if not msg: print("  Every spare button already has a job, so rewind wasn't added (nothing changed)."); sys.exit()
json.dump(st, open(STATE, "w"))
print("  Rewind is ON for NES, SNES, Genesis, Game Boy / GBA, PC Engine, Atari and more.")
print(msg)
print("  (Bigger systems like PS1 and N64 are left alone - rewind would slow them down.)")
