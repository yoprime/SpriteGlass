import json,subprocess,sys,os
def cost(fx,W=1280,H=800,full=False):
    r=subprocess.run(['./fxc',fx,'/tmp/co',str(W),str(H)],capture_output=True,text=True); assert r.returncode==0,r.stderr[:2000]
    j=json.load(open('/tmp/co.json')); T={t['n']:t for t in j['textures']}; a=[f"{p['vs'].replace('F_','F__',1)},{p['ps'].replace('F_','F__',1)},{max(1,len(p['rt']))},{'16' if p['rt'] and T[p['rt'][0]]['f']!=11 else '8'}" for p in j['passes']]
    o=subprocess.run(['./rad','/tmp/co.spv',str(len(j['samplers']))]+a,capture_output=True,text=True,env={**os.environ,'VK_ICD_FILENAMES':'/tmp/rv.json','VK_DRIVER_FILES':'/tmp/rv.json','RADV_FORCE_FAMILY':sys.argv[2] if len(sys.argv)>2 else 'vangogh','MESA_SHADER_CACHE_DISABLE':'true'}); print(o.stderr[-300:].strip()); L=[l for l in o.stdout.splitlines() if ' r=' in l]; R=[]
    for l,p in zip(L,j['passes']):
        d=dict(x.rsplit('=',1) for x in l.replace('Inverse Throughput','Inv').replace('Code size','Size').replace('VMEM Clause','Cl').replace('Spilled VGPRs','Sp').replace('Scratch size','Sc').split()[1:]); t=T[p['rt'][0]] if p['rt'] else None; px=t['w']*t['h'] if t else W*H; R.append((px*int(d.get('Inv',0)),px,l))
    return R,L
if __name__=='__main__':
    R,L=cost(sys.argv[1]); 
    for c,px,l in sorted(R)[::-1][:14]: print(px,l)
    # Van Gogh: 8 CUs, 16 SIMD32, 1.6 GHz peak. 'Inverse throughput' is cycles per wave (64 px) on one SIMD
    tot=sum(c for c,_,_ in R); print('passes',len(R),'est ms %.2f'%(tot/64/16/1.6e9*1e3))
