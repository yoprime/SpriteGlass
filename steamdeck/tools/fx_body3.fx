#if SG_STYLE == 0 && SG_FORM
/*FORM*/
#endif
#if SG_STYLE == 0 && SG_INK
/*INK*/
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

/*NOISE*/
/*CUB*/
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
/*CHECK*/
technique SpriteGlass {
@PickPS Lo
#if SG_STYLE == 0 && (SG_GRAD || SG_FORM)
@SeedPS J0
@Jmp32 J1
@Jmp16 J0
@Jmp8 J1
@Jmp4 J0
@Jmp2 J1
@Jmp1 J0
#endif
@FlatPS G0
#if SG_STYLE == 0 && SG_GRAD
@Sm1 G1
@Sm2 G0
@Sm4 G1
@Sm8 G0
@Sm16 G1
@Sm32 G0
@Sm16b G1
@Sm8b G0
@Sm4b G1
@Sm2b G0
#endif
#if SG_STYLE == 0
/*NET Px*/
#elif SG_STYLE == 1
/*NET Ar*/
#elif SG_STYLE == 3
#if SG_LITE
/*NET Vs*/
#else
/*NET Ve*/
#endif
@ProbPS P0 P1 P2
@DrawPS Vo
#else
/*NET Ph*/
#endif
#if SG_STYLE != 3
@ShufPS Hi
#endif
#if SG_STYLE == 0 && SG_FORM
@Rg0 R0
@Rg1 R1
@Rg2 R0
@Rg3 R1
@Rg4 R0
@Rg5 R1
@Rg6 R0
@Rg7 R1
@Rg8 R0
@Rg9 R1
@Rg10 R0
@Rg11 R1
@Rg12 R0
@Rg13 R1
@Rg14 R0
@Rg15 R1
@Rg16 R0
@Rg17 R1
@Rg18 R0
@Rg19 R1
@FormPS Fo
#endif
#if SG_STYLE == 0 && SG_INK
@BusyPS Bz
@InkA I1
@InkB I2
@InkC I3
@InkD I4
@InkE Ou
#endif
#if SG_EDGE
@TexturePS Tx
@EdA F1
@EdB F2
@EdC F3
@EdD F4
#endif
#if SG_AUX
/*NET Sc*/
@ShaPS S0
#endif
#if SG_SHADOW
@FloPS U0
@FloH U1
@FloV U0
#endif
#if SG_GLOW
@OwnPS V0
@EmitPS V1
@BlA V2
@BlB V3
@BlC V2
@BlD V4
@BlE V2
@BlF V5
#endif
#if SG_DEPTH
@ZInPS Zi
/*NET De*/
@ZUpPS D0
@ZFixA D1
@ZFixB D0
#endif
#if SG_LIGHT
@LbA L0
@LbB L2
@LbC L0
@LbD L3
@LbE L0
@LbF L4
#endif
#if SG_TONE
@LabPS W0
@NearPS W1
#endif
@MatchPS M0
@MatchB M1
@ShowPS
}
#endif
