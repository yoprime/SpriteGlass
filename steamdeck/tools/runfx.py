# Runs the compiled effect the way gamescope does: pass by pass, on a fake screen
import moderngl,json,sys,numpy as np,cv2,subprocess,re,time,os
D=os.path.dirname(os.path.abspath(__file__)); BIL={}
def comp(fx,W,H,o='/tmp/fx'):
    t=time.time(); r=subprocess.run([D+'/fxc',fx,o,str(W),str(H)],capture_output=True,text=True); 
    if r.returncode: print(r.stderr[:3000]); sys.exit(1)
    if r.stderr: print(r.stderr[:1500])
    v=subprocess.run(['spirv-val','--target-env','vulkan1.2',o+'.spv'],capture_output=True,text=True); print('compile %.2fs'%(time.time()-t),'spv',os.path.getsize(o+'.spv'),'spirv-val',v.returncode,v.stderr[:300])
    return open(o+'.glsl').read(),json.load(open(o+'.json'))
def run(fx,img,frame=5):
    H,W=img.shape[:2]; g,j=comp(fx,W,H); c=moderngl.create_standalone_context(backend='egl'); FM={}
    def mk(t):
        f={8:(4,'f1')}.get(t['f']); w,h=(W,H) if t['sem'] else (t['w'],t['h'])
        if t['sem'] or t['f'] in FM8: x=c.texture((w,h),4,dtype='f1')
        else: x=c.texture((w,h),4,dtype='f2')
        return x
    fm=sorted({t['f'] for t in j['textures']}); src=open(D+'/../up/reshade/source/effect_module.hpp').read(); en=re.search(r'enum class texture_format[^{]*\{(.*?)\}',src,re.S)[1]; names=re.sub(r'//.*','',en).replace('\n',' ').split(','); val={};n=-1
    for q in names:
        q=q.strip()
        if not q: continue
        if '=' in q: a,b=q.split('='); n=int(b); q=a.strip()
        else: n+=1
        val[n]=q
    FM8={k for k,v in val.items() if v=='rgba8'}; T={}
    for t in j['textures']: T[t['n']]=mk(t)
    back=[t['n'] for t in j['textures'] if t['sem']][0]; T[back].write(cv2.cvtColor(img,cv2.COLOR_BGR2RGBA).tobytes()); fin=c.texture((W,H),4,dtype='f1'); ub=c.buffer(np.full(max(4,j['usize']+15)//16*4+4,frame,np.int32).tobytes()); ub.bind_to_uniform_block(0); vao={}; S={s['b']:s for s in j['samplers']}
    smp={b:c.sampler(filter=(moderngl.LINEAR,)*2 if s['f']&0x14 else (moderngl.NEAREST,)*2,repeat_x=False,repeat_y=False) for b,s in S.items()}; va=c.vertex_array
    tm=[]
    for q in j['passes']:
        k=(q['vs'],q['ps'])
        pr=lambda e,st: re.sub(r'^#version[^\n]*\n','',g)
        pre='#version 430\n'; body=g if not g.startswith('#version') else g.split('\n',1)[1]
        if os.environ.get('V'): print(q['ps'],round(time.time()%1000,1),flush=True)
        P=c.program(vertex_shader=pre+f'#define ENTRY_POINT_{q["vs"]} 1\n'+body,fragment_shader=pre+f'#define ENTRY_POINT_{q["ps"]} 1\n'+body); rt=[T[r] for r in q['rt']] or [fin]; fb=c.framebuffer(rt); fb.use(); c.viewport=(0,0,*rt[0].size)
        for n in P:
            m=P[n]
        for b,s in S.items(): T[s['t']].use(b); smp[b].use(b)
        v=c.vertex_array(P,[]); t0=time.time(); v.render(moderngl.TRIANGLES,vertices=3); c.finish(); tm.append((time.time()-t0,q['ps'])); v.release(); P.release()
    print('passes',len(j['passes']),'slowest',[(n,round(a,2)) for a,n in sorted(tm)[::-1][:6]])
    return cv2.cvtColor(np.frombuffer(fin.read(),np.uint8).reshape(H,W,4),cv2.COLOR_RGBA2BGR)
