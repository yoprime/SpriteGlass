// Depth and relighting. A small network judges how near everything is, then the scene is lit as if it had real shape.
Engine.prototype.lightInit = function () {
  const G = this.G, P = f => this.prog(f); let s = 'uniform sampler2D t0;', b = '';
  for (let o = 0; o < G; o++) { s += `layout(location=${o}) out vec4 o${o};`; b += `vec4 r${o}=b[${o}];`; }
  s += `layout(std140) uniform W{mat4 w[${2 * G * 9}];vec4 b[${G}];};`;
  for (let k = 0; k < 9; k++) { b += `q=clamp(c+ivec2(${k % 3 - 1},${(k / 3 | 0) - 1}),ivec2(0),m);z=(vec2(q)+.5)/vec2(m+1)-.5;v=vec4(texelFetch(t0,q,0).rgb-.5,z.y);`; for (let o = 0; o < G; o++) b += `r${o}+=w[${k * 2 * G + o}]*v;`; b += 'v=vec4(z.x,0,0,0);'; for (let o = 0; o < G; o++) b += `r${o}+=w[${(k * 2 + 1) * G + o}]*v;`; }
  for (let o = 0; o < G; o++) b += `o${o}=r${o};`;
  this.pZH = P(s + `void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1,q;vec4 v;vec2 z;${b}}`);
  this.pZMid = this.pMid;
  this.pZIn = P(`uniform sampler2D t0;uniform vec2 n;out vec4 o;void main(){vec2 S=vec2(textureSize(t0,0)),k=S/n,a=(gl_FragCoord.xy-.5)*k;vec3 s=vec3(0);float w=0.;for(float y=.5;y<ceil(k.y)*2.;y+=1.)for(float x=.5;x<ceil(k.x)*2.;x+=1.){vec2 p=a+vec2(x,y)*.5*k/ceil(k);s+=texelFetch(t0,ivec2(clamp(p,vec2(0),S-1.)),0).rgb;w+=1.;}o=vec4(s/w,1);}`);
  // steady over time, unless the scene really changed
  this.pZT = P(`uniform sampler2D t0,t1;uniform float keep;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy);float a=clamp(texelFetch(t0,c,0).r+.5,0.,1.),b=texelFetch(t1,c,0).r;o=vec4(mix(a,b,keep*(1.-smoothstep(.05,.2,abs(a-b)))),0,0,1);}`);
  // back up to game size, snapping the depth to colour edges
  this.pZUp = P(`uniform sampler2D t0,t1,t2;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec3 g=texelFetch(t1,c,0).rgb;vec2 S=vec2(textureSize(t0,0)),p=(vec2(c)+.5)/vec2(textureSize(t1,0))*S-.5;ivec2 f=ivec2(floor(p));float s=0.,w=0.;
    for(int y=-1;y<=2;y++)for(int x=-1;x<=2;x++){ivec2 q=clamp(f+ivec2(x,y),ivec2(0),ivec2(S)-1);vec3 d=texelFetch(t2,q,0).rgb-g;vec2 r=vec2(f+ivec2(x,y))-p;float k=exp(-dot(r,r)*.6-dot(d,d)*22.)+1e-4;s+=k*texelFetch(t0,q,0).r;w+=k;}o=vec4(s/w,0,0,1);}`);
  this.pZFix = P(`uniform sampler2D t0,t1;uniform int dil;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec3 g=texelFetch(t1,c,0).rgb;float s=0.,w=0.;for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){ivec2 q=clamp(c+dil*ivec2(x,y),ivec2(0),m);vec3 d=texelFetch(t1,q,0).rgb-g;float k=exp(-float(x*x+y*y)*.3-dot(d,d)*30.);s+=k*texelFetch(t0,q,0).r;w+=k;}o=vec4(s/w,0,0,1);}`);
  this.pBlur = P(`uniform sampler2D t0;uniform vec2 d;out vec4 o;void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;vec4 s=vec4(0);float w=0.;for(float i=-6.;i<=6.;i+=1.){float k=exp(-i*i/12.);s+=k*texture(t0,p+d*i*S);w+=k;}o=s/w;}`);
  this.pLum = P(`uniform sampler2D t0,t1;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy)*4;vec3 s=vec3(0);for(int y=0;y<4;y++)for(int x=0;x<4;x++)s+=texelFetch(t0,c+ivec2(x,y),0).rgb;o=vec4(dot(s/16.,vec3(.299,.587,.114)),texelFetch(t1,c/4,0).r,0,1);}`);
  this.pLight = P(`uniform sampler2D t0,t1,t2,t3,t4;uniform float k,sun,fine;out vec4 o;   // t0 picture, t1 brightness+depth, t2..t4 the same, blurred wider and wider
    vec3 L3(vec2 p){return texture(t0,p).rgb;}
    void main(){vec2 S=1./vec2(textureSize(t0,0)),s=S*4.,p=gl_FragCoord.xy*S;vec3 a=texture(t0,p).rgb;const vec3 Y=vec3(.299,.587,.114);
      #define GR(T,r) vec4(texture(T,p+vec2(r,0)*s).xy-texture(T,p-vec2(r,0)*s).xy,texture(T,p+vec2(0,r)*s).xy-texture(T,p-vec2(0,r)*s).xy)
      vec2 f=vec2(dot(L3(p+vec2(2,0)*S)-L3(p-vec2(2,0)*S),Y),dot(L3(p+vec2(0,2)*S)-L3(p-vec2(0,2)*S),Y));
      vec4 g1=GR(t1,1.),g2=GR(t2,1.5),g3=GR(t3,3.),g4=GR(t4,5.);
      vec2 h=(f*.75+vec2(g1.x,g1.z)*1.5)*fine+vec2(g2.x,g2.z)*3.*(.25+.75*fine)+vec2(g3.x,g3.z)*2.6;vec2 z=vec2(g2.y,g2.w)*3.2+vec2(g3.y,g3.w)*5.+vec2(g4.y,g4.w)*4.;
      vec3 n=normalize(vec3(-h-z,1.));float d=texture(t1,p).y,ao=clamp(1.-2.6*max(texture(t3,p).y-d,0.)-1.5*max(texture(t4,p).y-d,0.),.45,1.),l=dot(a,Y);vec3 c=pow(a,vec3(2.2)),r;
      if(sun<.5){float q=max(dot(n,normalize(vec3(-.45,-.6,.75))),0.);r=c*ao*(.42*vec3(1.1,.92,.85)*vec3(.82,1.,1.24)+.95*q*vec3(1.08,1.02,.92))+.10*pow(max(dot(n,normalize(vec3(-.4,-.55,.6))),0.),24.)*l;}
      else{float q=max(dot(n,normalize(vec3(.75,-.35,.5))),0.),e=max(dot(n,normalize(vec3(-.6,-.3,.8))),0.),m=pow(max(dot(n,normalize(vec3(.9,-.35,.12))),0.),2.)*clamp(d*1.3,0.,1.);
        r=c*ao*(.24*vec3(.75,.8,1.15)+1.25*q*vec3(1.3,.86,.52)+.3*e*vec3(.7,.85,1.2))+.30*m*sqrt(l)*vec3(1.,.45,.12);}
      r=r/(1.+.18*r)*1.12;o=vec4(mix(a,pow(clamp(r,0.,1.),vec3(1./2.2)),k),1);}`);
};
Engine.prototype.depthMap = function (now) {
  const gl = this.gl, w = this.w, h = this.h, H = 64, W = Math.max(32, Math.round(w / h * 64 / (w / h > 2 ? 1.3 : 1))), R = gl.RGBA16F; if (!this.pZH) this.lightInit();
  const z = this.Z ??= { t: -1e9, in: this.mk(W, H, gl.RGBA8, gl.NEAREST), A: Array.from({ length: this.G }, () => this.mk(W, H, R, gl.NEAREST)), B: Array.from({ length: this.G }, () => this.mk(W, H, R, gl.NEAREST)), d: [0, 1].map(() => this.mk(W, H, R, gl.NEAREST)), up: [0, 1].map(() => this.mk(w, h, R, gl.LINEAR)), l: Array.from({ length: 5 }, () => this.mk(w, h, R, gl.LINEAR)), out: this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR) };
  const n = this.models.depth; let d = this.pass(this.pZIn, [this.lo], [z.in], W, H); gl.uniform2f(this.pZIn.u.n, W, H); d();
  this.pass(this.pZH, [z.in], z.A, W, H, n.head)(); let a = z.A, b = z.B;
  n.mid.forEach((u, i) => { d = this.pass(this.pMid, a, b, W, H, u); gl.uniform1i(this.pMid.u.dil, n.dil[i]); d(); [a, b] = [b, a]; });
  d = this.pass(this.pTail, a, b, W, H, n.tail[0]); gl.uniform1i(this.pTail.u.dil, 1); d();
  d = this.pass(this.pZT, [b[0], z.d[0]], [z.d[1]], W, H); gl.uniform1f(this.pZT.u.keep, now - z.t < 300 ? .7 : 0); d(); z.d.reverse(); z.t = now;
  this.pass(this.pZUp, [z.d[0], this.lo, z.in], [z.up[0]], w, h)();
  for (const k of [2, 1]) { d = this.pass(this.pZFix, [z.up[0], this.lo], [z.up[1]], w, h); gl.uniform1i(this.pZFix.u.dil, k); d(); z.up.reverse(); }
  return z.up[0];
};
Engine.prototype.relight = function (src, k, style, fine) {
  const gl = this.gl, w = this.w, h = this.h, z = this.Z, [l1, l2, l3, l4, t] = z.l; this.pass(this.pLum, [src, z.up[0]], [l1], w, h)();
  const bl = (from, to, r) => { let d = this.pass(this.pBlur, [from], [t], w, h); gl.uniform2f(this.pBlur.u.d, r, 0); d(); d = this.pass(this.pBlur, [t], [to], w, h); gl.uniform2f(this.pBlur.u.d, 0, r); d(); };
  bl(l1, l2, .5); bl(l2, l3, 1.3); bl(l3, l4, 3);
  const d = this.pass(this.pLight, [src, l1, l2, l3, l4], [z.out], w * 4, h * 4); gl.uniform1f(this.pLight.u.k, k); gl.uniform1f(this.pLight.u.fine, fine); gl.uniform1f(this.pLight.u.sun, style === 'sunset' ? 1 : 0); d(); return z.out;
};
