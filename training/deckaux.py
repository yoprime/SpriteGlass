# One small network that reads the scene: shade, who is a character, the game's own flat shadow, and what glows
import torch,torch.nn as nn,torch.nn.functional as F,numpy as np,sys,time,os
C=16; DIL=[1,2,4,8,16,1,2,4,8,1]; O='/home/claude/deck/net/'
class A(nn.Module):
    def __init__(s):
        super().__init__(); s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in DIL); s.t=nn.Conv2d(C,4,3)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.t.bias.data*=0
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,DIL): f=f+m(p(F.relu(f),d))
        return s.t(p(F.relu(f),1))
if __name__=='__main__':
    torch.set_num_threads(2); T=float(sys.argv[1])*60; import trainshade as ts,trainglow as tg; f=lambda a:torch.from_numpy(a.copy()).permute(0,3,1,2).float()/255
    if not os.path.exists(O+'A_X.npy'):
        s=ts.HNet(); s.load_state_dict(torch.load('v9/shade.pt')); g=tg.GNet(); g.load_state_dict(torch.load('v8/glow.pt')); X,Y=[],[]; u8=lambda t:(t.clamp(0,1)*255).round().byte().numpy()
        with torch.no_grad():
            for a in range(0,4000,10):
                x=np.load('v9/X2.npy',mmap_mode='r')[a:a+10]; y=np.load('v9/Y2.npy',mmap_mode='r')[a:a+10]; q=u8(torch.sigmoid(g(f(x)))[:,0]); X.append(x); Y.append(np.dstack([y.reshape(10*96,96,3),q.reshape(960,96)]).reshape(10,96,96,4))
            for a in range(0,3000,10):
                x=np.load('v8/X2.npy',mmap_mode='r')[a:a+10]; y=np.load('v8/Y2.npy',mmap_mode='r')[a:a+10]; o=s(f(x)); o=np.stack([u8((o[:,0]+1)*180/255),u8(torch.sigmoid(4*o[:,1])),u8(torch.sigmoid(4*o[:,2])),y],3); X.append(x);Y.append(o)
        np.save(O+'A_X.npy',np.concatenate(X)); np.save(O+'A_Y.npy',np.concatenate(Y)); print('aux data',flush=True)
    X,Y=(np.load(O+f'A_{k}.npy',mmap_mode='r') for k in 'XY'); torch.manual_seed(0); rng=np.random.default_rng(0); net=A(); opt=torch.optim.Adam(net.parameters(),2e-3); t0=time.time(); it=0; avg=am=0; ch=lambda x:torch.sqrt(x*x+1e-4); gx=lambda a:a[...,1:]-a[...,:-1]; gy=lambda a:a[...,1:,:]-a[...,:-1,:]
    while (p:=(time.time()-t0)/T)<1:
        for g in opt.param_groups: g['lr']=3e-3*min(1,(it+1)/200)*(.5*(1+np.cos(np.pi*p))+.01)
        i=np.sort(rng.integers(len(X),size=6)); x,y=f(X[i]),f(Y[i]); o=net(x); s=y[:,:1]*255/180-1; w=1+2*y[:,1:2]+4*(s.abs()>.05); a=(ch(o[:,:1]-s)*w).mean()+ch(gx(o[:,:1])-gx(s)).mean()+ch(gy(o[:,:1])-gy(s)).mean(); b=0
        for c in(1,2,3): l=o[:,c]*4;t=y[:,c];q=torch.sigmoid(l); b=b+F.binary_cross_entropy_with_logits(l,t)+.4*(1-(2*(q*t).sum()+5)/((q+t).sum()+5))
        q=a*2+b*.5; opt.zero_grad(); q.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); it+=1; avg=.99*avg+.01*a.item() if it>1 else a.item(); am=.99*am+.01*b.item() if it>1 else b.item()
        if it%500==0: print('aux',it,round(avg,4),round(am,4),round(p,3),flush=True); torch.save(net.state_dict(),O+'aux.pt')
    torch.save(net.state_dict(),O+'aux.pt'); print('aux done',flush=True)
