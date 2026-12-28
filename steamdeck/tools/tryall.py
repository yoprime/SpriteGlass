import cfg,subprocess
for st in(0,1,2):
    cfg.write('t/a.fx',SG_STYLE=st,**cfg.ALL,**(dict(SG_FOCUS=1,SG_GRAIN=1,SG_VINT=1) if st==2 else {}))
    r=subprocess.run(['./fxc','t/a.fx',f'/tmp/a{st}','1280','800'],capture_output=True,text=True); print(st,r.returncode,'\n'.join(sorted(set(r.stderr.splitlines()))[:12])[:1800]); 
    if r.returncode==0: print(subprocess.run(['spirv-val','--target-env','vulkan1.2',f'/tmp/a{st}.spv'],capture_output=True,text=True).stderr[:300])
