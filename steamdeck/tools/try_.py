import cv2,numpy as np,sys; from runfx import run
def screen(n,interp=0,W=1280,H=800,ar=4/3):
    a=cv2.imread(f'/tmp/s/N_{n}.png'); h,w=a.shape[:2]; rh=H; rw=int(round(H*ar)); x=(W-rw)//2; s=np.zeros((H,W,3),np.uint8); s[:, x:x+rw]=cv2.resize(a,(rw,rh),interpolation=interp); return s,(w,h),(x,0,rw,rh)
def go(n,out,px=1,opt={},**k):
    s,(w,h),r=screen(n,**k); o=dict(SG_PIXEL=px,SG_GRAD=1,SG_SHADE=1,SG_INK=1,SG_NOISE=1-px,SG_SCAN=0,SG_W=w,SG_H=h,SG_FIT=0)|opt
    open('t/_.fx','w').write(''.join(f'#define {a} {b}\n' for a,b in o.items())+'#include "SpriteGlass.fxh"\n'); f=run('t/_.fx',s); cv2.imwrite(out,f); return s,f
if __name__=='__main__': go(sys.argv[1],sys.argv[2],int(sys.argv[3]))
