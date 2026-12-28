import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
C=24; DIL=[1,2,4,8,1,2,4,8,2,1]
class GNet(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,1,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return s.t(p(F.relu(f),1))*4
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(2); torch.manual_seed(0); rng=np.random.default_rng(0); D=[[np.load(f'v8/{k}{f}.npy',mmap_mode='r') for k in 'XY'] for f in '12']
    net=GNet(); net.load_state_dict(torch.load('v8/glow.pt')); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=3e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        d=D[rng.integers(2)]; i=np.sort(rng.integers(len(d[0]),size=6)); x,y=d[0][i],d[1][i]
        if rng.random()<.5: x,y=x[:,:,::-1],y[:,:,::-1]
        x=torch.from_numpy(x.copy()).permute(0,3,1,2).float()/255; m=torch.from_numpy(y.copy())[:,None].float()/255; k=net(x); s=torch.sigmoid(k)
        q=F.binary_cross_entropy_with_logits(k,m)+.4*(1-(2*(s*m).sum()+1)/((s+m).sum()+1)); opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
        if it%200==0: print(it,round(avg,4),round(p,3),flush=True); torch.save(net.state_dict(),'v8/glow.pt')
    torch.save(net.state_dict(),'v8/glow.pt'); print('done')
