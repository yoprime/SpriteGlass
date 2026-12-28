import torch,torch.nn as nn,torch.nn.functional as F
K=4
class Net(nn.Module):
    """For each of 4x4 spots in a game pixel: which of the 9 pixels around it does this spot belong to? Plus a small colour clean-up (for dithering)."""
    def __init__(s,C=32,D=(1,1,2,1,4,1,2,1,1,1)):
        super().__init__(); s.C,s.D=C,D; s.h=nn.Conv2d(3,C,3); s.b=nn.ModuleList(nn.Conv2d(C,C,3,dilation=d) for d in D); s.t=nn.Conv2d(C,9*K*K,1); s.r=nn.Conv2d(C,3,1)
        for m in s.b: m.weight.data*=.5
        s.t.weight.data*=.1; s.r.weight.data*=0; s.r.bias.data*=0
        c=torch.arange(K).float()/K+.5/K-.5; g=torch.tensor([-1.,0,1]); d2=(c[:,None,None,None]-g[None,None,:,None])**2+(c[None,:,None,None]-g[None,None,None])**2; s.t.bias.data=(-6*d2).reshape(-1)
    def forward(s,x):
        p=lambda a,d:F.pad(a,(d,)*4,'replicate'); f=s.h(p(x-.5,1))
        for m,d in zip(s.b,s.D): f=f+m(p(F.relu(f),d))
        f=F.relu(f); return s.t(f),(x+s.r(f)*.2)
def cand(cl): B,_,H,W=cl.shape; return F.unfold(F.pad(cl,(1,)*4,'replicate'),3).view(B,3,9,H,W)
def mix(t,cl):
    B,_,H,W=t.shape; P=t.view(B,K*K,9,H,W).softmax(2); return F.pixel_shuffle(torch.einsum('bkihw,bcihw->bckhw',P,cand(cl)).reshape(B,3*K*K,H,W),K)
