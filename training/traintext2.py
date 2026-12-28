import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
import train2 as t2
C,K=24,4
DIL=[1,2,4,8,1,2,4,8,1,1]
class TNet(nn.Module):
    def __init__(s): super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,24,3)
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return F.pixel_shuffle(s.t(p(F.relu(f),1))[:,:16],K)
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(int(sys.argv[2])); rng=np.random.default_rng(3); D=[]
    for f in ('v2/ta.npz','v2/tb.npz'): D.append(tuple(np.load(f[:-4]+'/'+k+'.npy',mmap_mode='r') for k in 'LM'))
    net=TNet(); o=torch.load('v2/text_b.pt'); net.load_state_dict(o); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0
    gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]; ab=lambda a:torch.sqrt(a*a+1e-5)
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=1.5e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        l,m=[],[]
        for _ in range(8):
            L,M=D[rng.integers(2)]; i=rng.integers(len(L)); q=rng.permutation(3); f=rng.random()<.0; l.append(L[i][...,q]);m.append(M[i])
        l=torch.from_numpy(np.stack(l)).permute(0,3,1,2).float()/255; m=torch.from_numpy(np.stack(m))[:,None].float()/255; a=net(l)
        q=F.binary_cross_entropy_with_logits(a,m,weight=1+m); s_=torch.sigmoid(a); q=q+.3*(1-(2*(s_*m).sum()+1)/((s_+m).sum()+1))
        opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
        if it%200==0: print(it,round(avg,5),round(p,3),flush=True); torch.save(net.state_dict(),'v2/text.pt')
    torch.save(net.state_dict(),'v2/text.pt'); print('done')
