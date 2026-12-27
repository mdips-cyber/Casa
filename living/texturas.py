"""Genera las texturas propias: parquet, alfombra y cuadro."""
import numpy as np, os
from PIL import Image, ImageDraw, ImageFilter
T=os.path.join(os.path.dirname(os.path.abspath(__file__)),'tex')
rng=np.random.default_rng(7)
L=lambda n: np.asarray(Image.open(f'{T}/{n}').convert('L')).astype('f4')/255
# --- parquet damero: tacos de 10.5 cm, 5 tablillas ---
R=1200; W,H=int(3.14*R),int(7.04*R); S=126; n=5
src=[L('sapele_veneer_d.jpg').T, L('teak_veneer_d.jpg'), L('cherry_veneer_d.jpg')]   # veta horizontal
src=[(s-s.mean())/s.std() for s in src]
pal=np.array([(150,90,54),(136,78,46),(166,104,64),(120,68,42),(145,85,50),(100,57,37),(176,116,74)],'f4')
prob=[.24,.22,.14,.14,.16,.05,.05]
col=np.zeros((H+S,W+S,3),'f4'); hei=np.zeros((H+S,W+S),'f4')
e=[round(i*S/n) for i in range(n+1)]
for j in range(H//S+1):
    for i in range(W//S+1):
        t=np.zeros((S,S,3),'f4'); h=np.zeros((S,S),'f4')
        base=rng.normal(1,.05)
        for k in range(n):
            a,b=e[k],e[k+1]; s=src[rng.choice(3,p=[.5,.25,.25])]
            y,x=rng.integers(0,s.shape[0]-b+a),rng.integers(0,s.shape[1]-S)
            g=s[y:y+b-a,x:x+S]
            c=pal[rng.choice(7,p=prob)]*base*rng.normal(1,.07)
            t[a:b]=c*(1+.10*g[...,None]); lv=.8+rng.normal(0,.05); h[a:b]=lv
            t[a]*=.5; h[a]=.35
        t[:,0]*=.5; h[:,0]=.35
        if (i+j)%2: t=t.transpose(1,0,2); h=h.T
        col[j*S:j*S+S,i*S:i*S+S]=t; hei[j*S:j*S+S,i*S:i*S+S]=h
Image.fromarray((col[:H,:W]*np.array([.80,.80,.86],'f4')).clip(0,255).astype('u1')).save(f'{T}/parquet.jpg',quality=93)
Image.fromarray((hei[:H,:W].clip(0,1)*255).astype('u1')).filter(ImageFilter.GaussianBlur(.7)).save(f'{T}/parquet_h.png')
# --- alfombra 1.75 x 2.5, trenzas de yute y algodon ---
R=900; W,H=int(1.75*R),int(2.5*R)
y,x=np.mgrid[0:H,0:W].astype('f4')/R        # y=0 arriba = lado ventana
r=np.hypot(x-.30,y-.95)
arc=(r<.98)&(y<.95+.0)
s=np.where(arc,r,y); u=np.where(arc,np.arctan2(y-.95,x-.30)*r,x)
p=.034; q=np.floor(s/p); f=s/p-q
braid=np.abs(np.sin(np.pi*(u/.022+q*.5+.35*np.cos(2*np.pi*f))))
height=np.sqrt(np.clip(1-(2*f-1)**2,0,1))*(.6+.4*braid)
noise=np.asarray(Image.fromarray((rng.random((H//2+1,W//2+1))*255).astype('u1')).resize((W,H)),'f4')/255-.5
cream=np.array([222,212,192],'f4'); jute=np.array([190,168,134],'f4'); dark=np.array([122,102,80],'f4')
band=np.where(arc,(q%4)<2,(q%2)<1)[...,None]
c=np.where(band,cream,jute)
c=np.where((~arc&(q%2>0)&(braid<.42))[...,None],dark,c)
edge=(y>H/R-.1)|(y<.1); c=np.where(edge[...,None],jute,c)
c=c*(.62+.42*height[...,None])*(1+.28*noise[...,None])
Image.fromarray(c.clip(0,255).astype('u1')).save(f'{T}/alfombra.jpg',quality=92)
Image.fromarray(((height*.85+.15*(noise+.5)).clip(0,1)*255).astype('u1')).save(f'{T}/alfombra_h.png')
# --- cuadro abstracto 1.0 x 0.7 (con paspartu) ---
W,H=2000,1400; A=Image.new('RGB',(W,H),(243,239,231)); B=Image.new('RGB',(W,H),(214,203,188)); d=ImageDraw.Draw(B)
C=dict(a=(186,170,150),b=(232,225,214),c=(168,150,130),g=(150,146,140),k=(46,43,42),t=(199,176,150))
def blob(cx,cy,rx,ry,c,rot=0,k=2.6):
    a=np.linspace(0,2*np.pi,160); X=rx*np.sign(np.cos(a))*abs(np.cos(a))**(2/k); Y=ry*np.sign(np.sin(a))*abs(np.sin(a))**(2/k)
    X=X*(1+.12*np.sin(2*a+1)); co,si=np.cos(rot),np.sin(rot)
    d.polygon(list(zip(cx+X*co-Y*si,cy+X*si+Y*co)),fill=c)
blob(420,420,330,250,C['b'],.3);blob(620,960,380,240,C['a'],-.2);blob(1050,430,300,260,C['g'],.5);blob(980,520,220,180,C['b'],.1)
blob(1500,420,330,230,C['t'],-.4);blob(1560,900,300,300,C['b'],.2);blob(1180,980,260,190,C['c'],.6);blob(1420,980,150,240,C['g'],.2)
blob(300,1040,190,170,C['c'],.3);blob(760,480,110,220,C['t'],.7);blob(1700,650,120,190,C['a'],-.3)
d.rectangle((560,300,640,410),fill=C['k'])
d.arc((380,330,1200,1000),190,285,fill=C['k'],width=9); d.arc((900,560,1700,1300),150,300,fill=C['b'],width=14)
d.arc((1200,200,1800,900),20,160,fill=C['k'],width=7); d.polygon([(860,700),(885,700),(900,1130),(872,1130)],fill=C['k'])
B=B.filter(ImageFilter.GaussianBlur(1.2)); b=np.asarray(B,'f4')
g=np.asarray(Image.fromarray((rng.random((H//6,W//6))*255).astype('u1')).resize((W,H),3),'f4')/255-.5
B=Image.fromarray((b*(1+.10*g[...,None])).clip(0,255).astype('u1'))
A.paste(B.crop((170,170,W-170,H-170)),(170,170)); A.save(f'{T}/cuadro.jpg',quality=92)
