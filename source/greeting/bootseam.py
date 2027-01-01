"""One picture from power-on to menu: BMP (boot loader) -> 1.5 s shine film -> JPG (menu loading screen). All start from the same frame."""
import os, glob, gzip, subprocess, cv2, numpy as np
OUT="/home/claude/bootpack"; W,H,FPS=640,480,30; N=45
def base(t,season):
    if not season and t in("Folio","Noir","Aeolus"):
        import bootnew as b
        fr={"Folio":b.folio_frames,"Noir":b.noir_frames,"Aeolus":b.aeolus_frames}[t]()
        im=np.array(fr(2.05).convert("RGB"))[:,:,::-1].copy()
        return im
    v="out/%s/_inc/boot/logo%s.mp4"%(t,"-"+season if season else "")
    acc=[]
    for s in ("2.0","2.05","2.1","2.15"):
        r=subprocess.run(["ffmpeg","-v","error","-ss",s,"-i",v,"-frames:v","1","-f","rawvideo","-pix_fmt","bgr24","-"],capture_output=True).stdout
        acc.append(np.frombuffer(r,np.uint8).reshape(H,W,3))
    return acc[1].copy()
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
def film(im,path):
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); bg=cv2.GaussianBlur(g,(0,0),38)
    mask=cv2.GaussianBlur(np.clip((g-bg-18)/40,0,1),(0,0),0.8)                 # the bright parts: logo and letters
    halo=cv2.GaussianBlur(cv2.resize(im,(160,120)).astype(np.float32)*cv2.resize(mask,(160,120))[...,None],(0,0),7); halo=cv2.resize(halo,(W,H))
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s","640x480","-r",str(FPS),"-i","-","-c:v","libx264","-preset","slow","-crf","19","-profile:v","main","-pix_fmt","yuv420p","-movflags","+faststart","-an",path],stdin=subprocess.PIPE)
    f=im.astype(np.float32)
    for i in range(N):
        t=i/(N-1); c=-160+t*1.0*(W+H*0.45+320); band=np.exp(-(((xx+yy*0.45)-c)/46)**2)
        pulse=np.sin(np.pi*t)**2
        o=f+(255-f)*(mask*band*0.75)[...,None]+halo*0.35*pulse
        p.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
    p.stdin.close(); p.wait()
for t in ("Lumen","Cozy","Whiskers","Folio","Noir","Aeolus"):
    os.makedirs(OUT+"/"+t,exist_ok=True)
    for v in sorted(glob.glob("out/%s/_inc/boot/logo*.mp4"%t)):
        s=os.path.basename(v)[4:-4].lstrip("-"); k=s or "plain"; im=base(t,s); b="%s/%s/%s"%(OUT,t,k)
        cv2.imwrite(b+".jpg",im,[cv2.IMWRITE_JPEG_QUALITY,93]); film(im,b+".mp4")
        ok,buf=cv2.imencode(".bmp",im); buf=buf.tobytes(); assert len(buf)==921654
        with open(b+".bmp.gz","wb") as fo:
            with gzip.GzipFile(fileobj=fo,mode="wb",mtime=0) as z: z.write(buf)
