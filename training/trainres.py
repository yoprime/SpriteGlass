import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
C=24; DIL=[1,1,2,4,8,1,2,4,8,2,1,1]
class RNet(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,4,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        o=s.t(p(F.relu(f),1)); return x+o[:,:3],o[:,3:]*4
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(int(sys.argv[2])); torch.manual_seed(0); rng=np.random.default_rng(0); D=[[np.load(f'v6/{f}/{k}.npy',mmap_mode='r') for k in 'ITF'] for f in 'ab']
    net=RNet(); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0; am=0; ch=lambda x:torch.sqrt(x*x+1e-5); gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=2.5e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        L=[[],[],[]]
        for _ in range(12):
            d=D[rng.integers(2)]; i=rng.integers(len(d[0])); fl=rng.random()<.5
            for l,a in zip(L,d): v=np.array(a[i]); l.append(v[:,::-1] if fl else v)
        x,y=[torch.from_numpy(np.stack(l).copy()).permute(0,3,1,2).float()/255 for l in L[:2]]; m=torch.from_numpy(np.stack(L[2]).copy())[:,None].float()/255
        o,k=net(x); s=torch.sigmoid(k); a=ch(o-y).mean()+.8*(ch(gx(o)-gx(y)).mean()+ch(gy(o)-gy(y)).mean())+.5*ch(F.avg_pool2d(o-y,4)).mean()
        b=F.binary_cross_entropy_with_logits(k,m)+.5*(1-(2*(s*m).sum()+1)/((s+m).sum()+1)); q=a+.05*b
        opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*a.item() if it>1 else a.item(); am=.99*am+.01*b.item() if it>1 else b.item()
        if it%200==0: print(it,round(avg,5),round(am,4),round(p,3),flush=True); torch.save(net.state_dict(),'v6/res.pt')
    torch.save(net.state_dict(),'v6/res.pt'); print('done')
