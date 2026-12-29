# Writes SpriteGlass.fxh, the full Deck effect, with every small network's weights baked in
import torch,sys,re,os; SPL=int(os.environ.get('SPL','4'))
N='/home/claude/deck/net/'; old=open('mkfx.py').read(); L=[]; O=L.append
def F(v):
    t='%.10g'%(round(float(v)*1024)/1024)   # few distinct values: the Deck builds the effect much faster
    return '0.0' if float(t)==0 else t if ('.' in t or 'e' in t) else t+'.0'
def grab(a,b): i=old.index(a); return old[i:old.index(b,i)]
# ---- networks
P={}   # passes for each network
def tex(p,n,w='SG_W',h='SG_H'): 
    for i in range(n): O(f'TEX({p}{i}, {w}, {h}, RGBA16F)')
def conv(name,W,B,src,dil,skip,inp=None,sz='NS',o0=0):
    co,ci=W.shape[:2]; go,gi=co//4,-(-ci//4); a=', '.join(f'out float4 o{o} : SV_Target{o}' for o in range(go)); O(f'void {name}(ARGS, {a}) {{ int2 c = int2(pos.xy), q; float4 v;')
    for o in range(go): O(f' float4 r{o} = float4({", ".join(F(B[o*4+j]) for j in range(4))});')
    for k in range(9):
        O(f' q = clamp(c + int2({(k%3-1)*dil},{(k//3-1)*dil}), int2(0,0), {sz} - 1);')
        for i in range(gi):
            O(f' v = {inp[i]};' if inp else f' v = max(tex2Dfetch({src}{i}, q, 0), 0.0);')
            for o in range(go):
                n=min(4,ci-i*4); R=[", ".join(F(W[o*4+r,i*4+j,k//3,k%3]) for r in range(4)) if j<n else '0.0, 0.0, 0.0, 0.0' for j in range(4)]; O(f' r{o} += mul(v, float4x4({", ".join(R)}));')
    for o in range(go): O(f' o{o} = r{o}{f" + tex2Dfetch({src}{o+o0}, c, 0)" if skip else ""};')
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
// Found in a picture SG_GW x SG_GH large. The game's window can have another size (a new resolution, a docked screen), so scale to it
 #define SG_FS min(float(SG_GW) / BW, float(SG_GH) / BH)
 #define SG_RX ((float(SG_X0) - (float(SG_GW) - BW * SG_FS) * 0.5) / SG_FS)
 #define SG_RY ((float(SG_Y0) - (float(SG_GH) - BH * SG_FS) * 0.5) / SG_FS)
 #define SG_RW (float(SG_X1) / SG_FS)
 #define SG_RH (float(SG_Y1) / SG_FS)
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
# ---- vector style: every spot picks which of the game's own colours it belongs to
def conv1(name,W,B,src,outs,post):
    ci=W.shape[1]; gi=ci//4; go=W.shape[0]//4; a=', '.join(f'out float4 o{o} : SV_Target{o}' for o in range(outs)); O(f'void {name}(ARGS, {a}) {{ int2 c = int2(pos.xy); float4 v;')
    for o in range(go): O(f' o{o} = float4({", ".join(F(B[o*4+j]) for j in range(4))});')
    for i in range(gi):
        O(f' v = max(tex2Dfetch({src}{i}, c, 0), 0.0);')
        for o in range(go): O(f' o{o} += mul(v, float4x4({", ".join(", ".join(F(W[o*4+r,i*4+j]) for r in range(4)) for j in range(4))}));')
    O(post+'}')
def vector(tag,file,dil):
    start=len(L); s=torch.load(file); C=s['h.bias'].numel(); g=C//4; p=[]; m=g//SPL if C>16 else g
    def layer(name,W,B,src,d,skip,inp,out):
        for h in range(0,g,m): conv(f'{name}_{h}',W[h*4:(h+m)*4],B[h*4:(h+m)*4],src,d,skip,inp,'NS',h); p.append((f'{name}_{h}',[f'{out}{j}' for j in range(h,h+m)]))
    layer(tag+'H',s['h.weight'],s['h.bias'],'',1,False,['float4(tex2Dfetch(Lo, q, 0).rgb - 0.5, 0.0)'],'A'); a,b='A','B'
    for i,d in enumerate(dil): layer(f'{tag}{i}',s[f'b.{i}.weight'],s[f'b.{i}.bias'],a,d,True,None,b); a,b=b,a
    ks=[0,1,2,3,5,6,7,8]; ix=[(sy*4+sx)*9+k for sy in range(4) for k in ks for sx in range(4)]; cx=[(sy*4+sx)*9+4 for sy in range(4) for k in ks for sx in range(4)]; W,B=s['t.weight'][ix,:,0,0]-s['t.weight'][cx,:,0,0],s['t.bias'][ix]-s['t.bias'][cx]; W=torch.cat([W,s['r.weight'][:,:,0,0]*.2,torch.zeros(1,C)]); B=torch.cat([B,s['r.bias']*.2,torch.ones(1)])
    for t0 in range(5): n=1 if t0==4 else 8; conv1(f'{tag}T{t0}',W[t0*32:t0*32+n*4],B[t0*32:t0*32+n*4],a,n,' o0 = float4(saturate(tex2Dfetch(Lo, c, 0).rgb + o0.rgb), 1.0); ' if t0==4 else ' '); p.append((f'{tag}T{t0}',[('Cl' if t0*8+j==32 else f'T{t0*8+j}') for j in range(n)]))
    P[tag]=p; FILES[f'SpriteGlass_{tag}.fxh']=L[start:]; del L[start:]; O(f'#include "SpriteGlass_{tag}.fxh"')
O('#if SG_STYLE == 3')
for q in 'AB':
    for i in range(4,8): O(f'TEX({q}{i}, SG_W, SG_H, RGBA16F)')
for i in range(12,32): O(f'TEX(T{i}, SG_W, SG_H, RGBA16F)')
O('TEX(Cl, SG_W, SG_H, RGBA8)\nTEX(P0, HW, HH, RGBA8)\nTEX(P1, HW, HH, RGBA8)\nTEX(P2, HW, HH, RGBA8)\nTEX(Vo, BUFFER_WIDTH, BUFFER_HEIGHT, RGBA8)\nLIN(Vo)')
V='/home/claude/vec/'
O('#if SG_LITE'); vector('Vs',V+'v16.pt',(1,1,2,1,4,1,1)); O('#else'); vector('Ve',V+'v32.pt',(1,1,2,1,4,1,2,1,1,1)); O('#endif')
O("""// Chances that this quarter-pixel spot belongs to each of the 9 game pixels around it
void ProbPS(ARGS, out float4 o0 : SV_Target0, out float4 o1 : SV_Target1, out float4 o2 : SV_Target2) { int2 h = int2(pos.xy), c = h / 4, s = h - c * 4; float4 m = float4(s.x == 0 ? 1.0 : 0.0, s.x == 1 ? 1.0 : 0.0, s.x == 2 ? 1.0 : 0.0, s.x == 3 ? 1.0 : 0.0); float3 a, b, d;""")
for sy in range(4): O(f' {"if" if sy==0 else "else if" if sy<3 else "else"}{f" (s.y == {sy})" if sy<3 else ""} {{ '+' '.join(f'{"abd"[r]} = float3({", ".join("0.0" if r*3+k==4 else f"dot(tex2Dfetch(T{sy*8+r*3+k-(r*3+k>4)}, c, 0), m)" for k in range(3))});' for r in range(3))+' }')
O(""" float t = max(max(mx3(a), mx3(b)), mx3(d)); a = exp(a - t); b = exp(b - t); d = exp(d - t); t = 1.0 / (dot(a, 1.0.xxx) + dot(b, 1.0.xxx) + dot(d, 1.0.xxx)); o0 = float4(a * t, 1.0); o1 = float4(b * t, 1.0); o2 = float4(d * t, 1.0); }
// Draws the shapes at the screen's own resolution: the colour with the most say wins outright, so edges are sharp curves, while similar tones blend softly
#define SIM(d,k) max(1.0 - (d) * (k), 0.0)
float4 DrawPS(ARGS) : SV_Target { float2 u = (pos.xy - float2(SG_RX, SG_RY)) / float2(SG_RW, SG_RH); if (any(u < 0.0) || any(u >= 1.0)) return float4(0,0,0,1);
 float2 g = u * float2(HS) - 0.5; int2 b = int2(floor(g)), z = int2(floor(float2(b) / 4.0)) - 1; float2 f = g - float2(b), l = u * float2(NS) - 0.5 - float2(z);""")
for y in range(4): O(f' float3 '+', '.join(f'c{y*4+x} = N(Cl, z + int2({x},{y})).rgb' for x in range(4))+';')
O(' float3 lo = min(min(min(c0,c1),min(c2,c3)),min(min(c4,c5),min(c6,c7))), hi = max(max(max(c0,c1),max(c2,c3)),max(max(c4,c5),max(c6,c7))); lo = min(lo, min(min(min(c8,c9),min(c10,c11)),min(min(c12,c13),min(c14,c15)))); hi = max(hi, max(max(max(c8,c9),max(c10,c11)),max(max(c12,c13),max(c14,c15))));')
O(' if (mx3(hi - lo) < 0.012) return float4(c5, 1.0);')
O(' float4 m0 = 0.0.xxxx, m1 = m0, m2 = m0, m3 = m0; float3 p, q, r;')
for j in range(4):
    dx,dy=j%2,j//2; O(f' {{ int2 s = clamp(b + int2({dx},{dy}), int2(0,0), HS - 1), k = s / 4 - 1 - z; float w = {"f.x" if dx else "(1.0 - f.x)"} * {"f.y" if dy else "(1.0 - f.y)"}; p = tex2Dfetch(P0, s, 0).rgb * w; q = tex2Dfetch(P1, s, 0).rgb * w; r = tex2Dfetch(P2, s, 0).rgb * w; float4 A = k.x > 0 ? float4(0.0, p) : float4(p, 0.0), B = k.x > 0 ? float4(0.0, q) : float4(q, 0.0), D = k.x > 0 ? float4(0.0, r) : float4(r, 0.0); if (k.y > 0) {{ m1 += A; m2 += B; m3 += D; }} else {{ m0 += A; m1 += B; m2 += D; }} }}')
for ch in 'rgb':
    for y in range(4): O(f' float4 {ch}{y} = float4({", ".join(f"c{y*4+x}.{ch}" for x in range(4))});')
O(' float4 gx = exp(-1.3 * (l.x - float4(0,1,2,3)) * (l.x - float4(0,1,2,3))), gy = exp(-1.3 * (l.y - float4(0,1,2,3)) * (l.y - float4(0,1,2,3)));')
for i in range(16):
    O(f' float s{i} = 0.0; float3 q{i} = c{i}; if (m{i//4}[{i%4}] > 0.03) {{ float3 c = c{i};'+''.join(f' float4 d{y} = (r{y}-c.r)*(r{y}-c.r)+(g{y}-c.g)*(g{y}-c.g)+(b{y}-c.b)*(b{y}-c.b);' for y in range(4))+f' s{i} = '+' + '.join(f'dot(m{y}, SIM(d{y}, 35.0))' for y in range(4))+';'+''.join(f' d{y} = SIM(d{y}, SG_BLEND_Q); d{y} = d{y} * d{y} * gx * gy[{y}];' for y in range(4))+f' q{i} = float3('+', '.join(' + '.join(f'dot(d{y}, {ch}{y})' for y in range(4)) for ch in 'rgb')+') / ('+' + '.join(f'dot(d{y}, 1.0.xxxx)' for y in range(4))+'); }')
O(' float t = '+'max('*15+'s0'+''.join(f', s{i})' for i in range(1,16))+', w, W = 0.0; float3 c = float3(0,0,0);')
for i in range(16): O(f' w = m{i//4}[{i%4}] > 0.03 ? m{i//4}[{i%4}] * exp(9.0 * (s{i} - t)) : 0.0; c += w * q{i}; W += w;')
O(' return float4(c / max(W, 1e-5), 1.0); }\n#endif')
# ---- scene network
O('#if SG_AUX\n// Reads the scene: body shading, who is a character, the game\'s own flat shadow, and what glows'); tex('E',4); tex('K',4); O('TEX(X0, SG_W, SG_H, RGBA16F)')
network('Sc',N+'aux.pt',[1,2,4,8,16,1,2,4,8,1],'E','K',['float4(tex2Dfetch(Lo, q, 0).rgb - 0.5, 0.0)'],[('X',0,1)]); O('#endif')
O('#if SG_DEPTH\n// How near everything is, judged on a small copy\n#define DH 64\n#define DW ((SG_W * 64 + SG_H / 2) / SG_H)\n#define DS int2(DW,DH)\nTEX(Zi, DW, DH, RGBA8)'); tex('Y',3,'DW','DH'); tex('Z',3,'DW','DH')
O('float4 ZInPS(ARGS) : SV_Target { float2 k = float2(NS) / float2(DS), a = (pos.xy - 0.5) * k; float3 s = float3(0,0,0); for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) s += tex2Dfetch(Lo, clamp(int2(a + (float2(x,y) + 0.5) * 0.25 * k), int2(0,0), NS - 1), 0).rgb; return float4(s / 16.0, 1.0); }')
network('De',N+'dep12.pt',[1,2,4,8,16,1,2,4,8,2,1],'Y','Z',['float4(tex2Dfetch(Zi, q, 0).rgb - 0.5, (float(q.y) + 0.5) / float(DH) - 0.5)','float4((float(q.x) + 0.5) / float(DW) - 0.5, 0.0, 0.0, 0.0)'],[('Z' if 0 else 'Q',0,1)],'DS')
L[:]=[l for l in L]; O('#endif')
body=open('fx_body3.fx').read().replace('/*FORM*/',grab("// Form shading: shapes darken","#endif\n\n#if SG_INK")).replace('/*INK*/',grab("// Outlines: only where the artist","#define RES OuL")).replace('/*NOISE*/',grab("float hs(float2 p, float z)","float3 cub(")).replace('/*CUB*/',grab("float3 cub(","float4 ShowPS")).replace('/*CHECK*/',grab("// Fit check: draws","technique SpriteGlass {''')") if 0 else grab("// Fit check: draws","#else\ntechnique")+'#else')
def ps(t): return '\n'.join(f' pass {{ VertexShader = VS; PixelShader = {n}; '+' '.join(f'RenderTarget{i} = {x}T;' for i,x in enumerate(r))+' }' for n,r in P[t])
for t in P: body=body.replace(f'/*NET {t}*/',ps(t))
body=re.sub(r'^@(\w+)((?: \w+)*)$',lambda m:f' pass {{ VertexShader = VS; PixelShader = {m[1]}; '+' '.join(f'RenderTarget{i} = {x}T;' for i,x in enumerate(m[2].split()))+' }',body,flags=re.M)
O(body); t='\n'.join(L)
# the depth network's answer needs its own texture, declared before use
t=t.replace('TEX(Zi, DW, DH, RGBA8)','TEX(Zi, DW, DH, RGBA8)\nTEX(Q0, DW, DH, RGBA16F)'); open(sys.argv[1]+'/SpriteGlass.fxh','w').write(t+'\n')
for f,x in FILES.items(): open(sys.argv[1]+'/'+f,'w').write('\n'.join(x)+'\n')
