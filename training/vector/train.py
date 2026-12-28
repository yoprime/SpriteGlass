import torch,numpy as np,sys,time,os; from net import *
C=int(sys.argv[1]);T=float(sys.argv[2])*60;out=sys.argv[3];init=sys.argv[4] if len(sys.argv)>4 else None; torch.set_num_threads(2); rng=np.random.default_rng(3)
D=[(np.load(f+'_L.npy',mmap_mode='r'),np.load(f+'_H.npy',mmap_mode='r')) for f in 'ab']; U=[(np.load(f+'_L.npy',mmap_mode='r'),np.load(f+'_H.npy',mmap_mode='r')) for f in 'cd']; O=[tuple(np.load(f'../train/v2/{d}/{k}.npy',mmap_mode='r') for k in 'LH') for d in 'cd']
def one(B=48):
    r=rng.random(); L,H=(D if r<.4 else U if r<.76 else O)[rng.integers(2)]; i=rng.integers(len(L)); y,x=rng.integers(0,64-B+1,2); a,b=L[i][y:y+B,x:x+B],H[i][y*4:(y+B)*4,x*4:(x+B)*4]
    if rng.random()<.5:a,b=a[::-1],b[::-1]
    if rng.random()<.5:a,b=a[:,::-1],b[:,::-1]
    if rng.random()<.5:a,b=a.transpose(1,0,2),b.transpose(1,0,2)
    p=rng.permutation(3); return a[...,p],b[...,p]
net=Net(C) if C>16 else Net(C,(1,1,2,1,4,1,1)); 
if init: net.load_state_dict(torch.load(init))
opt=torch.optim.Adam(net.parameters(),2e-3); V=[torch.from_numpy(np.load(f'val_{k}.npy')).permute(0,3,1,2).float()/255 for k in 'LH']; e=lambda a,b:torch.sqrt((a-b)**2+1e-5).mean(); gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]; t0=time.time(); it=0; avg=0; last=0
while (p:=(time.time()-t0)/T)<1:
    for g in opt.param_groups: g['lr']=(1.2e-3 if init else 2.5e-3)*min(1,(it+1)/300)*(.5*(1+np.cos(np.pi*p))+.01)
    z=[one() for _ in range(8)]; f=lambda k:torch.from_numpy(np.stack([a[k] for a in z]).copy()).permute(0,3,1,2).float()/255
    x,h=f(0),f(1); t,cl=net(x); o=mix(t,cl); q=e(o,h)+.4*(e(gx(o),gx(h))+e(gy(o),gy(h)))+.05*(cl-x).abs().mean(); opt.zero_grad(); q.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(),.5); opt.step(); it+=1; avg=.99*avg+.01*q.item() if it>1 else q.item()
    if time.time()-last>60:
        last=time.time(); torch.save(net.state_dict(),out)
        with torch.no_grad(): o=mix(*net(V[0])); print(it,round(avg,5),'val',round((o-V[1]).abs().mean().item(),5),round(p,3),flush=True)
torch.save(net.state_dict(),out); print('done')
