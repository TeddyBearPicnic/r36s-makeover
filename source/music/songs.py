from compose import *
L=[]
def song(f): L.append(f); return f
# rhythms in beats; minus = rest
def funk(name,bpm,key,P,lead,keys,sw=.04,seed=0):
    s=Song(name,'Funk',bpm,key,'blues' if seed%2 else 'dor',32,swing=sw,seed=seed).prog(P); s.dr=s.inst(0,96,drums=True,rev=25)
    b=s.inst(36,100,rev=15); k=s.inst(keys,72,40,35,30); g=s.inst(28,62,92,30); l=s.inst(lead,84,64,50); br=s.inst(61,66,78,45)
    s.drums({K:'X..x..x...x..x..',S:'....X..g.g..X..g',H:'x.xxx.xxx.xxx.x.',OH:'..............o.'})
    s.bass(b,lambda i:[(0,'r',.4),(.75,'r',.2),(1.5,'o',.25),(1.75,'7',.2),(2.5,'r',.4),(3,'5',.3),(3.5,'7',.25),(3.75,'a',.2)] if i%2==0 else [(0,'r',.3),(.5,'o',.2),(1.5,'r',.25),(2.25,'5',.25),(2.75,'7',.2),(3.5,'a',.4)],lo=29)
    s.comp(k,[(0,.3),(1.75,.25),(2.5,.5),(3.25,.2,.8)],lo=58,v=58); s.comp(g,[(i*.5+.25,.1,.7+.3*(i%2)) for i in range(8)],lo=64,v=44)
    s.melody(l,62,81,[[.5,.5,-.5,.5,1,-1],[-.5,.5,.5,.5,.75,.25,-1],[.75,.75,.5,1,-1]],'AA-BAAB-',v=84)
    s.comp(br,[(0,.25),(.75,.15),(2.5,.6)],lo=62,v=70,bars=[i for i in range(32) if i%16>=8 and i%4==3]); return s
@song
def f1(): return funk('Pocket Change',104,'E','E7 E7 A7 A7 E7 E7 B7 A7',66,4,seed=1)
@song
def f2(): return funk('Rooftop Cookout',98,'G','Gm7 C9 Gm7 C9 Ebm7 Ab9 Gm7 D7',11,16,seed=2)
@song
def f3(): return funk('Platform Shoes',112,'D','Dm7 Dm7 G9 G9 Bb9 A7 Dm7 A7',62,7,seed=3)
def bossa(name,bpm,key,sc,P,lead,seed=0):
    s=Song(name,'Bossa Nova',bpm,key,sc,32,seed=seed).prog(P); s.dr=s.inst(0,74,drums=True,rev=40); g=s.inst(24,92,50,45); b=s.inst(32,92,rev=30); l=s.inst(lead,88,70,60); p=s.inst(4,48,88,60,40)
    s.drums({K:'x..xx..xx..xx..x',RIM:'x..x..x...x..x..',H:'oooooooooooooooo',SH:'x.o.x.o.x.o.x.o.'},v=.72,fill=False)
    s.comp(g,[(0,.9),(1.5,.4),(2.5,.9),(3.5,.4,.9)],lo=55,v=66,strum=.012); s.bass(b,[(0,'r',1.4),(1.5,'5',.45),(2,'5',1.4),(3.5,'r',.45)],lo=31,v=80)
    s.melody(l,64,84,[[1.5,.5,1,-1],[-.5,.5,.5,1.5,-1],[.5,.5,1,.5,1.5],[2,-.5,.5,.5,.5]],'AABA',v=82,grace=.1); s.comp(p,[(0,3.5)],lo=64,v=38,bars=range(16,32)); return s
@song
def b1(): return bossa('Window Seat',128,'F','maj','FM9 FM9 Gm9 C9 Am7 D7b9 Gm9 C9',73)
@song
def b2(): return bossa('Paper Umbrella',134,'D','dor','Dm9 G9 CM9 FM9 Bm7b5 E7b9 Am9 A7',66)
@song
def b3(): return bossa('Tile Patio',122,'A','maj','AM9 F#m9 Bm9 E9 C#m7 F#7 Bm9 E9',11)
def garden(name,bpm,key,sc,P,lead,seed=0,tk=True):
    s=Song(name,'Zen Garden',bpm,key,sc,24,seed=seed).prog(P); s.dr=s.inst(0,60,drums=True,rev=90); k=s.inst(107,96,46,75); f=s.inst(lead,84,74,90); pad=s.inst(89,44,64,90); b=s.inst(116 if tk else 47,70,64,90); bell=s.inst(14,40,90,110)
    s.arp(k,[0,2,1,3,None,2,4,None],.5,lo=57,v=70,d=2.2,span=1)
    s.melody(f,65,86,[[2,-.5,.5,1],[1,.5,.5,2],[3,-1],[-1,1,2]],'A-BA-B',v=72,leg=1.0,grace=.35)
    for i in range(24): 
        for p in s.voic(i,50): s.n(pad,i*4,p,4.1,46)
        if i%4==0: s.n(b,i*4,40 if tk else 38,1,62); s.n(bell,i*4+2,s.sc(76,88)[i//4%4],3,48)
        if tk and i%4==3: s.n(b,i*4+2.5,45,.5,44); s.n(b,i*4+3,43,.5,52)
    return s
@song
def g1(): return garden('Stone Lantern',72,'D','insen','Dsus Dsus Gm Dsus Dsus Cm Gm Dsus',77)
@song
def g2(): return garden('Koi Pond',78,'E','pmaj','E E C#m7 A E B C#m7 B',73,tk=False)
@song
def g3(): return garden('Paper Cranes',84,'A','insen','Asus Dm Asus Gm Dm Asus Gm Asus',75)
def desert(name,bpm,key,P,lead,seed=0):
    s=Song(name,'Desert',bpm,key,'hijaz',32,seed=seed).prog(P); s.dr=s.inst(0,92,drums=True,rev=50); o=s.inst(104 if seed%2 else 105,80,48,55); l=s.inst(lead,90,72,70); d=s.inst(48,50,64,90); b=s.inst(32,88,rev=35)
    s.drums({BOL:'X.....x.....x...',BOH:'..o.x..ox.o...oo',CGH:'...o.o.....o..o.',TAM:'..o...o...o...o.'},v=.9,fill=False)
    s.bass(b,[(0,'r',.9),(1.5,'r',.4),(3,'5',.7)],lo=33,v=82); s.arp(o,[0,1,2,1,3,2,1,2],.5,lo=57,v=62,d=.6)
    for i in range(32): s.n(d,i*4,s.key+48,4.1,46); s.n(d,i*4,s.key+55,4.1,40)
    s.melody(l,62,82,[[1,.25,.25,.5,1,1],[.5,.5,.5,.5,2],[1.5,.25,.25,1,-1],[.75,.25,.5,.5,1,-1]],'AABAAB-B',v=84,grace=.45,leg=.97); return s
@song
def d1(): return desert('Caravan Lights',100,'D','D D Cm D D Gm Cm D',68,1)
@song
def d2(): return desert('Spice Market',116,'E','E E Dm E F E Dm E',71,2)
@song
def d3(): return desert('Night Dunes',88,'A','A A Gm A Bb A Gm A',69,3)
def celtic(name,bpm,key,sc,P,lead,jig=True,seed=0):
    m=3; s=Song(name,'Celtic',bpm,key,sc,32,meter=m,seed=seed).prog(P); s.dr=s.inst(0,76,drums=True,rev=45); h=s.inst(46,88,44,70); l=s.inst(lead,92,72,60); g=s.inst(25,70,90,45); b=s.inst(43,72,64,60); dr=s.inst(109,0)
    s.drums({LT:'x..o..o..o..',TAM:'..o..o..o..o'} if jig else {LT:'x.....o.....'},v=.62,fill=False)
    s.arp(h,[0,1,2,3,2,1],.5,lo=57,v=66,d=1.3); s.comp(g,[(0,.9),(1,.4,.6),(2,.5,.75)],lo=55,v=52,strum=.015); s.bass(b,[(0,'r',1.8),(2,'5',.8)],lo=33,v=66)
    s.melody(l,62,84,[[1,.5,.5,.5,.5],[.5,.5,.5,.5,.5,.5],[1.5,.5,1],[1,1,.5,.5],[2,1]],'AABBAACB',v=84,grace=.3,leg=.95); return s
@song
def c1(): return celtic('Green Hills',132,'D','mix','D D C G D D C D',78)
@song
def c2(): return celtic('Harbour Mist',96,'E','dor','Em Em D D Em G D Em',73,False)
@song
def c3(): return celtic('Last Ferry Home',144,'G','maj','G C G D Em C D G',110)
def western(name,bpm,key,P,lead,seed=0):
    s=Song(name,'Western',bpm,key,'harm' if seed!=2 else 'min',32,seed=seed).prog(P); s.dr=s.inst(0,80,drums=True,rev=60); g=s.inst(27,90,50,75,20); ac=s.inst(25,74,86,40); b=s.inst(32,88,rev=35); l=s.inst(lead,88,66,90); ch=s.inst(52,50,64,100); tr=s.inst(56,62,80,90)
    s.drums({K:'x.......x.......',SH:'x.oox.oox.oox.oo',RIM:'....x.......x...',WB:'x...............'},v=.7,fill=False)
    s.comp(ac,[(.5,.2),(1,.3),(1.25,.2,.7),(1.5,.3),(2.5,.2),(3,.3),(3.25,.2,.7),(3.5,.3)],lo=52,v=54,strum=.01); s.bass(b,[(0,'r',.9),(2,'5',.9)],lo=33,v=86)
    s.melody(g,52,71,[[2,1,1],[1.5,.5,2],[3,1],[.5,.5,1,2]],'A-A-B-A-',v=88,leg=1.1); s.melody(l,67,86,[[2,1,1],[3,1],[1,1,2],[4]],'-A-B-A-B',v=74,leg=1.0)
    for i in range(16,32):
        for p in s.voic(i,57): s.n(ch,i*4,p,4,44)
    return s
@song
def w1(): return western('High Noon Snack',108,'A','Am Am Dm Am F E Am E7',78,1)
@song
def w2(): return western('Tumbleweed',92,'E','Em C D Em Em Am B7 Em',22,2)
@song
def w3(): return western('Dusty Cartridge',120,'D','Dm Dm Gm Dm Bb A7 Dm A7',79,3)
def surf(name,bpm,key,sc,P,seed=0,org=True):
    s=Song(name,'Surf Rock',bpm,key,sc,32,seed=seed).prog(P); s.dr=s.inst(0,92,drums=True,rev=45); l=s.inst(27,98,58,100,15); r=s.inst(27,66,92,70); b=s.inst(33,94,rev=25); o=s.inst(18,58,36,45)
    s.drums({K:'X...x.x.X...x.x.',S:'....X.......X.x.' if seed%2 else '....X..x....X...',R:'x.x.x.x.x.x.x.x.'},v=.86)
    s.bass(b,[(i*.5,'r5or5or5'[i] if i%2==0 else 'r',.4) for i in range(8)],lo=33,v=88); s.comp(r,[(.5,.25),(1.5,.25),(2.5,.25),(3.5,.25)],lo=58,v=56,strum=.008)
    s.melody(l,57,79,[[.5,.5,.5,.5,1,1],[1,.5,.5,1.5,.5],[.25,.25,.25,.25,.5,.5,1,1],[2,1,1]],'AABAAB',v=92,leg=.9)
    if org: s.comp(o,[(0,1.8),(2,1.8)],lo=60,v=46,bars=range(16,32))
    return s
@song
def s1(): return surf('Board Wax',156,'E','hijaz','E E F E E Dm E E',1)
@song
def s2(): return surf('Salt and Vinegar',148,'A','maj','A F#m D E A F#m D E',2)
@song
def s3(): return surf('Moonlit Pier',132,'B','min','Bm Bm Em Bm G F# Bm F#',3)
def dnb(name,bpm,key,sc,P,seed=0,lead=4):
    s=Song(name,'Drum and Bass',bpm,key,sc,48,seed=seed).prog(P); s.dr=s.inst(0,92,drums=True,rev=18); b=s.inst(38,92,rev=10); p=s.inst(89,70,64,90,40); k=s.inst(lead,74,76,70,40); bl=s.inst(98,52,40,100)
    A={K:'X.........x.....',S:'....X..g.g..X..g',H:'x.o.x.o.x.o.x.o.',R:'..x...x...x...x.'}; B={K:'X..x......x.....',S:'....X..g.gg.X.g.',H:'x.oox.oox.oox.oo',SH:'oooooooooooooooo'}
    s.drums(A,[i for i in range(48) if i%4<2],v=.84,fill=False); s.drums(B,[i for i in range(48) if i%4>=2],v=.84)
    s.bass(b,lambda i:[(0,'r',1.6),(1.75,'r',.25),(2.5,'5',1.2)] if i%2==0 else [(0,'r',2.2),(2.75,'7',.5),(3.5,'a',.4)],lo=28,v=92,leg=.95)
    for i in range(0,48):
        for q in s.voic(i,55): s.n(p,i*4,q,4.05,54)
    s.melody(k,62,84,[[1.5,.5,-1,1],[-1,.5,.5,2],[.75,.75,.5,2],[3,-1]],'A-ABA-BBA-AB',v=70,leg=1.3); s.arp(bl,[0,None,3,None,5,None,4,2],.5,lo=67,v=44,d=.8,bars=range(16,48),span=1); return s
@song
def n1(): return dnb('Night Bus',170,'F','min','Fm9 Fm9 DbM7 DbM7 AbM7 AbM7 Eb Eb')
@song
def n2(): return dnb('Rain on Neon',168,'A','dor','Am9 Am9 D9 D9 FM7 FM7 Em7 Em7',2,11)
@song
def n3(): return dnb('Escape Velocity',174,'C#','min','C#m9 C#m9 AM7 AM7 EM7 EM7 B B',3,81)
def dub(name,bpm,key,sc,P,lead,seed=0):
    s=Song(name,'Reggae',bpm,key,sc,24,swing=.07,seed=seed).prog(P); s.dr=s.inst(0,90,drums=True,rev=45); b=s.inst(33,108,rev=12); g=s.inst(27,64,92,40); o=s.inst(16,60,38,40); l=s.inst(lead,84,66,105)
    s.drums({K:'........X.......',RIM:'........x.......',H:'x.x.x.xox.x.x.x.',S:'..............g.',CAB:'..o...o...o...o.'},v=.9)
    s.bass(b,lambda i:[(0,'r',.9),(1,'r',.4),(1.5,'3',.4),(2,'5',.9),(3.5,'r',.4)] if i%2==0 else [(.5,'r',.4),(1,'5',.4),(1.5,'5',.4),(2,'r',1.2),(3.5,'a',.4)],lo=28,v=100)
    s.comp(g,[(1,.15),(3,.15)],lo=60,v=66,strum=.01); s.comp(o,[(.5,.2),(1,.15,.6),(1.5,.2),(2.5,.2),(3,.15,.6),(3.5,.2)],lo=57,v=48)
    s.melody(l,62,81,[[1,1,-1,1],[.5,.5,1,-2],[1.5,.5,1,-1],[-1,.5,.5,1,1]],'A-BA-B',v=80,leg=.95); return s
@song
def r1(): return dub('Hammock Time',76,'G','maj','G C G D G C Am D',22)
@song
def r2(): return dub('Slow Ferry',72,'A','min','Am Dm Am Em Am Dm F Em',58)
@song
def r3(): return dub('Mango Season',82,'C','maj','C F C G Am F C G',66)
def baroque(name,bpm,key,sc,P,seed=0,l2=6):
    s=Song(name,'Baroque Arcade',bpm,key,sc,32,seed=seed).prog(P); s.dr=s.inst(0,52,drums=True,rev=20); h=s.inst(6,88,44,50); q=s.inst(80,58,78,35); b=s.inst(80,0); v=s.inst(43,82,64,50); st=s.inst(48,56,64,80); pz=s.inst(45,76,90,50)
    s.arp(h,[0,2,1,2,3,2,1,2],.25,lo=60,v=70,d=.3,span=1); s.bass(v,[(0,'r',.9),(1,'5',.9),(2,'3',.9),(3,'5',.9)],lo=36,v=82)
    s.melody(q,69,93,[[.5,.25,.25,.5,.5,1,1],[1,.5,.5,.5,.5,1],[.25,.25,.25,.25,.5,.5,1,.5,.5],[1,1,2]],'ABACAB',v=70,leg=.85); s.comp(pz,[(0,.3),(2,.3)],lo=64,v=56)
    for i in range(16,32):
        for p in s.voic(i,57): s.n(st,i*4,p,4,52)
    s.drums({K:'x...x...x...x...',H:'..o...o...o...o.'},bars=range(16,32),v=.6,fill=False); return s
@song
def a1(): return baroque('Powdered Wig',120,'D','maj','D A Bm F#m G D G A')
@song
def a2(): return baroque('Clockwork Court',132,'G','harm','Gm D7 Gm Cm Eb Cm D7 D7',2)
@song
def a3(): return baroque('Minuet for Two Players',112,'C','maj','C G7 C F Dm G7 C G7',3)
def spooky(name,bpm,key,P,lead,seed=0):
    s=Song(name,'Spooky Waltz',bpm,key,'harm',32,meter=3,seed=seed).prog(P); s.dr=s.inst(0,56,drums=True,rev=70); o=s.inst(19 if seed==1 else 10 if seed==2 else 21,70,52,80); pz=s.inst(45,84,86,60); b=s.inst(43,86,64,60); l=s.inst(lead,84,70,100); ch=s.inst(91,46,64,110)
    s.bass(b,[(0,'r',.8)],lo=33,v=86); s.comp(pz,[(1,.3),(2,.3)],lo=57,v=66); s.drums({TRI:'x...........',SH:'....o...o...'},v=.7,fill=False); s.arp(o,[0,1,2,3,2,1],.5,lo=64,v=46,d=.5,bars=range(8,32))
    s.melody(l,65,86,[[2,1],[1,1,1],[1.5,.5,1],[3],[.5,.5,1,1]],'AABAAB-B',v=76,leg=1.0,grace=.15)
    for i in range(0,32,2): 
        for p in s.voic(i,50): s.n(ch,i*3,p,6,40)
    return s
@song
def p1(): return spooky('Haunted Carousel',126,'D','Dm Dm Gm A7 Dm Bb Gm A7',82,1)
@song
def p2(): return spooky('Ghost in the Attic',108,'C','Cm Cm Fm G7 Ab Fm G7 Cm',78,2)
@song
def p3(): return spooky('Candlewick',138,'A','Am E7 Am Dm F Dm E7 E7',71,3)
def vapor(name,bpm,key,P,lead,seed=0):
    s=Song(name,'Vaporwave',bpm,key,'maj' if seed!=2 else 'dor',24,swing=.03,seed=seed).prog(P); s.dr=s.inst(0,84,drums=True,rev=70); e=s.inst(5,82,56,80,70); p=s.inst(90,58,64,110,60); b=s.inst(39,88,rev=25); l=s.inst(lead,80,70,110,40); m=s.inst(12,46,92,110)
    s.drums({K:'X.....x.X.......',S:'....X.......X...',CL:'....o.......o...',H:'x.x.x.x.x.x.x.x.'},v=.74); s.bass(b,[(0,'r',1.4),(1.5,'r',.4),(2,'o',.4),(2.5,'5',1.3)],lo=31,v=84)
    s.comp(e,[(0,1.4),(1.5,.4,.8),(2.5,1.4,.9)],lo=57,v=60)
    for i in range(24):
        for q in s.voic(i,60): s.n(p,i*4,q,4.1,46)
    s.melody(l,64,84,[[1.5,.5,1,1],[-1,1,.5,1.5],[3,1],[.5,.5,.5,2.5]],'AAB-AB',v=76,leg=1.0); s.arp(m,[4,None,3,None,5,None,2,None],.5,lo=69,v=40,d=1.2,bars=range(8,24),span=1); return s
@song
def v1(): return vapor('Food Court 1994',84,'Eb','EbM9 Cm9 AbM9 Bb9 EbM9 Cm9 Fm9 Bb9',66)
@song
def v2(): return vapor('Mall Fountain',78,'F','Fm9 Bb9 EbM9 AbM9 DbM9 C7b9 Fm9 C7',80,2)
@song
def v3(): return vapor('Palm Screensaver',90,'D','DM9 Bm9 GM9 A9 F#m7 Bm9 Em9 A9',64,3)
if __name__=='__main__':
    w=sys.argv[1:]
    for f in L:
        s=f()
        if not w or s.name in w: s.render()
