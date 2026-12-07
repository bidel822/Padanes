// Bot di bilanciamento (non caricato dal gioco). Uso: incollare in console, poi BOT.runs(n, skill)
window.BOT = {
  ctl(p, skill) {
    const c = { mx: 0, my: 0, aim: null, aimMouse: false, melee: false, meleeP: false, ranged: false, rangedP: false, dashP: false, interactP: false, startP: false };
    if (p.down) return c;
    let dx = 0, dy = 0;
    const react = Math.random() < skill;
    for (const h of G.hazards) {
      if (h.team !== 'enemy' || !react) continue;
      if (h.type === 'circle' && (!h.active || h.dur > 0.5)) { const d = dist(p, h); if (d < h.r + 34) { const a = angTo(h, p); dx += Math.cos(a) * 3; dy += Math.sin(a) * 3; } }
      if (h.type === 'line' && (!h.active || h.rot)) {
        const ca = Math.cos(h.ang), sa = Math.sin(h.ang), rx = p.x - h.x, ry = p.y - h.y, along = rx * ca + ry * sa, perp = -rx * sa + ry * ca;
        if (along > -20 && along < h.len + 20 && Math.abs(perp) < h.w / 2 + 34) { const s = perp >= 0 ? 1 : -1; dx += -sa * s * 3; dy += ca * s * 3; }
      }
      if (h.type === 'ring' && h.active) { const d = dist(p, h); if (Math.abs(d - h.r) < 90 && d > h.r && p.dashCharges > 0 && Math.abs(d - h.r) < 40) c.dashP = true; }
    }
    let threat = null;
    for (const pr of G.projs) if (pr.team === 'enemy') {
      const d = dist(pr, p); if (d > 140) continue;
      const rel = (p.x - pr.x) * pr.vx + (p.y - pr.y) * pr.vy; if (rel <= 0) continue;
      threat = pr; if (react) { const a = Math.atan2(pr.vy, pr.vx) + Math.PI / 2; dx += Math.cos(a); dy += Math.sin(a); }
    }
    let tg = null, bd = 1e9; for (const e of G.hittables()) { const d = dist(p, e); if (d < bd) { bd = d; tg = e; } }
    if (tg) {
      const d = bd; c.aim = angTo(p, tg);
      const want = tg.isBoss ? p.melee.range + tg.r - 10 : p.melee.range * 0.6 + tg.r;
      if (d > want + 15) { dx += Math.cos(c.aim) * 1.2; dy += Math.sin(c.aim) * 1.2; } else if (d < want - 25) { dx -= Math.cos(c.aim); dy -= Math.sin(c.aim); }
      if (d < p.melee.range + tg.r) c.melee = true; else if (d < 650) c.ranged = true;
    }
    // non restare incollato ai muri
    const R = G.room; if (p.x < 100) dx += 1; if (p.x > R.x1 - 100) dx -= 1; if (p.y < 100) dy += 1; if (p.y > R.y1 - 100) dy -= 1;
    let m = Math.hypot(dx, dy);
    if (m > 0) { let an = Math.atan2(dy, dx); for (const st of [0, 0.6, -0.6, 1.2, -1.2, 1.8, -1.8]) { if (!pointInObstacle(p.x + Math.cos(an + st) * 45, p.y + Math.sin(an + st) * 45, G.room.obstacles)) { an += st; break; } } dx = Math.cos(an); dy = Math.sin(an); m = 1; }
    if (m > 0) { c.mx = dx / m; c.my = dy / m; }
    if (threat && dist(threat, p) < 70 && p.dashCharges > 0 && Math.random() < skill * 0.5) c.dashP = true;
    return c;
  },
  run(skill = 0.6, maxZone = ZONES.length) {
    const origRead = Input.read.bind(Input), saved = JSON.stringify(SAVE);
    Input.read = (dev) => dev === 'bot' ? BOT.ctl(G.players.find(p => p.dev === 'bot'), skill) : origRead(dev);
    G.players = [new Player(0, 'bot')]; G.enterHub(); G.startRun(); G.pendingBoons = [];
    const log = []; const dt = 1 / 60; let died = false;
    outer: while (G.run.zone < maxZone) {
      const p = G.players[0], hp0 = p.hp, z = G.run.zone, r = G.run.room; let t = 0;
      while (!G.roomCleared || (G.room.kind === 'boss' && G.boss)) {
        if (G.menu && G.menu.type === 'boon') G.pickBoon(pick(G.menu.choices)); G.menu = null;
        G.update(dt); t += dt;
        if (G.mode === 'dying' || G.mode === 'dead' || G.players.every(q => q.down)) { died = true; log.push({ z, r, lost: Math.round(hp0), t: Math.round(t), died: true }); break outer; }
        if (t > 240) { BOT.stuck && BOT.stuck.push(G.enemies.map(e => e.type + '@' + Math.round(e.x) + ',' + Math.round(e.y) + ':' + e.state).join(' ') + ' P@' + Math.round(p.x) + ',' + Math.round(p.y) + ' waves ' + G.waveIdx + '/' + (G.waves || []).length); log.push({ z, r, timeout: true }); break outer; }
      }
      for (let i = 0; i < 200; i++) { if (G.menu && G.menu.type === 'boon') G.pickBoon(pick(G.menu.choices)); G.menu = null; G.update(dt); }
      for (const pk of G.pickups.filter(q => q.type !== 'coin')) { if (pk.type === 'antidoto') { log.push({ z, r, lost: Math.round(hp0 - p.hp), t: Math.round(t), win: true }); break outer; } G.collectReward(pk, p); if (G.menu && G.menu.type === 'boon') G.pickBoon(pick(G.menu.choices)); G.menu = null; }
      log.push({ z, r, lost: Math.round(hp0 - p.hp), hp: Math.round(p.hp), max: p.maxHp, t: Math.round(t) });
      const d = pick(G.room.doors); if (!d) break;
      G.useDoor(d); if (G.trans) { G.trans.fn(); G.trans = null; }
    }
    Input.read = origRead; Object.assign(SAVE, JSON.parse(saved)); saveGame();
    G.players = []; G.mode = 'title'; G.menu = null;
    return log;
  },
  runs(n, skill) {
    const res = [];
    for (let i = 0; i < n; i++) { const l = this.run(skill); const last = l[l.length - 1]; res.push({ end: `${last.z}/${last.r}${last.win ? ' WIN' : last.died ? ' MORTO' : ''}`, rooms: l.map(x => `${x.z}${x.r}:${x.lost}${x.t !== undefined ? '/' + x.t + 's' : ''}`).join(' ') }); }
    return res;
  },
};
