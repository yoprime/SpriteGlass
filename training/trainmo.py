import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time
C=24; DIL=[1,2,4,8,1,2,4,8,1,2,4,1]
class MNet(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(8,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,8,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,a,b,t):   # native-size old and new picture, t map. returns motion to old, motion to new (native px), blend logit
        p=lambda x,d:F.pad(x,(d,)*4,'replicate'); f=s.h(p(torch.cat([a-.5,t,b-.5,1-t],1),1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        o=s.t(p(F.relu(f),1)); return o[:,:2]*8,o[:,2:4]*8,o[:,4:5]*4
def warp(im,fl):
    B,_,H,W=im.shape; k=H/fl.shape[2]; f=F.interpolate(fl,size=(H,W),mode='bilinear')*k
    y,x=torch.meshgrid(torch.arange(H)+.5,torch.arange(W)+.5,indexing='ij'); g=torch.stack([(x+f[:,0])/W*2-1,(y+f[:,1])/H*2-1],-1); return F.grid_sample(im,g,padding_mode='border',align_corners=False)
def morph(net,A,B,la,lb,t):
    m0,m1,b=net(la,lb,t); wa,wb=warp(A,m0),warp(B,m1); k=torch.sigmoid(F.interpolate(b,size=A.shape[2:],mode='bilinear')); return wa*(1-k)+wb*k,wa,wb,(m0,m1)
if __name__=='__main__':
    T=float(sys.argv[1])*60; torch.set_num_threads(2); torch.manual_seed(0); rng=np.random.default_rng(0)
    D=[{k:np.load(f'v5/{f}/{k}.npy',mmap_mode='r') for k in ('A','B','T','LA','LB','t')} for f in 'ab']
    net=MNet(); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=0; ch=lambda x:torch.sqrt(x*x+1e-5)
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=2.5e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        L=[[],[],[],[],[]]; ts=[]
        for _ in range(6):
            d=D[rng.integers(2)]; i=rng.integers(len(d['t'])); fl=rng.random()<.5; sw=rng.random()<.5; tt=float(d['t'][i]); v=[np.array(d[k][i]) for k in (('B','A','T','LB','LA') if sw else ('A','B','T','LA','LB'))]; ts.append(1-tt if sw else tt)
            for l,x in zip(L,v): l.append(x[:,::-1] if fl else x)
        A,B,G,la,lb=[torch.from_numpy(np.stack(l).copy()).permute(0,3,1,2).float()/255 for l in L]; A,B,G=[F.avg_pool2d(x,2) for x in(A,B,G)]
        t=torch.tensor(ts,dtype=torch.float32).view(-1,1,1,1).expand(-1,1,64,64)
        o,wa,wb,(m0,m1)=morph(net,A,B,la,lb,t); mv=1+4*(((A-G).abs()+(B-G).abs()).amax(1,keepdim=True)>.08)
        e=lambda x:(ch(x)*mv).mean(); gx=lambda x:x[...,1:]-x[...,:-1]; gy=lambda x:x[...,1:,:]-x[...,:-1,:]
        sm=sum(ch(gx(m)).mean()+ch(gy(m)).mean() for m in(m0,m1))
        q=e(o-G)+.35*torch.minimum(ch(wa-G),ch(wb-G)).mul(mv).mean()+.15*(e(wa-G)+e(wb-G))+.3*(ch(gx(o)-gx(G)).mean()+ch(gy(o)-gy(G)).mean())+.004*sm
        opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
        if it%200==0: print(it,round(avg,5),round(p,3),flush=True); torch.save(net.state_dict(),'v5/mo.pt')
    torch.save(net.state_dict(),'v5/mo.pt'); print('done')
