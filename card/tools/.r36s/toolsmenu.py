#!/usr/bin/env python3
"""Keeps the tool menus tidy (run with the menu closed):
  - Ports: the menu skips sub-folders of Ports unless the game list names them, so every tool in
    ports/R36S Tools is listed in ports/gamelist.xml (that is what makes the folder appear).
  - Every tool gets a one-line description (taken from the tool's own first comment line), shown
    in the menu's details panel - in Ports and in Options > Tools.
  - Entries for ports that are no longer on the card, and duplicate entries, are removed.
usage: toolsmenu.py [ROMS_ROOT] [OPTIONS_DIR]"""
import os, sys, glob, re
import xml.etree.ElementTree as ET

ROOT = sys.argv[1] if len(sys.argv) > 1 else ("/roms" if os.path.isdir("/roms/tools") else "/roms2")
OPT = sys.argv[2] if len(sys.argv) > 2 else "/opt/system"
TOOLS = os.path.join(ROOT, "tools")
PORTS = os.path.join(ROOT, "ports")
GROUP_DESC = {
    "R36S Tools": "Everything that makes your R36S yours: looks, music, play stats, saves and fixes.",
    "Looks and Modes": "Themes, light and dark, menu music, motion, boot screens and more.",
    "Play and Stats": "Play time, year in review, shortcuts, rewind, fast forward and more.",
    "Saves and Health": "Save backups, checks, button tester, battery and storage.",
}


def tool_desc(name, own=None):
    """First '# ...' line after the shebang of the real tool script (or of the file itself)."""
    for p in [os.path.join(TOOLS, name)] + glob.glob(os.path.join(TOOLS, "*", name)) + ([own] if own else []):
        try:
            for ln in open(p, encoding="utf-8", errors="replace").read().splitlines()[1:6]:
                ln = ln.strip()
                if ln.startswith("#") and not ln.startswith("#!") and len(ln) > 3:
                    d = ln.lstrip("# ").strip()
                    return re.sub(r"\s+", " ", d)
        except OSError:
            pass
    return ""


def load(path):
    if os.path.exists(path):
        try: return ET.parse(path)
        except ET.ParseError: pass
    return ET.ElementTree(ET.Element("gameList"))


def text(el, tag):
    c = el.find(tag); return c.text if c is not None and c.text else ""


def put(el, tag, val):
    c = el.find(tag)
    if c is None: c = ET.SubElement(el, tag)
    c.text = val


def sync(gl_path, base, entries, clean=True):
    """entries: {relative path './x/y.sh': (name, desc, is_folder)}"""
    tree = load(gl_path); root = tree.getroot()
    seen = {}; changed = 0
    for el in list(root):
        p = text(el, "path")
        if not p: continue
        full = os.path.normpath(os.path.join(base, p))
        if clean and el.tag == "game" and not os.path.exists(full):
            root.remove(el); changed += 1; continue
        if p in seen:                                   # duplicate entry: keep the first
            root.remove(el); changed += 1; continue
        seen[p] = el
    for rel, (name, desc, is_folder) in entries.items():
        el = seen.get(rel)
        if el is None:
            el = ET.SubElement(root, "folder" if is_folder else "game"); put(el, "path", rel); changed += 1
        if not text(el, "name"): put(el, "name", name); changed += 1
        if desc and text(el, "desc") != desc: put(el, "desc", desc); changed += 1
    if changed:
        ET.indent(tree, "\t") if hasattr(ET, "indent") else None
        tmp = gl_path + ".tmp"
        tree.write(tmp, encoding="utf-8", xml_declaration=True); os.replace(tmp, gl_path)
    return changed


def hide(gl_path, rels):
    """Hide top-of-Ports duplicates of tools that now live in the R36S Tools folder."""
    if not os.path.isdir(os.path.join(PORTS, "R36S Tools")): return 0
    tree = load(gl_path); root = tree.getroot(); n = 0
    for el in root:
        if text(el, "path") in rels and text(el, "hidden") != "true": put(el, "hidden", "true"); n += 1
    if n:
        tmp = gl_path + ".tmp"; tree.write(tmp, encoding="utf-8", xml_declaration=True); os.replace(tmp, gl_path)
    return n


def main():
    n = 0
    # Ports > R36S Tools
    pt = os.path.join(PORTS, "R36S Tools")
    if os.path.isdir(pt):
        ent = {"./R36S Tools": ("R36S Tools", GROUP_DESC["R36S Tools"], True)}
        for d in sorted(glob.glob(os.path.join(pt, "*"))):
            if os.path.isdir(d):
                g = os.path.basename(d)
                ent["./R36S Tools/" + g] = (g, GROUP_DESC.get(g, ""), True)
        for f in sorted(glob.glob(os.path.join(pt, "**", "*.sh"), recursive=True)):
            rel = "./" + os.path.relpath(f, PORTS).replace(os.sep, "/")
            nm = os.path.splitext(os.path.basename(f))[0]
            ent[rel] = (nm, tool_desc(os.path.basename(f), f), False)
        for f in sorted(glob.glob(os.path.join(PORTS, "R36S*.sh"))):      # the shortcuts at the top of Ports
            d = tool_desc(os.path.basename(f).replace("R36S - ", "", 1), f) if "Menu Music" in f else tool_desc(os.path.basename(f), f)
            if d: ent["./" + os.path.basename(f)] = (os.path.splitext(os.path.basename(f))[0], d, False)
        n += sync(os.path.join(PORTS, "gamelist.xml"), PORTS, ent)
        n += hide(os.path.join(PORTS, "gamelist.xml"), ["./R36S Menu Upgrade - Install.sh", "./R36S - Find My Tools.sh"])
    # Options > Tools (descriptions only; the menu already lists these)
    ot = os.path.join(OPT, "Tools")
    if os.path.isdir(ot) and os.access(OPT, os.W_OK):
        ent = {}
        for d in sorted(glob.glob(os.path.join(ot, "*"))):
            if os.path.isdir(d) and not os.path.basename(d).startswith("."):
                g = os.path.basename(d); ent["./Tools/" + g] = (g, GROUP_DESC.get(g, ""), True)
        for f in sorted(glob.glob(os.path.join(ot, "**", "*.sh"), recursive=True)):
            if "/." in f: continue
            rel = "./" + os.path.relpath(f, OPT).replace(os.sep, "/")
            d = tool_desc(os.path.basename(f))
            if d: ent[rel] = (os.path.splitext(os.path.basename(f))[0], d, False)
        n += sync(os.path.join(OPT, "gamelist.xml"), OPT, ent, clean=False)
    print("  tool menus: %d update%s" % (n, "" if n == 1 else "s"))


if __name__ == "__main__":
    main()
