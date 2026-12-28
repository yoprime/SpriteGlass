import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
C=24; DIL=[1,2,4,8,16,1,2,4,8,16,4,1]
class HNet(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,3,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return s.t(p(F.relu(f),1))   # shade-1, is a character (logit/4), old flat shadow (logit/4)
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(2); torch.manual_seed(0); rng=np.random.default_rng(0); D=[[np.load(f'v9/{k}{f}.npy',mmap_mode='r') for k in 'XY'] for f in '12']
    net=HNet(); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0; am=0; gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]; ch=lambda x:torch.sqrt(x*x+1e-4)
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=3e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        d=D[rng.integers(2)]; i=np.sort(rng.integers(len(d[0]),size=6)); f=lambda a:torch.from_numpy(a.copy()).permute(0,3,1,2).float()/255; x,y=f(d[0][i]),f(d[1][i]); o=net(x); s=y[:,:1]*255/180-1; w=1+2*y[:,1:2]+4*(s.abs()>.05)
        a=(ch(o[:,:1]-s)*w).mean()+ch(gx(o[:,:1])-gx(s)).mean()+ch(gy(o[:,:1])-gy(s)).mean(); b=0
        for c in(1,2): l=o[:,c]*4;t=y[:,c].round();q=torch.sigmoid(l); b=b+F.binary_cross_entropy_with_logits(l,t)+.4*(1-(2*(q*t).sum()+5)/((q+t).sum()+5))
        q=a*2+b*.5; opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*a.item() if it>1 else a.item(); am=.99*am+.01*b.item() if it>1 else b.item()
        if it%200==0: print(it,round(avg,4),round(am,4),round(p,3),flush=True); torch.save(net.state_dict(),'v9/shade.pt')
    torch.save(net.state_dict(),'v9/shade.pt'); print('done')
