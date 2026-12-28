# Procedural "what the artist meant" scenes: smooth HR target + aliased, palette-limited LR.
import cv2, cairocffi as c, numpy as np, sys, math
S=256; K=4; rng=np.random.default_rng(int(sys.argv[2])); N=int(sys.argv[1])
BY=(np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])+.5)/16
def dith(r,aa,x):
    import cairocffi as c
    a,b=r.random(3),r.random(3); b=a*.45+b*.55 if r.random()<.6 else b
    n=S//K; yy,xx=np.mgrid[0:n,0:n]/n; t=r.random()*6.28; g=(xx-.5)*math.cos(t)+(yy-.5)*math.sin(t)
    f=np.full((n,n),r.choice([.25,.5,.5,.5,.75])) if r.random()<.6 else np.clip(.5+g*r.uniform(1,4),0,1)
    if aa: m=np.kron(f,np.ones((K,K))) if f.std()<1e-6 else np.clip(__import__('cv2').resize(f,(S,S)),0,1)
    else: m=np.kron(f>np.tile(BY if r.random()<.5 else (np.indices((4,4)).sum(0)%2*.5+.25),(n//4,n//4)),np.ones((K,K)))
    if aa: r.random()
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
        k=r.choice(7,p=[.27,.12,.12,.08,.13,.1,.18]); cx,cy=r.random(2)*S; R=r.uniform(5,85)
        if k<4:
            path(k,cx,cy,R); cc=col()
            t=r.random()
            if t<.18:
                d=pal[r.integers(len(pal))]; g=c.LinearGradient(cx-R,cy-R,cx+R,cy+R)
                g.add_color_stop_rgb(0,*cc); g.add_color_stop_rgb(1,*(cc*.6+d*.4)); x.set_source(g)
            elif t<.32: x.set_source(dith(r,aa,x))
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
    if rng.random()<.6:
        A=rng.uniform(.5,2.2)
        for j in (jx,jy): j+=A*cv2.resize(rng.standard_normal((n//rng.integers(3,8)+2,)*2),(n,n),interpolation=cv2.INTER_LINEAR)
    lo=im[np.clip(np.round(jy),0,S-1).astype(int),np.clip(np.round(jx),0,S-1).astype(int)].astype(np.float32)
    q=rng.random()
    if q<.6:
        n=rng.choice([8,16,32]); st=255/(n-1)
        d=np.tile(B,(S//K//4,S//K//4))[...,None]*st if q<.1 else 0
        lo=np.round((lo+d)/st)*st
    L[i]=np.clip(lo,0,255)
np.savez(sys.argv[3],H=H,L=L)
