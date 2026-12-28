# Sprite-like drawings: limbs, hair, leaves, folds, planks and faces with stepped tones. HR = clean vector drawing, LR = the pixel art of it
import cairocffi as c,numpy as np,math,sys,cv2
S=256;K=4
def ribbon(r,p,W,pw,n=22,flat=0):
    t=np.linspace(0,1,n)[:,None]; q=(1-t)**3*p[0]+3*(1-t)**2*t*p[1]+3*(1-t)*t*t*p[2]+t**3*p[3]; d=np.gradient(q,axis=0); d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-6; m=np.c_[-d[:,1],d[:,0]]
    w=W*np.maximum(np.sin(np.pi*np.clip(t*(1-flat)+flat*.5,0,1)),0)**pw; return np.r_[q+m*w,(q-m*w)[::-1]]
def bez(r,a,L,ang,bend): d=np.array([math.cos(ang),math.sin(ang)]);m=np.array([-d[1],d[0]]); return np.array([a,a+d*L*.33+m*L*bend*r.uniform(.3,1),a+d*L*.66+m*L*bend*r.uniform(-.4,1),a+d*L])
def poly(x,P):
    x.new_path(); [x.line_to(*q) for q in P]; x.close_path()
def smooth(x,P):
    P=np.asarray(P); m=(P+np.roll(P,-1,0))/2; x.new_path(); x.move_to(*m[-1])
    for i in range(len(P)): A=m[i-1];Q=P[i];T=m[i]; x.curve_to(*(A+(Q-A)*.66),*(T+(Q-T)*.66),*T)
    x.close_path()
def ramp(r):
    b=np.clip(r.random(3)**r.uniform(.5,1.4),.05,1); n=int(r.integers(3,7)); lo,hi=r.uniform(.15,.5),r.uniform(1.1,1.9); sh=r.uniform(-.12,.12,3)
    return [np.clip(b*(lo+(hi-lo)*i/(n-1))+sh*(i/(n-1)-.5),0,1) for i in range(n)]
def scene(seed,aa):
    r=np.random.default_rng(seed); su=c.ImageSurface(c.FORMAT_RGB24,S,S); x=c.Context(su); x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE); x.set_line_join(1)
    R=[ramp(r) for _ in range(r.integers(3,7))]; pick=lambda:R[r.integers(len(R))]; bg=pick(); x.set_source_rgb(*bg[r.integers(len(bg))]); x.paint(); la=r.uniform(-2.6,-.5); L=np.array([math.cos(la),math.sin(la)])
    ink=np.array([.02,.02,.05]) if r.random()<.6 else None
    def form(P,rad,sm,ra,folds=True,ol=None):
        P=np.asarray(P); put=(lambda Q:smooth(x,Q)) if sm else (lambda Q:poly(x,Q)); ol=(r.random()<.65) if ol is None else ol; k=ink if ink is not None else ra[0]*.5
        if ol and rad>5: put(P); x.set_source_rgb(*k); x.set_line_width(r.choice([7.,8.,8.5])); x.stroke()
        put(P); x.set_source_rgb(*ra[len(ra)//2 if r.random()<.8 else -1]); x.fill_preserve(); x.save(); x.clip(); ce=P.mean(0); m=len(ra)//2
        for i in range(m-1,-1,-1):   # darker tones creep in from the far side: fill everything outside a shifted copy
            o=-L*rad*(.18+.22*(m-1-i))*-1; Q=(P-ce)*r.uniform(.92,1.02)+ce+L*rad*(.25+.28*(m-1-i))
            x.push_group_with_content(c.CONTENT_COLOR_ALPHA); x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE); x.set_source_rgb(*ra[i]); x.paint(); put(Q); x.set_operator(c.OPERATOR_CLEAR); x.fill(); x.set_operator(c.OPERATOR_OVER); x.pop_group_to_source(); x.paint()
        for i in range(m+1,len(ra)): z=.72-.2*(i-m-1); Q=(P-ce)*max(z,.12)*r.uniform(.8,1.1)+ce+L*rad*(.2+.14*(i-m)); put(Q); x.set_source_rgb(*ra[i]); x.fill()
        if folds:
            for _ in range(r.integers(0,5)): a=P[r.integers(len(P))]; g=math.atan2(*(ce-a)[::-1])+r.uniform(-.7,.7); poly(x,ribbon(r,bez(r,a,rad*r.uniform(.5,1.6),g,r.uniform(-.3,.3)),r.uniform(1.6,5),r.uniform(.5,1.2))); x.set_source_rgb(*ra[r.integers(0,2)]); x.fill()
        x.restore()
        if ol and rad<=5: put(P); x.set_source_rgb(*k); x.set_line_width(4.2); x.stroke()
        x.new_path()
    def blob(cx,cy,q): n=r.integers(5,9); a=np.linspace(0,6.283,n,endpoint=False)+r.uniform(-.3,.3,n); z=q*r.uniform(.7,1.15,n); return np.c_[cx+np.cos(a)*z*r.uniform(.6,1.2),cy+np.sin(a)*z]
    for _ in range(r.integers(1,4)):   # backdrop: planks, foliage, clouds, bands
        k=r.integers(5); ra=pick()
        if k==0:
            a=r.uniform(-.25,.25)+(1.5708 if r.random()<.5 else 0); w=r.uniform(14,46); cx,cy=r.random(2)*S
            for i in range(r.integers(2,8)):
                o=np.array([cx,cy])+np.array([-math.sin(a),math.cos(a)])*w*i; p=bez(r,o-np.array([math.cos(a),math.sin(a)])*160,330,a,0); poly(x,ribbon(r,p,w/2,.01,flat=1)); x.set_source_rgb(*ra[r.integers(1,len(ra))]); x.fill()
                for _ in range(r.integers(0,5)): t=r.uniform(20,280); poly(x,ribbon(r,bez(r,o+np.array([math.cos(a),math.sin(a)])*(t-160)+r.uniform(-.4,.4)*w*np.array([-math.sin(a),math.cos(a)]),r.uniform(20,120),a+r.uniform(-.06,.06),r.uniform(-.08,.08)),r.uniform(1.6,3.4),.4)); x.set_source_rgb(*ra[r.integers(0,2)]); x.fill()
                p=bez(r,o+np.array([-math.sin(a),math.cos(a)])*w/2-np.array([math.cos(a),math.sin(a)])*160,330,a,0); x.move_to(*p[0]); x.line_to(*p[3]); x.set_source_rgb(*ra[0]); x.set_line_width(r.choice([4,4.5,8])); x.stroke()
        elif k==1:
            cx,cy=r.random(2)*S
            for _ in range(r.integers(8,30)): form(ribbon(r,bez(r,np.array([cx,cy])+r.normal(0,45,2),r.uniform(18,60),r.random()*6.28,r.uniform(-.3,.3)),r.uniform(4,13),.7),9,0,ra,0,r.random()<.3)
        elif k==2:
            cy=r.random()*S
            for i in range(len(ra)): form(blob(r.random()*S,cy+r.normal(0,25),r.uniform(20,60)),30,1,ra,0,False)
        elif k==3:
            y=r.uniform(-20,120); h=r.uniform(6,30); n=r.integers(3,9)
            A,B=ra[0],ra[-1]
            for i in range(n): x.rectangle(0,round(y/4)*4+i*round(h/4+1)*4,S,round(h/4+1)*4); x.set_source_rgb(*(A+(B-A)*i/(n-1))); x.fill()
        else:
            for _ in range(r.integers(3,12)): q=r.random(2)*S; form(ribbon(r,bez(r,q,r.uniform(60,240),r.random()*6.28,r.uniform(-.5,.5)),r.uniform(3,14),r.uniform(.15,.6)),8,0,ra,0)
    for _ in range(r.integers(1,8)):   # figures
        cx,cy=r.random(2)*S; z=r.uniform(.28,1.25); ra,rb,rc=pick(),pick(),pick()
        for _ in range(r.integers(1,6)):
            a=np.array([cx,cy])+r.normal(0,14,2)*z; g=r.random()*6.28; l=r.uniform(35,110)*z; w=r.uniform(6,20)*z; p=bez(r,a,l,g,r.uniform(-.45,.45)); q=ribbon(r,p,w,r.uniform(.2,.5),flat=r.uniform(0,.6)); form(q,w,0,ra if r.random()<.6 else rb)
            if r.random()<.6: form(blob(*p[3],w*r.uniform(.7,1.2)),w,1,ra)
        form(blob(cx,cy,r.uniform(16,44)*z),30*z,1,rb)
        hx,hy=cx+r.uniform(-30,30)*z,cy-r.uniform(20,60)*z; q=r.uniform(8,24)*z; form(blob(hx,hy,q),q,1,ra)
        for _ in range(r.integers(0,14)): g=r.uniform(-3.4,.3); form(ribbon(r,bez(r,np.array([hx,hy])+q*.6*np.array([math.cos(g),math.sin(g)]),q*r.uniform(.6,1.8),g+r.uniform(-.6,.6),r.uniform(-.4,.4)),q*r.uniform(.12,.35),r.uniform(.6,1.2)),5,0,rc,0,r.random()<.3)
        for _ in range(r.integers(0,6)): a=np.array([hx,hy])+r.normal(0,q*.4,2); x.save(); x.translate(*a); x.scale(1,r.uniform(.4,1)); x.arc(0,0,r.uniform(1.9,5),0,6.284); x.restore(); x.set_source_rgb(*[(0,0,0),(1,1,1),tuple(rc[0])][r.integers(3)]); x.fill()
        for _ in range(r.integers(0,5)): a=np.array([hx,hy])+r.normal(0,q*.5,2); poly(x,ribbon(r,bez(r,a,q*r.uniform(.4,1),r.uniform(-.5,.5),r.uniform(-.4,.4)),r.uniform(1.6,2.8),.5)); x.set_source_rgb(*ra[0]*.6); x.fill()
    return np.frombuffer(su.get_data(),np.uint8).reshape(S,-1,4)[:,:S,2::-1].copy()
if __name__=='__main__':
    N=int(sys.argv[1]); rng=np.random.default_rng(int(sys.argv[2])); H=np.empty((N,S,S,3),np.uint8);Lo=np.empty((N,S//K,S//K,3),np.uint8)
    for i in range(N):
        s=int(rng.integers(1<<31)); H[i]=scene(s,1); lo=scene(s,0)[2::4,2::4].astype(np.float32)
        if rng.random()<.35:   # artists soften some corners by hand: a few pixels take an in-between tone already in the picture
            ar=H[i].reshape(S//K,K,S//K,K,3).mean((1,3)); pal=np.unique(lo.reshape(-1,3),axis=0); pal=pal[rng.permutation(len(pal))[:64]]; near=pal[((ar[:,:,None]-pal)**2).sum(-1).argmin(-1)]; bl=cv2.resize(rng.random((9,9)).astype(np.float32),(S//K,S//K))[...,None]>rng.uniform(.2,.7); lo=np.where(bl&(np.abs(ar-lo).sum(-1,keepdims=True)>25),near,lo)
        if rng.random()<.6: st=255/(rng.choice([16,32])-1); lo=np.round(lo/st)*st
        Lo[i]=np.clip(lo,0,255)
    np.save(sys.argv[3]+'_L.npy',Lo); np.save(sys.argv[3]+'_H.npy',H)
