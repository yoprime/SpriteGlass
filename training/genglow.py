# Made-up game effects (flames, fireballs, plasma, lightning, beams, explosions, sparks) over game-like scenes, with lookalikes that must not glow
import numpy as np,cv2,sys
S=96
def nz(r,h,w,f,seed=None):
    o=np.zeros((h,w),np.float32);a=1;t=0
    for _ in range(3): o+=a*cv2.resize(r.random((max(2,int(h/f)+2),max(2,int(w/f)+2))).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC);t+=a;a*=.55;f=max(1.5,f/2)
    return o/t
FIRE=[[(60,0,0),(150,20,0),(220,70,0),(250,140,10),(255,215,60),(255,255,200)],[(120,16,0),(216,56,0),(248,120,0),(248,184,0),(248,248,120)],[(90,0,0),(200,0,0),(255,90,0),(255,200,0),(255,255,255)],[(160,40,8),(240,96,16),(255,176,64),(255,240,176)],[(180,60,0),(255,150,0),(255,255,90)]]
BLUE=[[(0,10,90),(0,60,200),(40,140,250),(130,210,255),(240,255,255)],[(30,20,140),(70,90,240),(130,180,255),(255,255,255)],[(0,80,140),(0,170,220),(120,240,255),(255,255,255)]]
ODD=[[(0,60,0),(20,160,30),(90,240,90),(220,255,200)],[(60,0,100),(150,30,210),(220,120,255),(255,235,255)],[(110,0,60),(230,30,140),(255,140,210),(255,240,250)]]
def pal(r,k):
    P=k[r.integers(len(k))]; P=np.array(P,np.float32)+r.normal(0,10,3); return P.clip(0,255)
def paint(r,v,P,n=None):   # v: heat 0..1 -> stepped palette like a sprite
    n=n or r.integers(3,8); q=np.linspace(0,1,len(P)); t=np.floor(v.clip(0,.999)*n)/(n-1) if r.random()<.75 else v
    return np.stack([np.interp(t.clip(0,1),q,P[:,c]) for c in range(3)],2)
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
def flame(r):
    w=r.uniform(4,22);h=w*r.uniform(1.2,3);cx,cy=r.uniform(8,S-8),r.uniform(20,S+4); n=nz(r,S,S,r.uniform(4,12))-.5; u=(cy-yy)/h; d=np.abs(xx-cx+n*w*1.6*u.clip(0,1))/w
    v=1-d/np.maximum(np.sqrt((1-u).clip(0,1))*.9,.05)-.35*u+n*.9; m=(u>-.08)&(u<1)&(v>.08); return v*1.15,m
def ball(r):
    R=r.uniform(4,17);cx,cy=r.uniform(8,S-8,2);a=r.uniform(0,6.28);T=r.uniform(0,3.5); dx,dy=xx-cx,yy-cy; al=dx*np.cos(a)+dy*np.sin(a);ac=-dx*np.sin(a)+dy*np.cos(a); n=nz(r,S,S,r.uniform(3,8))-.5
    d=np.where(al>0,np.hypot(al/(1+T),ac*(1+al/R/(1+T)*.6)),np.hypot(al,ac))/R; v=1-d+n*r.uniform(.2,.9); return v*1.5,v>.06
def boom(r):
    v=np.zeros((S,S),np.float32)-9;cx,cy=r.uniform(15,S-15,2);R=r.uniform(8,24)
    for _ in range(r.integers(4,12)): a,q=r.uniform(0,6.28),r.uniform(0,R*.8);s=R*r.uniform(.25,.6); v=np.maximum(v,1-np.hypot(xx-cx-q*np.cos(a),yy-cy-q*np.sin(a))/s)
    v+=(nz(r,S,S,6)-.5)*.6; return v*1.4,v>.05
def bolt(r):
    im=np.zeros((S*4,S*4),np.uint8); 
    def go(p,a,L,w,dep):
        n=int(max(3,L/r.uniform(4,9)));q=p.copy()
        for i in range(n):
            e=q+np.array([np.cos(a),np.sin(a)])*L/n+r.normal(0,L/n*.45,2); cv2.line(im,tuple((q*4).astype(int).tolist()),tuple((e*4).astype(int).tolist()),255,max(3,int(w*4)),cv2.LINE_AA); q=e
            if dep and r.random()<.25: go(q,a+r.uniform(-1,1),L*.4,w*.6,dep-1)
    for _ in range(r.integers(1,4)): go(r.uniform(0,S,2),r.uniform(0,6.28),r.uniform(20,90),r.uniform(.8,2.2),2)
    c=cv2.resize(im,(S,S),interpolation=cv2.INTER_AREA).astype(np.float32)/255; g=cv2.dilate(c,np.ones((3,3)))*(.45 if r.random()<.7 else 0); return np.maximum(c*1.2,g),np.maximum(c>.35,g>.3)
def beam(r):
    a=r.uniform(0,6.28) if r.random()<.4 else r.integers(4)*np.pi/2; cx,cy=r.uniform(0,S,2);w=r.uniform(1.2,6); ac=-(xx-cx)*np.sin(a)+(yy-cy)*np.cos(a);al=(xx-cx)*np.cos(a)+(yy-cy)*np.sin(a); L=r.uniform(6,70); v=1-np.abs(ac)/w+(nz(r,S,S,4)-.5)*.3; m=(v>.05)&(al>0)&(al<L); return v*1.4,m
def spark(r):
    v=np.zeros((S,S),np.float32);cx,cy=r.uniform(10,S-10,2)
    for _ in range(r.integers(1,4)):
        x,y=cx+r.normal(0,12),cy+r.normal(0,12);R=r.uniform(3,11);k=r.integers(4,9);p=r.uniform(0,6.28);t=np.arctan2(yy-y,xx-x);d=np.hypot(xx-x,yy-y)/R; v=np.maximum(v,1-d/(.35+.65*np.abs(np.cos(t*k/2+p))**3))
    return v*1.6,v>.08
def decoy(r,im):  # same colours, but solid things: cloth, hair, coins, suns, clouds, metal, bars, blood
    P=pal(r,FIRE+BLUE+ODD+[[(90,60,50),(200,140,110),(250,215,180)],[(120,120,140),(200,205,220),(255,255,255)],[(90,0,0),(170,0,0),(220,20,20)]]); k=r.integers(6)
    cx,cy=r.uniform(5,S-5,2);A,B=r.uniform(4,28,2);n=nz(r,S,S,r.uniform(8,20))-.5
    if k==0: d=np.hypot((xx-cx)/A,(yy-cy)/B)+n*.8;m=d<1;v=.55-.5*((xx-cx)/A*.6+(yy-cy)/B*.8)+n*.3
    elif k==1: d=np.hypot(xx-cx,yy-cy)/A;m=d<1;v=np.full((S,S),r.uniform(.4,1),np.float32) if r.random()<.5 else (d<.75)*.35+.5
    elif k==2: m=(np.abs(xx-cx)<A)&(np.abs(yy-cy)<max(2,B*.3));v=.5+.4*((yy-cy)/B)
    elif k==3: d=np.hypot((xx-cx)/A,(yy-cy)/B)+n*.7;m=d<1;v=.5+.35*np.sin((xx*np.cos(A)+yy*np.sin(A))*r.uniform(.4,1.4)+n*8)
    elif k==4: m=(yy>cy+n*30)&(yy<cy+B+n*30);v=1-(yy-cy)/B*.8
    else: d=np.hypot((xx-cx)/A,(yy-cy)/B)+n*1.4;m=d<.8;v=np.full((S,S),r.uniform(.3,.9),np.float32)
    c=paint(r,v,P,r.integers(2,6)); 
    if r.random()<.5: e=cv2.dilate(m.astype(np.uint8),np.ones((3,3)))>m; im[e]=im[e]*0+r.uniform(0,40)
    im[m]=c[m]
def make(r,D):
    if r.random()<.72:
        d=D[r.integers(len(D))]; a=d[r.integers(len(d))]; b=d[r.integers(len(d))]; h=a.shape[0]; im=np.zeros((S,S,3),np.float32)
        q=np.concatenate([np.concatenate([a,b],1),np.concatenate([b[:, ::-1],a[::-1]],1)],0); oy,ox=r.integers(0,2*h-S+1,2); im[:]=q[oy:oy+S,ox:ox+S][...,r.permutation(3) if r.random()<.3 else [0,1,2]]
    else:
        c0,c1=r.uniform(0,255,(2,3)); t=(yy/S)[...,None]; im=(c0*(1-t)+c1*t)*r.uniform(.2,1); im=np.round(im/16)*16
    im=im.astype(np.float32); M=np.zeros((S,S),np.float32)
    if r.random()<.35: im*=r.uniform(.25,.7)
    for _ in range(r.integers(0,5)): decoy(r,im)
    for _ in range(r.choice([0,1,2,3],p=[.3,.35,.2,.15])):
        f=[flame,flame,ball,ball,boom,bolt,bolt,beam,spark][r.integers(9)]; k=r.random(); P=pal(r,FIRE if (f in(flame,boom) and k<.88) or k<.5 else BLUE if k<.85 else ODD)
        v,m=f(r); m=m.astype(bool)
        if m.sum()<6: continue
        if r.random()<.15: e=(cv2.dilate(m.astype(np.uint8),np.ones((3,3)))>0)&~m; im[e]=r.uniform(0,50); M[e]=0
        im[m]=paint(r,v,P)[m]; M[m]=1
    if r.random()<.35: decoy(r,im); 
    im=im.clip(0,255).astype(np.uint8); return im,M
if __name__=='__main__':
    r=np.random.default_rng(int(sys.argv[1])); n=int(sys.argv[2]); D=[np.load(f'v2/{f}/L.npy',mmap_mode='r') for f in('a','c','d','ta')]+[np.load(f'v6/{f}/I.npy',mmap_mode='r') for f in 'aabb']; X=np.zeros((n,S,S,3),np.uint8);Y=np.zeros((n,S,S),np.uint8)
    for i in range(n):
        s=r.bit_generator.state; X[i],m=make(r,D); Y[i]=m*255
    np.save(f'v8/X{sys.argv[1]}.npy',X); np.save(f'v8/Y{sys.argv[1]}.npy',Y)
    if sys.argv[1]=='1': cv2.imwrite('/tmp/s/gg.png',np.vstack([np.hstack([np.hstack([X[i*6+j][...,::-1],np.repeat(Y[i*6+j][...,None],3,2)]) for j in range(6)]) for i in range(6)]))
