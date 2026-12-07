'use strict';
// ============================================================
//  PADANES: L'ULTIMA MASCHERA — motore (utilità, input, audio, effetti)
// ============================================================
const TAU = Math.PI * 2;
const rand = (a, b) => a + Math.random() * (b - a);
const randi = (a, b) => Math.floor(rand(a, b + 1));
const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const angTo = (a, b) => Math.atan2(b.y - a.y, b.x - a.x);
const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function angDiff(a, b) { let d = (b - a) % TAU; if (d > Math.PI) d -= TAU; if (d < -Math.PI) d += TAU; return d; }
function hexA(hex, a) {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
function shade(hex, f) {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16);
  let r = (n >> 16) & 255, g = (n >> 8) & 255, b = n & 255;
  if (f < 0) { r *= 1 + f; g *= 1 + f; b *= 1 + f; } else { r += (255 - r) * f; g += (255 - g) * f; b += (255 - b) * f; }
  return `rgb(${r | 0},${g | 0},${b | 0})`;
}

// ============================================================
//  INPUT: tastiera+mouse (P1), tastiera alternativa (frecce), joypad x4
// ============================================================
const Input = {
  keys: new Set(), kp: new Set(),
  mouse: { x: 0, y: 0, b: [false, false, false], bp: [false, false, false], last: -1e9 },
  pads: [], prevPads: [], kb2Active: false,
  init(canvas) {
    addEventListener('keydown', e => {
      if (!this.keys.has(e.code)) this.kp.add(e.code);
      this.keys.add(e.code);
      if (['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'Tab', 'Slash', 'Quote'].includes(e.code)) e.preventDefault();
      Sfx.unlock();
    });
    addEventListener('keyup', e => this.keys.delete(e.code));
    canvas.addEventListener('mousemove', e => {
      const r = canvas.getBoundingClientRect();
      this.mouse.x = (e.clientX - r.left) * (canvas.width / r.width);
      this.mouse.y = (e.clientY - r.top) * (canvas.height / r.height);
      this.mouse.last = performance.now();
    });
    canvas.addEventListener('mousedown', e => {
      this.mouse.b[e.button] = true; this.mouse.bp[e.button] = true; this.mouse.last = performance.now(); Sfx.unlock();
    });
    addEventListener('mouseup', e => { this.mouse.b[e.button] = false; });
    canvas.addEventListener('contextmenu', e => e.preventDefault());
    addEventListener('blur', () => { this.keys.clear(); this.mouse.b = [false, false, false]; });
  },
  poll() {
    const gp = navigator.getGamepads ? navigator.getGamepads() : [];
    this.prevPads = this.pads;
    this.pads = [];
    for (let i = 0; i < 4; i++) {
      const p = gp[i];
      if (p && p.connected) this.pads[i] = { axes: [...p.axes], buttons: p.buttons.map(b => b.pressed || b.value > 0.5), id: p.id };
    }
  },
  endFrame() { this.kp.clear(); this.mouse.bp = [false, false, false]; if (typeof Touch !== 'undefined') Touch.endFrame(); },
  pointer(dev) { return dev === 'kb' || dev === 'touch'; },
  clickP() { return this.mouse.bp[0] || (typeof Touch !== 'undefined' && Touch.tapP); },
  key(c) { return this.keys.has(c); },
  keyP(c) { return this.kp.has(c); },
  anyKeyP(list) { return list.some(c => this.kp.has(c)); },
  anyKey(list) { return list.some(c => this.keys.has(c)); },
  pb(i, b) { const p = this.pads[i]; return !!(p && p.buttons[b]); },
  pbP(i, b) { return this.pb(i, b) && !(this.prevPads[i] && this.prevPads[i].buttons[b]); },
  stick(i, s) {
    const p = this.pads[i]; if (!p) return { x: 0, y: 0 };
    let x = p.axes[s * 2] || 0, y = p.axes[s * 2 + 1] || 0;
    const m = Math.hypot(x, y);
    if (m < 0.22) return { x: 0, y: 0 };
    const k = Math.min(1, (m - 0.22) / 0.7) / m;
    return { x: x * k, y: y * k };
  },
  stickPrev(i, s) {
    const p = this.prevPads[i]; if (!p) return { x: 0, y: 0 };
    return { x: p.axes[s * 2] || 0, y: p.axes[s * 2 + 1] || 0 };
  },
  mouseActive() { return performance.now() - this.mouse.last < 2500; },
  // Lettura controlli di gioco per un dispositivo
  read(dev) {
    const c = { mx: 0, my: 0, aim: null, aimMouse: false, melee: false, meleeP: false, ranged: false, rangedP: false, dashP: false, superP: false, interactP: false, startP: false };
    if (dev === 'kb') {
      const arrows = !this.kb2Active;
      c.mx = (this.anyKey(['KeyD', ...(arrows ? ['ArrowRight'] : [])]) ? 1 : 0) - (this.anyKey(['KeyA', ...(arrows ? ['ArrowLeft'] : [])]) ? 1 : 0);
      c.my = (this.anyKey(['KeyS', ...(arrows ? ['ArrowDown'] : [])]) ? 1 : 0) - (this.anyKey(['KeyW', ...(arrows ? ['ArrowUp'] : [])]) ? 1 : 0);
      c.melee = this.mouse.b[0] || this.key('KeyJ');
      c.meleeP = this.mouse.bp[0] || this.keyP('KeyJ');
      c.ranged = this.mouse.b[2] || this.key('KeyK');
      c.rangedP = this.mouse.bp[2] || this.keyP('KeyK');
      c.dashP = this.anyKeyP(['Space', 'ShiftLeft', 'KeyL']);
      c.superP = this.anyKeyP(['KeyQ', 'KeyI']);
      c.interactP = this.anyKeyP(['KeyE', 'KeyF']);
      c.startP = this.keyP('Escape');
      c.aimMouse = this.mouseActive() && !this.key('KeyJ') && !this.key('KeyK');
    } else if (dev === 'kb2') {
      c.mx = (this.key('ArrowRight') ? 1 : 0) - (this.key('ArrowLeft') ? 1 : 0);
      c.my = (this.key('ArrowDown') ? 1 : 0) - (this.key('ArrowUp') ? 1 : 0);
      c.melee = this.anyKey(['Comma', 'Numpad1']); c.meleeP = this.anyKeyP(['Comma', 'Numpad1']);
      c.ranged = this.anyKey(['Period', 'Numpad2']); c.rangedP = this.anyKeyP(['Period', 'Numpad2']);
      c.dashP = this.anyKeyP(['Slash', 'ShiftRight', 'Numpad0', 'Minus']);
      c.superP = this.anyKeyP(['Semicolon', 'Quote', 'Numpad4']);
      c.interactP = this.anyKeyP(['Enter', 'NumpadEnter', 'Numpad3']);
      c.startP = this.keyP('Backspace');
    } else if (dev.startsWith('pad')) {
      const i = +dev[3];
      const l = this.stick(i, 0);
      c.mx = l.x; c.my = l.y;
      if (this.pb(i, 15)) c.mx = 1; if (this.pb(i, 14)) c.mx = -1;
      if (this.pb(i, 13)) c.my = 1; if (this.pb(i, 12)) c.my = -1;
      const r = this.stick(i, 1);
      if (Math.hypot(r.x, r.y) > 0.3) c.aim = Math.atan2(r.y, r.x);
      c.melee = this.pb(i, 2) || this.pb(i, 5); c.meleeP = this.pbP(i, 2) || this.pbP(i, 5);
      c.ranged = this.pb(i, 3) || this.pb(i, 7); c.rangedP = this.pbP(i, 3) || this.pbP(i, 7);
      c.dashP = this.pbP(i, 0) || this.pbP(i, 4);
      c.superP = this.pbP(i, 6) || this.pbP(i, 10) || this.pbP(i, 11);
      c.interactP = this.pbP(i, 1);
      c.startP = this.pbP(i, 9);
    } else if (dev === 'touch' && typeof Touch !== 'undefined') Touch.read(c);
    return c;
  },
  // Navigazione menu (dispositivo specifico o tutti)
  menu(dev) {
    const m = { up: false, down: false, left: false, right: false, ok: false, back: false };
    const devs = dev ? [dev] : ['kb', 'kb2', 'pad0', 'pad1', 'pad2', 'pad3', 'touch'];
    for (const d of devs) {
      if (d === 'kb') {
        m.up ||= this.anyKeyP(['KeyW', 'ArrowUp']); m.down ||= this.anyKeyP(['KeyS', 'ArrowDown']);
        m.left ||= this.anyKeyP(['KeyA', 'ArrowLeft']); m.right ||= this.anyKeyP(['KeyD', 'ArrowRight']);
        m.ok ||= this.anyKeyP(['Enter', 'Space', 'KeyE', 'KeyJ']); m.back ||= this.anyKeyP(['Escape', 'Backspace', 'KeyQ']);
      } else if (d === 'kb2') {
        m.up ||= this.keyP('ArrowUp'); m.down ||= this.keyP('ArrowDown');
        m.left ||= this.keyP('ArrowLeft'); m.right ||= this.keyP('ArrowRight');
        m.ok ||= this.anyKeyP(['Enter', 'Comma', 'NumpadEnter']); m.back ||= this.anyKeyP(['Backspace']);
      } else if (d === 'touch') {
        if (!dev && typeof Touch !== 'undefined') m.ok ||= Touch.tapP;
      } else {
        const i = +d[3]; if (!this.pads[i]) continue;
        const s = this.stick(i, 0), sp = this.stickPrev(i, 0);
        m.up ||= this.pbP(i, 12) || (s.y < -0.6 && sp.y >= -0.6);
        m.down ||= this.pbP(i, 13) || (s.y > 0.6 && sp.y <= 0.6);
        m.left ||= this.pbP(i, 14) || (s.x < -0.6 && sp.x >= -0.6);
        m.right ||= this.pbP(i, 15) || (s.x > 0.6 && sp.x <= 0.6);
        m.ok ||= this.pbP(i, 0); m.back ||= this.pbP(i, 1);
      }
    }
    return m;
  },
  // Dispositivi che chiedono di entrare in partita
  joinPresses() {
    const out = [];
    if (this.anyKeyP(['Enter', 'Space', 'KeyE', 'KeyJ']) || this.mouse.bp[0]) out.push('kb');
    if (this.anyKeyP(['Comma', 'Numpad1', 'NumpadEnter'])) out.push('kb2');
    if (typeof Touch !== 'undefined' && Touch.tapP) out.push('touch');
    for (let i = 0; i < 4; i++) if (this.pbP(i, 9) || this.pbP(i, 0)) out.push('pad' + i);
    return out;
  },
};

// ============================================================
//  AUDIO: effetti sintetizzati + musica procedurale
// ============================================================
const Sfx = {
  ctx: null, master: null, sfxGain: null, last: {}, muted: false,
  unlock() {
    if (!this.ctx) {
      try {
        this.ctx = new (window.AudioContext || window.webkitAudioContext)();
        this.master = this.ctx.createGain(); this.master.gain.value = 0.55; this.master.connect(this.ctx.destination);
        this.sfxGain = this.ctx.createGain(); this.sfxGain.gain.value = 0.8; this.sfxGain.connect(this.master);
        const len = this.ctx.sampleRate;
        this.noiseBuf = this.ctx.createBuffer(1, len, this.ctx.sampleRate);
        const d = this.noiseBuf.getChannelData(0); for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
        Music.init(this.ctx, this.master);
      } catch (e) { this.ctx = null; }
    } else if (this.ctx.state === 'suspended') this.ctx.resume();
  },
  toggleMute() { this.muted = !this.muted; if (this.master) this.master.gain.value = this.muted ? 0 : 0.55; },
  tone(f, d, type = 'square', v = 0.15, f2 = null, delay = 0) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime + delay;
    const o = this.ctx.createOscillator(), g = this.ctx.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t);
    if (f2) o.frequency.exponentialRampToValueAtTime(Math.max(20, f2), t + d);
    g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.001, t + d);
    o.connect(g); g.connect(this.sfxGain); o.start(t); o.stop(t + d + 0.02);
  },
  noise(d, v = 0.15, freq = 1200, type = 'lowpass', f2 = null, delay = 0, q = 1) {
    if (!this.ctx) return;
    const t = this.ctx.currentTime + delay;
    const s = this.ctx.createBufferSource(); s.buffer = this.noiseBuf;
    const fl = this.ctx.createBiquadFilter(); fl.type = type; fl.frequency.setValueAtTime(freq, t); fl.Q.value = q;
    if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t + d);
    const g = this.ctx.createGain(); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(0.001, t + d);
    s.connect(fl); fl.connect(g); g.connect(this.sfxGain); s.start(t, Math.random() * 0.5); s.stop(t + d + 0.02);
  },
  beep(f) { if (this.ctx) this.tone(f, 0.06, 'square', 0.045); },
  chargeTick(k) { if (this.ctx) this.tone(260 + k * 700, 0.12, 'triangle', 0.05, 320 + k * 800); },
  play(n) {
    if (!this.ctx) return;
    const now = this.ctx.currentTime;
    if (this.last[n] && now - this.last[n] < 0.035) return;
    this.last[n] = now;
    switch (n) {
      case 'swing': this.noise(0.14, 0.13, 3000, 'bandpass', 500, 0, 2); break;
      case 'swing2': this.noise(0.22, 0.18, 4000, 'bandpass', 300, 0, 2); this.tone(220, 0.15, 'sawtooth', 0.04, 110); break;
      case 'hit': this.tone(160, 0.09, 'square', 0.12, 50); this.noise(0.07, 0.18, 1500); break;
      case 'crit': this.tone(900, 0.12, 'square', 0.08, 300); this.noise(0.1, 0.2, 3000); break;
      case 'shoot': this.tone(520, 0.08, 'square', 0.06, 180); this.noise(0.05, 0.08, 5000, 'highpass'); break;
      case 'nail': this.tone(1200, 0.04, 'square', 0.04, 600); break;
      case 'saw': this.noise(0.08, 0.12, 2200, 'bandpass', 3500, 0, 3); this.tone(140, 0.08, 'sawtooth', 0.05, 180); break;
      case 'spray': this.noise(0.08, 0.06, 5000, 'highpass'); break;
      case 'shotgun': this.noise(0.25, 0.3, 1500, 'lowpass', 200); this.tone(90, 0.2, 'sine', 0.2, 40); break;
      case 'dash': this.noise(0.18, 0.12, 600, 'bandpass', 2500, 0, 1.5); break;
      case 'hurt': this.tone(300, 0.25, 'sawtooth', 0.14, 80); this.noise(0.15, 0.2, 900); break;
      case 'ehit': this.tone(260, 0.06, 'triangle', 0.08, 120); break;
      case 'die': this.noise(0.3, 0.15, 800, 'lowpass', 120); this.tone(180, 0.25, 'sawtooth', 0.05, 50); break;
      case 'coin': this.tone(1320, 0.06, 'square', 0.05); this.tone(1760, 0.1, 'square', 0.05, null, 0.05); break;
      case 'boon': [523, 659, 784, 1047].forEach((f, i) => this.tone(f, 0.3, 'triangle', 0.08, null, i * 0.07)); break;
      case 'heal': [392, 523, 659].forEach((f, i) => this.tone(f, 0.25, 'sine', 0.1, null, i * 0.06)); break;
      case 'door': this.tone(110, 0.5, 'sawtooth', 0.06, 220); this.noise(0.5, 0.08, 400, 'lowpass', 1200); break;
      case 'boom': this.noise(0.6, 0.35, 900, 'lowpass', 60); this.tone(80, 0.5, 'sine', 0.3, 30); break;
      case 'eshoot': this.tone(700, 0.07, 'triangle', 0.035, 350); break;
      case 'tele': this.tone(440, 0.12, 'sine', 0.04, 880); break;
      case 'whistle': this.tone(2400, 0.35, 'sine', 0.06, 2600); this.tone(2500, 0.2, 'sine', 0.05, null, 0.4); break;
      case 'spawn': this.noise(0.4, 0.07, 300, 'lowpass', 1500); break;
      case 'select': this.tone(660, 0.05, 'square', 0.04); break;
      case 'buy': [660, 880, 1320].forEach((f, i) => this.tone(f, 0.12, 'square', 0.05, null, i * 0.05)); break;
      case 'deny': this.tone(150, 0.2, 'square', 0.08, 100); break;
      case 'clear': [392, 494, 587, 784].forEach((f, i) => this.tone(f, 0.4, 'triangle', 0.08, null, i * 0.09)); break;
      case 'bossdie': this.noise(1.5, 0.35, 1200, 'lowpass', 50); [196, 147, 98].forEach((f, i) => this.tone(f, 0.8, 'sawtooth', 0.08, f / 2, i * 0.2)); break;
      case 'revive': [262, 330, 392, 523, 659].forEach((f, i) => this.tone(f, 0.4, 'sine', 0.1, null, i * 0.08)); break;
      case 'laser': this.tone(1800, 0.3, 'sawtooth', 0.05, 200); break;
      case 'charged': [523, 784, 1047, 1568].forEach((f, i) => this.tone(f, 0.18, 'square', 0.05, null, i * 0.04)); this.noise(0.25, 0.08, 6000, 'highpass'); break;
      case 'chargeblast': this.noise(0.5, 0.35, 1800, 'lowpass', 90); this.tone(140, 0.45, 'sawtooth', 0.14, 40); this.tone(1400, 0.2, 'square', 0.05, 200); break;
      case 'super': this.noise(0.6, 0.25, 400, 'bandpass', 4000, 0, 1.2); [262, 392, 523, 784, 1047].forEach((f, i) => this.tone(f, 0.3, 'sawtooth', 0.05, null, i * 0.05)); break;
      case 'crash': this.noise(0.25, 0.25, 1200, 'bandpass', 300, 0, 1.2); this.tone(120, 0.15, 'square', 0.06, 60); break;
      case 'barrel': this.noise(1.1, 0.45, 1400, 'lowpass', 40); this.tone(70, 0.8, 'sine', 0.35, 25); this.noise(0.3, 0.2, 5000, 'highpass', 800); break;
      case 'splash': this.noise(0.4, 0.15, 2000, 'bandpass', 300, 0, 0.8); break;
    }
  },
};

const Music = {
  ctx: null, out: null, playing: false, step: 0, nextT: 0, tempo: 0.15, root: 45, intensity: 0, mode: 'hub', timer: null,
  init(ctx, master) {
    this.ctx = ctx; this.out = ctx.createGain(); this.out.gain.value = 0.22; this.out.connect(master);
    this.nextT = ctx.currentTime + 0.1;
    this.timer = setInterval(() => this.schedule(), 50);
  },
  set(mode, root) { this.mode = mode; if (root) this.root = root; },
  freq(m) { return 440 * Math.pow(2, (m - 69) / 12); },
  note(m, t, d, type, v, cutoff) {
    const c = this.ctx, o = c.createOscillator(), g = c.createGain(), f = c.createBiquadFilter();
    o.type = type; o.frequency.value = this.freq(m);
    f.type = 'lowpass'; f.frequency.value = cutoff || 1800;
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(v, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + d);
    o.connect(f); f.connect(g); g.connect(this.out); o.start(t); o.stop(t + d + 0.05);
  },
  perc(t, kind) {
    const c = this.ctx;
    if (kind === 'kick') {
      const o = c.createOscillator(), g = c.createGain(); o.frequency.setValueAtTime(130, t); o.frequency.exponentialRampToValueAtTime(40, t + 0.15);
      g.gain.setValueAtTime(0.5, t); g.gain.exponentialRampToValueAtTime(0.001, t + 0.2); o.connect(g); g.connect(this.out); o.start(t); o.stop(t + 0.25);
    } else {
      const s = c.createBufferSource(); s.buffer = Sfx.noiseBuf; const f = c.createBiquadFilter(); f.type = 'highpass'; f.frequency.value = kind === 'snare' ? 1500 : 7000;
      const g = c.createGain(); const d = kind === 'snare' ? 0.15 : 0.04; g.gain.setValueAtTime(kind === 'snare' ? 0.18 : 0.06, t); g.gain.exponentialRampToValueAtTime(0.001, t + d);
      s.connect(f); f.connect(g); g.connect(this.out); s.start(t, Math.random() * 0.5); s.stop(t + d + 0.02);
    }
  },
  schedule() {
    if (!this.ctx || Sfx.muted) { if (this.ctx) this.nextT = this.ctx.currentTime + 0.1; return; }
    // progressione minore stile "liscio padano incupito"
    const prog = [0, -4, 3, -2];
    const arp = [0, 3, 7, 12, 7, 3, 10, 7];
    while (this.nextT < this.ctx.currentTime + 0.2) {
      const t = this.nextT, s = this.step;
      const bar = Math.floor(s / 16) % 4, r = this.root + prog[bar];
      const combat = this.mode === 'combat' || this.mode === 'boss';
      if (this.mode === 'title' || this.mode === 'hub') {
        if (s % 8 === 0) this.note(r - 12, t, 1.6, 'triangle', 0.12, 600);
        if (s % 2 === 0) this.note(r + 12 + arp[(s / 2) % 8], t, 0.5, 'triangle', 0.035, 2200);
        if (s % 16 === 8) this.note(r + 7, t, 1.2, 'sine', 0.04, 1200);
      } else {
        const boss = this.mode === 'boss';
        if (s % 4 === 0) this.note(r - 12, t, 0.3, 'sawtooth', 0.1, 500);
        if (s % 4 === 2) this.note(r - 12 + (s % 8 === 6 ? 7 : 0), t, 0.18, 'sawtooth', 0.07, 500);
        if (combat) {
          if (s % 8 === 0 || (boss && s % 8 === 5)) this.perc(t, 'kick');
          if (s % 8 === 4) this.perc(t, 'snare');
          if (s % 2 === 1) this.perc(t, 'hat');
          if (s % 2 === 0) this.note(r + 12 + arp[(s / 2) % 8], t, 0.18, 'square', boss ? 0.035 : 0.025, 1600);
          if (boss && s % 16 === 0) this.note(r + 24, t, 1.0, 'sawtooth', 0.03, 2400);
        } else if (s % 4 === 0) this.note(r + 12 + arp[(s / 4) % 8], t, 0.4, 'triangle', 0.03, 1800);
      }
      this.nextT += this.mode === 'boss' ? 0.115 : this.mode === 'combat' ? 0.13 : 0.2;
      this.step++;
    }
  },
};

// ============================================================
//  EFFETTI: particelle, testi danno, shake, hitstop
// ============================================================
const FX = {
  parts: [], texts: [], shocks: [], shake: 0, hitstop: 0, flash: 0, flashColor: '#fff',
  clear() { this.parts.length = 0; this.texts.length = 0; this.shocks.length = 0; this.shake = 0; this.hitstop = 0; },
  add(p) {
    p.life = p.life ?? 0.5; p.max = p.life; p.vx = p.vx || 0; p.vy = p.vy || 0; p.size = p.size ?? 3;
    p.drag = p.drag ?? 3; p.grav = p.grav || 0; p.type = p.type || 'dot'; p.add = p.add ?? true;
    if (this.parts.length < 1600) this.parts.push(p);
    return p;
  },
  burst(x, y, n, color, spd = 220, life = 0.5, size = 3, opt = {}) {
    for (let i = 0; i < n; i++) {
      const a = opt.ang !== undefined ? opt.ang + rand(-(opt.spread || 0.6), opt.spread || 0.6) : rand(0, TAU);
      const s = rand(spd * 0.3, spd);
      this.add({ x, y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, life: rand(life * 0.5, life), size: rand(size * 0.5, size), color, type: opt.type || 'dot', grav: opt.grav || 0, drag: opt.drag ?? 3, add: opt.add ?? true });
    }
  },
  ring(x, y, r, color, life = 0.35, w = 4) { this.add({ x, y, type: 'ring', r0: 4, r1: r, color, life, size: w, drag: 0 }); },
  text(x, y, str, color = '#fff', size = 22, crit = false) {
    this.texts.push({ x: x + rand(-8, 8), y, str: String(str), color, size, life: 0.9, max: 0.9, vy: -70, crit });
  },
  shock(x, y, size = 400, str = 1, life = 0.5) { if (this.shocks.length >= 4) this.shocks.shift(); this.shocks.push({ x, y, size, str, t: 0, max: life }); },
  kick(s) { this.shake = Math.min(28, Math.max(this.shake, s)); },
  stop(t) { this.hitstop = Math.max(this.hitstop, t); },
  update(dt) {
    for (let i = this.parts.length - 1; i >= 0; i--) {
      const p = this.parts[i];
      p.life -= dt;
      if (p.life <= 0) { this.parts[i] = this.parts[this.parts.length - 1]; this.parts.pop(); continue; }
      const k = Math.exp(-p.drag * dt);
      p.vx *= k; p.vy *= k; p.vy += p.grav * dt;
      if (p.wander) { p.vx += (Math.random() - 0.5) * p.wander * dt * 8; p.vy += (Math.random() - 0.5) * p.wander * dt * 8; }
      p.x += p.vx * dt; p.y += p.vy * dt;
    }
    for (let i = this.texts.length - 1; i >= 0; i--) {
      const t = this.texts[i]; t.life -= dt; t.y += t.vy * dt; t.vy *= Math.exp(-3 * dt);
      if (t.life <= 0) this.texts.splice(i, 1);
    }
    for (let i = this.shocks.length - 1; i >= 0; i--) { const s = this.shocks[i]; s.t += dt; if (s.t >= s.max) this.shocks.splice(i, 1); }
    this.shake = Math.max(0, this.shake - dt * 60);
    this.flash = Math.max(0, this.flash - dt * 3);
  },
  draw(ctx, additive) {
    ctx.save();
    ctx.globalCompositeOperation = additive ? 'lighter' : 'source-over';
    for (const p of this.parts) {
      if (p.add !== additive) continue;
      const t = p.life / p.max;
      ctx.globalAlpha = Math.min(1, t * 1.5);
      if (p.type === 'dot') {
        ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.size * (0.4 + t * 0.6), 0, TAU); ctx.fill();
      } else if (p.type === 'spark') {
        ctx.strokeStyle = p.color; ctx.lineWidth = p.size * t + 0.5; ctx.beginPath();
        ctx.moveTo(p.x, p.y); ctx.lineTo(p.x - p.vx * 0.04, p.y - p.vy * 0.04); ctx.stroke();
      } else if (p.type === 'smoke') {
        ctx.globalAlpha = t * 0.35; ctx.fillStyle = p.color; ctx.beginPath(); ctx.arc(p.x, p.y, p.size * (1.6 - t * 0.6), 0, TAU); ctx.fill();
      } else if (p.type === 'ring') {
        const r = lerp(p.r1, p.r0, t); ctx.strokeStyle = p.color; ctx.lineWidth = p.size * t + 0.5;
        ctx.beginPath(); ctx.arc(p.x, p.y, r, 0, TAU); ctx.stroke();
      } else if (p.type === 'chunk') {
        ctx.fillStyle = p.color; ctx.save(); ctx.translate(p.x, p.y); ctx.rotate(p.life * 10); ctx.fillRect(-p.size / 2, -p.size / 2, p.size, p.size); ctx.restore();
      } else if (p.type === 'sheet') {
        FXS.drawPart(ctx, p);
      } else if (p.type === 'ghost') {
        ctx.globalAlpha = t * 0.5; p.draw(ctx, p, t);
      }
    }
    ctx.restore();
  },
  drawTexts(ctx) {
    ctx.save(); ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    for (const t of this.texts) {
      const a = Math.min(1, t.life / t.max * 2);
      const sc = t.crit ? 1 + Math.max(0, (t.life - t.max + 0.15) * 4) : 1;
      ctx.globalAlpha = a;
      ctx.font = `900 ${Math.round(t.size * sc)}px "Trebuchet MS", sans-serif`;
      ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(0,0,0,0.85)'; ctx.strokeText(t.str, t.x, t.y);
      ctx.fillStyle = t.color; ctx.fillText(t.str, t.x, t.y);
    }
    ctx.restore();
  },
};

// ============================================================
//  COLLISIONI con ostacoli (rettangoli e cerchi)
// ============================================================
function collideCircleObstacles(e, obstacles, opts = {}) {
  for (const o of obstacles) {
    if (o.walkable) continue;
    if (o.water && opts.ignoreWater) continue;
    if (o.shape === 'rect') {
      const cx = clamp(e.x, o.x, o.x + o.w), cy = clamp(e.y, o.y, o.y + o.h);
      let dx = e.x - cx, dy = e.y - cy; const d2 = dx * dx + dy * dy;
      if (d2 < e.r * e.r) {
        if (d2 === 0) { // centro dentro il rettangolo
          const l = e.x - o.x, r = o.x + o.w - e.x, t = e.y - o.y, b = o.y + o.h - e.y, m = Math.min(l, r, t, b);
          if (m === l) e.x = o.x - e.r; else if (m === r) e.x = o.x + o.w + e.r; else if (m === t) e.y = o.y - e.r; else e.y = o.y + o.h + e.r;
        } else {
          const d = Math.sqrt(d2), p = e.r - d; e.x += dx / d * p; e.y += dy / d * p;
        }
        e._hitWall = true;
      }
    } else {
      const dx = e.x - o.x, dy = e.y - o.y, d = Math.hypot(dx, dy), rr = e.r + o.r;
      if (d < rr && d > 0) { e.x += dx / d * (rr - d); e.y += dy / d * (rr - d); e._hitWall = true; }
    }
  }
}
function pointInObstacle(x, y, obstacles, solidOnly) {
  for (const o of obstacles) {
    if (o.walkable) continue;
    if (solidOnly && (o.water || o.low)) continue;
    if (o.shape === 'rect') { if (x > o.x && x < o.x + o.w && y > o.y && y < o.y + o.h) return o; }
    else if (Math.hypot(x - o.x, y - o.y) < o.r) return o;
  }
  return null;
}
