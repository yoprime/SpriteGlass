import torch,base64,json,re
P=[1,1,2,1,1,4,8,1,1,4,2,1,1]
D=[1,2,4,8,1,2,4,8,1,1]
old=json.loads(open('v2/models_v1.js').read().split('MODELS=')[1].rstrip(';\n'))
o={'C':24,'names':['pixel','photo','text','motion','restore','depth','glow','shade'],'dil':{'pixel':P,'text':D,'motion':[1,2,4,8,1,2,4,8,1,2,4,1],'restore':[1,1,2,4,8,1,2,4,8,2,1,1],'depth':[1,2,4,8,16,1,2,4,8,16,4,2,1],'glow':[1,2,4,8,1,2,4,8,2,1],'shade':[1,2,4,8,16,1,2,4,8,16,4,1]},'photo':old['photo']}
for m in ('pixel','text'):
    s=torch.load(f'v2/{m}.pt'); ks=['h']+[f'b.{i}' for i in range(13 if m=='pixel' else 10)]+['t']
    o[m]=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ks for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
s=torch.load('v5/mo.pt'); z=torch.zeros(24,24,3,3); z[:8]=s['t.weight']; y=torch.zeros(24); y[:8]=s['t.bias']; s['t.weight'],s['t.bias']=z,y
o['motion']=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ['h']+[f'b.{i}' for i in range(12)]+['t'] for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
s=torch.load('v6/res.pt'); z=torch.zeros(24,24,3,3); z[:4]=s['t.weight']; y=torch.zeros(24); y[:4]=s['t.bias']; s['t.weight'],s['t.bias']=z,y
o['restore']=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ['h']+[f'b.{i}' for i in range(12)]+['t'] for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
s=torch.load('v7/dep.pt'); z=torch.zeros(24,24,3,3); z[:1]=s['t.weight']; y=torch.zeros(24); y[:1]=s['t.bias']; s['t.weight'],s['t.bias']=z,y
o['depth']=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ['h']+[f'b.{i}' for i in range(13)]+['t'] for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
s=torch.load('v8/glow.pt'); z=torch.zeros(24,24,3,3); z[:1]=s['t.weight']*4; y=torch.zeros(24); y[:1]=s['t.bias']*4; s['t.weight'],s['t.bias']=z,y
o['glow']=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ['h']+[f'b.{i}' for i in range(10)]+['t'] for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
s=torch.load('v9/shade.pt'); z=torch.zeros(24,24,3,3); z[:3]=s['t.weight']; y=torch.zeros(24); y[:3]=s['t.bias']; s['t.weight'],s['t.bias']=z,y
o['shade']=base64.b64encode(torch.cat([s[k+'.'+p].flatten() for k in ['h']+[f'b.{i}' for i in range(12)]+['t'] for p in('weight','bias')]).numpy().astype('<f4').tobytes()).decode()
open('../app/src/models.js','w').write('// Trained network weights\nvar MODELS='+json.dumps(o)+';\n')
