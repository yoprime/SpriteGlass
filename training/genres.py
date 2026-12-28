# Old-game degradation: every object and background crushed to its own small palette. Target: the same picture with its full colours back, plus which pixels are foreground.
import cv2,numpy as np,glob,math,sys,os
n=72; rng=np.random.default_rng(int(sys.argv[2])); N=int(sys.argv[1]); cv2.setNumThreads(1); cv2.setRNGSeed(int(sys.argv[2]))
P=[]
for f in sorted(glob.glob('ph/*.jpg'))+sorted(glob.glob('../dl/kodak/*/*.png')):
    a=cv2.imread(f)[...,::-1]; h=min(a.shape[:2])
    for t in (90,150,260,420):
        s=t/h; P.append(cv2.resize(a,None,fx=s,fy=s,interpolation=cv2.INTER_AREA))
TX=[]
for f in glob.glob('../dl/tux/mods/tuxemon/gfx/sprites/**/*.png',recursive=True):
    im=cv2.imread(f,-1)
    if im is not None and im.ndim==3 and im.shape[2]==4 and min(im.shape[:2])>=24: TX.append(im[...,[2,1,0,3]])
B=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16-.5; BT=np.tile(B,(n//4,n//4))[...,None]
def crop():
    a=P[rng.integers(len(P))]; y=rng.integers(a.shape[0]-n+1);x=rng.integers(a.shape[1]-n+1); a=a[y:y+n,x:x+n].astype(np.float32); return a[:,::-1] if rng.random()<.5 else a
def crush(im,m,K):   # im clean, m boolean region
    px=im[m]
    if len(px)<K*2: return im
    s=px[rng.integers(0,len(px),min(len(px),900))].astype(np.float32); _,_,c=cv2.kmeans(s,K,None,(3,int(rng.integers(3,10)),1.),1,cv2.KMEANS_RANDOM_CENTERS)
    st=255/31; c=np.round(c/st)*st if rng.random()<.8 else c; v=im
    if rng.random()<.18: v=im+BT*rng.uniform(10,40)
    d=((v.reshape(-1,1,3)-c[None])**2).sum(2).argmin(1); o=im.copy(); o[m]=c[d].reshape(n,n,3)[m]; return o
yy,xx=np.mgrid[0:n,0:n].astype(np.float32)+.5
def figure():   # jointed figure with round shading on every limb
    im=np.zeros((n,n,3),np.float32); M=np.zeros((n,n),bool); s=rng.uniform(.6,1.8); o=rng.uniform(12,n-12,2); L=rng.normal(0,1,2); L/=np.linalg.norm(L)+1e-6
    skin=np.array([rng.uniform(120,255),rng.uniform(70,190),rng.uniform(45,150)]); C=[skin,skin,rng.integers(10,250,3),rng.integers(5,240,3)]; tex=crop(); tex=tex-cv2.GaussianBlur(tex,(0,0),5); amb=rng.uniform(.15,.5); mus=rng.uniform(0,.35); sp=rng.uniform(0,.5)
    an=rng.normal(0,.8,10); hip=o; sh=o-np.array([math.sin(an[8]*.3),math.cos(an[8]*.3)])*13*s
    def limb(p,a,l,w,c):
        nonlocal im,M
        d=np.array([math.sin(a),math.cos(a)]); q=p+d*l*s; X=xx-p[0];Y=yy-p[1]; t=np.clip((X*d[0]+Y*d[1])/(l*s),0,1); ex,ey=X-t*d[0]*l*s,Y-t*d[1]*l*s; w=w*s*(1+.18*np.sin(t*3.14)); r=np.sqrt(ex*ex+ey*ey)/w; k=r<1
        z=np.sqrt(np.clip(1-r*r,0,1)); li=np.clip((ex*L[0]+ey*L[1])/w*.8+z*.65,0,1.4); li=li*(1+mus*np.sin(t*9+ex/w*3)); v=c*(amb+(1-amb)*li)[...,None]+255*sp*(np.clip(li-.85,0,1)**1.5)[...,None]+tex*.35; im[k]=np.clip(v,0,255)[k]; M|=k; return q
    for i in (0,1):
        if i: limb(hip,3.14+an[8]*.3,13,6,C[1+(rng.random()<.6)]); limb(sh,3.14+an[9]*.3,6,4.2,skin)
        kn=limb(hip,an[i]*.7+(.25 if i else -.25),11,3.6,C[3]); limb(kn,an[i]*.7+an[2+i]*.6,11,2.8,C[3]); e=limb(sh,an[4+i]*1.5+(.4 if i else -.4),8,2.7,C[1]); limb(e,an[4+i]*1.5+an[6+i],8,2.2,skin)
    return im,M
def cut():
    im=crop()*rng.uniform(.6,1.3); m=cv2.GaussianBlur(rng.standard_normal((n,n)).astype(np.float32),(0,0),rng.uniform(5,11)); c=rng.uniform(15,n-15,2); r=rng.uniform(8,28); g=np.exp(-((xx-c[0])**2+(yy-c[1])**2)/(2*r*r)); m=m/m.std()*.18+g; return np.clip(im,0,255),m>.55
def spr():
    im=TX[rng.integers(len(TX))]; h,w=min(im.shape[0],64),min(im.shape[1],64); u=rng.integers(im.shape[0]-h+1);v=rng.integers(im.shape[1]-w+1); t=im[u:u+h,v:v+w]; o=np.zeros((n,n,3),np.float32);M=np.zeros((n,n),bool); y=rng.integers(0,n-h+1);x=rng.integers(0,n-w+1); o[y:y+h,x:x+w]=t[...,:3]; M[y:y+h,x:x+w]=t[...,3]>127; return o,M
I=np.empty((N,n,n,3),np.uint8);T=np.empty((N,n,n,3),np.uint8);F=np.empty((N,n,n),np.uint8)
for i in range(N):
    b=np.clip(crop()*rng.uniform(.45,1.1),0,255)
    if rng.random()<.15: b=np.broadcast_to(np.linspace(rng.integers(0,256,3),rng.integers(0,256,3),n,axis=int(rng.integers(2)))[(slice(None),None) if False else slice(None)].reshape((n,1,3)),(n,n,3)).astype(np.float32).copy()
    q=crush(b,np.ones((n,n),bool),int(rng.choice([12,16,24,32,48,64,128]))) ; t=b.copy(); fg=np.zeros((n,n),bool)
    for _ in range(rng.choice([0,1,1,2,2,3])):
        r=rng.random(); im,m=figure() if r<.55 else cut() if r<.82 else spr()
        if m.sum()<60: continue
        c=im if r>=.82 else crush(im,m,int(rng.choice([6,8,12,16,16,24,32,64])))
        if r<.82 and rng.random()<.25: e=m&~cv2.erode(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool); c=c.copy();im=im.copy();c[e]=im[e]=rng.integers(0,30)
        t[m]=im[m]; q[m]=c[m]; fg|=m
    p=rng.permutation(3) if rng.random()<.4 else [0,1,2]; I[i]=np.clip(q,0,255)[...,p]; T[i]=np.clip(t,0,255)[...,p]; F[i]=fg*255
os.makedirs(sys.argv[3],exist_ok=True)
for k,v in zip('ITF',(I,T,F)): np.save(f'{sys.argv[3]}/{k}.npy',v)
