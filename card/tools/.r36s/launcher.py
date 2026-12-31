#!/usr/bin/env python3
"""Launch a game the same way the menu does (reads es_systems.cfg + your emulator/core choices).
Usage: launcher.py /roms/snes/Game.sfc    -> runs it and waits
       launcher.py --print /roms/...      -> only prints the command (for testing)"""
import os, re, sys, subprocess, html
import xml.etree.ElementTree as ET

HOME = os.environ.get("ARK_HOME", "/home/ark")
CFGS = [HOME + "/.emulationstation/es_systems.cfg", "/etc/emulationstation/es_systems.cfg"]
SET = HOME + "/.emulationstation/es_settings.cfg"


def settings():
    s = {}
    try:
        for k, v in re.findall(r'name="([^"]+)" value="([^"]*)"', open(SET, encoding="utf-8", errors="replace").read()):
            s[k] = html.unescape(v)
    except OSError:
        pass
    return s


def escape(p):  # same characters the menu escapes
    out = ""
    for ch in p:
        out += ("\\" + ch) if ch in "\\ '\"!$^&*(){}[]?;<>" else ch
    return out


def folders(rom):
    """The game's folder and the ones above it: games can sit in sub-folders of a console."""
    d = os.path.dirname(rom); out = []
    while len(d) > 1 and len(out) < 6: out.append(d); d = os.path.dirname(d)
    return out


def game_meta(rom):
    gl = next((g for g in (os.path.join(d, "gamelist.xml") for d in folders(rom)) if os.path.exists(g)), "")
    meta = {}
    try:
        raw = open(gl, "rb").read().decode("utf-8", "replace")
    except OSError:
        return meta
    bn = os.path.basename(rom)
    for g in re.findall(r"<game\b.*?</game>", raw, re.S):
        m = re.search(r"<path>(.*?)</path>", g, re.S)
        if m and os.path.basename(html.unescape(m.group(1).strip())) == bn:
            for t in ("emulator", "core", "governor", "name"):
                mm = re.search(r"<%s>(.*?)</%s>" % (t, t), g, re.S)
                if mm: meta[t] = html.unescape(mm.group(1).strip())
            break
    return meta


def build(rom):
    rom = os.path.abspath(rom)
    up = [os.path.realpath(d) for d in folders(rom)]
    st = settings(); meta = game_meta(rom)
    for cfg in CFGS:
        if not os.path.exists(cfg):
            continue
        root = ET.parse(cfg).getroot()
        have = {os.path.realpath((s.findtext("path") or "-").replace("~", HOME).rstrip("/")) for s in root.iter("system")}
        sysdir = next((d for d in up if d in have), "")
        for s in root.iter("system"):
            p = (s.findtext("path") or "").replace("~", HOME).rstrip("/")
            if not p or os.path.realpath(p) != sysdir:
                continue
            name = s.findtext("name") or ""
            cmd = s.findtext("command") or ""
            emus = []
            for e in (s.find("emulators") if s.find("emulators") is not None else []):
                cores = [c.text for c in e.iter("core") if c.text]
                govs = [g.text for g in e.iter("governor") if g.text]
                emus.append((e.get("name", ""), e.get("command", ""), cores, govs))
            names = [e[0] for e in emus]
            emu = meta.get("emulator") or (st.get(name + ".emulator") if st.get(name + ".emulator") in names else "") or (names[0] if names else "")
            e = next((x for x in emus if x[0] == emu), None)
            cores = e[2] if e else []
            core = meta.get("core") or (st.get(name + ".core") if st.get(name + ".core") in cores else "") or s.findtext("defaultCore") or (cores[0] if cores else "")
            gov = meta.get("governor") or st.get(name + ".governor") or s.findtext("defaultGov") or ((e[3][0] if e and e[3] else ""))
            if e and e[1]:
                cmd = e[1]
            stem = os.path.splitext(os.path.basename(rom))[0]
            for k, v in (("%GOVERNOR%", gov), ("%EMULATOR%", emu), ("%CORE%", core), ("%ROM%", escape(rom)),
                         ("%BASENAME%", stem), ("%ROM_RAW%", rom), ("%SYSTEM%", name), ("%HOME%", HOME)):
                cmd = cmd.replace(k, v)
            return cmd, meta.get("name") or stem, name
    return None, None, None


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        sys.exit("no game given")
    cmd, title, system = build(args[0])
    if not cmd:
        print("Could not find how to start this game (no matching system in es_systems.cfg).")
        sys.exit(2)
    if "--print" in sys.argv:
        print(cmd); sys.exit(0)
    sys.exit(subprocess.call(["/bin/bash", "-c", cmd]))
