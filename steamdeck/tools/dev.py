# Cost of each part of the filter on each chip, with that chip's own driver compiler. ms = cycles / (SIMDs x sustained clock)
import sys; FAM=sys.argv[1]; W,H,S,G=int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]); sys.argv=['x','x',FAM]
import cfg,cost,io,contextlib
def ms(**o):
    cfg.write('t/m.fx',**o); b=io.StringIO()
    with contextlib.redirect_stdout(b): R,L=cost.cost('t/m.fx',W,H)
    assert R and all(' r=0' in l for l in L),L[:2]
    return sum(c for c,_,_ in R)/64/S/(G*1e6),b.getvalue().strip().split('\n')[0]
off=dict(SG_FORM=0,SG_INK=0); r={}
for i,n in enumerate(('pixel','art','photo')):
    a,b=ms(SG_STYLE=i,**off)[0],ms(SG_STYLE=i,SG_W=512,SG_H=224,**off)[0]; r[n]=(round(b-a,2),round(a-(b-a),2))
B=ms(**off)[0]; S1=ms(SG_SHADOW=1,**off)[0]
for n,o in dict(ink=dict(SG_INK=1),form=dict(SG_FORM=1),tone=dict(SG_TONE=1),edge=dict(SG_EDGE=1),light=dict(SG_LIGHT=1),scan=dict(SG_SCAN=1,SG_MASK=1)).items(): r[n]=round(ms(**{**off,**o})[0]-B,2)
r['shadow+scene']=round(S1-B,2); r['noise']=round(ms(SG_STYLE=2,SG_GRAIN=1,SG_VINT=1,**off)[0]-ms(SG_STYLE=2,**off)[0],2)
A={**cfg.ALL,'SG_GLOW':0}; print(FAM,ms()[1],r); print('  default %.2f'%ms()[0],'pixel everything %.2f'%ms(**A)[0],'digitised everything %.2f'%ms(SG_STYLE=2,SG_GRAIN=1,SG_VINT=1,SG_FOCUS=1,SG_W=400,SG_H=254,**A)[0])
