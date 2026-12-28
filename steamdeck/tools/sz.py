import cfg,sys; sys.argv=['x']; import cost,io,contextlib,os,time
for n,o in(('pixel',{}),('pixel all',cfg.ALL),('photo all',dict(SG_STYLE=2,SG_GRAIN=1,SG_VINT=1,SG_FOCUS=1,SG_W=400,SG_H=254,**cfg.ALL))):
    cfg.write('t/m.fx',**o); b=io.StringIO(); t=time.time()
    with contextlib.redirect_stdout(b): R,L=cost.cost('t/m.fx')
    print(n,'ms %.2f'%(sum(c for c,_,_ in R)/64/16/1.6e9*1e3),'spv',os.path.getsize('/tmp/co.spv'),b.getvalue().split('build')[-1].strip(),'total s %.1f'%(time.time()-t))
