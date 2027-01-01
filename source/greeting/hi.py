"""The start-up pictures with a greeting instead of the theme's name.  hi.py NAME OUTDIR"""
import sys,os,glob,cv2,numpy as np,gzip,subprocess
from PIL import Image,ImageDraw,ImageFont
NAME=sys.argv[1]; OUT=sys.argv[2]; B='/home/claude/r12/boot'; T='/home/claude/r12/themes'
# rows of the old title (top, bottom), its columns, where the new text is centred, font, size, letter space, colour
P={'Lumen':((290,364),(150,490),(320,328),'BebasNeue-Regular.ttf',82,7,(255,255,255)),'Cozy':((290,350),(190,440),(315,322),'PixelifySans-Medium.ttf',50,6,(244,236,220)),'Whiskers':((140,190),(130,510),(320,167),'PixelifySans-Medium.ttf',50,6,(244,240,250)),
   'Folio':((340,402),(190,450),(320,371),'Oxygen-Bold.ttf',60,5,(246,246,248)),'Noir':((200,300),(180,470),(320,254),'BebasNeue-Regular.ttf',108,7,(246,242,236)),'Aeolus':((195,283),(150,490),(320,241),'Bison-Bold.ttf',96,5,(255,255,255))}
def bg(t,im,season):
    """takes the letters away: the background is smooth, so each row is filled in from both sides of the title"""
    (y0,y1),(x0,x1)=P[t][:2]; plain=cv2.imread(f'{B}/{t}/plain.jpg'); base=plain.copy().astype(np.float32); n=x1-x0
    L=plain[y0:y1,x0-14:x0-2].astype(np.float32); R=plain[y0:y1,x1+2:x1+14].astype(np.float32); l=np.median(L,1); r=np.median(R,1)
    k=np.linspace(0,1,n)[None,:,None]; fill=cv2.GaussianBlur(l[:,None]*(1-k)+r[:,None]*k,(1,15),0) if t!='Cozy' else None
    if t=='Lumen':                                      # a soft round glow: keep its shape
        f=plain.copy(); g=cv2.cvtColor(plain,cv2.COLOR_BGR2GRAY); m=np.zeros(g.shape,np.uint8); m[y0:y1,x0:x1]=(g[y0:y1,x0:x1]>42).astype(np.uint8)*255; fill=cv2.inpaint(f,cv2.dilate(m,np.ones((9,9))),7,cv2.INPAINT_TELEA)[y0:y1,x0:x1].astype(np.float32)
    if t in('Cozy','Whiskers'):                         # a woven pattern, stars: take the letters out, fill with what is beside them
        f=plain.copy(); g=cv2.cvtColor(plain,cv2.COLOR_BGR2GRAY); m=np.zeros(g.shape,np.uint8); m[y0:y1,x0:x1]=(g[y0:y1,x0:x1]>(70 if t=='Cozy' else 60)).astype(np.uint8); m=cv2.dilate(m,np.ones((9,9)))
        src=f.copy(); 
        if t=='Cozy': sh=16*((x0-20)//16); pat=np.median(np.stack([f[y0:y1,32+16*i:48+16*i] for i in range(6)]),0); fill=np.tile(pat,(1,n//16+2,1)); off=(x0-32)%16; fill=fill[:,off:off+n]; mm=m[y0:y1,x0:x1,None]>0; fill=np.where(mm,fill,f[y0:y1,x0:x1])
        else: mm=m[y0:y1,x0:x1,None]>0; c=np.median(f[y0:y1,20:120].reshape(y1-y0,-1,3),1)[:,None]; fill=np.where(mm,c,f[y0:y1,x0:x1])
    if t in('Folio','Noir','Aeolus'):                   # only the letters themselves, with soft edges, and film grain where there was some
        g=cv2.cvtColor(plain,cv2.COLOR_BGR2GRAY)[y0:y1,x0:x1].astype(np.float32); bgl=(l.mean(1)[:,None]*(1-k[...,0])+r.mean(1)[:,None]*k[...,0]); m=(np.abs(g-bgl)>(34 if t=='Noir' else 4)).astype(np.uint8); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3))); m=cv2.dilate(m,np.ones((15,15))); m=cv2.GaussianBlur(m.astype(np.float32),(0,0),3)[...,None]
        if t=='Noir': h=y1-y0; q=plain[62:62+h,x0:x1].astype(np.float32); q2=plain[y0:y1,x0-60:x0].astype(np.float32); u=cv2.GaussianBlur(plain[y0-16:y0-4,x0:x1].astype(np.float32).mean(0)[None],(61,1),0); d=cv2.GaussianBlur(plain[y1+4:y1+16,x0:x1].astype(np.float32).mean(0)[None],(61,1),0); v=np.linspace(0,1,h)[:,None,None]; fill=u*(1-v)+d*v+(q-cv2.GaussianBlur(q,(0,0),6))
        fill=plain[y0:y1,x0:x1]*(1-m)+fill*m
    base[y0:y1,x0:x1]=fill
    if season:                                          # the flakes and confetti of this season, drawn again on top
        d=np.abs(im.astype(np.int16)-plain.astype(np.int16)).max(2); m=cv2.GaussianBlur((d>34).astype(np.float32),(0,0),.7)[...,None]; m=np.clip(m*1.5,0,1); base=base*(1-m)+im*m
    return np.clip(base,0,255).astype(np.uint8)
def text(t,im,s):
    _,(x0,x1),(cx,cy),f,z,sp,c=P[t]; S=1 if t in('Cozy','Whiskers') else 4
    while True:
        F=ImageFont.truetype(f'{T}/{t}/_inc/fonts/{f}',z*S); w=sum(F.getlength(ch)+sp*S for ch in s)-sp*S
        if w<=560*S or z<20: break
        z-=4
    m=Image.new('L',(640*S,480*S)); d=ImageDraw.Draw(m); x=cx*S-w/2
    if S==1: d.fontmode='1'
    for ch in s: d.text((round(x),cy*S),ch,font=F,fill=255,anchor='lm' if S==1 else 'ls') if False else d.text((round(x),cy*S+F.getbbox('H',anchor='ls')[1]/-2),ch,font=F,fill=255,anchor='ls'); x+=F.getlength(ch)+sp*S
    a=np.asarray(m.resize((640,480),Image.LANCZOS),np.float32)[...,None]/255; col=np.array(c[::-1],np.float32)
    o=im.astype(np.float32); 
    if t=='Lumen': g=cv2.GaussianBlur(a[...,0],(0,0),9)[...,None]; o=o+np.array((190,110,110),np.float32)*g*.35
    return np.clip(o*(1-a)+col*a,0,255).astype(np.uint8)
def greeting(t): return ('Hi '+NAME+'!' if NAME else 'Hi!') if t=='Folio' else ('HI '+NAME.upper() if NAME else 'HI!') if t!='Cozy' else ('Hi '+NAME if NAME else 'Hi!')
if __name__=='__main__':
    sys.path.insert(0,'/home/claude/themes2'); src=open('/home/claude/themes2/bootseam.py').read(); ns={}; i=src.index('yy,xx=np.mgrid'); j=src.index('for t in ("Lumen"'); ns.update(cv2=cv2,np=np,subprocess=subprocess,W=640,H=480,FPS=30,N=45); exec(src[i:j],ns)
    still='still' in sys.argv
    for t in P:
        os.makedirs(f'{OUT}/{t}',exist_ok=True)
        for f in sorted(glob.glob(f'{B}/{t}/*.jpg')):
            k=os.path.basename(f)[:-4]; im=cv2.imread(f); im=text(t,bg(t,im,k if k!='plain' else ''),greeting(t)); o=f'{OUT}/{t}/{k}'; cv2.imwrite(o+'.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,93])
            if still: continue
            ns['film'](im,o+'.mp4'); ok,buf=cv2.imencode('.bmp',im); buf=buf.tobytes(); assert len(buf)==921654
            with open(o+'.bmp.gz','wb') as fo:
                with gzip.GzipFile(fileobj=fo,mode='wb',mtime=0) as z: z.write(buf)
