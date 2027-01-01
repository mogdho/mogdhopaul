/* Living cells behind the footer: soft round cells pressed together, with light and shade drifting over them.
   script.js loads this file only when a reader comes near the footer. It runs twice, like sky.js: in the page,
   and as a worker that does all the drawing. Without WebGL the plain blue stays. */
(function () {
  var FRAG = `precision highp float;
uniform vec2 R; uniform float T, D, S; // S: canvas px per css px
vec2 h(vec2 p){ vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973)); q+=dot(q,q.yzx+33.33); return fract((q.xx+q.yz)*q.zy); }
// squared distance to the nearest cell centre; every centre wanders a little
float cell(vec2 p,float speed){
  vec2 i=floor(p), f=p-i; float d=9.;
  for(int y=-1;y<=1;y++) for(int x=-1;x<=1;x++){
    vec2 g=vec2(x,y), o=h(i+g); o=.5+.38*sin(T*speed*(.6+.8*o.yx)+6.283*o); g+=o-f; d=min(d,dot(g,g));
  }
  return d;
}
float rim(float d,float breath){ return exp(-4.*abs(2.*d-1.+breath)); }
float lum(vec3 c){ return dot(pow(c,vec3(2.2)),vec3(.2126,.7152,.0722)); }
void main(){
  vec2 px=vec2(gl_FragCoord.x,R.y-gl_FragCoord.y)/S, W=R/S;
  float wave=.16*sin(T*1.1+px.x*.006-px.y*.008);
  float small=rim(cell(px/50.+vec2(-.10,.07)*T,.55),wave);            // the cells
  float wide=rim(cell(px/330.+vec2(.030,.018)*T+3.7,.22),wave);       // slow patches of light and shade
  float mid=rim(cell(px/155.+vec2(-.02,.03)*T+9.1,.3),0.);
  float v=pow(small,.26)*pow(wide,.17)*pow(mid,.10);
  vec3 deep=mix(vec3(0.,.25,.51),vec3(.016,.09,.185),D), body=mix(vec3(0.,.40,.75),vec3(.03,.20,.37),D), light=mix(vec3(.08,.55,.93),vec3(.10,.37,.60),D);
  vec3 c=mix(deep,body,smoothstep(.12,.55,v)); c=mix(c,light,smoothstep(.50,.95,v));
  // never so light that the text on it gets hard to read
  float cap=mix(.160,.078,D), L=lum(c); c*=pow(min(1.,cap/max(L,.001)),1./2.2);
  gl_FragColor=vec4(c+(h(gl_FragCoord.xy).x-.5)/200.,1.);
}`;

  // ---------- the drawing (in the worker, or in the page where workers can't draw) ----------
  function engine(cv, ready) {
    var gl = cv.getContext('webgl', { alpha: false, antialias: false, depth: false, powerPreference: 'low-power', failIfMajorPerformanceCaveat: true });
    if (!gl) return null;
    var raf = self.requestAnimationFrame ? self.requestAnimationFrame.bind(self) : function (f) { return setTimeout(function () { f(performance.now()); }, 16); };
    var v = null, on = false, shown = false, u = {}, t = 20, last = 0, due = 0, q = 1, slow = 0, count = 0, pr = gl.createProgram();
    [[gl.VERTEX_SHADER, 'attribute vec2 p;void main(){gl_Position=vec4(p,0,1);}'], [gl.FRAGMENT_SHADER, FRAG]].forEach(function (s) {
      var o = gl.createShader(s[0]); gl.shaderSource(o, s[1]); gl.compileShader(o); gl.attachShader(pr, o);
    });
    gl.linkProgram(pr); gl.flush();
    var ext = gl.getExtension('KHR_parallel_shader_compile');
    (function wait() {
      if (ext && !gl.getProgramParameter(pr, ext.COMPLETION_STATUS_KHR)) return setTimeout(wait, 8);
      if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) return;
      gl.useProgram(pr);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
      var p = gl.getAttribLocation(pr, 'p'); gl.enableVertexAttribArray(p); gl.vertexAttribPointer(p, 2, gl.FLOAT, false, 0, 0);
      ['R', 'T', 'D', 'S'].forEach(function (k) { u[k] = gl.getUniformLocation(pr, k); });
      on = true; draw(); go();
    })();
    function draw() {
      if (!on || !v) return;
      var s = Math.min(1, 1300 / v.w) * q, x = Math.round(v.w * s), y = Math.round(v.h * s);
      if (!x || !y) return;
      if (cv.width !== x || cv.height !== y) { cv.width = x; cv.height = y; }
      gl.viewport(0, 0, x, y); gl.uniform2f(u.R, x, y); gl.uniform1f(u.S, s); gl.uniform1f(u.T, t);
      gl.uniform1f(u.D, v.dark); gl.drawArrays(gl.TRIANGLES, 0, 3);
      if (!shown) { shown = true; ready(); }
    }
    function go() { if (!due && on && v && v.run) due = raf(tick); }
    function tick(now) {
      due = 0; if (!v.run) return;
      var gone = now - last;
      if (gone > 30) {
        t += Math.min(.1, gone / 1000); last = now; draw();
        // a slow graphics chip gets a smaller picture
        if (gone < 500 && ++count > 20) { slow = slow * .9 + gone * .1; if (slow > 60 && q > .4) { q *= .75; slow = count = 0; } }
      }
      go();
    }
    return function (next) { v = next; draw(); go(); };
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
  var cv = document.querySelector('.site-footer__cells'), root = document.documentElement, send, seen = false;
  if (!cv) return;
  function shown() { cv.classList.add('is-on'); }
  function here() { send = engine(cv, shown) || function () {}; }  // draw in the page itself
  if (window.Worker && cv.transferControlToOffscreen) {
    try {
      var w = new Worker(document.currentScript.src), off = cv.transferControlToOffscreen();
      w.onmessage = function (e) {
        if (e.data === 'on') return shown();
        var fresh = cv.cloneNode(); cv.replaceWith(fresh); cv = fresh; here(); watch();  // a canvas given away can't come back
      };
      w.postMessage({ canvas: off }, [off]);
      send = function (s) { w.postMessage(s); };
    } catch (e) { here(); }
  } else here();

  var still = matchMedia('(prefers-reduced-motion: reduce)');
  function update() {
    send({ w: cv.clientWidth, h: cv.clientHeight, dark: root.dataset.theme === 'dark' ? 1 : 0, run: seen && !document.hidden && !still.matches });
  }
  function watch() {
    new ResizeObserver(update).observe(cv);
    new IntersectionObserver(function (e) { seen = e[e.length - 1].isIntersecting; update(); }).observe(cv);
  }
  watch();
  document.addEventListener('visibilitychange', update); still.addEventListener('change', update);
  new MutationObserver(update).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
})();
