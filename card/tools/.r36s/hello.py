#!/usr/bin/env python3
"""Writes the hello and goodbye pictures with the name from tools/your-name.txt, in the theme's own letters. Plain Python, no extra packages.
  hello.py make THEME LOOK     hello.bmp, hello.avi and bye.avi in <lib>/made (only when something changed)
  hello.py name                the name as it will be written
No name: "Hi!" and "Bye!"."""
import os, sys, json, gzip, zlib, struct, unicodedata
LIB = os.environ.get("R36S_LIB", "/usr/local/lib/r36s"); OUT = os.path.join(LIB, "made"); W, H = 640, 480; ROW = W * 3
VERSION = "1"


def name():
    for r in os.environ.get("R36S_ROOTS", "/roms /roms2").split():
        try:
            with open(os.path.join(r, "tools", "your-name.txt"), "rb") as f: b = f.read(400)
        except OSError: continue
        for enc in ("utf-16",) if b[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "latin-1"):
            try: t = b.decode(enc); break
            except UnicodeDecodeError: continue
        else: return ""
        line = next((l.strip() for l in t.splitlines() if l.strip() and not l.strip().startswith("#")), "")
        return " ".join("".join(c for c in line if c.isprintable()).split())[:16].strip()
    return ""


def words(theme, who):
    """(hello, bye)"""
    if theme == "Folio": a, b = ("Hi %s!" % who, "Bye %s!" % who) if who else ("Hi!", "Bye!")
    else: a, b = ("Hi " + who, "Bye " + who) if who else ("Hi!", "Bye!")
    return (a, b) if theme in ("Cozy", "Folio") else (a.upper(), b.upper())


class Letters:
    def __init__(self, theme):
        with open(os.path.join(LIB, "boot", theme, "letters.bin"), "rb") as f: b = zlib.decompress(f.read())
        n = struct.unpack_from("<I", b)[0]; self.h = json.loads(b[4:4 + n].decode("utf-8")); self.blob = b[4 + n:]

    def fit(self, s):
        """Letters this theme doesn't have: without the accent, or left out."""
        g = self.h["sizes"][0]["g"]; out = ""
        for c in s:
            if c in g: out += c; continue
            out += "".join(x for x in unicodedata.normalize("NFKD", c) if x in g)
        return " ".join(out.split())

    def write(self, pic, s):
        """pic: bytearray of B, G, R rows from the top"""
        for z in self.h["sizes"]:
            wide = sum(z["g"][c][0] + z["space"] for c in s) - z["space"]
            if wide <= 560: break
        x = self.h["cx"] - wide / 2; y = round(self.h["cy"] + z["up"] / 2); r, g, b = self.h["col"]; put = []
        for c in s:
            q = z["g"][c]
            if len(q) > 1: put.append((round(x) + q[1], y + q[2], q[3], q[4], q[5]))
            x += q[0] + z["space"]
        if self.h["glow"]:
            gr, gg, gb = [v * 0.35 / 255 for v in self.h["glow"]]; p = z["pad"]
            for gx, gy, w, h, o in put:
                o += w * h; w2 = w + 2 * p
                for j in range(h + 2 * p):
                    yy = gy - p + j
                    if not 0 <= yy < H: continue
                    row = self.blob[o + j * w2:o + (j + 1) * w2]; i = (yy * W + gx - p) * 3
                    for k, a in enumerate(row):
                        if a and 0 <= gx - p + k < W:
                            q = i + k * 3; pic[q] = min(255, int(pic[q] + a * gb)); pic[q + 1] = min(255, int(pic[q + 1] + a * gg)); pic[q + 2] = min(255, int(pic[q + 2] + a * gr))
        for gx, gy, w, h, o in put:
            for j in range(h):
                yy = gy + j
                if not 0 <= yy < H: continue
                row = self.blob[o + j * w:o + (j + 1) * w]; i = (yy * W + gx) * 3
                for k, a in enumerate(row):
                    if a and 0 <= gx + k < W:
                        q = i + k * 3; n = 255 - a
                        pic[q] = (pic[q] * n + b * a) // 255; pic[q + 1] = (pic[q + 1] * n + g * a) // 255; pic[q + 2] = (pic[q + 2] * n + r * a) // 255


def flip(b): return b"".join(b[i:i + ROW] for i in range((H - 1) * ROW, -1, -ROW))


def avi(path, frames, fps):
    """The simplest film there is: whole pictures, one after the other (rows from the bottom, like a BMP)."""
    size = ROW * H; n = len(frames); ch = lambda t, d: t + struct.pack("<I", len(d)) + d; ls = lambda t, d: ch(b"LIST", t + d)
    top = ch(b"avih", struct.pack("<14I", 1000000 // fps, size * fps, 0, 0x10, n, 0, 1, size, W, H, 0, 0, 0, 0))
    st = ch(b"strh", b"vidsDIB " + struct.pack("<IHHIIIIIIIIhhhh", 0, 0, 0, 0, 1, fps, 0, n, size, 0xffffffff, 0, 0, 0, W, H)) + ch(b"strf", struct.pack("<IiiHHIIiiII", 40, W, H, 1, 24, 0, size, 0, 0, 0, 0))
    head = ls(b"hdrl", top + ls(b"strl", st)); body = n * (size + 8); idx = b"".join(b"00db" + struct.pack("<III", 0x10, 4 + i * (size + 8), size) for i in range(n))
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 4 + len(head) + 12 + body + 8 + len(idx)) + b"AVI " + head + b"LIST" + struct.pack("<I", 4 + body) + b"movi")
        for p in frames: f.write(b"00db" + struct.pack("<I", size)); f.write(p)
        f.write(ch(b"idx1", idx))


def make(theme, look):
    who = name(); key = "|".join((VERSION, theme, look, who, str(os.path.getmtime(os.path.join(LIB, "boot", theme, "letters.bin"))))); stamp = os.path.join(OUT, "for.txt")
    try:
        if open(stamp, encoding="utf-8").read() == key and all(os.path.exists(os.path.join(OUT, f)) for f in ("hello.bmp", "hello.avi", "bye.avi")): return
    except (OSError, ValueError): pass
    os.makedirs(OUT, exist_ok=True)
    if os.path.exists(stamp): os.remove(stamp)
    L = Letters(theme); who = L.fit(who.upper() if theme not in ("Cozy", "Folio") else who); a, b = words(theme, who)
    def clean(k):
        with gzip.open(os.path.join(LIB, "boot", theme, k + ".bmp.gz")) as f: d = f.read()
        assert len(d) == 54 + ROW * H; return d[:54], bytearray(flip(d[54:]))
    head, pic = clean(look); L.write(pic, L.fit(a)); up = flip(bytes(pic))
    with open(os.path.join(OUT, "hello.new"), "wb") as f: f.write(head + up)
    os.replace(os.path.join(OUT, "hello.new"), os.path.join(OUT, "hello.bmp"))
    avi(os.path.join(OUT, "hello.avi"), [up] * 5, 3)
    head, pic = clean("plain"); L.write(pic, L.fit(b)); up = flip(bytes(pic))
    dark = [up.translate(bytes(int(v * k / 8) for v in range(256))) for k in (7, 6, 5, 4, 3, 2, 1, 0)]      # the light goes out
    avi(os.path.join(OUT, "bye.avi"), [up] * 11 + dark, 10)
    with open(stamp, "w", encoding="utf-8") as f: f.write(key)


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]: make(sys.argv[2], sys.argv[3])
    else: print(name())
