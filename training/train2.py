import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
T=float((sys.argv+["1"])[1])*60; torch.set_num_threads(2); torch.manual_seed(1); rng=np.random.default_rng(1)
C,K=24,4; DIL=[1,1,2,1,1,4,8,1,1,4,2,1,1]
class Net(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,3*K*K,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate')
        f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return F.pixel_shuffle(s.t(p(F.relu(f),1))+x.repeat_interleave(K*K,1),K)
if __name__=='__main__':
    D=[]
    for f in ('v2/a.npz','v2/b.npz'):
        D.append(tuple(np.load(f[:-4]+'/'+k+'.npy',mmap_mode='r') for k in 'LH')) 
    def one():
        L,H=D[rng.integers(2)]; i=rng.integers(len(L)); a,b=L[i],H[i]
        if rng.random()<.5:a,b=a[::-1],b[::-1]
        if rng.random()<.5:a,b=a[:,::-1],b[:,::-1]
        if rng.random()<.5:a,b=a.transpose(1,0,2),b.transpose(1,0,2)
        p=rng.permutation(3); return a[...,p],b[...,p]
    gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]
    e=lambda a,b:torch.sqrt((a-b)**2+1e-4).mean()
    loss=lambda o,h:e(o,h)+GW*(e(gx(o),gx(h))+e(gy(o),gy(h)))
    GW=.25
    net=Net(); 
    o=torch.load('pixel.pt'); sd=net.state_dict(); j=0
    for i,d in enumerate(DIL):   # keep the good network's layers; new long-range ones start as no-ops
        if d==1: sd[f'b.{i}.weight'],sd[f'b.{i}.bias']=o[f'b.{j}.weight'],o[f'b.{j}.bias']; j+=1
        else: sd[f'b.{i}.weight']=sd[f'b.{i}.weight']*.02; sd[f'b.{i}.bias']*=0
    for k in ('h','t'): sd[k+'.weight'],sd[k+'.bias']=o[k+'.weight'],o[k+'.bias']
    assert j==8; net.load_state_dict(sd); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=1.2e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        z=[one() for _ in range(6)]; f=lambda k:torch.from_numpy(np.stack([a[k] for a in z]).copy()).permute(0,3,1,2).float()/255
        o=net(f(0)); q=loss(o,f(1)); opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
        if it%200==0: print(it,round(avg,5),round(p,3),flush=True); torch.save(net.state_dict(),'v2/pixel.pt')
    torch.save(net.state_dict(),'v2/pixel.pt'); print('done')
