"""Every picture with words on it: hello (power-on), bye (power-off), no words (menu loading), and a few cheers for when a game starts.
words.py NAME OUTDIR [themes...]      NAME '' gives Hi! and Bye!"""
import sys, os, glob, gzip, subprocess, cv2, numpy as np
sys.argv = [sys.argv[0]] + sys.argv[1:]; NAME, OUT = sys.argv[1], sys.argv[2]; ONLY = sys.argv[3:]
import hi
CHEERS = ["Have a good game", "Have fun!", "Good luck!", "Game on!", "Enjoy!", "Let's play!", "You've got this", "Ready? Go!", "Press start!", "Time to play"]
def case(t, s): return s if t in ("Cozy", "Folio") else s.upper()
def bye(t): return case(t, "Bye " + NAME) if NAME else case(t, "Bye!")
ns = {}; src = open("/home/claude/themes2/bootseam.py").read(); i = src.index("yy,xx=np.mgrid"); j = src.index('for t in ("Lumen"'); ns.update(cv2=cv2, np=np, subprocess=subprocess, W=640, H=480, FPS=30, N=45); exec(src[i:j], ns)
def fade(im, path):
    """1.7 s: stands still, then the light goes out"""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "640x480", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-profile:v", "main", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", path], stdin=subprocess.PIPE)
    for n in range(51): k = 1 if n < 30 else max(0.0, 1 - (n - 29) / 18); p.stdin.write(np.clip(im.astype(np.float32) * k, 0, 255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
def jpg(p, im): os.makedirs(os.path.dirname(p), exist_ok=True); cv2.imwrite(p, im, [cv2.IMWRITE_JPEG_QUALITY, 92])
for t in ONLY or hi.P:
    for f in sorted(glob.glob(f"{hi.B}/{t}/*.jpg")):
        k = os.path.basename(f)[:-4]; im = cv2.imread(f); clean = hi.bg(t, im, k if k != "plain" else ""); o = f"{OUT}/{t}/{k}"
        jpg(o + ".jpg", clean)                                                   # menu loading: no words
        a = hi.text(t, clean, hi.greeting(t)); ns["film"](a, o + ".mp4"); ok, buf = cv2.imencode(".bmp", a); buf = buf.tobytes(); assert len(buf) == 921654
        with open(o + ".bmp.gz", "wb") as fo:
            with gzip.GzipFile(fileobj=fo, mode="wb", mtime=0) as z: z.write(buf)
        if k == "plain":
            fade(hi.text(t, clean, bye(t)), f"{OUT}/{t}/bye.mp4"); low = cv2.imread(f"{hi.T}/{t}/_inc/boot/loading.jpg"); y = 438 if t != "Folio" else 436
            for n, s in enumerate(CHEERS): a = hi.text(t, clean, case(t, s)); a[y:] = low[y:]; jpg(f"{OUT}/{t}/game/{n}.jpg", a)
            jpg(f"{OUT}/{t}/loading/loading.jpg", cv2.imread(f"{OUT}/{t}/game/0.jpg"))
    print(t, flush=True)
