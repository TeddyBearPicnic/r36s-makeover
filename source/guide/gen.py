import re,os,sys
from PIL import Image,ImageDraw,ImageFont
T='/home/claude/r12/themes/'
TH={ # fonts head/body, sizes, then per mode: bg, panel, text, dim, accent, accent text
 'Lumen':('BebasNeue-Regular.ttf','Poppins-Medium.ttf',38,15,14,dict(dark=('10131C','1B2030','F2F4F8','A5AEC0','7C8CFF','10131C'),light=('F4F5FA','FFFFFF','15171E','565D6C','4453D6','FFFFFF'))),
 'Cozy':('PixelifySans-Medium.ttf','VT323-Regular.ttf',32,21,5,dict(dark=('221F2D','322D42','F4ECDC','C9BFAE','F2A65A','221F2D'),light=('F3E8D6','FBF4E8','2A2430','665C6A','C9562A','FFFFFF'))),
 'Whiskers':('PixelifySans-Medium.ttf','VT323-Regular.ttf',32,21,5,dict(dark=('1C1F36','2B3052','F2EEF8','BDB7D0','F5C04A','1C1F36'),light=('F3EFF8','FFFFFF','26222C','625B6C','8A5A00','FFFFFF'))),
 'Folio':('Oxygen-Bold.ttf','Oxygen-Regular.ttf',30,15,14,dict(dark=('111113','1E1E22','F1F1F3','ABABB3','F1F1F3','111113'),light=('F3F3F4','FFFFFF','18181B','5A5A62','18181B','FFFFFF'))),
 'Noir':('BebasNeue-Regular.ttf','Poppins-Regular.ttf',38,15,4,dict(dark=('0C0C0C','1A1A1A','F4F1EC','AFA9A0','E0464C','0C0C0C'),light=('EFEBE4','F9F6F1','141414','5A5651','A3242A','FFFFFF'))),
 'Aeolus':('Bison-Bold.ttf','Poppins-Regular.ttf',36,15,14,dict(dark=('0E1420','1A2335','FFFFFF','A9B4C6','5BC0EB','0E1420'),light=('EAF2F8','FFFFFF','0E1420','4C586A','12658C','FFFFFF')))}
BT={'a':('A','D9433F','FFFFFF'),'b':('B','E0B021','231B00'),'x':('X','3B78E0','FFFFFF'),'y':('Y','2F9E57','FFFFFF')}
NAME=dict(l1='L1',r1='R1',l2='L2',r2='R2',start='START',select='SELECT',dpad='D-PAD',lstick='L STICK',rstick='R STICK')
ORDER=['dpad','lstick','rstick','a','b','x','y','l1','r1','l2','r2','start','select']
SYS={ # page: (title, subtitle, kind, buttons)   kind: rw = forwards and back, ff = forwards only, no = its own emulator
 'nes':('NES','Same spots as the real pad','rw','dpad=Move;a=A;b=B;start=Start;select=Select'),
 'snes':('Super Nintendo','Same spots as the real pad','rw','dpad=Move;a=A;b=B;x=X;y=Y;l1=L;r1=R;start=Start;select=Select'),
 'gb':('Game Boy','Same spots as the real thing','rw','dpad=Move;a=A;b=B;start=Start;select=Select'),
 'gba':('Game Boy Advance','Same spots as the real thing','rw','dpad=Move;a=A;b=B;l1=L;r1=R;start=Start;select=Select'),
 'md':('Sega Genesis','A B C are on Y B A','rw','dpad=Move;y=A;b=B;a=C;l1=X;x=Y;r1=Z;start=Start;select=Mode'),
 'sms':('Sega Master System','','rw','dpad=Move;b=Button 1 and Start;a=Button 2;start=Pause'),
 'gg':('Sega Game Gear','','rw','dpad=Move;b=Button 1;a=Button 2;start=Start'),
 'pce':('PC Engine','Also TurboGrafx-16','rw','dpad=Move;a=Button I;b=Button II;start=Run;select=Select'),
 'n64':('Nintendo 64','Z is on L1, where your finger is','no','lstick=Control stick;dpad=D-pad;b=A;y=B;l1=Z;r1=R;l2=L;rstick=C buttons;start=Start'),
 'psx':('PlayStation','','ff','dpad=Move;b=Cross;a=Circle;y=Square;x=Triangle;l1=L1;r1=R1;l2=L2;r2=R2;start=Start;select=Select'),
 'nds':('Nintendo DS','','no','dpad=Move;a=A;b=B;x=X;y=Y;l1=L;r1=R;start=Start;select=Select'),
 'psp':('PSP','','no','dpad=Move;lstick=Analog stick;b=Cross;a=Circle;y=Square;x=Triangle;l1=L;r1=R;start=Start;select=Select'),
 'dc':('Sega Dreamcast','','no','lstick=Analog stick;dpad=D-pad;b=A;a=B;y=X;x=Y;l2=Left trigger;r2=Right trigger;start=Start'),
 'arcade':('Arcade','SELECT puts in a coin','ff','dpad=Joystick;b=Button 1;a=Button 2;y=Button 3;x=Button 4;r1=Button 5;l1=Button 6;select=Insert coin;start=Start'),
 'neogeo':('Neo Geo','SELECT puts in a coin','ff','dpad=Joystick;b=A;a=B;y=C;x=D;select=Insert coin;start=Start'),
 'atari':('Atari 2600','','rw','dpad=Joystick;b=Fire;start=Reset: starts the game;select=Choose a game type'),
 'a5200':('Atari 5200','','ff','dpad=Joystick;b=Fire;a=Second fire;start=Start'),
 'msx':('MSX','Some games also want a keyboard key','ff','dpad=Move;a=Fire;b=Second button'),
 'lynx':('Atari Lynx','','rw','dpad=Move;a=A;b=B;l1=Option 1;r1=Option 2;start=Pause'),
 'ngp':('Neo Geo Pocket','','rw','dpad=Move;b=A;a=B;start=Option'),
 'port':('Ports','Each port has its own buttons','no','dpad=Move;a=Choose;b=Back;start=Menu, pause'),
 'scummvm':('ScummVM','A point and click adventure','no','lstick=Move the pointer;a=Left click;b=Right click;start=Menu'),
 'other':('Buttons','What most games use','ff','dpad=Move;a=Main button;b=Second button;start=Start, pause;select=Select')}
MAP='''nes nes|famicom nes|fds nes|snes snes|snes-hacks snes|sfc snes|satellaview snes|sufami snes|snesmsu1 snes|gb gb|gbc gb|sgb gb|gba gba|megadrive md|genesis md|msumd md|segacd md|sega32x md|mastersystem sms|sg-1000 sms|gamegear gg|pcengine pce|pcenginecd pce|turbografx pce|turbografxcd pce|supergrafx pce
n64 n64|n64dd n64|psx psx|nds nds|psp psp|pspminis psp|dreamcast dc|naomi arcade|atomiswave arcade|arcade arcade|mame arcade|mame2003 arcade|fbneo arcade|cps1 arcade|cps2 arcade|cps3 arcade|neogeo neogeo|neogeocd neogeo|atari2600 atari|atari5200 a5200|msx msx|msx2 msx|atarilynx lynx|ngp ngp|ngpc ngp|ports port|scummvm scummvm'''
S=2
def col(h,a=255): return tuple(int(h[i:i+2],16) for i in (0,2,4))+(a,)
def parse(b): return dict(x.split('=',1) for x in b.split(';'))
def draw(theme,mode,title,sub,kind,btn,out,game=False):
    hf,bf,hs,bs,R,M=TH[theme]; bg,panel,tx,dim,ac,act=M[mode]; d_=T+theme+'/_inc/fonts/'
    px=theme in('Cozy','Whiskers'); s=1 if px else S
    im=Image.new('RGB',(640*s,480*s),col(bg)[:3]); d=ImageDraw.Draw(im)
    if px: d.fontmode='1'
    F=lambda f,z:ImageFont.truetype(d_+f,int(round(z*s)))
    def w(t,f): return d.textlength(t,font=f)/s
    def T_(x,y,t,f,c,an='lm'): d.text((x*s,y*s),t,font=f,fill=col(c)[:3],anchor=an)
    def box(x,y,ww,h,r,c): d.rounded_rectangle((x*s,y*s,(x+ww)*s-1,(y+h)*s-1),r*s,fill=col(c)[:3])
    h1=F(hf,hs); 
    while w(title,h1)>430: hs-=2; h1=F(hf,hs)
    T_(26,38,title,h1,tx); small=F(bf,bs-(2 if px else 2.5)); body=F(bf,bs)
    if sub: T_(27,66,sub,small,dim)
    hint='Fn + Y closes this'; T_(614,38,hint,small,dim,'rm')
    rows=[(k,btn[k]) for k in ORDER if k in btn]; n=len(rows); top=88; area=222 if kind!='no' else 262
    extra=btn.get('extra'); 
    if extra: area-=30
    col1=(n+1)//2; rh=min(46,area/max(col1,4)); cw=289
    cap=F(bf,bs-(3 if px else 3.5)); 
    for i,(k,t) in enumerate(rows):
        x=26 if i<col1 else 26+cw+10; y=top+(i if i<col1 else i-col1)*rh; box(x,y,cw,rh-6,min(R,(rh-6)/2),panel); cy=y+(rh-6)/2; r=min(13,(rh-10)/2)
        if k in BT:
            l,c,f=BT[k]
            if px: box(x+10,cy-r,2*r,2*r,4,c)
            else: d.ellipse(((x+10)*s,(cy-r)*s,(x+10+2*r)*s,(cy+r)*s),fill=col(c)[:3])
            T_(x+10+r+(0.5 if px else 0),cy+(-1 if px else 0),l,F(bf if px else ('Oxygen-Bold.ttf' if theme=='Folio' else bf),bs),f,'mm'); lx=x+10+2*r+12
        else:
            l=NAME[k]; ww=max(34,w(l,cap)+14); box(x+10,cy-r+1,ww,2*r-2,3 if px else 7,ac); T_(x+10+ww/2,cy+(-1 if px else 0),l,cap,act,'mm'); lx=x+10+ww+12
        f=body; z=bs
        while w(t,f)>x+cw-8-lx and z>9: z-=.5 if not px else 1; f=F(bf,z)
        T_(lx,cy,t,f,tx)
    y=top+col1*rh
    if extra:
        f=body; z=bs
        while w(extra,f)>586 and z>10: z-=.5 if not px else 1; f=F(bf,z)
        T_(27,y+14,extra,f,tx)
    # shortcuts
    its={'rw':[('R1','2x faster'),('R2','4x faster'),('UP','Save here'),('L1','2x back'),('L2','4x back'),('DOWN','Load'),('X','Game menu'),('Y','This page'),('START','Quit')],
         'ff':[('R1','2x faster'),('R2','4x faster'),('UP','Save here'),('X','Game menu'),('Y','This page'),('DOWN','Load'),('START','Quit')],'no':[('START','Quit')]}[kind]
    rowsn=(len(its)+2)//3; ph=36+rowsn*27; py=480-16-ph; box(20,py,600,ph,min(R,12),panel); T_(36,py+17,'Hold Fn and press' if kind!='no' else 'To leave the game',small,dim)
    for i,(k,t) in enumerate(its):
        if kind=='no': k='SELECT + START'
        x=36+(i%3)*196; cy=py+44+(i//3)*27; ww=max(34,w(k,cap)+14); box(x,cy-11,ww,22,3 if px else 6,ac); T_(x+ww/2,cy+(-1 if px else 0),k,cap,act,'mm'); T_(x+ww+9,cy,t,body,tx)
    if s>1: im=im.resize((640,480),Image.LANCZOS)
    os.makedirs(os.path.dirname(out),exist_ok=True); im.quantize(96,method=Image.Quantize.MAXCOVERAGE,dither=0).save(out,optimize=True)
def games():
    for i,l in enumerate(open('games.txt')):
        if not l.strip() or l[0]=='#': continue
        p=l.rstrip('\n').split('|'); yield p[0],'|'.join(p[1:-2]),p[-2],p[-1]
if __name__=='__main__':
    O=sys.argv[1]; sysmap=dict(x.split() for x in MAP.replace('\n','|').split('|')); only=sys.argv[2:] 
    os.makedirs(O,exist_ok=True); open(O+'/systems.txt','w').write(''.join('%s %s\n'%kv for kv in sysmap.items())); G=list(games()); idx=[]
    for i,(sy,rx,t,b) in enumerate(G): idx.append('%s|g%02d|%s\n'%(sy,i,rx))
    open(O+'/games.txt','w').write(''.join(idx))
    L=[]                                                   # the same for bash, which has no 'but not' in its patterns: that goes in a field of its own
    for l in idx:
        sy,p,rx=l.rstrip('\n').split('|',2); m=re.search(r'\(\?!(.*)\)$',rx); no='' 
        if m: no=m.group(1).replace('.*','').strip(); rx=rx[:m.start()]
        L.append('\t'.join([sy,p,rx.replace('[e\u00e9]','.{1,2}'),no or '-'])+'\n')
    open(O+'/games.sh.txt','w').write(''.join(L))
    for th in TH:
        for m in('dark','light'):
            if only and th+m not in only: continue
            for k,(t,su,kind,b) in SYS.items(): draw(th,m,t,su,kind,parse(b),f'{O}/{th}/{m}/{k}.png')
            for i,(sy,rx,t,b) in enumerate(G):
                base=SYS[sysmap[sy.split(',')[0]]]; bb=parse(b)
                for k in('dpad','start','select','lstick'):
                    if k in parse(base[3]) and k not in bb and (k!='select' or sy[0]!='n' or True): bb[k]=parse(base[3])[k]
                draw(th,m,t,base[0]+('' if 'extra' not in bb else ''),base[2],bb,f'{O}/{th}/{m}/g{i:02d}.png',True)
