import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
mode,C,T,init=sys.argv[1],int(sys.argv[2]),float(sys.argv[3])*60,sys.argv[4] if len(sys.argv)>4 else None
sys.argv=['x']; import deckstu as S; S.C=C; O='/home/claude/deck/net/'; torch.set_num_threads(2); torch.manual_seed(0); rng=np.random.default_rng(0); net=S.S(); X,Y=(np.load(O+f'{k}_{mode}.npy',mmap_mode='r') for k in 'XY')
if init: # start from the line network: same shape, extra channels begin quiet
    s=torch.load(init); d=net.state_dict()
    for k,v in s.items():
        if v.shape==d[k].shape: d[k]=v; continue
        z=d[k]*.3; z[tuple(slice(0,n) for n in v.shape)]=v; d[k]=z
    net.load_state_dict(d)
opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0; gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]; e=lambda a,b:torch.sqrt((a-b)**2+1e-4).mean()
while (p:=(time.time()-t0)/T)<1:
    for g in opt.param_groups: g['lr']=3e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
    i=np.sort(rng.integers(len(X),size=6)); x,y=X[i],Y[i]; a,b=rng.integers(0,17,2); x,y=x[:,a:a+48,b:b+48],y[:,a*4:a*4+192,b*4:b*4+192]; q=rng.permutation(3) if rng.random()<.5 else [0,1,2]; x,y=x[...,q],y[...,q]
    if rng.random()<.5:x,y=x[:,:,::-1],y[:,:,::-1]
    f=lambda a:torch.from_numpy(a.copy()).permute(0,3,1,2).float()/255
    o,h=net(f(x)),f(y); q=e(o,h)+.5*(e(gx(o),gx(h))+e(gy(o),gy(h))); opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
    if it%500==0: print(mode,it,round(avg,5),round(p,3),flush=True); torch.save(net.state_dict(),O+mode+'.pt')
torch.save(net.state_dict(),O+mode+'.pt'); print(mode,'done',it,round(avg,5),flush=True)
