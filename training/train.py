import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,cv2,glob,sys,time,json
mode=sys.argv[1]; T=float(sys.argv[2])*60; torch.set_num_threads(1); torch.manual_seed(0); rng=np.random.default_rng(0)
C,D,K=24,8,4
class Net(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3,padding=1); s.b=nn.ModuleList(nn.Conv2d(C,C,3,padding=1) for _ in range(D)); s.t=nn.Conv2d(C,3*K*K,3,padding=1)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        f=s.h(F.pad(x-.5,(1,)*4,'replicate')[:,:,1:-1,1:-1])
        for m in s.b: f=f+m(F.relu(f))
        return F.pixel_shuffle(s.t(F.relu(f))+x.repeat_interleave(K*K,1),K)
def aug(a,b):
    if rng.random()<.5:a,b=a[::-1],b[::-1]
    if rng.random()<.5:a,b=a[:,::-1],b[:,::-1]
    if rng.random()<.5:a,b=a.transpose(1,0,2),b.transpose(1,0,2)
    p=rng.permutation(3); return a[...,p],b[...,p]
if mode=='pixel':
    ds=[np.load(f) for f in ('pa.npz','pb.npz','pc.npz','pd.npz')]; H=np.concatenate([d['H'] for d in ds]); L=np.concatenate([d['L'] for d in ds]); P=48
    def one():
        i=rng.integers(len(H)); return aug(L[i].astype(np.float32),H[i].astype(np.float32))
else:
    P=48; fs=sorted(glob.glob('../dl/kodak/*/*.png')); I=[]
    for f in fs:
        a=cv2.imread(f)[...,::-1]; I+= [a, cv2.resize(a,None,fx=.7,fy=.7,interpolation=cv2.INTER_AREA)]
    B=np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]])/16-.47
    def one():
        a=I[rng.integers(len(I))]; s=P*K; y=rng.integers(a.shape[0]-s+1); x=rng.integers(a.shape[1]-s+1); h=a[y:y+s,x:x+s].astype(np.float32)
        q=rng.random()
        l=h[1::K,1::K] if q<.12 else cv2.resize(h,(P,P),interpolation=cv2.INTER_AREA if q<.7 else cv2.INTER_LINEAR)
        # hard cut-out edge: sprite pasted on another background, aliased in LR, smooth in HR
        if rng.random()<.5:
            b=I[rng.integers(len(I))]; y=rng.integers(b.shape[0]-s+1); x=rng.integers(b.shape[1]-s+1); g=b[y:y+s,x:x+s].astype(np.float32); gl=cv2.resize(g,(P,P),interpolation=cv2.INTER_AREA)
            n=rng.integers(5,10); t=np.sort(rng.random(n))*6.283; R=rng.uniform(30,90,n); c=rng.uniform(50,s-50,2)
            m=np.zeros((s*2,s*2),np.uint8); cv2.fillPoly(m,[np.int32(np.c_[c[0]+np.cos(t)*R,c[1]+np.sin(t)*R]*2)],255); m=cv2.GaussianBlur(m,(0,0),14); m=((m>127)*255).astype(np.uint8)
            M=cv2.resize(m,(s,s),interpolation=cv2.INTER_AREA)[...,None]/255.; h=h*M+g*(1-M); l=np.where(M[2::K,2::K]>.5,l,gl)
        st=255/(rng.choice([16,32,32,64])-1); d=np.tile(B,(P//4,P//4))[...,None]*st if rng.random()<.15 else 0
        l=np.clip(np.round((l+d)/st)*st,0,255); return aug(l.astype(np.float32),h.astype(np.float32))
net=Net(); best=2e-3; opt=torch.optim.Adam(net.parameters(),best); t0=time.time(); it=0; avg=0
def batch(n):
    z=[one() for _ in range(n)]; f=lambda k:torch.from_numpy(np.stack([a[k] for a in z]).copy()).permute(0,3,1,2)/255
    return f(0),f(1)
rng_state=None
gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]
def loss(o,h):
    e=lambda a,b:torch.sqrt((a-b)**2+1e-5).mean(); return e(o,h)+.6*(e(gx(o),gx(h))+e(gy(o),gy(h)))
while (p:=(time.time()-t0)/T)<1:
    for g in opt.param_groups: g['lr']=2e-3*(min(1,(it+1)/200))*(.5*(1+np.cos(np.pi*p))+.01)
    l,h=batch(8); o=net(l); q=loss(o,h); opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
    if it%200==0: print(it,round(avg,5),round(p,2),flush=True); torch.save(net.state_dict(),mode+'.pt')
torch.save(net.state_dict(),mode+'.pt')
