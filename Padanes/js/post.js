'use strict';
// ============================================================
//  POST-PROCESSING WebGL: bloom, aberrazione cromatica, onde d'urto,
//  color grading per zona, grana della pellicola
// ============================================================
const Post = {
  gl: null, ok: false,
  init(canvas) {
    let gl = null;
    try { gl = canvas.getContext('webgl', { alpha: false, antialias: false, depth: false, stencil: false, preserveDrawingBuffer: false }); } catch (e) { gl = null; }
    if (!gl) return false;
    this.gl = gl;
    const VS = 'attribute vec2 p; varying vec2 uv; void main(){ uv = p * 0.5 + 0.5; gl_Position = vec4(p, 0.0, 1.0); }';
    const BRIGHT = `precision mediump float; varying vec2 uv; uniform sampler2D t; uniform vec2 px; uniform float thr;
      vec3 s(vec2 o){ vec3 c = texture2D(t, uv + o).rgb; float l = max(c.r, max(c.g, c.b)); return c * smoothstep(thr, thr + 0.3, l); }
      void main(){ vec3 c = s(vec2(-px.x,-px.y)) + s(vec2(px.x,-px.y)) + s(vec2(-px.x,px.y)) + s(vec2(px.x,px.y)); gl_FragColor = vec4(c * 0.25, 1.0); }`;
    const BLUR = `precision mediump float; varying vec2 uv; uniform sampler2D t; uniform vec2 dir;
      void main(){ vec3 c = texture2D(t, uv).rgb * 0.2270270;
        c += texture2D(t, uv + dir * 1.3846154).rgb * 0.3162162; c += texture2D(t, uv - dir * 1.3846154).rgb * 0.3162162;
        c += texture2D(t, uv + dir * 3.2307692).rgb * 0.0702703; c += texture2D(t, uv - dir * 3.2307692).rgb * 0.0702703;
        gl_FragColor = vec4(c, 1.0); }`;
    const FINAL = `precision mediump float; varying vec2 uv;
      uniform sampler2D scene; uniform sampler2D bA; uniform sampler2D bB;
      uniform float time, ca, bloom, sat, contrast, grain, aspect;
      uniform vec3 grade; uniform vec4 sh[4]; uniform vec2 res;
      float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
      void main(){
        vec2 d = uv;
        for (int i = 0; i < 4; i++) {
          vec4 s = sh[i];
          if (s.w > 0.0) {
            vec2 v = uv - s.xy; v.x *= aspect; float dd = length(v);
            float f = smoothstep(0.07, 0.0, abs(dd - s.z)) * s.w;
            vec2 n = v / max(dd, 0.0001); n.x /= aspect;
            d -= n * f * 0.035;
          }
        }
        vec2 off = (d - 0.5) * ca;
        vec3 c = vec3(texture2D(scene, d + off).r, texture2D(scene, d).g, texture2D(scene, d - off).b);
        vec3 bl = texture2D(bA, d).rgb * 0.8 + texture2D(bB, d).rgb * 1.2;
        c += bl * bloom;
        c *= grade;
        float L = dot(c, vec3(0.299, 0.587, 0.114));
        c = mix(vec3(L), c, sat);
        c = (c - 0.5) * contrast + 0.5;
        c = mix(c, c * c * (3.0 - 2.0 * clamp(c, 0.0, 1.0)), 0.2);
        c += (hash(uv * res + fract(time) * 100.0) - 0.5) * grain;
        gl_FragColor = vec4(c, 1.0);
      }`;
    const sh = (type, src) => { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; };
    const prog = (fs) => {
      const p = gl.createProgram(); gl.attachShader(p, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(p, sh(gl.FRAGMENT_SHADER, fs));
      gl.bindAttribLocation(p, 0, 'p'); gl.linkProgram(p);
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
      const u = {}; const n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
      for (let i = 0; i < n; i++) { const info = gl.getActiveUniform(p, i); const name = info.name.replace('[0]', ''); u[name] = gl.getUniformLocation(p, info.name); }
      return { p, u };
    };
    try { this.pBright = prog(BRIGHT); this.pBlur = prog(BLUR); this.pFinal = prog(FINAL); }
    catch (e) { console.warn('Post-processing disattivato:', e); this.gl = null; return false; }
    const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.sceneTex = this.tex();
    this.ok = true;
    return true;
  },
  tex() {
    const gl = this.gl, t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    return t;
  },
  fbo(w, h) {
    const gl = this.gl, t = this.tex();
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { f, t, w, h };
  },
  resize(w, h) {
    if (!this.ok) return;
    const gl = this.gl;
    for (const k of ['h1', 'h2', 'q1', 'q2']) if (this[k]) { gl.deleteFramebuffer(this[k].f); gl.deleteTexture(this[k].t); }
    const hw = Math.max(1, w >> 1), hh = Math.max(1, h >> 1), qw = Math.max(1, w >> 2), qh = Math.max(1, h >> 2);
    this.h1 = this.fbo(hw, hh); this.h2 = this.fbo(hw, hh); this.q1 = this.fbo(qw, qh); this.q2 = this.fbo(qw, qh);
    this.w = w; this.h = h;
  },
  pass(prog, target, w, h, binds, set) {
    const gl = this.gl;
    gl.bindFramebuffer(gl.FRAMEBUFFER, target ? target.f : null);
    gl.viewport(0, 0, w, h);
    gl.useProgram(prog.p);
    binds.forEach(([name, tex], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex); gl.uniform1i(prog.u[name], i); });
    if (set) set(prog.u);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  },
  render(src, o) {
    const gl = this.gl, w = this.w, h = this.h;
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, this.sceneTex);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    // estrazione luci forti
    this.pass(this.pBright, this.h1, this.h1.w, this.h1.h, [['t', this.sceneTex]], u => { gl.uniform2f(u.px, 0.5 / w, 0.5 / h); gl.uniform1f(u.thr, o.thr); });
    // sfocatura a metà risoluzione
    this.pass(this.pBlur, this.h2, this.h1.w, this.h1.h, [['t', this.h1.t]], u => gl.uniform2f(u.dir, 1 / this.h1.w, 0));
    this.pass(this.pBlur, this.h1, this.h1.w, this.h1.h, [['t', this.h2.t]], u => gl.uniform2f(u.dir, 0, 1 / this.h1.h));
    // sfocatura larga a un quarto
    this.pass(this.pBlur, this.q1, this.q1.w, this.q1.h, [['t', this.h1.t]], u => gl.uniform2f(u.dir, 1.5 / this.q1.w, 0));
    this.pass(this.pBlur, this.q2, this.q1.w, this.q1.h, [['t', this.q1.t]], u => gl.uniform2f(u.dir, 0, 1.5 / this.q1.h));
    this.pass(this.pBlur, this.q1, this.q1.w, this.q1.h, [['t', this.q2.t]], u => gl.uniform2f(u.dir, 3 / this.q1.w, 0));
    this.pass(this.pBlur, this.q2, this.q1.w, this.q1.h, [['t', this.q1.t]], u => gl.uniform2f(u.dir, 0, 3 / this.q1.h));
    // composizione finale
    this.pass(this.pFinal, null, w, h, [['scene', this.sceneTex], ['bA', this.h1.t], ['bB', this.q2.t]], u => {
      gl.uniform1f(u.time, o.time); gl.uniform1f(u.ca, o.ca); gl.uniform1f(u.bloom, o.bloom);
      gl.uniform1f(u.sat, o.sat); gl.uniform1f(u.contrast, o.contrast); gl.uniform1f(u.grain, o.grain);
      gl.uniform1f(u.aspect, w / h); gl.uniform2f(u.res, w, h); gl.uniform3fv(u.grade, o.grade);
      const s = new Float32Array(16); (o.shocks || []).slice(0, 4).forEach((q, i) => s.set(q, i * 4));
      gl.uniform4fv(u.sh, s);
    });
  },
};
