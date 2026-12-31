#!/usr/bin/env python3
"""R36S gamelist tidy-up (runs on the handheld).

For every <system>/gamelist.xml under the ROM folders:
  * game paths copied from other devices (e.g. /recalbox/share/roms/...) are pointed back at the
    real file in this folder, so names, art and descriptions show up again;
  * broken image / video / marquee / thumbnail paths are re-linked to matching files that exist;
  * games with no picture get one if a matching image is already on the card;
  * ghost entries for macOS "._" files are removed.
A one-time backup is kept next to each file as gamelist.xml.r36s-bak (Undo restores it).
Usage: fix_gamelists.py [--dry-run] ROMROOT [ROMROOT...]
"""
import os, re, sys, html

IMG = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
VID = {".mp4", ".avi", ".mkv", ".webm", ".mov"}
SUFFIX = re.compile(r"(?i)[-_ ](image|thumb|thumbnail|screenshot|snap|marquee|wheel|logo|video|box|boxart|cover|fanart)$")
MEDIA_TAGS = ("image", "thumbnail", "video", "marquee")
SKIP_DIRS = {"manuals", "manual", "saves", "states", "bios"}


def index(sysdir):
    by_name, by_stem = {}, {}
    base_depth = sysdir.rstrip("/").count("/")
    for root, dirs, files in os.walk(sysdir):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS and not d.startswith(".")]
        if root.count("/") - base_depth >= 4:
            dirs[:] = []
        for f in files:
            if f.startswith("._"):
                continue
            ext = os.path.splitext(f)[1].lower()
            rel = os.path.relpath(os.path.join(root, f), sysdir)
            by_name.setdefault(f.lower(), rel)
            if ext in IMG or ext in VID:
                stem = os.path.splitext(f)[0]
                for s in {stem.lower(), SUFFIX.sub("", stem).lower()}:
                    by_stem.setdefault(s, []).append(rel)
    return by_name, by_stem


def exists(sysdir, p):
    if p.startswith("./"):
        return os.path.exists(os.path.join(sysdir, p[2:]))
    if p.startswith("/"):
        return os.path.exists(p)
    return os.path.exists(os.path.join(sysdir, p))


def pick(cands, tag):
    def kind(r):
        return os.path.splitext(r)[1].lower()
    if tag == "video":
        c = [r for r in cands if kind(r) in VID]
    else:
        c = [r for r in cands if kind(r) in IMG]
    if not c:
        return None
    low = lambda r: r.lower()
    if tag == "marquee":
        pref = [r for r in c if any(k in low(r) for k in ("marquee", "wheel", "logo"))]
        return pref[0] if pref else None
    if tag == "thumbnail":
        pref = [r for r in c if any(k in low(r) for k in ("thumb", "box", "cover"))]
        return (pref or c)[0]
    # image: avoid marquees/logos, prefer -image / screenshots / plain
    c2 = [r for r in c if not any(k in low(r) for k in ("marquee", "wheel", "logo"))] or c
    pref = [r for r in c2 if "-image" in low(r)]
    return (pref or c2)[0]


def fix_file(sysdir, dry):
    gl = os.path.join(sysdir, "gamelist.xml")
    try:
        raw = open(gl, "rb").read()
    except OSError:
        return None
    m = re.match(rb'<\?xml[^>]*encoding=["\']([\w.-]+)["\']', raw.lstrip())
    enc = (m.group(1).decode() if m else "utf-8").lower()
    try:
        text = raw.decode(enc)
    except (UnicodeDecodeError, LookupError):
        enc = "utf-8"
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            enc = "latin-1"; text = raw.decode("latin-1")
    by_name, by_stem = index(sysdir)
    stats = dict(paths=0, media=0, added=0, ghosts=0)

    def fix_game(m):
        block = m.group(0)
        pm = re.search(r"<path>(.*?)</path>", block, re.S)
        if not pm:
            return block
        path = html.unescape(pm.group(1).strip())
        bn = os.path.basename(path.replace("\\", "/"))
        if bn.startswith("._"):
            stats["ghosts"] += 1
            return ""
        if not exists(sysdir, path):
            rel = by_name.get(bn.lower())
            if rel:
                new = "./" + rel
                block = block.replace(pm.group(0), "<path>" + html.escape(new, quote=False) + "</path>", 1)
                stats["paths"] += 1
        romstem = os.path.splitext(bn)[0].lower()
        for tag in MEDIA_TAGS:
            for tm in list(re.finditer(r"<%s>(.*?)</%s>" % (tag, tag), block, re.S)):
                val = html.unescape(tm.group(1).strip())
                if not val or exists(sysdir, val):
                    continue
                vb = os.path.basename(val.replace("\\", "/"))
                rel = by_name.get(vb.lower())
                if not rel:
                    vstem = os.path.splitext(vb)[0]
                    cands = by_stem.get(romstem, []) + by_stem.get(SUFFIX.sub("", vstem).lower(), [])
                    rel = pick(cands, tag)
                if rel:
                    block = block.replace(tm.group(0), "<%s>%s</%s>" % (tag, html.escape("./" + rel, quote=False), tag), 1)
                    stats["media"] += 1
        block = re.sub(r"[ \t]*<image\s*/>[ \t]*\r?\n?", "", block)
        block = re.sub(r"[ \t]*<image>\s*</image>[ \t]*\r?\n?", "", block)
        if "<image>" not in block:
            rel = pick(by_stem.get(romstem, []), "image")
            if rel:
                ind = re.search(r"\n([ \t]+)<path>", block)
                pad = ind.group(1) if ind else "\t\t"
                nl = "\r\n" if "\r\n" in block else "\n"
                end = block.rfind("</game>")
                ws = end
                while ws > 0 and block[ws - 1] in " \t\r\n":
                    ws -= 1
                tag = "<image>%s</image>" % html.escape("./" + rel, quote=False)
                block = block[:ws] + nl + pad + tag + block[ws:]
                stats["added"] += 1
        return block

    new = re.sub(r"[ \t]*<game\b[^>]*>.*?</game>[ \t]*\r?\n?", fix_game, text, flags=re.S)
    if new != text and not dry:
        bak = gl + ".r36s-bak"
        if not os.path.exists(bak):
            open(bak, "wb").write(raw)
        tmp = gl + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(new.encode(enc, errors="xmlcharrefreplace"))
        os.replace(tmp, gl)
    return stats


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry-run" in sys.argv
    tot = dict(paths=0, media=0, added=0, ghosts=0); files = 0
    for root in args:
        if not os.path.isdir(root):
            continue
        for sysname in sorted(os.listdir(root)):
            sd = os.path.join(root, sysname)
            if os.path.isfile(os.path.join(sd, "gamelist.xml")):
                st = fix_file(sd, dry)
                if st and any(st.values()):
                    files += 1
                    print("  %-14s paths %4d  art %4d  new art %4d  ghosts %3d" % (sysname, st["paths"], st["media"], st["added"], st["ghosts"]))
                    for k in tot: tot[k] += st[k]
    print("GAMELISTS %d fixed: %d game paths, %d art links, %d new pictures, %d ghost entries removed" % (
        files, tot["paths"], tot["media"], tot["added"], tot["ghosts"]))


if __name__ == "__main__":
    main()
