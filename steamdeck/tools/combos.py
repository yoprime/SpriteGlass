# Every settings combination must compile to valid code: a compiler crash here would be a display crash on the Deck
import itertools,subprocess,sys; bad=n=0
for px,fit,g,sh,i,no,sc,ck,(w,h),(W,H) in itertools.product((0,1),range(5),(0,1),(0,1),(0,1),(0,1),(0,1),(0,1),((256,224),(160,144)),((1280,800),(1920,1080))):
    if ck and (g or sh or i or no or sc): continue
    if px and no or not px and (g or sh or i): continue
    if (w,W)==(160,1920): continue
    if (fit or w==160 or W==1920) and not (g==sh==i and no==sc): continue
    open('t/c.fx','w').write(f'#define SG_PIXEL {px}\n#define SG_W {w}\n#define SG_H {h}\n#define SG_FIT {fit}\n#define SG_GRAD {g}\n#define SG_SHADE {sh}\n#define SG_INK {i}\n#define SG_NOISE {no}\n#define SG_SCAN {sc}\n#define SG_CHECK {ck}\n#include "SpriteGlass.fxh"\n')
    a=subprocess.run(['./fxc','t/c.fx','/tmp/c',str(W),str(H)],capture_output=True,text=True); b=subprocess.run(['spirv-val','--target-env','vulkan1.2','/tmp/c.spv'],capture_output=True); n+=1
    if a.returncode or b.returncode or a.stderr: bad+=1; print(px,fit,g,sh,i,no,sc,ck,a.returncode,b.returncode,a.stderr[:200])
print('combinations',n,'bad',bad)
