# Writes SpriteGlass.fxh, the full Deck effect, with every small network's weights baked in
import torch,sys,re
N='/home/claude/deck/net/'; old=open('mkfx.py').read(); L=[]; O=L.append
def F(v):
    t='%.10g'%(round(float(v)*1024)/1024)   # few distinct values: the Deck builds the effect much faster
    return '0.0' if float(t)==0 else t if ('.' in t or 'e' in t) else t+'.0'
def grab(a,b): i=old.index(a); return old[i:old.index(b,i)]
# ---- networks
P={}   # passes for each network
def tex(p,n,w='SG_W',h='SG_H'): 
    for i in range(n): O(f'TEX({p}{i}, {w}, {h}, RGBA16F)')
def conv(name,W,B,src,dil,skip,inp=None,sz='NS'):
    co,ci=W.shape[:2]; go,gi=co//4,-(-ci//4); a=', '.join(f'out float4 o{o} : SV_Target{o}' for o in range(go)); O(f'void {name}(ARGS, {a}) {{ int2 c = int2(pos.xy), q; float4 v;')
    for o in range(go): O(f' float4 r{o} = float4({", ".join(F(B[o*4+j]) for j in range(4))});')
    for k in range(9):
        O(f' q = clamp(c + int2({(k%3-1)*dil},{(k//3-1)*dil}), int2(0,0), {sz} - 1);')
        for i in range(gi):
            O(f' v = {inp[i]};' if inp else f' v = max(tex2Dfetch({src}{i}, q, 0), 0.0);')
            for o in range(go):
                n=min(4,ci-i*4); R=[", ".join(F(W[o*4+r,i*4+j,k//3,k%3]) for r in range(4)) if j<n else '0.0, 0.0, 0.0, 0.0' for j in range(4)]; O(f' r{o} += mul(v, float4x4({", ".join(R)}));')
    for o in range(go): O(f' o{o} = r{o}{f" + tex2Dfetch({src}{o}, c, 0)" if skip else ""};')
    O('}')
FILES={}
def network(tag,file,dil,A,Bt,inp,tail,sz='NS'):   # tail: list of (texture prefix, first output, count of vec4s)
    start=len(L)
    s=torch.load(file); C=s['h.bias'].numel(); g=C//4; p=[]; conv(tag+'H',s['h.weight'],s['h.bias'],'',1,False,inp,sz); p.append((tag+'H',[f'{A}{i}' for i in range(g)])); a,b=A,Bt
    for i,d in enumerate(dil): conv(f'{tag}{i}',s[f'b.{i}.weight'],s[f'b.{i}.bias'],a,d,True,None,sz); p.append((f'{tag}{i}',[f'{b}{j}' for j in range(g)])); a,b=b,a
    for t,(pre,f,n) in enumerate(tail):
        W,B=s['t.weight'],s['t.bias']; W,B=W[f*4:(f+n)*4],B[f*4:(f+n)*4]
        if W.shape[0]%4: m=4-W.shape[0]%4; W=torch.cat([W,torch.zeros(m,*W.shape[1:])]); B=torch.cat([B,torch.zeros(m)])
        conv(f'{tag}T{t}',W,B,a,1,False,None,sz); p.append((f'{tag}T{t}',[f'{pre}{j}' for j in range(f,f+n)]))
    P[tag]=p; FILES[f'SpriteGlass_{tag}.fxh']=L[start:]; del L[start:]; O(f'#include "SpriteGlass_{tag}.fxh"'); return C
head=grab("// SpriteGlass for Steam Deck.","// Distance to the nearest hard edge")
head=head.replace('#define HW (SG_W*4)','''#if SG_FIT == 5
 #undef SG_RX
 #undef SG_RY
 #undef SG_RW
 #undef SG_RH
 #define SG_RX float(SG_X0)
 #define SG_RY float(SG_Y0)
 #define SG_RW float(SG_X1)
 #define SG_RH float(SG_Y1)
#endif
#define HW (SG_W*4)''')
O(head.replace('''#ifndef SG_FIT''','''#define SG_AUX (SG_SHADOW || SG_GLOW)
#define SG_DEPTH (SG_LIGHT || SG_FOCUS)
#ifndef SG_FIT'''))
O('''float3 tn(float3 x) { return x / (1.0 + abs(x)); }
float hump(float h, float c, float w) { float d = abs(frac((h - c + 180.0) / 360.0) * 360.0 - 180.0); return smoothstep(w, 0.0, d); }''')
O('#if SG_STYLE == 0'); O(grab("// Distance to the nearest hard edge","#if SG_PIXEL")); O(grab("// Smooth gradients: blend","// The network: finds the shapes")); O('#else\nTEX(G0, SG_W, SG_H, RGBA16F)\nfloat4 FlatPS(ARGS) : SV_Target { return N(Lo, int2(pos.xy)); }\n#endif')
O('// The style network redraws the picture four times larger'); tex('A',4); tex('B',4); O('#if SG_STYLE == 1'); O('TEX(A4, SG_W, SG_H, RGBA16F)\nTEX(B4, SG_W, SG_H, RGBA16F)\n#endif'); tex('T',12)
INP=['float4(tex2Dfetch(G0, q, 0).rgb - 0.5, 0.0)']; DL=[1,2,1,4,1,2,1,1]
for i,(t,f) in enumerate((('Px','stu.pt'),('Ar','art.pt'),('Ph','photo.pt'))): O(f'#if SG_STYLE == {i}'); network(t,N+f,DL,'A','B',INP,[('T',0,6),('T',6,6)]); O('#endif')
i=old.index("TEX(Hi, HW, HH, RGBA8)"); O(old[i:old.index("#if SG_SHADE",i)])
# ---- scene network
O('#if SG_AUX\n// Reads the scene: body shading, who is a character, the game\'s own flat shadow, and what glows'); tex('E',4); tex('K',4); O('TEX(X0, SG_W, SG_H, RGBA16F)')
network('Sc',N+'aux.pt',[1,2,4,8,16,1,2,4,8,1],'E','K',['float4(tex2Dfetch(Lo, q, 0).rgb - 0.5, 0.0)'],[('X',0,1)]); O('#endif')
O('#if SG_DEPTH\n// How near everything is, judged on a small copy\n#define DH 64\n#define DW ((SG_W * 64 + SG_H / 2) / SG_H)\n#define DS int2(DW,DH)\nTEX(Zi, DW, DH, RGBA8)'); tex('Y',3,'DW','DH'); tex('Z',3,'DW','DH')
O('float4 ZInPS(ARGS) : SV_Target { float2 k = float2(NS) / float2(DS), a = (pos.xy - 0.5) * k; float3 s = float3(0,0,0); for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) s += tex2Dfetch(Lo, clamp(int2(a + (float2(x,y) + 0.5) * 0.25 * k), int2(0,0), NS - 1), 0).rgb; return float4(s / 16.0, 1.0); }')
network('De',N+'dep12.pt',[1,2,4,8,16,1,2,4,8,2,1],'Y','Z',['float4(tex2Dfetch(Zi, q, 0).rgb - 0.5, (float(q.y) + 0.5) / float(DH) - 0.5)','float4((float(q.x) + 0.5) / float(DW) - 0.5, 0.0, 0.0, 0.0)'],[('Z' if 0 else 'Q',0,1)],'DS')
L[:]=[l for l in L]; O('#endif')
body=open('fx_body.fx').read().replace('/*FORM*/',grab("// Form shading: shapes darken","#endif\n\n#if SG_INK")).replace('/*INK*/',grab("// Outlines: only where the artist","#define RES OuL")).replace('/*NOISE*/',grab("float hs(float2 p, float z)","float3 cub(")).replace('/*CUB*/',grab("float3 cub(","float4 ShowPS")).replace('/*CHECK*/',grab("// Fit check: draws","technique SpriteGlass {''')") if 0 else grab("// Fit check: draws","#else\ntechnique")+'#else')
def ps(t): return '\n'.join(f' pass {{ VertexShader = VS; PixelShader = {n}; '+' '.join(f'RenderTarget{i} = {x}T;' for i,x in enumerate(r))+' }' for n,r in P[t])
for t in P: body=body.replace(f'/*NET {t}*/',ps(t))
body=re.sub(r'^@(\w+)((?: \w+)*)$',lambda m:f' pass {{ VertexShader = VS; PixelShader = {m[1]}; '+' '.join(f'RenderTarget{i} = {x}T;' for i,x in enumerate(m[2].split()))+' }',body,flags=re.M)
O(body); t='\n'.join(L)
# the depth network's answer needs its own texture, declared before use
t=t.replace('TEX(Zi, DW, DH, RGBA8)','TEX(Zi, DW, DH, RGBA8)\nTEX(Q0, DW, DH, RGBA16F)'); open(sys.argv[1]+'/SpriteGlass.fxh','w').write(t+'\n')
for f,x in FILES.items(): open(sys.argv[1]+'/'+f,'w').write('\n'.join(x)+'\n')
