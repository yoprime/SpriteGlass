# Procedural "what the artist meant" scenes: smooth HR target + aliased, palette-limited LR.
import cv2, cairocffi as c, numpy as np, sys, math
S=256; K=4; rng=np.random.default_rng(int(sys.argv[2])); N=int(sys.argv[1])
BY=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16
def dith(r,aa,x):
    import cairocffi as c
    a,b=r.random(3),r.random(3); b=a*.62+b*.38 if r.random()<.7 else b
    n=S//K; yy,xx=np.mgrid[0:n,0:n]/n; t=r.random()*6.28; g=(xx-.5)*math.cos(t)+(yy-.5)*math.sin(t)
    f=np.full((n,n),r.choice([.25,.5,.5,.5,.75])) if r.random()<.6 else np.clip(.5+g*r.uniform(1,4),0,1)
    kind=r.random(); bay=BY if r.random()<.4 else (np.indices((4,4)).sum(0)%2*.5+.25)
    if kind<.6:   # stepped dot densities, as artists draw them
        lv=r.choice([2,2,3,4]); ang=r.choice([0,0,1.5708,r.random()*6.28]); fl=r.random()<.5
        g=(xx*n)*math.cos(ang)+(yy*n)*math.sin(ang); c0=r.uniform(g.min(),g.max()); wd=r.uniform(3,11)*lv/2; p=(g-c0)/wd
        per=r.uniform(24,60)
        if r.random()<.3: p=np.abs(((g-c0)%per)-per/2)/wd-r.uniform(0,.5)
        f=np.round(np.clip(p,0,1)*lv)/lv if lv>2 else np.where(p<0,0,np.where(p<1,.5,1.))
        if fl: f=1-f
        if aa: m=cv2.resize(cv2.GaussianBlur(np.clip(1-p if fl else p,0,1).astype(np.float32),(0,0),wd*.18+.4),(S,S),interpolation=cv2.INTER_LINEAR)
        else: m=np.kron(np.where(f<=0,0,np.where(f>=1,1,f>np.tile(bay,(n//4,n//4)))),np.ones((K,K)))
    elif aa: m=np.kron(f,np.ones((K,K))) if f.std()<1e-6 else np.clip(cv2.resize(f,(S,S)),0,1)
    else: m=np.kron(f>np.tile(bay,(n//4,n//4)),np.ones((K,K)))
    im=np.zeros((S,S,4),np.uint8); im[...,:3]=np.clip((a+(b-a)*m[...,None])*255,0,255)[...,::-1]
    return c.SurfacePattern(c.ImageSurface(c.FORMAT_RGB24,S,S,data=bytearray(im.tobytes()),stride=S*4))
def scene(seed,aa):
    r=np.random.default_rng(seed)
    su=c.ImageSurface(c.FORMAT_RGB24,S,S); x=c.Context(su)
    x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE)
    base=r.random((r.integers(3,8),3))**r.uniform(.6,1.6)
    pal=np.concatenate([np.clip(base*f,0,1) for f in (.35,.65,1,1.35)]+[np.array([[0,0,0],[1,1,1],[.06,.05,.1]])])
    col=lambda:pal[r.integers(len(pal))]
    x.set_source_rgb(*col()); x.paint()
    if r.random()<.3: x.set_source(dith(r,aa,x)); x.paint()
    def path(kind,cx,cy,R):
        if kind==0: # blob
            n=r.integers(4,9); a=np.sort(r.random(n))*2*math.pi; q=R*r.uniform(.45,1.1,n)
            p=np.c_[cx+np.cos(a)*q,cy+np.sin(a)*q]
            m=(p+np.roll(p,-1,0))/2; x.move_to(*m[-1])
            for i in range(n):
                P=m[i-1];Q=p[i];T=m[i]; x.curve_to(*(P+(Q-P)*.66),*(T+(Q-T)*.66),*T)
            x.close_path()
        elif kind==1:
            x.save(); x.translate(cx,cy); x.rotate(r.random()*3.2); x.scale(1,r.uniform(.3,1)); x.arc(0,0,R,0,6.2832); x.restore()
        elif kind==2:
            n=r.integers(3,7)
            for i in range(n): x.line_to(cx+r.uniform(-R,R),cy+r.uniform(-R,R))
            x.close_path()
        else: # grid aligned box
            g=lambda v:round(v/K)*K
            x.rectangle(g(cx-R),g(cy-R*.6),g(R*r.uniform(.3,2))+K,g(R*r.uniform(.3,1.5))+K)
    for _ in range(r.integers(4,17)):
        k=r.choice(8,p=[.25,.12,.10,.08,.11,.08,.13,.13]); cx,cy=r.random(2)*S; R=r.uniform(5,85)
        if k<4:
            path(k,cx,cy,R); cc=col()
            t=r.random()
            if t<.18:
                d=pal[r.integers(len(pal))]; g=c.LinearGradient(cx-R,cy-R,cx+R,cy+R)
                g.add_color_stop_rgb(0,*cc); g.add_color_stop_rgb(1,*(cc*.6+d*.4)); x.set_source(g)
            elif t<.5: x.set_source(dith(r,aa,x))
            else: x.set_source_rgb(*cc)
            if t>.45 and k<3:
                x.fill_preserve()
                # cel shading: offset copy clipped inside
                x.save(); p=x.copy_path(); x.clip(); x.translate(r.uniform(-.3,.3)*R,r.uniform(-.35,.1)*R); x.scale(1,1)
                x.new_path(); x.append_path(p); x.set_source_rgb(*np.clip(cc*r.uniform(1.15,1.6),0,1)); x.fill(); x.restore()
                x.new_path(); x.append_path(p)
                if r.random()<.7: x.set_source_rgb(*(pal[-1] if r.random()<.7 else cc*.4)); x.set_line_width(r.uniform(4,7)); x.stroke()
                x.new_path()
            else: x.fill()
        elif k==7:
            gx,gy=(r.integers(1,S//K-12,2)*K).tolist(); step=int(r.integers(7,12))*K
            for q in range(r.integers(1,5)):
                z=int(r.integers(4,8))*K; ty=r.integers(6); wd=float(r.choice([4,5.7,5.7,8])); ink=col() if r.random()<.5 else np.array([1,1,1.])*r.uniform(.8,1); ol=r.random()<.6
                x.set_line_cap(1); x.set_line_join(1); h=z/2; cx_,cy_=gx+q*step+h,gy+h
                if ty<2: x.move_to(cx_-h+2,cy_-h+2);x.line_to(cx_+h-2,cy_+h-2);x.move_to(cx_+h-2,cy_-h+2);x.line_to(cx_-h+2,cy_+h-2)
                elif ty==2: x.move_to(cx_,cy_-h+2);x.line_to(cx_,cy_+h-2);x.move_to(cx_-h+2,cy_);x.line_to(cx_+h-2,cy_)
                elif ty==3:
                    for u in range(10): R_=h*(1.15 if u%2==0 else .5); x.line_to(cx_+R_*math.sin(u*.6283),cy_-R_*math.cos(u*.6283))
                    x.close_path()
                elif ty==4: x.save();x.translate(cx_,cy_);x.scale(.7,1);x.arc(0,0,h,0,6.283);x.restore()
                else: x.move_to(cx_-h+2,cy_-h+2);x.line_to(cx_+h-2,cy_);x.line_to(cx_-h+2,cy_+h-2)
                if ol: x.set_source_rgb(.03,.03,.05); x.set_line_width(wd+8); x.stroke_preserve()
                x.set_source_rgb(*ink); x.set_line_width(wd)
                if ty in(3,4): x.set_line_width(1.); x.fill_preserve()
                x.stroke()
        elif k==6: # long, nearly straight edges and seams - the ones that show stepping
            v=r.random()<.55; L=r.uniform(60,260); d=r.uniform(-.35,.35)*L*r.random(); w=r.choice([4,5,6,8,10,14,30]); b=r.uniform(-.12,.12)*L*(r.random()<.5)
            p=[(0,0),(d*.33+b,L*.33),(d*.66+b,L*.66),(d,L)]; p=[(cx+a,cy-L/2+q) if v else (cx-L/2+q,cy+a) for a,q in p]
            x.move_to(*p[0]); x.curve_to(*p[1],*p[2],*p[3]); x.set_line_cap(r.integers(0,3))
            if r.random()<.4: x.set_line_width(w+9); x.set_source_rgb(*(pal[-1] if r.random()<.7 else col())); x.stroke_preserve()
            x.set_line_width(w); x.set_source_rgb(*col()); x.stroke()
        elif k==4: # lines / curves
            x.set_source_rgb(*col()); x.set_line_width(r.choice([4,4.5,5,8,10])); x.set_line_cap(r.integers(0,3)); x.set_line_join(1)
            x.move_to(cx,cy)
            if r.random()<.5: x.line_to(cx+r.uniform(-90,90),cy+r.uniform(-90,90))
            else: x.curve_to(*(r.random(6)*S))
            x.stroke()
        else:
            if r.random()<.55: # text
                x.select_font_face(str(r.choice(['sans-serif','serif','monospace'])),0,int(r.integers(0,2)))
                x.set_font_size(r.uniform(26,60)); x.set_source_rgb(*col()); x.move_to(cx-40,cy)
                x.text_path(''.join(r.choice(list('ABCDEFGHKLMNOPRSTUVWXYZ0123456789!?abcdeghknrsz'),r.integers(2,7)))); x.fill()
            else: # single-pixel details, eyes, sparkles, texture
                for _ in range(r.integers(2,14)):
                    a,b=(r.integers(0,S//K,2)*.25).astype(int)*K+np.array([int(cx/K)*K*.7,int(cy/K)*K*.7]).astype(int)//K*K
                    x.set_source_rgb(*col())
                    if r.random()<.5: x.rectangle(a,b,K*r.integers(1,3),K*r.integers(1,3))
                    else: x.arc(a+2,b+2,2.4,0,6.2832)
                    x.fill()
    return np.frombuffer(su.get_data(),np.uint8).reshape(S,-1,4)[:,:S,2::-1].copy()
B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
H=np.empty((N,S,S,3),np.uint8);L=np.empty((N,S//K,S//K,3),np.uint8)
for i in range(N):
    s=int(rng.integers(1<<31)); H[i]=scene(s,1); im=scene(s,0); n=S//K
    jy,jx=np.mgrid[0:n,0:n]*K+2.
    if rng.random()<.35:
        A=rng.uniform(.3,1.)
        for j in (jx,jy): j+=A*cv2.resize(rng.standard_normal((n//rng.integers(3,8)+2,)*2),(n,n),interpolation=cv2.INTER_LINEAR)
    lo=im[np.clip(np.round(jy),0,S-1).astype(int),np.clip(np.round(jx),0,S-1).astype(int)].astype(np.float32)
    q=rng.random()
    if q<.6:
        n=rng.choice([8,16,32]); st=255/(n-1)
        d=np.tile(B,(S//K//4,S//K//4))[...,None]*st if q<.1 else 0
        lo=np.round((lo+d)/st)*st
    if rng.random()<.25: lo=lo+rng.normal(0,rng.uniform(1,5),lo.shape)   # capture / JPEG noise
    L[i]=np.clip(lo,0,255)
np.savez(sys.argv[3],H=H,L=L)
