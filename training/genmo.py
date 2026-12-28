# Pose pairs with a true in-between: jointed characters and real sprites, bent and moved. A = old pose, B = new pose, T = truth at time t
import cairocffi as c,cv2,numpy as np,glob,math,sys
S,K=256,4; n=S//K; rng=np.random.default_rng(int(sys.argv[2])); N=int(sys.argv[1])
BG=np.load('v2/c/H.npy',mmap_mode='r'); PH=[cv2.imread(f)[...,::-1] for f in sorted(glob.glob('../dl/kodak/*/*.png'))]
TX=[]
for f in glob.glob('../dl/tux/mods/tuxemon/gfx/sprites/**/*.png',recursive=True):
    im=cv2.imread(f,cv2.IMREAD_UNCHANGED)
    if im is not None and im.ndim==3 and im.shape[2]==4 and im.shape[0]>=24 and im.shape[1]>=16: TX.append(im[...,[2,1,0,3]])
def bg():
    r=rng.random(); M=48
    if r<.35: a=PH[rng.integers(len(PH))]; y=rng.integers(a.shape[0]-S-2*M+1);x=rng.integers(a.shape[1]-S-2*M+1); return a[y:y+S+2*M,x:x+S+2*M].astype(np.float32)*rng.uniform(.4,1)
    if r<.75: return cv2.copyMakeBorder(np.array(BG[rng.integers(len(BG))]),M,M,M,M,cv2.BORDER_REFLECT).astype(np.float32)
    return np.full((S+2*M,S+2*M,3),rng.integers(0,256,3),np.float32)
def person():
    s=rng.uniform(.55,1.35); P=rng.uniform(70,S-70,2); mv=rng.normal(0,9,2)*(rng.random()<.6)
    cols=[rng.random(3)*.9+.05 for _ in range(4)]; skin=np.array([rng.uniform(.6,1),rng.uniform(.4,.75),rng.uniform(.25,.55)]); ol=rng.choice([0,0,4,6]); amp=rng.choice([.25,.5,.8,1.1])
    a0=rng.normal(0,.7,9); a1=a0+rng.normal(0,amp,9); W=rng.uniform(.8,1.3,9)
    def d(x,t):
        a=a0*(1-t)+a1*t; ox,oy=P+mv*t
        def limb(px,py,an,L,w,col):
            qx,qy=px+math.sin(an)*L*s,py+math.cos(an)*L*s; x.set_line_cap(1)
            if ol: x.set_source_rgb(.04,.03,.06); x.set_line_width(w*s+ol*1.6); x.move_to(px,py); x.line_to(qx,qy); x.stroke()
            x.set_source_rgb(*col); x.set_line_width(w*s); x.move_to(px,py); x.line_to(qx,qy); x.stroke()
            x.set_source_rgb(*np.clip(np.array(col)*1.3,0,1)); x.set_line_width(w*s*.28); x.move_to(px-w*s*.18,py-1); x.line_to(qx-w*s*.18,qy-1); x.stroke(); return qx,qy
        lean=a[8]*.3; hx,hy=ox,oy; sx,sy=hx-math.sin(lean)*44*s,hy-math.cos(lean)*44*s
        for side in (0,1):
            if side==1:
                limb(hx,hy,lean+math.pi,40,26*W[0],cols[0]); u=limb(sx,sy,lean*1.4+math.pi+a[7]*.3,17,20,skin)
                x.set_source_rgb(*cols[3]); x.arc(u[0],u[1]-4*s,10*s,3.1,6.3); x.fill(); x.set_source_rgb(.05,.05,.05); x.arc(u[0]+5*s,u[1]+2*s,2.4*s,0,7); x.fill()
            k=limb(hx,hy,a[0+side]*.8+(.3 if side else -.3),32,15*W[1],cols[1]); limb(*k,a[0+side]*.8+a[2+side]*.6,30,12*W[2],cols[1] if W[3]>1 else skin)
            e=limb(sx,sy+4*s,a[4+side]*1.6+(.5 if side else -.5),25,11*W[4],cols[0] if W[5]>1 else skin); limb(*e,a[4+side]*1.6+a[6]*1.2+.6,24,9*W[6],skin)
    return d
def draw(d,t,aa):
    s=c.ImageSurface(c.FORMAT_ARGB32,S,S); x=c.Context(s); x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE); d(x,t)
    v=np.frombuffer(s.get_data(),np.uint8).reshape(S,-1,4)[:,:S].astype(np.float32); return v[...,2::-1],v[...,3:]/255
def sheet():
    im=TX[rng.integers(len(TX))]; w=min(im.shape[1],64);h=min(im.shape[0],64); u=rng.integers(im.shape[0]-h+1);v=rng.integers(im.shape[1]-w+1); t=im[u:u+h,v:v+w].astype(np.float32); al=(t[...,3:]>127)*1.; t=np.dstack([t[...,:3]*al,al])
    f=cv2.resize(cv2.resize(t,None,fx=4,fy=4,interpolation=0),None,fx=1,fy=1); f=cv2.GaussianBlur(f,(0,0),1.2); H,W=f.shape[:2]
    P=rng.uniform(20,S-40,2); mv=rng.normal(0,10,2); r=rng.normal(0,.22); sc=rng.normal(0,.08); b=rng.normal(0,.35,2); fr=rng.uniform(.3,.8)
    def g(t):
        yy,xx=np.mgrid[0:S,0:S].astype(np.float32); x=xx-P[0]-mv[0]*t; y=yy-P[1]-mv[1]*t; q=r*t; k=1+sc*t; X=(x*math.cos(q)+y*math.sin(q))*k; Y=(-x*math.sin(q)+y*math.cos(q))*k
        z=np.clip(Y/H+.5-fr,-1,1); X=X-b[0]*t*z*np.abs(z)*H*.8*(z<0); X=X-b[1]*t*z*z*H*.8*(z>0)*np.sign(X)*.7
        o=cv2.remap(f.astype(np.float32),(X+W/2).astype(np.float32),(Y+H/2).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT); return o[...,:3],o[...,3:]
    return g
R=[np.empty((N,S,S,3),np.uint8) for _ in range(3)]; LL=[np.empty((N,n,n,3),np.uint8) for _ in range(2)]; TT=np.empty(N,np.float32)
for i in range(N):
    b=bg(); sv=rng.integers(-4,5,2)*4*(rng.random()<.45); t=rng.choice([.25,.33,.5,.5,.67,.75]); TT[i]=t; ob=[person() if rng.random()<.62 else sheet() for _ in range(rng.integers(1,4))]; q=rng.permutation(3); lv=rng.choice([16,32,64])
    for k,tt in enumerate((0.,1.,t)):
        o=48-sv*tt; M=np.float32([[1,0,o[0]],[0,1,o[1]]]); im=cv2.warpAffine(b,M,(S,S),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        for d in ob:
            v,a=draw(d,tt,1) if d.__name__=='d' else d(tt); im=im*(1-a)+v
        im=np.clip(im,0,255)[...,q]; R[k][i]=im
        if k<2: l=im[2::K,2::K] if rng.random()<.5 else cv2.resize(im,(n,n),interpolation=cv2.INTER_AREA); st=255/(lv-1); LL[k][i]=np.clip(np.round(l/st)*st,0,255)
import os; os.makedirs(sys.argv[3],exist_ok=True)
for k,v in zip(('A','B','T','LA','LB','t'),R+LL+[TT]): np.save(f'{sys.argv[3]}/{k}.npy',v)
