import sys,types,json,subprocess,os
d=types.ModuleType('decky'); d.DECKY_USER_HOME=d.DECKY_PLUGIN_DIR=d.DECKY_PLUGIN_SETTINGS_DIR='/tmp/q'; sys.modules['decky']=d; sys.path.insert(0,'/home/claude/deck/plugin'); import main
D=main.DEFAULT; V={k:v for k,v in [('version',getattr(main,'VERSION',None))] if v}
st=lambda **k:dict(app='7',settings=dict(D,**k),check=False,split=False,**V)
old=dict(app='7',settings=dict(on=True,w=256,h=224,fit=0,mode='pixel',grad=True,shade=True,ink=True,noise=True,scan=False),check=False)
C=[dict(n='new game',state=st()),dict(n='on, found',state=st(on=True,grid=[1280,800,0,0,1280,800])),dict(n='digitised + sunset',state=st(style='photo',light=50)),dict(n='manual size odd',state=st(auto=False,w=300)),dict(n='Legion Go 2, everything',state=dict(st(on=True,grid=[1920,1200,0,0,1920,1200],w=384,style='art',edge=60,tone=60,shadow=100,light=40),chip='z2x'),show=560),dict(n='no game',app=0,state=dict(st(),app='')),dict(n='old background part still running',state=old,show=400),dict(n='empty reply',state=None,show=200)]+[dict(n='control missing: '+m,state=st(),missing=[m]) for m in ['Field','DropdownItem','SliderField','ToggleField','ButtonItem','PanelSection','PanelSectionRow']]
import shutil; shutil.copy('/home/claude/deck/plugin/dist/index.js','/tmp/ui/plugin.mjs')
for c in C: c.setdefault('app',1); print(subprocess.run(['node','/tmp/ui/t.js',json.dumps(c),'/tmp/ui/plugin.mjs'],capture_output=True,text=True,cwd='/tmp/ui').stdout.strip() or 'no output '+c['n'])
