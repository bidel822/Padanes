// ============================================================
//  CONTROLLI TOUCH (cellulare / tablet) + schermo intero
// ============================================================
const Touch = {
  enabled: false, canvas: null, k: 1,
  stick: null,          // { id, ox, oy, x, y }
  btn: {},              // nome -> { id, x, y } tocco attivo sul pulsante
  edge: {},             // pressioni del frame
  tapP: false, taps: new Map(), lastFs: 0,
  // layout in pixel CSS (moltiplicati per k = pixel canvas / pixel CSS)
  layout() {
    const W = innerWidth, H = innerHeight, s = clamp(Math.min(W, H) / 400, 0.8, 1.5);
    return {
      s,
      melee: { x: W - 100 * s, y: H - 92 * s, r: 50 * s, label: 'COLPO', col: '#ffb04a' },
      ranged: { x: W - 210 * s, y: H - 62 * s, r: 36 * s, label: 'SPARO', col: '#6ad8ff' },
      dash: { x: W - 196 * s, y: H - 160 * s, r: 33 * s, label: 'SCATTO', col: '#7fffd8' },
      interact: { x: W - 92 * s, y: H - 200 * s, r: 28 * s, label: 'AZIONE', col: '#ffe9a0' },
      super: { x: W - 300 * s, y: H - 140 * s, r: 30 * s, label: 'SUPER', col: '#ff6ad0' },
      pause: { x: W - 34 * s, y: 112 * s, r: 22 * s, label: 'II', col: '#e8dcc0' },
      stickHome: { x: 130 * s, y: H - 150 * s }, stickR: 62 * s,
    };
  },
  playing() {
    return this.enabled && typeof G !== 'undefined' && (G.mode === 'hub' || G.mode === 'run') && !G.menu && G.players.some(p => p.dev === 'touch');
  },
  pauseVisible() {
    if (!this.enabled || typeof G === 'undefined' || !G.players.some(p => p.dev === 'touch')) return false;
    if (G.menu) return G.menu.type === 'pause' || G.menu.type === 'shop';
    return G.mode === 'hub' || G.mode === 'run';
  },
  init(canvas) {
    this.canvas = canvas;
    const opt = { passive: false };
    const pos = t => ({ x: t.clientX, y: t.clientY });
    canvas.addEventListener('touchstart', e => {
      e.preventDefault();
      if (!this.enabled) { this.enabled = true; document.body.classList.add('touch'); if (typeof G !== 'undefined' && G.resize) G.resize(); }
      Sfx.unlock();
      const L = this.layout();
      for (const t of e.changedTouches) {
        const p = pos(t);
        this.setPointer(p);
        if (this.pauseVisible() && Math.hypot(p.x - L.pause.x, p.y - L.pause.y) < L.pause.r * 1.5) { this.edge.pause = true; continue; }
        if (this.playing()) {
          let hit = null;
          for (const n of ['melee', 'ranged', 'dash', 'interact', 'super']) { const b = L[n]; if (n === 'super' && G.mode !== 'run') continue; if (Math.hypot(p.x - b.x, p.y - b.y) < b.r * 1.3) { hit = n; break; } }
          if (hit) { this.btn[hit] = { id: t.identifier, x: p.x, y: p.y }; this.edge[hit] = true; continue; }
          if (p.x < innerWidth * 0.5 && !this.stick) { this.stick = { id: t.identifier, ox: p.x, oy: p.y, x: p.x, y: p.y }; continue; }
        }
        this.taps.set(t.identifier, { x: p.x, y: p.y, t: performance.now() });
      }
    }, opt);
    canvas.addEventListener('touchmove', e => {
      e.preventDefault();
      const L = this.layout();
      for (const t of e.changedTouches) {
        const p = pos(t);
        if (this.stick && this.stick.id === t.identifier) {
          this.stick.x = p.x; this.stick.y = p.y;
          // la base segue il dito se si allontana troppo
          const dx = p.x - this.stick.ox, dy = p.y - this.stick.oy, d = Math.hypot(dx, dy), R = L.stickR * 1.25;
          if (d > R) { this.stick.ox = p.x - dx / d * R; this.stick.oy = p.y - dy / d * R; }
          continue;
        }
        let own = false;
        for (const n in this.btn) if (this.btn[n] && this.btn[n].id === t.identifier) { this.btn[n].x = p.x; this.btn[n].y = p.y; own = true; }
        if (!own && this.taps.has(t.identifier)) this.setPointer(p);
      }
    }, opt);
    const end = e => {
      e.preventDefault();
      for (const t of e.changedTouches) {
        if (this.stick && this.stick.id === t.identifier) this.stick = null;
        for (const n in this.btn) if (this.btn[n] && this.btn[n].id === t.identifier) this.btn[n] = null;
        const tp = this.taps.get(t.identifier);
        if (tp) {
          this.taps.delete(t.identifier);
          if (e.type === 'touchend' && Math.hypot(t.clientX - tp.x, t.clientY - tp.y) < 30 && performance.now() - tp.t < 800) this.tapP = true;
        }
      }
      if (e.type === 'touchend') this.goFullscreen();
    };
    canvas.addEventListener('touchend', end, opt);
    canvas.addEventListener('touchcancel', end, opt);
    const rot = document.getElementById('rotate');
    if (rot) rot.addEventListener('touchend', e => { e.preventDefault(); this.lastFs = 0; this.goFullscreen(); }, opt);
    addEventListener('orientationchange', () => setTimeout(() => G.resize && G.resize(), 300));
  },
  setPointer(p) {
    const r = this.canvas.getBoundingClientRect();
    Input.mouse.x = (p.x - r.left) * (this.canvas.width / r.width);
    Input.mouse.y = (p.y - r.top) * (this.canvas.height / r.height);
    Input.mouse.last = performance.now();
  },
  isFs() { return !!(document.fullscreenElement || document.webkitFullscreenElement); },
  goFullscreen() {
    if (this.isFs() || performance.now() - this.lastFs < 1500) return;
    this.lastFs = performance.now();
    const el = document.documentElement;
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (!req) return;
    try {
      const r = req.call(el, { navigationUI: 'hide' });
      const lock = () => { try { const o = screen.orientation; if (o && o.lock) o.lock('landscape').catch(() => {}); } catch (e) {} };
      if (r && r.then) r.then(lock).catch(() => {}); else lock();
    } catch (e) {}
  },
  endFrame() { this.edge = {}; this.tapP = false; },
  // lettura controlli di gioco
  read(c) {
    if (!this.playing()) { c.startP = !!this.edge.pause; return c; }
    const L = this.layout();
    if (this.stick) {
      const dx = this.stick.x - this.stick.ox, dy = this.stick.y - this.stick.oy, d = Math.hypot(dx, dy);
      if (d > 6) { const m = Math.min(1, (d - 6) / (L.stickR - 6)); c.mx = dx / d * m; c.my = dy / d * m; }
    }
    c.melee = !!this.btn.melee; c.meleeP = !!this.edge.melee;
    c.ranged = !!this.btn.ranged; c.rangedP = !!this.edge.ranged;
    c.dashP = !!this.edge.dash; c.superP = !!this.edge.super; c.interactP = !!this.edge.interact; c.startP = !!this.edge.pause;
    // mira: trascinando il pulsante d'attacco si mira a mano, altrimenti mira automatica sul nemico più vicino
    for (const n of ['ranged', 'melee']) {
      const b = this.btn[n]; if (!b) continue;
      const dx = b.x - L[n].x, dy = b.y - L[n].y;
      if (Math.hypot(dx, dy) > 18 * L.s) { c.aim = Math.atan2(dy, dx); return c; }
    }
    if (c.melee || c.ranged || c.meleeP || c.rangedP) {
      const p = G.players.find(q => q.dev === 'touch');
      if (p) {
        let best = null, bd = c.ranged || c.rangedP ? 700 : 260;
        for (const e of G.hittables()) { const d = dist(p, e); if (d < bd) { bd = d; best = e; } }
        if (best) c.aim = Math.atan2(best.y - (p.y - 24), best.x - p.x);
      }
    }
    return c;
  },
  // disegno sovrapposto sull'HUD
  draw(ctx) {
    if (!this.enabled) return;
    const k = G.W / innerWidth, L = this.layout();
    ctx.save(); ctx.scale(k, k);
    const circ = (x, y, r, fill, strokeCol, lw = 3) => { ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); if (fill) { ctx.fillStyle = fill; ctx.fill(); } if (strokeCol) { ctx.lineWidth = lw; ctx.strokeStyle = strokeCol; ctx.stroke(); } };
    if (this.pauseVisible()) {
      const b = L.pause; circ(b.x, b.y, b.r, 'rgba(10,6,16,0.55)', 'rgba(232,220,192,0.7)', 2);
      ctx.fillStyle = '#e8dcc0';
      if (G.menu) { ctx.lineWidth = 3; ctx.strokeStyle = '#e8dcc0'; ctx.beginPath(); ctx.moveTo(b.x - 7, b.y - 7); ctx.lineTo(b.x + 7, b.y + 7); ctx.moveTo(b.x + 7, b.y - 7); ctx.lineTo(b.x - 7, b.y + 7); ctx.stroke(); }
      else { ctx.fillRect(b.x - 7, b.y - 8, 5, 16); ctx.fillRect(b.x + 2, b.y - 8, 5, 16); }
    }
    if (this.playing()) {
      const p = G.players.find(q => q.dev === 'touch');
      // joystick
      const st = this.stick, ox = st ? st.ox : L.stickHome.x, oy = st ? st.oy : L.stickHome.y;
      circ(ox, oy, L.stickR, 'rgba(10,6,16,0.28)', st ? 'rgba(127,255,216,0.6)' : 'rgba(232,220,192,0.3)', 2.5);
      let kx = ox, ky = oy;
      if (st) { const dx = st.x - ox, dy = st.y - oy, d = Math.hypot(dx, dy), m = Math.min(d, L.stickR); if (d > 0) { kx = ox + dx / d * m; ky = oy + dy / d * m; } }
      circ(kx, ky, L.stickR * 0.42, st ? 'rgba(127,255,216,0.55)' : 'rgba(232,220,192,0.25)', 'rgba(0,0,0,0.4)', 2);
      // pulsanti
      const near = p && G.nearInteract(p);
      for (const n of ['melee', 'ranged', 'dash', 'interact', 'super']) {
        if (n === 'super' && G.mode !== 'run') continue;
        const b = L[n], on = !!this.btn[n];
        let a = 0.55;
        if (n === 'interact') a = near ? 0.6 + Math.sin(G.time * 6) * 0.25 : 0.22;
        if (n === 'dash' && p && p.dashCharges <= 0) a = 0.25;
        if (n === 'ranged' && p && p.ammo <= 0) a = 0.3;
        if (n === 'super' && p) a = p.superE >= 1 ? 0.7 + Math.sin(G.time * 8) * 0.25 : 0.25;
        ctx.globalAlpha = on ? 0.95 : a;
        circ(b.x, b.y, b.r, on ? hexA(b.col, 0.45) : 'rgba(10,6,16,0.5)', b.col, on ? 4 : 2.5);
        // anello carica munizioni / schivate
        if (p && (n === 'ranged' || n === 'dash' || n === 'super')) {
          const f = n === 'ranged' ? p.ammo / p.ammoMax : n === 'super' ? p.superE : p.dashCharges / p.dashMax;
          ctx.beginPath(); ctx.arc(b.x, b.y, b.r + 5, -Math.PI / 2, -Math.PI / 2 + TAU * f); ctx.lineWidth = 3; ctx.strokeStyle = b.col; ctx.stroke();
        }
        ctx.fillStyle = '#fff'; ctx.font = `bold ${Math.round(b.r * (n === 'melee' ? 0.34 : 0.3))}px "Trebuchet MS", sans-serif`;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(b.label, b.x, b.y);
        // indicatore mira manuale
        if (on && (n === 'melee' || n === 'ranged')) {
          const t = this.btn[n], dx = t.x - b.x, dy = t.y - b.y;
          if (Math.hypot(dx, dy) > 18 * L.s) { const an = Math.atan2(dy, dx); circ(b.x + Math.cos(an) * b.r, b.y + Math.sin(an) * b.r, 7, b.col); }
        }
      }
      ctx.globalAlpha = 1;
    }
    ctx.restore();
  },
};
