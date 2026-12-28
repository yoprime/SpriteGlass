import sys,types,os,asyncio,subprocess,tempfile,random
h=tempfile.mkdtemp(); d=types.ModuleType('decky'); d.DECKY_USER_HOME=h; d.DECKY_PLUGIN_DIR='/home/claude/deck/plugin'; d.DECKY_PLUGIN_SETTINGS_DIR=h+'/set'; import logging; d.logger=logging.getLogger('x'); sys.modules['decky']=d; sys.path.insert(0,d.DECKY_PLUGIN_DIR); import main
prop=lambda:subprocess.run(['xprop','-root','GAMESCOPE_RESHADE_EFFECT'],capture_output=True,text=True).stdout.strip(); F=main.FOLDER; C='/home/claude/deck/tool/fxc'; n=int(sys.argv[1]); random.seed(3)
def comp():
    f=[x for x in os.listdir(F) if x.endswith('.fx')]; assert len(f)==1,f; W,H=random.choice([(1280,800),(1920,1080),(1280,720)]); a=subprocess.run([C,str(F/f[0]),'/tmp/tp',str(W),str(H)],capture_output=True,text=True); b=subprocess.run(['spirv-val','--target-env','vulkan1.2','/tmp/tp.spv'],capture_output=True); return a.returncode or b.returncode or bool(a.stderr),a.stderr[:300]
main.chip=lambda:random.choice(['z2x','deck',''])
real=asyncio.sleep
async def go():
    async def quick(t): await real(0)
    main.asyncio.sleep=quick; p=main.Plugin(); await p._main(); print(sorted(os.listdir(F))); await p.game_changed('123'); print(await p.save('999',{'on':True}),'|',prop()); bad=0
    for i in range(n):
        s=dict(main.DEFAULT,on=True,style=main.STYLES[[3,3,0,3,1,2][i%6]],fast=random.random()<.5,fit=random.randrange(5),sunset=random.random()<.5,grad=random.random()<.5,ink=random.random()<.5,**{k:random.choice([0,0,5,50,100]) for k in main.SLIDERS}); s['w'],s['h']=random.choice([(256,224),(320,200),(400,254),(160,144),(384,224),(320,240)]); s['auto']=random.random()<.7
        if s['auto']: gw=random.randrange(s['w']*2,1281); gh=random.randrange(s['h']*2,801); s['grid']=[1280,800,random.randrange(0,1281-gw),random.randrange(0,801-gh),gw,gh]
        e=await p.save('123',s); r=comp()
        if not i%4: await p.set_split(True); r2=comp(); r=r2 if r2[0] else r; await p.set_split(False)
        if e or r[0]: bad+=1; print('BAD',e,r,s)
    print('tested',n,'bad',bad,'|',prop()); await p.set_check(True); print('check',comp()); await p.game_changed(''); print('no game',prop()); q=main.Plugin(); await q._main(); print('kept',(await q.game_changed('123'))['settings']['style']); await q._unload(); await q._uninstall(); print(prop(),os.listdir(F))
asyncio.run(go())
