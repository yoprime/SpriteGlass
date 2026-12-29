// SpriteGlass for Steam Deck. Settings come from the small .fx file the plugin writes.
#ifndef SG_W
 #define SG_W 256
#endif
#ifndef SG_H
 #define SG_H 224
#endif
// Where the game sits on the screen. 0: 4:3, full height. 1: square pixels, full height. 2: 4:3, whole steps. 3: square pixels, whole steps. 4: whole screen
#define SG_AUX (SG_SHADOW || SG_GLOW)
#define SG_DEPTH (SG_LIGHT || SG_FOCUS)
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
#if SG_FIT == 5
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


float3 tn(float3 x) { return x / (1.0 + abs(x)); }
float hump(float h, float c, float w) { float d = abs(frac((h - c + 180.0) / 360.0) * 360.0 - 180.0); return smoothstep(w, 0.0, d); }
#if SG_STYLE == 0
// Distance to the nearest hard edge, at the game's own size
TEX(J0, SG_W, SG_H, RGBA16F)
TEX(J1, SG_W, SG_H, RGBA16F)
float4 seed(int2 c, float thr) { float3 a = N(Lo, c).rgb; bool h = mx3(abs(a - N(Lo, c + int2(1,0)).rgb)) >= thr || mx3(abs(a - N(Lo, c - int2(1,0)).rgb)) >= thr || mx3(abs(a - N(Lo, c + int2(0,1)).rgb)) >= thr || mx3(abs(a - N(Lo, c - int2(0,1)).rgb)) >= thr; return h ? float4(float2(c), 0.0, 1.0) : float4(-9999.0, -9999.0, 9999.0, 1.0); }
float4 jump(sampler2D s, int2 c, int d) { float4 b = float4(-9999.0, -9999.0, 9999.0, 1.0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float4 q = N(s, c + d * int2(x, y)); float e = distance(q.xy, float2(c)); if (q.x >= 0.0 && e < b.z) b = float4(q.xy, e, 1.0); } return b; }
float4 SeedPS(ARGS) : SV_Target { return seed(int2(pos.xy), 0.15); }
#define JUMP(n,s,d) float4 n(ARGS) : SV_Target { return jump(s, int2(pos.xy), d); }
JUMP(Jmp32,J0,32) JUMP(Jmp16,J1,16) JUMP(Jmp8,J0,8) JUMP(Jmp4,J1,4) JUMP(Jmp2,J0,2) JUMP(Jmp1,J1,1)   // ends in J0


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


#else
TEX(G0, SG_W, SG_H, RGBA16F)
float4 FlatPS(ARGS) : SV_Target { return N(Lo, int2(pos.xy)); }
#endif
// The style network redraws the picture four times larger
TEX(A0, SG_W, SG_H, RGBA16F)
TEX(A1, SG_W, SG_H, RGBA16F)
TEX(A2, SG_W, SG_H, RGBA16F)
TEX(A3, SG_W, SG_H, RGBA16F)
TEX(B0, SG_W, SG_H, RGBA16F)
TEX(B1, SG_W, SG_H, RGBA16F)
TEX(B2, SG_W, SG_H, RGBA16F)
TEX(B3, SG_W, SG_H, RGBA16F)
#if SG_STYLE == 1
TEX(A4, SG_W, SG_H, RGBA16F)
TEX(B4, SG_W, SG_H, RGBA16F)
#endif
TEX(T0, SG_W, SG_H, RGBA16F)
TEX(T1, SG_W, SG_H, RGBA16F)
TEX(T2, SG_W, SG_H, RGBA16F)
TEX(T3, SG_W, SG_H, RGBA16F)
TEX(T4, SG_W, SG_H, RGBA16F)
TEX(T5, SG_W, SG_H, RGBA16F)
TEX(T6, SG_W, SG_H, RGBA16F)
TEX(T7, SG_W, SG_H, RGBA16F)
TEX(T8, SG_W, SG_H, RGBA16F)
TEX(T9, SG_W, SG_H, RGBA16F)
TEX(T10, SG_W, SG_H, RGBA16F)
TEX(T11, SG_W, SG_H, RGBA16F)
#if SG_STYLE == 0
#include "SpriteGlass_Px.fxh"
#endif
#if SG_STYLE == 1
#include "SpriteGlass_Ar.fxh"
#endif
#if SG_STYLE == 2
#include "SpriteGlass_Ph.fxh"
#endif
TEX(Hi, HW, HH, RGBA8)
LIN(Hi)
float4 ShufPS(ARGS) : SV_Target { int2 h = int2(pos.xy), c = h / 4, s = h - c * 4; float4 r, g, b;
 if (s.y == 0) { r = tex2Dfetch(T0,c,0); g = tex2Dfetch(T4,c,0); b = tex2Dfetch(T8,c,0); } else if (s.y == 1) { r = tex2Dfetch(T1,c,0); g = tex2Dfetch(T5,c,0); b = tex2Dfetch(T9,c,0); }
 else if (s.y == 2) { r = tex2Dfetch(T2,c,0); g = tex2Dfetch(T6,c,0); b = tex2Dfetch(T10,c,0); } else { r = tex2Dfetch(T3,c,0); g = tex2Dfetch(T7,c,0); b = tex2Dfetch(T11,c,0); }
 float4 m = float4(s.x == 0, s.x == 1, s.x == 2, s.x == 3); return float4(saturate(tex2Dfetch(G0, c, 0).rgb + float3(dot(r, m), dot(g, m), dot(b, m))), 1.0); }


#if SG_STYLE == 3
TEX(A4, SG_W, SG_H, RGBA16F)
TEX(A5, SG_W, SG_H, RGBA16F)
TEX(A6, SG_W, SG_H, RGBA16F)
TEX(A7, SG_W, SG_H, RGBA16F)
TEX(B4, SG_W, SG_H, RGBA16F)
TEX(B5, SG_W, SG_H, RGBA16F)
TEX(B6, SG_W, SG_H, RGBA16F)
TEX(B7, SG_W, SG_H, RGBA16F)
TEX(T12, SG_W, SG_H, RGBA16F)
TEX(T13, SG_W, SG_H, RGBA16F)
TEX(T14, SG_W, SG_H, RGBA16F)
TEX(T15, SG_W, SG_H, RGBA16F)
TEX(T16, SG_W, SG_H, RGBA16F)
TEX(T17, SG_W, SG_H, RGBA16F)
TEX(T18, SG_W, SG_H, RGBA16F)
TEX(T19, SG_W, SG_H, RGBA16F)
TEX(T20, SG_W, SG_H, RGBA16F)
TEX(T21, SG_W, SG_H, RGBA16F)
TEX(T22, SG_W, SG_H, RGBA16F)
TEX(T23, SG_W, SG_H, RGBA16F)
TEX(T24, SG_W, SG_H, RGBA16F)
TEX(T25, SG_W, SG_H, RGBA16F)
TEX(T26, SG_W, SG_H, RGBA16F)
TEX(T27, SG_W, SG_H, RGBA16F)
TEX(T28, SG_W, SG_H, RGBA16F)
TEX(T29, SG_W, SG_H, RGBA16F)
TEX(T30, SG_W, SG_H, RGBA16F)
TEX(T31, SG_W, SG_H, RGBA16F)
TEX(Cl, SG_W, SG_H, RGBA8)
TEX(P0, HW, HH, RGBA8)
TEX(P1, HW, HH, RGBA8)
TEX(P2, HW, HH, RGBA8)
TEX(Vo, BUFFER_WIDTH, BUFFER_HEIGHT, RGBA8)
LIN(Vo)
#if SG_LITE
#include "SpriteGlass_Vs.fxh"
#else
#include "SpriteGlass_Ve.fxh"
#endif
// Chances that this quarter-pixel spot belongs to each of the 9 game pixels around it
void ProbPS(ARGS, out float4 o0 : SV_Target0, out float4 o1 : SV_Target1, out float4 o2 : SV_Target2) { int2 h = int2(pos.xy), c = h / 4, s = h - c * 4; float4 m = float4(s.x == 0 ? 1.0 : 0.0, s.x == 1 ? 1.0 : 0.0, s.x == 2 ? 1.0 : 0.0, s.x == 3 ? 1.0 : 0.0); float3 a, b, d;
 if (s.y == 0) { a = float3(dot(tex2Dfetch(T0, c, 0), m), dot(tex2Dfetch(T1, c, 0), m), dot(tex2Dfetch(T2, c, 0), m)); b = float3(dot(tex2Dfetch(T3, c, 0), m), 0.0, dot(tex2Dfetch(T4, c, 0), m)); d = float3(dot(tex2Dfetch(T5, c, 0), m), dot(tex2Dfetch(T6, c, 0), m), dot(tex2Dfetch(T7, c, 0), m)); }
 else if (s.y == 1) { a = float3(dot(tex2Dfetch(T8, c, 0), m), dot(tex2Dfetch(T9, c, 0), m), dot(tex2Dfetch(T10, c, 0), m)); b = float3(dot(tex2Dfetch(T11, c, 0), m), 0.0, dot(tex2Dfetch(T12, c, 0), m)); d = float3(dot(tex2Dfetch(T13, c, 0), m), dot(tex2Dfetch(T14, c, 0), m), dot(tex2Dfetch(T15, c, 0), m)); }
 else if (s.y == 2) { a = float3(dot(tex2Dfetch(T16, c, 0), m), dot(tex2Dfetch(T17, c, 0), m), dot(tex2Dfetch(T18, c, 0), m)); b = float3(dot(tex2Dfetch(T19, c, 0), m), 0.0, dot(tex2Dfetch(T20, c, 0), m)); d = float3(dot(tex2Dfetch(T21, c, 0), m), dot(tex2Dfetch(T22, c, 0), m), dot(tex2Dfetch(T23, c, 0), m)); }
 else { a = float3(dot(tex2Dfetch(T24, c, 0), m), dot(tex2Dfetch(T25, c, 0), m), dot(tex2Dfetch(T26, c, 0), m)); b = float3(dot(tex2Dfetch(T27, c, 0), m), 0.0, dot(tex2Dfetch(T28, c, 0), m)); d = float3(dot(tex2Dfetch(T29, c, 0), m), dot(tex2Dfetch(T30, c, 0), m), dot(tex2Dfetch(T31, c, 0), m)); }
 float t = max(max(mx3(a), mx3(b)), mx3(d)); a = exp(a - t); b = exp(b - t); d = exp(d - t); t = 1.0 / (dot(a, 1.0.xxx) + dot(b, 1.0.xxx) + dot(d, 1.0.xxx)); o0 = float4(a * t, 1.0); o1 = float4(b * t, 1.0); o2 = float4(d * t, 1.0); }
// Draws the shapes at the screen's own resolution: the colour with the most say wins outright, so edges are sharp curves, while similar tones blend softly
#define SIM(d,k) max(1.0 - (d) * (k), 0.0)
float4 DrawPS(ARGS) : SV_Target { float2 u = (pos.xy - float2(SG_RX, SG_RY)) / float2(SG_RW, SG_RH); if (any(u < 0.0) || any(u >= 1.0)) return float4(0,0,0,1);
 float2 g = u * float2(HS) - 0.5; int2 b = int2(floor(g)), z = int2(floor(float2(b) / 4.0)) - 1; float2 f = g - float2(b), l = u * float2(NS) - 0.5 - float2(z);
 float3 c0 = N(Cl, z + int2(0,0)).rgb, c1 = N(Cl, z + int2(1,0)).rgb, c2 = N(Cl, z + int2(2,0)).rgb, c3 = N(Cl, z + int2(3,0)).rgb;
 float3 c4 = N(Cl, z + int2(0,1)).rgb, c5 = N(Cl, z + int2(1,1)).rgb, c6 = N(Cl, z + int2(2,1)).rgb, c7 = N(Cl, z + int2(3,1)).rgb;
 float3 c8 = N(Cl, z + int2(0,2)).rgb, c9 = N(Cl, z + int2(1,2)).rgb, c10 = N(Cl, z + int2(2,2)).rgb, c11 = N(Cl, z + int2(3,2)).rgb;
 float3 c12 = N(Cl, z + int2(0,3)).rgb, c13 = N(Cl, z + int2(1,3)).rgb, c14 = N(Cl, z + int2(2,3)).rgb, c15 = N(Cl, z + int2(3,3)).rgb;
 float3 lo = min(min(min(c0,c1),min(c2,c3)),min(min(c4,c5),min(c6,c7))), hi = max(max(max(c0,c1),max(c2,c3)),max(max(c4,c5),max(c6,c7))); lo = min(lo, min(min(min(c8,c9),min(c10,c11)),min(min(c12,c13),min(c14,c15)))); hi = max(hi, max(max(max(c8,c9),max(c10,c11)),max(max(c12,c13),max(c14,c15))));
 if (mx3(hi - lo) < 0.012) return float4(c5, 1.0);
 float4 m0 = 0.0.xxxx, m1 = m0, m2 = m0, m3 = m0; float3 p, q, r;
 { int2 s = clamp(b + int2(0,0), int2(0,0), HS - 1), k = s / 4 - 1 - z; float w = (1.0 - f.x) * (1.0 - f.y); p = tex2Dfetch(P0, s, 0).rgb * w; q = tex2Dfetch(P1, s, 0).rgb * w; r = tex2Dfetch(P2, s, 0).rgb * w; float4 A = k.x > 0 ? float4(0.0, p) : float4(p, 0.0), B = k.x > 0 ? float4(0.0, q) : float4(q, 0.0), D = k.x > 0 ? float4(0.0, r) : float4(r, 0.0); if (k.y > 0) { m1 += A; m2 += B; m3 += D; } else { m0 += A; m1 += B; m2 += D; } }
 { int2 s = clamp(b + int2(1,0), int2(0,0), HS - 1), k = s / 4 - 1 - z; float w = f.x * (1.0 - f.y); p = tex2Dfetch(P0, s, 0).rgb * w; q = tex2Dfetch(P1, s, 0).rgb * w; r = tex2Dfetch(P2, s, 0).rgb * w; float4 A = k.x > 0 ? float4(0.0, p) : float4(p, 0.0), B = k.x > 0 ? float4(0.0, q) : float4(q, 0.0), D = k.x > 0 ? float4(0.0, r) : float4(r, 0.0); if (k.y > 0) { m1 += A; m2 += B; m3 += D; } else { m0 += A; m1 += B; m2 += D; } }
 { int2 s = clamp(b + int2(0,1), int2(0,0), HS - 1), k = s / 4 - 1 - z; float w = (1.0 - f.x) * f.y; p = tex2Dfetch(P0, s, 0).rgb * w; q = tex2Dfetch(P1, s, 0).rgb * w; r = tex2Dfetch(P2, s, 0).rgb * w; float4 A = k.x > 0 ? float4(0.0, p) : float4(p, 0.0), B = k.x > 0 ? float4(0.0, q) : float4(q, 0.0), D = k.x > 0 ? float4(0.0, r) : float4(r, 0.0); if (k.y > 0) { m1 += A; m2 += B; m3 += D; } else { m0 += A; m1 += B; m2 += D; } }
 { int2 s = clamp(b + int2(1,1), int2(0,0), HS - 1), k = s / 4 - 1 - z; float w = f.x * f.y; p = tex2Dfetch(P0, s, 0).rgb * w; q = tex2Dfetch(P1, s, 0).rgb * w; r = tex2Dfetch(P2, s, 0).rgb * w; float4 A = k.x > 0 ? float4(0.0, p) : float4(p, 0.0), B = k.x > 0 ? float4(0.0, q) : float4(q, 0.0), D = k.x > 0 ? float4(0.0, r) : float4(r, 0.0); if (k.y > 0) { m1 += A; m2 += B; m3 += D; } else { m0 += A; m1 += B; m2 += D; } }
 float4 r0 = float4(c0.r, c1.r, c2.r, c3.r);
 float4 r1 = float4(c4.r, c5.r, c6.r, c7.r);
 float4 r2 = float4(c8.r, c9.r, c10.r, c11.r);
 float4 r3 = float4(c12.r, c13.r, c14.r, c15.r);
 float4 g0 = float4(c0.g, c1.g, c2.g, c3.g);
 float4 g1 = float4(c4.g, c5.g, c6.g, c7.g);
 float4 g2 = float4(c8.g, c9.g, c10.g, c11.g);
 float4 g3 = float4(c12.g, c13.g, c14.g, c15.g);
 float4 b0 = float4(c0.b, c1.b, c2.b, c3.b);
 float4 b1 = float4(c4.b, c5.b, c6.b, c7.b);
 float4 b2 = float4(c8.b, c9.b, c10.b, c11.b);
 float4 b3 = float4(c12.b, c13.b, c14.b, c15.b);
 float4 gx = exp(-1.3 * (l.x - float4(0,1,2,3)) * (l.x - float4(0,1,2,3))), gy = exp(-1.3 * (l.y - float4(0,1,2,3)) * (l.y - float4(0,1,2,3)));
 float s0 = 0.0; float3 q0 = c0; if (m0[0] > 0.03) { float3 c = c0; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s0 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q0 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s1 = 0.0; float3 q1 = c1; if (m0[1] > 0.03) { float3 c = c1; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s1 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q1 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s2 = 0.0; float3 q2 = c2; if (m0[2] > 0.03) { float3 c = c2; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s2 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q2 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s3 = 0.0; float3 q3 = c3; if (m0[3] > 0.03) { float3 c = c3; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s3 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q3 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s4 = 0.0; float3 q4 = c4; if (m1[0] > 0.03) { float3 c = c4; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s4 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q4 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s5 = 0.0; float3 q5 = c5; if (m1[1] > 0.03) { float3 c = c5; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s5 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q5 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s6 = 0.0; float3 q6 = c6; if (m1[2] > 0.03) { float3 c = c6; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s6 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q6 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s7 = 0.0; float3 q7 = c7; if (m1[3] > 0.03) { float3 c = c7; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s7 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q7 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s8 = 0.0; float3 q8 = c8; if (m2[0] > 0.03) { float3 c = c8; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s8 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q8 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s9 = 0.0; float3 q9 = c9; if (m2[1] > 0.03) { float3 c = c9; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s9 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q9 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s10 = 0.0; float3 q10 = c10; if (m2[2] > 0.03) { float3 c = c10; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s10 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q10 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s11 = 0.0; float3 q11 = c11; if (m2[3] > 0.03) { float3 c = c11; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s11 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q11 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s12 = 0.0; float3 q12 = c12; if (m3[0] > 0.03) { float3 c = c12; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s12 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q12 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s13 = 0.0; float3 q13 = c13; if (m3[1] > 0.03) { float3 c = c13; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s13 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q13 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s14 = 0.0; float3 q14 = c14; if (m3[2] > 0.03) { float3 c = c14; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s14 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q14 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float s15 = 0.0; float3 q15 = c15; if (m3[3] > 0.03) { float3 c = c15; float4 d0 = (r0-c.r)*(r0-c.r)+(g0-c.g)*(g0-c.g)+(b0-c.b)*(b0-c.b); float4 d1 = (r1-c.r)*(r1-c.r)+(g1-c.g)*(g1-c.g)+(b1-c.b)*(b1-c.b); float4 d2 = (r2-c.r)*(r2-c.r)+(g2-c.g)*(g2-c.g)+(b2-c.b)*(b2-c.b); float4 d3 = (r3-c.r)*(r3-c.r)+(g3-c.g)*(g3-c.g)+(b3-c.b)*(b3-c.b); s15 = dot(m0, SIM(d0, 35.0)) + dot(m1, SIM(d1, 35.0)) + dot(m2, SIM(d2, 35.0)) + dot(m3, SIM(d3, 35.0)); d0 = SIM(d0, SG_BLEND_Q); d0 = d0 * d0 * gx * gy[0]; d1 = SIM(d1, SG_BLEND_Q); d1 = d1 * d1 * gx * gy[1]; d2 = SIM(d2, SG_BLEND_Q); d2 = d2 * d2 * gx * gy[2]; d3 = SIM(d3, SG_BLEND_Q); d3 = d3 * d3 * gx * gy[3]; q15 = float3(dot(d0, r0) + dot(d1, r1) + dot(d2, r2) + dot(d3, r3), dot(d0, g0) + dot(d1, g1) + dot(d2, g2) + dot(d3, g3), dot(d0, b0) + dot(d1, b1) + dot(d2, b2) + dot(d3, b3)) / (dot(d0, 1.0.xxxx) + dot(d1, 1.0.xxxx) + dot(d2, 1.0.xxxx) + dot(d3, 1.0.xxxx)); }
 float t = max(max(max(max(max(max(max(max(max(max(max(max(max(max(max(s0, s1), s2), s3), s4), s5), s6), s7), s8), s9), s10), s11), s12), s13), s14), s15), w, W = 0.0; float3 c = float3(0,0,0);
 w = m0[0] > 0.03 ? m0[0] * exp(9.0 * (s0 - t)) : 0.0; c += w * q0; W += w;
 w = m0[1] > 0.03 ? m0[1] * exp(9.0 * (s1 - t)) : 0.0; c += w * q1; W += w;
 w = m0[2] > 0.03 ? m0[2] * exp(9.0 * (s2 - t)) : 0.0; c += w * q2; W += w;
 w = m0[3] > 0.03 ? m0[3] * exp(9.0 * (s3 - t)) : 0.0; c += w * q3; W += w;
 w = m1[0] > 0.03 ? m1[0] * exp(9.0 * (s4 - t)) : 0.0; c += w * q4; W += w;
 w = m1[1] > 0.03 ? m1[1] * exp(9.0 * (s5 - t)) : 0.0; c += w * q5; W += w;
 w = m1[2] > 0.03 ? m1[2] * exp(9.0 * (s6 - t)) : 0.0; c += w * q6; W += w;
 w = m1[3] > 0.03 ? m1[3] * exp(9.0 * (s7 - t)) : 0.0; c += w * q7; W += w;
 w = m2[0] > 0.03 ? m2[0] * exp(9.0 * (s8 - t)) : 0.0; c += w * q8; W += w;
 w = m2[1] > 0.03 ? m2[1] * exp(9.0 * (s9 - t)) : 0.0; c += w * q9; W += w;
 w = m2[2] > 0.03 ? m2[2] * exp(9.0 * (s10 - t)) : 0.0; c += w * q10; W += w;
 w = m2[3] > 0.03 ? m2[3] * exp(9.0 * (s11 - t)) : 0.0; c += w * q11; W += w;
 w = m3[0] > 0.03 ? m3[0] * exp(9.0 * (s12 - t)) : 0.0; c += w * q12; W += w;
 w = m3[1] > 0.03 ? m3[1] * exp(9.0 * (s13 - t)) : 0.0; c += w * q13; W += w;
 w = m3[2] > 0.03 ? m3[2] * exp(9.0 * (s14 - t)) : 0.0; c += w * q14; W += w;
 w = m3[3] > 0.03 ? m3[3] * exp(9.0 * (s15 - t)) : 0.0; c += w * q15; W += w;
 return float4(c / max(W, 1e-5), 1.0); }
#endif
#if SG_AUX
// Reads the scene: body shading, who is a character, the game's own flat shadow, and what glows
TEX(E0, SG_W, SG_H, RGBA16F)
TEX(E1, SG_W, SG_H, RGBA16F)
TEX(E2, SG_W, SG_H, RGBA16F)
TEX(E3, SG_W, SG_H, RGBA16F)
TEX(K0, SG_W, SG_H, RGBA16F)
TEX(K1, SG_W, SG_H, RGBA16F)
TEX(K2, SG_W, SG_H, RGBA16F)
TEX(K3, SG_W, SG_H, RGBA16F)
TEX(X0, SG_W, SG_H, RGBA16F)
#include "SpriteGlass_Sc.fxh"
#endif
#if SG_DEPTH
// How near everything is, judged on a small copy
#define DH 64
#define DW ((SG_W * 64 + SG_H / 2) / SG_H)
#define DS int2(DW,DH)
TEX(Zi, DW, DH, RGBA8)
TEX(Q0, DW, DH, RGBA16F)
TEX(Y0, DW, DH, RGBA16F)
TEX(Y1, DW, DH, RGBA16F)
TEX(Y2, DW, DH, RGBA16F)
TEX(Z0, DW, DH, RGBA16F)
TEX(Z1, DW, DH, RGBA16F)
TEX(Z2, DW, DH, RGBA16F)
float4 ZInPS(ARGS) : SV_Target { float2 k = float2(NS) / float2(DS), a = (pos.xy - 0.5) * k; float3 s = float3(0,0,0); for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) s += tex2Dfetch(Lo, clamp(int2(a + (float2(x,y) + 0.5) * 0.25 * k), int2(0,0), NS - 1), 0).rgb; return float4(s / 16.0, 1.0); }
#include "SpriteGlass_De.fxh"
#endif
#if SG_STYLE == 0 && SG_FORM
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
#if SG_STYLE == 0 && SG_INK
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

#define PIC OuL
#define PICN Ou
#else
#define PIC HiL
#define PICN Hi
#endif

#if SG_EDGE
// Crisp edges: follow the dark side of every contour with a thin line of its own colour, and steepen the edge itself
TEX(F1, HW, HH, RGBA8)
LIN(F1)
TEX(F2, HW, HH, RGBA16F)
LIN(F2)
TEX(F3, HW, HH, RGBA16F)
TEX(F4, HW, HH, RGBA8)
LIN(F4)
TEX(Tx, SG_W, SG_H, RGBA16F)
#define EP (1.0 / float2(HS))
float4 TexturePS(ARGS) : SV_Target { int2 c = int2(pos.xy); float n = 0.0; for (int y = -3; y <= 3; y += 2) for (int x = -3; x <= 3; x += 2) { float3 e = N(Lo, c + int2(x,y)).rgb; n += step(0.1, length(e - N(Lo, c + int2(x+1,y)).rgb)) + step(0.1, length(e - N(Lo, c + int2(x,y+1)).rgb)); } return float4(1.0 - 0.75 * smoothstep(13.0, 23.0, n), 0.0, 0.0, 1.0); }
float3 PX(float2 p) { return tex2Dlod(PIC, float4(p,0,0)).rgb; }
float4 EdA(ARGS) : SV_Target { float2 p = pos.xy * EP, o = 1.2 * EP; return float4(PX(p) * 0.2 + 0.2 * (PX(p + o) + PX(p - o) + PX(p + float2(o.x,-o.y)) + PX(p + float2(-o.x,o.y))), 1.0); }
float4 EdB(ARGS) : SV_Target { int2 c = int2(pos.xy); float3 a = Hf(F1,c+int2(-1,-1)).rgb, b = Hf(F1,c+int2(0,-1)).rgb, d = Hf(F1,c+int2(1,-1)).rgb, e = Hf(F1,c+int2(-1,0)).rgb, f = Hf(F1,c+int2(1,0)).rgb, g = Hf(F1,c+int2(-1,1)).rgb, h = Hf(F1,c+int2(0,1)).rgb, i = Hf(F1,c+int2(1,1)).rgb; float3 x = (d+2.0*f+i-a-2.0*e-g)*0.125, y = (g+2.0*h+i-a-2.0*b-d)*0.125; return float4(dot(x,x)*64.0, dot(y,y)*64.0, dot(x,y)*64.0, 1.0); }
float4 EdC(ARGS) : SV_Target { float2 p = pos.xy * EP; float3 j = float3(0,0,0); for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) j += exp(-float(x*x+y*y) / 1.5) * tex2Dlod(F2L, float4(p + float2(x,y) * 2.0 * EP,0,0)).xyz;
 if (j.x + j.y < 0.02) return float4(0.0, 0.0, 0.0, 1.0); float t = 0.5 * atan2(2.0 * j.z, j.x - j.y), a = 0.0, b = 0.0, u = 0.0, v = 0.0; float2 n = float2(cos(t), sin(t)) * EP;
 for (int i = -5; i <= 5; i++) { float f = float(i) * 1.3, q = dot(PX(p + n * f), LUM), g = exp(-f*f/2.4), h = exp(-f*f/18.0); a += q*g; u += g; b += q*h; v += h; } return float4(b/v - a/u, t, tex2Dfetch(Tx, int2(pos.xy) / 4, 0).x, 1.0); }
float4 EdD(ARGS) : SV_Target { float2 p = pos.xy; float4 a = Hf(F3, int2(p)); float3 c = Hf(PICN, int2(p)).rgb, lo = c, hi = c; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { float3 e = Hf(PICN, int2(p) + 2 * int2(x,y)).rgb; lo = min(lo, e); hi = max(hi, e); } c = clamp(c + 2.2 * SG_EDGE_K * (c - Hf(F1, int2(p)).rgb), lo, hi);
 if (a.z <= 0.0) return float4(c, 1.0); float s = a.x * 1.5, w = 1.5; for (int d = -1; d <= 1; d += 2) { float2 q = p, u = float2(-sin(a.y), cos(a.y)) * float(d); for (int i = 1; i <= 4; i++) { q += u * 2.0; float4 e = Hf(F3, int2(q)); float g = exp(-float(i*i) / 8.0) * step(0.01, e.z); s += e.x * g; w += g; if (e.z > 0.01) { float2 v = float2(-sin(e.y), cos(e.y)); u = dot(v,u) < 0.0 ? -v : v; } } }
 float l = smoothstep(0.022 - 0.01 * SG_EDGE_K, 0.052 - 0.016 * SG_EDGE_K, s / w) * a.z * min(SG_EDGE_K * 1.3, 1.0); float3 dk = c * lerp((0.34 - 0.14 * SG_EDGE_K).xxx, 0.42 * c / (mx3(c) + 0.04), 0.4); return float4(lerp(c, dk, l * 0.92), 1.0); }
#define RES F4L
#else
#define RES PIC
#endif
#define RESN HS
#if SG_STYLE == 3
float3 RS(float2 u) { return tex2Dlod(VoL, float4((float2(SG_RX, SG_RY) + clamp(u, 0.0, 1.0) * float2(SG_RW, SG_RH)) / float2(BUFFER_WIDTH, BUFFER_HEIGHT),0,0)).rgb; }
#else
float3 RS(float2 u) { return tex2Dlod(RES, float4(u,0,0)).rgb; }
#endif

#if SG_AUX
TEX(S0, SG_W, SG_H, RGBA16F)
LIN(S0)
#define SGM(x) (1.0 / (1.0 + exp(-4.0 * (x))))
// Tidy the network's answers: a cast shadow needs a definite character close by, and the old flat shadow is one single colour
float4 ShaPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float4 a = N(X0, c); float f = SGM(a.y), nr = 0.0, fb = 0.0; for (int y = -14; y <= 6; y += 4) for (int x = -12; x <= 12; x += 4) { float4 e = N(X0, c + int2(x,y)); nr += smoothstep(0.55, 0.85, SGM(e.y)); fb += smoothstep(0.5, 0.8, SGM(e.z)); }
 float ok = smoothstep(1.5, 5.5, nr) * (0.45 + 0.55 * smoothstep(0.8, 3.5, fb)), s = a.x * lerp(ok, 1.0, smoothstep(0.35, 0.6, f)), b = 0.0; float3 q = N(Lo, c).rgb;
 if (dot(q, 0.333) < 0.55 && f < 0.95) { float sum = 0.0, most = 0.0, who = 0.0; for (int y = -6; y <= 6; y += 2) for (int x = -52; x <= 52; x += 4) { int2 g = c + int2(x,y); float3 d = N(Lo, g).rgb - q; float z = exp(-dot(d,d) / 0.0025); sum += z * smoothstep(0.5, 0.85, SGM(N(X0, g).z)); most += z; }
  if (sum > 1.0) { for (int y = -26; y <= 2; y += 4) for (int x = -36; x <= 36; x += 8) who += smoothstep(0.55, 0.85, SGM(N(X0, c + int2(x,y)).y)); b = smoothstep(0.12, 0.3, sum / max(most, 1.0)) * smoothstep(1.2, 3.6, sum) * smoothstep(0.4, 2.0, who) * smoothstep(0.55, 0.4, dot(q, 0.333)); } }
 return float4(clamp(s + 1.0, 0.3, 1.2), f, b * (1.0 - smoothstep(0.75, 0.95, f)), a.w); }
#endif
#if SG_SHADOW
TEX(U0, SG_W, SG_H, RGBA16F)
LIN(U0)
TEX(U1, SG_W, SG_H, RGBA16F)
float4 FloPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float w = 1.0; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { float4 s = N(S0, c + int2(x,y)); w = min(w, 1.0 - smoothstep(0.15, 0.4, max(s.y, s.z))); } return float4(N(Lo, c).rgb, 1.0) * (w + 1e-4); }
float4 FloH(ARGS) : SV_Target { int2 c = int2(pos.xy); float4 s = float4(0,0,0,0); for (int i = -34; i <= 34; i += 2) s += N(U0, c + int2(i,0)) * exp(-float(i*i) / 392.0) * 0.1; return s; }
float4 FloV(ARGS) : SV_Target { int2 c = int2(pos.xy); float4 s = float4(0,0,0,0); for (int i = -7; i <= 7; i++) s += N(U1, c + int2(0,i)) * exp(-float(i*i) / 18.0) * 0.3; return s; }
#endif

#if SG_GLOW
// Glow: only things with a bright heart whose colours aren't shared with whatever is beside them
TEX(V0, SG_W, SG_H, RGBA16F)
TEX(V1, SG_W, SG_H, RGBA16F)
LIN(V1)
TEX(V2, SG_W, SG_H, RGBA16F)
TEX(V3, SG_W, SG_H, RGBA16F)
LIN(V3)
TEX(V4, SG_W, SG_H, RGBA16F)
LIN(V4)
TEX(V5, SG_W, SG_H, RGBA16F)
LIN(V5)
float4 OwnPS(ARGS) : SV_Target { int2 c = int2(pos.xy); if (N(S0, c).w < 0.0) return float4(0,0,0,0); float3 q = N(Lo, c).rgb; float a = 0.0, b = 0.0; for (int y = -21; y <= 21; y += 3) for (int x = -21; x <= 21; x += 3) { int2 g = c + int2(x,y); float3 d = N(Lo, g).rgb - q; float s = exp(-dot(d,d) / 0.006), l = N(S0, g).w; if (l > 0.0) a += s; else if (l < -0.25) b += s; } return float4(b / (a + b + 0.01), 1.0, 0.0, 1.0); }
float4 EmitPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float s = 0.0; for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) s += SGM(N(S0, c + int2(x,y)).w) / 9.0; if (s < 0.45) return float4(0,0,0,1);
 float hot = 0.0, bd = 0.0; float2 w = float2(0,0); for (int y = -9; y <= 9; y += 3) for (int x = -9; x <= 9; x += 3) { int2 g = c + int2(x,y); w += N(V0, g).xy; if (N(S0, g).w > 0.0) hot = max(hot, dot(N(Lo, g).rgb, float3(0.36,0.42,0.22))); if (max(abs(x), abs(y)) < 5) bd += N(S0, g).y / 9.0; }
 float3 q = N(Lo, c).rgb; float f = smoothstep(0.45, 0.75, s) * smoothstep(0.3, 0.75, mx3(q)) * smoothstep(0.62, 0.72, hot) * (1.0 - smoothstep(0.3 - 0.1 * bd, 0.5 - 0.1 * bd, w.x / max(w.y, 1.0))); return float4(q * q * f, 1.0); }
float3 blr(sampler2D t, int2 c, int2 d, int r, int st, float sg) { float3 s = float3(0,0,0); float w = 0.0; for (int i = -r; i <= r; i += st) { int2 q = c + d * i; float g = exp(-float(i*i) / (2.0 * sg * sg)); w += g; if (q.x >= 0 && q.y >= 0 && q.x < SG_W && q.y < SG_H) s += tex2Dfetch(t, q, 0).rgb * g; } return s / w; }
#define BLR(n,t,d,r,st,sg) float4 n(ARGS) : SV_Target { return float4(blr(t, int2(pos.xy), d, r, st, sg), 1.0); }
BLR(BlA,V1,int2(1,0),4,1,1.6) BLR(BlB,V2,int2(0,1),4,1,1.6) BLR(BlC,V3,int2(1,0),12,1,5.0) BLR(BlD,V2,int2(0,1),12,1,5.0) BLR(BlE,V4,int2(1,0),36,3,15.0) BLR(BlF,V2,int2(0,1),36,3,15.0)
#endif

#if SG_DEPTH
TEX(D0, SG_W, SG_H, RGBA16F)
LIN(D0)
TEX(D1, SG_W, SG_H, RGBA16F)
float4 ZUpPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float3 g = N(Lo, c).rgb; float2 p = pos.xy / float2(NS) * float2(DS) - 0.5; int2 f = int2(floor(p)); float s = 0.0, w = 0.0; for (int y = -1; y <= 2; y++) for (int x = -1; x <= 2; x++) { int2 q = clamp(f + int2(x,y), int2(0,0), DS - 1); float3 d = tex2Dfetch(Zi, q, 0).rgb - g; float2 r = float2(f + int2(x,y)) - p; float k = exp(-dot(r,r) * 0.6 - dot(d,d) * 22.0) + 1e-4; s += k * saturate(tex2Dfetch(Q0, q, 0).x + 0.5); w += k; } return float4(s / w, dot(g, LUM), 0.0, 1.0); }
float4 zfix(sampler2D t, int2 c, int dl) { float3 g = N(Lo, c).rgb; float s = 0.0, w = 0.0; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { int2 q = c + dl * int2(x,y); float3 d = N(Lo, q).rgb - g; float k = exp(-float(x*x+y*y) * 0.3 - dot(d,d) * 30.0); s += k * N(t, q).x; w += k; } return float4(s / w, dot(g, LUM), 0.0, 1.0); }
float4 ZFixA(ARGS) : SV_Target { return zfix(D0, int2(pos.xy), 2); }
float4 ZFixB(ARGS) : SV_Target { return zfix(D1, int2(pos.xy), 1); }
#endif
#if SG_LIGHT
TEX(L0, SG_W, SG_H, RGBA16F)
TEX(L2, SG_W, SG_H, RGBA16F)
LIN(L2)
TEX(L3, SG_W, SG_H, RGBA16F)
LIN(L3)
TEX(L4, SG_W, SG_H, RGBA16F)
LIN(L4)
float4 lb(sampler2D t, float2 p, float2 d) { float4 s = float4(0,0,0,0); float w = 0.0; for (int i = -3; i <= 3; i++) { float f = float(i) * 2.0, k = exp(-f*f/12.0); s += k * tex2Dlod(t, float4((p + d * f) / float2(NS),0,0)); w += k; } return s / w; }
LIN(L0)
#define LB(n,t,d) float4 n(ARGS) : SV_Target { return lb(t, pos.xy, d); }
LB(LbA,D0L,float2(0.5,0.0)) LB(LbB,L0L,float2(0.0,0.5)) LB(LbC,L2L,float2(1.3,0.0)) LB(LbD,L0L,float2(0.0,1.3)) LB(LbE,L3L,float2(3.0,0.0)) LB(LbF,L0L,float2(0.0,3.0))
#endif

#if SG_TONE
float3 lab(float3 s) { float3 l = lerp(s / 12.92, pow(max((s + 0.055) / 1.055, 0.0), 2.4), step(0.04045, s)); l = pow(max(float3(dot(l, float3(0.41222147,0.53633254,0.05144599)), dot(l, float3(0.2119035,0.68069955,0.10739696)), dot(l, float3(0.08830246,0.28171884,0.6299787))), 0.0), 0.333333); return float3(dot(l, float3(0.21045426,0.79361778,-0.00407205)), dot(l, float3(1.9779985,-2.4285922,0.4505937)), dot(l, float3(0.02590404,0.78277177,-0.80867577))); }
TEX(W0, SG_W, SG_H, RGBA16F)
TEX(W1, SG_W, SG_H, RGBA16F)
LIN(W1)
float4 LabPS(ARGS) : SV_Target { float3 q = lab(N(Lo, int2(pos.xy)).rgb); float c = length(q.yz), e = smoothstep(0.05, 0.09, c) * step(0.35, q.x) * step(0.0, q.z) * step(q.y, q.z * 1.2); return float4(float3(q.yz / max(c, 0.01), 1.0) * e, 1.0); }
float4 NearPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float3 s = float3(0,0,0); for (int y = -8; y <= 8; y += 2) for (int x = -8; x <= 8; x += 2) s += N(W0, c + int2(x,y)).xyz * exp(-float(x*x+y*y) / 40.0) * 0.2; return float4(s, 1.0); }
// Realistic colours: pale tints fall towards neutral, midtones deepen, yellow-greens turn olive, blues soften but stay light
float3 tone(float3 s, float2 u, float K) { float3 g = float3(0,0,0), md = float3(0,0,0); float gw = 0.0; float2 S = 1.0 / float2(HS); md = (RS(u + S * 1.5) + RS(u - S * 1.5) + RS(u + S * float2(1.5,-1.5)) + RS(u + S * float2(-1.5,1.5))) * 0.25;
 for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { float3 q = RS(u + 2.2 * float2(x,y) * S), d = q - md; float e = exp(-float(x*x+y*y) / 3.3 - dot(d,d) / 0.06); g += q * e; gw += e; }
 float3 z = lab(s), z0 = lab(g / gw), nr = tex2Dlod(W1L, float4(u,0,0)).xyz; float ar = nr.z > 0.4 ? degrees(atan2(nr.y, nr.x)) : 109.0, L0 = z.x, L = z0.x; float2 a0 = z.yz, a = z0.yz;
 float C = length(a), h = degrees(atan2(a.y, a.x + 1e-7)), st = smoothstep(0.07, 0.17, C), blue = hump(h, 240.0, 75.0), warm = hump(h, 58.0, 34.0), lime = hump(h, 109.0, lerp(36.0, 21.0, smoothstep(0.6, 0.85, L))) * smoothstep(0.175, 0.145, C) * smoothstep(86.0, 95.0, ar), pink = hump(h, 5.0, 45.0), sk = smoothstep(95.0, 86.0, ar);
 float skin = max(warm, sk * hump(h, 100.0, 40.0) * smoothstep(0.17, 0.12, C)) * smoothstep(0.68, 0.82, L) * smoothstep(0.03, 0.06, C), olive = lime * smoothstep(0.045, 0.08, C);
 float Nn = C * lerp(0.38 + 0.22 * warm + 0.26 * skin - 0.12 * pink, 0.77, st * (1.0 - 0.7 * blue)); Nn = lerp(Nn, 0.062 + 0.16 * C, olive);
 float D = L - (0.095 * smoothstep(0.12, 0.5, L) * smoothstep(1.0, 0.72, L) + 0.02) * (1.0 - blue) * (1.0 - 0.5 * skin) * smoothstep(0.0, 0.03, C + 0.012) + 0.03 * blue * smoothstep(0.6, 0.8, L) * smoothstep(0.04, 0.09, C); D = lerp(D, L * 0.98 - 0.20 * smoothstep(0.35, 0.75, L) - 0.03, olive);
 float t = radians(pink * 18.0 - hump(h, 88.0, 14.0) * 8.0 * (1.0 - olive) + olive * 5.0 - sk * hump(h, 105.0, 30.0) * smoothstep(0.17, 0.12, C) * smoothstep(0.7, 0.85, L) * 26.0 - blue * 8.0 - hump(h, 42.0, 14.0) * st * 6.0), v = min(Nn / max(C, 0.012), 1.4), ct = cos(t), sn = sin(t);
 float2 b = float2(ct * a0.x - sn * a0.y, sn * a0.x + ct * a0.y) * v; L = L0 + (D - L) * K; a = lerp(a0, b, K); float3 l = float3(L + 0.39633778 * a.x + 0.21580376 * a.y, L - 0.10556135 * a.x - 0.06385417 * a.y, L - 0.08948418 * a.x - 1.29148555 * a.y); l = l * l * l;
 l = saturate(float3(dot(l, float3(4.07674166,-3.30771159,0.23096993)), dot(l, float3(-1.268438,2.6097574,-0.3413194)), dot(l, float3(-0.00419609,-0.70341861,1.7076147)))); return lerp(l * 12.92, 1.055 * pow(max(l, 1e-6), 0.4166667) - 0.055, step(0.0031308, l)); }
#endif

// Safety check: does the screen really match the game's pixels here? Menus, high-resolution text and wrong settings don't, and are left alone
TEX(M0, SG_W, SG_H, RGBA16F)
TEX(M1, SG_W, SG_H, RGBA16F)
LIN(M1)
float4 MatchPS(ARGS) : SV_Target { int2 c = int2(pos.xy); float2 k = float2(SG_RW, SG_RH) / float2(NS), o = float2(SG_RX, SG_RY) + (float2(c) + 0.5) * k, r = max(k * 0.5 - 1.05, 0.0); float3 m = N(Lo, c).rgb; float e = 0.0;
 for (int i = 0; i < 4; i++) { float2 s = float2(i == 0 || i == 2 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0); float3 d = abs(tex2Dfetch(Back, clamp(int2(o + s * r), int2(0,0), int2(BUFFER_WIDTH, BUFFER_HEIGHT) - 1), 0).rgb - m); e += min(d.r + d.g + d.b, 1.2); }
 float3 n1 = abs(N(Lo, c + int2(1,0)).rgb - m), n2 = abs(N(Lo, c + int2(0,1)).rgb - m); return float4(e * 0.25, min(dot(n1 + n2, 0.5), 1.2), 0.0, 1.0); }
float4 MatchB(ARGS) : SV_Target { int2 c = int2(pos.xy); float2 s = float2(0,0); float w = 0.0; for (int y = -6; y <= 6; y += 2) for (int x = -6; x <= 6; x += 2) { float g = exp(-float(x*x+y*y) / 24.0); s += N(M0, c + int2(x,y)).xy * g; w += g; } s /= w; return float4(1.0 - smoothstep(0.03, 0.075, s.x - 0.12 * s.y), 0.0, 0.0, 1.0); }

float hs(float2 p, float z) { float3 q = frac(float3(p.xyx) * float3(0.1031, 0.1030, 0.0973) + z * 0.0371); q += dot(q, q.yzx + 33.33); return frac((q.x + q.y) * q.z) - 0.5; }
float gn(float2 p, float z) { float2 i = floor(p), f = frac(p); f = f*f*(3.0 - 2.0*f); return lerp(lerp(hs(i,z), hs(i+float2(1,0),z), f.x), lerp(hs(i+float2(0,1),z), hs(i+1.0,z), f.x), f.y); }

float3 cub(float2 u) { float2 S = float2(RESN), p = u*S - 0.5, f = frac(p), b = floor(p) + 0.5, a = f*(-0.5+f*(1.0-0.5*f)), e = 1.0+f*f*(-2.5+1.5*f), g = f*(0.5+f*(2.0-1.5*f)), d = f*f*(-0.5+0.5*f), m = e+g, A = (b-1.0)/S, M = (b+g/m)/S, D = (b+2.0)/S;
 float3 c = tex2Dlod(RES,float4(M.x,A.y,0,0)).rgb*m.x*a.y + tex2Dlod(RES,float4(A.x,M.y,0,0)).rgb*a.x*m.y + tex2Dlod(RES,float4(M,0,0)).rgb*m.x*m.y + tex2Dlod(RES,float4(D.x,M.y,0,0)).rgb*d.x*m.y + tex2Dlod(RES,float4(M.x,D.y,0,0)).rgb*m.x*d.y; return c / (m.x*a.y+a.x*m.y+m.x*m.y+d.x*m.y+m.x*d.y); }

#if SG_SCAN
// Television scanlines: each line is a soft beam that swells where the picture is bright and thins where it is dark. Every screen pixel gets the exact share of beam that falls on it, so lines stay even at any size
float3 erf3(float3 x) { float3 a = abs(x), t = 1.0 / (1.0 + 0.47047 * a); return sign(x) * (1.0 - t * (0.3480242 + t * (-0.0958798 + t * 0.7478556)) * exp(-a * a)); }
float3 crt(float3 c, float y, float px) { float3 l = pow(saturate(c), 2.2), w = lerp(0.62, lerp(0.24, 0.46, sqrt(saturate(l))), SG_SCAN_K), s = float3(0,0,0); float d = frac(y) - 0.5, h = px * 0.5; for (int i = -1; i <= 1; i++) { float o = d - float(i); s += erf3((o + h) / w) - erf3((o - h) / w); }
 float3 k = s * 0.8862269 * w / px / (1.7724539 * w); k = k * lerp(1.0, 1.18, SG_SCAN_K); float3 r = l * k; float over = max(mx3(r) - 1.0, 0.0); return pow(saturate(r + over * 0.35), 0.4545455); }
#endif
float4 ShowPS(ARGS) : SV_Target { float2 R = float2(SG_RW, SG_RH), u = (pos.xy - float2(SG_RX, SG_RY)) / R; float4 back = tex2Dfetch(Back, int2(pos.xy), 0); if (any(u < 0.0) || any(u >= 1.0)) return back;
 float2 st = float2(RESN) / R; float3 c; if (max(st.x, st.y) > 1.05) { c = float3(0,0,0); for (int y = 0; y < 3; y++) for (int x = 0; x < 3; x++) c += RS(u + (float2(x,y) - 1.0) / 3.0 / R); c /= 9.0; }
 #if SG_STYLE == 3
 c = tex2Dfetch(Vo, int2(pos.xy), 0).rgb;
 #else
 else c = cub(u);
 #endif
 float2 e = max(1.5 / float2(RESN), 1.0 / R); float3 a = RS(u-float2(e.x,0)), b = RS(u+float2(e.x,0)), d = RS(u-float2(0,e.y)), f = RS(u+float2(0,e.y)), lo = min(min(a,b),min(d,min(f,c))), hi = max(max(a,b),max(d,max(f,c))), c0 = c;
#if SG_STYLE == 0
 c = clamp(c + 0.8 * SG_SHARP * (c - (a+b+d+f) * 0.25), lo, hi);
 #if SG_FORM
 float fk = tex2Dlod(FoL, float4(u,0,0)).r * SG_FORM_K; c = lerp(c, c * lerp(float3(0.62,0.62,0.62), c / (mx3(c) + 0.05), 0.28), saturate(fk));
 #endif
#elif SG_STYLE == 3
#else
 float3 ws = float3(0,0,0); for (int i = 0; i < 6; i++) { float t = float(i) * 1.0472; ws += RS(u + float2(cos(t), sin(t)) * 5.5 / float2(HS)) / 6.0; } float K = SG_SHARP * (SG_STYLE == 1 ? 0.7 : 2.0);
 #if SG_FOCUS
 K *= lerp(1.0 - 0.55 * SG_FOCUS_K, 1.0 + 0.45 * SG_FOCUS_K, smoothstep(0.3, 0.65, tex2Dlod(D0L, float4(u,0,0)).x));
 #endif
 c = saturate(c + 0.1 * tanh((0.95 * (c - (a+b+d+f) * 0.25) + 0.35 * (c - ws)) * K / 0.1));
#endif
#if SG_SHADOW
 { float2 q = u * float2(NS) - 0.5; int2 bs = int2(floor(q + 0.5)); float3 m = float3(0,0,0); float w = 0.0, bl = 0.0, bw = 0.0; for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) { int2 g = bs + int2(x,y); float2 dd = float2(g) - q; float3 s = N(S0, g).xyz, ee = N(Lo, g).rgb - c0; float r = dot(dd,dd), k = exp(-r / 2.6 - dot(ee,ee) / 0.035) + 1e-5, v = exp(-r / 4.0); m += s * k; w += k; bl += s.z * v; bw += v; }
  m /= w; bl = smoothstep(0.06, 0.5, bl / bw) * (1.0 - smoothstep(0.5, 0.8, m.y)); float4 fl = tex2Dlod(U0L, float4(u,0,0)); float3 fc = fl.rgb / max(fl.a, 1e-4); float s = m.x, l = lerp(1.0, s, min(1.0, SG_SHADOW_K * 1.15)); if (s < 1.0) l = pow(max(l, 0.001), 1.0 + SG_SHADOW_K * m.y);
  float3 r = c * lerp(l.xxx, pow(max(l, 0.001).xxx, float3(1.02,1.03,0.94)), 0.8); float own = bl * smoothstep(0.02, 0.2, dot(fc - c, 0.333)); c = saturate(lerp(r, fc * float3(0.56,0.555,0.58), own * SG_SHADOW_K)); }
#endif
#if SG_LIGHT
 { float2 S = 1.0 / float2(HS), s = S * 4.0; float fine = SG_STYLE == 2 ? 1.0 : 0.12;
  #define GR(T,r) float4(tex2Dlod(T, float4(u + float2(r,0) * s,0,0)).yx - tex2Dlod(T, float4(u - float2(r,0) * s,0,0)).yx, tex2Dlod(T, float4(u + float2(0,r) * s,0,0)).yx - tex2Dlod(T, float4(u - float2(0,r) * s,0,0)).yx)
  float2 ff = float2(dot(b - a, LUM), dot(f - d, LUM)); float4 g1 = GR(D0L,1.0), g2 = GR(L2L,1.5), g3 = GR(L3L,3.0), g4 = GR(L4L,5.0); float2 h = (ff * 0.75 + g1.xz * 1.5) * fine + g2.xz * 3.0 * (0.25 + 0.75 * fine) + g3.xz * 2.6, z = g2.yw * 3.2 + g3.yw * 5.0 + g4.yw * 4.0;
  float3 n = normalize(float3(-h - z, 1.0)); float dp = tex2Dlod(D0L, float4(u,0,0)).x, ao = clamp(1.0 - 2.6 * max(tex2Dlod(L3L, float4(u,0,0)).x - dp, 0.0) - 1.5 * max(tex2Dlod(L4L, float4(u,0,0)).x - dp, 0.0), 0.45, 1.0), l = dot(c, LUM); float3 k = pow(max(c, 0.0), 2.2), r;
  #if SG_LIGHT == 1
  float q = max(dot(n, normalize(float3(-0.45,-0.6,0.75))), 0.0); r = k * ao * (0.42 * float3(0.902,0.92,1.054) + 0.95 * q * float3(1.08,1.02,0.92)) + 0.10 * pow(max(dot(n, normalize(float3(-0.4,-0.55,0.6))), 0.0), 24.0) * l;
  #else
  float q = max(dot(n, normalize(float3(0.75,-0.35,0.5))), 0.0), v = max(dot(n, normalize(float3(-0.6,-0.3,0.8))), 0.0), m = pow(max(dot(n, normalize(float3(0.9,-0.35,0.12))), 0.0), 2.0) * saturate(dp * 1.3); r = k * ao * (0.24 * float3(0.75,0.8,1.15) + 1.25 * q * float3(1.3,0.86,0.52) + 0.3 * v * float3(0.7,0.85,1.2)) + 0.30 * m * sqrt(l) * float3(1.0,0.45,0.12);
  #endif
  r = r / (1.0 + 0.18 * r) * 1.12; c = lerp(c, pow(saturate(r), 0.4545455), SG_LIGHT_K); }
#endif
#if SG_TONE
 c = tone(c, u, SG_TONE_K);
#endif
#if SG_GLOW
 { float3 g1 = tex2Dlod(V3L, float4(u,0,0)).rgb, g2 = tex2Dlod(V4L, float4(u,0,0)).rgb, g3 = tex2Dlod(V5L, float4(u,0,0)).rgb, em = tex2Dlod(V1L, float4(u,0,0)).rgb, h = g1 * 0.35 + g2 * (1.0 - 0.6 * min(mx3(em), 1.0)) + g3 * 1.25; c *= 1.0 + SG_GLOW_K * 2.2 * g3; c = 1.0 - (1.0 - min(c, 1.0)) * exp(-SG_GLOW_K * 1.5 * h); }
#endif
#if SG_GRAIN || SG_VINT
 float z = float(framecount % 997) + 1.0, l = dot(c, 0.333), w = 0.38 + 1.25 * sqrt(saturate(l * (1.0 - l))); float2 q = u * float2(HS);
 #if SG_GRAIN
 c = saturate(c + SG_GRAIN_K * w * clamp(l * 8.0, 0.15, 1.0) * 0.13 * (gn(q * 0.85 + 200.0, z) + 0.6 * gn(q * 1.6 + 77.0, z)));
 #endif
 #if SG_VINT
 float3 ch = float3(gn(q * float2(0.16,0.3) + 610.0, z), gn(q * float2(0.16,0.3) + 1210.0, z), gn(q * float2(0.16,0.3) + 1810.0, z)); ch -= dot(ch, 0.333); c = saturate(c + SG_VINT_K * w * clamp(l * 7.0, 0.22, 1.0) * (0.19 * 0.6 * (gn(q * 0.36 + 40.0, z) + gn(q * float2(0.22,0.6) + 160.0, z)) + 0.055 * gn(float2(q.x * 0.006 + 9.0, q.y * 0.5 + 300.0), z) + 0.12 * ch));
 #endif
#endif
#if SG_SCAN
 c = crt(c, u.y * float(SG_H), float(SG_H) / R.y);
#endif
#if SG_MASK
 { float3 pm = frac(pos.x * 0.5) < 0.5 ? float3(1.0, 0.0, 1.0) : float3(0.0, 1.0, 0.0); float3 k = pow(saturate(c), 2.2) * lerp(1.0, pm * 1.5 + 0.25, 0.45 * SG_MASK_K); c = pow(saturate(k), 0.4545455); }
#endif
 c = lerp(back.rgb, saturate(c), tex2Dlod(M1L, float4(u,0,0)).x);
#if SG_SPLIT
 { float m = SG_RX + SG_RW * 0.5; if (pos.x < m) c = back.rgb; if (abs(pos.x - m) < 1.5) c = float3(1.0, 1.0, 1.0); }
#endif
 return float4(c, 1.0); }

#if SG_CHECK
// Fit check: draws the grid the filter is using over the untouched picture
float4 CheckPS(ARGS) : SV_Target { float2 R = float2(SG_RW, SG_RH), u = (pos.xy - float2(SG_RX, SG_RY)) / R; float4 back = tex2Dfetch(Back, int2(pos.xy), 0); if (any(u < 0.0) || any(u >= 1.0)) return float4(back.rgb * 0.5 + float3(0.35, 0.0, 0.0), 1.0);
 float2 g = frac(u * float2(NS)) * R / float2(NS); return (g.x < 1.0 || g.y < 1.0) ? float4(lerp(back.rgb, float3(0.0, 1.0, 1.0), 0.45), 1.0) : back; }
technique SpriteGlass { pass { VertexShader = VS; PixelShader = CheckPS; } }
#else
technique SpriteGlass {
 pass { VertexShader = VS; PixelShader = PickPS; RenderTarget0 = LoT; }
#if SG_STYLE == 0 && (SG_GRAD || SG_FORM)
 pass { VertexShader = VS; PixelShader = SeedPS; RenderTarget0 = J0T; }
 pass { VertexShader = VS; PixelShader = Jmp32; RenderTarget0 = J1T; }
 pass { VertexShader = VS; PixelShader = Jmp16; RenderTarget0 = J0T; }
 pass { VertexShader = VS; PixelShader = Jmp8; RenderTarget0 = J1T; }
 pass { VertexShader = VS; PixelShader = Jmp4; RenderTarget0 = J0T; }
 pass { VertexShader = VS; PixelShader = Jmp2; RenderTarget0 = J1T; }
 pass { VertexShader = VS; PixelShader = Jmp1; RenderTarget0 = J0T; }
#endif
 pass { VertexShader = VS; PixelShader = FlatPS; RenderTarget0 = G0T; }
#if SG_STYLE == 0 && SG_GRAD
 pass { VertexShader = VS; PixelShader = Sm1; RenderTarget0 = G1T; }
 pass { VertexShader = VS; PixelShader = Sm2; RenderTarget0 = G0T; }
 pass { VertexShader = VS; PixelShader = Sm4; RenderTarget0 = G1T; }
 pass { VertexShader = VS; PixelShader = Sm8; RenderTarget0 = G0T; }
 pass { VertexShader = VS; PixelShader = Sm16; RenderTarget0 = G1T; }
 pass { VertexShader = VS; PixelShader = Sm32; RenderTarget0 = G0T; }
 pass { VertexShader = VS; PixelShader = Sm16b; RenderTarget0 = G1T; }
 pass { VertexShader = VS; PixelShader = Sm8b; RenderTarget0 = G0T; }
 pass { VertexShader = VS; PixelShader = Sm4b; RenderTarget0 = G1T; }
 pass { VertexShader = VS; PixelShader = Sm2b; RenderTarget0 = G0T; }
#endif
#if SG_STYLE == 0
 pass { VertexShader = VS; PixelShader = PxH; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Px0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Px1; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Px2; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Px3; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Px4; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Px5; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Px6; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Px7; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = PxT0; RenderTarget0 = T0T; RenderTarget1 = T1T; RenderTarget2 = T2T; RenderTarget3 = T3T; RenderTarget4 = T4T; RenderTarget5 = T5T; }
 pass { VertexShader = VS; PixelShader = PxT1; RenderTarget0 = T6T; RenderTarget1 = T7T; RenderTarget2 = T8T; RenderTarget3 = T9T; RenderTarget4 = T10T; RenderTarget5 = T11T; }
#elif SG_STYLE == 1
 pass { VertexShader = VS; PixelShader = ArH; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; RenderTarget4 = A4T; }
 pass { VertexShader = VS; PixelShader = Ar0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; RenderTarget4 = B4T; }
 pass { VertexShader = VS; PixelShader = Ar1; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; RenderTarget4 = A4T; }
 pass { VertexShader = VS; PixelShader = Ar2; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; RenderTarget4 = B4T; }
 pass { VertexShader = VS; PixelShader = Ar3; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; RenderTarget4 = A4T; }
 pass { VertexShader = VS; PixelShader = Ar4; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; RenderTarget4 = B4T; }
 pass { VertexShader = VS; PixelShader = Ar5; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; RenderTarget4 = A4T; }
 pass { VertexShader = VS; PixelShader = Ar6; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; RenderTarget4 = B4T; }
 pass { VertexShader = VS; PixelShader = Ar7; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; RenderTarget4 = A4T; }
 pass { VertexShader = VS; PixelShader = ArT0; RenderTarget0 = T0T; RenderTarget1 = T1T; RenderTarget2 = T2T; RenderTarget3 = T3T; RenderTarget4 = T4T; RenderTarget5 = T5T; }
 pass { VertexShader = VS; PixelShader = ArT1; RenderTarget0 = T6T; RenderTarget1 = T7T; RenderTarget2 = T8T; RenderTarget3 = T9T; RenderTarget4 = T10T; RenderTarget5 = T11T; }
#elif SG_STYLE == 3
#if SG_LITE
 pass { VertexShader = VS; PixelShader = VsH_0; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Vs0_0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Vs1_0; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Vs2_0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Vs3_0; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Vs4_0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Vs5_0; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Vs6_0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = VsT0; RenderTarget0 = T0T; RenderTarget1 = T1T; RenderTarget2 = T2T; RenderTarget3 = T3T; RenderTarget4 = T4T; RenderTarget5 = T5T; RenderTarget6 = T6T; RenderTarget7 = T7T; }
 pass { VertexShader = VS; PixelShader = VsT1; RenderTarget0 = T8T; RenderTarget1 = T9T; RenderTarget2 = T10T; RenderTarget3 = T11T; RenderTarget4 = T12T; RenderTarget5 = T13T; RenderTarget6 = T14T; RenderTarget7 = T15T; }
 pass { VertexShader = VS; PixelShader = VsT2; RenderTarget0 = T16T; RenderTarget1 = T17T; RenderTarget2 = T18T; RenderTarget3 = T19T; RenderTarget4 = T20T; RenderTarget5 = T21T; RenderTarget6 = T22T; RenderTarget7 = T23T; }
 pass { VertexShader = VS; PixelShader = VsT3; RenderTarget0 = T24T; RenderTarget1 = T25T; RenderTarget2 = T26T; RenderTarget3 = T27T; RenderTarget4 = T28T; RenderTarget5 = T29T; RenderTarget6 = T30T; RenderTarget7 = T31T; }
 pass { VertexShader = VS; PixelShader = VsT4; RenderTarget0 = ClT; }
#else
 pass { VertexShader = VS; PixelShader = VeH_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = VeH_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = VeH_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = VeH_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = Ve0_0; RenderTarget0 = B0T; RenderTarget1 = B1T; }
 pass { VertexShader = VS; PixelShader = Ve0_2; RenderTarget0 = B2T; RenderTarget1 = B3T; }
 pass { VertexShader = VS; PixelShader = Ve0_4; RenderTarget0 = B4T; RenderTarget1 = B5T; }
 pass { VertexShader = VS; PixelShader = Ve0_6; RenderTarget0 = B6T; RenderTarget1 = B7T; }
 pass { VertexShader = VS; PixelShader = Ve1_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = Ve1_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = Ve1_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = Ve1_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = Ve2_0; RenderTarget0 = B0T; RenderTarget1 = B1T; }
 pass { VertexShader = VS; PixelShader = Ve2_2; RenderTarget0 = B2T; RenderTarget1 = B3T; }
 pass { VertexShader = VS; PixelShader = Ve2_4; RenderTarget0 = B4T; RenderTarget1 = B5T; }
 pass { VertexShader = VS; PixelShader = Ve2_6; RenderTarget0 = B6T; RenderTarget1 = B7T; }
 pass { VertexShader = VS; PixelShader = Ve3_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = Ve3_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = Ve3_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = Ve3_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = Ve4_0; RenderTarget0 = B0T; RenderTarget1 = B1T; }
 pass { VertexShader = VS; PixelShader = Ve4_2; RenderTarget0 = B2T; RenderTarget1 = B3T; }
 pass { VertexShader = VS; PixelShader = Ve4_4; RenderTarget0 = B4T; RenderTarget1 = B5T; }
 pass { VertexShader = VS; PixelShader = Ve4_6; RenderTarget0 = B6T; RenderTarget1 = B7T; }
 pass { VertexShader = VS; PixelShader = Ve5_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = Ve5_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = Ve5_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = Ve5_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = Ve6_0; RenderTarget0 = B0T; RenderTarget1 = B1T; }
 pass { VertexShader = VS; PixelShader = Ve6_2; RenderTarget0 = B2T; RenderTarget1 = B3T; }
 pass { VertexShader = VS; PixelShader = Ve6_4; RenderTarget0 = B4T; RenderTarget1 = B5T; }
 pass { VertexShader = VS; PixelShader = Ve6_6; RenderTarget0 = B6T; RenderTarget1 = B7T; }
 pass { VertexShader = VS; PixelShader = Ve7_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = Ve7_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = Ve7_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = Ve7_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = Ve8_0; RenderTarget0 = B0T; RenderTarget1 = B1T; }
 pass { VertexShader = VS; PixelShader = Ve8_2; RenderTarget0 = B2T; RenderTarget1 = B3T; }
 pass { VertexShader = VS; PixelShader = Ve8_4; RenderTarget0 = B4T; RenderTarget1 = B5T; }
 pass { VertexShader = VS; PixelShader = Ve8_6; RenderTarget0 = B6T; RenderTarget1 = B7T; }
 pass { VertexShader = VS; PixelShader = Ve9_0; RenderTarget0 = A0T; RenderTarget1 = A1T; }
 pass { VertexShader = VS; PixelShader = Ve9_2; RenderTarget0 = A2T; RenderTarget1 = A3T; }
 pass { VertexShader = VS; PixelShader = Ve9_4; RenderTarget0 = A4T; RenderTarget1 = A5T; }
 pass { VertexShader = VS; PixelShader = Ve9_6; RenderTarget0 = A6T; RenderTarget1 = A7T; }
 pass { VertexShader = VS; PixelShader = VeT0; RenderTarget0 = T0T; RenderTarget1 = T1T; RenderTarget2 = T2T; RenderTarget3 = T3T; RenderTarget4 = T4T; RenderTarget5 = T5T; RenderTarget6 = T6T; RenderTarget7 = T7T; }
 pass { VertexShader = VS; PixelShader = VeT1; RenderTarget0 = T8T; RenderTarget1 = T9T; RenderTarget2 = T10T; RenderTarget3 = T11T; RenderTarget4 = T12T; RenderTarget5 = T13T; RenderTarget6 = T14T; RenderTarget7 = T15T; }
 pass { VertexShader = VS; PixelShader = VeT2; RenderTarget0 = T16T; RenderTarget1 = T17T; RenderTarget2 = T18T; RenderTarget3 = T19T; RenderTarget4 = T20T; RenderTarget5 = T21T; RenderTarget6 = T22T; RenderTarget7 = T23T; }
 pass { VertexShader = VS; PixelShader = VeT3; RenderTarget0 = T24T; RenderTarget1 = T25T; RenderTarget2 = T26T; RenderTarget3 = T27T; RenderTarget4 = T28T; RenderTarget5 = T29T; RenderTarget6 = T30T; RenderTarget7 = T31T; }
 pass { VertexShader = VS; PixelShader = VeT4; RenderTarget0 = ClT; }
#endif
 pass { VertexShader = VS; PixelShader = ProbPS; RenderTarget0 = P0T; RenderTarget1 = P1T; RenderTarget2 = P2T; }
 pass { VertexShader = VS; PixelShader = DrawPS; RenderTarget0 = VoT; }
#else
 pass { VertexShader = VS; PixelShader = PhH; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Ph0; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Ph1; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Ph2; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Ph3; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Ph4; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Ph5; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = Ph6; RenderTarget0 = B0T; RenderTarget1 = B1T; RenderTarget2 = B2T; RenderTarget3 = B3T; }
 pass { VertexShader = VS; PixelShader = Ph7; RenderTarget0 = A0T; RenderTarget1 = A1T; RenderTarget2 = A2T; RenderTarget3 = A3T; }
 pass { VertexShader = VS; PixelShader = PhT0; RenderTarget0 = T0T; RenderTarget1 = T1T; RenderTarget2 = T2T; RenderTarget3 = T3T; RenderTarget4 = T4T; RenderTarget5 = T5T; }
 pass { VertexShader = VS; PixelShader = PhT1; RenderTarget0 = T6T; RenderTarget1 = T7T; RenderTarget2 = T8T; RenderTarget3 = T9T; RenderTarget4 = T10T; RenderTarget5 = T11T; }
#endif
#if SG_STYLE != 3
 pass { VertexShader = VS; PixelShader = ShufPS; RenderTarget0 = HiT; }
#endif
#if SG_STYLE == 0 && SG_FORM
 pass { VertexShader = VS; PixelShader = Rg0; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg1; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg2; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg3; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg4; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg5; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg6; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg7; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg8; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg9; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg10; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg11; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg12; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg13; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg14; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg15; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg16; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg17; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = Rg18; RenderTarget0 = R0T; }
 pass { VertexShader = VS; PixelShader = Rg19; RenderTarget0 = R1T; }
 pass { VertexShader = VS; PixelShader = FormPS; RenderTarget0 = FoT; }
#endif
#if SG_STYLE == 0 && SG_INK
 pass { VertexShader = VS; PixelShader = BusyPS; RenderTarget0 = BzT; }
 pass { VertexShader = VS; PixelShader = InkA; RenderTarget0 = I1T; }
 pass { VertexShader = VS; PixelShader = InkB; RenderTarget0 = I2T; }
 pass { VertexShader = VS; PixelShader = InkC; RenderTarget0 = I3T; }
 pass { VertexShader = VS; PixelShader = InkD; RenderTarget0 = I4T; }
 pass { VertexShader = VS; PixelShader = InkE; RenderTarget0 = OuT; }
#endif
#if SG_EDGE
 pass { VertexShader = VS; PixelShader = TexturePS; RenderTarget0 = TxT; }
 pass { VertexShader = VS; PixelShader = EdA; RenderTarget0 = F1T; }
 pass { VertexShader = VS; PixelShader = EdB; RenderTarget0 = F2T; }
 pass { VertexShader = VS; PixelShader = EdC; RenderTarget0 = F3T; }
 pass { VertexShader = VS; PixelShader = EdD; RenderTarget0 = F4T; }
#endif
#if SG_AUX
 pass { VertexShader = VS; PixelShader = ScH; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = Sc0; RenderTarget0 = K0T; RenderTarget1 = K1T; RenderTarget2 = K2T; RenderTarget3 = K3T; }
 pass { VertexShader = VS; PixelShader = Sc1; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = Sc2; RenderTarget0 = K0T; RenderTarget1 = K1T; RenderTarget2 = K2T; RenderTarget3 = K3T; }
 pass { VertexShader = VS; PixelShader = Sc3; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = Sc4; RenderTarget0 = K0T; RenderTarget1 = K1T; RenderTarget2 = K2T; RenderTarget3 = K3T; }
 pass { VertexShader = VS; PixelShader = Sc5; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = Sc6; RenderTarget0 = K0T; RenderTarget1 = K1T; RenderTarget2 = K2T; RenderTarget3 = K3T; }
 pass { VertexShader = VS; PixelShader = Sc7; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = Sc8; RenderTarget0 = K0T; RenderTarget1 = K1T; RenderTarget2 = K2T; RenderTarget3 = K3T; }
 pass { VertexShader = VS; PixelShader = Sc9; RenderTarget0 = E0T; RenderTarget1 = E1T; RenderTarget2 = E2T; RenderTarget3 = E3T; }
 pass { VertexShader = VS; PixelShader = ScT0; RenderTarget0 = X0T; }
 pass { VertexShader = VS; PixelShader = ShaPS; RenderTarget0 = S0T; }
#endif
#if SG_SHADOW
 pass { VertexShader = VS; PixelShader = FloPS; RenderTarget0 = U0T; }
 pass { VertexShader = VS; PixelShader = FloH; RenderTarget0 = U1T; }
 pass { VertexShader = VS; PixelShader = FloV; RenderTarget0 = U0T; }
#endif
#if SG_GLOW
 pass { VertexShader = VS; PixelShader = OwnPS; RenderTarget0 = V0T; }
 pass { VertexShader = VS; PixelShader = EmitPS; RenderTarget0 = V1T; }
 pass { VertexShader = VS; PixelShader = BlA; RenderTarget0 = V2T; }
 pass { VertexShader = VS; PixelShader = BlB; RenderTarget0 = V3T; }
 pass { VertexShader = VS; PixelShader = BlC; RenderTarget0 = V2T; }
 pass { VertexShader = VS; PixelShader = BlD; RenderTarget0 = V4T; }
 pass { VertexShader = VS; PixelShader = BlE; RenderTarget0 = V2T; }
 pass { VertexShader = VS; PixelShader = BlF; RenderTarget0 = V5T; }
#endif
#if SG_DEPTH
 pass { VertexShader = VS; PixelShader = ZInPS; RenderTarget0 = ZiT; }
 pass { VertexShader = VS; PixelShader = DeH; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De0; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = De1; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De2; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = De3; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De4; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = De5; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De6; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = De7; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De8; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = De9; RenderTarget0 = Y0T; RenderTarget1 = Y1T; RenderTarget2 = Y2T; }
 pass { VertexShader = VS; PixelShader = De10; RenderTarget0 = Z0T; RenderTarget1 = Z1T; RenderTarget2 = Z2T; }
 pass { VertexShader = VS; PixelShader = DeT0; RenderTarget0 = Q0T; }
 pass { VertexShader = VS; PixelShader = ZUpPS; RenderTarget0 = D0T; }
 pass { VertexShader = VS; PixelShader = ZFixA; RenderTarget0 = D1T; }
 pass { VertexShader = VS; PixelShader = ZFixB; RenderTarget0 = D0T; }
#endif
#if SG_LIGHT
 pass { VertexShader = VS; PixelShader = LbA; RenderTarget0 = L0T; }
 pass { VertexShader = VS; PixelShader = LbB; RenderTarget0 = L2T; }
 pass { VertexShader = VS; PixelShader = LbC; RenderTarget0 = L0T; }
 pass { VertexShader = VS; PixelShader = LbD; RenderTarget0 = L3T; }
 pass { VertexShader = VS; PixelShader = LbE; RenderTarget0 = L0T; }
 pass { VertexShader = VS; PixelShader = LbF; RenderTarget0 = L4T; }
#endif
#if SG_TONE
 pass { VertexShader = VS; PixelShader = LabPS; RenderTarget0 = W0T; }
 pass { VertexShader = VS; PixelShader = NearPS; RenderTarget0 = W1T; }
#endif
 pass { VertexShader = VS; PixelShader = MatchPS; RenderTarget0 = M0T; }
 pass { VertexShader = VS; PixelShader = MatchB; RenderTarget0 = M1T; }
 pass { VertexShader = VS; PixelShader = ShowPS;  }
}
#endif

