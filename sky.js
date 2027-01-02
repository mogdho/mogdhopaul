/* Live sky in the blue cover: ray-marched clouds, lit by the sun or the moon.
   This file runs twice: in the head of the page, and as a worker that does all the drawing, so the page
   never waits for the graphics chip. It loads with defer, so the cover is there when it runs. Without WebGL the plain blue stays. */
(function () {
  var FRAG = `precision highp float;
uniform vec2 R; uniform float T, D, S; uniform vec4 M, B; uniform sampler2D N; // M: sun or moon x, y, size; B: the text block, left, right, bottom, and the bottom of the menu; S: canvas px per css px
float h(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float n(vec3 x){ vec3 i=floor(x),f=fract(x); f=f*f*(3.-2.*f);
  vec2 g=texture2D(N,(i.xy+vec2(37.,239.)*mod(i.z,256.)+f.xy+.5)/256.).yx; return mix(g.x,g.y,f.z); }
float lum(vec3 c){ return dot(pow(c,vec3(2.2)),vec3(.2126,.7152,.0722)); }
// height of the cloud over p: broad hills first, then round puffs on them, like a cauliflower
float hill(vec3 p,float b){ return b-p.y+3.5*(n(p*.7+4.)-.5)+1.5*(n(p*1.5)-.5); }
float puff(vec3 p){ return abs(n(p)*2.-1.)-.27; }
void main(){
  vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/S, W=R/S;      // css px from the top left
  float wide=clamp(W.x/1100.,.4,1.), y=1.-px.y/W.y;
  // line: where the heavy clouds begin. One wide, soft curve over the whole sky: under the text block, higher beside it
  float low=B.z+mix(34.,26.,smoothstep(.4,1.,wide));
  float beside=max(1.-smoothstep(B.x-300.,B.x-10.,px.x),smoothstep(B.y+10.,B.y+480.,px.x));
  float line=mix(low,min(low,max(B.w+50.,W.y*.2)),beside);
  float dx=(px.x-M.x)/(190.*M.z); line=mix(line,max(line,M.y+12.*M.z),exp(-dx*dx));
  vec3 q=mix(mix(vec3(0.,.375,.70),vec3(0.,.345,.66),smoothstep(0.,.9,y)),mix(vec3(.07,.25,.43),vec3(.025,.115,.225),smoothstep(0.,.95,y)),D);
  vec3 c=mix(mix(vec3(.42,.70,.93),q,smoothstep(150.,-20.,px.y-line)),q,D);
  vec2 m=M.xy; float g=length(px-m)/500./M.z;
  float big0=smoothstep(.62,1.,M.z), halo=(1.-D)*.55*exp(-g*g*mix(320.,22.,big0)); // a small round glow on phones, where the text is close
  float sun0=(1.-D)*clamp(1.7*exp(-g*g*420.)+.5*exp(-g*g*mix(320.,90.,big0)),0.,1.);
  c+=D*vec3(.13,.18,.25)*M.z*M.z*exp(-g*g*6.);
  // the moon, where the sun is by day: a pale disc with the real moon's dark plains, kept faint
  vec2 mp=(px-m)/(26.*M.z); float mr=length(mp), me=1.5/(26.*M.z);
  float moon=D*smoothstep(1.+me,1.-me,mr)*.95, glow=D*(.17*exp(-max(mr-1.,0.)*1.7)+.08*exp(-max(mr-1.,0.)*.45));
  vec2 mq=mp+.22*(vec2(n(vec3(mp*3.+5.,1.)),n(vec3(mp*3.+15.,4.)))-.5); float sea=0.;
  sea+=exp(-dot(mq-vec2(-.30,-.42),mq-vec2(-.30,-.42))*13.)+exp(-dot(mq-vec2(.20,-.38),mq-vec2(.20,-.38))*24.);
  sea+=exp(-dot(mq-vec2(.38,-.08),mq-vec2(.38,-.08))*17.)+exp(-dot(mq-vec2(-.58,-.02),mq-vec2(-.58,-.02))*10.);
  sea+=.8*exp(-dot(mq-vec2(-.24,.34),mq-vec2(-.24,.34))*18.)+.8*exp(-dot(mq-vec2(.70,-.32),mq-vec2(.70,-.32))*70.);
  vec3 face=mix(vec3(.83,.825,.785),vec3(.66,.69,.72),.6*min(sea,1.))*(1.-.10*mr*mr*mr*mr);

  // the clouds: a deck seen from just above it, with taller banks to the right
  vec2 uv=(px-W*.5)/mix(165.,270.,smoothstep(.4,1.,wide)); uv.y=(low-px.y)/mix(165.,270.,smoothstep(.4,1.,wide))+.12;
  vec3 ro=vec3(T*.06,1.5,T*.045), rd=normalize(vec3(uv.x*.5,uv.y*.5-.06,1.5));
  vec3 sun=normalize(vec3(.75,.62,-.12));
  float b=-.45+1.25*(low-line)/mix(165.,270.,smoothstep(.4,1.,wide));
  float t=1.7, a=0., j=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584)))); vec3 s=vec3(0.);
  for(int i=0;i<72;i++){
    float dt=max(.045,.03*t);
    if(i==0) t+=dt*j;
    vec3 p=ro+rd*t;
    if(a>.98||t>15.||(rd.y>0.&&p.y>b+2.6)) break;
    float d=hill(p,b);
    if(d>-1.9){ vec3 w=p*2.7+7.; d+=1.15*puff(w)+.55*puff(w*2.13+1.7)+.26*puff(w*4.5+9.2)+.13*puff(w*9.7+3.1); }
    if(d>0.){
      vec3 e=p+sun*.12, f=p+sun*.34;
      float od=max(hill(e,b)+1.15*puff(e*2.7+7.)+.55*puff((e*2.7+7.)*2.13+1.7),0.)*.7+max(hill(f,b)+1.15*puff(f*2.7+7.),0.)*.7;
      od+=max(hill(p+sun*.9,b),0.)*.35;
      float lit=exp(-od*1.6), up=clamp((p.y-b+1.3)*.42,0.,1.);
      vec3 k=mix(mix(vec3(.40,.53,.72),vec3(.60,.73,.88),up)+vec3(.46,.34,.18)*lit,
                 mix(vec3(.03,.07,.14),vec3(.065,.125,.22),up)+vec3(.33,.38,.45)*lit*lit,D);
      k=mix(k,mix(vec3(.60,.79,.95),vec3(.10,.23,.38),D),1.-exp(-.006*t*t));  // haze far away
      float al=(1.-exp(-d*dt*11.))*(1.-a); s+=k*al; a+=al;
    } else dt=max(dt,-d*.3);
    t+=dt;
  }
  // high, thin clouds that drift across the whole sky, also over the text
  vec2 hi=px/vec2(210.,85.)/mix(.7,1.,wide)+vec2(-T*.03,px.x/900.);
  float thin=.55*n(vec3(hi,T*.02))+.28*n(vec3(hi*vec2(2.1,2.6)+5.,T*.03))+.17*n(vec3(hi*vec2(4.6,6.)+9.,T*.05));
  thin=smoothstep(.47,.78,thin);
  vec3 c0=mix(c,mix(vec3(.9,.96,1.),vec3(.42,.55,.72),D),thin*mix(.17,.3,D)); c=c0*(1.-a)+s;
  // above the line only thin, light clouds drift by; the text is there
  float deep=smoothstep(-22.,60.,px.y-line);
  float k=mix(mix(.15,.5,D),1.,deep), cap=mix(mix(.153,.083,D),1.,deep);
  c=mix(c0,c,k); float L=lum(clamp(c,0.,1.)); float Lq=lum(q); if(L>cap) c=mix(c,q,clamp((L-cap)/max(L-Lq,.001),0.,1.)); // back to the blue of the sky, never to grey
  c=mix(c,vec3(.9,.96,1.),halo*(1.-.8*a*deep));
  c=mix(c,vec3(1.,.975,.88),sun0*(1.-.45*a*deep));
  c=mix(c,vec3(.72,.82,.95),glow*(1.-.7*a*deep));
  c=mix(c,face,moon*(1.-.45*a*deep)*(1.-.22*thin));
  gl_FragColor=vec4(c+(h(gl_FragCoord.xy+3.)-.5)/200.,1.);
}`;

  // ---------- the drawing (in the worker, or in the page where workers can't draw) ----------
  function engine(cv, ready) {
    var gl = cv.getContext('webgl', { alpha: false, antialias: false, depth: false, powerPreference: 'low-power', failIfMajorPerformanceCaveat: true });
    if (!gl) return null;
    var raf = self.requestAnimationFrame ? self.requestAnimationFrame.bind(self) : function (f) { return setTimeout(function () { f(performance.now()); }, 16); };
    var v = null, at = null, on = false, u = {}, t = 40, last = 0, due = 0, q = 1, slow = 0, count = 0, pr = gl.createProgram();
    [[gl.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0,1);}'], [gl.FRAGMENT_SHADER, FRAG]].forEach(function (s) {
      var o = gl.createShader(s[0]); gl.shaderSource(o, s[1]); gl.compileShader(o); gl.attachShader(pr, o);
    });
    gl.bindAttribLocation(pr, 0, 'p'); gl.linkProgram(pr); gl.flush();
    var ext = gl.getExtension('KHR_parallel_shader_compile');
    (function wait() {
      if (ext && !gl.getProgramParameter(pr, ext.COMPLETION_STATUS_KHR)) return setTimeout(wait, 4);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return;
      gl.useProgram(pr);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      noise(gl);
      ['R', 'T', 'D', 'S', 'M', 'B'].forEach(function (k) { u[k] = gl.getUniformLocation(pr, k); });
      on = true; if (v) first();
    })();
    function first() { draw(); ready(); go(); }
    function draw(gone) {
      // the sun glides to a new place instead of jumping there
      var f = at && v.run ? 1 - Math.exp(-(gone || 0) / 140) : 1;
      at = v.sun.map(function (x, i) { return at ? at[i] + (x - at[i]) * f : x; });
      var s = Math.min(.6, 900 / v.w) * q, w = Math.round(v.w * s), h = Math.round(v.h * s);
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
      gl.viewport(0, 0, w, h); gl.uniform2f(u.R, w, h); gl.uniform1f(u.S, s); gl.uniform4fv(u.M, at); gl.uniform4fv(u.B, v.block);
      gl.uniform1f(u.T, t); gl.uniform1f(u.D, v.dark); gl.drawArrays(gl.TRIANGLES, 0, 3);
    }
    function tick(now) {
      due = 0; if (!v.run) return;
      var gone = now - last;
      if (gone > 40) {
        t += Math.min(.1, gone / 1000); last = now; draw(Math.min(gone, 100));
        // a slow graphics chip gets a smaller picture
        if (gone < 500 && ++count > 20) { slow = slow * .9 + gone * .1; if (slow > 75 && q > .4) { q *= .75; slow = count = 0; } }
      }
      go();
    }
    function go() { if (!due && v.run) due = raf(tick); }
    return function (next) {
      var early = !v; v = next;
      if (on) { if (early) first(); else { draw(); go(); } }
    };
  }

  // random values for the clouds; red is green moved by (37, 239), so one lookup gives two layers
  function noise(gl) {
    var d = new Uint8Array(262144), x = 7, i, j;
    for (i = 0; i < 65536; i++) { x = (x * 1103515245 + 12345) % 2147483648; d[i * 4 + 1] = x >> 16; }
    for (i = 0; i < 65536; i++) { j = (((i >> 8) + 239) & 255) << 8 | ((i & 255) + 37) & 255; d[i * 4] = d[j * 4 + 1]; }
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, d);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  }

  if (typeof document === 'undefined') { // the worker
    var set;
    self.onmessage = function (e) {
      if (e.data.canvas) {
        set = engine(e.data.canvas, function () { postMessage('on'); });
        if (!set) postMessage('no');
      } else if (set) set(e.data);
    };
    return;
  }

  // ---------- the page ----------
  var cv, send, state, cover, root = document.documentElement;
  function canvas() {
    cv = document.createElement('canvas');
    cv.className = 'cover__sky'; cv.setAttribute('aria-hidden', 'true');
    return cv;
  }
  function shown() { cv.classList.add('is-on'); performance.mark('sky'); }
  function here() { // draw in the page itself
    send = engine(canvas(), shown) || function () {};
    if (cover) { cover.prepend(cv); send(state); }
  }
  if (window.Worker && canvas().transferControlToOffscreen) {
    try {
      var w = new Worker(document.currentScript.src), off = cv.transferControlToOffscreen();
      w.onmessage = function (e) { if (e.data === 'on') shown(); else { cv.remove(); here(); } };
      w.postMessage({ canvas: off }, [off]);
      send = function (s) { w.postMessage(s); };
    } catch (e) { here(); }
  } else here();

  function start() {
    cover = document.querySelector('.cover');
    if (!cover) return;
    cover.prepend(cv);
    var still = matchMedia('(prefers-reduced-motion: reduce)'), seen = true;
    function update() {
      var r = cover.getBoundingClientRect();
      state = { w: r.width, h: r.height, block: block(cover, r), sun: sun(cover, r), dark: root.dataset.theme === 'dark' ? 1 : 0, run: seen && !document.hidden && !still.matches };
      send(state);
    }
    update();
    var first = true;
    new ResizeObserver(function () { if (first) first = false; else update(); }).observe(cover);
    if (document.fonts && document.fonts.status !== 'loaded') document.fonts.ready.then(update);
    new IntersectionObserver(function (e) { if (e[0].isIntersecting !== seen) { seen = !seen; update(); } }).observe(cover);
    document.addEventListener('visibilitychange', update); still.addEventListener('change', update);
    new MutationObserver(update).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  }

  // on phones the menu is fixed to the top of the screen; its place in the sky is the one before any scrolling
  function top(cover, r) { return getComputedStyle(cover.querySelector('.site-header')).position === 'fixed' ? 0 : r.top; }

  // the text under the menu as one block: left, right, bottom, and the bottom of the menu
  function block(cover, r) {
    var b = [r.width, 0, 0, 0];
    cover.querySelectorAll('.cover__body h1, .cover__body p, .cover__body li').forEach(function (e) {
      var g = document.createRange(); g.selectNodeContents(e); g = g.getBoundingClientRect();
      if (g.width) { b[0] = Math.min(b[0], g.left - r.left); b[1] = Math.max(b[1], g.right - r.left); b[2] = Math.max(b[2], g.bottom - r.top); }
    });
    var h = cover.querySelector('.site-header'); b[3] = h ? h.getBoundingClientRect().bottom - top(cover, r) : 80;
    return b;
  }

  // the sun keeps its place as the screen grows: just under the menu on the right, then out beside the
  // content as soon as there is room there, and down to its low spot. No jumps, every step follows the width
  function sun(cover, r) {
    var menu = 0, edge = cover.querySelector('.theme-toggle').getBoundingClientRect().right - r.left, room = r.width - edge;
    cover.querySelectorAll('.site-nav>ul>li>a,.site-nav summary').forEach(function (e) {
      var g = document.createRange(); g.selectNodeContents(e); menu = Math.max(menu, g.getBoundingClientRect().bottom - top(cover, r));
    });
    function step(a, b, v) { var t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); }
    function mix(a, b, t) { return a + (b - a) * t; }
    var out = step(50, 85, room), down = step(85, 125, room), side = mix(.81, .905, step(430, 620, r.width));
    var x = mix(r.width * side, Math.max(r.width * .88, edge + Math.min(67, room / 2)), out), y = menu + 33;
    return [x, mix(y, r.height * .46, down), mix(.62, 1, down), 0];
  }

  // after the first paint, so measuring the page never holds it back
  requestAnimationFrame(function () { setTimeout(start, 0); });
})();
