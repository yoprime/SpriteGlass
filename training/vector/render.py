import torch,numpy as np,cv2,sys; from net import *
SRC={'ryu':'/mnt/user-data/uploads/bcc42a25-image.png'}
def load(n): return cv2.imread(SRC.get(n,f'/tmp/s/N_{n}.png'))[...,::-1].copy()
def infer(net,a):
    x=torch.from_numpy(a).permute(2,0,1)[None].float()/255
    with torch.no_grad(): t,cl=net(x)
    H,W=a.shape[:2]; P=t.view(16,9,H,W).softmax(1); G=torch.zeros(9,H*4,W*4)
    for i in range(4):
        for j in range(4): G[:,i::4,j::4]=P[i*4+j]
    return G.numpy(),cl[0].permute(1,2,0).numpy()
def draw(G,cl,box,OW,OH,tol=.10,sharp=9.,blend=0.):
    """box: x,y,w,h of the output to draw, in screen pixels; OW,OH: size of the whole game picture on screen"""
    H,W=cl.shape[:2]; X,Y,w,h=box; ux=(np.arange(X,X+w)+.5)/OW*W*4-.5; uy=(np.arange(Y,Y+h)+.5)/OH*H*4-.5; jx,jy=np.meshgrid(ux,uy); bx,by=np.floor(jx).astype(int),np.floor(jy).astype(int); fx,fy=jx-bx,jy-by
    x0=np.floor(bx/4).astype(int)-1; y0=np.floor(by/4).astype(int)-1; M=np.zeros((16,h,w),np.float32)
    for dy in (0,1):
        for dx in (0,1):
            sx,sy=np.clip(bx+dx,0,W*4-1),np.clip(by+dy,0,H*4-1); wt=(fx if dx else 1-fx)*(fy if dy else 1-fy); lx,ly=sx//4-1-x0,sy//4-1-y0
            for k in range(9):
                i=(ly+k//3)*4+lx+k%3; ok=(i>=0)&(i<16); np.put_along_axis(M,np.clip(i,0,15)[None],np.take_along_axis(M,np.clip(i,0,15)[None],0)+(wt*G[k,sy,sx]*ok)[None],0)
    C=np.stack([cl[np.clip(y0+i//4,0,H-1),np.clip(x0+i%4,0,W-1)] for i in range(16)])
    gx,gy=(jx+.5)/4-.5-x0,(jy+.5)/4-.5-y0; g=np.stack([np.exp(-((gx-i%4)**2+(gy-i//4)**2)/(2*.62**2)) for i in range(16)])   # smooth weight of each game pixel here
    q=np.zeros((h,w,3)); sw=np.zeros((h,w)); S=np.stack([(M*np.exp(-((C-C[i])**2).sum(-1)/tol**2)).sum(0) for i in range(16)]); w_=M*np.exp(sharp*(S-(S*(M>.01)).max(0)))
    for i in range(16):
        if blend<=0: q+=w_[i][...,None]*C[i]
        else: k=g*np.exp(-((C-C[i])**2).sum(-1)/blend**2); q+=w_[i][...,None]*(k[...,None]*C).sum(0)/k.sum(0)[...,None]
    return (q/(w_.sum(0)[...,None]+1e-9)).clip(0,1)
if __name__=='__main__':
    ck=sys.argv[1]; sd=torch.load(ck); C=sd['h.weight'].shape[0]; net=Net(C) if C>16 else Net(C,(1,1,2,1,4,1,1)); net.load_state_dict(sd); R=[]
    for n,(x,y) in (('ryu',(170,560)),('ryu',(940,560)),('sm',(800,480)),('sf2',(200,520))):
        a=load(n); G,cl=infer(net,a); b=(x,y,640,440); near=cv2.resize(a,(1600,1200),interpolation=0)[y:y+440,x:x+640]; R.append(np.hstack([near]+[(draw(G,cl,b,1600,1200,.12,s,t)*255).astype('uint8') for t,s in ((.12,9.),(.25,9.))]))
    cv2.imwrite(sys.argv[2],np.vstack(R)[...,::-1])
