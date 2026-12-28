# Game-like scenes labelled by the big depth model; pasted characters are always brought in front of what's behind them
import sys,os,numpy as np,cv2,glob,math,onnxruntime as ort
N=int(sys.argv[1]); sd=int(sys.argv[2]); out=sys.argv[3]
src=open('genres.py').read(); src=src[:src.index('I=np.empty')].replace('n=72;','n=128;').replace('s=rng.uniform(.6,1.8);','s=rng.uniform(1.3,3.);').replace('o=rng.uniform(12,n-12,2)','o=np.array([64.,60.])+rng.normal(0,4,2)').replace('for t in (90,150,260,420)','for t in (260,)')
sys.argv=['x','0',str(sd)]; g={}; exec(src,g); rng=g['rng']; P=g['P']; TX=g['TX']; W,H=384,256
so=ort.SessionOptions(); so.intra_op_num_threads=1; S=ort.InferenceSession('/tmp/midas_small.onnx',so); nm=S.get_inputs()[0].name; mean=np.array([.485,.456,.406],np.float32); sdv=np.array([.229,.224,.225],np.float32)
def depth(im):
    x=((cv2.resize(im,(256,256),interpolation=cv2.INTER_AREA).astype(np.float32)/255-mean)/sdv).transpose(2,0,1)[None]; d=S.run(None,{nm:x})[0].squeeze(); d=cv2.resize(d,(96,64),interpolation=cv2.INTER_AREA); lo,hi=np.percentile(d,[1,99]); return np.clip((d-lo)/max(hi-lo,1e-3),0,1)
X=np.empty((N,64,96,3),np.uint8);D=np.empty((N,64,96),np.float32)
for i in range(N):
    a=P[rng.integers(len(P))]; s=max(W/a.shape[1],H/a.shape[0])*rng.uniform(1,1.5); a=cv2.resize(a,None,fx=s,fy=s); y=rng.integers(a.shape[0]-H+1) if a.shape[0]>H else 0;x=rng.integers(a.shape[1]-W+1) if a.shape[1]>W else 0; im=a[y:y+H,x:x+W].astype(np.float32)*rng.uniform(.5,1.1); M=np.zeros((H,W),np.float32)
    if im.shape[:2]!=(H,W): im=cv2.resize(im,(W,H))
    if rng.random()<.5: im=im[:,::-1]
    im=np.clip(im,0,255).copy()
    for _ in range(rng.choice([0,1,1,2,2,3])):
        if rng.random()<.75: f,m=g['figure']()
        else:
            t=TX[rng.integers(len(TX))]; q=min(128/t.shape[0],128/t.shape[1]); t=cv2.resize(t,None,fx=q,fy=q,interpolation=0); f=np.zeros((128,128,3),np.float32);m=np.zeros((128,128),bool); f[:t.shape[0],:t.shape[1]]=t[...,:3]; m[:t.shape[0],:t.shape[1]]=t[...,3]>127
        z=rng.uniform(.6,2.2); f=cv2.resize(f,None,fx=z,fy=z,interpolation=0); m=cv2.resize(m.astype(np.uint8),None,fx=z,fy=z,interpolation=0)>0; h=f.shape[0]; u=int(rng.uniform(-h*.3,H-h*.6)); v=int(rng.uniform(-h*.3,W-h*.7)); y0,x0=max(u,0),max(v,0);y1,x1=min(u+h,H),min(v+h,W); fm=m[y0-u:y1-u,x0-v:x1-v]; im[y0:y1,x0:x1][fm]=f[y0-u:y1-u,x0-v:x1-v][fm]; M[y0:y1,x0:x1][fm]=1
    u8=np.clip(im,0,255).astype(np.uint8); d=depth(u8); m=cv2.resize(M,(96,64),interpolation=cv2.INTER_AREA)
    if m.sum()>4:
        b=1-(m>.05); w=cv2.GaussianBlur(b.astype(np.float32),(0,0),5)+1e-3; bgd=cv2.GaussianBlur(d*b.astype(np.float32),(0,0),5)/w; d=d*(1-m)+m*np.maximum(d,np.minimum(bgd+.3,1.))
    if rng.random()<.35:
        for _ in range(rng.integers(1,4)): x0=int(rng.integers(0,W-80)); y0=int(rng.choice([rng.integers(0,24),rng.integers(H-40,H-14)])); cv2.rectangle(u8,(x0,y0),(x0+int(rng.integers(50,160)),y0+int(rng.integers(6,16))),tuple(int(c) for c in rng.integers(0,256,3)),-1)
    st=255/(rng.choice([8,16,32])-1); X[i]=cv2.resize(np.clip(np.round(u8/st)*st,0,255).astype(np.uint8),(96,64),interpolation=cv2.INTER_AREA); D[i]=d
os.makedirs(out,exist_ok=True); np.save(out+'/X.npy',X); np.save(out+'/D.npy',D)
