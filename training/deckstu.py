# Small one-shot network for the Deck: learns the big line network + contour clean-up + lettering in one go
import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time,os
import train2 as t2, traintext2 as tt2
C,K=16,4; DIL=[1,2,1,4,1,2,1,1]; OUT='/home/claude/deck/net/'
class S(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,48,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return F.pixel_shuffle(s.t(p(F.relu(f),1))+x.repeat_interleave(16,1),K)
def epx(x):
    P=F.pad(x,(1,)*4,'replicate'); c=x;u=P[...,:-2,1:-1];d=P[...,2:,1:-1];l=P[...,1:-1,:-2];r=P[...,1:-1,2:]; eq=lambda a,b:((a-b).abs().amax(1,True)<.157)
    ok=~eq(u,d)&~eq(l,r); o=x.repeat_interleave(2,2).repeat_interleave(2,3).clone()
    for i,(a,A) in enumerate(((u,0),(d,1))):
        for j,(b,B) in enumerate(((l,0),(r,1))): g=P[...,2*A:P.shape[2]-2+2*A,2*B:P.shape[3]-2+2*B]; o[...,A::2,B::2]=torch.where(ok&eq(a,b)&~eq(g,b),b,c)
    return o
L_=torch.tensor([.299,.587,.114]).view(1,3,1,1); k=torch.exp(-(torch.arange(-3,4)*1.3)**2/5.12)
g1=torch.zeros(11)
for i in range(7):
    q=(i-3)*1.3+5; a=int(np.floor(q)); g1[a]+=k[i]*(a+1-q); g1[a+1]+=k[i]*(q-a) if a<10 else 0
g1/=g1.sum()
def snap(a):
    y=(a*L_).sum(1,True); s=F.conv2d(F.conv2d(F.pad(y,(5,)*4,'replicate'),g1.view(1,1,1,-1)),g1.view(1,1,-1,1)); lo=hi=a;l=h=y; P=F.pad(a,(3,)*4,'replicate')
    H,W=a.shape[2:]
    for dx,dy in((3,0),(-3,0),(0,3),(0,-3),(2,2),(2,-2),(-2,2),(-2,-2)):
        q=P[...,3+dy:3+dy+H,3+dx:3+dx+W]; v=(q*L_).sum(1,True); lo=torch.where(v<l,q,lo); l=torch.minimum(l,v); hi=torch.where(v>h,q,hi); h=torch.maximum(h,v)
    t=((((s-l)/(h-l).clamp_min(1e-3)).clamp(0,1)-.5)*2.6+.5).clamp(0,1); return a+(lo+(hi-lo)*t-a)*((h-l-.04)/.08).clamp(0,1)
g5=torch.tensor([.05,.245,.41,.245,.05])
def teach(x,P,Tn):
    o=snap(P(x).clamp(0,1)); e=epx(epx(x)); b,c,H,W=e.shape; e=F.conv2d(F.conv2d(F.pad(e,(2,)*4,'replicate').reshape(b*c,1,H+4,W+4),g5.view(1,1,1,-1)),g5.view(1,1,-1,1)).view(b,c,H,W)
    m=Tn(x); m=F.pad(m,(1,)*4,'replicate'); m=(m[...,1:-1,1:-1]*2+m[...,1:-1,2:]+m[...,1:-1,:-2]+m[...,2:,1:-1]+m[...,:-2,1:-1])/6; m=((m+1.6)/1.8).clamp(0,1); m=m*m*(3-2*m); return o+(e-o)*m
def nets():
    P=t2.Net(); P.load_state_dict(torch.load('v2/pixel.pt')); Tn=tt2.TNet(); Tn.load_state_dict(torch.load('v2/text.pt')); return P.eval(),Tn.eval()
if __name__=='__main__':
    torch.set_num_threads(2); rng=np.random.default_rng(1); B=6
    if not os.path.exists(OUT+'X.npy'):
        P,Tn=nets(); D=[np.load(f'v2/{f}/L.npy',mmap_mode='r') for f in('a','c','d','ta','tb')]; print([d.shape for d in D],flush=True); X,Y=[],[]; z=min(48,*[d.shape[1] for d in D])
        with torch.no_grad():
            for n in range(1500):
                d=D[[0,1,2,1,2,3,4,0][n%8]]; b=d[np.sort(rng.integers(len(d),size=8))][:,:z,:z]; b=b[...,rng.permutation(3)] if n%2 else b
                x=torch.from_numpy(b.copy()).permute(0,3,1,2).float()/255; X.append(b); Y.append((teach(x,P,Tn).clamp(0,1)*255).round().byte().permute(0,2,3,1).numpy())
                if n%300==0: print('teach',n,flush=True)
        np.save(OUT+'X.npy',np.concatenate(X)); np.save(OUT+'Y.npy',np.concatenate(Y)); del X,Y
    X,Y=(np.load(OUT+f+'.npy',mmap_mode='r') for f in'XY'); T=float(sys.argv[1])*60; net=S()
    if len(sys.argv)>2: net.load_state_dict(torch.load(sys.argv[2]))
    opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0; gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]; e=lambda a,b:torch.sqrt((a-b)**2+1e-4).mean()
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=3e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        i=np.sort(rng.integers(len(X),size=B)); x,y=X[i],Y[i]; q=rng.permutation(3); x,y=x[...,q],y[...,q]
        if rng.random()<.5:x,y=x[:,:,::-1],y[:,:,::-1]
        if rng.random()<.5:x,y=x[:,::-1],y[:,::-1]
        f=lambda a:torch.from_numpy(a.copy()).permute(0,3,1,2).float()/255
        o,h=net(f(x)),f(y); q=e(o,h)+.35*(e(gx(o),gx(h))+e(gy(o),gy(h))); opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
        if it%500==0: print(it,round(avg,5),round(p,3),flush=True); torch.save(net.state_dict(),OUT+'stu.pt')
    torch.save(net.state_dict(),OUT+'stu.pt'); print('done',it,round(avg,5))
