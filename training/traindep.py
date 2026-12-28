import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
C=24; DIL=[1,2,4,8,16,1,2,4,8,16,4,2,1]
class ZNet(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(5,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,1,3)
        for m in s.b: m.weight.data*=.5
    def forward(s,x):   # colour + position, since "lower is usually nearer" helps
        B,_,H,W=x.shape; y=(torch.arange(H)+.5).view(1,1,H,1).expand(B,1,H,W)/H-.5; z=(torch.arange(W)+.5).view(1,1,1,W).expand(B,1,H,W)/W-.5
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(torch.cat([x-.5,y,z],1),1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return s.t(p(F.relu(f),1))+.5
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(int(sys.argv[2])); torch.manual_seed(0); rng=np.random.default_rng(0); D=[[np.load(f'v7/{f}/{k}.npy') for k in 'XD'] for f in 'ab']
    net=ZNet(); net.load_state_dict(torch.load('v7/dep0.pt')); opt=torch.optim.AdamW(net.parameters(),2e-3,weight_decay=1e-3); t0=time.time(); it=0; avg=0; gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=2.5e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        X=[];Y=[]
        for _ in range(5):
            d=D[rng.integers(2)]; i=rng.integers(len(d[0])); x,y=d[0][i].astype(np.float32)/255,d[1][i]
            if rng.random()<.5: x,y=x[:,::-1],y[:,::-1]
            x=np.clip((x*rng.uniform(.75,1.25,3)).astype(np.float32)**rng.uniform(.8,1.25),0,1)
            if rng.random()<.3: x=x[...,rng.permutation(3)]
            X.append(x);Y.append(y)
        x=torch.from_numpy(np.stack(X).astype(np.float32)).permute(0,3,1,2); y=torch.from_numpy(np.stack(Y).copy())[:,None]; o=net(x); a=(o-y).abs().mean(); q=a+1.5*((gx(o)-gx(y)).abs().mean()+(gy(o)-gy(y)).abs().mean())
        opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*a.item() if it>1 else a.item()
        if it%200==0: print(it,round(avg,4),round(p,3),flush=True); torch.save(net.state_dict(),'v7/dep.pt')
    torch.save(net.state_dict(),'v7/dep.pt'); print('done')
