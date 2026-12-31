#!/usr/bin/env python3
"""Sharper N64, DS and PSP. These run in their own programs, not in RetroArch, so Clear Picture can't reach them.
Only settings that already exist in their settings files are changed, and the old values are remembered.
  bigconsoles.py status            n64|sharp|1 change ...
  bigconsoles.py set psp sharp     (or normal)"""
import os, re, sys, glob, json
ARK = os.environ.get("ARK_HOME", "/home/ark"); ROOT = os.environ.get("R36S_FAKEROOT", "")
STATE = ARK + "/.config/r36s-big.json"
PSPD = ["/roms/psp/ppsspp/PSP/SYSTEM", "/roms2/psp/ppsspp/PSP/SYSTEM", ARK + "/.config/ppsspp/PSP/SYSTEM", "/opt/ppsspp/PSP/SYSTEM"]
FILES = {"n64": [ARK + "/.config/mupen64plus/mupen64plus.cfg", "/opt/mupen64plus/mupen64plus.cfg"],
         "ds": ["/opt/drastic/config/*.cfg", ARK + "/.config/drastic/config/*.cfg", "/roms/nds/config/*.cfg"],
         "psp": [d + "/" + n for d in PSPD for n in ("ppsspp.ini", "ppsspp.ini.sdl", "ppsspp.ini.go", "*_ppsspp.ini")]}
# setting: (section or "", key, what counts as blurry, the sharp value)
RULES = {"n64": [("Video-General", "ScreenWidth", lambda v: v.isdigit() and int(v) < 640, "640"), ("Video-General", "ScreenHeight", lambda v: v.isdigit() and int(v) < 480, "480"),
                 ("Video-GLideN64", "UseNativeResolutionFactor", lambda v: v == "1", "2"), ("Video-GLideN64", "FXAA", lambda v: v not in ("0", "False"), "0"), ("Video-GLideN64", "EnableFXAA", lambda v: v not in ("0", "False"), "False")],
         "ds": [("", "hires_3d", lambda v: v == "0", "1")],
         "psp": [("Graphics", "InternalResolution", lambda v: v == "1", "2"), ("Graphics", "AnisotropyLevel", lambda v: v.isdigit() and int(v) > 1, "1")]}


def found(k):
    out = []
    for p in FILES[k]:
        for f in sorted(glob.glob(ROOT + p)):
            if os.path.realpath(f) not in out and os.path.getsize(f) < 500000: out.append(os.path.realpath(f))
    return out


def edit(path, want):
    """want(section, key, value) -> new value or None. Keeps every other byte."""
    raw = open(path, encoding="utf-8", errors="surrogateescape", newline="").read(); sec = ""; out = []; old = []
    for l in raw.splitlines(True):
        m = re.match(r"\s*\[(.+?)\]", l)
        if m: sec = m.group(1)
        m = re.match(r'(\s*)([\w.]+)(\s*=\s*)("?)([^"\r\n]*?)("?)(\s*)$', l)
        if m and not l.lstrip().startswith(("#", ";")):
            n = want(sec, m.group(2), m.group(5))
            if n is not None and n != m.group(5): old.append((sec, m.group(2), m.group(5))); l = "".join((m.group(1), m.group(2), m.group(3), m.group(4), n, m.group(6), m.group(7)))
        out.append(l)
    if old:
        st = os.stat(path); t = path + ".r36s-new"
        with open(t, "w", encoding="utf-8", errors="surrogateescape", newline="") as f: f.write("".join(out)); f.flush(); os.fsync(f.fileno())
        try: os.chmod(t, st.st_mode & 0o777); os.chown(t, st.st_uid, st.st_gid)
        except OSError: pass
        os.replace(t, path)
    return old


def load():
    try: return json.load(open(STATE))
    except (OSError, ValueError): return {}


def status(k):
    """'sharp' (we changed it), 'normal' (can be sharper), 'best' (nothing left to sharpen), 'none' (settings file not found)"""
    if load().get(k): return "sharp"
    F = found(k)
    if not F: return "none"
    for f in F:
        sec = ""
        for l in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"\s*\[(.+?)\]", l); sec = m.group(1) if m else sec; m = re.match(r'\s*([\w.]+)\s*=\s*"?([^"\r\n]*?)"?\s*$', l)
            if m and any(m.group(1) == key and s in ("", sec) and bad(m.group(2)) for s, key, bad, _ in RULES[k]): return "normal"
    return "best"


def change(k, mode):
    st = load(); n = 0
    if mode == "sharp":
        mem = st.get(k, {})
        for f in found(k):
            old = edit(f, lambda s, key, v: next((new for sec, kk, bad, new in RULES[k] if kk == key and sec in ("", s) and bad(v)), None)); n += len(old)
            for s, key, v in old: mem.setdefault(f, {}).setdefault("%s/%s" % (s, key), v)
        if mem: st[k] = mem
    else:
        for f, m in st.pop(k, {}).items():
            if os.path.exists(f): n += len(edit(f, lambda s, key, v: m.get("%s/%s" % (s, key))))
    os.makedirs(os.path.dirname(STATE), exist_ok=True); json.dump(st, open(STATE, "w"))
    try: o = os.stat(ARK); os.chown(STATE, o.st_uid, o.st_gid)
    except OSError: pass
    return n


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["set"] and len(a) == 3 and a[1] in RULES: print(change(a[1], a[2]))
    elif a[:1] == ["off"]: print(sum(change(k, "normal") for k in RULES))
    else: [print("%s|%s" % (k, status(k))) for k in RULES]
