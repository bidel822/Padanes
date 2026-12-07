'use strict';
// ============================================================
//  SUPER DELLE ARMI DA MISCHIA
//  La barra si riempie colpendo i nemici in mischia; a barra piena (Q / LT / SUPER)
//  parte un attacco speciale diverso per ogni arma.
// ============================================================

// danno di base delle super (moltiplicato dai potenziamenti di mischia)
const SUPER_BASE = 15;

// colpisce un bersaglio (nemico, boss o oggetto distruttibile)
function supHit(p, e, dmg, ang, knock = 400, extra = {}) {
  if (e.prop) { G.damageProp(e.prop, dmg, ang, p); return; }
  G.damageEnemy(e, dmg, p, Object.assign({ ang, knock, superHit: true, fin: true }, extra));
}
// tutti i bersagli entro r da (x, y) non ancora in set
function supCircle(p, x, y, r, dmg, set, knock = 400, extra) {
  let n = 0;
  for (const e of G.targets()) {
    if (set && set.has(e)) continue;
    if (Math.hypot(e.x - x, e.y - y) > r + e.r * 0.5) continue;
    if (set) set.add(e);
    supHit(p, e, dmg, Math.atan2(e.y - y, e.x - x), knock, extra); n++;
  }
  return n;
}
function supFx(o) { G.superFx.push(Object.assign({ t: 0, dur: 1 }, o)); }

const SUPERS = {
  // ---------------- Badile: la terra si spacca in una fila di eruzioni ----------------
  badile: {
    name: 'SPACCATERRA', dur: 0.95,
    start(p, s) {
      s.ang = p.aim; s.n = 0; s.x0 = p.x; s.y0 = p.y;
      const pts = []; for (let i = 0; i <= 7; i++) { const d = 40 + i * 78; pts.push({ x: p.x + Math.cos(s.ang) * d + rand(-14, 14), y: p.y + Math.sin(s.ang) * d + rand(-14, 14) }); }
      s.pts = pts;
      supFx({ dur: 2.2, draw(ctx, f) { // crepa incandescente nel terreno
        const a = Math.min(1, f.t * 6) * Math.min(1, (f.dur - f.t) * 1.5), k = Math.min(1, f.t / 0.6);
        ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; ctx.lineJoin = 'round';
        for (const [w, c] of [[16, hexA('#ff6a1a', 0.35 * a)], [7, hexA('#ffcf6a', 0.9 * a)], [2.5, `rgba(255,255,230,${a})`]]) {
          ctx.strokeStyle = c; ctx.lineWidth = w; ctx.beginPath(); ctx.moveTo(s.x0, s.y0);
          const m = Math.max(1, Math.floor(pts.length * k)); for (let i = 0; i < m; i++) ctx.lineTo(pts[i].x, pts[i].y); ctx.stroke();
        }
        ctx.restore();
      } });
    },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = s.ang + Math.sin(s.t * 30) * 0.2;
      while (s.n < s.pts.length && s.t > 0.12 + s.n * 0.075) {
        const q = s.pts[s.n], last = s.n === s.pts.length - 1, r = last ? 150 : 88;
        supCircle(p, q.x, q.y, r, SUPER_BASE * p.meleeMul * (last ? 7 : 4.5), new Set(), 520);
        FXS.play('explosion', q.x, q.y, { add: false, scale: r / 85, speed: 2.4 });
        FX.burst(q.x, q.y - 10, 12, '#7a5a3a', 380, 0.8, 9, { type: 'chunk', add: false, grav: 900 });
        FX.burst(q.x, q.y - 10, 14, '#ffb04a', 420, 0.45, 4, { type: 'spark' });
        FX.ring(q.x, q.y, r, '#ffcf6a', 0.35, 7); FX.kick(last ? 22 : 9);
        if (last) { FX.shock(q.x, q.y, 900, 1.2, 0.6); FX.flash = 0.2; FX.flashColor = '#ffb04a'; }
        Sfx.play('boom'); s.n++;
      }
    },
  },
  // ---------------- Forcone: carica fulminea che infilza tutto, poi i rebbi esplodono dal suolo ----------------
  forcone: {
    name: 'CARICA DEL FORCONE', dur: 0.75,
    start(p, s) { s.ang = p.aim; s.hit = new Set(); s.path = [{ x: p.x, y: p.y }]; s.boom = false; },
    update(p, dt, s) {
      p.weaponAng = s.ang;
      if (s.t < 0.34) {
        p.vx = Math.cos(s.ang) * 1500; p.vy = Math.sin(s.ang) * 1500;
        supCircle(p, p.x, p.y, 70, SUPER_BASE * p.meleeMul * 6, s.hit, 700);
        s.path.push({ x: p.x, y: p.y }); p.afterT = (p.afterT || 0) - dt; if (p.afterT <= 0) { p.afterT = 0.02; G.afterimage(p); }
        p.slash.push({ a: s.ang, r: 150, life: 0.2, max: 0.2, fin: true, type: 'thrust', ch: true });
      } else {
        p.vx *= 0.8; p.vy *= 0.8;
        if (!s.boom && s.t > 0.42) {
          s.boom = true; const P = s.path;
          for (let i = 1; i <= 7; i++) {
            const q = P[Math.floor((P.length - 1) * i / 7)];
            G.later(i * 0.035, () => {
              supCircle(p, q.x, q.y, 72, SUPER_BASE * p.meleeMul * 3, new Set(), 300);
              FXS.play('zap', q.x, q.y, { scale: 1.1, speed: 1.6, add: true });
              FX.burst(q.x, q.y - 20, 10, '#4ee3ff', 380, 0.4, 4, { type: 'spark', ang: -Math.PI / 2, spread: 0.5 });
              supFx({ dur: 0.5, draw(ctx, f) { // rebbi che spuntano dal terreno
                const k = Math.min(1, f.t / 0.08), a = 1 - f.t / f.dur;
                ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = hexA('#b8f7ff', a); ctx.lineWidth = 4; ctx.lineCap = 'round';
                for (const dx of [-12, 0, 12]) { ctx.beginPath(); ctx.moveTo(q.x + dx, q.y); ctx.lineTo(q.x + dx * 1.3, q.y - 60 * k); ctx.stroke(); }
                ctx.restore();
              } });
              Sfx.play('hit');
            });
          }
          FX.kick(12);
        }
      }
    },
  },
  // ---------------- Falce: vortice mietitore che risucchia i nemici ----------------
  falce: {
    name: 'MIETITURA', dur: 1.7,
    start(p, s) { s.ang = p.aim; s.tick = 0; },
    update(p, dt, s, c) {
      const m = Math.hypot(c.mx, c.my) || 1;
      p.vx = c.mx / Math.max(1, m) * p.speed * 0.6; p.vy = c.my / Math.max(1, m) * p.speed * 0.6;
      s.ang += dt * 24; p.weaponAng = s.ang;
      p.slash.push({ a: s.ang, r: 205, life: 0.18, max: 0.18, fin: true, type: 'arc', ch: true });
      for (const e of G.hittables()) if (!e.isBoss) { const d = dist(e, p); if (d < 360 && d > 60) { e.x += (p.x - e.x) / d * 260 * dt; e.y += (p.y - e.y) / d * 260 * dt; } }
      s.tick -= dt;
      if (s.tick <= 0) { s.tick = 0.13; supCircle(p, p.x, p.y, 205, SUPER_BASE * p.meleeMul * 1.6, null, 60); Sfx.play('swing2'); }
      if (Math.random() < dt * 40) { const a = rand(0, TAU); FX.add({ x: p.x + Math.cos(a) * 220, y: p.y - 20 + Math.sin(a) * 150, vx: -Math.sin(a) * 300, vy: Math.cos(a) * 200, life: 0.4, size: rand(2, 4), color: '#c86bff', type: 'spark' }); }
    },
    draw(ctx, p, s) {
      ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(p.x, p.y - 10); ctx.scale(1, 0.6);
      const g = ctx.createRadialGradient(0, 0, 20, 0, 0, 220); g.addColorStop(0, 'rgba(200,107,255,0)'); g.addColorStop(0.7, 'rgba(200,107,255,0.18)'); g.addColorStop(1, 'rgba(240,200,255,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, 220, 0, TAU); ctx.fill();
      ctx.strokeStyle = 'rgba(240,200,255,0.5)'; ctx.lineWidth = 3;
      for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(0, 0, 90 + i * 50, s.ang * (1 + i * 0.3), s.ang * (1 + i * 0.3) + 2); ctx.stroke(); }
      ctx.restore();
    },
  },
  // ---------------- Mestolo: un paiolo gigante di polenta piomba dal cielo ----------------
  mestolo: {
    name: 'POLENTATA CELESTE', dur: 1.05,
    start(p, s) {
      s.x = p.x + Math.cos(p.aim) * 170; s.y = p.y + Math.sin(p.aim) * 170; s.hitDone = false;
      const R = G.room; s.x = clamp(s.x, R.x0 + 120, R.x1 - 120); s.y = clamp(s.y, R.y0 + 140, R.y1 - 100);
      supFx({ dur: 0.62, draw(ctx, f) { // ombra che si allarga e paiolo che cade
        const k = Math.min(1, f.t / 0.58);
        ctx.save(); ctx.fillStyle = `rgba(0,0,0,${0.15 + 0.35 * k})`; ctx.beginPath(); ctx.ellipse(s.x, s.y, 60 + 150 * k, (60 + 150 * k) * 0.45, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = hexA('#ffd24a', 0.4 + 0.5 * k); ctx.lineWidth = 3; ctx.setLineDash([12, 10]); ctx.lineDashOffset = -f.t * 200; ctx.beginPath(); ctx.ellipse(s.x, s.y, 240, 108, 0, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
        const y = s.y - 900 * (1 - k * k) - 60;
        ctx.translate(s.x, y);
        ell(ctx, 0, 0, 110, 70, '#3a3a40'); ell(ctx, 0, -18, 110, 34, '#55555c'); ell(ctx, 0, -18, 92, 26, '#ffd24a');
        ctx.fillStyle = 'rgba(255,240,160,0.7)'; ctx.beginPath(); ctx.ellipse(-20, -22, 30, 8, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = '#2a2a30'; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(0, -10, 120, Math.PI * 1.1, Math.PI * 1.9); ctx.stroke();
        ctx.restore();
      } });
    },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = -Math.PI / 2 + Math.min(1, s.t / 0.5) * 2;
      if (!s.hitDone && s.t >= 0.6) {
        s.hitDone = true; const D = SUPER_BASE * p.meleeMul;
        supCircle(p, s.x, s.y, 240, D * 9, new Set(), 750);
        G.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x: s.x, y: s.y, r: 230, delay: 0, dur: 4, tick: 0.5, dmg: D * 0.4, slow: 0.6, team: 'player', color: '#ffd24a', owner: p, knock: 0 }));
        for (let i = 0; i < 3; i++) G.addHazard(new Hazard({ type: 'ring', x: s.x, y: s.y, spd: 700, maxR: 460, w: 46, delay: i * 0.14, dmg: D * 2, team: 'player', color: '#fff2b0', owner: p, knock: 500 }));
        FXS.play('explosion', s.x, s.y, { add: false, scale: 2.6, speed: 1.8 }); FXS.play('splash', s.x, s.y, { add: false, scale: 2.2, speed: 1.4 });
        FX.burst(s.x, s.y - 30, 40, '#ffd24a', 600, 0.8, 9, { add: false, grav: 900 });
        FX.burst(s.x, s.y - 30, 24, '#fff2b0', 500, 0.5, 4, { type: 'spark' });
        FX.shock(s.x, s.y, 1400, 1.4, 0.7); FX.kick(28); FX.stop(0.1); FX.flash = 0.25; FX.flashColor = '#ffe27a'; Sfx.play('boom');
      }
    },
  },
  // ---------------- Motosega: raffica di scatti da un nemico all'altro ----------------
  motosega: {
    name: 'FURIA DELLA MOTOSEGA', dur: 1.7,
    start(p, s) { s.tick = 0; s.last = new Map(); },
    update(p, dt, s) {
      p.vx *= 0.85; p.vy *= 0.85; s.tick -= dt;
      p.slash.push({ a: G.time * 30, r: 100, life: 0.12, max: 0.12, fin: true, type: 'arc', ch: true }); p.weaponAng = G.time * 30;
      if (s.tick > 0) return;
      s.tick = 0.13;
      let best = null, bs = 1e9;
      for (const e of G.targets()) { const d = dist(p, e); if (d > 520) continue; const sc = d + (G.time - (s.last.get(e) ?? -9) < 0.5 ? 600 : 0); if (sc < bs) { bs = sc; best = e; } }
      if (best) {
        s.last.set(best, G.time);
        const a = angTo(p, best), d = Math.max(0, dist(p, best) - best.r - 26);
        G.afterimage(p); const x0 = p.x, y0 = p.y;
        p.x += Math.cos(a) * d; p.y += Math.sin(a) * d; p.aim = a; p.clampRoom();
        supFx({ dur: 0.25, draw(ctx, f) { const k = 1 - f.t / f.dur; ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.lineCap = 'round'; ctx.strokeStyle = hexA('#ff4a3a', 0.8 * k); ctx.lineWidth = 12 * k; ctx.beginPath(); ctx.moveTo(x0, y0 - 25); ctx.lineTo(p.x, p.y - 25); ctx.stroke(); ctx.strokeStyle = `rgba(255,230,220,${k})`; ctx.lineWidth = 3 * k; ctx.stroke(); ctx.restore(); } });
      }
      supCircle(p, p.x, p.y, 110, SUPER_BASE * p.meleeMul * 2.2, null, 160);
      FX.burst(p.x, p.y - 25, 16, pick(['#ff4a3a', '#ffb0a0', '#ffd24a']), 480, 0.3, 3, { type: 'spark' }); FX.kick(6);
      Sfx.play('saw');
    },
  },
  // ---------------- Remo: un'onda di piena del Po travolge tutto ----------------
  remo: {
    name: 'PIENA DEL PO', dur: 1.35,
    start(p, s) {
      s.ang = p.aim; s.x = p.x; s.y = p.y; s.hit = new Set();
      const W = this;
      supFx({ dur: 1.35, draw(ctx, f) { W.drawWave(ctx, s, f.t); } });
    },
    front(t) { return 40 + t * 760; },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = s.ang + Math.sin(s.t * 12) * 0.6;
      const d = this.front(s.t), w = 200 + s.t * 120, c = Math.cos(s.ang), sn = Math.sin(s.ang);
      for (const e of G.targets()) {
        if (s.hit.has(e)) { if (!e.isBoss && !e.prop && dist(e, s) < d) { e.kx += c * 900 * dt * 6; e.ky += sn * 900 * dt * 6; } continue; }
        const dx = e.x - s.x, dy = e.y - s.y, along = dx * c + dy * sn, perp = Math.abs(-dx * sn + dy * c);
        if (along < d + 20 && along > d - 90 && perp < w) { s.hit.add(e); supHit(p, e, SUPER_BASE * p.meleeMul * 8, s.ang, 1100); if (!e.isBoss && !e.prop) e.stunT = 1; }
      }
      if (Math.random() < dt * 30) { const o = rand(-w, w); FXS.play('splash', s.x + c * d - sn * o, s.y + sn * d + c * o, { add: false, scale: rand(0.6, 1.1), speed: 1.8 }); }
    },
    drawWave(ctx, s, t) {
      const d = this.front(t), w = 200 + t * 120, a = Math.min(1, (1.35 - t) * 3);
      ctx.save(); ctx.translate(s.x, s.y); ctx.rotate(s.ang); ctx.globalAlpha = a;
      const g = ctx.createLinearGradient(d - 160, 0, d + 20, 0); g.addColorStop(0, 'rgba(40,120,200,0)'); g.addColorStop(0.7, 'rgba(70,170,240,0.55)'); g.addColorStop(1, 'rgba(200,244,255,0.9)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(d - 160, -w);
      for (let i = 0; i <= 20; i++) { const y = -w + i * w / 10; ctx.lineTo(d + Math.sin(i * 1.3 + t * 18) * 10 - Math.abs(y / w) * 40, y); }
      ctx.lineTo(d - 160, w); ctx.closePath(); ctx.fill();
      ctx.fillStyle = 'rgba(255,255,255,0.85)';
      for (let i = 0; i <= 20; i++) { const y = -w + i * w / 10; ell(ctx, d + Math.sin(i * 1.3 + t * 18) * 10 - Math.abs(y / w) * 40, y, 7, 5, 'rgba(255,255,255,0.85)'); }
      ctx.restore();
    },
  },
  // ---------------- Mannaia: corona di mannaie rotanti che tornano indietro ----------------
  mannaia: {
    name: 'PIOGGIA DI MANNAIE', dur: 0.7,
    start(p, s) { s.waves = 0; },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = G.time * 20;
      while (s.waves < 2 && s.t >= s.waves * 0.25) {
        const D = SUPER_BASE * p.meleeMul;
        for (let i = 0; i < 8; i++) {
          const a = i * TAU / 8 + s.waves * TAU / 16;
          G.addProj(new Proj({ x: p.x, y: p.y, vx: Math.cos(a) * 820, vy: Math.sin(a) * 820, r: 24, dmg: D * 4.5, team: 'player', life: 2.2, kind: 'axe', color: '#ff3a4a', owner: p, z: 26, pierce: 99, boomerang: p, noWall: true, poison: D * 0.5, bleed: true }));
        }
        FX.ring(p.x, p.y - 20, 160, '#ff3a4a', 0.35, 8); FX.burst(p.x, p.y - 25, 20, '#ffb0b8', 420, 0.4, 4, { type: 'spark' }); FX.kick(10); Sfx.play('swing2');
        s.waves++;
      }
    },
  },
  // ---------------- Spino: esplosione di cagliata che invischia la stanza ----------------
  spino: {
    name: 'CAGLIATA TOTALE', dur: 1.2,
    start(p, s) {
      s.waves = 0; const D = SUPER_BASE * p.meleeMul;
      for (const e of G.hittables()) if (dist(e, p) < 420 && !e.isBoss) { e.slowT = 3.5; e.slow = 0.75; }
      G.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x: p.x, y: p.y, r: 210, delay: 0, dur: 3.5, tick: 0.5, dmg: D * 0.35, slow: 0.65, team: 'player', color: '#fff3c0', owner: p, knock: 0 }));
    },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = G.time * 28;
      p.slash.push({ a: G.time * 28, r: 90, life: 0.15, max: 0.15, fin: true, type: 'arc', ch: true });
      while (s.waves < 3 && s.t >= s.waves * 0.3) {
        const D = SUPER_BASE * p.meleeMul;
        for (let i = 0; i < 20; i++) { const a = i * TAU / 20 + s.waves * 0.16; G.addProj(new Proj({ x: p.x, y: p.y, vx: Math.cos(a) * 540, vy: Math.sin(a) * 540, r: 12, dmg: D * 1.3, team: 'player', life: 0.9, kind: 'curd', color: '#fff8e0', owner: p, z: 22, pierce: 2 })); }
        G.addHazard(new Hazard({ type: 'ring', x: p.x, y: p.y, spd: 800, maxR: 380, w: 50, delay: 0, dmg: D * 1.6, team: 'player', color: '#ffffff', owner: p, knock: 300, slow: 0.7 }));
        FX.burst(p.x, p.y - 20, 30, '#fff8e0', 500, 0.6, 6, { add: false, grav: 600 }); FX.kick(9); Sfx.play('splash');
        s.waves++;
      }
    },
  },
  // ---------------- Fisarmonica: onde di liscio che fanno ballare i nemici ----------------
  fisarmonica: {
    name: 'LISCIO TRAVOLGENTE', dur: 1.5,
    start(p, s) {
      s.waves = 0;
      for (const e of G.hittables()) if (!e.isBoss && dist(e, p) < 800) e.stunT = 2.2;
      const D = SUPER_BASE * p.meleeMul;
      for (let i = 0; i < 12; i++) { const a = i * TAU / 12; G.addProj(new Proj({ x: p.x, y: p.y, vx: Math.cos(a) * 480, vy: Math.sin(a) * 480, r: 10, dmg: D * 1.2, team: 'player', life: 1.8, kind: 'note', color: '#ff8ae0', owner: p, z: 30, homing: 5, pierce: 1 })); }
    },
    update(p, dt, s) {
      p.vx = 0; p.vy = 0; p.weaponAng = Math.sin(s.t * 10) * 0.8 - 0.4;
      while (s.waves < 4 && s.t >= s.waves * 0.3) {
        G.addHazard(new Hazard({ type: 'ring', x: p.x, y: p.y, spd: 680, maxR: 580, w: 64, delay: 0, dmg: SUPER_BASE * p.meleeMul * 2.6, team: 'player', color: s.waves % 2 ? '#ffc0f0' : '#ff6ad0', owner: p, knock: 500 }));
        FX.shock(p.x, p.y - 20, 900, 0.9, 0.5); FX.kick(8); Sfx.ctx && [523, 659, 784].forEach((f, i) => Sfx.tone(f * (1 + s.waves * 0.12), 0.25, 'triangle', 0.06, null, i * 0.05));
        s.waves++;
      }
      if (Math.random() < dt * 14) FX.text(p.x + rand(-200, 200), p.y - rand(40, 160), pick(['♪', '♫', '♬']), pick(['#ff8ae0', '#ffc0f0', '#fff']), 26);
    },
  },
};

// avvio della super (chiamato da Player.update)
function startSuper(p) {
  const id = p.melee.id, S = SUPERS[id] || SUPERS.badile, col = p.melee.glow;
  p.superE = 0; p.swing = null; p.chg = null; p.combo = 0;
  p.sup = { id: SUPERS[id] ? id : 'badile', t: 0 };
  S.start(p, p.sup);
  p.inv = Math.max(p.inv, S.dur + 0.4);
  G.superBanner = { name: S.name, col, sub: p.melee.name, t: 0 };
  FX.stop(0.12); FX.flash = 0.3; FX.flashColor = col; FX.kick(10);
  FX.ring(p.x, p.y - 20, 140, col, 0.4, 10); FX.ring(p.x, p.y - 20, 90, '#ffffff', 0.3, 4);
  FX.burst(p.x, p.y - 30, 30, col, 520, 0.5, 5, { type: 'spark' });
  Sfx.play('super');
}
