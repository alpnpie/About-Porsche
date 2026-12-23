// Asap yang mengembang ke arah penonton, digambar di dua lapis: di belakang dan di depan mobil.
(() => {
  const stage = document.querySelector('.beast-stage');
  if (!stage) return;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  // Di HP asap lebih tipis dan jauh lebih ringan: resolusi kecil, 20 gambar per detik, tanpa semburan roda
  const lite = matchMedia('(max-width: 799px), (pointer: coarse)').matches;
  const VERT = 'attribute vec2 p;void main(){gl_Position=vec4(p,0.,1.);}';
  const FRAG = `${lite ? '#define LITE\n' : ''}precision highp float;
    #ifdef LITE
    #define OCT 3
    #else
    #define OCT 5
    #endif
    uniform vec2 r; uniform float t; uniform float front;
    float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
    float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
      return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<OCT;i++){s+=a*n(p);p=mat2(1.6,1.2,-1.2,1.6)*p+3.1;a*=.5;}return s;}
    float puff(vec2 q,float k){ // satu gelombang: makin besar seiring waktu, seolah menerjang ke depan
      float ph=fract(t*.10+k); vec2 s=q*mix(5.2,1.2,ph*ph*.5+ph*.5)+vec2(k*17.+floor(t*.10+k)*7.3,k*5.-t*.10);
      float w=fbm(s*.9+t*.07); return fbm(s+vec2(w,-w)*2.6)*(1.-abs(2.*ph-1.));}
    float jet(vec2 q){ // semburan dari roda kiri dan kanan, keluar lalu naik
      float x=abs(q.x)-.20; if(x<0.)return 0.;
      float mid=-.20+x*.30+x*x*.35, wide=.05+x*.42;
      float m=smoothstep(wide,0.,abs(q.y-mid))*smoothstep(0.,.10,x);
      float f=fbm(vec2(x*4.5-t*1.15,(q.y-mid)*6./(1.+x*2.)+sign(q.x)*4.));
      return m*smoothstep(.22,.62,f+.10*sin(t*.9+sign(q.x)));}
    void main(){
      vec2 uv=gl_FragCoord.xy/r; float asp=r.x/r.y;
      vec2 q=(uv-vec2(.47,.34))*vec2(asp,1.);
      float surge=.5+.5*sin(t*.75); surge*=surge; // tarikan napas: menebal lalu menipis
      float d=(puff(q,0.)+puff(q,.5))*(1.+.22*surge);
      float c=length(q*vec2(.75,1.));
      float a; vec3 col;
      if(front>.5){
        float body=smoothstep(.33,.60,d);
        float low=smoothstep(.56,.06,uv.y), side=smoothstep(.40,.95,abs(uv.x-.47)*2.1)*smoothstep(1.,.30,uv.y);
        #ifdef LITE
        float j=0.;
        #else
        float j=jet(q);
        #endif
        a=clamp(body*clamp(low*1.35+side*1.15,0.,1.)+j*.85,0.,1.);
        float curl=smoothstep(.34,.85,d); // tepi gelap, inti terang: gumpalan terlihat bervolume
        col=mix(vec3(.13,.12,.14),vec3(.62,.61,.64),curl);
        col=mix(col,vec3(1.,.90,.80),smoothstep(.50,.04,c)*.70);
        col=mix(col,vec3(.80,.05,.03),smoothstep(.20,.90,abs(uv.x-.5)*2.)*(.62+.25*surge));
        col+=vec3(.30,.05,.02)*j*(.5+.5*surge);
      }else{
        a=smoothstep(.32,.68,d)*smoothstep(1.35,.25,c);
        col=mix(vec3(.98,.10,.05),vec3(.24,.05,.06),smoothstep(.10,.80,c))*(.80+.45*surge);
      }
      #ifdef LITE
      a*=.55;
      #endif
      a*=smoothstep(0.,.10,uv.y+front)*smoothstep(1.,.86,uv.y);
      gl_FragColor=vec4(col*a,a);
    }`;
  const layers = [];
  for (const cv of stage.querySelectorAll('.smoke')) {
    const gl = cv.getContext('webgl', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'low-power' });
    if (!gl) continue;
    const prog = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT], [gl.FRAGMENT_SHADER, FRAG]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(prog, s);
    }
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { console.warn('Asap tidak bisa digambar', gl.getProgramInfoLog(prog)); continue; }
    gl.useProgram(prog);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, 'p'); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.uniform1f(gl.getUniformLocation(prog, 'front'), cv.dataset.layer === 'front' ? 1 : 0);
    layers.push({ cv, gl, r: gl.getUniformLocation(prog, 'r'), t: gl.getUniformLocation(prog, 't') });
  }
  // Asap lembut, jadi cukup digambar kecil lalu dibesarkan
  function size() {
    const k = lite ? Math.min(.5, 200 / stage.clientWidth) : Math.min(.5, 620 / stage.clientWidth);
    for (const l of layers) {
      l.cv.width = Math.max(1, Math.round(stage.clientWidth * k)); l.cv.height = Math.max(1, Math.round(stage.clientHeight * k));
      l.gl.viewport(0, 0, l.cv.width, l.cv.height); l.gl.uniform2f(l.r, l.cv.width, l.cv.height);
    }
  }
  const draw = s => { for (const l of layers) { l.gl.uniform1f(l.t, s); l.gl.drawArrays(l.gl.TRIANGLES, 0, 3); } };
  let frame = 0, last = 0, clock = 12, visible = false;
  function tick(now) {
    frame = requestAnimationFrame(tick);
    if (now - last < (lite ? 48 : 32)) return;
    clock += Math.min(.1, (now - last) / 1000); last = now; draw(clock);
  }
  function update() {
    const run = visible && !reduce.matches && !document.hidden;
    if (run && !frame) { last = performance.now(); frame = requestAnimationFrame(tick); }
    if (!run) { cancelAnimationFrame(frame); frame = 0; draw(clock); }
  }
  new ResizeObserver(() => { size(); draw(clock); }).observe(stage);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; update(); }).observe(stage);
  new IntersectionObserver(([e], o) => { if (e.isIntersecting) { stage.classList.add('is-lit'); o.disconnect(); } }, { threshold: .45 }).observe(stage);
  reduce.addEventListener('change', update);
  document.addEventListener('visibilitychange', update);
})();
