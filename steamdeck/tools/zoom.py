import cv2,numpy as np,cfg,sys; from runfx import run
SRC={'ryu':'/mnt/user-data/uploads/bcc42a25-image.png'}
def shot(n,W=1920,H=1200):
    a=cv2.imread(SRC.get(n,f'/tmp/s/N_{n}.png')); rw=round(H*4/3); s=np.zeros((H,W,3),'uint8'); x=(W-rw)//2; s[:,x:x+rw]=cv2.resize(a,(rw,H),interpolation=0); return s,a.shape[1],a.shape[0]
def go(n,**o):
    s,w,h=shot(n); cfg.write(f't/z.fx',SG_W=w,SG_H=h,**o); return s,run('t/z.fx',s)
if __name__=='__main__':
    R=[]
    for n,(x,y) in (('ryu',(330,560)),('ryu',(1100,560)),('sm',(960,480))):
        s,p=go(n) if not R or n!=ln else (s,p); 
        if not R or n!=ln: a=go(n,SG_STYLE=1)[1]
        ln=n; R.append(np.hstack([i[y:y+440,x:x+640] for i in (s,p,a)]))
    cv2.imwrite('/tmp/s/zoom.png',np.vstack(R))
