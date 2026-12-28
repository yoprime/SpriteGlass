# The sprite scenes with game lettering, bars and straight-edged panels on top
import sys; from gen5 import *
FONTS=[f for f in ('DejaVu Sans','DejaVu Serif','DejaVu Sans Mono','Liberation Sans','Liberation Serif','Liberation Mono','FreeSans','FreeSerif','Noto Sans','Lato','Open Sans')]
def hud(im,seed,aa):
    r=np.random.default_rng(seed+7); b=np.zeros((S,S,4),np.uint8); b[...,:3]=im[...,::-1]; b=b.copy(); su=c.ImageSurface(c.FORMAT_RGB24,S,S,data=bytearray(b.tobytes()),stride=S*4); x=c.Context(su); x.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE)
    fo=c.FontOptions(); fo.set_antialias(c.ANTIALIAS_BEST if aa else c.ANTIALIAS_NONE); fo.set_hint_style(c.HINT_STYLE_NONE); fo.set_hint_metrics(c.HINT_METRICS_OFF); x.set_font_options(fo); g=lambda v:int(round(v/4))*4
    col=lambda:np.clip(r.random(3)**r.uniform(.4,2),0,1)
    for _ in range(r.integers(1,4)):   # bars and panels sit exactly on the pixel grid
        X,Y,w,h=g(r.uniform(-60,200)),g(r.uniform(0,240)),g(r.uniform(16,280)),g(r.uniform(4,44)); n=r.integers(0,3)
        for k in range(n,-1,-1): x.rectangle(X-4*k,Y-4*k,w+8*k,h+8*k); x.set_source_rgb(*((1,1,1) if k==1 and r.random()<.0 else np.random.default_rng(seed+k).random(3)**(.3 if k==1 else 2))); x.fill()
        q=np.random.default_rng(seed+50)
        if q.random()<.5: x.rectangle(X,Y,g(w*q.random()),h); x.set_source_rgb(*q.random(3)); x.fill()
    for _ in range(r.integers(1,5)):
        x.select_font_face(str(r.choice(FONTS)),0,int(r.random()<.75)); x.set_font_size(r.uniform(28,68)); X,Y=g(r.uniform(-20,170)),g(r.uniform(30,250)); s=''.join(r.choice(list('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.:-abcdefghijklmnopqrstuvwxyz'),r.integers(2,8),p=[.021]*41+[.139/26]*26 if True else None)); step=x.text_extents('O')[4]*r.uniform(1.,1.25); a,bb,d=col(),col(),col()*r.uniform(0,.6); sh=r.random(); ol=r.random()<.35; dx,dy=[(4,4),(4,0),(0,4),(4,4),(8,4)][r.integers(5)]
        def put(ox,oy):
            x.new_path()
            for i,ch in enumerate(s): x.move_to(X+g(i*step)+ox,Y+oy); x.text_path(ch)
        if ol: put(0,0); x.set_line_width(8.2); x.set_line_join(1); x.set_source_rgb(*d); x.stroke()
        if sh<.6: put(dx,dy); x.set_source_rgb(*d); x.fill()
        put(0,0)
        if r.random()<.45:
            m=int(r.integers(2,5)); f=x.text_extents('H')[3]; x.save(); x.clip()
            for i in range(m): x.rectangle(-9,g(Y-f+i*f/m),S+20,f+8); x.set_source_rgb(*(a+(bb-a)*i/(m-1))); x.fill()
            x.restore(); x.new_path()
        else: x.set_source_rgb(*a); x.fill()
    return np.frombuffer(su.get_data(),np.uint8).reshape(S,-1,4)[:,:S,2::-1].copy()
N=int(sys.argv[1]); rng=np.random.default_rng(int(sys.argv[2])); H=np.empty((N,S,S,3),np.uint8);Lo=np.empty((N,S//K,S//K,3),np.uint8)
for i in range(N):
    s=int(rng.integers(1<<31)); H[i]=hud(scene(s,1),s,1); lo=hud(scene(s,0),s,0)[2::4,2::4].astype(np.float32)
    if rng.random()<.6: st=255/(rng.choice([16,32])-1); lo=np.round(lo/st)*st
    Lo[i]=np.clip(lo,0,255)
np.save(sys.argv[3]+'_L.npy',Lo); np.save(sys.argv[3]+'_H.npy',H)
