# Writes SpriteGlass.fxh: the effect, with the small network's weights baked in
import torch,sys
C=16; G=4; DIL=[1,2,1,4,1,2,1,1]; s=torch.load(sys.argv[1]); out=[]
O=out.append; F=lambda v:('%.5g'%float(v)) if float(v)!=0 else '0.0'
def lit(v): t=F(v); return t if ('.' in t or 'e' in t) else t+'.0'
O('''// SpriteGlass for Steam Deck. Settings come from the small .fx file the plugin writes.
#ifndef SG_W
 #define SG_W 256
#endif
#ifndef SG_H
 #define SG_H 224
#endif
// Where the game sits on the screen. 0: 4:3, full height. 1: square pixels, full height. 2: 4:3, whole steps. 3: square pixels, whole steps. 4: whole screen
#ifndef SG_FIT
 #define SG_FIT 0
#endif
// Plain macros only: the Deck's compiler crashes on constants that need working out
#if SG_FIT == 0 || SG_FIT == 2
 #define ASP (4.0 / 3.0)
#else
 #define ASP (float(SG_W) / float(SG_H))
#endif
#define BW float(BUFFER_WIDTH)
#define BH float(BUFFER_HEIGHT)
#if SG_FIT == 2 || SG_FIT == 3
 #define SG_RH (max(floor(min(BH, BW / ASP) / float(SG_H)), 1.0) * float(SG_H))
#elif SG_FIT == 4
 #define SG_RH BH
#else
 #define SG_RH min(BH, BW / ASP)
#endif
#if SG_FIT == 4
 #define SG_RW BW
#else
 #define SG_RW floor(SG_RH * ASP + 0.5)
#endif
#define SG_RX floor((BW - SG_RW) * 0.5)
#define SG_RY floor((BH - SG_RH) * 0.5)
#define HW (SG_W*4)
#define HH (SG_H*4)
#define NS int2(SG_W,SG_H)
#define HS int2(HW,HH)
texture2D BackT : COLOR;
sampler2D Back { Texture = BackT; MinFilter=POINT; MagFilter=POINT; MipFilter=POINT; };
#define TEX(n,w,h,f) texture2D n##T { Width=w; Height=h; Format=f; }; sampler2D n { Texture=n##T; MinFilter=POINT; MagFilter=POINT; MipFilter=POINT; AddressU=CLAMP; AddressV=CLAMP; };
#define LIN(n) sampler2D n##L { Texture=n##T; MinFilter=LINEAR; MagFilter=LINEAR; MipFilter=POINT; AddressU=CLAMP; AddressV=CLAMP; };
uniform int framecount < source = "framecount"; >;
void VS(in uint id : SV_VertexID, out float4 p : SV_Position, out float2 uv : TEXCOORD0) { uv = float2(id == 2 ? 2.0 : 0.0, id == 1 ? 2.0 : 0.0); p = float4(uv * float2(2.0, -2.0) + float2(-1.0, 1.0), 0.0, 1.0); }
#define ARGS float4 pos : SV_Position, float2 uv : TEXCOORD0
#define LUM float3(0.299,0.587,0.114)
float4 N(sampler2D s, int2 c) { return tex2Dfetch(s, clamp(c, int2(0,0), NS - 1), 0); }
float4 Hf(sampler2D s, int2 c) { return tex2Dfetch(s, clamp(c, int2(0,0), HS - 1), 0); }
float mx3(float3 v) { return max(v.x, max(v.y, v.z)); }

TEX(Lo, SG_W, SG_H, RGBA8)
LIN(Lo)
float4 PickPS(ARGS) : SV_Target { float2 p = float2(SG_RX, SG_RY) + pos.xy * float2(SG_RW, SG_RH) / float2(NS); return float4(tex2Dfetch(Back, clamp(int2(p), int2(0,0), int2(BUFFER_WIDTH, BUFFER_HEIGHT) - 1), 0).rgb, 1.0); }

// Distance to the nearest hard edge, at the game's own size
TEX(J0, SG_W, SG_H, RGBA16F)
TEX(J1, SG_W, SG_H, RGBA16F)
float4 seed(int2 c, float thr) { float3 a = N(Lo, c).rgb; bool h = mx3(abs(a - N(Lo, c + int2(1,0)).rgb)) >= thr || mx3(abs(a - N(Lo, c - int2(1,0)).rgb)) >= thr || mx3(abs(a - N(Lo, c + int2(0,1)).rgb)) >= thr || mx3(abs(a - N(Lo, c - int2(0,1)).rgb)) >= thr; return h ? float4(float2(c), 0.0, 1.0) : float4(-9999.0, -9999.0, 9999.0, 1.0); }
float4 jump(sampler2D s, int2 c, int d) { float4 b = float4(-9999.0, -9999.0, 9999.0, 1.0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float4 q = N(s, c + d * int2(x, y)); float e = distance(q.xy, float2(c)); if (q.x >= 0.0 && e < b.z) b = float4(q.xy, e, 1.0); } return b; }
float4 SeedPS(ARGS) : SV_Target { return seed(int2(pos.xy), 0.15); }
#define JUMP(n,s,d) float4 n(ARGS) : SV_Target { return jump(s, int2(pos.xy), d); }
JUMP(Jmp32,J0,32) JUMP(Jmp16,J1,16) JUMP(Jmp8,J0,8) JUMP(Jmp4,J1,4) JUMP(Jmp2,J0,2) JUMP(Jmp1,J1,1)   // ends in J0

#if SG_PIXEL
// Smooth gradients: blend stepped bands together, never across a real edge
TEX(G0, SG_W, SG_H, RGBA16F)
TEX(G1, SG_W, SG_H, RGBA16F)
#if SG_GRAD
#define GTHR 0.136
float4 FlatPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float n = 0.0; for (int y = -5; y <= 5; y += 2) for (int x = -5; x <= 5; x += 2) { float3 a = N(Lo, c + int2(x,y)).rgb; float2 m = float2(mx3(abs(a - N(Lo, c + int2(x+1,y)).rgb)), mx3(abs(a - N(Lo, c + int2(x,y+1)).rgb))); n += dot(step(0.012, m) * step(m, GTHR), 1.0); } return float4(N(Lo, c).rgb, 1.0 - smoothstep(4.7, 7.7, n)); }
float4 smo(sampler2D s, int2 c, int d) { float4 a = N(s, c); if (a.a <= 0.0) return a; float3 t = a.rgb * 4.0; float w = 4.0, D = N(J0, c).z;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { if (x == 0 && y == 0) continue; int2 q = clamp(c + d * int2(x,y), int2(0,0), NS - 1); if (d > 1 && length(float2(q - c)) > max(D, N(J0, q).z)) continue; float4 b = N(s, q); float k = ((x == 0 || y == 0) ? 2.0 : 1.0) * b.a * (1.0 - smoothstep(GTHR * 0.75, GTHR, mx3(abs(b.rgb - a.rgb)))); t += b.rgb * k; w += k; }
  return float4(lerp(a.rgb, t / w, a.a), a.a); }
#define SMO(n,s,d) float4 n(ARGS) : SV_Target { return smo(s, int2(pos.xy), d); }
SMO(Sm1,G0,1) SMO(Sm2,G1,2) SMO(Sm4,G0,4) SMO(Sm8,G1,8) SMO(Sm16,G0,16) SMO(Sm32,G1,32) SMO(Sm16b,G0,16) SMO(Sm8b,G1,8) SMO(Sm4b,G0,4) SMO(Sm2b,G1,2)   // ends in G0
#else
float4 FlatPS(ARGS) : SV_Target { return N(Lo, int2(pos.xy)); }
#endif

// The network: finds the shapes behind the pixels and redraws them four times larger''')
for t in ('A','B'):
    for i in range(G): O(f'TEX({t}{i}, SG_W, SG_H, RGBA16F)')
for i in range(12): O(f'TEX(T{i}, SG_W, SG_H, RGBA16F)')
def conv(name,W,B,src,dil,skip):
    co,ci=W.shape[:2]; go,gi=co//4,-(-ci//4); a=', '.join(f'out float4 o{o} : SV_Target{o}' for o in range(go)); O(f'void {name}(ARGS, {a}) {{ int2 c = int2(pos.xy), q; float4 v;')
    for o in range(go): O(f' float4 r{o} = float4({", ".join(lit(B[o*4+j]) for j in range(4))});')
    for k in range(9):
        O(f' q = clamp(c + int2({(k%3-1)*dil},{(k//3-1)*dil}), int2(0,0), NS - 1);')
        for i in range(gi):
            O(' v = float4(tex2Dfetch(G0, q, 0).rgb - 0.5, 0.0);' if ci==3 else f' v = max(tex2Dfetch({src}{i}, q, 0), 0.0);')
            for o in range(go):
                n=min(4,ci-i*4); m=[[lit(W[o*4+r,i*4+j,k//3,k%3]) if j<n else '0.0' for r in range(4)] for j in range(4)]
                O(f' r{o} += '+' + '.join(f'v.{"xyzw"[j]} * float4({", ".join(m[j])})' for j in range(n))+';')
    for o in range(go): O(f' o{o} = r{o}{f" + tex2Dfetch({src}{o}, c, 0)" if skip else ""};')
    O('}')
P=[]
conv('NetHead',s['h.weight'],s['h.bias'],'',1,False); P.append(('NetHead','A',range(4))); a,b='A','B'
for i,d in enumerate(DIL): conv(f'Net{i}',s[f'b.{i}.weight'],s[f'b.{i}.bias'],a,d,True); P.append((f'Net{i}',b,range(4))); a,b=b,a
for p in range(2): conv(f'NetTail{p}',s['t.weight'][p*24:p*24+24],s['t.bias'][p*24:p*24+24],a,1,False); P.append((f'NetTail{p}','T',range(p*6,p*6+6)))
O('''TEX(Hi, HW, HH, RGBA8)
LIN(Hi)
float4 ShufPS(ARGS) : SV_Target { int2 h = int2(pos.xy), c = h / 4, s = h - c * 4; float4 r, g, b;
 if (s.y == 0) { r = tex2Dfetch(T0,c,0); g = tex2Dfetch(T4,c,0); b = tex2Dfetch(T8,c,0); } else if (s.y == 1) { r = tex2Dfetch(T1,c,0); g = tex2Dfetch(T5,c,0); b = tex2Dfetch(T9,c,0); }
 else if (s.y == 2) { r = tex2Dfetch(T2,c,0); g = tex2Dfetch(T6,c,0); b = tex2Dfetch(T10,c,0); } else { r = tex2Dfetch(T3,c,0); g = tex2Dfetch(T7,c,0); b = tex2Dfetch(T11,c,0); }
 float4 m = float4(s.x == 0, s.x == 1, s.x == 2, s.x == 3); return float4(saturate(tex2Dfetch(G0, c, 0).rgb + float3(dot(r, m), dot(g, m), dot(b, m))), 1.0); }

#if SG_SHADE
// Form shading: shapes darken gently towards their outline
TEX(R0, SG_W, SG_H, RGBA16F)
TEX(R1, SG_W, SG_H, RGBA16F)
TEX(Fo, SG_W, SG_H, RGBA16F)
LIN(Fo)
float4 reg(sampler2D s, int2 c, int d) { float D = N(J0, c).z, r = d == 0 ? D : N(s, c).x; if (d > 0) for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { int2 q = clamp(c + d * int2(x,y), int2(0,0), NS - 1); if (length(float2(q - c)) <= max(D, N(J0, q).z)) r = max(r, N(s, q).x); } return float4(min(r, 999.0), 0.0, 0.0, 1.0); }
#define REG(n,s,d) float4 n(ARGS) : SV_Target { return reg(s, int2(pos.xy), d); }
REG(Rg0,R1,0) REG(Rg1,R0,1) REG(Rg2,R1,2) REG(Rg3,R0,4) REG(Rg4,R1,8) REG(Rg5,R0,16) REG(Rg6,R1,32) REG(Rg7,R0,16) REG(Rg8,R1,8) REG(Rg9,R0,4) REG(Rg10,R1,2) REG(Rg11,R0,1) REG(Rg12,R1,8) REG(Rg13,R0,4) REG(Rg14,R1,2) REG(Rg15,R0,1) REG(Rg16,R1,4) REG(Rg17,R0,2) REG(Rg18,R1,1) REG(Rg19,R0,1)   // ends in R1
float4 FormPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float s = 0.0, w = 0.0, D0 = N(J0, c).z;
 for (int y = -3; y <= 3; y++) for (int x = -3; x <= 3; x++) { int2 q = clamp(c + int2(x,y), int2(0,0), NS - 1); float4 j = N(J0, q); if (length(float2(x,y)) > max(max(D0, j.z), 1.5)) continue; float R = N(R1, q).x;
  float2 d = j.x < 0.0 ? float2(0.0, 0.0) : (j.xy - float2(q)) / max(j.z, 0.7); float O = 0.0; for (int i = 1; i <= 5; i += 2) O = max(O, j.x < 0.0 ? 0.0 : N(R1, int2(j.xy + d * float(i) + 0.5)).x);
  float big = smoothstep(2.2, 4.5, R) * smoothstep(1.0, 1.3, O / max(R, 1.0)), rad = clamp(R * 0.55, 1.5, 11.0), g = exp(-float(x*x+y*y) / 7.0);
  s += g * big * (0.25 + 0.95 * (0.5 + 0.5 * dot(d, float2(0.543, 0.839)))) * exp(-j.z * j.z / (rad * rad)); w += g; } return float4((s / w).xxx, 1.0); }
#endif

#if SG_INK
// Outlines: only where the artist already drew a black one
TEX(Bz, SG_W, SG_H, RGBA16F)
TEX(I1, HW, HH, RGBA8)
LIN(I1)
TEX(I2, HW, HH, RGBA16F)
LIN(I2)
TEX(I3, HW, HH, RGBA16F)
TEX(I4, HW, HH, RGBA16F)
#define HP (1.0 / float2(HS))
float4 BusyPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float bz = 0.0, bk = 9.0; for (int y = -3; y <= 3; y++) for (int x = -3; x <= 3; x++) { float3 u = N(Lo, c + int2(x,y)).rgb; bz += step(0.12, length(u - N(Lo, c + int2(x+1,y)).rgb)) + step(0.12, length(u - N(Lo, c + int2(x,y+1)).rgb)); if (max(abs(x), abs(y)) < 2) bk = min(bk, dot(u, LUM)); } return float4((1.0 - smoothstep(46.0, 60.0, bz)) * (1.0 - smoothstep(0.12, 0.17, bk)), 0.0, 0.0, 1.0); }
float busy(int2 h) { return tex2Dfetch(Bz, clamp(h / 4, int2(0,0), NS - 1), 0).x; }
float4 InkA(ARGS) : SV_Target { float2 p = pos.xy * HP; float3 s = tex2Dlod(HiL, float4(p,0,0)).rgb * 0.2; float2 o = 1.2 * HP; s += 0.2 * (tex2Dlod(HiL, float4(p + o,0,0)).rgb + tex2Dlod(HiL, float4(p - o,0,0)).rgb + tex2Dlod(HiL, float4(p + float2(o.x,-o.y),0,0)).rgb + tex2Dlod(HiL, float4(p + float2(-o.x,o.y),0,0)).rgb); return float4(s, 1.0); }
float4 InkB(ARGS) : SV_Target { int2 c = int2(pos.xy); if (busy(c) <= 0.0) return float4(0,0,0,1); float3 a = Hf(I1,c+int2(-1,-1)).rgb, b = Hf(I1,c+int2(0,-1)).rgb, d = Hf(I1,c+int2(1,-1)).rgb, e = Hf(I1,c+int2(-1,0)).rgb, f = Hf(I1,c+int2(1,0)).rgb, g = Hf(I1,c+int2(-1,1)).rgb, h = Hf(I1,c+int2(0,1)).rgb, i = Hf(I1,c+int2(1,1)).rgb; float3 x = (d+2.0*f+i-a-2.0*e-g)*0.125, y = (g+2.0*h+i-a-2.0*b-d)*0.125; return float4(dot(x,x)*64.0, dot(y,y)*64.0, dot(x,y)*64.0, 1.0); }
float IY(float2 p) { return dot(tex2Dlod(I1L, float4(p,0,0)).rgb, LUM); }
float4 InkC(ARGS) : SV_Target { int2 c = int2(pos.xy); float z = busy(c); if (z <= 0.0) return float4(0,0,0,0); float2 p = pos.xy * HP; float l = IY(p); if (l >= 0.5) return float4(0,0,0,0);
 float3 j = float3(0,0,0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) j += exp(-float(x*x+y*y) / 2.0) * tex2Dlod(I2L, float4(p + float2(x,y) * 1.5 * HP,0,0)).xyz;
 float t = 0.5 * atan2(2.0 * j.z, j.x - j.y); float2 v = float2(cos(t), sin(t)) * HP; float l1 = IY(p + v), l2 = IY(p - v), d = min(IY(p + v * 5.0), IY(p - v * 5.0)) - l;
 return float4(0.0, l <= l1 && l <= l2 ? smoothstep(0.025, 0.09, d) * z : 0.0, t, clamp(0.5 * (l2 - l1) / max(l1 + l2 - 2.0 * l, 1e-4), -0.6, 0.6)); }
float4 InkD(ARGS) : SV_Target { float2 p = pos.xy; float4 a = Hf(I3, int2(p)); if (a.y < 0.2) return float4(0,0,0,0); float2 t = float2(-sin(a.z), cos(a.z)); float s = 0.0, run = 0.0;
 for (int k = -1; k <= 1; k += 2) { float2 q = p, u = t * float(k); float r = 1.0; for (int i = 0; i < 6; i++) { q += u * 2.5; float b = 0.0, bt = 0.0; float2 bq = q; for (int j = -2; j <= 2; j++) { float2 w = q + float2(-u.y, u.x) * float(j) * 0.8; float4 c = Hf(I3, int2(w)); if (c.y * 0.4 > b) { b = c.y * 0.4; bq = w; bt = c.z; } } if (b < 0.03) r = 0.0; run += r; s += min(b, 0.3) * r; if (b > 0.0) { q = bq; float2 v = float2(-sin(bt), cos(bt)); u = dot(v,u) < 0.0 ? -v : v; } } }
 return float4(run >= 7.0 && s / 12.0 > 0.056 ? 1.0 : 0.0, a.z, a.w, 1.0); }
TEX(Ou, HW, HH, RGBA8)
LIN(Ou)
float4 InkE(ARGS) : SV_Target { int2 c = int2(pos.xy); float d = 9.0; float3 a = Hf(Hi, c).rgb; if (busy(c) > 0.0 || busy(c + 3) > 0.0 || busy(c - 3) > 0.0) for (int y = -3; y <= 3; y++) for (int x = -3; x <= 3; x++) { float4 q = Hf(I4, c + int2(x,y)); if (q.x < 0.5) continue; float2 n = float2(cos(q.y), sin(q.y)), r = -float2(x,y) - n * q.z; d = min(d, length(float2(dot(r,n), max(abs(dot(r, float2(-n.y, n.x))) - 1.2, 0.0)))); }
 return float4(lerp(a, float3(0.075, 0.05, 0.09), saturate(2.1 - d)), 1.0); }
#define RES OuL
#else
#define RES HiL
#endif
#define RESN HS
#else
// Digitised games: take the speckle out, then sharpen while enlarging
TEX(C0, SG_W, SG_H, RGBA16F)
TEX(C1, SG_W, SG_H, RGBA16F)
LIN(C1)
float4 cln(sampler2D s, int2 c) { float3 a = N(s, c).rgb, t = float3(0,0,0); float w = 0.0; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { float3 b = N(s, c + int2(x,y)).rgb; float e = dot(abs(b - a), 1.0), k = exp(-float(x*x+y*y) / 3.5 - e * e / 0.0035); t += b * k; w += k; } return float4(t / w, 1.0); }
float4 CleanA(ARGS) : SV_Target { return cln(Lo, int2(pos.xy)); }
float4 CleanB(ARGS) : SV_Target { return cln(C0, int2(pos.xy)); }
// Edge-aware enlarging: blur along an edge, never across it
TEX(Up, HW, HH, RGBA8)
LIN(Up)
float4 UpPS(ARGS) : SV_Target { float2 p = pos.xy / 4.0 - 0.5; int2 b = int2(floor(p)); float2 f = p - floor(p); float3 g = float3(0,0,0);
 for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { int2 c = b + int2(i,j); float w = (i == 0 ? 1.0 - f.x : f.x) * (j == 0 ? 1.0 - f.y : f.y); float x = dot(N(C1, c + int2(1,0)).rgb - N(C1, c - int2(1,0)).rgb, LUM), y = dot(N(C1, c + int2(0,1)).rgb - N(C1, c - int2(0,1)).rgb, LUM); g += w * float3(x*x, y*y, x*y); }
 float th = 0.5 * atan2(2.0 * g.z, g.x - g.y), st = saturate(sqrt(g.x + g.y) * 6.0) * saturate(length(float2(g.x - g.y, 2.0 * g.z)) / (g.x + g.y + 1e-5)); float2 n = float2(cos(th), sin(th)); float3 s = float3(0,0,0), lo = float3(9,9,9), hi = float3(0,0,0); float w = 0.0;
 for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) { float2 d = float2(x,y) - f; float3 c = N(C1, b + int2(x,y)).rgb; float u = dot(d, n) * lerp(1.0, 1.25, st), v = dot(d, float2(-n.y, n.x)) * lerp(1.0, 0.72, st), r = sqrt(u*u + v*v), k = r < 2.0 ? (r < 1.0 ? 1.0 + r*r*(-2.35 + 1.35*r) : -0.65 * (r*(r*(r - 5.0) + 8.0) - 4.0)) : 0.0; s += c * k; w += k; if (x >= 0 && x < 2 && y >= 0 && y < 2) { lo = min(lo, c); hi = max(hi, c); } }
 return float4(clamp(s / w, lo - 0.02, hi + 0.02), 1.0); }
#define RES UpL
#define RESN HS
#endif

float hs(float2 p, float z) { float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973) + z * 0.0371); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z) - 0.5; }
float gn(float2 p, float z) { float2 i = floor(p), f = frac(p); f = f*f*(3.0 - 2.0*f); return lerp(lerp(hs(i,z), hs(i+float2(1,0),z), f.x), lerp(hs(i+float2(0,1),z), hs(i+1.0,z), f.x), f.y); }
float3 cub(float2 u) { float2 S = float2(RESN), p = u*S - 0.5, f = frac(p), b = floor(p) + 0.5, a = f*(-0.5+f*(1.0-0.5*f)), e = 1.0+f*f*(-2.5+1.5*f), g = f*(0.5+f*(2.0-1.5*f)), d = f*f*(-0.5+0.5*f), m = e+g, A = (b-1.0)/S, M = (b+g/m)/S, D = (b+2.0)/S;
 float3 c = tex2Dlod(RES,float4(M.x,A.y,0,0)).rgb*m.x*a.y + tex2Dlod(RES,float4(A.x,M.y,0,0)).rgb*a.x*m.y + tex2Dlod(RES,float4(M,0,0)).rgb*m.x*m.y + tex2Dlod(RES,float4(D.x,M.y,0,0)).rgb*d.x*m.y + tex2Dlod(RES,float4(M.x,D.y,0,0)).rgb*m.x*d.y; return c / (m.x*a.y+a.x*m.y+m.x*m.y+d.x*m.y+m.x*d.y); }
float4 ShowPS(ARGS) : SV_Target { float2 R = float2(SG_RW, SG_RH), u = (pos.xy - float2(SG_RX, SG_RY)) / R; float4 back = tex2Dfetch(Back, int2(pos.xy), 0); if (any(u < 0.0) || any(u >= 1.0)) return back;
 float2 st = float2(RESN) / R; float3 c; if (max(st.x, st.y) > 1.05) { c = float3(0,0,0); for (int y = 0; y < 3; y++) for (int x = 0; x < 3; x++) c += tex2Dlod(RES, float4(u + (float2(x,y) - 1.0) / 3.0 / R,0,0)).rgb; c /= 9.0; } else c = cub(u);
 float2 e = max(1.5 / float2(RESN), 1.0 / R); float3 a = tex2Dlod(RES,float4(u-float2(e.x,0),0,0)).rgb, b = tex2Dlod(RES,float4(u+float2(e.x,0),0,0)).rgb, d = tex2Dlod(RES,float4(u-float2(0,e.y),0,0)).rgb, f = tex2Dlod(RES,float4(u+float2(0,e.y),0,0)).rgb, lo = min(min(a,b),min(d,min(f,c))), hi = max(max(a,b),max(d,max(f,c)));
#if SG_PIXEL
 c = clamp(c + 0.4 * (c - (a+b+d+f) * 0.25), lo, hi);
 #if SG_SHADE
 float k = tex2Dlod(FoL, float4(u,0,0)).r * 0.7; c = lerp(c, c * lerp(float3(0.62,0.62,0.62), c / (mx3(c) + 0.05), 0.28), saturate(k));
 #endif
#else
 float3 w5 = float3(0,0,0); for (int i = 0; i < 8; i++) { float t = float(i) * 0.7854; w5 += tex2Dlod(LoL, float4(u + float2(cos(t), sin(t)) * 1.6 / float2(NS),0,0)).rgb * 0.125; } float3 dt = 0.7 * (c - (a+b+d+f) * 0.25) + 0.2 * (c - w5); c = saturate(c + 0.1 * tanh(dt / 0.1));
#endif
#if SG_NOISE
 float z = float(framecount % 997) + 1.0, l = dot(c, 0.333), w = 0.5 * (0.38 + 1.25 * sqrt(saturate(l * (1.0 - l)))) * clamp(l * 7.0, 0.2, 1.0); float2 q = u * float2(HS);
 float g = 0.13 * (gn(q * 0.85 + 200.0, z) + 0.6 * gn(q * 1.6 + 77.0, z)) + 0.19 * (gn(q * 0.36 + 40.0, z) * 0.6 + gn(q * float2(0.22, 0.6) + 160.0, z) * 0.6);
 float3 ch = float3(gn(q * float2(0.16,0.3) + 610.0, z), gn(q * float2(0.16,0.3) + 1210.0, z), gn(q * float2(0.16,0.3) + 1810.0, z)); ch -= dot(ch, 0.333); c = saturate(c + w * (g + 0.12 * ch));
#endif
#if SG_SCAN
 float y0 = frac(u.y * float(SG_H)) - 0.5; c *= lerp(1.0, lerp(exp(-y0*y0*14.0), exp(-y0*y0*5.0), dot(c, LUM)) * 1.25, 0.5);
#endif
 return float4(saturate(c), 1.0); }

#if SG_CHECK
// Fit check: draws the grid the filter is using over the untouched picture
float4 CheckPS(ARGS) : SV_Target { float2 R = float2(SG_RW, SG_RH), u = (pos.xy - float2(SG_RX, SG_RY)) / R; float4 back = tex2Dfetch(Back, int2(pos.xy), 0); if (any(u < 0.0) || any(u >= 1.0)) return float4(back.rgb * 0.5 + float3(0.35, 0.0, 0.0), 1.0);
 float2 g = frac(u * float2(NS)) * R / float2(NS); return (g.x < 1.0 || g.y < 1.0) ? float4(lerp(back.rgb, float3(0.0, 1.0, 1.0), 0.45), 1.0) : back; }
technique SpriteGlass { pass { VertexShader = VS; PixelShader = CheckPS; } }
#else
technique SpriteGlass {
 pass { VertexShader = VS; PixelShader = PickPS; RenderTarget = LoT; }
#if SG_PIXEL''')
def p(ps,*rt): O(f' pass {{ VertexShader = VS; PixelShader = {ps}; '+' '.join(f'RenderTarget{i} = {t}T;' for i,t in enumerate(rt))+' }')
O('#if SG_GRAD || SG_SHADE'); p('SeedPS','J0')
for i,d in enumerate((32,16,8,4,2,1)): p(f'Jmp{d}','J1' if i%2==0 else 'J0')
O('#endif'); p('FlatPS','G0'); O('#if SG_GRAD')
for i,n in enumerate(('Sm1','Sm2','Sm4','Sm8','Sm16','Sm32','Sm16b','Sm8b','Sm4b','Sm2b')): p(n,'G1' if i%2==0 else 'G0')
O('#endif')
for n,t,r in P: p(n,*[f'{t}{i}' for i in r])
p('ShufPS','Hi'); O('#if SG_SHADE')
for i in range(20): p(f'Rg{i}','R0' if i%2==0 else 'R1')
p('FormPS','Fo'); O('#endif\n#if SG_INK'); p('BusyPS','Bz'); p('InkA','I1'); p('InkB','I2'); p('InkC','I3'); p('InkD','I4'); p('InkE','Ou'); O('#endif\n#else'); p('CleanA','C0'); p('CleanB','C1'); p('UpPS','Up'); O('#endif'); O(' pass { VertexShader = VS; PixelShader = ShowPS; }\n}\n#endif')
open(sys.argv[2],'w').write('\n'.join(out)+'\n')
