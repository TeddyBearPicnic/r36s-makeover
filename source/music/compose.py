"""36 more menu songs for the R36S. Written as notes by this script (seeded, so always the same), played with the free FluidR3 GM sound set,
and cut so that they loop with no gap."""
import random,subprocess,os,sys,mido,numpy as np,soundfile as sf,pyloudnorm
SF='/usr/share/sounds/sf2/FluidR3_GM.sf2'; OUT='ogg'; TPB=480
N={n:i for i,n in enumerate(['C','C#','D','D#','E','F','F#','G','G#','A','A#','B'])}; N.update({'Db':1,'Eb':3,'Gb':6,'Ab':8,'Bb':10})
Q={'':(0,4,7),'m':(0,3,7),'7':(0,4,7,10),'m7':(0,3,7,10),'M7':(0,4,7,11),'m9':(0,3,7,10,14),'9':(0,4,7,10,14),'M9':(0,4,7,11,14),'sus':(0,5,7),'5':(0,7,12),'dim':(0,3,6,9),'6':(0,4,7,9),'m6':(0,3,7,9),'m7b5':(0,3,6,10),'7b9':(0,4,7,10,13)}
SC=dict(maj=(0,2,4,5,7,9,11),min=(0,2,3,5,7,8,10),dor=(0,2,3,5,7,9,10),mix=(0,2,4,5,7,9,10),pmaj=(0,2,4,7,9),pmin=(0,3,5,7,10),blues=(0,3,5,6,7,10),insen=(0,1,5,7,10),hijaz=(0,1,4,5,7,8,10),harm=(0,2,3,5,7,8,11),lyd=(0,2,4,6,7,9,11),phr=(0,1,3,5,7,8,10))
K,S,H,OH,R,C_,RIM,CL,SH,TAM,CAB,CGH,CGL,BOH,BOL,CLV,LT,MT,HT,TRI,WB=36,38,42,46,51,49,37,39,70,54,69,63,64,60,61,75,45,47,50,81,76
def chord(s):
    r=s[:2] if len(s)>1 and s[1] in '#b' else s[0]; return N[r],Q[s[len(r):]]
class Song:
    def __init__(s,name,style,bpm,key,scale,bars,meter=4,swing=0,seed=0):
        s.name,s.style,s.bpm,s.key,s.scale,s.bars,s.m,s.sw=name,style,bpm,N[key],SC[scale],bars,meter,swing; s.R=random.Random(name+str(seed)); s.ev=[]; s.ch=0; s.set={}; s.L=bars*meter
    def inst(s,prog,vol=90,pan=64,rev=45,cho=10,drums=False):
        if drums: c=9
        else:
            c=s.ch if s.ch<9 else s.ch+1; s.ch+=1
        s.set[c]=(prog,vol,pan,rev,cho); return c
    def n(s,c,t,p,d,v=80,h=.008):
        """one note. t and d in beats; small human timing and a swing on the off-eighths"""
        b=t%1
        if s.sw and abs(b-.5)<.01: t+=s.sw
        if s.sw and abs(b-.75)<.01: t+=s.sw*.5
        while p>108: p-=12
        v=max(12,min(122,int(v+s.R.uniform(-6,6)))); s.ev.append((max(0,t+s.R.uniform(-h,h)),c,int(p),max(.05,d),v))
    def prog(s,P): s.P=[chord(x) for x in P.split()]; return s
    def at(s,bar): return s.P[bar%len(s.P)]
    def voic(s,bar,lo):
        """chord notes near `lo`, so the hand hardly moves between chords"""
        r,q=s.at(bar); out=[]
        for i in q:
            p=(r+i)%12
            while p<lo%12+0: p+=12
            p+=lo-lo%12
            if p-lo>11: p-=12
            out.append(p)
        return sorted(set(out))
    def sc(s,lo,hi): return [p for p in range(lo,hi+1) if (p-s.key)%12 in s.scale]
    def drums(s,pat,bars=None,v=1.0,fill=True):
        """pat: {note: 'x..o' 16ths per bar}"""
        d=s.dr
        for b in (bars if bars is not None else range(s.bars)):
            for k,p in pat.items():
                p=p.replace(' ',''); st=s.m/len(p)
                for i,c in enumerate(p):
                    if c=='.': continue
                    if fill and b%8==7 and i*st>=s.m-1 and k in(K,S): continue
                    s.n(d,b*s.m+i*st,k,.2,{'x':92,'X':110,'o':58,'g':36}[c]*v,.004)
            if fill and b%8==7:
                for i,k in enumerate([S,S,HT,MT] if s.R.random()<.5 else [HT,HT,MT,LT]): s.n(d,b*s.m+s.m-1+i*.25,k,.2,(70+i*9)*v,.004)
    def melody(s,c,lo,hi,rh,form='AABA',v=86,oct2=True,leg=.92,rest=(),grace=0,bars=None,chordy=.75):
        """A tune built from two-bar ideas that come back (form), fitted to the chords under it."""
        scl=s.sc(lo,hi); idea={}; B=s.m; bars=bars or range(s.bars); pos=len(scl)//2
        blk=4
        for bi in range(0,len(bars),blk):
            f=form[(bi//blk)%len(form)]
            if f=='-': continue
            if f not in idea:
                I=[]
                for half in range(2):
                    r=s.R.choice(rh); mv=[s.R.choice([-2,-1,-1,0,1,1,2,3,-3]) for _ in r]
                    I.append((r,mv))
                idea[f]=[I[0],I[1],I[0],(s.R.choice(rh),[s.R.choice([-2,-1,1,2]) for _ in range(16)])]
            p=len(scl)//2+(2 if f=='B' else 0)
            for k in range(blk):
                if bi+k>=len(bars): break
                b=bars[bi+k]; r,mv=idea[f][k]; t=0; ct=[(s.at(b)[0]+i)%12 for i in s.at(b)[1]]
                L=[x for x in r]; 
                for j,x in enumerate(L):
                    if x<0: t+=-x; continue
                    p+=mv[j%len(mv)]
                    if p<1: p=2
                    if p>len(scl)-2: p=len(scl)-3
                    q=p; strong=(t%1==0 and x>=1) or t==0 or j==len(L)-1
                    if strong and s.R.random()<chordy+.2:
                        cand=[i for i in range(len(scl)) if scl[i]%12 in ct]
                        if cand: q=min(cand,key=lambda i:(abs(i-p),i)); p=q
                    nt=scl[q]; nt=(s.key+12*((nt-s.key)//12)) if k==3 and bi+blk>=len(bars) and j==len(L)-1 and (s.key%12) in ct else nt
                    if grace and s.R.random()<grace and x>=.5: s.n(c,b*B+t-.07,nt+s.R.choice([1,2]),.07,v-22)
                    s.n(c,b*B+t,nt,x*leg,v+(8 if t==0 else 0)-(4 if t%1 else 0)); t+=x
    def bass(s,c,pat,lo=33,v=92,leg=.85):
        """pat: list of (beat, 'r'oot '5'th '3'rd 'o'ctave 'a'pproach, length)"""
        for b in range(s.bars):
            r,q=s.at(b); nx=s.at((b+1)%s.bars)[0]; base=lo+(r-lo)%12
            for t,w,d in (pat if not callable(pat) else pat(b)):
                p={'r':base,'5':base+7 if base+7<lo+17 else base-5,'3':base+q[1],'o':base+12,'7':base+10,'2':base+2}.get(w)
                if w=='a': nb=lo+(nx-lo)%12; p=nb-1 if s.R.random()<.5 else nb+1 if (nb+1-s.key)%12 in s.scale else nb-1
                s.n(c,b*s.m+t,p,d*leg,v)
    def comp(s,c,hits,lo=55,v=62,strum=0,bars=None,top=0):
        for b in bars or range(s.bars):
            V=s.voic(b,lo)+([s.voic(b,lo)[0]+12] if top else [])
            for h in hits:
                t,d=h[:2]; vv=v*(h[2] if len(h)>2 else 1)
                for i,p in enumerate(V): s.n(c,b*s.m+t+i*strum,p,d,vv)
    def arp(s,c,order,step,lo=60,v=60,d=None,bars=None,span=1):
        for b in bars or range(s.bars):
            V=s.voic(b,lo); V=[p+12*o for o in range(span+1) for p in V]; k=int(round(s.m/step))
            for i in range(k):
                o=order[i%len(order)]
                if o is None: continue
                s.n(c,b*s.m+i*step,V[o%len(V)],d or step*1.6,v+(7 if i%4==0 else 0))
    def render(s):
        mf=mido.MidiFile(ticks_per_beat=TPB); tr=mido.MidiTrack(); mf.tracks.append(tr); E=[]
        tr.append(mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(s.bpm)))
        for c,(p,v,pan,rev,cho) in s.set.items():
            tr.append(mido.Message('program_change',channel=c,program=p,time=0))
            for cc,x in((7,v),(10,pan),(91,rev),(93,cho)): tr.append(mido.Message('control_change',channel=c,control=cc,value=x,time=0))
        for rep in range(3):
            for t,c,p,d,v in s.ev:
                a=int((t+rep*s.L)*TPB); E.append((a,1,mido.Message('note_on',channel=c,note=p,velocity=v))); E.append((a+max(20,int(d*TPB)),0,mido.Message('note_off',channel=c,note=p,velocity=0)))
        E.sort(key=lambda e:(e[0],e[1])); last=0
        for a,_,m in E: tr.append(m.copy(time=a-last)); last=a
        os.makedirs('mid',exist_ok=True); os.makedirs(OUT,exist_ok=True); mid='mid/%s.mid'%s.name; mf.save(mid); wav='/tmp/%s.wav'%s.name.replace(' ','_')
        subprocess.run(['fluidsynth','-ni','-q','-g','0.5','-r','44100','-F',wav,SF,mid],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        x,sr=sf.read(wav); n=int(round(s.L*60/s.bpm*sr)); y=x[n:2*n].copy(); f=int(.08*sr); k=np.linspace(0,1,f)[:,None]; y[-f:]=y[-f:]*(1-k)+x[n-f:n]*k        # the middle round: it starts with the tail of the one before, so the end meets the start
        os.remove(wav); g=-16-pyloudnorm.Meter(sr).integrated_loudness(y); y*=10**(g/20); pk=np.abs(y).max()
        if pk>.97:                                       # a soft ceiling, only on the peaks
            th=.72; a=np.abs(y); y=np.where(a>th,np.sign(y)*(th+(.96-th)*np.tanh((a-th)/(.96-th))),y)
        jump=np.abs(y[0]-y[-1]).max(); typ=np.abs(np.diff(y,axis=0)).max()
        sf.write('/tmp/o.wav',y,sr); subprocess.run(['oggenc','-Q','-q','4','-t',s.name,'-a','R36S Makeover','-o','%s/%s.ogg'%(OUT,s.name),'/tmp/o.wav'],check=True)
        print('%-22s %-14s %5.1fs peak %.2f lufs %.1f wrap %.3f/%.3f notes %d'%(s.name,s.style,n/sr,np.abs(y).max(),pyloudnorm.Meter(sr).integrated_loudness(y),jump,typ,len(s.ev)),flush=True)
