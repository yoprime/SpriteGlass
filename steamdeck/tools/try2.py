import cv2,cfg,sys; from runfx import run; from try_ import screen
def go(n,out,**o):
    s,(w,h),r=screen(n); cfg.write('t/_.fx',SG_W=w,SG_H=h,**o); f=run('t/_.fx',s); cv2.imwrite(out,f); return s,f
