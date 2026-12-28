import sys; FAM,W,H,S,G=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]); sys.argv=['x','x',FAM]
import cfg,cost,io,contextlib
for n,o in (('vector big',{}),('vector small',dict(SG_LITE=1)),('big, all',{**cfg.ALL,'SG_GLOW':0,'SG_EDGE':0})):
    cfg.write('t/m.fx',**dict(SG_STYLE=3,SG_W=384,SG_H=224,SG_FORM=0,SG_INK=0,**o)); b=io.StringIO()
    with contextlib.redirect_stdout(b): R,L=cost.cost('t/m.fx',W,H)
    print(FAM,n,'%.2f ms'%(sum(c for c,_,_ in R)/64/S/(G*1e6)),b.getvalue().strip().split('\n')[-1],len(R)); 
    if n!='big, all': print('   ',[(l.split()[0],round(c/64/S/(G*1e6),2)) for c,_,l in sorted(R)[::-1][:4]])
