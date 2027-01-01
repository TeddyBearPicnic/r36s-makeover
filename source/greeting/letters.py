"""The letters each theme's greeting is written with, ready-made, so the R36S can write any name without a font library.
letters.py OUTDIR [themes...]   ->  OUTDIR/<theme>/letters.bin  (zlib; see hello.py for the layout)"""
import sys, os, json, zlib, struct, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
OUT = sys.argv[1]; ONLY = sys.argv[2:]; sys.argv = ["x", "", ""]
import hi
CH = [c for c in "".join(map(chr, range(32, 127))) + "ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÑÒÓÔÕÖØÙÚÛÜÝàáâãäåæçèéêëìíîïñòóôõöøùúûüýÿßŒœŠšŽžŁłĆćŃńŚśŹźŻżĄąĘęĞğİıŞşČčĎďĚěŇňŘřŤťŮů"]
def has(F, c): return c == " " or F.getmask(c).getbbox() is not None and bytes(F.getmask(c)) != bytes(F.getmask("\uffff"))
for t in ONLY or hi.P:
    _, _, (cx, cy), f, z, sp, col = hi.P[t]; S = 1 if t in ("Cozy", "Whiskers") else 4; pad = 27 if t == "Lumen" else 0
    head = {"cx": cx, "cy": cy, "col": col, "glow": [110, 110, 190] if pad else None, "sizes": []}; blob = b""
    for k in (1, .74, .54, .4):
        zz = round(z * k); F = ImageFont.truetype(f"{hi.T}/{t}/_inc/fonts/{f}", zz * S); up = -F.getbbox("H", anchor="ls")[1] / S; g = {}
        for c in CH:
            if not has(F, c): continue
            x0, y0, x1, y1 = F.getbbox(c, anchor="ls"); adv = F.getlength(c) / S
            if c == " " or x1 <= x0: g[c] = [round(adv, 2)]; continue
            L, T_, R, B = [int(np.floor(x0 / S)) - 1, int(np.floor(y0 / S)) - 1, int(np.ceil(x1 / S)) + 1, int(np.ceil(y1 / S)) + 1]; w, h = R - L, B - T_
            m = Image.new("L", (w * S, h * S)); d = ImageDraw.Draw(m); d.fontmode = "1" if S == 1 else "L"; d.text((-L * S, -T_ * S), c, font=F, fill=255, anchor="ls"); a = np.asarray(m.resize((w, h), Image.LANCZOS))
            g[c] = [round(adv, 2), L, T_, w, h, len(blob)]; blob += a.tobytes()
            if pad: b = cv2.GaussianBlur(cv2.copyMakeBorder(a, pad, pad, pad, pad, cv2.BORDER_CONSTANT).astype(np.float32), (0, 0), 9); blob += np.clip(b, 0, 255).astype(np.uint8).tobytes()
        head["sizes"].append({"space": sp * (1 if k == 1 else k), "up": round(up, 2), "pad": pad, "g": g})
    h = json.dumps(head, ensure_ascii=False, separators=(",", ":")).encode(); os.makedirs(f"{OUT}/{t}", exist_ok=True); open(f"{OUT}/{t}/letters.bin", "wb").write(zlib.compress(struct.pack("<I", len(h)) + h + blob, 9)); print(t, len(head["sizes"][0]["g"]), "letters", os.path.getsize(f"{OUT}/{t}/letters.bin"))
