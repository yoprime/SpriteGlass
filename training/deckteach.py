# The big Illustrated / Digitised pipelines, run once over thousands of crops for the small Deck networks to copy
import sys,os; mode=sys.argv[1]; n=int(sys.argv[2]); sys.argv=['x']; os.chdir('/home/claude/dl/sr'); sys.path.insert(0,'/home/claude/dl/sr')
from mixr import *
os.chdir('/home/claude/train'); sys.path.insert(0,'/home/claude/train'); import deckstu as S, trainres as tr, torch.nn.functional as F
torch.set_num_threads(2); _,Tn=S.nets(); big=net(torch.load('/home/claude/dl/sr/realesr-animevideov3.pth') if 0 else P('/home/claude/dl/sr/realesr-animevideov3.pth')) if mode=='art' else net(blend(L,R,.5)); res=tr.RNet(); res.load_state_dict(torch.load('v6/res.pt'))
Y=torch.tensor([[.299,.587,.114],[-.1687,-.3313,.5],[.5,-.4187,-.0813]]); Yi=torch.linalg.inv(Y); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(((x-a)/(b-a)).clamp(0,1))
def tidyart(x,amt):
    q=torch.einsum('ij,bjhw->bihw',Y,x); H,W=x.shape[2:]
    for _ in range(2):
        p=F.pad(q,(5,)*4,'replicate'); g=F.avg_pool2d(F.pad(q[:,:1],(4,)*4,'replicate'),9,1); area=1-ss(.27,.38,g); sl=wl=sc=wc=0
        for dy in range(-5,6):
            for dx in range(-5,6):
                r=dx*dx+dy*dy
                if r>27: continue
                b=p[...,5+dy:5+dy+H,5+dx:5+dx+W]; l=(b[:,:1]-q[:,:1]).abs(); c=(b[:,1:]-q[:,1:]).abs().sum(1,True); D=amt*1.4*area*(1-ss(.24,.40,torch.maximum(b[:,:1],q[:,:1])))*ss(.09,.15,torch.minimum(b[:,:1],q[:,:1]))
                k=torch.exp(-r/(3.6+D*14)-(l/(.03*amt+D*.05+1e-4))**2-(c/(.05*amt+D*.09+1e-4))**2); sl=sl+b[:,:1]*k;wl=wl+k; k=torch.exp(-r/16.-(l/(.055*amt+D*.05+1e-4))**2-(c/(.085*amt+D*.08+1e-4))**2); sc=sc+b[:,1:]*k;wc=wc+k
        q=torch.cat([sl/wl,sc/wc],1)
    return torch.einsum('ij,bjhw->bihw',Yi,q).clamp(0,1)
def clean(x,amt):
    H,W=x.shape[2:]
    for _ in range(2):
        p=F.pad(x,(3,)*4,'replicate'); s=w=0
        for dy in range(-3,4):
            for dx in range(-3,4):
                if dx*dx+dy*dy>12: continue
                b=p[...,3+dy:3+dy+H,3+dx:3+dx+W]; e=(b-x).abs().sum(1,True); k=torch.exp(-(dx*dx+dy*dy)/4.5-e*e/(.006*amt+1e-5)); s=s+b*k;w=w+k
        x=s/w
    return x
gk=torch.exp(-torch.arange(-3,4)**2/5.12); gk/=gk.sum()
def teach(x):
    base=tidyart(x,1.) if mode=='art' else clean(res(x)[0].clamp(0,1),.315); h=big(base).clamp(0,1); d=base-F.avg_pool2d(h,4); b,c,H,W=d.shape
    d=F.conv2d(F.conv2d(F.pad(d,(3,)*4,'replicate').reshape(b*c,1,H+6,W+6),gk.view(1,1,1,-1)),gk.view(1,1,-1,1)).view(b,c,H,W); o=(h+F.interpolate(d,scale_factor=4,mode='bilinear')).clamp(0,1)
    e=S.epx(S.epx(x)); g=S.g5; e=F.conv2d(F.conv2d(F.pad(e,(2,)*4,'replicate').reshape(b*c,1,H*4+4,W*4+4),g.view(1,1,1,-1)),g.view(1,1,-1,1)).view(b,c,H*4,W*4); l=Tn(x)
    m=F.pad(l,(1,)*4,'replicate'); m=(m[...,1:-1,1:-1]*2+m[...,1:-1,2:]+m[...,1:-1,:-2]+m[...,2:,1:-1]+m[...,:-2,1:-1])/6; z=F.max_pool2d(F.avg_pool2d(l,4),(9,19),1,(4,9)); m=ss(-1.6,.2,m)*F.interpolate(ss(2.2,3.,z),scale_factor=4); return o+(e-o)*m
if __name__=='__main__':
    r=np.random.default_rng(5); D=[np.load(f'v2/{f}/L.npy',mmap_mode='r') for f in('a','c','d','ta','tb')]; V=np.load('v9/X1.npy',mmap_mode='r'); I=[np.load(f'v6/{f}/I.npy',mmap_mode='r') for f in 'ab']; G=[]
    if mode=='photo':
        import glob
        for f in sorted(glob.glob('/home/claude/dl/kodak/*/*.png')): a=cv2.imread(f)[...,::-1]; G+=[cv2.resize(a,None,fx=k,fy=k,interpolation=cv2.INTER_AREA) for k in(.5,.35,.25,.18)]
    def crop(a): y,x=r.integers(0,a.shape[0]-63),r.integers(0,a.shape[1]-63); return a[y:y+64,x:x+64]
    def one():
        u=r.random()
        if mode=='art': a=V[r.integers(len(V))] if u<.55 else D[r.choice([0,1,2,3,4],p=[.25,.25,.25,.15,.1])][r.integers(4000)]
        else: a=I[r.integers(2)][r.integers(7000)] if u<.4 else V[r.integers(len(V))] if u<.65 else D[3+r.integers(2)][r.integers(4000)] if u<.75 else G[r.integers(len(G))]; 
        a=crop(a).copy()
        if mode=='photo' and u>=.75: st=255/(r.choice([16,32,32,64])-1); a=np.round(a/st)*st
        if r.random()<.3: a=a[...,r.permutation(3)]
        return a.astype(np.uint8)
    X,O=[],[]
    with torch.no_grad():
        for i in range(n//8):
            b=np.stack([one() for _ in range(8)]); X.append(b); O.append((teach(torch.from_numpy(b).permute(0,3,1,2).float()/255).clamp(0,1)*255).round().byte().permute(0,2,3,1).numpy())
            if i%50==0: print(i,flush=True)
    np.save(f'/home/claude/deck/net/X_{mode}.npy',np.concatenate(X)); np.save(f'/home/claude/deck/net/Y_{mode}.npy',np.concatenate(O)); cv2.imwrite('/tmp/s/dt.png',np.vstack([np.hstack([cv2.resize(X[i][j],(256,256),interpolation=0) for j in range(6)]) if k==0 else np.hstack([O[i][j] for j in range(6)]) for i in range(2) for k in(0,1)])[...,::-1])
