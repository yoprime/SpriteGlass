# Characters cut from open games, dropped into scenes. The answer to learn: where they are, how light from above-left would shade their body, where they'd cast a soft shadow, and which dark blob was the old flat shadow.
import numpy as np,cv2,sys,genglow2 as G
from genglow import S,yy,xx,decoy
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as gf
N=[i for i in G.N_ if 22<=i.shape[0]<=150 and 12<=i.shape[1]<=150]
def cut(i):   # sheets hold many poses: take the biggest single one
    n,l,s,_=cv2.connectedComponentsWithStats((i[...,3]>0).astype(np.uint8)); 
    if n<2: return None
    k=1+s[1:,4].argmax(); x,y,w,h,a=s[k]; j=i[y:y+h,x:x+w].copy(); j[l[y:y+h,x:x+w]!=k]=0; return j if h>=16 and w>=9 and a>.3*w*h else None
NN=[j for j in map(cut,N) if j is not None]
def body(rgb,a):   # puff the outline up into a rounded shape, let the artist's own light and dark add relief, then light it
    d=edt(np.pad(a,2))[2:-2,2:-2]; R=max(3,d.max()); h=np.sqrt((1-(1-(d/R).clip(0,1))**2).clip(0,1))*R*.9+np.sqrt((1-(1-(d/3.5).clip(0,1))**2).clip(0,1))*2.2
    l=rgb.astype(np.float32)@np.array([.3,.55,.15],np.float32)/255; w=gf(a.astype(np.float32),1.)+1e-3; l=gf(l*a,1.)/w; lw=gf(l*a,4.)/(gf(a.astype(np.float32),4.)+1e-3); h=gf(h*a,.8)+3.2*(l-lw)*a
    gy,gx=np.gradient(h); z=1.15; q=np.sqrt(gx*gx+gy*gy+z*z); lam=(gx*.42+gy*.62+z*.66)/q  # light from above-left and in front
    H=a.shape[0]; low=np.arange(H)[:,None]/H; s=.42+.78*lam.clip(0,1); s*=1.04-.16*low; dn=gf((np.roll(a,-6,0)&a).astype(np.float32),2); return np.where(a,s,1).clip(.35,1.18)
def make(r,D):
    im=G.scene(r,D); fl=r.uniform(.55,.95)*S
    if r.random()<.6: # a floor
        c=r.uniform(20,235,3); m=yy>fl-r.uniform(2,22); t=c*(1+.16*np.sign(np.sin(xx*r.uniform(.1,.7)+yy*r.uniform(-.6,.6))))[...,None] if r.random()<.6 else np.broadcast_to(c,im.shape); f=(.75+.35*(yy-fl)/(S-fl+1))[...,None]; im[m]=(t*f)[m]
    F=np.zeros((S,S),np.float32); B=np.zeros((S,S),np.float32); sh=np.ones((S,S),np.float32)
    for _ in range(r.integers(0,2)): decoy(r,im)
    for _ in range(r.choice([0,1,2,3],p=[.12,.45,.33,.1])):
        i=NN[r.integers(len(NN))]; k=r.uniform(26,88)/i.shape[0]; k=k if k<1 else 1 if k<1.5 else 2; i=cv2.resize(i,None,fx=k,fy=k,interpolation=cv2.INTER_NEAREST); i=i[:,::-1] if r.random()<.5 else i; h,w=i.shape[:2]; a=i[...,3]>0; c=i[...,:3].astype(np.float32)
        if h<14 or w<8 or h>150: continue
        if r.random()<.35: c=G.ramp(c,[G.HOT,G.YEL,G.RED,G.CYA,G.VIO,G.GRN][r.integers(6)])*(.9)
        x=int(r.integers(-w//3,S-w//2)); base=int(fl+r.integers(-6,8)); air=r.random()<.15; gy=base; y=base-h-(int(r.integers(6,30)) if air else 0)
        cx=x+w/2; feet=a[int(h*.8):].any(0); fx=np.where(feet)[0]; fw=max(6,(fx.max()-fx.min()+1)/2*1.15) if len(fx) else w/2; fc=x+(fx.min()+fx.max())/2 if len(fx) else cx; ry=max(2.,fw*.17)
        if r.random()<.5:  # the game's own flat shadow
            e=((xx-fc)/fw/r.uniform(.9,1.3))**2+((yy-gy+ry*.3)/ry/r.uniform(.8,1.3))**2<1; im[e]=im[e]*r.uniform(0,.35)+r.uniform(0,.5)*np.array([60,40,10]) if r.random()<.5 else r.uniform(0,60,3)*0+r.uniform(0,45,3); B[e]=1; F[e]=0
        d=np.sqrt(((xx-fc-fw*.12)/(fw*1.25))**2+((yy-gy+ry*.2)/(ry*1.5))**2); cast=1-.55*np.exp(-(d*1.15)**4)*(.6 if air else 1); behind=F>.5; sh=np.where(behind,sh,np.minimum(sh,cast))
        y0,x0=max(0,-y),max(0,-x);y1,x1=min(h,S-y),min(w,S-x)
        if y1<=y0 or x1<=x0: continue
        A=a[y0:y1,x0:x1]; s=body(c,a)[y0:y1,x0:x1]; q=(slice(y+y0,y+y1),slice(x+x0,x+x1)); im[q][A]=c[y0:y1,x0:x1][A]; F[q][A]=1; B[q][A]=0; sh[q]=np.where(A,s,sh[q])
    for _ in range(r.choice([0,1,2],p=[.55,.3,.15])):   # fire and energy are light, not bodies: no shading, no shadow
        if r.random()<.6: t=im.copy(); G.paste(r,im,np.zeros((S,S),np.float32),G.getspr(r,G.P_,60),True); m=np.abs(t-im).sum(2)>0
        else:
            f=[G.flame,G.flame,G.ball,G.ball,G.boom,G.bolt][r.integers(6)]; k=r.random(); v,m=f(r); m=m.astype(bool); im[m]=G.paint(r,v,G.pal(r,G.FIRE if k<.5 else G.BLUE if k<.85 else G.ODD))[m]
        F[m]=0;B[m]=0;sh[m]=1
    im=im.clip(0,255)
    if r.random()<.25: im=np.round(im/17)*17
    return im.astype(np.uint8),np.stack([(sh*180).clip(0,255),F*255,B*255],2).astype(np.uint8)
if __name__=='__main__':
    r=np.random.default_rng(int(sys.argv[1])); n=int(sys.argv[2]); D=[np.load(f'v2/{f}/L.npy',mmap_mode='r') for f in('a','c','d')]+[np.load(f'v6/{f}/I.npy',mmap_mode='r') for f in 'ab']; X=np.zeros((n,S,S,3),np.uint8);Y=X.copy()
    for i in range(n): X[i],Y[i]=make(r,D)
    np.save(f'v9/X{sys.argv[1]}.npy',X); np.save(f'v9/Y{sys.argv[1]}.npy',Y)
    if sys.argv[1]=='9':
        lit=lambda a,b:(a*np.where(b[...,:1]>0,b[...,:1]/180.,1)).clip(0,255).astype(np.uint8); cv2.imwrite('/tmp/s/gs.png',np.vstack([np.hstack([np.hstack([X[k][...,::-1],lit(X[k],Y[k])[...,::-1],Y[k][...,::-1]]) for k in range(j*5,j*5+5)]) for j in range(6)]))
