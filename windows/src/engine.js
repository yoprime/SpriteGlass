// The neural filter. Runs the trained network as WebGL2 shaders.
class Engine {
  constructor(canvas, models) {
    const gl = this.gl = canvas.getContext('webgl2', { alpha: false, antialias: false, desynchronized: true, powerPreference: 'high-performance', preserveDrawingBuffer: !!globalThis.SG_KEEP });
    if (!gl || !gl.getExtension('EXT_color_buffer_float')) throw Error('This graphics driver is missing a feature the filter needs. Update it and try again.');
    this.cv = canvas; this.models = {}; this.w = this.h = 0;
    gl.bindVertexArray(gl.createVertexArray());
    const G = this.G = models.C / 4;
    const vs = '#version 300 es\nvoid main(){vec2 p=vec2(gl_VertexID&1,gl_VertexID>>1)*4.-1.;gl_Position=vec4(p,0,1);}';
    const head = '#version 300 es\nprecision highp float;precision highp int;precision highp sampler2D;\n';
    const prog = (fs) => {
      const p = gl.createProgram();
      for (const [t, s] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, head + fs]]) { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(o)); gl.attachShader(p, o); }
      gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
      const u = {}; for (let i = 0, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i < n; i++) { const a = gl.getActiveUniform(p, i).name; u[a] = gl.getUniformLocation(p, a); }
      gl.useProgram(p); for (let i = 0; i < 16; i++) if (u['t' + i]) gl.uniform1i(u['t' + i], i);
      return { p, u };
    };
    const conv = (nin, first, skip) => {
      let s = 'uniform int dil;', b = '';
      for (let i = 0; i < nin; i++) s += `uniform sampler2D t${i};`;
      for (let o = 0; o < G; o++) { s += `layout(location=${o}) out vec4 o${o};`; b += `vec4 r${o}=b[${o}];`; }
      s += `layout(std140) uniform W{mat4 w[${nin * G * 9}];vec4 b[${G}];};`;
      for (let k = 0; k < 9; k++) {
        b += `q=clamp(c+dil*ivec2(${k % 3 - 1},${(k / 3 | 0) - 1}),ivec2(0),m);`;
        for (let i = 0; i < nin; i++) { b += first ? `v=vec4(texelFetch(t0,q,0).rgb-.5,0);` : `v=max(texelFetch(t${i},q,0),0.);`; for (let o = 0; o < G; o++) b += `r${o}+=w[${(k * nin + i) * G + o}]*v;`; }
      }
      for (let o = 0; o < G; o++) b += `o${o}=r${o}${skip ? `+texelFetch(t${o},c,0)` : ''};`;
      return prog(s + `void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1,q;vec4 v;${b}}`);
    };
    this.pHead = conv(1, true, false); this.pMid = conv(G, false, true); this.pTail = conv(G, false, false);
    // Realism network (64 channels): 16 textures in, 4 out per pass, with a learned slope for negatives
    const deep = (nin) => {
      let s = '', b = '';
      for (let i = 0; i < nin; i++) s += `uniform sampler2D t${i};`;
      for (let o = 0; o < 4; o++) { s += `layout(location=${o}) out vec4 o${o};`; b += `vec4 r${o}=b[${o}];`; }
      s += `layout(std140) uniform W{mat4 w[${nin * 36}];vec4 b[4];vec4 a[${nin}];};`;
      for (let k = 0; k < 9; k++) { b += `q=clamp(c+ivec2(${k % 3 - 1},${(k / 3 | 0) - 1}),ivec2(0),m);`; for (let i = 0; i < nin; i++) { b += `v=texelFetch(t${i},q,0);` + (nin === 1 ? 'v.a=0.;' : `v=max(v,0.)+a[${i}]*min(v,0.);`); for (let o = 0; o < 4; o++) b += `r${o}+=w[${(k * nin + i) * 4 + o}]*v;`; } }
      for (let o = 0; o < 4; o++) b += `o${o}=r${o};`;
      return prog(s + `void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1,q;vec4 v;${b}}`);
    };
    this.deep = deep; this.prog = prog;
    this.pDown = prog(`uniform sampler2D t0;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy)*4;vec3 s=vec3(0);for(int y=0;y<4;y++)for(int x=0;x<4;x++)s+=texelFetch(t0,c+ivec2(x,y),0).rgb;o=vec4(s/16.,1);}`);
    this.pReal = prog(`uniform sampler2D t0,t1,t2,t3,t4,t5,t6,t7,t8,t9,t10,t11,t12,t13;uniform float k;out vec4 o;
      vec4 g(int i,ivec2 c){${Array.from({ length: 11 }, (_, i) => `if(i==${i})return texelFetch(t${i},c,0);`).join('')}return texelFetch(t11,c,0);}
      void main(){ivec2 h=ivec2(gl_FragCoord.xy),c=h/4,s=h-c*4;vec3 r=texelFetch(t12,c,0).rgb+vec3(g(s.y,c)[s.x],g(4+s.y,c)[s.x],g(8+s.y,c)[s.x]);
        o=vec4(mix(texelFetch(t13,h,0).rgb,clamp(r,0.,1.),k),1);}`);
    // Contour pass: smooth the outline, then snap back to the two colours either side, for vector-clean edges
    this.pSnap = prog(`uniform sampler2D t0;uniform float k;out vec4 o;const vec3 L=vec3(.299,.587,.114);
      void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;vec3 a=texture(t0,p).rgb;float y=0.,w=0.;
        for(int j=-3;j<=3;j++)for(int i=-3;i<=3;i++){vec2 d=vec2(i,j)*1.3;float g=exp(-dot(d,d)/5.12);y+=g*dot(texture(t0,p+d*S).rgb,L);w+=g;}y/=w;
        vec3 lo=a,hi=a;float l=dot(a,L),h=l;vec2 O[8]=vec2[8](vec2(3,0),vec2(-3,0),vec2(0,3),vec2(0,-3),vec2(2,2),vec2(2,-2),vec2(-2,2),vec2(-2,-2));
        for(int i=0;i<8;i++){vec3 q=texture(t0,p+O[i]*S).rgb;float v=dot(q,L);if(v<l){l=v;lo=q;}if(v>h){h=v;hi=q;}}
        float t=clamp((clamp((y-l)/max(h-l,1e-3),0.,1.)-.5)*2.6+.5,0.,1.);
        o=vec4(mix(a,mix(lo,hi,t),k*clamp((h-l-.04)/.08,0.,1.)),1);}`);
    // Form shading: shapes darken gently towards their outline, more on the side away from the light. At every edge only the smaller shape is shaded: that is the object, the other is background.
    this.pReg = prog(`uniform sampler2D t0,t1;uniform int dil;out vec4 o;   // t0 region size so far, t1 distance to edge
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float D=texelFetch(t1,c,0).z,r=dil==0?D:texelFetch(t0,c,0).x;
        if(dil>0)for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){ivec2 q=clamp(c+dil*ivec2(x,y),ivec2(0),m);float E=texelFetch(t1,q,0).z;if(length(vec2(q-c))<=max(D,E))r=max(r,texelFetch(t0,q,0).x);}
        o=vec4(min(r,999.),0,0,1);}`);
    this.pForm = prog(`uniform sampler2D t0,t1;out vec4 o;
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float s=0.,w=0.;
        float D0=texelFetch(t1,c,0).z;for(int y=-4;y<=4;y++)for(int x=-4;x<=4;x++){ivec2 q=clamp(c+ivec2(x,y),ivec2(0),m);vec4 j=texelFetch(t1,q,0);float R=texelFetch(t0,q,0).x;if(length(vec2(x,y))>max(max(D0,j.z),1.5))continue;
          vec2 d=j.x<0.?vec2(0):(j.xy-vec2(q))/max(j.z,.7);float side=.5+.5*dot(d,normalize(vec2(.55,.85)));
          float O=0.;for(int i=1;i<=5;i++)O=max(O,j.x<0.?0.:texelFetch(t0,clamp(ivec2(j.xy+d*float(i)+.5),ivec2(0),m),0).x);
          float big=smoothstep(2.2,4.5,R)*smoothstep(1.,1.3,O/max(R,1.)),rad=clamp(R*.55,1.5,11.);
          float g=exp(-float(x*x+y*y)/9.);s+=g*big*(.25+.95*side)*exp(-j.z*j.z/(rad*rad));w+=g;}
        o=vec4(s/w);}`);
    this.pShade = prog(`uniform sampler2D t0,t1;uniform float k;out vec4 o;void main(){vec4 a=texelFetch(t0,ivec2(gl_FragCoord.xy),0);float s=texture(t1,gl_FragCoord.xy/vec2(textureSize(t0,0))).r*k;
      vec3 dk=a.rgb*mix(vec3(.62),a.rgb/(max(a.r,max(a.g,a.b))+.05),.28);o=vec4(mix(a.rgb,dk,clamp(s,0.,1.)),1);}`);
    // Ink outlines. 1: soften, 2: which way every edge runs, 3: find the black outlines the artist drew, 4: keep long clean ones, 5: redraw them at one weight
    this.pInk1 = prog(`uniform sampler2D t0;out vec4 o;void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;vec3 s=vec3(0);float w=0.;
      for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){float g=exp(-float(i*i+j*j)/2.4);s+=g*texture(t0,p+vec2(i,j)*S).rgb;w+=g;}o=vec4(s/w,1);}`);
    this.pInk2 = prog(`uniform sampler2D t0;out vec4 o;vec3 T(ivec2 c){return texelFetch(t0,clamp(c,ivec2(0),textureSize(t0,0)-1),0).rgb;}
      void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec3 a=T(c+ivec2(-1,-1)),b=T(c+ivec2(0,-1)),d=T(c+ivec2(1,-1)),e=T(c+ivec2(-1,0)),f=T(c+ivec2(1,0)),g=T(c+ivec2(-1,1)),h=T(c+ivec2(0,1)),i=T(c+ivec2(1,1));
        vec3 x=(d+2.*f+i-a-2.*e-g)*.125,y=(g+2.*h+i-a-2.*b-d)*.125;o=vec4(dot(x,x),dot(y,y),dot(x,y),1.)*vec4(64,64,64,1);}`);
    this.pInk3 = prog(`uniform sampler2D t0,t1,t2,t3;out vec4 o;const vec3 L=vec3(.299,.587,.114);   // t0 picture, t1 tensor, t2 native pixels, t3 softened
      float Y(vec2 p){vec2 S=1./vec2(textureSize(t3,0));return dot(texture(t3,p).rgb*.4+(texture(t3,p+vec2(1.5,0)*S).rgb+texture(t3,p-vec2(1.5,0)*S).rgb+texture(t3,p+vec2(0,1.5)*S).rgb+texture(t3,p-vec2(0,1.5)*S).rgb)*.15,L);}
      void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;vec3 j=vec3(0);for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++)j+=exp(-float(x*x+y*y)/4.5)*texture(t1,p+vec2(x,y)*S).xyz;
        float t=.5*atan(2.*j.z,j.x-j.y);vec2 n=vec2(cos(t),sin(t)),N=n*S;
        ivec2 c=ivec2(gl_FragCoord.xy)/4,z=textureSize(t2,0)-1;float bz=0.;for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){vec3 u=texelFetch(t2,clamp(c+ivec2(x,y),ivec2(0),z),0).rgb,v=texelFetch(t2,clamp(c+ivec2(x+1,y),ivec2(0),z),0).rgb,w=texelFetch(t2,clamp(c+ivec2(x,y+1),ivec2(0),z),0).rgb;bz+=step(.12,length(u-v))+step(.12,length(u-w));}
        float l=Y(p),l1=Y(p+N),l2=Y(p-N);
        float v=min(Y(p+N*5.),Y(p-N*5.))-l;
        float bk=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)bk=min(bk,dot(texelFetch(t2,clamp(c+ivec2(x,y),ivec2(0),z),0).rgb,L));   // is there real black here?
        float val=l<=l1&&l<=l2&&l<.5?smoothstep(.025,.09,v)*(1.-smoothstep(46.,60.,bz))*(1.-smoothstep(.12,.17,bk)):0.;
        float off=.5*(l2-l1)/max(l1+l2-2.*l,1e-4);
        o=vec4(0,val,t,clamp(off,-.6,.6));}`);
    this.pInk4 = prog(`uniform sampler2D t0;uniform float thr;out vec4 o;vec4 T(vec2 p){return texelFetch(t0,clamp(ivec2(p),ivec2(0),textureSize(t0,0)-1),0);}
      void main(){vec2 p=gl_FragCoord.xy;vec4 a=T(p);o=vec4(0);if(a.y<.2)return;vec2 n=vec2(cos(a.z),sin(a.z)),t=vec2(-n.y,n.x);
        float s=0.,run=0.;for(int k=-1;k<=1;k+=2){vec2 q=p,u=t*float(k);float r=1.;
          for(int i=0;i<6;i++){q+=u*2.5;float b=0.;vec2 bq=q;float bt=0.;for(int j=-2;j<=2;j++){vec2 w=q+vec2(-u.y,u.x)*float(j)*.8;vec4 c=T(w);float g=c.y*.4;if(g>b){b=g;bq=w;bt=c.z;}}
            if(b<.03){r=0.;}run+=r;s+=min(b,thr*2.)*r;if(b>0.){q=bq;vec2 v=vec2(-sin(bt),cos(bt));u=dot(v,u)<0.?-v:v;}}}
        o=vec4(run>=7.&&s/12.>.056?1.:0.,a.z,a.w,1);}`);
    this.pInk5 = prog(`uniform sampler2D t0,t1;uniform float k,wd;out vec4 o;
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float d=9.;
        for(int y=-5;y<=5;y++)for(int x=-5;x<=5;x++){vec4 q=texelFetch(t1,clamp(c+ivec2(x,y),ivec2(0),m),0);if(q.x<.5)continue;vec2 n=vec2(cos(q.y),sin(q.y)),r=-vec2(x,y)-n*q.z;d=min(d,length(vec2(dot(r,n),max(abs(dot(r,vec2(-n.y,n.x)))-1.2,0.))));}
        vec3 a=texelFetch(t0,c,0).rgb;o=vec4(mix(a,vec3(.075,.05,.09),k*clamp(wd+.5-d,0.,1.)),1);}`);
    // Shadows: a network finds the characters, shades their bodies as if lit from above-left, casts a soft shadow, and spots the game's own flat one
    this.pSha = prog(`uniform sampler2D t0,t1,t2;uniform float keep;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec4 a=texelFetch(t0,c,0);float f=1./(1.+exp(-4.*a.y)),b=1./(1.+exp(-4.*a.z)),nr=0.,fb=0.;
      for(int y=-14;y<=6;y+=2)for(int x=-12;x<=12;x+=2){vec4 e=texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0);nr+=smoothstep(.55,.85,1./(1.+exp(-4.*e.y)));fb+=smoothstep(.5,.8,1./(1.+exp(-4.*e.z)));}   /* a cast shadow needs a definite character, and is strongest where the game drew one too */
      float ok=smoothstep(6.,22.,nr)*(.45+.55*smoothstep(3.,14.,fb));a.x*=mix(ok,1.,smoothstep(.35,.6,f));
      vec3 q=texelFetch(t2,c,0).rgb;float sum=0.,most=0.,who=0.;for(int y=-6;y<=6;y++)for(int x=-54;x<=54;x+=3){ivec2 g=clamp(c+ivec2(x,y),ivec2(0),m);vec3 d=texelFetch(t2,g,0).rgb-q;vec4 e=texelFetch(t0,g,0);float z=exp(-dot(d,d)/.0025),u=smoothstep(.5,.85,1./(1.+exp(-4.*e.z)));sum+=z*u;most+=z;}
      for(int y=-26;y<=2;y+=2)for(int x=-36;x<=36;x+=4)who+=smoothstep(.55,.85,1./(1.+exp(-4.*texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0).y)));   /* the flat shadow is one colour: spread across all of it */
      b=smoothstep(.12,.3,sum/max(most,1.))*smoothstep(3.,9.,sum)*smoothstep(1.5,8.,who)*smoothstep(.55,.4,dot(q,vec3(.333)));
      o=mix(vec4(clamp(a.x+1.,.3,1.2),f,b*(1.-smoothstep(.75,.95,f)),1),texelFetch(t1,c,0),keep);}`);
    this.pFlo = prog(`uniform sampler2D t0,t1;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float w=1.;for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++){vec4 s=texelFetch(t1,clamp(c+ivec2(x,y),ivec2(0),m),0);w=min(w,1.-smoothstep(.15,.4,max(s.y,s.z)));}o=vec4(texelFetch(t0,c,0).rgb,1)*(w+1e-4);}`);
    this.pWide = prog(`uniform sampler2D t0;uniform vec2 dir;uniform float sg;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;int r=int(ceil(sg*2.5));vec4 s=vec4(0);for(int i=-r;i<=r;i++)s+=texelFetch(t0,clamp(c+ivec2(dir)*i,ivec2(0),m),0)*exp(-float(i*i)/(2.*sg*sg))/sg;o=s;}`);
    this.pShd = prog(`uniform sampler2D t0,t1,t2,t3;uniform float k;out vec4 o;   // picture, shadow map, native pixels, floor colour
      void main(){vec2 S=vec2(textureSize(t1,0)),p=gl_FragCoord.xy/vec2(textureSize(t0,0)),q=p*S-.5;vec3 c=texelFetch(t0,ivec2(gl_FragCoord.xy),0).rgb;ivec2 b=ivec2(floor(q+.5)),m=ivec2(S)-1;vec3 a=vec3(0);float w=0.,bl=0.,bw=0.;
        for(int y=-4;y<=4;y++)for(int x=-4;x<=4;x++){ivec2 g=clamp(b+ivec2(x,y),ivec2(0),m);vec2 d=vec2(b+ivec2(x,y))-q;vec3 s=texelFetch(t1,g,0).xyz,e=texelFetch(t2,g,0).rgb-c;float r=dot(d,d),u=exp(-r/2.6-dot(e,e)/.035)+1e-5,v=exp(-r/5.);a+=s*u;w+=u;bl+=s.z*v;bw+=v;}
        a/=w;bl=smoothstep(.06,.5,bl/bw)*(1.-smoothstep(.5,.8,a.y));vec4 f=texture(t3,p);vec3 fl=f.rgb/max(f.a,1e-4);
        float s=a.x,l=mix(1.,s,min(1.,k*1.15));if(s<1.)l=pow(l,1.+1.*k*a.y);
        vec3 r=c*mix(vec3(l),pow(vec3(max(l,.001)),vec3(1.02,1.03,.94)),.8);   /* shade leans slightly cool */
        float own=bl*smoothstep(.02,.2,dot(fl,vec3(.333))-dot(c,vec3(.333)));r=mix(r,fl*vec3(.56,.555,.58)+(c-texture(t0,(gl_FragCoord.xy+vec2(3,0))/vec2(textureSize(t0,0))).rgb)*.1,own*k);o=vec4(clamp(r,0.,1.),1);}`);
    // Glow: a network finds fire, energy and electricity; its own colour then spills out as light
    this.pOwn = prog(`uniform sampler2D t0,t1;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;if(texelFetch(t1,c,0).x<0.){o=vec4(0);return;}vec3 q=texelFetch(t0,c,0).rgb;float a=0.,b=0.;   /* are these colours also used just outside, on something that isn't glowing? */
      for(int y=-22;y<=22;y+=2)for(int x=-22;x<=22;x+=2){ivec2 g=clamp(c+ivec2(x,y),ivec2(0),m);vec3 d=texelFetch(t0,g,0).rgb-q;float s=exp(-dot(d,d)/.006),l=texelFetch(t1,g,0).x;if(l>0.)a+=s;else if(l<-1.)b+=s;}o=vec4(b/(a+b+.01),1,0,1);}`);
    this.pEmit = prog(`uniform sampler2D t0,t1,t2,t3,t4;uniform float keep;out vec4 o;
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;float s=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)s+=1./(1.+exp(-texelFetch(t1,clamp(c+ivec2(x,y),ivec2(0),m),0).x))/9.;
        float hot=0.;for(int y=-8;y<=8;y+=2)for(int x=-8;x<=8;x+=2){ivec2 g=clamp(c+ivec2(x,y),ivec2(0),m);if(texelFetch(t1,g,0).x>0.){vec3 e=texelFetch(t0,g,0).rgb;hot=max(hot,dot(e,vec3(.36,.42,.22)));}}   /* real fire and energy have a bright heart; orange cloth doesn't */
        vec3 q=texelFetch(t0,c,0).rgb;float v=max(q.r,max(q.g,q.b)),f=smoothstep(.45,.75,s)*smoothstep(.3,.75,v)*smoothstep(.62,.72,hot);{vec2 w=vec2(0);for(int y=-9;y<=9;y+=1)for(int x=-9;x<=9;x+=1)w+=texelFetch(t4,clamp(c+ivec2(x,y),ivec2(0),m),0).xy;float bd=0.;for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++)bd+=texelFetch(t3,clamp(c+ivec2(x,y)*2,ivec2(0),m),0).y/25.;f*=1.-smoothstep(.3-.1*bd,.5-.1*bd,w.x/max(w.y,1.));}vec3 e=q*q*f;o=vec4(max(e,texelFetch(t2,c,0).rgb*keep),1);}`);
    this.pBlur = prog(`uniform sampler2D t0;uniform vec2 dir;uniform float sg;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1,d=ivec2(dir);int r=int(ceil(sg*2.5));vec3 s=vec3(0);float w=0.;
      for(int i=-r;i<=r;i++){ivec2 q=c+d*i;float g=exp(-float(i*i)/(2.*sg*sg));w+=g;if(all(greaterThanEqual(q,ivec2(0)))&&all(lessThanEqual(q,m)))s+=texelFetch(t0,q,0).rgb*g;}o=vec4(s/w,1);}`);
    this.pGlow = prog(`uniform sampler2D t0,t1,t2,t3,t4;uniform float k;out vec4 o;void main(){vec2 p=gl_FragCoord.xy/vec2(textureSize(t0,0));vec3 c=texelFetch(t0,ivec2(gl_FragCoord.xy),0).rgb,a=texture(t1,p).rgb,b=texture(t2,p).rgb,d=texture(t3,p).rgb,e=texture(t4,p).rgb;
      vec3 h=a*.35+b*1.*(1.-.6*min(max(e.r,max(e.g,e.b)),1.))+d*1.25;c*=1.+k*2.2*d;   /* light falling on whatever is nearby */
      o=vec4(1.-(1.-min(c,1.))*exp(-k*1.5*h),1);}`);
    // Realistic colours, worked out in OKLab: pale tints fall towards neutral, strong colours keep most of their strength, midtones deepen, yellow-greens turn olive, blues soften but stay light
    this.pNear = prog(`uniform sampler2D t0;out vec4 o;
      vec3 lab(vec3 s){vec3 l=mix(s/12.92,pow((s+.055)/1.055,vec3(2.4)),step(.04045,s));
        l=pow(max(vec3(dot(l,vec3(.41222147,.53633254,.05144599)),dot(l,vec3(.2119035,.68069955,.10739696)),dot(l,vec3(.08830246,.28171884,.6299787))),0.),vec3(1./3.));
        return vec3(dot(l,vec3(.21045426,.79361778,-.00407205)),dot(l,vec3(1.9779985,-2.4285922,.4505937)),dot(l,vec3(.02590404,.78277177,-.80867577)));}
      void main(){ivec2 p=ivec2(gl_FragCoord.xy),n=textureSize(t0,0)-1;vec3 near=vec3(0);for(int y=-8;y<=8;y++)for(int x=-8;x<=8;x++){vec3 q=lab(texelFetch(t0,clamp(p+ivec2(x,y),ivec2(0),n),0).rgb);float c=length(q.yz),e=exp(-float(x*x+y*y)/40.)*smoothstep(.05,.09,c)*step(.35,q.x)*step(0.,q.z)*step(q.y,q.z*1.2);near+=vec3(q.yz/max(c,.01),1)*e*.05;}o=vec4(near,1);}`);
    this.pReal2 = prog(`uniform sampler2D t0,t1;uniform float k;out vec4 o;
      float hump(float h,float c,float w){float d=abs(mod(h-c+180.,360.)-180.);return smoothstep(w,0.,d);}
      vec3 lab(vec3 s){vec3 l=mix(s/12.92,pow((s+.055)/1.055,vec3(2.4)),step(.04045,s));
        l=pow(max(vec3(dot(l,vec3(.41222147,.53633254,.05144599)),dot(l,vec3(.2119035,.68069955,.10739696)),dot(l,vec3(.08830246,.28171884,.6299787))),0.),vec3(1./3.));
        return vec3(dot(l,vec3(.21045426,.79361778,-.00407205)),dot(l,vec3(1.9779985,-2.4285922,.4505937)),dot(l,vec3(.02590404,.78277177,-.80867577)));}
      void main(){ivec2 p=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec2 S=1./vec2(m+1),P=gl_FragCoord.xy*S;vec3 s=texelFetch(t0,p,0).rgb,g=vec3(0),mid=vec3(0);float gw=0.;   /* judge the colour from its surroundings, so dither doesn't turn into speckle */
        for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)mid+=texture(t0,P+1.5*vec2(x,y)*S).rgb/9.;
        for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){vec3 q=texture(t0,P+1.5*vec2(x,y)*S).rgb,d=q-mid;float e=exp(-float(x*x+y*y)/7.-dot(d,d)/.06);g+=q*e;gw+=e;}
        vec3 near=texture(t1,P).xyz;float around=near.z>.4?degrees(atan(near.y,near.x)):109.;   /* skin or olive? the same pale highlight is used for both */
        vec3 z=lab(s),z0=lab(g/gw),l;float L0=z.x,L=z0.x;vec2 a0=z.yz,a=z0.yz;
        float C=length(a),h=degrees(atan(a.y,a.x+1e-7)),st=smoothstep(.07,.17,C),blue=hump(h,240.,75.),warm=hump(h,58.,34.),lime=hump(h,109.,mix(36.,21.,smoothstep(.6,.85,L)))*smoothstep(.175,.145,C)*smoothstep(86.,95.,around),pink=hump(h,5.,45.),skin=max(warm,smoothstep(95.,86.,around)*hump(h,100.,40.)*smoothstep(.17,.12,C))*smoothstep(.68,.82,L)*smoothstep(.03,.06,C);
        float olive=lime*smoothstep(.045,.08,C);
        float N=C*mix(.38+.22*warm+.26*skin-.12*pink,.77,st*(1.-.7*blue));N=mix(N,.062+.16*C,olive);
        float D=L-(.095*smoothstep(.12,.5,L)*smoothstep(1.,.72,L)+.02)*(1.-blue)*(1.-.5*skin)*smoothstep(0.,.03,C+.012)+.03*blue*smoothstep(.6,.8,L)*smoothstep(.04,.09,C);D=mix(D,L*.98-.20*smoothstep(.35,.75,L)-.03,olive);
        h+=pink*18.-hump(h,88.,14.)*8.*(1.-olive)+olive*5.-smoothstep(95.,86.,around)*hump(h,105.,30.)*smoothstep(.17,.12,C)*smoothstep(.7,.85,L)*26.-blue*8.-hump(h,42.,14.)*st*6.;float t=radians(h)-atan(a.y,a.x+1e-7),v=N/max(C,.012);vec2 b=mat2(cos(t),sin(t),-sin(t),cos(t))*a0*min(v,1.4);L=L0+(D-L)*k;a=mix(a0,b,k);
        l=vec3(L+.39633778*a.x+.21580376*a.y,L-.10556135*a.x-.06385417*a.y,L-.08948418*a.x-1.29148555*a.y);l=l*l*l;
        l=clamp(vec3(dot(l,vec3(4.07674166,-3.30771159,.23096993)),dot(l,vec3(-1.26843800,2.60975740,-.34131940)),dot(l,vec3(-.00419609,-.70341861,1.70761470))),0.,1.);
        o=vec4(mix(l*12.92,1.055*pow(l,vec3(1./2.4))-.055,step(.0031308,l)),1);}`);
    // Crisp edges: find the dark side of every real edge, follow it, then lay a thin line of the same colour, only deeper
    this.pEdge1 = prog(`uniform sampler2D t0,t1,t2;out vec4 o;const vec3 L=vec3(.299,.587,.114);
      void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;vec3 j=vec3(0);for(int y=-2;y<=2;y++)for(int x=-2;x<=2;x++)j+=exp(-float(x*x+y*y)/3.)*texture(t1,p+vec2(x,y)*1.5*S).xyz;
        float t=.5*atan(2.*j.z,j.x-j.y);vec2 n=vec2(cos(t),sin(t))*S;float a=0.,b=0.,u=0.,v=0.;
        for(int i=-7;i<=7;i++){float f=float(i),q=dot(texture(t0,p+n*f).rgb,L),g=exp(-f*f/2.4),h=exp(-f*f/18.);a+=q*g;u+=g;b+=q*h;v+=h;}
        ivec2 c=ivec2(gl_FragCoord.xy)/4,z=textureSize(t2,0)-1;float bz=0.;for(int y=-3;y<=3;y+=2)for(int x=-3;x<=3;x+=2){vec3 e=texelFetch(t2,clamp(c+ivec2(x,y),ivec2(0),z),0).rgb;bz+=step(.1,length(e-texelFetch(t2,clamp(c+ivec2(x+1,y),ivec2(0),z),0).rgb))+step(.1,length(e-texelFetch(t2,clamp(c+ivec2(x,y+1),ivec2(0),z),0).rgb));}
        o=vec4(b/v-a/u,t,1.-.75*smoothstep(13.,23.,bz),1);}`);
    this.pEdge2 = prog(`uniform sampler2D t0,t1,t2;uniform float k;out vec4 o;vec4 T(vec2 p){return texelFetch(t1,clamp(ivec2(p),ivec2(0),textureSize(t1,0)-1),0);}
      void main(){vec2 p=gl_FragCoord.xy;vec4 a=T(p);vec3 c=texelFetch(t0,ivec2(p),0).rgb,lo=c,hi=c;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec3 e=texelFetch(t0,clamp(ivec2(p)+2*ivec2(x,y),ivec2(0),textureSize(t0,0)-1),0).rgb;lo=min(lo,e);hi=max(hi,e);}c=clamp(c+2.2*k*(c-texelFetch(t2,ivec2(p),0).rgb),lo,hi);   /* steepen edges, never past the colours either side */
        float s=a.x*1.5,w=1.5;
        for(int d=-1;d<=1;d+=2){vec2 q=p,u=vec2(-sin(a.y),cos(a.y))*float(d);for(int i=1;i<=6;i++){q+=u*1.4;vec4 e=T(q);float g=exp(-float(i*i)/16.);s+=e.x*g;w+=g;vec2 v=vec2(-sin(e.y),cos(e.y));u=dot(v,u)<0.?-v:v;}}
        float l=smoothstep(.022-.01*k,.052-.016*k,s/w)*a.z*min(k*1.3,1.);vec3 dk=c*mix(vec3(.34-.14*k),.42*c/(max(c.r,max(c.g,c.b))+.04),.4);
        o=vec4(mix(c,dk,l*.92),1);}`);
    this.pRes = prog(`uniform sampler2D t0,t1;uniform float k;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec4 r=texelFetch(t1,c,0);o=vec4(clamp(texelFetch(t0,c,0).rgb+k*r.rgb,0.,1.),1./(1.+exp(-4.*r.a)));}`);
    this.pCopy1 = prog(`uniform sampler2D t0;out vec4 o;void main(){o=texelFetch(t0,ivec2(gl_FragCoord.xy),0);}`);
    this.pTidy = prog(`uniform sampler2D t0;uniform float amt;out vec4 o;ivec2 m;const mat3 Y=mat3(.299,-.1687,.5,.587,-.3313,-.4187,.114,.5,-.0813);
      vec3 T(ivec2 c){return Y*texelFetch(t0,clamp(c,ivec2(0),m),0).rgb;}
      void main(){ivec2 c=ivec2(gl_FragCoord.xy);m=textureSize(t0,0)-1;vec3 a=T(c);float g=0.;for(int i=0;i<16;i++){float t=float(i)*2.4,r=1.2+float(i)*.28;g+=T(c+ivec2(round(vec2(cos(t),sin(t))*r))).x;}
        float area=1.-smoothstep(.27,.38,g/16.),sl=0.,wl=0.,wc=0.;vec2 sc=vec2(0);
        for(int y=-5;y<=5;y++)for(int x=-5;x<=5;x++){float r=float(x*x+y*y);if(r>27.)continue;vec3 b=T(c+ivec2(x,y));float l=abs(b.x-a.x),q=abs(b.y-a.y)+abs(b.z-a.z);
          float D=amt*1.4*area*(1.-smoothstep(.24,.40,max(a.x,b.x)))*smoothstep(.09,.15,min(a.x,b.x)),u=l/(.03*amt+D*.05+1e-4),v=q/(.05*amt+D*.09+1e-4),k=exp(-r/(3.6+D*14.)-u*u-v*v);sl+=b.x*k;wl+=k;
          u=l/(.055*amt+D*.05+1e-4);v=q/(.085*amt+D*.08+1e-4);k=exp(-r/16.-u*u-v*v);sc+=b.yz*k;wc+=k;}
        vec3 z=vec3(sl/wl,sc/wc);o=vec4(clamp(vec3(z.x+1.402*z.z,z.x-.344136*z.y-.714136*z.z,z.x+1.772*z.y),0.,1.),1);}`);
    // Take out speckle without touching edges
    this.pClean = prog(`uniform sampler2D t0;uniform float amt;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec3 a=texelFetch(t0,c,0).rgb,s=vec3(0);float w=0.;
      for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){if(x*x+y*y>12)continue;vec3 b=texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0).rgb,d=abs(b-a);float e=d.r+d.g+d.b,k=exp(-float(x*x+y*y)/4.5-e*e/(.006*amt+1e-5));s+=b*k;w+=k;}o=vec4(s/w,1);}`);
    // Detail pass: lift fine and medium detail, with a limit so edges don't glow
    this.pDetail = prog(`uniform sampler2D t0,t1;uniform float k,focus;out vec4 o;
      float h(ivec2 p){uvec2 q=uvec2(p)*uvec2(1597334673u,3812015801u);return float((q.x^q.y)*1597334673u)/4294967295.;}
      void main(){vec2 S=1./vec2(textureSize(t0,0)),p=gl_FragCoord.xy*S;float fg=smoothstep(.3,.65,texture(t1,p).r),K=k*(focus>0.?mix(1.-.55*focus,1.+.45*focus,fg):1.);vec3 c=texture(t0,p).rgb,a=c*.2,b=vec3(0);
        for(int i=0;i<8;i++){float t=float(i)*.7854;vec2 d=vec2(cos(t),sin(t))*S;a+=texture(t0,p+d*1.9).rgb*.1;b+=texture(t0,p+d*3.2).rgb*.055+texture(t0,p+d.yx*6.8).rgb*.07;}
        vec3 d=(.95*(c-a)+.35*(c-b))*K;float act=smoothstep(.004,.03,dot(abs(c-b),vec3(.34)));
        ivec2 q=ivec2(gl_FragCoord.xy);float n=(h(q)+h(q+ivec2(1,0))+h(q+ivec2(0,1))+h(q+1))*.5-1.,l=dot(c,vec3(.33));
        o=vec4(clamp(c+.1*tanh(d/.1)+K*.012*n*act*min(l*5.,1.)*min((1.-l)*4.,1.),0.,1.),1);}`);
    // Lettering: a network finds it, then an exact pixel rule (Scale2x, twice) cleans its corners without changing its shape
    this.pEpx = prog(`uniform sampler2D t0;out vec4 o;vec3 T(ivec2 c){return texelFetch(t0,clamp(c,ivec2(0),textureSize(t0,0)-1),0).rgb;}
      bool eq(vec3 a,vec3 b){vec3 d=abs(a-b);return max(d.r,max(d.g,d.b))<.157;}
      void main(){ivec2 h=ivec2(gl_FragCoord.xy),c=h/2,s=h-c*2;vec3 p=T(c),u=T(c-ivec2(0,1)),d=T(c+ivec2(0,1)),l=T(c-ivec2(1,0)),r=T(c+ivec2(1,0));
        vec3 a=s.x==0?l:r,b=s.y==0?u:d,g=T(c+s*2-1);o=vec4(!eq(u,d)&&!eq(l,r)&&eq(a,b)&&!eq(g,a)?a:p,1);}`);
    this.pText = prog(`uniform sampler2D t0,t1,t2,t3,t4,t5;uniform float k;out vec4 o;
      float M(ivec2 h){h=clamp(h,ivec2(0),textureSize(t0,0)-1);ivec2 c=h/4,s=h-c*4;vec4 v=s.y==0?texelFetch(t2,c,0):s.y==1?texelFetch(t3,c,0):s.y==2?texelFetch(t4,c,0):texelFetch(t5,c,0);return v[s.x];}
      void main(){ivec2 h=ivec2(gl_FragCoord.xy);float m=(M(h)*2.+M(h+ivec2(1,0))+M(h-ivec2(1,0))+M(h+ivec2(0,1))+M(h-ivec2(0,1)))/6.;
        if(m>-1.6){float z=-9.;ivec2 c=h/4,l=textureSize(t2,0)-1;for(int y=-4;y<=4;y+=2)for(int x=-9;x<=9;x+=2){ivec2 q=clamp(c+ivec2(x,y),ivec2(0),l);vec4 a=max(texelFetch(t3,q,0),texelFetch(t4,q,0));z=max(z,dot(a,vec4(.25)));}m=mix(-9.,m,smoothstep(2.2,3.,z));}   /* real lettering has a very sure patch close by; hair and buckles don't */
        vec3 e=vec3(0);float B[5]=float[5](.05,.245,.41,.245,.05);for(int y=0;y<5;y++)for(int x=0;x<5;x++)e+=texelFetch(t1,clamp(h+ivec2(x-2,y-2),ivec2(0),textureSize(t0,0)-1),0).rgb*B[x]*B[y];
        o=vec4(mix(texelFetch(t0,h,0).rgb,e,k*smoothstep(-1.6,.2,m)),1);}`);
    // Hold the enhancer to the game's own colours and texture: it may add detail but not drift
    this.pDiff = prog(`uniform sampler2D t0,t1;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec3 s=vec3(0);for(int y=0;y<4;y++)for(int x=0;x<4;x++)s+=texelFetch(t0,c*4+ivec2(x,y),0).rgb;o=vec4(texelFetch(t1,c,0).rgb-s/16.,1);}`);
    this.pMixD = prog(`uniform sampler2D t0;uniform float fine;out vec4 o;void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec3 s=vec3(0);float w=0.;
      for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){float g=exp(-float(x*x+y*y)/5.12);s+=g*texelFetch(t0,clamp(c+ivec2(x,y),ivec2(0),m),0).rgb;w+=g;}o=vec4(mix(s/w,texelFetch(t0,c,0).rgb,fine),1);}`);
    this.pLock = prog(`uniform sampler2D t0,t1;uniform float k;out vec4 o;void main(){vec2 p=gl_FragCoord.xy/vec2(textureSize(t0,0));vec2 S=vec2(textureSize(t1,0)),q=p*S-.5,f=fract(q);f=f*f*(3.-2.*f);
      o=vec4(clamp(texelFetch(t0,ivec2(gl_FragCoord.xy),0).rgb+k*texture(t1,(floor(q)+f+.5)/S).rgb,0.,1.),1);}`);
    // Gradient smoothing. First mark flat areas (alpha), so textures and small details are left alone...
    this.pFlat = prog(`uniform sampler2D t0,t1;uniform float thr;out vec4 o;
      float ch(vec3 a,vec3 b){vec3 d=abs(a-b);float m=max(d.r,max(d.g,d.b));return m>.012&&m<thr?1.:0.;}
      void main(){ivec2 h=ivec2(gl_FragCoord.xy),c=h/4,m=textureSize(t1,0)-1;float n=0.;
        for(int y=-6;y<=6;y++)for(int x=-6;x<=6;x++){ivec2 q=c+ivec2(x,y);vec3 a=texelFetch(t1,clamp(q,ivec2(0),m),0).rgb;
          n+=ch(a,texelFetch(t1,clamp(q+ivec2(1,0),ivec2(0),m),0).rgb)+ch(a,texelFetch(t1,clamp(q+ivec2(0,1),ivec2(0),m),0).rgb);}
        o=vec4(texelFetch(t0,h,0).rgb,1.-smoothstep(22.,36.,n));}`);
    // ...measure how far each pixel is from a hard edge (jump flooding)...
    this.pSeed = prog(`uniform sampler2D t0;uniform float thr;out vec4 o;
      bool hard(vec3 a,ivec2 q){vec3 d=abs(a-texelFetch(t0,clamp(q,ivec2(0),textureSize(t0,0)-1),0).rgb);return max(d.r,max(d.g,d.b))>=thr;}
      void main(){ivec2 c=ivec2(gl_FragCoord.xy);vec3 a=texelFetch(t0,c,0).rgb;
        o=hard(a,c+ivec2(1,0))||hard(a,c-ivec2(1,0))||hard(a,c+ivec2(0,1))||hard(a,c-ivec2(0,1))?vec4(vec2(c),0,1):vec4(-9999,-9999,9999,1);}`);
    this.pJump = prog(`uniform sampler2D t0;uniform int dil;out vec4 o;
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec4 b=vec4(-9999,-9999,9999,1);
        for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec4 q=texelFetch(t0,clamp(c+dil*ivec2(x,y),ivec2(0),m),0);float d=distance(q.xy,vec2(c));if(q.x>=0.&&d<b.z)b=vec4(q.xy,d,1);}o=b;}`);
    // ...then blend ever-wider neighbourhoods, never across a real edge, so colour bands melt into gradients
    this.pSmooth = prog(`uniform sampler2D t0,t1;uniform float thr;uniform int dil;out vec4 o;
      void main(){ivec2 c=ivec2(gl_FragCoord.xy),m=textureSize(t0,0)-1;vec4 a=texelFetch(t0,c,0);if(a.a<=0.){o=a;return;}
        vec3 s=a.rgb*4.;float w=4.,D=texelFetch(t1,c/4,0).z*4.;
        for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){if(x==0&&y==0)continue;ivec2 q=clamp(c+dil*ivec2(x,y),ivec2(0),m);
          if(dil>2&&length(vec2(q-c))>max(D,texelFetch(t1,q/4,0).z*4.))continue;   // that far would mean jumping over an outline
          vec4 b=texelFetch(t0,q,0);
          vec3 d=abs(b.rgb-a.rgb);float k=(x==0||y==0?2.:1.)*b.a*(1.-smoothstep(thr*.75,thr,max(d.r,max(d.g,d.b))));s+=b.rgb*k;w+=k;}
        o=vec4(mix(a.rgb,s/w,a.a),a.a);}`);
    // pick the game's real pixels out of the enlarged picture
    this.pPick = prog(`uniform sampler2D t0;uniform vec4 r;uniform vec2 n;out vec4 o;
      void main(){vec2 p=r.xy+gl_FragCoord.xy*r.zw/n;o=vec4(texelFetch(t0,clamp(ivec2(p),ivec2(0),textureSize(t0,0)-1),0).rgb,1);}`);
    this.pShuf = prog(`uniform sampler2D t0,t1,t2,t3,t4,t5,t6,t7;uniform sampler2D hi[4];uniform float k;out vec4 o;
      vec4 g(int i,ivec2 c){return i==0?texelFetch(t0,c,0):i==1?texelFetch(t1,c,0):i==2?texelFetch(t2,c,0):i==3?texelFetch(t3,c,0):i==4?texelFetch(t4,c,0):i==5?texelFetch(t5,c,0):i==6?texelFetch(t6,c,0):i==7?texelFetch(t7,c,0):i==8?texelFetch(hi[0],c,0):i==9?texelFetch(hi[1],c,0):i==10?texelFetch(hi[2],c,0):texelFetch(hi[3],c,0);}
      uniform sampler2D src;
      void main(){ivec2 h=ivec2(gl_FragCoord.xy),c=h/4,s=h-c*4;o=vec4(texelFetch(src,c,0).rgb+k*vec3(g(s.y,c)[s.x],g(4+s.y,c)[s.x],g(8+s.y,c)[s.x]),1);}`);
    gl.uniform1iv(this.pShuf.u['hi[0]'], [8, 9, 10, 11]); gl.uniform1i(this.pShuf.u.src, 12);
    this.pShow = prog(`uniform sampler2D t0,t1;uniform vec4 r;uniform vec2 cs;uniform float sharp,scan,split,grain,vint,seed;out vec4 o;
      float hs(vec2 p){uvec3 q=uvec3(ivec3(ivec2(p),int(seed)))*uvec3(1597334673u,3812015801u,2798796415u);uint n=(q.x^q.y^q.z)*1597334673u;n^=n>>15;return float(n*2246822519u>>8)/16777216.-.5;}
      float gn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hs(i),hs(i+vec2(1,0)),f.x),mix(hs(i+vec2(0,1)),hs(i+1.),f.x),f.y);}
      vec3 cub(vec2 u){vec2 S=vec2(textureSize(t0,0)),p=u*S-.5,f=fract(p),b=floor(p)+.5;
        vec2 a=f*(-.5+f*(1.-.5*f)),e=1.+f*f*(-2.5+1.5*f),g=f*(.5+f*(2.-1.5*f)),d=f*f*(-.5+.5*f),m=e+g;
        vec2 A=(b-1.)/S,M=(b+g/m)/S,D=(b+2.)/S;
        vec3 c=texture(t0,vec2(M.x,A.y)).rgb*m.x*a.y+texture(t0,vec2(A.x,M.y)).rgb*a.x*m.y+texture(t0,M).rgb*m.x*m.y+texture(t0,vec2(D.x,M.y)).rgb*d.x*m.y+texture(t0,vec2(M.x,D.y)).rgb*m.x*d.y;
        return c/(m.x*a.y+a.x*m.y+m.x*m.y+d.x*m.y+m.x*d.y);}
      void main(){vec2 px=vec2(gl_FragCoord.x,cs.y-gl_FragCoord.y),u=(px-r.xy)/r.zw;
        if(any(lessThan(u,vec2(0)))||any(greaterThanEqual(u,vec2(1)))){o=vec4(0,0,0,1);return;}
        vec2 S=vec2(textureSize(t0,0)),st=S/r.zw;vec3 c;
        if(max(st.x,st.y)>1.05){c=vec3(0);for(int y=0;y<4;y++)for(int x=0;x<4;x++)c+=texture(t0,u+(vec2(x,y)-1.5)/4./r.zw).rgb;c/=16.;}
        else c=cub(u);
        vec2 e=max(vec2(1.5)/S,1./r.zw);vec3 a=texture(t0,u-vec2(e.x,0)).rgb,b=texture(t0,u+vec2(e.x,0)).rgb,d=texture(t0,u-vec2(0,e.y)).rgb,f=texture(t0,u+vec2(0,e.y)).rgb;
        vec3 lo=min(min(a,b),min(d,min(f,c))),hi=max(max(a,b),max(d,max(f,c)));
        c=clamp(c+sharp*2.*(c-(a+b+d+f)*.25),lo,hi);
        bool old=px.x<cs.x*split;
        if(old)c=texelFetch(t1,ivec2(u*vec2(textureSize(t1,0))),0).rgb;
        if(grain>0.&&!old){vec2 q=u*S*.85+200.;float l=dot(c,vec3(.33)),g=(gn(q)+.6*gn(q*1.9+77.)+.35*gn(q*.45+31.));   // film grain: strongest in mid-tones, moves every frame
          float w=grain*(.35+1.3*sqrt(clamp(l*(1.-l),0.,1.)))*clamp(l*8.,.15,1.);c=clamp(c+w*(.13*g+.028*vec3(gn(q*.7+500.),gn(q*.7+900.),gn(q*.7+1300.))),0.,1.);}
        if(vint>0.&&!old){vec2 q=u*S;float l=dot(c,vec3(.33)),w=vint*(.4+1.2*sqrt(clamp(l*(1.-l),0.,1.)))*clamp(l*7.,.22,1.);   // vintage: clumpy grain, colour speckle, faint tape lines, rare dust
          float g=gn(q*.36+40.)*.6+gn(q*vec2(.22,.6)+160.)*.6,ln=gn(vec2(q.x*.006+9.,q.y*.5+300.));
          vec3 ch=vec3(gn(q*vec2(.16,.3)+610.),gn(q*vec2(.16,.3)+1210.),gn(q*vec2(.16,.3)+1810.));ch-=dot(ch,vec3(.333));
          float d=hs(floor(q/5.)+2400.)+.5,sp=d>.99993?smoothstep(2.4,1.2,length(mod(q,5.)-2.5)):0.;
          c=clamp(c+w*(.19*g+.055*ln+.12*ch)+sp*vint*.22,0.,1.);}
        if(scan>0.&&!old){float y=fract(u.y*float(textureSize(t1,0).y))-.5,l=dot(c,vec3(.3,.6,.1));c*=mix(1.,mix(exp(-y*y*14.),exp(-y*y*5.),l)*1.25,scan);}
        if(split>0.&&abs(px.x-cs.x*split)<1.)c=vec3(1);
        c+=(fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))-.5)/255.;
        o=vec4(c,1);}`);
    this.frame = this.tex(gl.NEAREST);
    this.fb = gl.createFramebuffer();
    for (const name of models.names) this.models[name] = this.load(models[name], G, models.dil && models.dil[name], ['text', 'motion', 'restore', 'depth', 'glow', 'shade'].includes(name) ? 24 : 48, name === 'motion' ? 8 : name === 'depth' ? 5 : 3);
  }
  tex(f) { const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, f], [gl.TEXTURE_MAG_FILTER, f], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); return t; }
  load(b64, G, dil, out = 48, inp = 3) {
    const gl = this.gl, f = new Float32Array(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer); let at = 0;
    const layer = (cin, cout, parts) => {
      const w = f.subarray(at, at += cin * cout * 9), b = f.subarray(at, at += cout), nin = Math.ceil(cin / 4), out = [];
      for (let part = 0; part < parts; part++) {
        const u = new Float32Array((nin * G * 9 * 4 + G) * 4);
        for (let o = 0; o < G * 4; o++) { const O = part * G * 4 + o; u[nin * G * 9 * 16 + o] = b[O]; for (let i = 0; i < cin; i++) for (let k = 0; k < 9; k++) u[((k * nin + (i >> 2)) * G + (o >> 2)) * 16 + (i & 3) * 4 + (o & 3)] = w[(O * cin + i) * 9 + k]; }
        const B = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, B); gl.bufferData(gl.UNIFORM_BUFFER, u, gl.STATIC_DRAW); out.push(B);
      }
      return out;
    };
    const C = G * 4, D = (f.length - (inp * C * 9 + C) - (C * out * 9 + out)) / (C * C * 9 + C), m = { head: layer(inp, C, 1)[0], mid: [], dil: dil || Array(D).fill(1) };
    for (let i = 0; i < D; i++) m.mid.push(layer(C, C, 1)[0]);
    m.tail = layer(C, out, out / 24); return m;
  }
  net(m, out, k, src = this.lo) {
    const gl = this.gl, w = this.w, h = this.h, go = (p, i, o2, u, dl) => { const f = this.pass(p, i, o2, w, h, u); gl.uniform1i(p.u.dil, dl); f(); };
    go(this.pHead, [src], this.A, m.head, 1);
    let a = this.A, b = this.B; m.mid.forEach((u, i) => { go(this.pMid, a, b, u, m.dil[i]); [a, b] = [b, a]; });
    m.tail.forEach((u, i) => go(this.pTail, a, this.T[i], u, 1));
    if (!out) return;
    const d = this.pass(this.pShuf, [...this.T[0], ...this.T[1], src], [out], w * 4, h * 4); gl.uniform1f(this.pShuf.u.k, k); d();
  }
  mk(W, H, fmt, f) { const gl = this.gl, t = this.tex(f); gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, W, H); this.all.push(t); return t; }
  detail(src, k, split, focus) {
    const gl = this.gl, W = this.w * 4, H = this.h * 4; const r = this.D ??= this.mk(W, H, gl.RGBA8, gl.LINEAR);
    const d = this.pass(this.pDetail, [src, split || src], [r], W, H); gl.uniform1f(this.pDetail.u.k, k); gl.uniform1f(this.pDetail.u.focus, split ? focus : 0); d(); return r;
  }
  // Undo the small palette: give flat patches their missing shades back. 
  restore(k) {
    const gl = this.gl, w = this.w, h = this.h; this.res ??= this.mk(w, h, gl.RGBA8, gl.LINEAR); this.net(this.models.restore, null, 1);
    const d = this.pass(this.pRes, [this.lo, this.T[0][0]], [this.res], w, h); gl.uniform1f(this.pRes.u.k, k); d(); return this.res;
  }
  // Drawn art: even out colour noise more than brightness, and broad dark areas (hair, shadow) most of all
  tidyArt(src, amt) {
    const w = this.w, h = this.h; this.N ??= [0, 1].map(() => this.mk(w, h, this.gl.RGBA8, this.gl.NEAREST)); let from = src;
    for (const t of this.N) { const d = this.pass(this.pTidy, [from], [t], w, h); this.gl.uniform1f(this.pTidy.u.amt, amt); d(); from = t; } return from;
  }
  tidy(src, amt) {
    const w = this.w, h = this.h; this.N ??= [0, 1].map(() => this.mk(w, h, this.gl.RGBA8, this.gl.NEAREST)); let from = src;
    for (const t of this.N) { const d = this.pass(this.pClean, [from], [t], w, h); this.gl.uniform1f(this.pClean.u.amt, amt); d(); from = t; } return from;
  }
  shrink(src) { this.SH ??= this.mk(this.w, this.h, this.gl.RGBA8, this.gl.NEAREST); this.pass(this.pDown, [src], [this.SH], this.w, this.h)(); return this.SH; }
  snap(src, k, slot = 0) { const gl = this.gl, W = this.w * 4, H = this.h * 4; this.X3 ??= [0, 1].map(() => this.mk(W, H, gl.RGBA8, gl.LINEAR)); const d = this.pass(this.pSnap, [src], [this.X3[slot]], W, H); gl.uniform1f(this.pSnap.u.k, k); d(); return this.X3[slot]; }
  form(src, k) {
    const gl = this.gl, w = this.w, h = this.h; this.F ??= [this.mk(w, h, gl.RGBA16F, gl.NEAREST), this.mk(w, h, gl.RGBA16F, gl.NEAREST), this.mk(w, h, gl.RGBA16F, gl.LINEAR), this.mk(w * 4, h * 4, gl.RGBA16F, gl.LINEAR)];
    let [p, q, f, out] = this.F, [e, j] = this.J, d = this.pass(this.pSeed, [this.lo], [e], w, h); gl.uniform1f(this.pSeed.u.thr, .15); d();
    for (const n of [64, 32, 16, 8, 4, 2, 1]) { d = this.pass(this.pJump, [e], [j], w, h); gl.uniform1i(this.pJump.u.dil, n); d(); [e, j] = [j, e]; }
    for (const n of [0, 1, 2, 4, 8, 16, 32, 64, 32, 16, 8, 4, 2, 1, 16, 8, 4, 2, 1, 8, 4, 2, 1, 8, 4, 2, 1, 4, 2, 1, 2, 1, 1, 1]) { d = this.pass(this.pReg, [q, e], [p], w, h); gl.uniform1i(this.pReg.u.dil, n); d(); [p, q] = [q, p]; }
    this.pass(this.pForm, [q, e], [f], w, h)(); d = this.pass(this.pShade, [src, f], [out], w * 4, h * 4); gl.uniform1f(this.pShade.u.k, k); d(); return out;
  }
  ink(src, k, wd) {
    const gl = this.gl, W = this.w * 4, H = this.h * 4; this.I ??= [this.mk(W, H, gl.RGBA8, gl.LINEAR), this.mk(W, H, gl.RGBA16F, gl.LINEAR), this.mk(W, H, gl.RGBA16F, gl.NEAREST), this.mk(W, H, gl.RGBA16F, gl.NEAREST), this.mk(W, H, gl.RGBA8, gl.LINEAR)];
    const [soft, ten, sc, line, out] = this.I; this.pass(this.pInk1, [src], [soft], W, H)(); this.pass(this.pInk2, [soft], [ten], W, H)(); this.pass(this.pInk3, [src, ten, this.lo, soft], [sc], W, H)();
    let d = this.pass(this.pInk4, [sc], [line], W, H); gl.uniform1f(this.pInk4.u.thr, .15); d();
    d = this.pass(this.pInk5, [src, line], [out], W, H); gl.uniform1f(this.pInk5.u.k, k); gl.uniform1f(this.pInk5.u.wd, wd); d(); return out;
  }
  // Who is where, and how light falls on them. Shared by shadows and glow
  bodies() {
    const gl = this.gl, w = this.w, h = this.h, first = !this.U; this.U ??= [0, 1, 2, 3].map(() => this.mk(w, h, gl.RGBA16F, gl.LINEAR)); const U = this.U;
    this.net(this.models.shade, null, 1); [U[0], U[1]] = [U[1], U[0]]; const d = this.pass(this.pSha, [this.T[0][0], U[1], this.lo], [U[0]], w, h); gl.uniform1f(this.pSha.u.keep, first ? 0 : .3); d();
  }
  shadows(src, k) {
    const gl = this.gl, w = this.w, h = this.h, U = this.U, out = this.U9 ??= this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR); let d;
    this.pass(this.pFlo, [this.lo, U[0]], [U[2]], w, h)(); for (const [a, b, x, y, z] of [[U[2], U[3], 1, 0, 14], [U[3], U[2], 0, 1, 3]]) { d = this.pass(this.pWide, [a], [b], w, h); gl.uniform2f(this.pWide.u.dir, x, y); gl.uniform1f(this.pWide.u.sg, z * h / 224); d(); }
    d = this.pass(this.pShd, [src, U[0], this.lo, U[2]], [out], w * 4, h * 4); gl.uniform1f(this.pShd.u.k, k); d(); return out;
  }
  glow(src, k) {
    const gl = this.gl, w = this.w, h = this.h, first = !this.W; this.W ??= [...Array(8)].map(() => this.mk(w, h, gl.RGBA16F, gl.LINEAR)); const W = this.W, out = this.W9 ??= this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR);
    this.net(this.models.glow, null, 1); [W[0], W[1]] = [W[1], W[0]]; this.pass(this.pOwn, [this.lo, this.T[0][0]], [W[7]], w, h)(); let d = this.pass(this.pEmit, [this.lo, this.T[0][0], W[1], this.U[0], W[7]], [W[0]], w, h); gl.uniform1f(this.pEmit.u.keep, first ? 0 : .5); d();   // a short fade stops flicker
    let from = W[0]; [1.6, 5, 15].forEach((s, i) => { const v = W[2 + i * 2], z = s * h / 224;
      for (const [a, b, x, y] of [[from, this.J[0], 1, 0], [this.J[0], v, 0, 1]]) { d = this.pass(this.pBlur, [a], [b], w, h); gl.uniform2f(this.pBlur.u.dir, x, y); gl.uniform1f(this.pBlur.u.sg, z); d(); } from = v; });
    d = this.pass(this.pGlow, [src, W[2], W[4], W[6], W[0]], [out], w * 4, h * 4); gl.uniform1f(this.pGlow.u.k, k); d(); return out;
  }
  edges(src, k) {
    const gl = this.gl, W = this.w * 4, H = this.h * 4; this.Y ??= [this.mk(W, H, gl.RGBA8, gl.LINEAR), this.mk(W, H, gl.RGBA16F, gl.LINEAR), this.mk(W, H, gl.RGBA16F, gl.NEAREST), this.mk(W, H, gl.RGBA8, gl.LINEAR)];
    const [soft, ten, e, out] = this.Y; this.pass(this.pInk1, [src], [soft], W, H)(); this.pass(this.pInk2, [soft], [ten], W, H)(); this.pass(this.pEdge1, [src, ten, this.lo], [e], W, H)();
    const d = this.pass(this.pEdge2, [src, e, soft], [out], W, H); gl.uniform1f(this.pEdge2.u.k, k); d(); return out;
  }
  // Find the text, clean it, put it on top of everything
  letters(src, k) {
    const gl = this.gl, W = this.w * 4, H = this.h * 4; this.X2 ??= [this.mk(W / 2, H / 2, gl.RGBA8, gl.NEAREST), this.mk(W, H, gl.RGBA8, gl.NEAREST), this.mk(W, H, gl.RGBA8, gl.LINEAR)];
    const [two, clean, out] = this.X2; this.pass(this.pEpx, [this.lo], [two], W / 2, H / 2)(); this.pass(this.pEpx, [two], [clean], W, H)(); this.net(this.models.text, null, 1);
    const d = this.pass(this.pText, [src, clean, ...this.T[0].slice(0, 4)], [out], W, H); gl.uniform1f(this.pText.u.k, k); d(); return out;
  }
  loadReal(b64) {
    const gl = this.gl, f = new Float16Array(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer), L = []; let at = 0, slope = null;
    const N = (f.length - (3 * 64 * 9 + 128) - (64 * 48 * 9 + 48)) / (64 * 64 * 9 + 128) + 2;   // layers
    for (let l = 0; l < N; l++) {
      const cin = l ? 64 : 3, cout = l < N - 1 ? 64 : 48, nin = l ? 16 : 1, w = f.subarray(at, at += cin * cout * 9), b = f.subarray(at, at += cout), bufs = [];
      for (let p = 0; p < cout / 16; p++) {
        const u = new Float32Array((nin * 36 * 4 + 4 + nin) * 4), B = nin * 36 * 16;
        for (let o = 0; o < 16; o++) { const O = p * 16 + o; u[B + o] = b[O]; for (let i = 0; i < cin; i++) for (let k = 0; k < 9; k++) u[((k * nin + (i >> 2)) * 4 + (o >> 2)) * 16 + (i & 3) * 4 + (o & 3)] = w[(O * cin + i) * 9 + k]; }
        if (slope) u.set(slope, B + 16);
        const x = gl.createBuffer(); gl.bindBuffer(gl.UNIFORM_BUFFER, x); gl.bufferData(gl.UNIFORM_BUFFER, u, gl.STATIC_DRAW); bufs.push(x);
      }
      if (l < N - 1) slope = f.slice(at, at += 64);
      L.push(bufs);
    }
    this.pD1 ??= this.deep(1); this.pD16 ??= this.deep(16); return L;
  }
  realism(k, layers = this.real, input = null, lock = .6) {
    const gl = this.gl, w = this.w, h = this.h;
    if (!this.X) { const mk = (W, H, fmt, f) => { const t = this.tex(f); gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, W, H); this.all.push(t); return t; }, set = () => Array.from({ length: 16 }, () => mk(w, h, gl.RGBA16F, gl.NEAREST)); this.X = [set(), set()]; this.aa = mk(w, h, gl.RGBA8, gl.NEAREST); this.hi2 = mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR); }
    this.pass(input ? this.pCopy1 : this.pDown, [input || this.hi], [this.aa], w, h)();      // edges already cleaned by the first network
    let [a, b] = this.X, src = [this.aa];
    layers.forEach((bufs, l) => { bufs.forEach((u, p) => this.pass(l ? this.pD16 : this.pD1, src, b.slice(p * 4, p * 4 + 4), w, h, u)()); src = b;[a, b] = [b, a]; if ((l & 7) === 7) gl.flush(); });
    const d = this.pass(this.pReal, [...src.slice(0, 12), this.aa, this.hi], [this.hi2], w * 4, h * 4); gl.uniform1f(this.pReal.u.k, k); d();
    this.K ??= [this.mk(w, h, gl.RGBA16F, gl.NEAREST), this.mk(w, h, gl.RGBA16F, gl.LINEAR), this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR)];
    const [q, z, out] = this.K; this.pass(this.pDiff, [this.hi2, this.aa], [q], w, h)(); { const y = this.pass(this.pMixD, [q], [z], w, h); gl.uniform1f(this.pMixD.u.fine, lock); y(); }
    const e = this.pass(this.pLock, [this.hi2, z], [out], w * 4, h * 4); gl.uniform1f(this.pLock.u.k, 1); e(); return out;
  }
  size(w, h) {
    if (w === this.w && h === this.h) return; const gl = this.gl; this.w = w; this.h = h;
    for (const t of this.all || []) gl.deleteTexture(t); this.all = []; if (this.M) this.M.tex = null; this.U = this.U9 = this.W = this.W9 = this.V = this.Q = this.Y = this.SH = this.N = this.Z = this.res = this.F = this.I = this.K = this.X = this.D = this.X2 = this.X3 = null;
    const mk = (W, H, fmt, f) => { const t = this.tex(f); gl.texStorage2D(gl.TEXTURE_2D, 1, fmt, W, H); this.all.push(t); return t; };
    const set = () => Array.from({ length: this.G }, () => mk(w, h, gl.RGBA16F, gl.NEAREST));
    this.lo = mk(w, h, gl.RGBA8, gl.NEAREST); this.A = set(); this.B = set(); this.J = [0, 1].map(() => mk(w, h, gl.RGBA16F, gl.NEAREST)); this.T = [set(), set()]; this.hi = mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR); this.g = [0, 1].map(() => mk(w * 4, h * 4, gl.RGBA16F, gl.LINEAR));
  }
  pass(pr, inp, out, w, h, ubo) {
    const gl = this.gl; gl.useProgram(pr.p);
    inp.forEach((t, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); });
    if (out) { gl.bindFramebuffer(gl.FRAMEBUFFER, this.fb); for (let i = 0; i < 8; i++) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, out[i] || null, 0); gl.drawBuffers(out.map((_, i) => gl.COLOR_ATTACHMENT0 + i)); }
    else gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    if (ubo) gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, ubo);
    gl.viewport(0, 0, w, h); return () => gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  upload(src) { const gl = this.gl; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.frame); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, src); }
  // pic: game picture in frame pixels {x,y,w,h,nw,nh}; dst: where to draw it on the canvas
  run(pic, dst, o, now = performance.now()) {
    const gl = this.gl, art = o.model === 'art', m = this.models[art ? 'photo' : o.model], w = pic.nw, h = pic.nh; this.size(w, h);
    let d = this.pass(this.pPick, [this.frame], [this.lo], w, h); gl.uniform4f(this.pPick.u.r, pic.x, pic.y, pic.w, pic.h); gl.uniform2f(this.pPick.u.n, w, h); d();
    const split = o.model === 'photo' && this.models.restore && o.restore > 0 ? this.restore(o.restore) : null;   // first of all: colours back
    const base = o.model !== 'pixel' && o.clean > 0 ? (art ? this.tidyArt(this.lo, o.clean * 1.45) : this.tidy(split || this.lo, o.clean * .45)) : split || this.lo;
    let hi = null;
    if (art && globalThis.MODELS?.art && !this.noReal) {   // drawn artwork: a network that has only ever seen illustration
      try { this.artNet ??= this.loadReal(MODELS.art); hi = this.realism(1, this.artNet, base, 0); if (o.refine > 0) hi = this.realism(1, this.artNet, this.shrink(hi), 0); } catch (e) { console.error(e); this.noReal = true; }
    }
    if (!hi) { this.net(m, this.hi, o.strength, base); hi = this.hi; }
    if (o.model === 'pixel' && o.lines > 0) hi = this.snap(hi, o.lines);
    if (o.model === 'photo' && o.real > 0 && globalThis.MODELS?.real && !this.noReal) {
      try { if (!this.real) this.real = this.loadReal(MODELS.real); hi = this.realism(o.real); } catch (e) { console.error(e); this.noReal = true; hi = this.hi; }   // carry on without it rather than fail
    }
    const thr = .17 * (o.grad || 0) * (o.model === 'pixel' ? 1 : 0);
    if (thr > .005) {
      let [p, q] = this.g; d = this.pass(this.pFlat, [hi, this.lo], [p], w * 4, h * 4); gl.uniform1f(this.pFlat.u.thr, thr); d();
      let [e, f] = this.J; d = this.pass(this.pSeed, [this.lo], [e], w, h); gl.uniform1f(this.pSeed.u.thr, thr); d();
      for (const k of [64, 32, 16, 8, 4, 2, 1]) { d = this.pass(this.pJump, [e], [f], w, h); gl.uniform1i(this.pJump.u.dil, k); d(); [e, f] = [f, e]; }
      for (const k of [1, 2, 4, 8, 16, 32, 64, 128, 64, 32, 16, 8, 4, 2, 1]) { d = this.pass(this.pSmooth, [p, e], [q], w * 4, h * 4); gl.uniform1f(this.pSmooth.u.thr, thr); gl.uniform1i(this.pSmooth.u.dil, k); d(); [p, q] = [q, p]; }
      hi = p;
    }
    const photo = o.model !== 'pixel', near = this.models.depth && (o.light > 0 || (photo && o.focus > 0 && o.sharp > 0)) ? this.depthMap(now) : null;
    if (photo && o.sharp > 0) hi = this.detail(hi, o.sharp * (art ? .7 : 2), art ? null : near, o.focus || 0);
    const flat = hi; if (!photo && o.form > 0) hi = this.form(hi, o.form);
    if (!photo && o.ink > 0) hi = this.ink(hi, o.ink,  .8 + 1.8 * (o.weight ?? .5));
    if ((o.shade > 0 || o.glow > 0) && this.models.shade) this.bodies();
    if (o.shade > 0 && this.models.shade) hi = this.shadows(hi, o.shade);
    if (o.edge > 0) hi = this.edges(hi, o.edge);
    if (near && o.light > 0) hi = this.relight(hi, o.light, o.lightStyle, photo && !art ? 1 : .12);
    if (o.text > 0 && this.models.text) hi = this.letters(hi, o.text);
    if (o.tone > 0) { const t = this.Q ??= this.mk(w * 4, h * 4, gl.RGBA8, gl.LINEAR); const v = this.V ??= this.mk(w, h, gl.RGBA16F, gl.LINEAR); this.pass(this.pNear, [this.lo], [v], w, h)(); d = this.pass(this.pReal2, [hi, v], [t], w * 4, h * 4); gl.uniform1f(this.pReal2.u.k, o.tone); d(); hi = t; }
    if (o.glow > 0 && this.models.glow && this.U) hi = this.glow(hi, o.glow);
    if (o.motion > 0 && this.models.motion) hi = this.motionFrame(hi, o.motion, now); else if (this.M) this.M.live = false;
    this.show(hi, dst, o);
  }
  // Between game frames: move any morph along and redraw
  tick(dst, o, now = performance.now()) { const m = this.M; if (!m?.live || !m.tex || now - m.t > m.T + 25) return false; this.show(this.motionShow(now), dst, o); return true; }
  show(hi, dst, o) {
    const gl = this.gl, photo = o.model !== 'pixel'; let d;
    d = this.pass(this.pShow, [hi, this.lo], null, this.cv.width, this.cv.height); const u = this.pShow.u;
    gl.uniform4f(u.r, dst.x, dst.y, dst.w, dst.h); gl.uniform2f(u.cs, this.cv.width, this.cv.height); gl.uniform1f(u.sharp, o.sharp * (photo ? 0 : .4)); gl.uniform1f(u.scan, o.scan); gl.uniform1f(u.grain, o.model === 'photo' ? o.grain || 0 : 0); gl.uniform1f(u.vint, o.model === 'photo' ? o.vintage || 0 : 0); gl.uniform1f(u.seed, Math.floor(performance.now() * .03) % 4096); gl.uniform1f(u.split, o.split ? .5 : 0); d();
  }
}
