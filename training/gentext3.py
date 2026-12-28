# Arcade-style lettering over game-like pictures. Target: clean letters + a mask saying where they are.
import cairocffi as c,cv2,numpy as np,glob,math,subprocess,sys
S,K=256,4; n=S//K; rng=np.random.default_rng(int(sys.argv[2])); N=int(sys.argv[1])
F=sorted({l.split(',')[0].strip() for l in subprocess.run(['fc-list',':lang=en','family'],capture_output=True,text=True).stdout.splitlines()}); F=[f for f in F if not any(k in f.lower() for k in('emoji','symbol','icon','math','music','barcode','awesome','dingbat','wingding','braille','cjk'))]
I=[cv2.imread(f)[...,::-1] for f in sorted(glob.glob('../dl/kodak/*/*.png'))]
TX=[]
for f in glob.glob('../dl/tux/mods/tuxemon/gfx/**/*.png',recursive=True):
    im=cv2.imread(f,cv2.IMREAD_UNCHANGED)
    if im is not None and im.ndim==3 and im.shape[2]==4 and im.shape[0]>=16 and im.shape[1]>=16: TX.append(im)
print(len(TX),'sprite sheets')
def sprites(lr):   # real sprite art, pasted pixel for pixel
    for _ in range(rng.integers(2,9)):
        im=TX[rng.integers(len(TX))]; w=int(min(im.shape[1],rng.integers(16,64)));h=int(min(im.shape[0],rng.integers(16,64)));u=rng.integers(im.shape[0]-h+1);v=rng.integers(im.shape[1]-w+1); t=im[u:u+h,v:v+w]
        if rng.random()<.5: t=t[:,::-1]
        y=int(rng.integers(-h//2,n-4));x=int(rng.integers(-w//2,n-4)); y0,x0=max(y,0),max(x,0);y1,x1=min(y+h,n),min(x+w,n); t=t[y0-y:y1-y,x0-x:x1-x]; a=(t[...,3:]>127); q=rng.permutation(3) if rng.random()<.5 else [2,1,0]
        lr[y0:y1,x0:x1]=np.where(a,t[...,:3][...,q],lr[y0:y1,x0:x1])
    return lr
SC=np.load('v2/val.npz')['H']
CH=list('AAABCDEEEFGHIIIJKLLMNNNOOOPQRRSSSTTUUVWXYZ0123456789000123!?.:-')
def mask(draw,aa):
    s=c.ImageSurface(c.FORMAT_A8,S,S); x=c.Context(s); x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE)
    draw(x); return np.frombuffer(s.get_data(),np.uint8).reshape(S,-1)[:,:S].astype(np.float32)/255
def bg():
    r=rng.random()
    if r<.5: a=I[rng.integers(len(I))]; f=rng.choice([1,1,2]); y=rng.integers(a.shape[0]-S+1);x=rng.integers(a.shape[1]-S+1); h=a[y:y+S,x:x+S].astype(np.float32); h=h*rng.uniform(.3,1.1)
    elif r<.75: h=SC[rng.integers(len(SC))].astype(np.float32); h=np.full_like(h,0)+rng.integers(0,256,3) if rng.random()<.5 else cv2.GaussianBlur(h,(0,0),20)
    else: h=np.full((S,S,3),rng.integers(0,256,3)*(rng.random()<.7),np.float32)
    # bars, frames, fences and splats: things that are NOT text
    for _ in range(rng.integers(0,5)):
        k=rng.random(); col=tuple(float(v) for v in rng.integers(0,256,3)); h=np.ascontiguousarray(h)
        x,y=(rng.integers(-10,n,2)*K).tolist(); w,q=(rng.integers(2,45,2)*K).tolist()
        if k<.35: cv2.rectangle(h,(x,y),(x+w+80,y+rng.integers(6,20).item()*K),col,-1)
        elif k<.6: cv2.rectangle(h,(x,y),(x+w,y+q),col,rng.choice([4,8]).item(),cv2.LINE_AA)
        elif k<.8:
            for i in range(rng.integers(2,5)): cv2.line(h,(x+i*w//2,0 if k<.7 else y),(x+i*w//2,S),col,rng.choice([4,8]).item(),cv2.LINE_AA)
        else: cv2.ellipse(h,(x,y),(w//2+4,q//4+4),float(rng.integers(180)),0,360,col,-1,cv2.LINE_AA)
    # sprite-like cut-outs, splats, stripes and curls: detailed, high contrast, but NOT text
    if rng.random()<.75:
        for _ in range(rng.integers(1,6)):
            h=np.ascontiguousarray(h); k=rng.random(); x,y=rng.uniform(0,S,2); col=rng.integers(0,256,3).astype(float)
            if k<.5:
                a=I[rng.integers(len(I))]; f=int(rng.integers(1,4)); u=rng.integers(a.shape[0]-S+1);v=rng.integers(a.shape[1]-S+1); t=cv2.resize(a[u:u+S,v:v+S],None,fx=1/f,fy=1/f,interpolation=cv2.INTER_AREA); t=np.tile(t,(f+1,f+1,1))[:S,:S].astype(np.float32); t=(t-128)*rng.uniform(1,2.2)+128+rng.normal(0,30,3)
                m=np.zeros((S,S),np.uint8); L=rng.uniform(20,90); an=rng.uniform(0,3.14)
                for q in range(rng.integers(1,6)): cv2.line(m,(int(x),int(y)),(int(x+L*math.cos(an)),int(y+L*math.sin(an))),255,int(rng.integers(8,44)),cv2.LINE_AA); x+=L*math.cos(an)*.8;y+=L*math.sin(an)*.8;an+=rng.normal()*.9
                if rng.random()<.3: t=np.where((np.indices((S,S))[0]*math.sin(an)+np.indices((S,S))[1]*math.cos(an))[...,None]%rng.uniform(14,34)<9,col,t)
                M=(m/255.)[...,None]; h=h*(1-M)+np.clip(t,0,255)*M
            elif k<.8:
                for q in range(rng.integers(5,18)):
                    an=rng.uniform(0,6.28); r0,r1=np.sort(rng.uniform(4,85,2)); cc=tuple(float(z) for z in np.clip(col+rng.normal(0,30),0,255)); cv2.line(h,(int(x+r0*math.cos(an)),int(y+r0*math.sin(an)*.6)),(int(x+r1*math.cos(an)),int(y+r1*math.sin(an)*.6)),cc,int(rng.integers(3,13)),cv2.LINE_AA)
            else:
                pt=np.cumsum(np.vstack([[x,y],rng.normal(0,26,(rng.integers(3,8),2))]),0); cv2.polylines(h,[pt.astype(np.int32)],False,tuple(col.tolist()),int(rng.integers(4,12)),cv2.LINE_AA)
    return np.clip(h,0,255)
yy=np.arange(S,dtype=np.float32)[:,None]
def text(h,lr,M):
    f=F[rng.integers(len(F))]; bold=rng.random()<.75; size=rng.uniform(30,64); t=''.join(rng.choice(CH,rng.integers(2,10)))
    if rng.random()<.12: t=t.lower()
    if rng.random()<.3: t=t[:len(t)//2]+' '+t[len(t)//2:]
    X=rng.uniform(-20,110); Y=rng.uniform(30,S-4); fat=rng.choice([0,0,1.5,3]); sx=rng.uniform(.8,1.35); sk=rng.choice([0,0,0,-.2]); seed=rng.integers(1<<30); wob=rng.choice([0,0,1.5,3])
    def draw(ox=0,oy=0,grow=0):
        def d(x):
            r=np.random.default_rng(seed); x.select_font_face(f,0,1 if bold else 0); x.set_font_size(size); px=X
            for ch in t:
                e=x.text_extents(ch); x.save(); x.translate(px+ox,Y+oy+r.normal()*wob); x.transform(c.Matrix(sx,r.normal()*wob*.03,sk,1,0,0)); x.move_to(0,0); x.text_path(ch); x.restore(); px+=e[4]*sx+K*.6+fat
            x.set_line_join(1); x.fill_preserve(); x.set_line_width(fat+grow+.01); x.stroke()
        return d
    nb=rng.integers(1,5); cols=rng.integers(0,256,(nb,3)).astype(np.float32); cols=cols*.35+255*.65*np.array([[1,rng.random(),rng.random()*.3]]) if rng.random()<.6 else cols
    if nb>1 : cols=cols[:1]+(cols-cols[:1])*.55
    if rng.random()<.25: cols[:]=rng.choice([255,240])
    top=Y-size*.75; p=np.clip((yy-top)/(size*.78),0,1)*(nb-1) if nb>1 else yy*0; i=np.minimum(p.astype(int),max(nb-2,0))[:,0]; fr=(p[:,0]-i)[:,None]
    fill=(cols[i]*(1-fr)+cols[np.minimum(i+1,nb-1)]*fr)[:,None,:]   # smooth vertical gradient
    dark=rng.integers(0,70,3).astype(np.float32)*(rng.random()<.6)
    lay=[]
    q=rng.random()
    if q<.45: o=rng.choice([4,4,8]); lay.append((draw(o,o*(rng.random()<.8)),dark))
    if q>.35 and q<.7: lay.append((draw(0,0,8),dark))
    lay.append((draw(),fill))
    jy,jx=np.mgrid[0:n,0:n]*K+2.; A=rng.choice([0,.6,1.2])
    if A:
        for j in(jx,jy): j+=A*cv2.resize(rng.standard_normal((16,16)),(n,n))
    jy=np.clip(jy.round(),0,S-1).astype(int); jx=np.clip(jx.round(),0,S-1).astype(int)
    noise=rng.normal(0,rng.choice([0,8,20]),(n,n,1))
    al=np.zeros((S,S),np.float32)
    for d,col in lay:
        a=mask(d,1); h=h*(1-a[...,None])+col*a[...,None]; al=np.maximum(al,a)
        b=mask(d,0)[jy,jx]>.5; cl=np.broadcast_to(col,(S,S,3))[2::K,2::K]; 
        if cl.std()>0 or noise.std()>0: cl=cl+noise
        lr=np.where(b[...,None],cl,lr)
    return h,lr,np.maximum(M,cv2.dilate(al,np.ones((7,7),np.uint8)))
H=np.empty((N,S,S,3),np.uint8);L=np.empty((N,n,n,3),np.uint8);M=np.empty((N,S,S),np.uint8)
for i in range(N):
    h=bg(); lr=cv2.resize(h,(n,n),interpolation=cv2.INTER_AREA) if rng.random()<.6 else h[2::K,2::K]; m=np.zeros((S,S),np.float32)
    if rng.random()<.75: lr=sprites(np.array(lr))
    if rng.random()<.7:
        for _ in range(rng.integers(1,5)): h,lr,m=text(h,lr,m)
    st=255/(rng.choice([16,32,32,64])-1); H[i]=np.clip(h,0,255); L[i]=np.clip(np.round(lr/st)*st,0,255); M[i]=m*255
np.savez(sys.argv[3],H=H,L=L,M=M)
