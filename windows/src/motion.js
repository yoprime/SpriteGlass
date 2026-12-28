// Smooth motion. When a sprite changes pose, morph from the pose on screen to the new one over a few frames,
// starting at once, instead of waiting for the next frame like TV interpolation does. Anything that merely moved is left alone.
Engine.prototype.motionInit = function () {
  const gl = this.gl, G = this.G, P = f => this.prog(f);
  this.M = { t: -1e9, gaps: [], T: 50, live: false };
  let s = 'uniform sampler2D t0,t1,t2;uniform float add;', b = '';
  for (let o = 0; o < G; o++) { s += `layout(location=${o}) out vec4 o${o};`; b += `vec4 r${o}=b[${o}];`; }
  s += `layout(std140) uniform W{mat4 w[${2 * G * 9}];vec4 b[${G}];};`;
  for (let k = 0; k < 9; k++) { b += `q=clamp(c+ivec2(${k % 3 - 1},${(k / 3 | 0) - 1}),ivec2(0),m);z=clamp(texelFetch(t2,q,0).r+add,0.,1.);`; for (let i = 0; i < 2; i++) { b += `v=vec4(texelFetch(t${i},q,0).rgb-.5,${i ? '1.-z' : 'z'});`; for (let o = 0; o < G; o++) b += `r${o}+=w[${(k * 2 + i) * G + o}]*v;`; } }
  for (let o = 0; o < G; o++) b += `o${o}=r${o};`;
  this.pMoH = P(s + `void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1,q;vec4 v;float z;${b}}`);
  this.pMoF = P(`uniform sampler2D t0,t1,t2,t3,t4,t5;uniform float add,slow;layout(location=0) out vec4 o0;layout(location=1) out vec4 o1;
    float err(vec4 f){vec2 S=1./vec2(textureSize(t4,0)),p=gl_FragCoord.xy;float e=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 q=p+vec2(x,y);vec3 d=abs(texture(t4,(q+f.xy)*S).rgb-texture(t5,(q+f.zw)*S).rgb);e+=max(d.r,max(d.g,d.b));}return e/9.;}
    void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t2,0)-1;float t=clamp(texelFetch(t2,c,0).r+add,0.,1.),k=texelFetch(t1,c,0).r*4.;vec4 f=texelFetch(t0,c,0)*8.;
      if(slow>.5&&t<.985){float best=err(f)+.03;bool hit=false;   // whole game at 30 fps or less: things mostly slide, so try the measured slides nearby first
        for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){vec4 r=texelFetch(t3,clamp(c+ivec2(x,y)*3,ivec2(0),m),0);if(r.z>.5)continue;vec4 g=vec4(r.xy*t,-r.xy*(1.-t));float e=err(g)+.0015*length(vec2(x,y));if(e<best){best=e;f=g;hit=true;}}
        if(hit)k=(t-.5)*8.;}
      o0=f;o1=vec4(k,t,0,1);}`);
  // t0 old picture, t1 new picture, t2 motion, t3 blend + progress. Same shader draws the big picture and the small one.
  this.pMoW = P(`uniform sampler2D t0,t1,t2,t3;out vec4 o;void main(){vec2 p=gl_FragCoord.xy/vec2(textureSize(t1,0)),S=1./vec2(textureSize(t2,0));vec4 f=texture(t2,p),g=texture(t3,p);
    vec3 n=texture(t1,p).rgb;if(g.g>.985){o=vec4(n,1);return;}
    vec3 a=texture(t0,p+f.xy*S).rgb,b=texture(t1,p+f.zw*S).rgb;float k=1./(1.+exp(-g.r));
    vec3 d=abs(a-b);float x=max(d.r,max(d.g,d.b));k=mix(k,smoothstep(.35,.65,k),smoothstep(.12,.35,x));   // where the two disagree choose one, don't ghost
    o=vec4(mix(mix(a,b,k),n,smoothstep(.9,.985,g.g)),1);}`);
  this.pCopy = P(`uniform sampler2D t0;out vec4 o;void main(){o=texelFetch(t0,ivec2(gl_FragCoord.xy),0);}`);
  // Did this bit simply move? Look for an exact match in the last frame, nearest first.
  this.pRigid = P(`uniform sampler2D t0,t1;out vec4 o;vec3 A(ivec2 c){return texelFetch(t0,clamp(c,ivec2(0),textureSize(t0,0)-1),0).rgb;}vec3 B(ivec2 c){return texelFetch(t1,clamp(c,ivec2(0),textureSize(t0,0)-1),0).rgb;}
    // Five windows that all contain this pixel, so the edge of something sliding over a different background still matches on its own side
    void main(){ivec2 c=ivec2(gl_FragCoord.xy);ivec2 W[5]=ivec2[5](ivec2(0),ivec2(-2,-2),ivec2(2,-2),ivec2(-2,2),ivec2(2,2));vec3 r[25];for(int i=0;i<25;i++)r[i]=A(c+2*ivec2(i%5-2,i/5-2));
      float best=9.;vec2 bd=vec2(0);for(int y=-6;y<=6;y++)for(int x=-8;x<=8;x++){float pen=.0035*length(vec2(x,y));
        vec3 d0=abs(r[12]-B(c+ivec2(x,y)));if(max(d0.r,max(d0.g,d0.b))+pen>=min(best,.13))continue;
        for(int w=0;w<5;w++){ivec2 o=W[w]/2+2;float e=0.;for(int i=0;i<9;i++){ivec2 q=o+ivec2(i%3-1,i/3-1);vec3 d=abs(r[q.y*5+q.x]-B(c+2*(q-2)+ivec2(x,y)));e=max(e,max(d.r,max(d.g,d.b)));if(e+pen>=best)break;}
          if(e+pen<best){best=e+pen;bd=vec2(x,y);}}}
      o=vec4(bd,best>.11?1.:0.,1);}`);
  this.pCore = P(`uniform sampler2D t0;uniform float slow;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float n=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)n+=texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0).z;vec4 r=texelFetch(t0,c,0);o=vec4(max(step(6.5,n),slow*step(.5,length(r.xy))),r.z,0,1);}`);
  this.pChg = P(`uniform sampler2D t0;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float v=0.;for(int y=-5;y<=5;y++)for(int x=-5;x<=5;x++)v=max(v,texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0).r);o=vec4(v,texelFetch(t0,c,0).g,0,1);}`);
  // New "old pose": what was on screen where the pose changed, otherwise carry the existing morph along with the movement
  const next = `uniform sampler2D t0,t1,t2,t3,t4,t5;uniform float step_,k,ms;out vec4 o;   // old, on screen, new, motion, changed, progress
    void main(){ivec2 h=ivec2(gl_FragCoord.xy),c=h/int(k),m=textureSize(t3,0)-1;vec4 r=texelFetch(t3,c,0);float cut=textureLod(t4,vec2(.5),9.).g;
      bool ch=texelFetch(t4,c,0).r>.5;ivec2 q=clamp(c+ivec2(r.xy),ivec2(0),m);vec2 P=texelFetch(t5,q,0).rg;float p=P.x+step_,cool=max(0.,P.y-step_*abs(ms));
      if(ch&&ms>0.&&(cool>0.||(P.x<1.&&p*ms<28.))){ch=false;p=1.;cool=120.;}   // changing every frame: show it as it is rather than trail behind
      if(cut>.55){ch=false;p=1.;}`;
  this.pOld = P(next + `ivec2 M=textureSize(t0,0)-1;o=p>=1.&&!ch?texelFetch(t2,h,0):ch?texelFetch(t1,h,0):texelFetch(t0,clamp(h+ivec2(r.xy)*int(k),ivec2(0),M),0);}`);
  this.pPhase = P(next + `o=vec4(ch?0.:min(p,1.),cool,0,1);}`);
};
Engine.prototype.motionTex = function () {
  const gl = this.gl, w = this.w, h = this.h, m = this.M, L = f => this.mk(w, h, f, gl.LINEAR), H = () => this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR);
  m.tex = { lo0: L(gl.RGBA8), lo: L(gl.RGBA8), old: [L(gl.RGBA8), L(gl.RGBA8)], OLD: [H(), H()], cur: H(), seen: L(gl.RGBA8), SEEN: H(), fl: L(gl.RGBA16F), bl: L(gl.RGBA16F), core: this.mk(w, h, gl.RGBA8, gl.NEAREST), rig: this.mk(w, h, gl.RGBA16F, gl.NEAREST), ph: [this.mk(w, h, gl.RGBA16F, gl.NEAREST), this.mk(w, h, gl.RGBA16F, gl.NEAREST)] };
  const t = m.tex.chg = this.tex(gl.NEAREST); gl.texStorage2D(gl.TEXTURE_2D, Math.floor(Math.log2(Math.max(w, h))) + 1, gl.RGBA8, w, h); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST_MIPMAP_NEAREST); this.all.push(t);
  m.t = -1e9; m.live = false; m.gaps = [];
};
// Draw the morph as it stands `add` further on
Engine.prototype.motionFlow = function (add) {
  const gl = this.gl, w = this.w, h = this.h, x = this.M.tex, n = this.models.motion;
  let d = this.pass(this.pMoH, [x.old[0], x.lo, x.ph[0]], this.A, w, h, n.head); gl.uniform1f(this.pMoH.u.add, add); d();
  let a = this.A, b = this.B; n.mid.forEach((u, i) => { d = this.pass(this.pMid, a, b, w, h, u); gl.uniform1i(this.pMid.u.dil, n.dil[i]); d(); [a, b] = [b, a]; });
  d = this.pass(this.pTail, a, this.T[0], w, h, n.tail[0]); gl.uniform1i(this.pTail.u.dil, 1); d();
  d = this.pass(this.pMoF, [this.T[0][0], this.T[0][1], x.ph[0], x.rig, x.old[0], x.lo], [x.fl, x.bl], w, h); gl.uniform1f(this.pMoF.u.add, add); gl.uniform1f(this.pMoF.u.slow, this.M.slow ? 1 : 0); d();
};
Engine.prototype.motionShow = function (now) {
  const x = this.M.tex, W = this.w * 4, H = this.h * 4; this.motionFlow((now - this.M.t + 14) / this.M.T);
  this.pass(this.pMoW, [x.OLD[0], x.cur, x.fl, x.bl], [x.SEEN], W, H)(); return x.SEEN;
};
// A new game frame has been filtered into `hi`
Engine.prototype.motionFrame = function (hi, amount, now) {
  const gl = this.gl, w = this.w, h = this.h, W = w * 4, H = h * 4; if (!this.pMoH) this.motionInit(); if (!this.M.tex) this.motionTex();
  const m = this.M, x = m.tex, gap = now - m.t, first = !m.live || gap > 400;
  if (!first) { m.gaps.push(gap); if (m.gaps.length > 15) m.gaps.shift(); }
  const g = [...m.gaps].sort((a, b) => a - b)[m.gaps.length >> 1] || 16, slow = g > 24, T0 = m.T;
  if (first) { for (const t of [x.lo0, x.old[0]]) this.pass(this.pCopy, [this.lo], [t], w, h)(); for (const t of [x.OLD[0], x.SEEN]) this.pass(this.pCopy, [hi], [t], W, H)(); gl.bindFramebuffer(gl.FRAMEBUFFER, this.fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, x.ph[0], 0); gl.drawBuffers([gl.COLOR_ATTACHMENT0]); gl.clearColor(1, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
  else {
    // what is on screen right now, big and small
    this.motionShow(now - 14); this.pass(this.pMoW, [x.old[0], x.lo, x.fl, x.bl], [x.seen], w, h)();
    this.pass(this.pCopy, [x.lo], [x.lo0], w, h)();
    this.pass(this.pRigid, [this.lo, x.lo0], [x.rig], w, h)();
    let d = this.pass(this.pCore, [x.rig], [x.core], w, h); gl.uniform1f(this.pCore.u.slow, slow ? 1 : 0); d(); this.pass(this.pChg, [x.core], [x.chg], w, h)();
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, x.chg); gl.generateMipmap(gl.TEXTURE_2D);
    const st = gap / T0, go = (p, i, o, a, b, k) => { d = this.pass(p, i, [o], a, b); gl.uniform1f(p.u.step_, st); if (p.u.ms) gl.uniform1f(p.u.ms, slow ? -T0 : T0); if (p.u.k) gl.uniform1f(p.u.k, k); d(); };
    go(this.pOld, [x.OLD[0], slow ? x.cur : x.SEEN, hi, x.rig, x.chg, x.ph[0]], x.OLD[1], W, H, 4);
    go(this.pOld, [x.old[0], slow ? x.lo0 : x.seen, this.lo, x.rig, x.chg, x.ph[0]], x.old[1], w, h, 1);
    go(this.pPhase, [x.old[0], x.seen, this.lo, x.rig, x.chg, x.ph[0]], x.ph[1], w, h, 1);
    x.OLD.reverse(); x.old.reverse(); x.ph.reverse();
  }
  this.pass(this.pCopy, [hi], [x.cur], W, H)(); this.pass(this.pCopy, [this.lo], [x.lo], w, h)();
  m.live = true; m.t = now; m.slow = slow; m.T = slow ? Math.min(g, 110) : 30 + 70 * amount;
  return this.motionShow(now);
};
