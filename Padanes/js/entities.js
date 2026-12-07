'use strict';
// ============================================================
//  ENTITÀ: giocatore, nemici, boss, proiettili, pericoli, raccoglibili
// ============================================================

const PLAYER_STYLES = [
  { color: '#c8502a', scarf: '#ffd23a', lens: '#7fffd8', lensHex: '#7fffd8', name: 'Giocatore 1' },
  { color: '#2a7a9a', scarf: '#ff5fa8', lens: '#ffb84a', lensHex: '#ffb84a', name: 'Giocatore 2' },
];

class Player {
  constructor(idx, dev) {
    this.idx = idx; this.dev = dev; this.r = 16;
    Object.assign(this, PLAYER_STYLES[idx]);
    this.x = 0; this.y = 0; this.vx = 0; this.vy = 0; this.aim = -Math.PI / 2; this.weaponAng = 0;
    this.walk = 0; this.moving = false;
    const lo = SAVE.loadout[idx] || { melee: 0, ranged: 0 };
    this.meleeIdx = lo.melee; this.rangedIdx = lo.ranged;
    this.resetRun();
  }
  get melee() { return WEAPONS.melee[this.meleeIdx]; }
  get ranged() { return WEAPONS.ranged[this.rangedIdx]; }
  resetRun() {
    this.boons = {};
    this.recalc();
    this.hp = this.maxHp; this.dashCharges = this.dashMax; this.ammo = this.ammoMax;
    this.dashT = 0; this.dashRe = 0; this.inv = 0; this.atkCd = 0; this.rangedCd = 0; this.combo = 0; this.comboT = 0;
    this.swing = null; this.slash = []; this.recoil = 0; this.flash = 0; this.down = false; this.ghost = false;
    this.reviveProg = 0; this.afterT = 0; this.ammoAcc = 0; this.lastShot = -9; this.denyT = -9; this.clock = 0; this.lunge = 0;
    this.revives = SAVE.perm.revive || 0; this.hurtFlash = 0; this.dashBuffT = 0; this.superE = 0; this.sup = null; this.holdM = 0; this.holdR = 0; this.chg = null; this.shieldT = 0; this.orbA = 0; this.orbHits = new Map(); this.beatN = 0;
  }
  boonSum(id) { const l = this.boons[id]; if (!l) return 0; const b = BOONS.find(q => q.id === id); return l.reduce((s, r) => s + b.vals[r], 0); }
  boonCount(id) { return (this.boons[id] || []).length; }
  recalc() {
    const P = SAVE.perm;
    const oldMax = this.maxHp || 0;
    this.maxHp = 100 + 15 * (P.hp || 0) + this.boonSum('maxHp');
    this.speed = 250 * (1 + 0.05 * (P.speed || 0) + this.boonSum('speed'));
    const dm = 1 + 0.08 * (P.dmg || 0);
    this.meleeMul = dm * (1 + this.boonSum('meleeDmg'));
    this.rangedMul = dm * (1 + this.boonSum('rangedDmg'));
    this.def = Math.min(0.7, 0.05 * (P.def || 0) + this.boonSum('defense'));
    this.atkSpd = 1 + this.boonSum('atkSpeed');
    this.crit = 0.05 + this.boonSum('crit');
    this.dashMax = 1 + (P.dash || 0) + this.boonCount('dashCharge');
    this.ammoMax = this.ranged.ammo + this.boonSum('ammo');
    this.reloadMul = 1 + 0.3 * this.boonCount('ammo');
    this.multishot = this.boonCount('multishot'); this.pierce = this.boonCount('pierce');
    this.lifesteal = this.boonSum('lifesteal'); this.dashBomb = this.boonSum('dashBomb'); this.burn = this.boonSum('burn');
    this.chain = this.boonSum('chain'); this.regen = this.boonSum('regen'); this.thorns = this.boonSum('thorns');
    this.execute = this.boonSum('execute'); this.firstStrike = this.boonSum('firstStrike'); this.dashStrike = this.boonSum('dashStrike');
    this.lastStand = this.boonSum('lastStand'); this.poisonCloud = this.boonSum('poisonCloud'); this.freeze = Math.min(0.7, this.boonSum('freeze'));
    const sh = this.boons.shield; this.shieldInt = sh ? Math.min(...sh.map(r => [12, 9, 6][r])) * Math.pow(0.8, sh.length - 1) : 0;
    this.curdBurst = this.boonSum('curdBurst'); this.whey = this.boonSum('whey'); this.aged = this.boonSum('aged');
    this.tempo = this.boonSum('tempo'); this.confetti = this.boonSum('confetti'); this.brindisi = this.boonSum('brindisi');
    const ob = this.boons.orbit; this.orbitN = ob ? ob.length : 0; this.orbitDmg = ob ? Math.max(...ob.map(r => [8, 12, 18][r])) : 0;
    if (oldMax && this.maxHp > oldMax) this.hp += this.maxHp - oldMax;
    if (this.hp > this.maxHp) this.hp = this.maxHp;
  }
  get alive() { return !this.down; }

  update(dt, c) {
    if (this.down) {
      // fantasma: si muove lentamente, in attesa di essere rianimato
      const m = Math.hypot(c.mx, c.my) || 1;
      this.vx = lerp(this.vx, c.mx / Math.max(1, m) * 150, 1 - Math.exp(-10 * dt));
      this.vy = lerp(this.vy, c.my / Math.max(1, m) * 150, 1 - Math.exp(-10 * dt));
      this.x += this.vx * dt; this.y += this.vy * dt;
      this.clampRoom();
      return;
    }
    this.clock += dt; this.inv = Math.max(0, this.inv - dt); this.atkCd -= dt; this.rangedCd -= dt; this.comboT -= dt;
    this.recoil = Math.max(0, this.recoil - dt * 6); this.flash = Math.max(0, this.flash - dt); this.hurtFlash = Math.max(0, this.hurtFlash - dt);
    if (this.regen && this.hp < this.maxHp) this.hp = Math.min(this.maxHp, this.hp + this.regen * dt);
    this.dashBuffT = Math.max(0, this.dashBuffT - dt);
    if (this.shieldInt && this.shieldT > 0) { this.shieldT -= dt; if (this.shieldT <= 0) { FX.ring(this.x, this.y - 20, 50, '#cfd8e0', 0.3, 4); } }
    if (this.orbitN && G.combatAllowed) {
      this.orbA += dt * 3.2;
      for (let i = 0; i < this.orbitN; i++) {
        const o = this.orbPos(i);
        for (const e of G.hittables()) {
          if (Math.hypot(e.x - o.x, e.y - 20 - o.y) > e.r + 14) continue;
          const last = this.orbHits.get(e) || -9; if (G.time - last < 0.5) continue;
          this.orbHits.set(e, G.time); G.damageEnemy(e, this.orbitDmg, this, { ang: angTo(this, e), knock: 80, noCrit: true, orbit: true });
        }
      }
    }
    // munizioni
    if (this.ammo < this.ammoMax && this.clock - this.lastShot > 0.35) {
      this.ammoAcc += dt * (this.ammoMax / 1.8) * this.reloadMul;
      while (this.ammoAcc >= 1 && this.ammo < this.ammoMax) { this.ammo++; this.ammoAcc -= 1; }
    }
    // cariche schivata
    if (this.dashCharges < this.dashMax) { this.dashRe -= dt; if (this.dashRe <= 0) { this.dashCharges++; this.dashRe = 0.55; } }
    // mira
    let mm = Math.hypot(c.mx, c.my); const ix = mm > 1 ? c.mx / mm : c.mx, iy = mm > 1 ? c.my / mm : c.my; mm = Math.min(1, mm);
    if (c.aim !== null && c.aim !== undefined) this.aim = c.aim;
    else if (c.aimMouse) { const w = G.screenToWorld(Input.mouse.x, Input.mouse.y); this.aim = Math.atan2(w.y - (this.y - 24), w.x - this.x); }
    else {
      if (mm > 0.2) this.aim = Math.atan2(iy, ix);
      // aiuto alla mira per joypad/tastiera senza mouse
      const t = G.autoAimTarget(this, this.aim);
      if (t && (c.melee || c.ranged || c.meleeP || c.rangedP)) this.aim = angTo(this, t);
    }
    // super dell'arma da mischia
    if (c.superP && !this.sup && this.superE >= 1 && G.combatAllowed && this.dashT <= 0) startSuper(this);
    if (this.sup) {
      const S = SUPERS[this.sup.id];
      S.update(this, dt, this.sup, c); this.sup.t += dt;
      if (this.sup.t >= S.dur || !G.combatAllowed) this.sup = null;
      this.x += this.vx * dt; this.y += this.vy * dt; this.moving = false;
      collideCircleObstacles(this, G.room.obstacles); this.clampRoom();
      for (let i = this.slash.length - 1; i >= 0; i--) { this.slash[i].life -= dt; if (this.slash[i].life <= 0) this.slash.splice(i, 1); }
      return;
    }
    // schivata
    if (c.dashP && this.dashCharges > 0 && this.dashT <= 0) {
      this.dashCharges--; this.dashRe = 0.55; if (this.dashStrike) this.dashBuffT = 1.2;
      this.dashT = 0.17; this.inv = Math.max(this.inv, 0.26);
      this.dashDir = mm > 0.2 ? Math.atan2(iy, ix) : this.aim;
      this.swing = null; this.chg = null; Sfx.play('dash');
      FX.burst(this.x, this.y - 10, 10, 'rgba(200,230,255,0.8)', 200, 0.35, 4, { type: 'smoke', add: false });
      FXS.play('poof', this.x, this.y, { add: false, scale: 0.7, speed: 1.6, alpha: 0.85 });
      if (this.whey) G.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x: this.x, y: this.y, r: 70, delay: 0, dur: 2.5, tick: 0.5, dmg: this.whey * this.meleeMul, team: 'player', color: '#f4ecc0', owner: this, knock: 0, slow: 0.4 }));
      if (this.dashBomb) G.addHazard(new Hazard({ type: 'circle', x: this.x, y: this.y, r: 75, delay: 0.05, dmg: this.dashBomb * this.meleeMul, team: 'player', color: '#9fe8ff', owner: this }));
    }
    if (this.dashFade > 0) this.dashFade -= dt;
    if (this.dashT > 0) {
      this.dashT -= dt;
      if (this.dashT <= 0) { this.dashFade = 0.16; this._trail = null; FX.burst(this.x, this.y - 30, 10, this.lensHex, 180, 0.35, 3, { type: 'spark' }); FX.ring(this.x, this.y - 25, 36, this.lensHex, 0.25, 3); }
      this.vx = Math.cos(this.dashDir) * 820; this.vy = Math.sin(this.dashDir) * 820;
      this.afterT -= dt;
      if (this.afterT <= 0) { this.afterT = 0.025; G.afterimage(this); }
    } else if (this.yank && this.yank.t > 0) {
      // agganciato dalla lenza: tirato verso il pescatore
      this.yank.t -= dt; const a = Math.atan2(this.yank.y - this.y, this.yank.x - this.x);
      this.vx = Math.cos(a) * 820; this.vy = Math.sin(a) * 820; this.chg = null;
      if (Math.hypot(this.yank.x - this.x, this.yank.y - this.y) < 70) this.yank.t = 0;
    } else if (this.lunge > 0) {
      this.lunge -= dt; this.vx = Math.cos(this.aim) * 620; this.vy = Math.sin(this.aim) * 620;
    } else {
      const slow = this.swing ? 0.35 : this.chg ? (this.chg.full ? 0.4 : 0.55) : 1;
      const tx = ix * this.speed * slow, ty = iy * this.speed * slow;
      const k = 1 - Math.exp(-14 * dt);
      this.vx = lerp(this.vx, tx, k); this.vy = lerp(this.vy, ty, k);
    }
    this.x += this.vx * dt; this.y += this.vy * dt;
    this.moving = Math.hypot(this.vx, this.vy) > 30;
    if (this.moving) this.walk += dt * Math.hypot(this.vx, this.vy) * 0.045;
    collideCircleObstacles(this, G.room.obstacles);
    this.clampRoom();
    // attacchi
    // tenendo premuto un attacco si carica il colpo potente (CHARGE_T secondi in tutto)
    const hm = c.melee || c.meleeP, hr = c.ranged || c.rangedP;
    this.holdM = hm ? this.holdM + dt : 0; this.holdR = hr ? this.holdR + dt : 0;
    if (!G.combatAllowed || this.dashT > 0) this.chg = null;
    else if (this.chg) this.updateCharge(dt, this.chg.kind === 'melee' ? hm : hr);
    else {
      if (c.meleeP && this.atkCd <= 0) this.startSwing();
      else if (c.rangedP && this.rangedCd <= 0 && !this.swing) this.fire();
      else if (this.holdM > CHARGE_DELAY && !this.swing) this.chg = { kind: 'melee', t: this.holdM, full: false, tick: 0 };
      else if (this.holdR > CHARGE_DELAY && !this.swing) this.chg = { kind: 'ranged', t: this.holdR, full: false, tick: 0 };
      else if (hm && this.atkCd <= 0) this.startSwing();
    }
    if (this.swing) this.updateSwing(dt);
    else this.weaponAng = lerp(this.weaponAng, this.weaponAng + angDiff(this.weaponAng, this.aim + (Math.cos(this.aim) < 0 ? 0.5 : -0.5)), 1 - Math.exp(-14 * dt));
    for (let i = this.slash.length - 1; i >= 0; i--) { this.slash[i].life -= dt; if (this.slash[i].life <= 0) this.slash.splice(i, 1); }
  }
  // carica della super: ogni colpo in mischia la riempie (meno per le armi rapidissime)
  addSuper(dmgHit) {
    if (this.sup || this.superE >= 1) return;
    const m = this.melee; this.superE = Math.min(1, this.superE + 0.05 * clamp(m.cd / 0.36, 0.35, 1.4));
    if (this.superE >= 1) { Sfx.play('charged'); FX.text(this.x, this.y - 100, 'SUPER PRONTA!', m.glow, 26, true); FX.ring(this.x, this.y - 24, 110, m.glow, 0.45, 8); FX.burst(this.x, this.y - 30, 24, m.glow, 380, 0.5, 4, { type: 'spark' }); }
  }
  chargeColor() { return this.chg && this.chg.kind === 'ranged' ? this.ranged.color : this.melee.glow; }
  updateCharge(dt, held) {
    const ch = this.chg, col = this.chargeColor();
    if (!held) { if (ch.full) { if (ch.kind === 'melee') this.chargedSwing(); else this.chargedShot(); } this.chg = null; return; }
    ch.t += dt; const k = this.chargeK();
    // scintille risucchiate verso il personaggio
    if (Math.random() < dt * (14 + k * 40)) {
      const a = rand(0, TAU), d = rand(70, 130), sp = rand(260, 360);
      FX.add({ x: this.x + Math.cos(a) * d, y: this.y - 24 + Math.sin(a) * d * 0.7, vx: -Math.cos(a) * sp, vy: -Math.sin(a) * sp * 0.7, life: d / sp, size: rand(2, 4), color: col, type: 'spark', drag: 0 });
    }
    // un ronzio che sale di tono
    ch.tick -= dt; if (ch.tick <= 0 && !ch.full) { ch.tick = 0.45 - k * 0.25; Sfx.chargeTick(k); }
    if (!ch.full && ch.t >= CHARGE_T) {
      ch.full = true; Sfx.play('charged');
      FX.ring(this.x, this.y - 24, 90, col, 0.4, 6); FX.ring(this.x, this.y - 24, 60, '#ffffff', 0.25, 3);
      FX.burst(this.x, this.y - 30, 22, col, 320, 0.45, 4, { type: 'spark' });
      FX.text(this.x, this.y - 96, 'CARICO!', col, 24, true);
    }
    if (ch.full && Math.random() < dt * 20) FX.add({ x: this.x + rand(-18, 18), y: this.y - rand(5, 50), vy: rand(-140, -80), vx: rand(-20, 20), life: rand(0.3, 0.55), size: rand(2, 4), color: col, drag: 1 });
  }
  chargeK() { return this.chg ? clamp((this.chg.t - CHARGE_DELAY) / (CHARGE_T - CHARGE_DELAY), 0, 1) : 0; }
  chargedSwing() {
    const m = this.melee, thrust = m.type === 'thrust', col = m.glow;
    const range = m.range * (thrust ? 2.4 : 1.75), dmg = m.dmg * m.finMul * 3 * this.meleeMul * this.takeDashBuff() * this.onBeat();
    const arc = thrust ? 0 : TAU, dir = Math.cos(this.aim) < 0 ? -1 : 1;
    this.swing = { t: 0, dur: thrust ? 0.26 : 0.38, fin: true, type: m.type, range, a0: this.aim - arc / 2 * dir, a1: this.aim + arc / 2 * dir, aim: this.aim, arc, hit: new Set(), dmg, knock: m.knock * 2.6, charged: true };
    if (thrust) this.lunge = 0.2;
    this.atkCd = m.cd * 2 / this.atkSpd; this.comboT = 0;
    // onda d'urto che parte dai piedi
    G.addHazard(new Hazard({ type: 'ring', x: this.x, y: this.y, spd: 1000, maxR: range * 2, w: 50, delay: 0.06, dmg: dmg * 0.45, team: 'player', color: col, owner: this, knock: 520 }));
    FX.shock(this.x, this.y - 20, range * 6, 1.1, 0.5); FX.kick(16); FX.stop(0.06); FX.flash = 0.15; FX.flashColor = col;
    FX.ring(this.x, this.y - 10, range * 1.9, col, 0.45, 10); FX.ring(this.x, this.y - 10, range * 1.2, '#ffffff', 0.3, 5);
    FX.burst(this.x, this.y - 20, 40, col, 620, 0.55, 5, { type: 'spark' });
    FX.burst(this.x, this.y, 16, '#c8b890', 260, 0.9, 16, { type: 'smoke', add: false });
    const fxn = thrust ? 'thrust_forcone' : 'spin_falce';
    FXS.play(fxn, this.x, this.y, { follow: this, ang: this.aim, oy: thrust ? 22 : 4, speed: 1.1, scale: thrust ? range * 1.3 / FXS.reach(fxn) : range * 2.3 / 208 });
    FXS.play('zap', this.x, this.y, { scale: range / 70, speed: 1.4, add: true, alpha: 0.9 });
    FX.text(this.x, this.y - 100, thrust ? 'AFFONDO CARICATO!' : 'TURBINE CARICATO!', col, 22, true);
    Sfx.play('chargeblast');
  }
  chargedShot() {
    const w = this.ranged, col = w.color, a = this.aim, buff = this.takeDashBuff() * this.onBeat();
    const dmg = w.dmg * Math.max(2, w.n) * 3.2 * this.rangedMul * buff;
    const sx = this.x + Math.cos(a) * 30, sy = this.y + Math.sin(a) * 30;
    G.addProj(new Proj({ x: sx, y: sy, vx: Math.cos(a) * 1050, vy: Math.sin(a) * 1050, r: 20, dmg, team: 'player', life: 1.3, kind: 'charged', color: col, pierce: 99, owner: this, z: 24, explode: { r: 130, dmg: dmg * 0.6 }, poison: w.poison ? w.poison * this.rangedMul * 2 : 0, charged: true }));
    this.rangedCd = w.cd * 2 / this.atkSpd; this.recoil = 1; this.lastShot = this.clock;
    this.vx -= Math.cos(a) * 380; this.vy -= Math.sin(a) * 380;
    FX.kick(13); FX.stop(0.05); FX.flash = 0.12; FX.flashColor = col;
    FX.burst(sx, sy - 22, 26, col, 520, 0.4, 5, { ang: a, spread: 0.5, type: 'spark' });
    FX.ring(sx, sy - 22, 70, col, 0.3, 6); FX.shock(sx, sy - 22, 500, 0.8, 0.35);
    FXS.play('muzzle_big', sx, sy, { ang: a, oy: 22, scale: 1.3, speed: 1.4 });
    FX.text(this.x, this.y - 100, 'COLPO CARICATO!', col, 22, true);
    Sfx.play('chargeblast');
  }
  clampRoom() {
    const R = G.room; this.x = clamp(this.x, R.x0 + this.r, R.x1 - this.r); this.y = clamp(this.y, R.y0 + this.r, R.y1 - this.r);
  }
  startSwing() {
    const m = this.melee;
    this.combo = this.comboT > 0 ? (this.combo + 1) % 3 : 0;
    const fin = this.combo === 2;
    const arc = fin ? m.finArc : m.arc;
    const dir = this.combo % 2 === 0 ? 1 : -1;
    const range = m.range * (fin ? m.finRange : 1);
    this.swing = {
      t: 0, dur: m.dur * (fin ? 1.4 : 1) / Math.sqrt(this.atkSpd), fin, type: m.type, range,
      a0: this.aim - arc / 2 * dir, a1: this.aim + arc / 2 * dir, aim: this.aim, arc, hit: new Set(),
      dmg: m.dmg * (fin ? m.finMul : 1) * this.meleeMul * this.takeDashBuff() * this.onBeat(), knock: m.knock * (fin ? 1.6 : 1),
    };
    if (fin && m.finSlam) {
      const sx = this.x + Math.cos(this.aim) * 50, sy = this.y + Math.sin(this.aim) * 50, dmg = this.swing.dmg;
      G.later(this.swing.dur * 0.7, () => {
        G.addHazard(new Hazard({ type: 'circle', x: sx, y: sy, r: m.finSlam, delay: 0, dmg, team: 'player', color: m.glow, owner: this }));
        FX.shock(sx, sy, m.finSlam * 3, 0.8, 0.4); FX.kick(9);
        FX.burst(sx, sy, 24, m.color, 420, 0.5, 5); FX.burst(sx, sy, 10, '#c8b890', 200, 0.8, 14, { type: 'smoke', add: false });
      });
    }
    // cagliata (arma Spino e potenziamento Spino Magico)
    const curds = fin ? (m.finCurds || 0) + (this.curdBurst ? 6 : 0) : 0;
    if (curds) {
      const cd = Math.max(this.curdBurst * this.meleeMul, m.finCurds ? m.dmg * 0.7 * this.meleeMul : 0);
      G.later(this.swing.dur * 0.6, () => { for (let i = 0; i < curds; i++) { const a = this.aim + i * TAU / curds; G.addProj(new Proj({ x: this.x, y: this.y, vx: Math.cos(a) * 440, vy: Math.sin(a) * 440, r: 9, dmg: cd, team: 'player', life: 0.45, kind: 'curd', color: '#fff8e0', owner: this, z: 22 })); } });
    }
    // onda sonora (Fisarmonica)
    if (fin && m.finRing) {
      const dmg = this.swing.dmg * 0.6;
      G.later(this.swing.dur * 0.6, () => { G.addHazard(new Hazard({ type: 'ring', x: this.x, y: this.y, spd: 650, maxR: m.finRing, w: 46, delay: 0, dmg, team: 'player', color: m.color, owner: this, knock: 420 })); FX.shock(this.x, this.y - 20, 600, 0.7, 0.4); Sfx.play('boom'); });
    }
    this.atkCd = m.cd * (fin ? 1.5 : 1) / this.atkSpd;
    this.comboT = this.atkCd + 0.35;
    if (fin && m.id === 'forcone') this.lunge = 0.12;
    Sfx.play(m.snd && !fin ? m.snd : fin ? 'swing2' : 'swing');
    // fendente in pixel art (pixelfx)
    const fxn = m.id === 'forcone' ? 'thrust_forcone' : (m.id === 'falce' || m.id === 'remo') ? (fin ? 'spin_falce' : 'reap_falce') : (fin ? 'cleave_badile' : 'slash_badile');
    const spin = fxn === 'spin_falce';
    FXS.play(fxn, this.x, this.y, {
      follow: this, ang: this.aim, flip: dir < 0, oy: spin ? 4 : 22, speed: fin ? 1.15 : 1.45,
      scale: spin ? range * 2.1 / 208 : range * 1.3 / FXS.reach(fxn),
    });
  }
  updateSwing(dt) {
    const s = this.swing; s.t += dt;
    const p = Math.min(1, s.t / s.dur), e = 1 - Math.pow(1 - p, 3);
    const cur = s.type === 'thrust' ? s.aim : lerp(s.a0, s.a1, e);
    const reach = s.type === 'thrust' ? s.range * (0.35 + 0.65 * Math.sin(Math.min(1, p * 1.4) * Math.PI / 2)) : s.range;
    this.weaponAng = cur;
    this.slash.push({ a: cur, r: reach, life: s.charged ? 0.32 : 0.2, max: s.charged ? 0.32 : 0.2, fin: s.fin, type: s.type, ch: !!s.charged });
    // colpi
    const targets = G.targets();
    for (const e2 of targets) {
      if (s.hit.has(e2)) continue;
      const d = dist(this, e2) ; const ea = Math.atan2(e2.y - this.y, e2.x - this.x);
      let ok = false;
      if (s.type === 'thrust') {
        const along = Math.cos(ea - s.aim) * d, perp = Math.abs(Math.sin(ea - s.aim) * d);
        ok = along > -10 && along < reach + e2.r && perp < e2.r + 16;
      } else if (d < s.range + e2.r) {
        if (d < e2.r + 20) ok = true;
        else {
          const sign = s.a1 >= s.a0 ? 1 : -1, tol = Math.asin(Math.min(1, e2.r / d)) + 0.12;
          let rel = angDiff(s.a0, ea) * sign;
          if (s.arc >= TAU - 0.01 && rel < -tol) rel += TAU;
          ok = rel >= -tol && rel <= Math.abs(s.a1 - s.a0) * e + tol;
        }
      }
      if (ok) {
        s.hit.add(e2);
        if (e2.prop) { G.damageProp(e2.prop, s.dmg, ea, this); continue; }
        G.damageEnemy(e2, s.dmg, this, { ang: ea, knock: s.knock, melee: true, fin: s.fin, charged: s.charged, poison: this.melee.bleed, bleed: !!this.melee.bleed, slow: this.melee.slowHit });
      }
    }
    if (s.t >= s.dur) this.swing = null;
  }
  fire() {
    if (this.ammo < 1) { this.lastShot = this.clock; /* finché si tiene premuto non si ricarica */ if (this.clock - this.denyT > 0.3) { this.denyT = this.clock; Sfx.play('deny'); FX.text(this.x, this.y - 70, 'Ricarica...', '#aaa', 14); } return; }
    const w = this.ranged; this.ammo--; this.lastShot = this.clock; const buff = this.takeDashBuff() * this.onBeat();
    this.rangedCd = w.cd / this.atkSpd; this.recoil = 1;
    const n = w.n + this.multishot;
    const sp = w.n > 1 ? w.spread : Math.max(w.spread, this.multishot ? 0.14 * this.multishot : 0);
    for (let i = 0; i < n; i++) {
      const a = this.aim + (n > 1 ? (i / (n - 1) - 0.5) * sp : 0) + rand(-1, 1) * (w.id === 'sparachiodi' ? 0.06 : w.id === 'doppietta' ? 0.08 : 0);
      const sx = this.x + Math.cos(this.aim) * 26, sy = this.y + Math.sin(this.aim) * 26;
      G.addProj(new Proj({ x: sx, y: sy, vx: Math.cos(a) * w.spd * rand(0.92, 1.05), vy: Math.sin(a) * w.spd * rand(0.92, 1.05), r: w.r, dmg: w.dmg * this.rangedMul * buff, team: 'player', life: w.life * (w.poison ? rand(0.8, 1.15) : 1), kind: w.kind, color: w.color, pierce: this.pierce + (w.pierce || 0), owner: this, z: 22, explode: w.explode ? { r: w.explode.r, dmg: w.explode.dmg * this.rangedMul * buff } : null, poison: w.poison ? w.poison * this.rangedMul : 0, noWall: !!w.noWall, homing: w.homing || 0 }));
    }
    FX.burst(this.x + Math.cos(this.aim) * 30, this.y - 22 + Math.sin(this.aim) * 30, 5, w.color, 260, 0.18, 3, { ang: this.aim, spread: 0.4, type: 'spark' });
    const big = w.id === 'doppietta' || w.id === 'cotechini';
    FXS.play(big ? 'muzzle_big' : 'muzzle', this.x + Math.cos(this.aim) * 28, this.y + Math.sin(this.aim) * 28, { ang: this.aim, oy: 22, scale: big ? 0.75 : 0.55, speed: big ? 1.6 : 2.2 });
    this.vx -= Math.cos(this.aim) * (w.id === 'doppietta' ? 260 : 30); this.vy -= Math.sin(this.aim) * (w.id === 'doppietta' ? 260 : 30);
    Sfx.play(w.snd);
    if (w.id === 'doppietta') FX.kick(5);
  }
  hurt(dmg, src, why) {
    if (this.down || this.inv > 0 || this.dashT > 0 || G.mode !== 'run') return false;
    if (this.shieldInt && this.shieldT <= 0) {
      this.shieldT = this.shieldInt; this.inv = 0.5;
      FX.text(this.x, this.y - 70, 'PARATO!', '#cfd8e0', 24); FX.ring(this.x, this.y - 20, 70, '#cfd8e0', 0.35, 8); FX.burst(this.x, this.y - 20, 14, '#e8f0ff', 300, 0.3, 3, { type: 'spark' }); Sfx.play('hit');
      return false;
    }
    dmg = Math.round(dmg * DIFF.dmg * (1 - this.def));
    this.hp -= dmg; this.inv = 0.75; this.hurtFlash = 0.3;
    FX.text(this.x, this.y - 60, '-' + dmg, '#ff4a4a', 26);
    FX.kick(10); FX.stop(0.07); FX.flash = 0.35; FX.flashColor = '#ff2020';
    FX.burst(this.x, this.y - 20, 12, '#ff3a3a', 260, 0.4, 4);
    Sfx.play('hurt');
    if (this.thorns && src && src.hp !== undefined && !src.dead) G.damageEnemy(src, this.thorns, this, { ang: angTo(this, src), knock: 200, noCrit: true });
    if (this.hp <= 0) {
      if (this.revives > 0) {
        this.revives--; this.hp = Math.round(this.maxHp * 0.5); this.inv = 2.5;
        FX.text(this.x, this.y - 90, 'MASCHERA DI SCORTA!', '#7fffd8', 30);
        FX.ring(this.x, this.y, 260, '#7fffd8', 0.6, 10); FX.shock(this.x, this.y, 900, 1, 0.6); Sfx.play('revive');
        for (const e of G.hittables()) if (dist(e, this) < 260) G.damageEnemy(e, 40, this, { ang: angTo(this, e), knock: 600, noCrit: true });
        G.clearEnemyShots(this, 300);
      } else {
        this.hp = 0; this.down = true; this.ghost = true; this.swing = null; this.reviveProg = 0; G.noteDown(this, src, why);
        FX.text(this.x, this.y - 80, 'CONTAGIATO!', '#9fff6a', 30);
        FX.burst(this.x, this.y - 20, 40, '#9fff6a', 300, 0.9, 6, { type: 'smoke', add: false });
      }
    }
    return true;
  }
  onBeat() {
    this.beatN++;
    if (!this.tempo || this.beatN % 4) return 1;
    FX.text(this.x + rand(-10, 10), this.y - 90, '♪ A TEMPO!', '#ff8ae0', 20); FX.ring(this.x, this.y - 20, 60, '#ff6ad0', 0.3, 5);
    return 1 + this.tempo;
  }
  takeDashBuff() { if (this.dashBuffT > 0 && this.dashStrike) { this.dashBuffT = 0; FX.text(this.x, this.y - 84, 'CARICA!', '#7fe8ff', 20); return 1 + this.dashStrike; } return 1; }
  orbPos(i) { const a = this.orbA + i * TAU / this.orbitN; return { x: this.x + Math.cos(a) * 62, y: this.y - 20 + Math.sin(a) * 44 }; }
  heal(v) { if (this.down) return; const h = Math.min(this.maxHp - this.hp, v); if (h > 0.5) { this.hp += h; FX.text(this.x, this.y - 70, '+' + Math.round(h), '#7aff7a', 22); if (h >= 5) FXS.play('heal', this.x, this.y, { follow: this, scale: 1.1 }); } }
}

// ============================================================
//  NEMICI
// ============================================================
class Enemy {
  constructor(type, x, y, lvl = 0) {
    const d = ENEMIES[type];
    this.type = type; this.def = d; this.x = x; this.y = y; this.r = d.r; this.ai = d.ai; this.look = d.look; this.flying = !!d.flying;
    const m = 1 + lvl * 0.13;
    this.maxHp = this.hp = Math.round(d.hp * m * DIFF.hp * (G.players.length > 1 ? 1.35 : 1));
    this.dmg = d.dmg * (1 + lvl * 0.08); this.spd = d.spd * (1 + lvl * 0.015);
    this.state = 'spawn'; this.st = 0.7; this.cd = rand(0.6, 1.6); this.face = 0; this.walk = rand(0, 6); this.seed = rand(0, 100);
    this.kx = 0; this.ky = 0; this.flash = 0; this.burnT = 0; this.burnDps = 0; this.vx = 0; this.vy = 0; this.squash = 0;
    this.strafe = Math.random() < 0.5 ? 1 : -1; this.orbit = rand(0, TAU); this.dead = false; this.moving = false;
  }
  update(dt) {
    this.flash = Math.max(0, this.flash - dt); this.squash *= Math.exp(-10 * dt);
    if (this.state === 'spawn') { this.st -= dt; if (this.st <= 0) this.state = 'move'; return; }
    if (this.burnT > 0) {
      this.burnT -= dt; this.hp -= this.burnDps * dt;
      if (Math.random() < 0.3) FX.add({ x: this.x + rand(-10, 10), y: this.y - rand(10, 40), vy: -60, life: 0.4, size: 4, color: this.bleeding ? pick(['#ff2a3a', '#c0101a']) : this.poisoned ? pick(['#5aff8a', '#b0ff6a']) : pick(['#ff8a2a', '#ffcf4a']) });
      if (this.hp <= 0) { G.killEnemy(this, this.burnSrc); return; }
    }
    this.cd -= dt; this.st -= dt; if (this.slowT > 0) { this.slowT -= dt; if (Math.random() < 0.15) FX.add({ x: this.x + rand(-12, 12), y: this.y - rand(10, 40), vy: 20, life: 0.5, size: 3, color: '#bfe8ff' }); }
    const t = G.nearestPlayer(this);
    const k = Math.exp(-8 * dt); this.x += this.kx * dt; this.y += this.ky * dt; this.kx *= k; this.ky *= k;
    this.windup = false; this.moving = false;
    if (this.stunT > 0) { this.stunT -= dt; this.squash = Math.sin(G.time * 18 + this.seed) * 0.18; this.face += dt * 6; if (Math.random() < dt * 3) FX.text(this.x, this.y - 60, pick(['♪', '♫']), '#ff8ae0', 18); }
    else if (t) AI[this.ai](this, dt, t);
    if (this.moving) this.walk += dt * 9;
    if (!this.flying && !this.air) { this._hitWall = false; collideCircleObstacles(this, G.room.obstacles); }
    const R = G.room; this.x = clamp(this.x, R.x0 + this.r, R.x1 - this.r); this.y = clamp(this.y, R.y0 + this.r, R.y1 - this.r);
  }
  moveTo(tx, ty, spd, dt) {
    let a = Math.atan2(ty - this.y, tx - this.x);
    // aggira gli ostacoli: se davanti c'è qualcosa, prova direzioni ruotate
    if (!this.flying && !this.air) {
      const look = this.r + 34, obs = G.room.obstacles;
      const blocked = (an) => pointInObstacle(this.x + Math.cos(an) * look, this.y + Math.sin(an) * look, obs);
      if (blocked(a)) {
        if (this.avoidT > 0) a += this.avoidSide * this.avoidAng;
        else {
          for (const step of [0.5, 0.9, 1.3, 1.8, 2.4]) {
            if (!blocked(a + step * this.strafe)) { this.avoidSide = this.strafe; this.avoidAng = step; break; }
            if (!blocked(a - step * this.strafe)) { this.avoidSide = -this.strafe; this.avoidAng = step; break; }
          }
          this.avoidT = 0.6; a += (this.avoidSide || 1) * (this.avoidAng || 1);
        }
      }
      this.avoidT = (this.avoidT || 0) - dt;
    }
    if (this.slowT > 0) spd *= 1 - this.slow;
    this.x += Math.cos(a) * spd * dt; this.y += Math.sin(a) * spd * dt; this.face = a; this.moving = true;
  }
}

const AI = {
  chaser(e, dt, t) {
    const d = dist(e, t), reach = e.r + t.r + 26;
    if (e.state === 'move') {
      e.moveTo(t.x, t.y, e.spd, dt);
      if (d < reach && e.cd <= 0) { e.state = 'wind'; e.st = 0.4; }
    } else if (e.state === 'wind') {
      e.windup = true; e.face = angTo(e, t);
      if (e.st <= 0) {
        e.state = 'recover'; e.st = 0.35; e.cd = rand(0.9, 1.3); e.striking = 0.2; e.squash = -0.2;
        e.x += Math.cos(e.face) * 14; e.y += Math.sin(e.face) * 14;
        for (const p of G.players) if (p.alive && dist(e, p) < reach + 18) p.hurt(e.dmg, e);
      }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
    e.striking = Math.max(0, (e.striking || 0) - dt);
  },
  charger(e, dt, t) {
    const d = dist(e, t);
    if (e.state === 'move') {
      if (d > 280) e.moveTo(t.x, t.y, e.spd, dt);
      else { e.face = angTo(e, t); }
      if (e.cd <= 0 && d < 420) { e.state = 'wind'; e.st = 0.6; e.cAng = angTo(e, t); G.addHazard(new Hazard({ type: 'line', x: e.x, y: e.y, ang: e.cAng, len: e.def.chargeSpd * 0.5, w: e.r * 2, delay: 0.6, dmg: 0, tele: true, follow: e })); }
    } else if (e.state === 'wind') {
      e.windup = true; e.squash = 0.12; e.face = e.cAng;
      if (e.st <= 0) { e.state = 'charge'; e.st = 0.5; e.hitSet = new Set(); e.charging = true; }
    } else if (e.state === 'charge') {
      e.x += Math.cos(e.cAng) * e.def.chargeSpd * dt; e.y += Math.sin(e.cAng) * e.def.chargeSpd * dt; e.moving = true;
      if (Math.random() < 0.5) FX.add({ x: e.x, y: e.y, vx: rand(-30, 30), vy: rand(-30, 0), life: 0.4, size: 8, type: 'smoke', color: '#a89a80', add: false });
      for (const p of G.players) if (p.alive && !e.hitSet.has(p) && dist(e, p) < e.r + p.r + 4) { e.hitSet.add(p); p.hurt(e.dmg, e); }
      if (e.st <= 0 || e._hitWall) { e.state = 'recover'; e.st = 0.7; e.cd = rand(1.4, 2.4); e.charging = false; if (e._hitWall) { FX.kick(4); e.squash = 0.3; } }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
  },
  // pescatore con la canna: tiene la distanza, lancia la lenza (che aggancia e tira verso di sé) o un pesce
  fisher(e, dt, t) {
    const d = dist(e, t);
    if (e.state === 'move') {
      const a = angTo(e, t);
      if (d > 430) e.moveTo(t.x, t.y, e.spd, dt);
      else if (d < 250) e.moveTo(e.x - Math.cos(a) * 50, e.y - Math.sin(a) * 50, e.spd, dt);
      else { e.moveTo(e.x + Math.cos(a + e.strafe * 1.57) * 50, e.y + Math.sin(a + e.strafe * 1.57) * 50, e.spd * 0.6, dt); if (Math.random() < dt * 0.4) e.strafe *= -1; }
      e.face = a;
      if (e.cd <= 0 && d < 560) { e.state = 'wind'; e.st = 0.75; e.castAng = a; e.cast = d < 480 && Math.random() < 0.6; if (e.cast) e.castHz = G.addHazard(new Hazard({ type: 'line', x: e.x, y: e.y - 30, ang: a, len: 520, w: 26, delay: 0.75, dmg: 0, tele: true, color: '#c8e8ff' })); }
    } else if (e.state === 'wind') {
      e.windup = true; e.face = e.castAng;
      if (e.st <= 0) {
        e.state = 'recover'; e.st = 0.5; e.cd = e.def.shot.cd * rand(0.85, 1.25); e.squash = -0.15;
        if (e.cast) {
          G.addHazard(new Hazard({ type: 'line', kind: 'lenza', x: e.x, y: e.y - 30, ang: e.castAng, len: 520, w: 26, delay: 0, dur: 0.15, dmg: e.dmg, color: '#e8f4ff', pull: e }));
          G.addProj(new Proj({ x: e.x, y: e.y - 8, vx: Math.cos(e.castAng) * 1300, vy: Math.sin(e.castAng) * 1300, r: 8, dmg: 0, team: 'enemy', life: 0.4, kind: 'hook', color: '#c8d8e8', z: 22, pierce: 99 }));
          Sfx.play('swing');
        } else { G.enemyShot(e.x, e.y - 30, angTo(e, t), 380, e.dmg, { kind: 'fish', color: pick(FISH_COLS), r: 11 }); Sfx.play('eshoot'); }
      }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
  },
  shooter(e, dt, t) {
    const d = dist(e, t), sh = e.def.shot;
    if (e.state === 'move') {
      const a = angTo(e, t);
      if (d > 400) e.moveTo(t.x, t.y, e.spd, dt);
      else if (d < 230) e.moveTo(e.x - Math.cos(a) * 50, e.y - Math.sin(a) * 50, e.spd, dt);
      else { e.moveTo(e.x + Math.cos(a + e.strafe * 1.57) * 50, e.y + Math.sin(a + e.strafe * 1.57) * 50, e.spd * 0.6, dt); if (Math.random() < dt * 0.4) e.strafe *= -1; }
      e.face = a;
      if (e.cd <= 0 && d < 620) { e.state = 'wind'; e.st = 0.5; }
    } else if (e.state === 'wind') {
      e.windup = true; e.face = angTo(e, t);
      if (e.st <= 0) {
        e.state = 'recover'; e.st = 0.3; e.cd = sh.cd * rand(0.85, 1.2); e.squash = -0.15;
        if (sh.lob) {
          G.lob(e.x, e.y - 30, t.x, t.y, 0.9, 50, e.dmg, sh.kind, sh.color);
        } else {
          const base = angTo(e, t);
          for (let i = 0; i < sh.n; i++) {
            const a = base + (sh.n > 1 ? (i / (sh.n - 1) - 0.5) * sh.spread : 0);
            G.enemyShot(e.x, e.y - 24, a, sh.spd, e.dmg, { kind: sh.kind, color: sh.color });
          }
        }
        Sfx.play('eshoot');
      }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
  },
  flyer(e, dt, t) {
    e.orbit += dt * 1.2 * e.strafe;
    const tx = t.x + Math.cos(e.orbit) * 210, ty = t.y + Math.sin(e.orbit) * 160;
    e.moveTo(tx + Math.sin(G.time * 5 + e.seed) * 40, ty, e.spd, dt); e.face = angTo(e, t);
    if (e.cd <= 0 && e.state === 'move') { e.state = 'wind'; e.st = 0.45; }
    if (e.state === 'wind') {
      e.windup = true;
      if (e.st <= 0) { e.state = 'move'; e.cd = e.def.shot.cd * rand(0.8, 1.3); G.enemyShot(e.x, e.y - 30, angTo({ x: e.x, y: e.y - 30 }, { x: t.x, y: t.y - 20 }), e.def.shot.spd, e.dmg, { kind: e.def.shot.kind, color: e.def.shot.color }); Sfx.play('eshoot'); }
    }
  },
  bomber(e, dt, t) {
    const d = dist(e, t);
    if (e.state === 'move') {
      e.moveTo(t.x + Math.sin(G.time * 3 + e.seed) * 30, t.y, e.spd, dt);
      if (d < e.r + t.r + 50) { e.state = 'fuse'; e.fuse = 0.85; Sfx.play('tele'); G.addHazard(new Hazard({ type: 'circle', x: e.x, y: e.y, r: 80, delay: 0.85, dmg: 0, tele: true, follow: e })); }
    } else if (e.state === 'fuse') {
      e.fuse -= dt; e.windup = true;
      if (e.fuse <= 0) {
        G.addHazard(new Hazard({ type: 'circle', kind: 'bomb', x: e.x, y: e.y, r: 80, delay: 0, dmg: e.dmg, color: e.look.kind === 'duck' ? '#ffd21a' : '#ff4f8a' }));
        e.noReward = false; G.killEnemy(e, null, true);
      }
    }
  },
  jumper(e, dt, t) {
    if (e.state === 'move') {
      e.moveTo(t.x, t.y, e.spd, dt);
      if (e.cd <= 0 && dist(e, t) < 460) {
        e.state = 'crouch'; e.st = 0.5; e.jx = t.x + t.vx * 0.3; e.jy = t.y + t.vy * 0.3;
        const R = G.room; e.jx = clamp(e.jx, R.x0 + 40, R.x1 - 40); e.jy = clamp(e.jy, R.y0 + 40, R.y1 - 40);
        G.addHazard(new Hazard({ type: 'circle', kind: 'jump', x: e.jx, y: e.jy, r: 72, delay: 1.1, dmg: e.dmg, color: '#ff8a3a' }));
      }
    } else if (e.state === 'crouch') {
      e.windup = true; e.squash = 0.25;
      if (e.st <= 0) { e.state = 'air'; e.st = 0.6; e.air = true; e.sx = e.x; e.sy = e.y; }
    } else if (e.state === 'air') {
      const p = 1 - e.st / 0.6; e.x = lerp(e.sx, e.jx, p); e.y = lerp(e.sy, e.jy, p); e.z = Math.sin(p * Math.PI) * 120;
      if (e.st <= 0) { e.air = false; e.z = 0; e.state = 'recover'; e.st = 0.6; e.cd = rand(1.6, 2.6); e.squash = -0.3; FX.kick(6); FX.burst(e.x, e.y, 14, '#bba', 220, 0.5, 6, { type: 'smoke', add: false }); }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
  },
  // gira su se stesso col decespugliatore
  spinner(e, dt, t) {
    const d = dist(e, t);
    if (e.state === 'move') {
      e.moveTo(t.x, t.y, e.spd, dt);
      if (d < 170 && e.cd <= 0) { e.state = 'wind'; e.st = 0.55; G.addHazard(new Hazard({ type: 'circle', x: e.x, y: e.y, r: 82, delay: 0.55, dmg: 0, tele: true, follow: e, color: '#9aff4a' })); Sfx.play('tele'); }
    } else if (e.state === 'wind') {
      e.windup = true; e.squash = 0.15; e.face = angTo(e, t);
    } else if (e.state === 'spin') {
      e.spinning = true; e.face += dt * 22;
      const a = angTo(e, t); e.x += Math.cos(a) * e.spd * 0.85 * dt * (e.slowT > 0 ? 1 - e.slow : 1); e.y += Math.sin(a) * e.spd * 0.85 * dt * (e.slowT > 0 ? 1 - e.slow : 1); e.moving = true;
      e.hitT = (e.hitT || 0) - dt;
      if (e.hitT <= 0) for (const p of G.players) if (p.alive && dist(e, p) < 82 + p.r * 0.3) { p.hurt(e.dmg, e); e.hitT = 0.45; }
      if (Math.random() < 0.6) FX.add({ x: e.x + rand(-60, 60), y: e.y + rand(-30, 10), vx: rand(-200, 200), vy: rand(-200, -40), life: 0.4, size: 3, color: pick(['#5aa83a', '#8ad04a']), add: false, grav: 500 });
      if (e.st <= 0) { e.spinning = false; e.state = 'recover'; e.st = 0.9; e.cd = rand(2.2, 3); }
    } else if (e.state === 'recover') { e.windup = false; if (e.st <= 0) e.state = 'move'; }
    if (e.state === 'wind' && e.st <= 0) { e.state = 'spin'; e.st = 1.5; Sfx.play('saw'); }
  },
  // mira a lungo (linea rossa) poi spara un colpo velocissimo
  sniper(e, dt, t) {
    const d = dist(e, t), sh = e.def.shot, a = angTo(e, t);
    if (e.state === 'move') {
      if (d > 620) e.moveTo(t.x, t.y, e.spd, dt);
      else if (d < 380) e.moveTo(e.x - Math.cos(a) * 60, e.y - Math.sin(a) * 60, e.spd, dt);
      else { e.moveTo(e.x + Math.cos(a + e.strafe * 1.57) * 50, e.y + Math.sin(a + e.strafe * 1.57) * 50, e.spd * 0.5, dt); if (Math.random() < dt * 0.4) e.strafe *= -1; }
      e.face = a;
      if (e.cd <= 0 && d < 950) { e.state = 'aim'; e.st = 1.05; e.aimA = angTo({ x: e.x, y: e.y - 30 }, { x: t.x, y: t.y - 20 }); e.laser = G.addHazard(new Hazard({ type: 'line', x: e.x, y: e.y - 30, ang: e.aimA, len: 1500, w: 10, delay: 1.05, dmg: 0, tele: true, color: '#ff2a2a' })); }
    } else if (e.state === 'aim') {
      e.windup = true;
      if (e.st > 0.35) e.aimA += angDiff(e.aimA, angTo({ x: e.x, y: e.y - 30 }, { x: t.x, y: t.y - 20 })) * Math.min(1, dt * 6);
      e.face = e.aimA; if (e.laser) { e.laser.x = e.x; e.laser.y = e.y - 30; e.laser.ang = e.aimA; }
      if (e.st <= 0) { e.state = 'recover'; e.st = 0.5; e.cd = sh.cd * rand(0.85, 1.2); e.squash = -0.2; e.kx -= Math.cos(e.aimA) * 160; e.ky -= Math.sin(e.aimA) * 160; G.enemyShot(e.x + Math.cos(e.aimA) * 30, e.y - 30 + Math.sin(e.aimA) * 30 - 22, e.aimA, sh.spd, e.dmg, { kind: 'bullet', color: sh.color, r: 7 }); Sfx.play('shotgun'); FX.kick(3); }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
  },
  // lento e pesante: colpo ad area telegrafato
  brute(e, dt, t) {
    const d = dist(e, t);
    if (e.state === 'move') {
      e.moveTo(t.x, t.y, e.spd, dt);
      if (d < 175 && e.cd <= 0) { e.state = 'wind'; e.st = 1.0; e.face = angTo(e, t); const fx = e.x + Math.cos(e.face) * 60, fy = e.y + Math.sin(e.face) * 60; G.addHazard(new Hazard({ type: 'circle', x: fx, y: fy, r: 95, delay: 1.0, dmg: e.dmg, color: '#ff4a4a' })); Sfx.play('tele'); }
    } else if (e.state === 'wind') {
      e.windup = true; e.squash = 0.18;
      if (e.st <= 0) { e.state = 'recover'; e.st = 1.0; e.cd = rand(2.0, 2.6); e.striking = 0.3; e.squash = -0.3; }
    } else if (e.state === 'recover') { if (e.st <= 0) e.state = 'move'; }
    e.striking = Math.max(0, (e.striking || 0) - dt);
  },
  // fluttua e lascia pozze urticanti
  trailer(e, dt, t) {
    e.orbit += dt * 0.8 * e.strafe;
    const tx = t.x + Math.cos(e.orbit) * 90, ty = t.y + Math.sin(e.orbit) * 70;
    e.moveTo(tx + Math.sin(G.time * 2 + e.seed) * 40, ty, e.spd, dt);
    e.drop = (e.drop || 0) - dt;
    if (e.drop <= 0) { e.drop = 0.75; G.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x: e.x, y: e.y, r: 42, delay: 0.35, dur: 3.2, tick: 0.6, dmg: Math.round(e.dmg * 0.6), color: '#c86aff' })); }
    if (e.cd <= 0 && dist(e, t) < e.r + t.r + 6) { t.hurt(e.dmg, e); e.cd = 1.0; }
  },
  swarm(e, dt, t) {
    const a = angTo(e, t) + Math.sin(G.time * 6 + e.seed) * 0.7;
    e.x += Math.cos(a) * e.spd * dt; e.y += Math.sin(a) * e.spd * dt; e.face = a; e.moving = true;
    if (e.cd <= 0 && dist(e, t) < e.r + t.r + 4) { if (t.hurt(e.dmg, e)) { } e.cd = 0.9; e.kx = -Math.cos(a) * 350; e.ky = -Math.sin(a) * 350; }
  },
};

// ============================================================
//  BOSS
// ============================================================
class Boss {
  constructor(id, x, y) {
    const info = BOSS_INFO[id];
    this.id = id; this.isBoss = true; this.x = x; this.y = y; this.r = info.r; this.name = info.name; this.title = info.title;
    this.maxHp = this.hp = Math.round(info.hp * DIFF.bossHp * (G.players.length > 1 ? 1.6 : 1));
    this.phase = 1; this.act = null; this.next = 2.0; this.face = Math.PI / 2; this.walk = 0; this.flash = 0; this.kx = 0; this.ky = 0;
    this.burnT = 0; this.burnDps = 0; this.dead = false; this.spin = 0; this.speech = null; this.last = null; this.squash = 0;
    this.state = 'boss'; this.spd = 90;
    BRAINS[id].init && BRAINS[id].init(this);
    this.say(pick(BOSS_LINES[id]));
  }
  say(txt) { this.speech = { txt, t: 2.4 }; }
  update(dt) {
    this.flash = Math.max(0, this.flash - dt);
    if (this.speech) { this.speech.t -= dt; if (this.speech.t <= 0) this.speech = null; }
    if (this.burnT > 0) { this.burnT -= dt; this.hp -= this.burnDps * dt; if (Math.random() < 0.3) FX.add({ x: this.x + rand(-20, 20), y: this.y - rand(10, 60), vy: -60, life: 0.4, size: 5, color: '#ff8a2a' }); }
    if (this.hp <= 0) { G.killBoss(this); return; }
    const br = BRAINS[this.id];
    const thresholds = ['sindaco', 'verro', 'liscio'].includes(this.id) ? [0.66, 0.33] : [0.5];
    if (this.phase - 1 < thresholds.length && this.hp < this.maxHp * thresholds[this.phase - 1]) {
      this.phase++; this.say(pick(BOSS_LINES[this.id])); FX.kick(14); FX.shock(this.x, this.y - 30, 1400, 1.4, 0.9); FX.ring(this.x, this.y - 30, 300, '#ff3a3a', 0.6, 12);
      Sfx.play('whistle'); this.next = 0.6;
      for (const p of G.players) if (p.alive && dist(p, this) < 220) { const a = angTo(this, p); p.vx += Math.cos(a) * 900; p.vy += Math.sin(a) * 900; }
    }
    const k = Math.exp(-8 * dt); this.x += this.kx * dt; this.y += this.ky * dt; this.kx *= k; this.ky *= k;
    this.moving = false; this.windup = false;
    const tgt = G.nearestPlayer(this);
    if (!tgt) return;
    this.tgt = tgt;
    if (this.act) {
      const a = this.act; a.t += dt;
      a.step(this, dt, a, tgt);
      if (a.t >= a.dur) { this.act = null; this.next = (a.rest ?? 0.9) * (this.phase > 1 ? 0.65 : 1) * (this.phase > 2 ? 0.8 : 1); }
    } else {
      (br.move || bossChase)(this, dt, tgt);
      this.next -= dt;
      if (this.next <= 0) {
        const list = br.attacks.filter(q => q.name !== this.last && (!q.phase || this.phase >= q.phase));
        const atk = pick(list); this.last = atk.name;
        this.act = { t: 0, k: 0, dur: atk.dur(this), step: atk.step, rest: atk.rest, name: atk.name };
        if (Math.random() < 0.35) this.say(pick(BOSS_LINES[this.id]));
      }
    }
    if (this.moving) this.walk += dt * 7;
    if (!this.noCollide) collideCircleObstacles(this, G.room.obstacles, { ignoreWater: this.id === 'polpo' });
    const R = G.room; this.x = clamp(this.x, R.x0 + this.r, R.x1 - this.r); this.y = clamp(this.y, R.y0 + this.r, R.y1 - this.r);
    // contatto
    for (const p of G.players) if (p.alive && dist(this, p) < this.r * 0.8 + p.r * 0.5) { if (p.hurt(this.contact || 8, this)) { const a = angTo(this, p); p.vx += Math.cos(a) * 500; p.vy += Math.sin(a) * 500; } }
  }
}
function bossChase(b, dt, t, keep = 140) {
  const d = dist(b, t); b.face = angTo(b, t);
  if (d > keep) { b.x += Math.cos(b.face) * b.spd * dt; b.y += Math.sin(b.face) * b.spd * dt; b.moving = true; }
}
// helper per sequenze all'interno di un attacco
function every(a, start, interval, count, fn, key = 'k') {
  a[key] = a[key] || 0;
  while (a[key] < count && a.t >= start + a[key] * interval) { const k = a[key]++; fn(k); }
}
function summon(b, types, n) {
  for (let i = 0; i < n; i++) {
    const a = rand(0, TAU), d = rand(120, 260);
    const R = G.room;
    const x = clamp(b.x + Math.cos(a) * d, R.x0 + 60, R.x1 - 60), y = clamp(b.y + Math.sin(a) * d, R.y0 + 60, R.y1 - 60);
    G.spawnEnemy(pick(types), x, y);
  }
}
function radial(x, y, n, spd, dmg, off, opt) { for (let i = 0; i < n; i++) G.enemyShot(x, y, off + i * TAU / n, spd, dmg, opt); }
function spread(x, y, base, n, sp, spd, dmg, opt) { for (let i = 0; i < n; i++) G.enemyShot(x, y, base + (n > 1 ? (i / (n - 1) - 0.5) * sp : 0), spd, dmg, opt); }
function hz(o) { return G.addHazard(new Hazard(o)); }

// attacco "carica" riutilizzabile
function chargeStep(n, wind, run, spd, dmg) {
  return (b, dt, a, t) => {
    const cyc = wind + run, i = Math.floor(a.t / cyc), pt = a.t - i * cyc;
    if (i >= n) return;
    if (a.ci !== i) { a.ci = i; a.ang = angTo(b, t); a.hit = new Set(); hz({ type: 'line', x: b.x, y: b.y, ang: a.ang, len: spd * run, w: b.r * 2, delay: wind, dmg: 0, tele: true }); Sfx.play('tele'); }
    if (pt < wind) { b.windup = true; b.face = a.ang; b.squash = 0.1; }
    else {
      b._hitWall = false;
      b.x += Math.cos(a.ang) * spd * dt; b.y += Math.sin(a.ang) * spd * dt; b.moving = true; b.walk += dt * 12;
      if (Math.random() < 0.6) FX.add({ x: b.x, y: b.y, vx: rand(-40, 40), vy: rand(-40, 0), life: 0.5, size: 12, type: 'smoke', color: '#aa9a88', add: false });
      for (const p of G.players) if (p.alive && !a.hit.has(p) && dist(b, p) < b.r + p.r + 6) { a.hit.add(p); p.hurt(dmg, b); }
    }
  };
}

const BRAINS = {
  poliziotto: {
    init(b) { b.spd = 100; b.contact = 8; },
    attacks: [
      { name: 'raffica', dur: b => b.phase > 1 ? 2.2 : 1.8, step(b, dt, a, t) { b.face = angTo(b, t); every(a, 0.5, b.phase > 1 ? 0.4 : 0.45, b.phase > 1 ? 4 : 3, () => { spread(b.x, b.y - 50, angTo(b, t), b.phase > 1 ? 5 : 3, 0.6, 360, 9, { kind: 'bullet', color: '#5ab0ff' }); Sfx.play('shoot'); }); if (a.t < 0.4) b.windup = true; } },
      { name: 'carica', dur: b => (b.phase > 1 ? 3 : 2) * 1.1, step: (b, dt, a, t) => chargeStep(b.phase > 1 ? 3 : 2, 0.8, 0.5, 900, 14)(b, dt, a, t) },
      { name: 'fischietto', dur: () => 1.4, step(b, dt, a) { b.windup = a.t < 0.5; every(a, 0.5, 1, 1, () => { Sfx.play('whistle'); b.say('FIIIIII!'); summon(b, ['cane'], G.players.length > 1 ? 3 : 2); radial(b.x, b.y - 40, 12, 260, 8, rand(0, 1), { kind: 'bullet', color: '#ff4a4a' }); }); } },
      { name: 'manganello', dur: () => 1.5, step(b, dt, a, t) {
        if (a.t < 0.55) { bossChase(b, dt, t, 110); }
        every(a, 0.55, 1, 1, () => { hz({ type: 'circle', x: b.x + Math.cos(b.face) * 40, y: b.y + Math.sin(b.face) * 40, r: 115, delay: 0.65, dmg: 16, color: '#5ab0ff' }); });
        if (a.t > 0.55 && a.t < 1) b.windup = true;
        if (b.phase > 1) every(a, 1.05, 1, 1, () => hz({ type: 'ring', x: b.x, y: b.y, spd: 420, maxR: 520, w: 30, dmg: 12, color: '#5ab0ff' }), 'k2');
      } },
      { name: 'spirale', phase: 2, dur: () => 2.6, step(b, dt, a) { b.windup = true; every(a, 0.2, 0.09, 26, k => { for (const s of [0, Math.PI]) G.enemyShot(b.x, b.y - 40, k * 0.33 + s, 330, 9, { kind: 'bullet', color: k % 2 ? '#ff4a4a' : '#5ab0ff' }); }); } },
    ],
  },
  umarell: {
    init(b) { b.spd = 60; b.contact = 10; },
    move(b, dt, t) { const d = dist(b, t); b.face = angTo(b, t); if (d > 260) { b.x += Math.cos(b.face) * b.spd * dt; b.y += Math.sin(b.face) * b.spd * dt; b.moving = true; } },
    attacks: [
      { name: 'mattoni', dur: b => b.phase > 1 ? 2.2 : 1.8, step(b, dt, a, t) { b.windup = a.t < 0.3; every(a, 0.3, 0.16, b.phase > 1 ? 9 : 6, k => { const tg = pick(G.players.filter(p => p.alive)) || t; G.lob(b.x, b.y - 60, tg.x + (k ? rand(-140, 140) : 0), tg.y + (k ? rand(-120, 120) : 0), 0.95, 48, 12, 'brick', '#d0603a'); }); } },
      { name: 'betoniera', dur: b => b.phase > 1 ? 2.4 : 1.6, step(b, dt, a, t) { every(a, 0.2, 0.8, b.phase > 1 ? 2 : 1, () => {
        const R = G.room, left = Math.random() < 0.5, y = clamp(t.y, R.y0 + 60, R.y1 - 60);
        const x0 = left ? R.x0 + 30 : R.x1 - 30, ang = left ? 0 : Math.PI;
        hz({ type: 'line', x: x0, y, ang, len: R.x1 - R.x0, w: 86, delay: 0.8, dmg: 0, tele: true });
        G.later(0.8, () => G.addProj(new Proj({ x: x0, y, vx: Math.cos(ang) * 520, vy: 0, r: 40, dmg: 22, team: 'enemy', life: 4, kind: 'mixer', color: '#d0d0c0', noWall: true, pierce: 99 })));
        b.say('Mettici più cemento!');
      }); } },
      { name: 'commento', dur: () => 2.0, step(b, dt, a) { b.windup = a.t < 0.4; every(a, 0.4, 0.45, b.phase > 1 ? 4 : 3, k => { radial(b.x, b.y - 60, b.phase > 1 ? 15 : 11, 220, 8, k * 0.2, { kind: 'word', color: '#fff4d0' }); Sfx.play('eshoot'); }); if (a.t < 0.1 && !b.speech) b.say(pick(BOSS_LINES.umarell)); } },
      { name: 'bastone', dur: () => 1.6, step(b, dt, a) { b.windup = a.t < 0.6; every(a, 0.6, 0.45, b.phase > 1 ? 2 : 1, () => { hz({ type: 'ring', x: b.x, y: b.y, spd: 380, maxR: 600, w: 34, dmg: 14, color: '#ffb347' }); FX.kick(8); Sfx.play('boom'); }); } },
      { name: 'cantiere', dur: () => 1.2, step(b, dt, a) { every(a, 0.4, 1, 1, () => { b.say('Ehi voi, al lavoro!'); summon(b, ['muratore'], 1); summon(b, ['piccione'], b.phase > 1 ? 5 : 3); }); } },
    ],
  },
  giostra: {
    init(b) {
      b.spd = 0; b.contact = 9; b.spinSpd = 1.2;
      b.kids = [{ color: '#3ac0ff', shirt: '#ffd23a' }, { color: '#ff5fa8', shirt: '#7aff7a' }, { color: '#ffd23a', shirt: '#ff8a3a' }].map(k => ({ ...k, alive: true, hurt: 0 }));
    },
    kidPos(b, i) { const a = b.spin + i * TAU / 3; return { x: b.x + Math.cos(a) * b.r * 0.68, y: b.y + Math.sin(a) * b.r * 0.68 * 0.62 - 40 }; },
    move(b, dt, t) { b.spin += dt * b.spinSpd; b.face = angTo(b, t); },
    attacks: [
      { name: 'spirale', dur: () => 3.0, step(b, dt, a) { b.spin += dt * 1.5; every(a, 0.3, 0.12, 22, () => { for (let i = 0; i < 3; i++) { const p = BRAINS.giostra.kidPos(b, i); G.enemyShot(p.x, p.y, b.spin + i * TAU / 3 + Math.PI / 2, 250, 9, { kind: 'candy', color: ['#ff5fa8', '#7aff7a', '#ffd23a'][i] }); } }); } },
      { name: 'caramelle', dur: () => 2.0, step(b, dt, a, t) { b.spin += dt; every(a, 0.3, 0.5, 3, () => { for (let i = 0; i < 3; i++) { const p = BRAINS.giostra.kidPos(b, i); spread(p.x, p.y, angTo(p, t), 3, 0.35, 360, 10, { kind: 'candy', color: '#ff5fa8' }); } Sfx.play('eshoot'); }); } },
      { name: 'rotola', dur: b => (b.phase > 1 ? 3 : 2) * 1.25, step(b, dt, a, t) { b.spin += dt * 8; chargeStep(b.phase > 1 ? 3 : 2, 0.85, 0.55, 720, 14)(b, dt, a, t); } },
      { name: 'scendono', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Venite a giocare!'); summon(b, ['bimbo'], 3); summon(b, ['palloncino'], b.phase > 1 ? 3 : 2); }); } },
      { name: 'onda', phase: 2, dur: () => 1.8, step(b, dt, a) { b.spin += dt * 5; every(a, 0.4, 0.5, 3, () => hz({ type: 'ring', x: b.x, y: b.y, spd: 360, maxR: 700, w: 30, dmg: 13, color: '#ff5fa8' })); } },
    ],
  },
  guardiaforesta: {
    init(b) { b.spd = 100; b.contact = 12; },
    move(b, dt, t) { const d = dist(b, t), a = angTo(b, t); b.face = a; const s = d > 360 ? 1 : d < 220 ? -1 : 0; const side = Math.sin(G.time * 0.7) > 0 ? 1 : -1; b.x += (Math.cos(a) * s + Math.cos(a + 1.57) * side * 0.6) * b.spd * dt; b.y += (Math.sin(a) * s + Math.sin(a + 1.57) * side * 0.6) * b.spd * dt; b.moving = true; },
    attacks: [
      { name: 'fucile', dur: b => b.phase > 1 ? 3.6 : 2.7, step(b, dt, a, t) {
        const n = b.phase > 1 ? 4 : 3, cyc = 0.9, i = Math.floor(a.t / cyc);
        if (i < n && a.ci !== i) { a.ci = i; a.ang = angTo({ x: b.x, y: b.y - 50 }, t); a.h = hz({ type: 'line', x: b.x, y: b.y - 50, ang: a.ang, len: 1500, w: 18, delay: 0.7, dmg: 0, tele: true, color: '#ff2a2a' }); a.fired = false; }
        if (a.h && a.t - (a.ci * cyc) < 0.45) { a.ang = lerp(a.ang, a.ang + angDiff(a.ang, angTo({ x: b.x, y: b.y - 50 }, t)), 0.08); a.h.ang = a.ang; a.h.x = b.x; a.h.y = b.y - 50; }
        b.face = a.ang; b.windup = true;
        if (i < n && !a.fired && a.t - a.ci * cyc >= 0.7) { a.fired = true; G.enemyShot(b.x + Math.cos(a.ang) * 50, b.y - 50 + Math.sin(a.ang) * 50, a.ang, 1500, 20, { kind: 'bullet', color: '#ffe14a', r: 8 }); Sfx.play('shotgun'); FX.kick(6); }
      } },
      { name: 'trappole', dur: () => 1.6, step(b, dt, a) { every(a, 0.3, 0.12, 8, () => { const p = pick(G.players.filter(q => q.alive)); if (p) hz({ type: 'circle', x: p.x + rand(-160, 160), y: p.y + rand(-120, 120), r: 55, delay: 1.0, dmg: 15, color: '#c8a04a', kind: 'trap' }); }); } },
      { name: 'nutrie', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Andate, piccole!'); summon(b, ['nutria'], 3); if (b.phase > 1) summon(b, ['zanzara'], 2); }); } },
      { name: 'ascia', dur: () => 1.8, step(b, dt, a, t) { b.windup = a.t < 0.4; every(a, 0.4, 0.5, b.phase > 1 ? 2 : 1, k => { const an = angTo(b, t) + (k ? 0.5 : 0); G.addProj(new Proj({ x: b.x, y: b.y - 40, vx: Math.cos(an) * 700, vy: Math.sin(an) * 700, r: 18, dmg: 16, team: 'enemy', life: 3, kind: 'axe', color: '#ccd', boomerang: b, pierce: 99, noWall: true })); }); } },
      { name: 'pigne', phase: 2, dur: () => 2.2, step(b, dt, a) { const R = G.room; every(a, 0.2, 0.08, 22, () => hz({ type: 'circle', x: rand(R.x0 + 60, R.x1 - 60), y: rand(R.y0 + 60, R.y1 - 60), r: 50, delay: 0.9, dmg: 12, color: '#a07a3a', kind: 'cone' })); } },
    ],
  },
  pescatorone: {
    init(b) { b.spd = 95; b.contact = 12; },
    move(b, dt, t) { const d = dist(b, t), a = angTo(b, t); b.face = a; const s = d > 380 ? 1 : d < 230 ? -1 : 0; const side = Math.sin(G.time * 0.6) > 0 ? 1 : -1; b.x += (Math.cos(a) * s + Math.cos(a + 1.57) * side * 0.5) * b.spd * dt; b.y += (Math.sin(a) * s + Math.sin(a + 1.57) * side * 0.5) * b.spd * dt; },
    attacks: [
      // raffiche di pesci lanciati a ventaglio
      { name: 'pescata', dur: b => b.phase > 1 ? 2.4 : 2.0, step(b, dt, a, t) { b.face = angTo(b, t); b.windup = a.t < 0.35; every(a, 0.35, 0.45, b.phase > 1 ? 4 : 3, () => { spread(b.x, b.y - 60, angTo(b, t), b.phase > 1 ? 7 : 5, 0.9, 400, 11, { kind: 'fish', color: pick(FISH_COLS), r: 12 }); Sfx.play('eshoot'); }); } },
      // carpe giganti lanciate a parabola che all'impatto si sparpagliano in pesciolini
      { name: 'carpa', dur: () => 2.2, step(b, dt, a, t) { b.windup = a.t < 0.3; every(a, 0.3, 0.4, b.phase > 1 ? 5 : 3, k => {
        const p = pick(G.players.filter(q => q.alive)) || t, tx = p.x + (k ? rand(-150, 150) : 0), ty = p.y + (k ? rand(-110, 110) : 0);
        G.lob(b.x, b.y - 90, tx, ty, 0.95, 75, 17, 'carp', '#e8a040');
        G.later(0.95, () => { radial(tx, ty - 20, 6, 260, 8, rand(0, 1), { kind: 'fish', color: pick(FISH_COLS), r: 10 }); FXS.play('splash', tx, ty, { add: false, scale: 1.1, speed: 1.6 }); Sfx.play('splash'); });
        Sfx.play('swing');
      }); } },
      // lancia la lenza: chi viene agganciato è tirato verso di lui
      { name: 'lenza', dur: b => b.phase > 1 ? 3.0 : 2.2, step(b, dt, a, t) {
        const n = b.phase > 1 ? 3 : 2, cyc = 1.0, i = Math.floor(a.t / cyc);
        if (i < n && a.ci !== i) { a.ci = i; a.ang = angTo({ x: b.x, y: b.y - 40 }, t); a.h = hz({ type: 'line', x: b.x, y: b.y - 40, ang: a.ang, len: 820, w: 34, delay: 0.7, dmg: 0, tele: true, color: '#c8e8ff' }); a.fired = false; }
        if (a.h && a.t - a.ci * cyc < 0.4) { a.ang = lerp(a.ang, a.ang + angDiff(a.ang, angTo({ x: b.x, y: b.y - 40 }, t)), 0.08); a.h.ang = a.ang; a.h.x = b.x; a.h.y = b.y - 40; }
        b.face = a.ang; b.windup = !a.fired;
        if (i < n && !a.fired && a.t - a.ci * cyc >= 0.7) {
          a.fired = true;
          hz({ type: 'line', kind: 'lenza', x: b.x, y: b.y - 40, ang: a.ang, len: 820, w: 34, delay: 0, dur: 0.15, dmg: 15, color: '#e8f4ff', pull: b });
          G.addProj(new Proj({ x: b.x, y: b.y - 18, vx: Math.cos(a.ang) * 1800, vy: Math.sin(a.ang) * 1800, r: 10, dmg: 0, team: 'enemy', life: 0.45, kind: 'hook', color: '#c8d8e8', z: 22, pierce: 99 }));
          Sfx.play('swing2'); FX.kick(4);
        }
      } },
      // chiama i compagni di pesca
      { name: 'esche', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Ragazzi, qui abboccano!'); summon(b, ['pescatore'], b.phase > 1 ? 3 : 2); summon(b, ['nutria'], 2); }); } },
      // pioggia di pesci dal cielo
      { name: 'pioggia', phase: 2, dur: () => 2.4, step(b, dt, a) { if (a.t < 0.05) b.say('Piovono pesci!'); const R = G.room; every(a, 0.2, 0.09, 22, () => { const p = pick(G.players.filter(q => q.alive)); const x = p && Math.random() < 0.5 ? p.x + rand(-120, 120) : rand(R.x0 + 60, R.x1 - 60), y = p && Math.random() < 0.5 ? p.y + rand(-90, 90) : rand(R.y0 + 60, R.y1 - 60); hz({ type: 'circle', kind: 'fishrain', x, y, r: 48, delay: 0.95, dmg: 12, color: '#7ab8e8' }); }); } },
      // mulinello: gira su se stesso spargendo pesci a spirale
      { name: 'mulinello', phase: 2, dur: () => 2.6, step(b, dt, a) { b.windup = true; every(a, 0.2, 0.1, 22, k => { for (let s = 0; s < 3; s++) G.enemyShot(b.x, b.y - 50, k * 0.38 + s * TAU / 3, 300, 9, { kind: 'fish', color: pick(FISH_COLS), r: 10 }); }); } },
    ],
  },
  cassiera: {
    init(b) { b.spd = 115; b.contact = 12; },
    move(b, dt, t) { bossChase(b, dt, t, 220); },
    attacks: [
      { name: 'scanner', dur: () => 2.2, step(b, dt, a) { b.windup = true; every(a, 0.1, 0.7, 2, k => { for (let i = 0; i < 4; i++) hz({ type: 'line', x: b.x, y: b.y - 20, ang: i * Math.PI / 2 + (k ? Math.PI / 4 : 0) + (b.phase > 1 ? 0.2 : 0), len: 1400, w: 40, delay: 0.85, dmg: 17, color: '#ff2a2a', laser: true }); Sfx.play('laser'); }); if (a.t < 0.1) b.say('Bip! Bip! Bip!'); } },
      { name: 'prodotti', dur: () => 2.0, step(b, dt, a, t) { b.face = angTo(b, t); every(a, 0.3, 0.45, 4, () => { spread(b.x, b.y - 50, angTo(b, t), b.phase > 1 ? 9 : 7, 1.0, 380, 10, { kind: pick(['can', 'bottle', 'tomato']), color: '#ff4040' }); Sfx.play('eshoot'); }); } },
      { name: 'carrelli', dur: b => b.phase > 1 ? 2.6 : 2.0, step(b, dt, a, t) { every(a, 0.2, 0.5, b.phase > 1 ? 4 : 3, () => {
        const R = G.room, left = Math.random() < 0.5, p = pick(G.players.filter(q => q.alive)) || t, y = clamp(p.y + rand(-60, 60), R.y0 + 50, R.y1 - 50);
        const x0 = left ? R.x0 + 30 : R.x1 - 30, ang = left ? 0 : Math.PI;
        hz({ type: 'line', x: x0, y, ang, len: R.x1 - R.x0, w: 60, delay: 0.8, dmg: 0, tele: true });
        G.later(0.8, () => G.addProj(new Proj({ x: x0, y, vx: Math.cos(ang) * 800, vy: 0, r: 26, dmg: 16, team: 'enemy', life: 3, kind: 'cartp', color: '#ccc', noWall: true, pierce: 99 })));
      }); } },
      { name: 'offerta', dur: () => 2.2, step(b, dt, a) { b.windup = a.t < 0.5; if (a.t < 0.05) b.say('OFFERTA SPECIALE!'); every(a, 0.5, 0.4, 4, k => { radial(b.x, b.y - 40, 20, 260, 9, k * 0.16, { kind: 'coupon', color: '#ffe14a' }); Sfx.play('coin'); }); } },
      { name: 'clienti', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Prossimo cliente!'); summon(b, ['carrello'], 2); summon(b, ['commesso'], 1); }); } },
    ],
  },
  polpo: {
    init(b) { b.spd = 80; b.contact = 14; b.noCollide = false; },
    move(b, dt, t) {
      const P = G.room.pool; if (!P) return bossChase(b, dt, t);
      const tx = clamp(t.x, P.x + 60, P.x + P.w - 60), ty = clamp(t.y, P.y + 50, P.y + P.h - 50);
      if (Math.hypot(tx - b.x, ty - b.y) > 10) { const a = Math.atan2(ty - b.y, tx - b.x); b.x += Math.cos(a) * b.spd * dt; b.y += Math.sin(a) * b.spd * dt; }
      b.face = angTo(b, t);
    },
    attacks: [
      { name: 'tentacoli', dur: () => 1.8, step(b, dt, a, t) { every(a, 0.2, 0.22, b.phase > 1 ? 6 : 4, k => { const p = pick(G.players.filter(q => q.alive)) || t; const an = angTo(b, p) + (k ? rand(-0.5, 0.5) : 0); hz({ type: 'line', x: b.x, y: b.y, ang: an, len: 680, w: 56, delay: 0.85, dmg: 18, color: '#e0503a', kind: 'tentacle' }); }); } },
      { name: 'onda', dur: () => 2.0, step(b, dt, a) { if (a.t < 0.05) Sfx.play('splash'); every(a, 0.3, 0.5, b.phase > 1 ? 4 : 3, () => { hz({ type: 'ring', x: b.x, y: b.y, spd: 340, maxR: 900, w: 36, dmg: 13, color: '#3ad0ff' }); Sfx.play('splash'); }); } },
      { name: 'inchiostro', dur: () => 1.6, step(b, dt, a, t) { every(a, 0.2, 0.2, b.phase > 1 ? 7 : 5, k => { const p = pick(G.players.filter(q => q.alive)) || t; const tx = p.x + (k ? rand(-200, 200) : 0), ty = p.y + (k ? rand(-160, 160) : 0); G.lob(b.x, b.y - 60, tx, ty, 0.9, 0, 0, 'ink', '#222'); G.later(0.9, () => hz({ type: 'circle', x: tx, y: ty, r: 70, delay: 0, dur: 4.5, tick: 0.6, dmg: 7, color: '#2a1a3a', kind: 'ink' })); }); } },
      { name: 'fischio', dur: () => 1.3, step(b, dt, a) { every(a, 0.3, 1, 1, () => { Sfx.play('whistle'); b.say('FIIIIII! Fuori dall\'acqua!'); summon(b, ['nuotatore'], 2); summon(b, ['papera'], b.phase > 1 ? 3 : 2); }); } },
      { name: 'spruzzo', dur: () => 2.8, step(b, dt, a) { every(a, 0.2, 0.08, 32, k => { for (let s = 0; s < (b.phase > 1 ? 3 : 2); s++) G.enemyShot(b.x, b.y - 30, k * 0.27 + s * TAU / (b.phase > 1 ? 3 : 2), 300, 9, { kind: 'drop', color: '#7ae8ff' }); }); } },
    ],
  },
  casaro: {
    init(b) { b.spd = 95; b.contact = 13; },
    move(b, dt, t) { bossChase(b, dt, t, 190); },
    attacks: [
      { name: 'forme', dur: b => b.phase > 1 ? 2.8 : 2.2, step(b, dt, a, t) { if (a.t < 0.05) b.say('Attenti alle forme!'); every(a, 0.2, 0.55, b.phase > 1 ? 4 : 3, k => {
        const R = G.room, horiz = k % 2 === 0, p = pick(G.players.filter(q => q.alive)) || t;
        if (horiz) { const left = Math.random() < 0.5, y = clamp(p.y + rand(-50, 50), R.y0 + 50, R.y1 - 50), x0 = left ? R.x0 + 30 : R.x1 - 30, ang = left ? 0 : Math.PI;
          hz({ type: 'line', x: x0, y, ang, len: R.x1 - R.x0, w: 66, delay: 0.8, dmg: 0, tele: true, color: '#ffd86a' });
          G.later(0.8, () => G.addProj(new Proj({ x: x0, y, vx: Math.cos(ang) * 760, vy: 0, r: 32, dmg: 17, team: 'enemy', life: 3, kind: 'wheelp', color: '#ffd86a', noWall: true, pierce: 99 }))); }
        else { const top = Math.random() < 0.5, x = clamp(p.x + rand(-50, 50), R.x0 + 50, R.x1 - 50), y0 = top ? R.y0 + 30 : R.y1 - 30, ang = top ? Math.PI / 2 : -Math.PI / 2;
          hz({ type: 'line', x, y: y0, ang, len: R.y1 - R.y0, w: 66, delay: 0.8, dmg: 0, tele: true, color: '#ffd86a' });
          G.later(0.8, () => G.addProj(new Proj({ x, y: y0, vx: 0, vy: Math.sin(ang) * 700, r: 32, dmg: 17, team: 'enemy', life: 3, kind: 'wheelp', color: '#ffd86a', noWall: true, pierce: 99 }))); }
      }); } },
      { name: 'spino', dur: () => 2.0, step(b, dt, a) { b.windup = a.t < 0.5; if (a.t < 0.05) b.say('Spino, spino, spino!'); every(a, 0.5, 0.4, b.phase > 1 ? 4 : 3, k => { radial(b.x, b.y - 50, b.phase > 1 ? 16 : 12, 270, 9, k * 0.2, { kind: 'curd', color: '#fff8e0' }); hz({ type: 'ring', x: b.x, y: b.y, spd: 380, maxR: 520, w: 28, dmg: 11, color: '#ffe9a0' }); Sfx.play('eshoot'); }); } },
      { name: 'siero', dur: () => 1.6, step(b, dt, a, t) { every(a, 0.2, 0.18, b.phase > 1 ? 8 : 5, k => { const p = pick(G.players.filter(q => q.alive)) || t; const tx = p.x + (k ? rand(-200, 200) : 0), ty = p.y + (k ? rand(-150, 150) : 0); G.lob(b.x, b.y - 60, tx, ty, 0.85, 0, 0, 'curd', '#fff8e0'); G.later(0.85, () => hz({ type: 'circle', kind: 'puddle', x: tx, y: ty, r: 68, delay: 0, dur: 4, tick: 0.6, dmg: 7, color: '#e8e0a0' })); }); } },
      { name: 'carica', dur: b => (b.phase > 1 ? 3 : 2) * 1.2, step: (b, dt, a, t) => chargeStep(b.phase > 1 ? 3 : 2, 0.75, 0.5, 880, 16)(b, dt, a, t) },
      { name: 'garzoni', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Garzoni, al lavoro!'); summon(b, ['garzone'], 2); summon(b, ['moscone'], b.phase > 1 ? 5 : 3); }); } },
      { name: 'grattugia', phase: 2, dur: () => 3.8, step(b, dt, a) {
        if (!a.beams) { a.beams = []; for (let i = 0; i < 2; i++) a.beams.push(hz({ type: 'line', x: b.x, y: b.y - 30, ang: i * Math.PI, len: 1400, w: 34, delay: 1.0, dur: 2.8, tick: 0.5, dmg: 13, color: '#ffe14a', rot: 0.8, laser: true })); b.say('Grattugiato fresco!'); Sfx.play('laser'); }
        b.windup = true; for (const h of a.beams) { h.x = b.x; h.y = b.y - 30; }
      } },
    ],
  },
  liscio: {
    init(b) { b.spd = 110; b.contact = 13; },
    move(b, dt, t) { const d = dist(b, t), a = angTo(b, t); b.face = a; const s = d > 320 ? 1 : d < 200 ? -1 : 0; b.x += (Math.cos(a) * s + Math.cos(a + 1.57) * 0.7) * b.spd * dt; b.y += (Math.sin(a) * s + Math.sin(a + 1.57) * 0.7) * b.spd * dt; b.moving = true; },
    attacks: [
      { name: 'note', dur: () => 2.8, step(b, dt, a) { b.windup = true; if (a.t < 0.05) b.say('Maestro, musica!'); const arms = b.phase > 2 ? 5 : b.phase > 1 ? 4 : 3; every(a, 0.2, 0.1, 26, k => { for (let s = 0; s < arms; s++) G.enemyShot(b.x, b.y - 50, k * 0.25 + s * TAU / arms, 270, 10, { kind: 'note', color: ['#ff8ae0', '#8ad8ff', '#ffe14a'][s % 3] }); }); } },
      { name: 'mazurka', dur: () => 2.2, step(b, dt, a) { b.windup = a.t < 0.4; if (a.t < 0.05) b.say('E una mazurka!'); every(a, 0.4, 0.42, b.phase > 1 ? 4 : 3, () => { hz({ type: 'ring', x: b.x, y: b.y, spd: 400, maxR: 700, w: 30, dmg: 12, color: '#ff6ad0' }); Sfx.play('boom'); }); } },
      { name: 'valzer', dur: b => (b.phase > 1 ? 4 : 3) * 0.95, step(b, dt, a, t) { b.spin = (b.spin || 0) + dt * 12; chargeStep(b.phase > 1 ? 4 : 3, 0.55, 0.4, 950, 15)(b, dt, a, t); } },
      { name: 'faretti', dur: () => 2.4, step(b, dt, a, t) { if (a.t < 0.05) b.say('Luci sulla pista!'); every(a, 0.2, 0.3, b.phase > 1 ? 7 : 5, () => { for (const p of G.players.filter(q => q.alive)) hz({ type: 'circle', x: p.x + p.vx * 0.3, y: p.y + p.vy * 0.3, r: 70, delay: 0.75, dmg: 14, color: pick(['#ff6ad0', '#8ad8ff', '#ffe14a']) }); }); } },
      { name: 'coristi', dur: () => 1.2, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Tutti in pista!'); summon(b, ['ballerini'], 2); summon(b, ['fisarmonica'], 1); }); } },
      { name: 'discoteca', phase: 2, dur: () => 4.0, step(b, dt, a) {
        if (!a.beams) { a.beams = []; const n = b.phase > 2 ? 4 : 3; for (let i = 0; i < n; i++) a.beams.push(hz({ type: 'line', x: b.x, y: b.y - 30, ang: i * TAU / n, len: 1500, w: 32, delay: 1.0, dur: 3.0, tick: 0.5, dmg: 13, color: ['#ff6ad0', '#8ad8ff', '#ffe14a', '#7aff7a'][i], rot: b.phase > 2 ? -0.95 : -0.7, laser: true })); b.say('Che serata, gente!'); Sfx.play('laser'); }
        b.windup = true; for (const h of a.beams) { h.x = b.x; h.y = b.y - 30; }
      } },
      { name: 'gran finale', phase: 3, dur: () => 2.4, step(b, dt, a) { b.windup = true; if (a.t < 0.05) b.say('GRAN FINALE!'); every(a, 0.3, 0.35, 6, k => radial(b.x, b.y - 50, 22, 240 + k * 15, 10, k * 0.14, { kind: 'note', color: k % 2 ? '#ff8ae0' : '#8ad8ff' })); } },
    ],
  },
  verro: {
    init(b) { b.spd = 95; b.contact = 16; },
    move(b, dt, t) { bossChase(b, dt, t, 130); },
    attacks: [
      { name: 'carica', dur: b => (b.phase > 1 ? 3 : 2) * 1.2, step: (b, dt, a, t) => chargeStep(b.phase > 1 ? 3 : 2, 0.7, 0.5, 980, 18)(b, dt, a, t) },
      { name: 'fango', dur: b => b.phase > 1 ? 2.2 : 1.8, step(b, dt, a, t) { b.windup = a.t < 0.3; every(a, 0.3, 0.16, b.phase > 1 ? 9 : 6, k => { const p = pick(G.players.filter(q => q.alive)) || t; const tx = p.x + (k ? rand(-220, 220) : 0), ty = p.y + (k ? rand(-160, 160) : 0); G.lob(b.x, b.y - 60, tx, ty, 0.9, 0, 0, 'mud', '#6a4a2a'); G.later(0.9, () => hz({ type: 'circle', kind: 'puddle', x: tx, y: ty, r: 70, delay: 0, dur: 4.0, tick: 0.6, dmg: 7, color: '#7a5a2a' })); }); } },
      { name: 'grugnito', dur: () => 2.0, step(b, dt, a) { b.windup = a.t < 0.6; if (a.t < 0.05) b.say('GRUUUUNF!'); every(a, 0.6, 0.45, b.phase > 2 ? 3 : 2, k => { hz({ type: 'ring', x: b.x, y: b.y, spd: 400, maxR: 750, w: 34, dmg: 13, color: '#9fff6a' }); radial(b.x, b.y - 50, b.phase > 1 ? 18 : 12, 250, 9, k * 0.18, { kind: 'spore', color: '#9fff6a' }); FX.kick(10); Sfx.play('boom'); }); } },
      { name: 'porcellini', dur: () => 1.3, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Venite, piccoli miei!'); summon(b, ['porcellino'], b.phase > 1 ? 4 : 3); }); } },
      { name: 'panciata', dur: b => b.phase > 2 ? 2.7 : 1.4, step(b, dt, a, t) {
        const n = b.phase > 2 ? 2 : 1, cyc = 1.3, i = Math.floor(a.t / cyc), pt = a.t - i * cyc;
        if (i >= n) return;
        if (a.ci !== i) { a.ci = i; a.sx = b.x; a.sy = b.y; const R = G.room; a.tx = clamp(t.x, R.x0 + 70, R.x1 - 70); a.ty = clamp(t.y, R.y0 + 70, R.y1 - 70); hz({ type: 'circle', x: a.tx, y: a.ty, r: 160, delay: 0.95, dmg: 24, color: '#ff8aa0' }); }
        if (pt < 0.25) b.windup = true;
        else if (pt < 0.95) { const p = (pt - 0.25) / 0.7; b.x = lerp(a.sx, a.tx, p); b.y = lerp(a.sy, a.ty, p); b.z = Math.sin(p * Math.PI) * 190; b.noCollide = true; }
        else if (!a['l' + i]) { a['l' + i] = true; b.z = 0; b.noCollide = false; hz({ type: 'ring', x: b.x, y: b.y, spd: 430, maxR: 600, w: 30, dmg: 12, color: '#c8ff5a' }); FX.kick(16); }
      } },
      { name: 'nube', phase: 2, dur: () => 2.0, step(b, dt, a) { if (a.t < 0.05) b.say('Respirate a pieni polmoni!'); const R = G.room; every(a, 0.2, 0.12, b.phase > 2 ? 12 : 9, () => hz({ type: 'circle', kind: 'puddle', x: rand(R.x0 + 80, R.x1 - 80), y: rand(R.y0 + 80, R.y1 - 80), r: 85, delay: 1.0, dur: 3.0, tick: 0.5, dmg: 8, color: '#7aff4a' })); } },
      { name: 'furia', phase: 3, dur: () => 2.6, step(b, dt, a) { b.windup = true; if (a.t < 0.05) b.say('OINK OINK OIIIINK!'); every(a, 0.2, 0.07, 34, k => { for (let s = 0; s < 4; s++) G.enemyShot(b.x, b.y - 50, k * 0.21 + s * TAU / 4, 300, 9, { kind: 'spore', color: k % 2 ? '#9fff6a' : '#ff8aa0' }); }); } },
    ],
  },
  sindaco: {
    init(b) { b.spd = 105; b.contact = 14; },
    move(b, dt, t) { bossChase(b, dt, t, 200); },
    attacks: [
      { name: 'timbro', dur: b => b.phase > 2 ? 2.6 : 1.6, step(b, dt, a, t) {
        const n = b.phase > 2 ? 2 : 1, cyc = 1.3, i = Math.floor(a.t / cyc), pt = a.t - i * cyc;
        if (i >= n) return;
        if (a.ci !== i) { a.ci = i; a.sx = b.x; a.sy = b.y; const R = G.room; a.tx = clamp(t.x, R.x0 + 60, R.x1 - 60); a.ty = clamp(t.y, R.y0 + 60, R.y1 - 60); hz({ type: 'circle', x: a.tx, y: a.ty, r: 150, delay: 0.9, dmg: 22, color: '#ff3a3a', kind: 'stamp' }); b.say('TIMBRATO!'); }
        if (pt < 0.2) b.windup = true;
        else if (pt < 0.9) { const p = (pt - 0.2) / 0.7; b.x = lerp(a.sx, a.tx, p); b.y = lerp(a.sy, a.ty, p); b.z = Math.sin(p * Math.PI) * 160; b.noCollide = true; }
        else if (!a['l' + i]) { a['l' + i] = true; b.z = 0; b.noCollide = false; hz({ type: 'ring', x: b.x, y: b.y, spd: 420, maxR: 650, w: 30, dmg: 12, color: '#ffd54a' }); }
      } },
      { name: 'ordinanza', dur: () => 3.0, step(b, dt, a) { b.windup = true; if (a.t < 0.05) b.say('Ordinanza sindacale!'); const arms = b.phase > 2 ? 5 : b.phase > 1 ? 4 : 3; every(a, 0.2, 0.09, 30, k => { for (let s = 0; s < arms; s++) { G.enemyShot(b.x, b.y - 50, k * 0.22 + s * TAU / arms, 280, 10, { kind: 'paper', color: '#f4efe0' }); if (b.phase > 2) G.enemyShot(b.x, b.y - 50, -k * 0.22 + s * TAU / arms, 220, 10, { kind: 'paper', color: '#ffd0d0' }); } }); } },
      { name: 'fascia', dur: () => 4.0, step(b, dt, a) {
        if (!a.beams) { a.beams = []; const n = b.phase > 1 ? 3 : 2; for (let i = 0; i < n; i++) a.beams.push(hz({ type: 'line', x: b.x, y: b.y - 30, ang: i * TAU / n, len: 1500, w: 36, delay: 1.0, dur: 3.0, tick: 0.5, dmg: 15, color: ['#1a9a4a', '#f4f4f4', '#d81a2a'][i % 3], rot: b.phase > 2 ? 0.95 : 0.7, laser: true })); b.say('Per il bene del paese!'); Sfx.play('laser'); }
        b.windup = true; for (const h of a.beams) { h.x = b.x; h.y = b.y - 30; }
      } },
      { name: 'consiglio', dur: () => 1.3, step(b, dt, a) { every(a, 0.3, 1, 1, () => { b.say('Convoco la giunta!'); summon(b, ['impiegato'], 2); summon(b, b.phase > 1 ? ['vigile', 'scartoffia'] : ['scartoffia'], b.phase > 1 ? 3 : 4); }); } },
      { name: 'raffica', dur: () => 2.0, step(b, dt, a, t) { b.face = angTo(b, t); every(a, 0.3, 0.16, 10, () => { spread(b.x, b.y - 50, angTo(b, t), 3, 0.5, 520, 11, { kind: 'stamp', color: '#ff3a3a' }); Sfx.play('eshoot'); }); } },
      { name: 'emergenza', phase: 3, dur: () => 2.5, step(b, dt, a) { b.windup = true; if (a.t < 0.05) b.say('STATO DI EMERGENZA!'); every(a, 0.3, 0.4, 6, k => { radial(b.x, b.y - 50, 24, 230 + k * 15, 10, k * 0.13, { kind: 'stamp', color: '#ff6a3a' }); }); } },
    ],
  },
};

// ============================================================
//  PROIETTILI
// ============================================================
class Proj {
  constructor(o) {
    Object.assign(this, { r: 6, dmg: 10, life: 2, kind: 'bullet', color: '#fff', pierce: 0, z: 22, t: 0 }, o);
    this.hit = new Set(); this.trail = []; this.dead = false;
  }
  update(dt) {
    this.t += dt; this.life -= dt;
    if (this.boomerang) {
      if (this.t > 0.55) { const a = angTo(this, this.boomerang); const sp = 750; this.vx = lerp(this.vx, Math.cos(a) * sp, 0.1); this.vy = lerp(this.vy, Math.sin(a) * sp, 0.1); if (dist(this, this.boomerang) < 40 && this.t > 0.8) this.dead = true; }
      else { this.vx *= Math.exp(-1.5 * dt); this.vy *= Math.exp(-1.5 * dt); }
      if (this.boomerang.dead) this.dead = true;
    }
    if (this.homing && this.team === 'player') {
      let best = null, bd = 480; for (const e of G.hittables()) { if (this.hit.has(e)) continue; const d = dist(this, e); if (d < bd) { bd = d; best = e; } }
      if (best) { const sp = Math.hypot(this.vx, this.vy), cur = Math.atan2(this.vy, this.vx), want = angTo(this, best), na = cur + clamp(angDiff(cur, want), -this.homing * dt, this.homing * dt); this.vx = Math.cos(na) * sp; this.vy = Math.sin(na) * sp; }
    }
    this.x += this.vx * dt; this.y += this.vy * dt;
    this.trail.push({ x: this.x, y: this.y - this.z }); if (this.trail.length > (this.charged ? 16 : 10)) this.trail.shift();
    if (this.charged && Math.random() < dt * 60) FX.add({ x: this.x + rand(-8, 8), y: this.y - this.z + rand(-8, 8), vx: rand(-60, 60) - this.vx * 0.1, vy: rand(-60, 60) - this.vy * 0.1, life: rand(0.25, 0.45), size: rand(2, 5), color: this.color, type: 'spark' });
    if (this.life <= 0) this.dead = true;
    const R = G.room;
    if (this.team === 'player') for (const b of G.breakables()) {
      if (this.hit.has(b) || dist(this, b) > this.r + b.r) continue;
      this.hit.add(b); G.damageProp(b.prop, this.dmg, Math.atan2(this.vy, this.vx), this.owner);
      if (this.explode && !this.charged) { this.dead = true; return; }
      if (this.pierce-- <= 0) { this.dead = true; FX.burst(this.x, this.y - this.z, 5, this.color, 160, 0.25, 3, { type: 'spark' }); return; }
    }
    if (!this.noWall) {
      if (this.x < R.x0 || this.x > R.x1 || this.y < R.y0 - 20 || this.y > R.y1 || pointInObstacle(this.x, this.y, R.obstacles, true)) {
        this.dead = true; FX.burst(this.x, this.y - this.z, 5, this.color, 160, 0.25, 3, { type: 'spark' });
      }
    } else if (this.x < R.x0 - 200 || this.x > R.x1 + 200) this.dead = true;
    if (this.dead) return;
    if (this.team === 'player') {
      for (const e of G.hittables()) {
        if (this.hit.has(e)) continue;
        if (dist(this, e) < this.r + e.r) {
          this.hit.add(e);
          G.damageEnemy(e, this.dmg, this.owner, { ang: Math.atan2(this.vy, this.vx), knock: this.kind === 'pellet' || this.kind === 'acidp' ? 60 : 140, ranged: true, poison: this.poison });
          FX.burst(this.x, this.y - this.z, 6, this.color, 200, 0.25, 3, { type: 'spark' });
          if (this.pierce-- <= 0) { this.dead = true; return; }
        }
      }
    } else {
      for (const p of G.players) {
        if (!p.alive || this.hit.has(p)) continue;
        if (dist(p, this) < this.r + p.r * 0.55) {
          this.hit.add(p);
          if (p.hurt(this.dmg, null, { proj: this.kind }) && this.pierce <= 0) { this.dead = true; return; }
        }
      }
    }
  }
}

// ============================================================
//  PERICOLI TELEGRAFATI (cerchi, linee, anelli, raggi)
// ============================================================
class Hazard {
  constructor(o) {
    Object.assign(this, { type: 'circle', delay: 0.8, dur: 0.12, dmg: 10, team: 'enemy', color: '#ff3a3a', t: 0, r: 60, w: 40, len: 400, ang: 0 }, o);
    this.hit = new Map(); this.dead = false; this.fired = false;
  }
  get active() { return this.t >= this.delay; }
  update(dt) {
    this.t += dt;
    if (this.follow && !this.active) { if (this.follow.dead) { this.dead = true; return; } this.x = this.follow.x; this.y = this.follow.y; if (this.type === 'line' && this.follow.cAng !== undefined) this.ang = this.follow.cAng; }
    if (this.rot && this.active) this.ang += this.rot * dt;
    if (this.type === 'ring' && this.active) this.r = (this.t - this.delay) * this.spd;
    if (this.active && !this.fired) {
      this.fired = true;
      if (!this.tele) {
        if (this.type === 'circle') {
          FX.ring(this.x, this.y, this.r, this.color, 0.35, 8);
          if (this.kind !== 'ink' && this.kind !== 'puddle') { FXS.play((G.room && G.room.zone && G.room.zone.id === 'piscina') || this.kind === 'fishrain' ? 'splash' : 'explosion', this.x, this.y, { add: false, scale: Math.max(0.45, this.r / 95), speed: 2.2 }); FX.shock(this.x, this.y, this.r * 3.2, this.team === 'player' ? 0.35 : 0.7, 0.45); FX.burst(this.x, this.y, 18, this.color, this.r * 4, 0.45, 5); FX.burst(this.x, this.y, 8, '#8a7a6a', 140, 0.7, 14, { type: 'smoke', add: false }); FX.kick(this.team === 'player' ? 3 : 7); Sfx.play('boom'); }
        } else if (this.type === 'line' && !this.rot) {
          const n = 14; for (let i = 0; i < n; i++) { const d = this.len * i / n; FX.burst(this.x + Math.cos(this.ang) * d, this.y + Math.sin(this.ang) * d, 2, this.color, 160, 0.35, 5); }
          FX.kick(5); Sfx.play(this.laser ? 'laser' : 'boom');
        }
      }
    }
    if (this.active && !this.tele && this.dmg > 0) {
      const targets = this.team === 'player' ? G.targets() : G.players.filter(p => p.alive);
      for (const tg of targets) {
        const last = this.hit.get(tg);
        if (last !== undefined && (!this.tick || this.t - last < this.tick)) continue;
        if (this.touches(tg)) {
          this.hit.set(tg, this.t);
          if (this.team === 'player' && tg.prop) G.damageProp(tg.prop, this.dmg, angTo(this, tg), this.owner);
          else if (this.team === 'player') G.damageEnemy(tg, this.dmg, this.owner, { ang: angTo(this, tg), knock: this.knock ?? 260, noCrit: true, slow: this.slow });
          else if (tg.hurt(this.dmg, null, { haz: this.kind }) && this.pull && !this.pull.dead) { tg.yank = { x: this.pull.x, y: this.pull.y, t: 0.32 }; FX.text(tg.x, tg.y - 80, 'AGGANCIATO!', '#c8e8ff', 20); }
        }
      }
    }
    const life = this.type === 'ring' ? this.delay + this.maxR / this.spd : this.delay + this.dur + 0.25;
    if (this.t >= life) this.dead = true;
  }
  touches(p) {
    if (this.type === 'circle') return dist(this, p) < this.r + p.r * 0.3;
    if (this.type === 'ring') { const d = dist(this, p); return Math.abs(d - this.r) < this.w / 2 + p.r * 0.3; }
    if (this.type === 'line') {
      if (this.t > this.delay + this.dur) return false;
      const dx = p.x - this.x, dy = p.y - this.y, c = Math.cos(this.ang), s = Math.sin(this.ang);
      const along = dx * c + dy * s, perp = Math.abs(-dx * s + dy * c);
      return along > -p.r * 0.5 && along < this.len + p.r * 0.5 && perp < this.w / 2 + p.r * 0.35;
    }
    return false;
  }
}

// ============================================================
//  RACCOGLIBILI
// ============================================================
class Pickup {
  constructor(type, x, y, val = 1) {
    this.type = type; this.x = x; this.y = y; this.val = val; this.t = 0; this.dead = false;
    this.vx = rand(-160, 160); this.vy = rand(-160, 160); this.r = type === 'coin' ? 8 : type === 'cura' ? 11 : 26;
  }
  update(dt) {
    this.t += dt;
    const k = Math.exp(-5 * dt); this.vx *= k; this.vy *= k; this.x += this.vx * dt; this.y += this.vy * dt;
    if (this.type === 'coin') {
      let best = null, bd = 1e9;
      for (const p of G.players) if (p.alive) { const d = dist(p, this); if (d < bd) { bd = d; best = p; } }
      if (best && (bd < 170 || G.roomCleared) && this.t > 0.4) { const a = angTo(this, best), s = G.roomCleared ? 900 : 520; this.x += Math.cos(a) * s * dt; this.y += Math.sin(a) * s * dt; }
      if (best && bd < best.r + 10) { this.dead = true; G.addBesi(this.val); Sfx.play('coin'); FXS.play('besi', this.x, this.y, { scale: 0.45, speed: 1.5 }); FX.burst(this.x, this.y - 10, 4, '#ffd23a', 120, 0.3, 3); }
    } else if (this.type === 'cura') {
      // piccola cura: va verso il giocatore più ferito vicino
      let best = null, bd = 1e9;
      for (const p of G.players) if (p.alive && p.hp < p.maxHp) { const d = dist(p, this); if (d < bd) { bd = d; best = p; } }
      if (best && bd < 150 && this.t > 0.4) { const a = angTo(this, best); this.x += Math.cos(a) * 420 * dt; this.y += Math.sin(a) * 420 * dt; }
      if (best && bd < best.r + this.r) { this.dead = true; best.heal(this.val); Sfx.play('heal'); FX.burst(this.x, this.y - 10, 8, '#ff7a8a', 160, 0.4, 3); }
    } else {
      for (const p of G.players) if (p.alive && dist(p, this) < p.r + this.r) { G.collectReward(this, p); break; }
    }
  }
}
