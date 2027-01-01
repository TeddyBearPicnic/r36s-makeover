"""The start-up pictures without words (the R36S writes the hello and the goodbye itself, see hello.py), and a few cheers for when a game starts.
words.py OUTDIR [themes...]      then letters.py OUTDIR [themes...]"""
import sys, os, glob, gzip, subprocess, cv2, numpy as np
OUT = sys.argv[1]; ONLY = sys.argv[2:]; sys.argv = ["words.py", "", OUT]
import hi
CHEERS = ["Have a good game", "Have fun!", "Good luck!", "Game on!", "Enjoy!", "Let's play!", "You've got this", "Ready? Go!", "Press start!", "Time to play"]
def case(t, s): return s if t in ("Cozy", "Folio") else s.upper()
ns = {}; src = open("/home/claude/themes2/bootseam.py").read(); i = src.index("yy,xx=np.mgrid"); j = src.index('for t in ("Lumen"'); ns.update(cv2=cv2, np=np, subprocess=subprocess, W=640, H=480, FPS=30, N=45); exec(src[i:j], ns)
def jpg(p, im): os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imwrite(p, im, [cv2.IMWRITE_JPEG_QUALITY, 92])
for t in ONLY or hi.P:
    for f in sorted(glob.glob(f"{hi.B}/{t}/*.jpg")):
        k = os.path.basename(f)[:-4]; im = cv2.imread(f); clean = hi.bg(t, im, k if k != "plain" else ""); o = f"{OUT}/{t}/{k}"
        jpg(o + ".jpg", clean)                                                   # menu loading: no words
        ns["film"](hi.text(t, clean, hi.greeting(t)), o + ".mp4"); ok, buf = cv2.imencode(".bmp", clean); buf = buf.tobytes(); assert len(buf) == 921654
        with open(o + ".bmp.gz", "wb") as fo:
            with gzip.GzipFile(fileobj=fo, mode="wb", mtime=0) as z: z.write(buf)
        if k == "plain":
            low = cv2.imread(f"{hi.T}/{t}/_inc/boot/loading.jpg"); y = 438 if t != "Folio" else 436
            for n, s in enumerate(CHEERS): a = hi.text(t, clean, case(t, s)); a[y:] = low[y:]; jpg(f"{OUT}/{t}/game/{n}.jpg", a)
            jpg(f"{OUT}/{t}/loading/loading.jpg", cv2.imread(f"{OUT}/{t}/game/0.jpg"))
    print(t, flush=True)
