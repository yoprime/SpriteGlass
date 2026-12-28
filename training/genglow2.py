import numpy as np,cv2,sys,pickle,genglow as g
from genglow import *
P_,N_,BG=pickle.load(open('v8/spr.pkl','rb')); HOT=[(20,0,0),(120,20,0),(215,60,0),(245,120,20),(255,190,60),(255,245,190)]; YEL=[(60,30,0),(150,110,0),(215,190,60),(245,245,190)]; RED=[(40,0,0),(130,0,0),(220,30,10),(250,110,60),(255,210,170)]; CYA=[(0,10,60),(20,70,190),(80,160,250),(190,235,255),(255,255,255)]; VIO=[(30,0,60),(120,30,190),(210,120,250),(255,235,255)]; GRN=[(0,30,0),(20,140,20),(120,235,90),(235,255,210)]
def ramp(rgb,P): v=rgb.astype(np.float32)@np.array([.35,.5,.15],np.float32)/255; hi=np.percentile(v,99)+1e-3; v=(v/hi).clip(0,1); q=np.linspace(0,1,len(P)); P=np.array(P,np.float32); return np.stack([np.interp(v,q,P[:,c]) for c in range(3)],-1)
def getspr(r,L,cap):
    i=L[r.integers(len(L))]; H,W=i.shape[:2]
    if H>cap*1.6 or W>cap*1.6: # sheets or huge: crop a part or shrink
        if r.random()<.5: s=cap/max(H,W); i=cv2.resize(i,None,fx=s,fy=s,interpolation=cv2.INTER_NEAREST)
        else: y,x=r.integers(max(1,H-cap)),r.integers(max(1,W-cap)); i=i[y:y+cap,x:x+cap]
    s=r.uniform(.6,1.5) if r.random()<.5 else 1
    if s!=1: i=cv2.resize(i,(max(3,int(i.shape[1]*s)),max(3,int(i.shape[0]*s))),interpolation=cv2.INTER_NEAREST)
    return i[:,::-1] if r.random()<.5 else i
def poster(r,c,a,n):
    v=c.reshape(-1,3)[a.reshape(-1)]; 
    if len(v)<n*3: return c
    k=v[r.choice(len(v),n,replace=False)].astype(np.float32); d=((c[...,None,:].astype(np.float32)-k)**2).sum(-1); return k[d.argmin(-1)]
def paste(r,im,M,i,glow):
    h,w=i.shape[:2]; y,x=int(r.integers(-h//3,S-h//3)),int(r.integers(-w//3,S-w//3)); a=i[...,3]>0; m=i[...,3]>200; c=i[...,:3].astype(np.float32)
    if not a.any(): return
    u=r.random()
    if glow:
        if u<.55: q=[HOT,HOT,CYA,CYA,VIO,GRN,YEL,RED][r.integers(8)]; c=np.where(m[...,None],ramp(c,q),c)
        if r.random()<.45: c=poster(r,c,a,r.integers(2,6))
    else:
        if u<.45: q=[HOT,HOT,YEL,RED,CYA,VIO][r.integers(6)]; e=ramp(c,q); part=(nz(r,h,w,max(4,h/3))>.5)[...,None]&(r.random()<.6)|(r.random()<.5); c=np.where(part,e,c)
        if r.random()<.3: c=poster(r,c,a,r.integers(4,12))
    if r.random()<(.4 if glow else .2):
        k=cv2.dilate(np.pad(a,1).astype(np.uint8),np.array([[0,1,0],[1,1,1],[0,1,0]],np.uint8))>0; c=np.pad(c,((1,1),(1,1),(0,0)));e=k&~np.pad(a,1);c[e]=r.uniform(0,40);a=k;m=np.pad(m,1);h+=2;w+=2
    if glow: m=m&(c.max(2)>70)
    y0,x0=max(0,-y),max(0,-x);y1,x1=min(h,S-y),min(w,S-x)
    if y1<=y0 or x1<=x0: return
    A=a[y0:y1,x0:x1]; im[y+y0:y+y1,x+x0:x+x1][A]=c[y0:y1,x0:x1][A]; M[y+y0:y+y1,x+x0:x+x1][A]=(m[y0:y1,x0:x1][A] if glow else 0)
FLAT=[[(235,95,75),(250,185,110)],[(200,40,10),(250,150,30),(255,235,120)],[(230,70,20),(255,200,40)],[(50,90,230),(150,220,255)],[(255,110,0),(255,255,0)],[(190,20,20),(255,120,40),(255,220,100)]]
def scene(r,D):
    im=np.zeros((S,S,3),np.float32); k=r.random()
    if k<.45:
        for _ in range(20):
            b=BG[r.integers(len(BG))]; H,W=b.shape[:2]
            if H>=48 and W>=48: break
        s=48; y,x=r.integers(0,H-s+1,2) if H==W else (r.integers(H-s+1),r.integers(W-s+1)); t=b[y:y+s,x:x+s].copy(); c=t[...,:3].astype(np.float32); c[t[...,3]<128]=r.uniform(0,255,3); im[:]=np.tile(c,(2,2,1))
    elif k<.85:
        d=D[r.integers(len(D))]; a=d[r.integers(len(d))];b=d[r.integers(len(d))];h=a.shape[0]; q=np.concatenate([np.concatenate([a,b],1),np.concatenate([b[:,::-1],a[::-1]],1)],0); oy,ox=r.integers(0,2*h-S+1,2) if 2*h>S else(0,0); im[:]=q[oy:oy+S,ox:ox+S]
    else: c0,c1=r.uniform(0,255,(2,3))*r.uniform(.1,1); t=(yy/S)[...,None]; im[:]=np.round((c0*(1-t)+c1*t)/12)*12
    if r.random()<.35: im*=r.uniform(.2,.7)
    return im
def make(r,D):
    im=scene(r,D); M=np.zeros((S,S),np.float32)
    for _ in range(r.integers(0,2)): decoy(r,im)
    for _ in range(r.integers(0,4)): paste(r,im,M,getspr(r,N_,80),False)
    for _ in range(r.choice([0,1,2,3],p=[.38,.34,.18,.1])):
        if r.random()<.55: paste(r,im,M,getspr(r,P_,70),True); continue
        f=[flame,flame,flame,ball,boom,bolt,bolt,beam,spark][r.integers(9)]; k=r.random(); hot=(f in(flame,boom) and k<.88) or k<.5
        fl=r.random()<.35 and f is not bolt; P=np.array(FLAT[r.integers(len(FLAT))],np.float32)+r.normal(0,12,3) if fl else pal(r,FIRE if hot else BLUE if k<.85 else ODD)
        v,m=f(r); m=m.astype(bool)
        if m.sum()<6: continue
        if fl and r.random()<.3: v=np.where(v>.8,.1,v)   # some artists draw a dark heart
        if r.random()<(.55 if fl else .15): e=(cv2.dilate(m.astype(np.uint8),np.ones((3,3)))>0)&~m; im[e]=r.uniform(0,50); M[e]=0
        im[m]=paint(r,v,P.clip(0,255),len(P) if fl else None)[m]; M[m]=1
    if r.random()<.3: paste(r,im,M,getspr(r,N_,60),False)
    im=im.clip(0,255)
    if r.random()<.25: im=np.round(im/17)*17
    return im.astype(np.uint8),M
if __name__=='__main__':
    r=np.random.default_rng(int(sys.argv[1])); n=int(sys.argv[2]); D=[np.load(f'v2/{f}/L.npy',mmap_mode='r') for f in('a','c','d','ta')]+[np.load(f'v6/{f}/I.npy',mmap_mode='r') for f in 'ab']; X=np.zeros((n,S,S,3),np.uint8);Y=np.zeros((n,S,S),np.uint8)
    for i in range(n): X[i],m=make(r,D); Y[i]=m*255
    np.save(f'v8/X{sys.argv[1]}.npy',X); np.save(f'v8/Y{sys.argv[1]}.npy',Y)
    if sys.argv[1]=='9': cv2.imwrite('/tmp/s/gg.png',np.vstack([np.hstack([np.hstack([X[i*7+j][...,::-1],np.repeat(Y[i*7+j][...,None],3,2)]) for j in range(7)]) for i in range(5)]))
