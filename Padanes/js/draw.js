'use strict';
// ============================================================
//  GRAFICA PROCEDURALE: personaggi, nemici, boss, oggetti, pavimenti
// ============================================================
let _flash = 0;
const INK = '#140b16';
function C(c) { return _flash > 0 ? '#ffffff' : c; }
function stroke(ctx, w = 2.5) { ctx.lineWidth = w; ctx.strokeStyle = INK; ctx.stroke(); }
function ell(ctx, x, y, rx, ry, fill, rot = 0, noOutline) { ctx.beginPath(); ctx.ellipse(x, y, Math.max(0.1, rx), Math.max(0.1, ry), rot, 0, TAU); ctx.fillStyle = C(fill); ctx.fill(); if (!noOutline) stroke(ctx); }
function rr(ctx, x, y, w, h, r, fill, noOutline) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fillStyle = C(fill); ctx.fill(); if (!noOutline) stroke(ctx); }
function line(ctx, x1, y1, x2, y2, col, w) { ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.lineCap = 'round'; ctx.lineWidth = w + 3; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = w; ctx.strokeStyle = C(col); ctx.stroke(); }
// pesce (proiettili e pioggia del Pescatorone): s = scala, ang = direzione, wig = colpo di coda
function drawFish(ctx, x, y, s, ang, col, wig = 0) {
  ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(s, s * (Math.cos(ang) < 0 ? -1 : 1));
  ctx.fillStyle = shade(col, -0.25); ctx.beginPath(); ctx.moveTo(-9, 0); ctx.lineTo(-17, -6 + wig * 4); ctx.lineTo(-17, 6 + wig * 4); ctx.closePath(); ctx.fill();
  ctx.beginPath(); ctx.ellipse(0, 0, 11, 5.5, 0, 0, TAU); ctx.fillStyle = col; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = '#1a1420'; ctx.stroke();
  ctx.fillStyle = 'rgba(255,255,255,0.75)'; ctx.beginPath(); ctx.ellipse(1, 2, 7, 1.8, 0, 0, TAU); ctx.fill();
  ctx.fillStyle = shade(col, -0.35); ctx.beginPath(); ctx.moveTo(-3, -5); ctx.lineTo(3, -9); ctx.lineTo(4, -5); ctx.closePath(); ctx.fill();
  ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(6, -1.5, 2, 0, TAU); ctx.fill(); ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(6.5, -1.5, 1, 0, TAU); ctx.fill();
  ctx.restore();
}
function glowDot(ctx, x, y, r, col) {
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const g = ctx.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, col); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, r, 0, TAU); ctx.fill(); ctx.restore();
}
function shadow(ctx, x, y, r, a = 0.45) { ctx.save(); ctx.fillStyle = `rgba(0,0,0,${a})`; ctx.beginPath(); ctx.ellipse(x, y, r * 1.1, r * 0.45, 0, 0, TAU); ctx.fill(); ctx.restore(); }

// ---------- Umanoide generico (zombi e giocatori) ----------
function drawHumanoid(ctx, o) {
  const L = o.look, s = (o.r / 18) * (L.big ? 1.05 : 1) * (L.small ? 0.95 : 1);
  if (o.type && SPR.has(o.type)) {
    shadow(ctx, o.x, o.y, o.r);
    const anim = o.windup ? 'windup' : o.striking ? 'strike' : 'walk';
    const f = anim === 'walk' ? (o.moving ? (o.walk || 0) / TAU * 8 : 0) : (G.time * 6);
    const base = o.def && o.def.r ? o.r / o.def.r : 1;
    SPR.draw(ctx, o.type, anim, f, o.x + (o.windup ? rand(-1.5, 1.5) : 0), o.y, base, Math.cos(o.face) < 0, !!_flash, o.squash || 0);
    return;
  }
  ctx.save();
  ctx.translate(o.x, o.y);
  shadow(ctx, 0, 0, o.r);
  ctx.scale(s, s);
  if (o.squash) ctx.scale(1 + o.squash, 1 - o.squash);
  const flip = Math.cos(o.face) < 0;
  if (flip) ctx.scale(-1, 1);
  const w = o.walk || 0, mv = o.moving ? 1 : 0;
  const lg = Math.sin(w) * 6 * mv, bob = Math.abs(Math.sin(w)) * 2 * mv;
  const shake = o.windup ? rand(-1.5, 1.5) : 0;
  ctx.translate(shake, -bob);
  const skin = L.skin || '#8fa77a';
  // gambe
  const pants = L.pants || '#444';
  rr(ctx, -8 + lg, -16, 7, 16, 3, pants);
  rr(ctx, 1 - lg, -16, 7, 16, 3, shade(pants, -0.2));
  if (L.extra === 'slippers') { ell(ctx, -4 + lg, -1, 6, 3, '#ff9ad0'); ell(ctx, 5 - lg, -1, 6, 3, '#ff9ad0'); }
  else { ell(ctx, -4 + lg, -1, 5, 3, '#2a2228'); ell(ctx, 5 - lg, -1, 5, 3, '#2a2228'); }
  // braccio dietro
  const armY = -31, reach = o.windup ? 26 : o.striking ? 30 : 20;
  line(ctx, 2, armY, reach - 2, armY + 4 + Math.sin(w + 1) * 2, skin, 5);
  // busto
  const shirt = L.shirt || skin;
  rr(ctx, -11, -38, 22, 24, 7, shirt);
  if (!L.shirt) { ctx.fillStyle = C(shade(skin, -0.2)); ctx.fillRect(-6, -30, 4, 1.5); ctx.fillRect(2, -30, 4, 1.5); }
  if (L.extra === 'vest') { ctx.fillStyle = C('#ffe93a'); ctx.fillRect(-11, -26, 22, 3); ctx.fillRect(-11, -20, 22, 3); }
  if (L.extra === 'apron') { rr(ctx, -8, -30, 16, 18, 3, '#f4f0e0'); }
  if (L.extra === 'tie') { ctx.beginPath(); ctx.moveTo(0, -37); ctx.lineTo(3, -24); ctx.lineTo(0, -20); ctx.lineTo(-3, -24); ctx.closePath(); ctx.fillStyle = C('#a02030'); ctx.fill(); }
  if (L.extra === 'belt') { ctx.fillStyle = C('#f2f2f2'); ctx.fillRect(-11, -18, 22, 3); ctx.save(); ctx.rotate(-0.7); ctx.fillRect(-2, -40, 3, 26); ctx.restore(); }
  if (L.extra === 'bag') { rr(ctx, -15, -24, 10, 12, 2, '#a07040'); }
  if (L.extra === 'floaties') { ell(ctx, 18, armY + 3, 5, 6, '#ff9a2a'); }
  // macchie e strappi
  ctx.fillStyle = C('rgba(60,90,40,0.55)'); ctx.beginPath(); ctx.arc(-4, -22, 3, 0, TAU); ctx.arc(5, -30, 2, 0, TAU); ctx.fill();
  // testa
  const hx = 3, hy = -47;
  ell(ctx, hx, hy, 11, 11, skin);
  // bocca e occhi
  ctx.fillStyle = C('#2a1218'); ctx.fillRect(hx + 2, hy + 4, 7, 2.5);
  ctx.fillStyle = C('#e8e0c0'); ctx.fillRect(hx + 3, hy + 4, 1.5, 1.5); ctx.fillRect(hx + 6, hy + 4, 1.5, 1.5);
  const ec = o.windup ? '#ff3030' : '#ffe14a';
  ctx.fillStyle = ec; ctx.beginPath(); ctx.arc(hx + 3, hy - 2, 2.2, 0, TAU); ctx.arc(hx + 9, hy - 2, 1.8, 0, TAU); ctx.fill();
  // cappelli
  const hat = L.hat;
  if (hat === 'curlers') { for (let i = 0; i < 4; i++) ell(ctx, hx - 8 + i * 5, hy - 10 + Math.abs(i - 1.5) * 2, 3, 3, '#ff8acb'); }
  else if (hat === 'cap') { ell(ctx, hx, hy - 6, 11, 6, L.capColor || '#335'); rr(ctx, hx + 2, hy - 6, 13, 4, 2, L.capColor || '#335'); }
  else if (hat === 'helmet') { ctx.beginPath(); ctx.arc(hx, hy - 3, 12, Math.PI, 0); ctx.fillStyle = C('#ffd21a'); ctx.fill(); stroke(ctx); rr(ctx, hx - 14, hy - 4, 28, 3, 1, '#ffd21a'); }
  else if (hat === 'propeller') { ell(ctx, hx, hy - 8, 9, 5, '#ff3a3a'); line(ctx, hx - 8, hy - 15, hx + 8, hy - 15, '#3aa0ff', 2); }
  else if (hat === 'bucket') { rr(ctx, hx - 10, hy - 16, 20, 10, 3, '#6a7a4a'); rr(ctx, hx - 14, hy - 8, 28, 3, 1, '#6a7a4a'); }
  else if (hat === 'swimcap') { ctx.beginPath(); ctx.arc(hx, hy - 1, 11.5, Math.PI * 1.05, -0.05); ctx.fillStyle = C('#ffffff'); ctx.fill(); stroke(ctx); }
  else if (hat === 'goggles') { ctx.beginPath(); ctx.arc(hx, hy - 1, 11.5, Math.PI * 1.05, -0.05); ctx.fillStyle = C('#1a1a1a'); ctx.fill(); stroke(ctx); ell(ctx, hx + 6, hy - 2, 4, 3, '#3ad0ff'); }
  else if (hat === 'headscarf') { ctx.beginPath(); ctx.arc(hx, hy, 12.5, Math.PI * 0.9, 0.1); ctx.lineTo(hx - 4, hy + 10); ctx.closePath(); ctx.fillStyle = C('#c03a5a'); ctx.fill(); stroke(ctx); ctx.fillStyle = C('#ffd0e0'); ctx.beginPath(); ctx.arc(hx - 4, hy - 7, 1.6, 0, TAU); ctx.arc(hx + 4, hy - 9, 1.6, 0, TAU); ctx.fill(); }
  else if (hat === 'clown') { ell(ctx, hx - 11, hy - 3, 7, 8, '#ff3a2a'); ell(ctx, hx + 11, hy - 6, 5, 6, '#ff3a2a'); ell(ctx, hx + 11, hy + 1, 3.5, 3.5, '#ff1a1a'); ctx.beginPath(); ctx.moveTo(hx - 7, hy - 9); ctx.lineTo(hx + 1, hy - 26); ctx.lineTo(hx + 7, hy - 9); ctx.closePath(); ctx.fillStyle = C('#3ac0ff'); ctx.fill(); stroke(ctx); ell(ctx, hx + 1, hy - 27, 3, 3, '#ffe14a'); }
  else if (hat === 'chef') { rr(ctx, hx - 9, hy - 24, 18, 14, 4, '#f4f4f4'); ell(ctx, hx, hy - 26, 12, 7, '#f4f4f4'); }
  else if (hat === 'vigile') { rr(ctx, hx - 11, hy - 16, 22, 9, 2, '#f4f4f4'); rr(ctx, hx - 1, hy - 8, 16, 3, 1, '#111'); ell(ctx, hx, hy - 12, 3, 3, '#ffd54a'); }
  if (L.extra === 'rod') { line(ctx, 14, armY + 4, 34, -70, '#5a3a20', 2); ctx.strokeStyle = 'rgba(220,220,220,0.5)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(34, -70); ctx.lineTo(40, -30); ctx.stroke(); }
  if (L.extra === 'ruff') { for (let i = 0; i < 6; i++) ell(ctx, -9 + i * 3.6, -37, 3.5, 3, i % 2 ? '#ffe14a' : '#ffffff'); }
  if (L.extra === 'accordion') { const pl = 1 + Math.sin((o.walk || 0) * 1.3 + (o.windup ? 20 : 0)) * 0.25; rr(ctx, 6, -36, 10, 18, 2, '#d02a2a'); ctx.fillStyle = C('#222'); for (let i = 0; i < 4; i++) ctx.fillRect(16 + i * 3 * pl, -35, 1.5, 16); rr(ctx, 16 + 12 * pl, -36, 10, 18, 2, '#d02a2a'); ctx.fillStyle = '#fff'; for (let i = 0; i < 4; i++) ctx.fillRect(8, -33 + i * 4, 6, 2); }
  if (L.gun === 'bottle') { const ex = reach + 2, ey = armY + 6; rr(ctx, ex - 3, ey - 20, 7, 18, 2, '#3a1a2a'); rr(ctx, ex - 1.5, ey - 27, 4, 8, 1, '#3a1a2a'); ctx.fillStyle = '#e8d8b0'; ctx.fillRect(ex - 3, ey - 14, 7, 6); }
  if (L.gun === 'rifle') { line(ctx, -4, armY + 2, 44, armY - 3, '#4a2a1a', 4); line(ctx, 20, armY - 1, 50, armY - 4, '#333', 2.5); }
  // braccio davanti
  line(ctx, -2, armY + 2, reach + 2, armY + 6 + Math.sin(w) * 2, shade(skin, 0.08), 5.5);
  if (L.extra === 'strimmer') { const ex = reach + 2, ey = armY + 6; line(ctx, ex - 6, ey - 4, ex + 18, ey + 26, '#ff8a1a', 3); ell(ctx, ex + 19, ey + 27, o.spinning ? 14 : 6, o.spinning ? 4 : 3, o.spinning ? 'rgba(160,255,90,0.6)' : '#333'); rr(ctx, ex - 10, ey - 10, 8, 8, 2, '#ff8a1a'); }
  if (L.extra === 'trolley') { const tx = 20; line(ctx, tx + 4, -34, tx, -46, '#888', 2); rr(ctx, tx - 2, -34, 18, 28, 4, '#3a5aa8'); ctx.strokeStyle = C('#a02a3a'); ctx.lineWidth = 1.5; ctx.beginPath(); for (let i = 0; i < 3; i++) { ctx.moveTo(tx - 2, -28 + i * 8); ctx.lineTo(tx + 16, -28 + i * 8); ctx.moveTo(tx + 3 + i * 5, -34); ctx.lineTo(tx + 3 + i * 5, -6); } ctx.stroke(); ell(ctx, tx + 2, -3, 3.5, 3.5, '#222'); ell(ctx, tx + 13, -3, 3.5, 3.5, '#222'); }
  if (L.gun === 'cleaver') { const ex = reach + 2, ey = armY + 6; line(ctx, ex, ey, ex + 2, ey - 10, '#5a3a20', 3); ctx.save(); ctx.translate(ex + 2, ey - 10); ctx.rotate(o.windup ? -0.8 : o.striking ? 0.9 : 0); rr(ctx, -3, -20, 18, 16, 2, '#c8d0d8'); ctx.fillStyle = 'rgba(180,20,30,0.7)'; ctx.fillRect(6, -10, 7, 5); ctx.restore(); }
  if (L.extra === 'floaties') { ell(ctx, reach - 4, armY + 6, 5, 6, '#ff9a2a'); }
  ctx.restore();
}

// ---------- Giocatore con maschera antigas ----------
function drawPlayer(ctx, p, t) {
  const s = p.r / 16;
  const key = p.sprite || 'giocatore' + (p.idx + 1);
  if (SPR.has(key)) {
    if (!p.ghost) shadow(ctx, p.x, p.y, p.r * 1.1);
    ctx.save();
    if (p.ghost) ctx.globalAlpha = 0.35 + Math.sin(t * 6) * 0.1;
    const anim = p.down ? 'down' : p.dashT > 0 ? 'dash' : p.moving ? 'run' : 'idle';
    const f = anim === 'run' ? p.walk / TAU * 8 : t * (anim === 'dash' ? 14 : 7);
    const flip = Math.cos(p.aim) < 0;
    SPR.draw(ctx, key, anim, f, p.x, p.y, s, flip, !!_flash);
    ctx.restore();
    if (!p.down) glowDot(ctx, p.x + (flip ? -6 : 6) * s, p.y - 57 * s, 10, hexA(p.lensHex, 0.3));
    return;
  }
  ctx.save();
  ctx.translate(p.x, p.y);
  if (!p.ghost) shadow(ctx, 0, 0, p.r * 1.1);
  if (p.ghost) ctx.globalAlpha = 0.35 + Math.sin(t * 6) * 0.1;
  ctx.scale(s, s);
  const flip = Math.cos(p.aim) < 0;
  if (flip) ctx.scale(-1, 1);
  const w = p.walk, mv = p.moving ? 1 : 0;
  const lg = Math.sin(w) * 6 * mv, bob = Math.abs(Math.sin(w)) * 2 * mv;
  ctx.translate(0, -bob);
  const coat = p.color, coatD = shade(coat, -0.35);
  // gambe e stivali
  rr(ctx, -8 + lg, -15, 7, 14, 3, '#3a3a48'); rr(ctx, 1 - lg, -15, 7, 14, 3, '#2e2e3a');
  rr(ctx, -9 + lg, -4, 9, 5, 2, '#1d1d24'); rr(ctx, 0 - lg, -4, 9, 5, 2, '#1d1d24');
  // zaino filtro
  rr(ctx, -16, -36, 9, 20, 3, '#5a5040');
  ell(ctx, -12, -38, 4, 3, '#7a7058');
  // cappotto
  ctx.beginPath(); ctx.moveTo(-12, -38); ctx.lineTo(12, -38); ctx.lineTo(14, -12); ctx.lineTo(-14, -12); ctx.closePath();
  ctx.fillStyle = C(coat); ctx.fill(); stroke(ctx);
  ctx.fillStyle = C(coatD); ctx.fillRect(-1, -36, 2, 22);
  // sciarpa
  rr(ctx, -10, -41, 20, 6, 3, p.scarf);
  const sw = Math.sin(t * 8 + p.idx) * 2 - p.vx * 0.01;
  ctx.beginPath(); ctx.moveTo(-8, -38); ctx.quadraticCurveTo(-16, -34 + sw, -20 - Math.abs(p.vx) * 0.02, -28 + sw); ctx.lineWidth = 4; ctx.strokeStyle = C(p.scarf); ctx.stroke();
  // testa: cappuccio + maschera antigas
  const hx = 2, hy = -52;
  ell(ctx, hx - 1, hy, 12.5, 12, coatD);
  ell(ctx, hx + 3, hy + 1, 9.5, 10, '#2a2a30');
  // lenti
  ell(ctx, hx + 3, hy - 3, 3.6, 3.6, '#101418'); ell(ctx, hx + 9, hy - 2, 3, 3.2, '#101418');
  ctx.fillStyle = p.lens; ctx.beginPath(); ctx.arc(hx + 3, hy - 3, 2.4, 0, TAU); ctx.arc(hx + 9, hy - 2, 2, 0, TAU); ctx.fill();
  // filtro
  ell(ctx, hx + 9, hy + 7, 5, 5, '#4a4a52'); ell(ctx, hx + 10, hy + 7.5, 2.5, 2.5, '#1a1a20');
  ctx.restore();
  // bagliore lenti
  glowDot(ctx, p.x + (flip ? -5 : 5) * s, p.y - 55 * s, 10, hexA(p.lensHex, 0.35));
}

// ---------- Armi impugnate ----------
function drawHeldWeapon(ctx, p) {
  const m = p.melee, a = p.weaponAng;
  const hx = p.x + Math.cos(a) * 10, hy = p.y - 26 + Math.sin(a) * 6;
  ctx.save(); ctx.translate(hx, hy); ctx.rotate(a);
  const ext = p.swing ? 10 : 0;
  const mk = 'w_' + m.id, now = performance.now() / 1000;
  if (SPR.has(mk)) {
    // arma modellata in Blender (tools/armi.py): impugnatura nell'origine, punta verso +x
    ctx.save(); if (Math.cos(a) < 0) ctx.scale(1, -1);
    SPR.draw(ctx, mk, 'idle', m.id === 'motosega' ? now * 24 : m.id === 'spino' ? now * (p.swing ? 30 : 6) : 0, ext * 0.6, 0, 1);
    ctx.restore();
  } else if (m.id === 'badile') {
    line(ctx, 0, 0, 34 + ext, 0, '#8a5a2a', 4);
    ctx.beginPath(); ctx.moveTo(32 + ext, -9); ctx.lineTo(50 + ext, -7); ctx.lineTo(54 + ext, 0); ctx.lineTo(50 + ext, 7); ctx.lineTo(32 + ext, 9); ctx.closePath();
    ctx.fillStyle = C('#9aa4ae'); ctx.fill(); stroke(ctx);
  } else if (m.id === 'forcone') {
    line(ctx, -6, 0, 44 + ext, 0, '#7a5030', 3.5);
    ctx.lineWidth = 2.5; ctx.strokeStyle = C('#c0c8d0');
    ctx.beginPath(); ctx.moveTo(44 + ext, -8); ctx.lineTo(44 + ext, 8);
    for (const yy of [-8, 0, 8]) { ctx.moveTo(44 + ext, yy); ctx.lineTo(60 + ext, yy); }
    ctx.stroke();
  } else if (m.id === 'mestolo') {
    line(ctx, -4, 0, 36 + ext, 0, '#b0b8c0', 3);
    ell(ctx, 44 + ext, 0, 11, 9, '#c8d0d8', 0, true); ell(ctx, 45 + ext, -1, 6, 4, '#e8eef4');
  } else if (m.id === 'motosega') {
    rr(ctx, -6, -8, 20, 16, 3, '#e06a1a'); rr(ctx, -2, -10, 8, 4, 1, '#333');
    rr(ctx, 14, -5, 40 + ext, 10, 4, '#9aa4ae');
    ctx.strokeStyle = C('#333'); ctx.lineWidth = 1.5; ctx.setLineDash([3, 3]); ctx.lineDashOffset = -(performance.now() / 15) % 6;
    ctx.beginPath(); ctx.roundRect ? ctx.roundRect(13, -6, 42 + ext, 12, 5) : ctx.rect(13, -6, 42 + ext, 12); ctx.stroke(); ctx.setLineDash([]);
  } else if (m.id === 'spino') {
    line(ctx, -4, 0, 34 + ext, 0, '#b0b8c0', 3);
    ctx.strokeStyle = C('#d8e0e8'); ctx.lineWidth = 2;
    for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.ellipse(46 + ext, 0, 13, 5 + Math.abs(i) * 2, i * 0.35 + (p.swing ? performance.now() / 40 : 0), 0, TAU); ctx.stroke(); }
  } else if (m.id === 'fisarmonica') {
    const pl = p.swing ? 1.5 : 1;
    rr(ctx, 6, -12, 12, 24, 3, '#d02a6a'); ctx.fillStyle = C('#222'); for (let i = 0; i < 5; i++) ctx.fillRect(18 + i * 4 * pl, -11, 2, 22); rr(ctx, 18 + 20 * pl, -12, 12, 24, 3, '#d02a6a');
    ctx.fillStyle = '#fff'; for (let i = 0; i < 4; i++) ctx.fillRect(9, -9 + i * 5, 6, 3);
  } else if (m.id === 'mannaia') {
    line(ctx, -4, 0, 26 + ext, 0, '#4a2a1a', 4);
    ctx.beginPath(); ctx.moveTo(24 + ext, -4); ctx.lineTo(50 + ext, -4); ctx.lineTo(54 + ext, -24); ctx.lineTo(26 + ext, -26); ctx.closePath(); ctx.fillStyle = C('#c8d0d8'); ctx.fill(); stroke(ctx);
    ctx.fillStyle = 'rgba(190,20,30,0.75)'; ctx.fillRect(40 + ext, -14, 10, 7); ell(ctx, 30 + ext, -20, 2.5, 2.5, '#333', 0, true);
  } else if (m.id === 'remo') {
    line(ctx, -10, 0, 46 + ext, 0, '#9a6a3a', 3.5);
    ell(ctx, 58 + ext, 0, 16, 7, '#b87a44', 0, true); line(ctx, 46 + ext, 0, 72 + ext, 0, '#8a5a2a', 1.5);
  } else {
    line(ctx, -4, 0, 40 + ext, 0, '#5a3a24', 3.5);
    ctx.beginPath(); ctx.moveTo(38 + ext, 0); ctx.quadraticCurveTo(50 + ext, -24, 20 + ext, -34); ctx.quadraticCurveTo(42 + ext, -18, 34 + ext, 0); ctx.closePath();
    ctx.fillStyle = C('#b8c0d0'); ctx.fill(); stroke(ctx, 2);
  }
  // mano
  ell(ctx, 4, 0, 4.5, 4.5, '#3a3a40');
  ctx.restore();
  // arma a distanza (sul fianco, verso la mira)
  const ra = p.aim;
  ctx.save(); ctx.translate(p.x - Math.cos(a) * 4, p.y - 22); ctx.rotate(ra);
  if (Math.cos(ra) < 0) ctx.scale(1, -1);
  const kick = p.recoil * 6;
  if (SPR.has('w_' + p.ranged.id)) SPR.draw(ctx, 'w_' + p.ranged.id, 'idle', 0, -kick, 0, 1);
  else if (p.ranged.id === 'fionda') { line(ctx, 6 - kick, 0, 18 - kick, 0, '#6a4a2a', 3); line(ctx, 18 - kick, 0, 24 - kick, -6, '#6a4a2a', 2.5); line(ctx, 18 - kick, 0, 24 - kick, 6, '#6a4a2a', 2.5); }
  else if (p.ranged.id === 'sparachiodi') { rr(ctx, 4 - kick, -5, 22, 9, 2, '#e0b020'); rr(ctx, 8 - kick, 2, 6, 8, 2, '#333'); }
  else if (p.ranged.id === 'cotechini') { rr(ctx, 2 - kick, -6, 16, 12, 3, '#7a5a3a'); ell(ctx, 20 - kick, 0, 9, 5, '#d06a7a', 0, true); }
  else if (p.ranged.id === 'balestra') { rr(ctx, 0 - kick, -2.5, 30, 5, 1, '#6a4a2a'); ctx.strokeStyle = C('#5a3a20'); ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(22 - kick, -13); ctx.quadraticCurveTo(30 - kick, 0, 22 - kick, 13); ctx.stroke(); line(ctx, 22 - kick, -13, 6 - kick, 0, '#ddd', 1); line(ctx, 22 - kick, 13, 6 - kick, 0, '#ddd', 1); }
  else if (p.ranged.id === 'lanciaforme') { rr(ctx, 0 - kick, -6, 26, 12, 3, '#7a5430'); ell(ctx, 30 - kick, 0, 9, 12, '#d8a840'); ell(ctx, 31 - kick, 0, 6, 10, '#f0d080', 0, true); }
  else if (p.ranged.id === 'tromba') { rr(ctx, 2 - kick, -2.5, 24, 5, 2, '#e8c040'); ctx.beginPath(); ctx.moveTo(26 - kick, -3); ctx.lineTo(38 - kick, -9); ctx.lineTo(38 - kick, 9); ctx.lineTo(26 - kick, 3); ctx.closePath(); ctx.fillStyle = C('#ffd84a'); ctx.fill(); stroke(ctx, 1.5); for (let i = 0; i < 3; i++) ell(ctx, 10 + i * 5 - kick, -6, 1.8, 2.5, '#c8a030', 0, true); }
  else if (p.ranged.id === 'verderame') { ell(ctx, 6 - kick, 4, 8, 8, '#3a8a5a', 0, true); rr(ctx, 4 - kick, -3, 26, 3.5, 1, '#888'); rr(ctx, 26 - kick, -5, 5, 7, 1, '#4a4a4a'); }
  else { rr(ctx, 2 - kick, -4, 34, 7, 2, '#4a3a2a'); rr(ctx, 16 - kick, -4.5, 22, 3.5, 1, '#666c74'); rr(ctx, 16 - kick, -0.5, 22, 3.5, 1, '#666c74'); }
  ctx.restore();
}

// ---------- Creature speciali ----------
function drawCreature(ctx, e, t) {
  const L = e.look, k = L.kind;
  const fl = Math.cos(e.face) < 0;
  if (e.type && SPR.has(e.type)) {
    const fy = e.flying ? -22 - Math.sin(t * 4 + e.seed) * 5 : 0;
    shadow(ctx, e.x, e.y, e.r * (e.flying ? 0.7 : 1), e.flying ? 0.3 : 0.45);
    const anim = e.windup ? 'windup' : 'move';
    const walker = k === 'dog' || k === 'nutria' || k === 'cow' || k === 'piglet' || k === 'binder' || k === 'duck';
    const f = anim === 'windup' ? t * 6 : walker ? (e.moving ? (e.walk || 0) / TAU * 12 : 0) : t * (e.charging ? 22 : 10);
    let size = e.def && e.def.r ? e.r / e.def.r : 1;
    if (e.fuse > 0) size *= 1 + (1 - e.fuse / 0.85) * 0.3;
    const flash = !!_flash || (e.fuse > 0 && Math.sin(t * 40) > 0);
    SPR.draw(ctx, e.type, anim, f, e.x, e.y + fy, size, fl, flash, e.squash || 0);
    return;
  }
  ctx.save(); ctx.translate(e.x, e.y);
  const fy = e.flying ? -22 - Math.sin(t * 4 + e.seed) * 5 : 0;
  shadow(ctx, 0, 0, e.r * (e.flying ? 0.7 : 1), e.flying ? 0.3 : 0.45);
  const s = e.r / 16; ctx.scale(s, s);
  if (e.squash) ctx.scale(1 + e.squash, 1 - e.squash);
  if (fl) ctx.scale(-1, 1);
  const w = e.walk, eye = e.windup ? '#ff2a2a' : '#ffdd33';
  if (k === 'dog') {
    const lg = Math.sin(w * 1.5) * 5;
    for (const [x, ph] of [[-10, 1], [-5, -1], [6, 1], [11, -1]]) rr(ctx, x + lg * ph * 0.4, -10, 4, 10, 2, shade(L.fur, -0.3));
    ell(ctx, 0, -14, 16, 9, L.fur);
    line(ctx, -15, -16, -24, -24 + Math.sin(t * 12) * 3, L.fur, 3);
    ell(ctx, 14, -22, 8, 7, L.fur); ell(ctx, 20, -19, 5, 3.5, shade(L.fur, -0.2));
    ell(ctx, 10, -29, 3, 5, shade(L.fur, -0.3), -0.4);
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(16, -24, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.fillRect(19, -17, 2, 3); ctx.fillRect(22, -17, 2, 3);
    ctx.fillStyle = 'rgba(90,140,50,0.8)'; ctx.fillRect(-6, -18, 5, 3);
  } else if (k === 'pigeon') {
    ctx.translate(0, fy);
    const fl2 = Math.sin(t * 30 + e.seed) * 8;
    ell(ctx, -2, -4, 10, 7, '#8a8a9a');
    ctx.beginPath(); ctx.moveTo(-4, -6); ctx.lineTo(-14, -14 - fl2); ctx.lineTo(4, -8); ctx.closePath(); ctx.fillStyle = C('#6a6a7c'); ctx.fill(); stroke(ctx, 2);
    ell(ctx, 8, -9, 5.5, 5.5, '#5a7a6a');
    ctx.fillStyle = C('#e8b040'); ctx.beginPath(); ctx.moveTo(12, -9); ctx.lineTo(17, -8); ctx.lineTo(12, -7); ctx.fill();
    ctx.fillStyle = '#ff3a3a'; ctx.beginPath(); ctx.arc(9, -10, 1.6, 0, TAU); ctx.fill();
  } else if (k === 'bike') {
    const sp = t * 12;
    for (const x of [-14, 14]) { ctx.beginPath(); ctx.arc(x, -9, 9, 0, TAU); ctx.lineWidth = 3; ctx.strokeStyle = C('#222'); ctx.stroke(); ctx.lineWidth = 1; ctx.strokeStyle = '#999'; ctx.beginPath(); ctx.moveTo(x + Math.cos(sp) * 8, -9 + Math.sin(sp) * 8); ctx.lineTo(x - Math.cos(sp) * 8, -9 - Math.sin(sp) * 8); ctx.stroke(); }
    line(ctx, -14, -9, 0, -20, '#c02020', 2.5); line(ctx, 0, -20, 14, -9, '#c02020', 2.5); line(ctx, 0, -20, 12, -24, '#c02020', 2.5);
    rr(ctx, -8, -40, 14, 20, 5, L.shirt);
    line(ctx, 2, -36, 14, -26, L.skin, 4);
    ell(ctx, 2, -48, 9, 9, L.skin); ell(ctx, 1, -54, 10, 5, '#ffd23a');
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(6, -49, 2, 0, TAU); ctx.fill();
  } else if (k === 'balloon') {
    ctx.translate(0, fy);
    ctx.strokeStyle = 'rgba(230,230,230,0.6)'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(0, -12); ctx.quadraticCurveTo(5, 0, 0, 14); ctx.stroke();
    const sw = e.fuse > 0 ? 1 + (1 - e.fuse / 0.85) * 0.35 : 1;
    ell(ctx, 0, -30, 15 * sw, 18 * sw, e.fuse > 0 && Math.sin(t * 40) > 0 ? '#ffffff' : L.color);
    ctx.fillStyle = 'rgba(255,255,255,0.5)'; ctx.beginPath(); ctx.ellipse(-5, -38, 4, 6, -0.4, 0, TAU); ctx.fill();
    ctx.fillStyle = '#1a0a10'; ctx.beginPath(); ctx.arc(-4, -32, 2.5, 0, TAU); ctx.arc(5, -32, 2.5, 0, TAU); ctx.fill();
    ctx.beginPath(); ctx.arc(0, -24, 5, 0, Math.PI); ctx.fill();
  } else if (k === 'springhorse') {
    const b = e.air ? 0 : Math.abs(Math.sin(t * 6 + e.seed)) * 6;
    ctx.strokeStyle = C('#aaa'); ctx.lineWidth = 3; ctx.beginPath();
    for (let i = 0; i < 6; i++) { ctx.lineTo(i % 2 ? 6 : -6, -2 - i * (3 + b / 6)); } ctx.stroke();
    ctx.translate(0, -b);
    ell(ctx, 0, -30, 18, 9, L.color);
    ell(ctx, 16, -42, 7, 10, L.color, 0.4);
    rr(ctx, -16, -38, 6, 12, 2, '#ffd23a');
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(19, -45, 2, 0, TAU); ctx.fill();
    // bimbo zombi in sella
    rr(ctx, -6, -52, 12, 16, 4, '#ff8a3a'); ell(ctx, 0, -58, 7, 7, '#9ab884');
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(3, -59, 1.6, 0, TAU); ctx.fill();
  } else if (k === 'nutria') {
    const lg = Math.sin(w * 1.5) * 3;
    line(ctx, -16, -6, -30, -2 + Math.sin(t * 5) * 3, '#6a5040', 4);
    for (const [x, ph] of [[-8, 1], [8, -1]]) ell(ctx, x + lg * ph, -2, 4, 3, '#2a2020');
    ell(ctx, 0, -11, 17, 11, '#7a5a40');
    ell(ctx, 15, -14, 8, 7, '#8a6a50');
    ctx.fillStyle = '#ff8a1a'; ctx.fillRect(20, -11, 3, 5); ctx.fillRect(23, -11, 3, 5);
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(17, -17, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = '#ddd'; ctx.fillRect(21, -15, 6, 1); ctx.fillRect(21, -13, 6, 1);
  } else if (k === 'mosquito') {
    ctx.translate(0, fy);
    ctx.save(); ctx.globalAlpha = 0.45; const wf = Math.sin(t * 60) * 0.4;
    ell(ctx, -2, -18, 14, 5, '#c8e8ff', -0.6 + wf, true); ell(ctx, 4, -18, 14, 5, '#c8e8ff', 0.6 - wf, true); ctx.restore();
    ctx.strokeStyle = C('#222'); ctx.lineWidth = 1.5;
    for (let i = -1; i <= 1; i++) { ctx.beginPath(); ctx.moveTo(i * 4, -8); ctx.lineTo(i * 10, 4); ctx.stroke(); }
    ell(ctx, -10, -8, 10, 5, '#2a2a2a', 0.3);
    ctx.fillStyle = '#fff'; for (let i = 0; i < 3; i++) ctx.fillRect(-16 + i * 5, -10, 2, 5);
    ell(ctx, 3, -11, 6, 5, '#333'); ell(ctx, 10, -12, 4.5, 4.5, '#222');
    line(ctx, 13, -11, 24, -6, '#555', 1);
    ctx.fillStyle = '#ff3030'; ctx.beginPath(); ctx.arc(11, -13, 2.2, 0, TAU); ctx.fill();
  } else if (k === 'cart') {
    const tilt = e.charging ? Math.sin(t * 40) * 0.05 : 0; ctx.rotate(tilt);
    for (const x of [-14, 12]) ell(ctx, x, -2, 4, 4, '#222');
    ctx.beginPath(); ctx.moveTo(-20, -30); ctx.lineTo(20, -30); ctx.lineTo(16, -8); ctx.lineTo(-16, -8); ctx.closePath();
    ctx.fillStyle = C('rgba(170,180,190,0.9)'); ctx.fill(); stroke(ctx);
    ctx.strokeStyle = C('#666'); ctx.lineWidth = 1;
    for (let i = -14; i <= 14; i += 5) { ctx.beginPath(); ctx.moveTo(i, -29); ctx.lineTo(i * 0.85, -9); ctx.stroke(); }
    line(ctx, -20, -30, -28, -38, '#d02a2a', 3);
    ctx.fillStyle = '#7ad04a'; ctx.beginPath(); ctx.arc(-4, -32, 7, Math.PI, 0); ctx.arc(8, -31, 5, Math.PI, 0); ctx.fill();
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(-4, -34, 2, 0, TAU); ctx.arc(8, -33, 2, 0, TAU); ctx.fill();
  } else if (k === 'duck') {
    const sw = e.fuse > 0 ? 1 + (1 - e.fuse / 0.85) * 0.3 : 1;
    ctx.scale(sw, sw);
    ell(ctx, 0, -12, 18, 12, e.fuse > 0 && Math.sin(t * 40) > 0 ? '#fff' : '#ffd21a');
    ell(ctx, 12, -26, 9, 9, '#ffd21a');
    ell(ctx, 21, -24, 6, 3, '#ff7a1a');
    ctx.fillStyle = '#111'; ctx.beginPath(); ctx.arc(14, -29, 2.4, 0, TAU); ctx.fill();
    ctx.strokeStyle = '#111'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(10, -35); ctx.lineTo(17, -32); ctx.stroke();
    ell(ctx, -4, -14, 8, 5, '#f0c010');
  } else if (k === 'cheesewheel') {
    const roll = (e.charging ? t * 20 : w * 0.8);
    ctx.save(); ctx.translate(0, -18); ctx.rotate(roll);
    ell(ctx, 0, 0, 19, 19, '#d8a840'); ell(ctx, 0, 0, 14, 14, '#f0d080', 0, true);
    ctx.fillStyle = 'rgba(150,100,30,0.6)'; for (let i = 0; i < 6; i++) { const a = i * TAU / 6; ctx.fillRect(Math.cos(a) * 9 - 1.5, Math.sin(a) * 9 - 1.5, 3, 3); }
    ctx.restore();
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(-5, -20, 2.5, 0, TAU); ctx.arc(5, -20, 2.5, 0, TAU); ctx.fill();
    ctx.fillStyle = '#5a2a1a'; ctx.fillRect(-5, -13, 10, 2.5);
  } else if (k === 'fly') {
    ctx.translate(0, fy);
    ctx.save(); ctx.globalAlpha = 0.5; const wf = Math.sin(t * 70) * 0.5; ell(ctx, -3, -16, 9, 4, '#d8e8ff', -0.7 + wf, true); ell(ctx, 3, -16, 9, 4, '#d8e8ff', 0.7 - wf, true); ctx.restore();
    ell(ctx, -4, -9, 8, 6, '#2a3a2a'); ell(ctx, 5, -11, 6, 6, '#1a2a1a');
    ctx.fillStyle = '#ff3a3a'; ctx.beginPath(); ctx.arc(7, -13, 2.6, 0, TAU); ctx.arc(9, -9, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = 'rgba(120,200,80,0.7)'; ctx.fillRect(-8, -10, 3, 2);
  } else if (k === 'cow') {
    const lg = Math.sin(w * 1.3) * 4;
    for (const [x, ph] of [[-14, 1], [-7, -1], [8, 1], [15, -1]]) rr(ctx, x + lg * ph * 0.4, -14, 5, 14, 2, '#e8e4dc');
    ell(ctx, 0, -24, 22, 14, '#f0ece4');
    for (const [x, y, r] of [[-8, -28, 7], [6, -20, 5], [-14, -18, 4]]) ell(ctx, x, y, r, r * 0.8, '#2a2a2a', 0, true);
    ell(ctx, -2, -12, 7, 4, '#ffb0c0');
    line(ctx, -22, -26, -28, -12 + Math.sin(t * 4) * 3, '#e8e4dc', 2);
    ell(ctx, 22, -32, 10, 10, '#f0ece4'); ell(ctx, 29, -28, 6, 5, '#ffb0c0');
    line(ctx, 16, -40, 12, -48, '#e8e0c0', 2.5); line(ctx, 26, -41, 30, -49, '#e8e0c0', 2.5);
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(22, -35, 2.2, 0, TAU); ctx.fill();
    ctx.fillStyle = 'rgba(110,170,60,0.8)'; ctx.beginPath(); ctx.arc(-2, -30, 3, 0, TAU); ctx.fill();
  } else if (k === 'jelly') {
    ctx.translate(0, fy);
    const pul = 1 + Math.sin(t * 5 + e.seed) * 0.08;
    ctx.save(); ctx.globalAlpha = 0.85;
    for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.moveTo(i * 5, -22); for (let j = 1; j <= 4; j++) ctx.lineTo(i * 5 + Math.sin(t * 6 + j + i) * 3, -22 + j * 6); ctx.lineWidth = 2.5; ctx.strokeStyle = C(i % 2 ? '#e8a0ff' : '#b05aff'); ctx.stroke(); }
    ctx.beginPath(); ctx.ellipse(0, -26, 16 * pul, 14 / pul, 0, Math.PI, 0); ctx.closePath(); ctx.fillStyle = C('rgba(200,120,255,0.8)'); ctx.fill(); stroke(ctx, 2);
    ctx.restore();
    ctx.fillStyle = 'rgba(255,255,255,0.5)'; ctx.beginPath(); ctx.ellipse(-5, -34, 4, 3, -0.4, 0, TAU); ctx.fill();
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(-4, -29, 2, 0, TAU); ctx.arc(5, -29, 2, 0, TAU); ctx.fill();
  } else if (k === 'binder') {
    const lg = Math.sin(w * 1.5) * 4;
    line(ctx, -6, -6, -6 + lg, 0, '#222', 2.5); line(ctx, 6, -6, 6 - lg, 0, '#222', 2.5);
    ctx.fillStyle = C('#f4efe0'); for (let i = 0; i < 3; i++) { ctx.save(); ctx.translate(-8 + i * 6, -42); ctx.rotate(-0.2 + i * 0.2 + Math.sin(t * 6 + i) * 0.1); ctx.fillRect(-4, -8, 9, 12); ctx.restore(); }
    rr(ctx, -14, -42, 28, 38, 3, '#2a4a8a'); rr(ctx, -9, -36, 18, 12, 2, '#f4efe0');
    ctx.fillStyle = '#555'; ctx.fillRect(-6, -32, 12, 1.5); ctx.fillRect(-6, -28, 9, 1.5);
    ell(ctx, 0, -14, 4, 4, '#111');
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(-5, -20, 2, 0, TAU); ctx.arc(6, -20, 2, 0, TAU); ctx.fill();
  } else if (k === 'piglet') {
    const lg = Math.sin(w * 1.6) * 4;
    for (const [x, ph] of [[-9, 1], [-4, -1], [5, 1], [10, -1]]) rr(ctx, x + lg * ph * 0.4, -8, 4, 8, 2, '#c07880');
    ell(ctx, 0, -13, 16, 10, '#e8a0a8');
    ctx.strokeStyle = C('#e8a0a8'); ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(-17, -16, 3, 0, TAU * 0.8); ctx.stroke();
    ell(ctx, 13, -18, 9, 8, '#e8a0a8'); ell(ctx, 21, -17, 4, 3.5, '#d08088');
    ctx.fillStyle = '#6a3a40'; ctx.fillRect(20, -18, 1.4, 2); ctx.fillRect(22.5, -18, 1.4, 2);
    ctx.beginPath(); ctx.moveTo(8, -24); ctx.lineTo(10, -31); ctx.lineTo(14, -25); ctx.closePath(); ctx.fillStyle = C('#d08890'); ctx.fill();
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(15, -21, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = 'rgba(140,230,70,0.85)'; ctx.beginPath(); ctx.arc(-6, -17, 2.5, 0, TAU); ctx.arc(2, -9, 2, 0, TAU); ctx.fill();
  } else if (k === 'paper') {
    ctx.translate(0, fy);
    ctx.rotate(Math.sin(t * 8 + e.seed) * 0.4);
    ctx.beginPath(); ctx.moveTo(-10, -22); ctx.lineTo(8, -24); ctx.lineTo(10, -2); ctx.lineTo(-8, 0); ctx.closePath();
    ctx.fillStyle = C('#f4efe0'); ctx.fill(); stroke(ctx, 2);
    ctx.fillStyle = '#888'; for (let i = 0; i < 4; i++) ctx.fillRect(-6, -18 + i * 4, 12, 1);
    ctx.strokeStyle = '#d02a2a'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(3, -8, 4, 0, TAU); ctx.stroke();
    ctx.fillStyle = eye; ctx.beginPath(); ctx.arc(-3, -14, 2, 0, TAU); ctx.arc(4, -14, 2, 0, TAU); ctx.fill();
  }
  ctx.restore();
}

// ============================================================
//  BOSS
// ============================================================
function drawBoss(ctx, b, t) {
  const id = b.id;
  ctx.save(); ctx.translate(b.x, b.y);
  const fl = Math.cos(b.face) < 0;
  const wob = b.moving ? Math.sin(b.walk) : 0;
  if (id !== 'giostra' && id !== 'polpo') shadow(ctx, 0, 0, b.r * 1.1);
  const sc = b.r / 34;
  if (SPR.has('boss_' + id)) { drawBossSprite(ctx, b, t, sc, fl); ctx.restore(); return; }
  if (id === 'poliziotto') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    // mantello
    ctx.beginPath(); ctx.moveTo(-16, -60); ctx.quadraticCurveTo(-40, -30 + wob * 4, -34, 0); ctx.lineTo(-10, -10); ctx.closePath(); ctx.fillStyle = C('#c0182a'); ctx.fill(); stroke(ctx);
    rr(ctx, -14 + wob * 5, -22, 11, 22, 3, '#1a2440'); rr(ctx, 3 - wob * 5, -22, 11, 22, 3, '#141c34');
    rr(ctx, -22, -66, 44, 46, 12, '#2a3a6a');
    ctx.fillStyle = C('#ffd54a'); ctx.beginPath(); ctx.moveTo(-10, -56); ctx.lineTo(-4, -52); ctx.lineTo(-10, -46); ctx.lineTo(-16, -52); ctx.fill();
    ctx.fillStyle = C('#111'); ctx.fillRect(-22, -28, 44, 5);
    line(ctx, 16, -58, 34, -40 + wob * 3, '#7f9a70', 9);
    line(ctx, 34, -40, 46, -64, '#222', 5); // manganello
    line(ctx, -16, -58, -24, -36, '#7f9a70', 9);
    ell(ctx, 4, -80, 16, 15, '#7f9a70');
    rr(ctx, -2, -86, 24, 7, 3, '#101010'); // occhiali
    ctx.fillStyle = '#ff2a2a'; ctx.fillRect(14, -84, 6, 2);
    ell(ctx, 2, -94, 18, 7, '#1a2440'); rr(ctx, 6, -94, 22, 5, 2, '#111'); ell(ctx, 2, -97, 4, 4, '#ffd54a');
    ctx.fillStyle = C('#3a1a1a'); ctx.fillRect(6, -74, 12, 3);
    if (b.phase > 1) { glowDot(ctx, -10, -104, 26 + Math.sin(t * 20) * 6, Math.sin(t * 10) > 0 ? 'rgba(255,40,40,0.9)' : 'rgba(40,80,255,0.9)'); }
  } else if (id === 'umarell') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    rr(ctx, -12 + wob * 3, -20, 10, 20, 3, '#5a5040'); rr(ctx, 2 - wob * 3, -20, 10, 20, 3, '#4a4234');
    ell(ctx, -6 + wob * 3, -1, 8, 4, '#3a2a1a'); ell(ctx, 8 - wob * 3, -1, 8, 4, '#3a2a1a');
    ell(ctx, 0, -42, 24, 26, '#c8b890'); // giaccone beige con pancia
    ctx.fillStyle = C('#a89870'); ctx.fillRect(-1, -64, 2, 40);
    line(ctx, -16, -54, -22, -30, '#b8a880', 8); // braccia dietro la schiena
    line(ctx, -22, -30, -26, -6, '#5a3a20', 3); // bastone
    ell(ctx, 4, -76, 14, 14, '#c9b39a');
    ell(ctx, 17, -74, 4, 5, '#c9a080'); // naso
    ctx.strokeStyle = C('#222'); ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(7, -79, 4, 0, TAU); ctx.arc(16, -79, 4, 0, TAU); ctx.stroke();
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(7, -79, 1.8, 0, TAU); ctx.arc(16, -79, 1.8, 0, TAU); ctx.fill();
    ctx.fillStyle = C('#ddd'); ctx.fillRect(4, -68, 12, 3); // baffi
    ell(ctx, 2, -88, 16, 6, '#6a5a4a'); rr(ctx, 6, -90, 16, 5, 2, '#6a5a4a'); // coppola
    ctx.fillStyle = 'rgba(100,140,60,0.6)'; ctx.beginPath(); ctx.arc(-6, -46, 4, 0, TAU); ctx.fill();
  } else if (id === 'giostra') {
    // piattaforma girevole vista dall'alto
    const R = b.r, rot = b.spin;
    shadow(ctx, 0, 8, R * 1.05, 0.5);
    ctx.save(); ctx.scale(1, 0.62);
    ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.fillStyle = C('#5a3a5a'); ctx.fill(); stroke(ctx, 3);
    for (let i = 0; i < 12; i++) { ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, R - 4, rot + i * TAU / 12, rot + (i + 1) * TAU / 12); ctx.closePath(); ctx.fillStyle = C(i % 2 ? '#ff5fa8' : '#ffe14a'); ctx.fill(); }
    ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); stroke(ctx, 3);
    ctx.restore();
    // palo centrale
    rr(ctx, -5, -70, 10, 70, 3, '#d8d8e8');
    ctx.beginPath(); ctx.moveTo(-40, -70); ctx.lineTo(0, -96); ctx.lineTo(40, -70); ctx.closePath(); ctx.fillStyle = C('#ff3a6a'); ctx.fill(); stroke(ctx);
    // cavallini e bimbi
    const kids = b.kids || [];
    const sorted = kids.map((k, i) => ({ k, i, a: rot + i * TAU / kids.length })).sort((p, q) => Math.sin(p.a) - Math.sin(q.a));
    for (const { k, a } of sorted) {
      if (!k.alive) continue;
      const x = Math.cos(a) * R * 0.68, y = Math.sin(a) * R * 0.68 * 0.62, bob = Math.sin(t * 5 + a) * 5;
      ctx.save(); ctx.translate(x, y - 10 + bob);
      line(ctx, 0, -50, 0, 6, '#ccc', 2);
      ell(ctx, 0, -6, 15, 8, k.color);
      ell(ctx, Math.cos(a + 1.6) * 12, -16, 6, 8, k.color);
      rr(ctx, -6, -30, 12, 18, 4, k.shirt);
      ell(ctx, 0, -38, 8, 8, '#9ab884');
      ctx.fillStyle = k.hurt > 0 ? '#fff' : '#ffdd33'; ctx.beginPath(); ctx.arc(-3, -39, 1.8, 0, TAU); ctx.arc(3, -39, 1.8, 0, TAU); ctx.fill();
      ctx.restore();
    }
  } else if (id === 'guardiaforesta') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    rr(ctx, -13 + wob * 5, -22, 11, 22, 3, '#3a4a2a'); rr(ctx, 2 - wob * 5, -22, 11, 22, 3, '#2e3c22');
    ell(ctx, -7 + wob * 5, -1, 8, 4, '#2a1a10'); ell(ctx, 8 - wob * 5, -1, 8, 4, '#2a1a10');
    rr(ctx, -20, -64, 40, 44, 10, '#4a6a34');
    ctx.fillStyle = C('#ffd54a'); ctx.fillRect(-14, -58, 7, 7);
    ctx.fillStyle = C('#3a2a1a'); ctx.fillRect(-20, -30, 40, 5);
    // fucile
    line(ctx, -10, -48, 46, -54, '#4a2a1a', 5); line(ctx, 20, -53, 56, -56, '#333', 3);
    line(ctx, 12, -56, 26, -48, '#7f9a70', 8);
    ell(ctx, 4, -78, 15, 14, '#86a07a');
    ctx.fillStyle = C('#3a2a1a'); ctx.fillRect(4, -72, 16, 4); // baffi
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(9, -80, 2.2, 0, TAU); ctx.arc(16, -80, 2, 0, TAU); ctx.fill();
    ell(ctx, 3, -89, 26, 6, '#6a5a3a'); ell(ctx, 3, -94, 13, 9, '#6a5a3a');
    ctx.fillStyle = C('#3a8a3a'); ctx.fillRect(-9, -94, 24, 3);
  } else if (id === 'cassiera') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    rr(ctx, -12 + wob * 4, -22, 10, 22, 3, '#2a2a34'); rr(ctx, 2 - wob * 4, -22, 10, 22, 3, '#22222c');
    ctx.beginPath(); ctx.moveTo(-18, -64); ctx.lineTo(18, -64); ctx.lineTo(22, -18); ctx.lineTo(-22, -18); ctx.closePath(); ctx.fillStyle = C('#e8442a'); ctx.fill(); stroke(ctx);
    rr(ctx, -6, -58, 14, 8, 2, '#f4f4f4'); ctx.fillStyle = '#e8442a'; ctx.font = 'bold 5px sans-serif'; ctx.fillText('CASSA 4', -5, -52);
    line(ctx, 14, -58, 36, -48, '#86a07a', 7);
    rr(ctx, 30, -56, 20, 12, 3, '#222'); // scanner
    glowDot(ctx, 52, -50, 16, 'rgba(255,40,40,0.9)');
    line(ctx, -14, -58, -30, -40 + wob * 4, '#86a07a', 7);
    ell(ctx, 3, -77, 14, 14, '#90a882');
    // capelli spettinati
    ctx.fillStyle = C('#d0a030');
    for (let i = 0; i < 9; i++) { const a = Math.PI + i * 0.38; ctx.beginPath(); ctx.ellipse(3 + Math.cos(a) * 14, -79 + Math.sin(a) * 14, 7, 4, a, 0, TAU); ctx.fill(); }
    ell(ctx, -6, -96, 9, 8, '#d0a030');
    ctx.strokeStyle = C('#ff3aa0'); ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(8, -78, 4, 0, TAU); ctx.arc(16, -78, 4, 0, TAU); ctx.stroke();
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(8, -78, 2, 0, TAU); ctx.arc(16, -78, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = C('#c0204a'); ctx.fillRect(6, -70, 10, 3);
  } else if (id === 'polpo') {
    const R = b.r;
    // tentacoli
    for (let i = 0; i < 8; i++) {
      const a = i / 8 * TAU + Math.sin(t * 2 + i) * 0.2;
      const len = R * 1.6 + Math.sin(t * 3 + i * 2) * 10;
      ctx.beginPath(); ctx.moveTo(Math.cos(a) * R * 0.5, Math.sin(a) * R * 0.35);
      const mx = Math.cos(a + 0.4 * Math.sin(t * 2 + i)) * len * 0.6, my = Math.sin(a + 0.4 * Math.sin(t * 2 + i)) * len * 0.45;
      ctx.quadraticCurveTo(mx, my, Math.cos(a) * len, Math.sin(a) * len * 0.62);
      ctx.lineCap = 'round'; ctx.lineWidth = 17; ctx.strokeStyle = INK; ctx.stroke(); ctx.lineWidth = 13; ctx.strokeStyle = C('#e0503a'); ctx.stroke();
      ctx.lineWidth = 4; ctx.strokeStyle = C('#ffb0a0'); ctx.setLineDash([2, 8]); ctx.stroke(); ctx.setLineDash([]);
    }
    ctx.save(); ctx.translate(0, -R * 0.4);
    ell(ctx, 0, -R * 0.3, R * 0.8, R * 0.95, '#e8583e');
    ctx.fillStyle = 'rgba(255,255,255,0.25)'; ctx.beginPath(); ctx.ellipse(-R * 0.3, -R * 0.75, R * 0.2, R * 0.3, -0.4, 0, TAU); ctx.fill();
    // canottiera da bagnino
    ctx.beginPath(); ctx.moveTo(-R * 0.7, R * 0.05); ctx.lineTo(R * 0.7, R * 0.05); ctx.lineTo(R * 0.6, R * 0.5); ctx.lineTo(-R * 0.6, R * 0.5); ctx.closePath(); ctx.fillStyle = C('#e81a2a'); ctx.fill(); stroke(ctx);
    ctx.fillStyle = '#fff'; ctx.font = `900 ${R * 0.22}px sans-serif`; ctx.textAlign = 'center'; ctx.fillText('SALVATAGGIO', 0, R * 0.36);
    rr(ctx, -R * 0.55, -R * 0.45, R * 1.1, R * 0.28, 8, '#111'); // occhiali da sole
    ctx.fillStyle = eye(b); ctx.fillRect(-R * 0.4, -R * 0.38, R * 0.25, 4); ctx.fillRect(R * 0.15, -R * 0.38, R * 0.25, 4);
    line(ctx, R * 0.1, -R * 0.05, R * 0.4, R * 0.05, '#ffd21a', 4); ell(ctx, R * 0.45, R * 0.05, 6, 5, '#e0e0e0'); // fischietto
    ctx.restore();
  } else if (id === 'casaro') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    rr(ctx, -14 + wob * 5, -24, 12, 24, 3, '#e8e8e0'); rr(ctx, 2 - wob * 5, -24, 12, 24, 3, '#d8d8d0');
    ell(ctx, -8 + wob * 5, -1, 9, 4, '#f4f4f4'); ell(ctx, 8 - wob * 5, -1, 9, 4, '#f4f4f4');
    rr(ctx, -26, -72, 52, 52, 12, '#f8f6ee'); rr(ctx, -18, -62, 36, 40, 6, '#e8e0c8');
    ctx.fillStyle = 'rgba(220,200,120,0.6)'; ctx.beginPath(); ctx.arc(-8, -40, 5, 0, TAU); ctx.arc(10, -50, 4, 0, TAU); ctx.fill();
    // forma sotto il braccio
    line(ctx, -20, -64, -34, -44, '#8fa47e', 10); ell(ctx, -36, -36, 20, 14, '#d8a840'); ell(ctx, -36, -40, 20, 12, '#f0d080');
    // spino gigante
    line(ctx, 20, -64, 38, -54 + wob * 3, '#8fa47e', 10); line(ctx, 38, -54, 58, -100, '#b0b8c0', 4);
    ctx.strokeStyle = C('#c8d0d8'); ctx.lineWidth = 2.5; for (let i = -2; i <= 2; i++) { ctx.beginPath(); ctx.ellipse(62, -112, 7 + Math.abs(i) * 2, 16, 0.4 + i * 0.25 + (b.windup ? t * 20 : 0), 0, TAU); ctx.stroke(); }
    ell(ctx, 4, -88, 17, 16, '#8fa47e');
    ctx.fillStyle = C('#6a4a2a'); ctx.beginPath(); ctx.moveTo(-4, -80); ctx.quadraticCurveTo(8, -74, 20, -80); ctx.quadraticCurveTo(24, -76, 18, -72); ctx.quadraticCurveTo(8, -70, -2, -73); ctx.fill();
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(8, -92, 2.4, 0, TAU); ctx.arc(17, -92, 2.2, 0, TAU); ctx.fill();
    ell(ctx, 2, -104, 19, 9, '#f8f6ee'); rr(ctx, -12, -116, 28, 14, 6, '#f8f6ee');
    if (b.phase > 1) glowDot(ctx, 0, -60, 60, 'rgba(255,220,100,0.3)');
  } else if (id === 'liscio') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    if (b.spin) ctx.rotate(Math.sin(b.spin) * 0.08);
    rr(ctx, -14 + wob * 5, -24, 12, 24, 3, '#1a1a2a'); rr(ctx, 2 - wob * 5, -24, 12, 24, 3, '#14141f');
    ell(ctx, -8 + wob * 5, -1, 9, 4, '#f4f4f4'); ell(ctx, 8 - wob * 5, -1, 9, 4, '#f4f4f4');
    rr(ctx, -24, -70, 48, 50, 12, '#b02a8a');
    ctx.fillStyle = 'rgba(255,255,255,0.7)'; for (let i = 0; i < 14; i++) { const x = -20 + (i * 37) % 40, y = -66 + (i * 23) % 44; if (Math.sin(t * 8 + i) > 0.2) ctx.fillRect(x, y, 2.5, 2.5); }
    ctx.fillStyle = C('#f4f4f4'); ctx.beginPath(); ctx.moveTo(-6, -70); ctx.lineTo(6, -70); ctx.lineTo(0, -56); ctx.fill();
    ctx.fillStyle = C('#111'); ctx.beginPath(); ctx.moveTo(-6, -66); ctx.lineTo(0, -62); ctx.lineTo(6, -66); ctx.lineTo(6, -60); ctx.lineTo(0, -62); ctx.lineTo(-6, -60); ctx.fill();
    // microfono
    line(ctx, 18, -62, 34, -70 + wob * 3, '#b02a8a', 9); line(ctx, 34, -70, 40, -84, '#333', 3); ell(ctx, 41, -88, 5, 6, '#888');
    line(ctx, -18, -62, -34, -44, '#b02a8a', 9);
    ell(ctx, 4, -86, 16, 15, '#93a585');
    // ciuffo
    ctx.fillStyle = C('#1a1a1a'); ctx.beginPath(); ctx.moveTo(-12, -90); ctx.quadraticCurveTo(-6, -116, 22, -108); ctx.quadraticCurveTo(14, -98, 18, -94); ctx.quadraticCurveTo(4, -100, -12, -90); ctx.fill();
    ctx.fillRect(-12, -92, 6, 14);
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(9, -88, 2.2, 0, TAU); ctx.arc(17, -88, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = C('#f4f4f4'); ctx.fillRect(8, -78, 12, 3);
    if (b.phase >= 2) glowDot(ctx, 0, -60, 70, `rgba(${Math.sin(t * 6) > 0 ? '255,100,210' : '120,210,255'},0.35)`);
  } else if (id === 'verro') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    const pink = '#d8909a', dark = '#a8606a';
    if (b.phase >= 3) glowDot(ctx, 0, -50, 80, 'rgba(150,255,80,0.35)');
    // zampe
    rr(ctx, -20 + wob * 5, -26, 14, 26, 4, dark); rr(ctx, 6 - wob * 5, -26, 14, 26, 4, dark);
    ell(ctx, -13 + wob * 5, -1, 9, 4, '#3a2a2a'); ell(ctx, 13 - wob * 5, -1, 9, 4, '#3a2a2a');
    // pancione
    ell(ctx, 0, -50, 34, 32, pink);
    ell(ctx, 4, -44, 20, 18, '#e8b0b8', 0, true);
    // setole
    ctx.fillStyle = C('#5a3a3a'); for (let i = 0; i < 7; i++) { ctx.beginPath(); ctx.moveTo(-26 + i * 6, -78 + Math.abs(i - 3) * 2); ctx.lineTo(-22 + i * 6, -92 + Math.abs(i - 3) * 2); ctx.lineTo(-18 + i * 6, -78 + Math.abs(i - 3) * 2); ctx.fill(); }
    // pustole
    for (const [x, y, r] of [[-18, -60, 5], [-8, -30, 4], [20, -64, 4], [-24, -40, 3.5]]) { glowDot(ctx, x, y, r * 3, 'rgba(150,255,80,0.6)'); ell(ctx, x, y, r, r, '#a8ff5a'); }
    // braccia/zampe anteriori
    line(ctx, 22, -62, 42, -46 + wob * 3, dark, 10); ell(ctx, 44, -44, 6, 5, '#3a2a2a');
    line(ctx, -24, -62, -36, -40, dark, 10);
    // testa
    ell(ctx, 18, -86, 22, 19, pink);
    ctx.beginPath(); ctx.moveTo(4, -100); ctx.lineTo(0, -120); ctx.lineTo(16, -104); ctx.closePath(); ctx.fillStyle = C(dark); ctx.fill(); stroke(ctx);
    rr(ctx, 0, -118, 10, 8, 2, '#ffd21a'); ctx.fillStyle = '#222'; ctx.font = 'bold 7px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('0', 5, -112);
    ell(ctx, 38, -82, 9, 8, '#c07880'); ctx.fillStyle = '#4a2a2a'; ctx.fillRect(35, -84, 2.5, 4); ctx.fillRect(40, -84, 2.5, 4);
    // zanne
    ctx.fillStyle = C('#f4efe0'); ctx.beginPath(); ctx.moveTo(28, -74); ctx.lineTo(34, -92); ctx.lineTo(32, -74); ctx.fill(); ctx.beginPath(); ctx.moveTo(40, -74); ctx.lineTo(48, -90); ctx.lineTo(44, -73); ctx.fill();
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(22, -92, 3, 0, TAU); ctx.arc(31, -93, 2.5, 0, TAU); ctx.fill();
    glowDot(ctx, 26, -92, 14, b.windup ? 'rgba(255,40,40,0.8)' : 'rgba(255,220,60,0.6)');
    ctx.fillStyle = C('#5a1a2a'); ctx.fillRect(22, -76, 12, 3);
  } else if (id === 'sindaco') {
    ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
    rr(ctx, -14 + wob * 5, -24, 12, 24, 3, '#1a1a24'); rr(ctx, 2 - wob * 5, -24, 12, 24, 3, '#14141c');
    ell(ctx, -8 + wob * 5, -1, 9, 4, '#0a0a0a'); ell(ctx, 8 - wob * 5, -1, 9, 4, '#0a0a0a');
    rr(ctx, -24, -70, 48, 50, 12, '#22243a');
    ctx.fillStyle = C('#f4f4f4'); ctx.beginPath(); ctx.moveTo(-6, -70); ctx.lineTo(6, -70); ctx.lineTo(0, -54); ctx.fill();
    // fascia tricolore
    ctx.save(); ctx.beginPath(); ctx.rect(-24, -70, 48, 50); ctx.clip();
    ctx.translate(0, -45); ctx.rotate(-0.75);
    ctx.fillStyle = C('#1a9a4a'); ctx.fillRect(-40, -10, 80, 7); ctx.fillStyle = C('#f4f4f4'); ctx.fillRect(-40, -3, 80, 7); ctx.fillStyle = C('#d81a2a'); ctx.fillRect(-40, 4, 80, 7);
    ctx.restore();
    // mano con antidoto
    line(ctx, 18, -62, 38, -56, '#22243a', 9);
    rr(ctx, 36, -74, 10, 20, 3, 'rgba(120,255,160,0.85)'); glowDot(ctx, 41, -64, 26, 'rgba(100,255,150,0.8)');
    line(ctx, -18, -62, -34, -40, '#22243a', 9); rr(ctx, -42, -42, 16, 14, 3, '#7a4a2a'); // timbro
    ell(ctx, 4, -86, 17, 16, '#93a585');
    ctx.fillStyle = C('#d8d8d8'); ctx.beginPath(); ctx.arc(4, -92, 16, Math.PI * 1.1, -0.1); ctx.fill(); // capelli grigi
    ctx.strokeStyle = C('#111'); ctx.lineWidth = 2; ctx.strokeRect(6, -92, 8, 6); ctx.strokeRect(15, -92, 7, 6);
    ctx.fillStyle = eye(b); ctx.beginPath(); ctx.arc(10, -89, 2, 0, TAU); ctx.arc(18, -89, 2, 0, TAU); ctx.fill();
    ctx.fillStyle = C('#3a1a1a'); ctx.fillRect(8, -78, 12, 3);
    if (b.phase >= 3) glowDot(ctx, 0, -60, 70, 'rgba(255,60,40,0.35)');
  }
  ctx.restore();
}
function eye(b) { return b.windup ? '#ff2a2a' : '#ffdd33'; }
// boss renderizzati in Blender (tools/boss.py); gli effetti di fase restano disegnati via codice
function drawBossSprite(ctx, b, t, sc, fl) {
  const id = b.id, k = 'boss_' + id, fla = !!_flash;
  if (id === 'giostra') {
    const P6 = TAU / 6, f = (((b.spin % P6) + P6) % P6) / P6 * 6, R = b.r;
    shadow(ctx, 0, 8, R * 1.05, 0.5);
    SPR.draw(ctx, k, 'spin', f, 0, 0, R / 70, false, fla);
    const kids = b.kids || [];
    const sorted = kids.map((kd, i) => ({ kd, a: b.spin + i * TAU / kids.length })).sort((p, q) => Math.sin(p.a) - Math.sin(q.a));
    for (const { kd, a } of sorted) {
      if (!kd.alive) continue;
      const x = Math.cos(a) * R * 0.68, y = Math.sin(a) * R * 0.68 * 0.62, bob = Math.sin(t * 5 + a) * 5;
      line(ctx, x, y - 68, x, y - 4, '#d8c890', 3);
      if (SPR.has('cavallino')) SPR.draw(ctx, 'cavallino', 'move', 0, x, y - 8 + bob, 0.9, Math.sin(a) > 0, fla || kd.hurt > 0);
    }
    return;
  }
  if (id === 'polpo') {
    SPR.draw(ctx, k, b.windup ? 'windup' : 'idle', b.windup ? t * 6 : t * 7, 0, 0, b.r / 52, false, fla);
    return;
  }
  const anim = b.windup ? 'windup' : b.moving ? 'walk' : 'idle';
  const f = anim === 'walk' ? b.walk / TAU * 8 : anim === 'windup' ? t * 6 : t * 5;
  ctx.save();
  if (id === 'liscio' && b.spin) ctx.rotate(Math.sin(b.spin) * 0.08);
  SPR.draw(ctx, k, anim, f, b.windup ? rand(-1.5, 1.5) : 0, 0, sc, fl, fla, b.squash || 0);
  ctx.restore();
  ctx.scale(sc, sc); if (fl) ctx.scale(-1, 1);
  if (id === 'poliziotto' && b.phase > 1) glowDot(ctx, 0, -104, 26 + Math.sin(t * 20) * 6, Math.sin(t * 10) > 0 ? 'rgba(255,40,40,0.9)' : 'rgba(40,80,255,0.9)');
  else if (id === 'casaro' && b.phase > 1) glowDot(ctx, 0, -60, 60, 'rgba(255,220,100,0.3)');
  else if (id === 'liscio' && b.phase >= 2) glowDot(ctx, 0, -60, 70, `rgba(${Math.sin(t * 6) > 0 ? '255,100,210' : '120,210,255'},0.35)`);
  else if (id === 'verro' && b.phase >= 3) glowDot(ctx, 0, -50, 80, 'rgba(150,255,80,0.35)');
  else if (id === 'sindaco') { if (b.phase >= 3) glowDot(ctx, 0, -60, 70, 'rgba(255,60,40,0.35)'); }
}

// ============================================================
//  OGGETTI DI SCENA
// ============================================================
const PROPS = {
  car: { shape: 'rect', w: 130, h: 62, draw(ctx, o) {
    const c = o.color;
    rr(ctx, o.x, o.y + 18, o.w, o.h - 10, 12, shade(c, -0.45));
    rr(ctx, o.x, o.y, o.w, o.h - 8, 14, c);
    rr(ctx, o.x + 30, o.y + 6, o.w - 56, o.h - 22, 8, '#26324a');
    ctx.fillStyle = 'rgba(160,200,255,0.25)'; ctx.fillRect(o.x + 34, o.y + 9, 20, o.h - 30);
    if (o.burnt) { ctx.fillStyle = 'rgba(20,10,10,0.55)'; ctx.beginPath(); ctx.ellipse(o.x + o.w * 0.3, o.y + 20, 30, 18, 0, 0, TAU); ctx.fill(); }
    ctx.fillStyle = '#ffe9a0'; ctx.fillRect(o.x + o.w - 6, o.y + 8, 4, 8); ctx.fillRect(o.x + o.w - 6, o.y + o.h - 24, 4, 8);
  } },
  hedge: { shape: 'rect', w: 150, h: 42, draw(ctx, o) {
    rr(ctx, o.x, o.y + 10, o.w, o.h, 14, '#1e3a1e');
    for (let i = 0; i < o.w; i += 22) ell(ctx, o.x + 12 + i, o.y + 10, 16, 14, i % 44 ? '#2f5a2a' : '#356a30');
  } },
  bin: { shape: 'rect', w: 56, h: 42, draw(ctx, o) {
    rr(ctx, o.x, o.y + 8, o.w, o.h, 4, '#2a4a3a'); rr(ctx, o.x - 3, o.y, o.w + 6, 14, 4, '#3a6a4a');
    ctx.fillStyle = '#ddd'; ctx.fillRect(o.x + 10, o.y + 22, 20, 3);
  } },
  tree: { shape: 'circle', r: 22, canopy: 75, draw(ctx, o) { rr(ctx, o.x - 10, o.y - 30, 20, 34, 5, '#4a3020'); }, over(ctx, o, t) {
    const sw = Math.sin(t + o.x) * 3;
    ctx.save(); ctx.globalAlpha = o.fade ?? 0.92;
    ell(ctx, o.x + sw, o.y - 75, o.canopy, o.canopy * 0.8, o.leaf || '#28502a');
    ell(ctx, o.x - 22 + sw, o.y - 92, o.canopy * 0.55, o.canopy * 0.45, shade(o.leaf || '#28502a', 0.15), 0, true);
    ell(ctx, o.x + 26 + sw, o.y - 70, o.canopy * 0.45, o.canopy * 0.4, shade(o.leaf || '#28502a', -0.1), 0, true);
    ctx.restore();
  } },
  lamp: { shape: 'circle', r: 9, light: true, draw(ctx, o) { rr(ctx, o.x - 4, o.y - 110, 8, 112, 3, '#2a2a34'); }, over(ctx, o) {
    rr(ctx, o.x - 14, o.y - 120, 28, 10, 4, '#2a2a34'); glowDot(ctx, o.x, o.y - 108, 40, 'rgba(255,210,140,0.7)');
  } },
  cone: { shape: 'circle', r: 13, low: true, draw(ctx, o) {
    ctx.beginPath(); ctx.moveTo(o.x - 14, o.y + 4); ctx.lineTo(o.x, o.y - 30); ctx.lineTo(o.x + 14, o.y + 4); ctx.closePath(); ctx.fillStyle = '#ff6a1a'; ctx.fill(); stroke(ctx);
    ctx.fillStyle = '#fff'; ctx.fillRect(o.x - 8, o.y - 12, 16, 5);
  } },
  barrier: { shape: 'rect', w: 120, h: 22, low: true, draw(ctx, o) {
    rr(ctx, o.x, o.y - 14, o.w, 20, 3, '#f4f4f4');
    ctx.save(); ctx.beginPath(); ctx.rect(o.x, o.y - 14, o.w, 20); ctx.clip(); ctx.fillStyle = '#e02020';
    for (let i = -20; i < o.w; i += 26) { ctx.beginPath(); ctx.moveTo(o.x + i, o.y + 6); ctx.lineTo(o.x + i + 12, o.y + 6); ctx.lineTo(o.x + i + 32, o.y - 14); ctx.lineTo(o.x + i + 20, o.y - 14); ctx.fill(); }
    ctx.restore(); rr(ctx, o.x + 8, o.y + 4, 8, 16, 2, '#555'); rr(ctx, o.x + o.w - 16, o.y + 4, 8, 16, 2, '#555');
  } },
  bench: { shape: 'rect', w: 96, h: 30, low: true, draw(ctx, o) {
    rr(ctx, o.x, o.y - 6, o.w, 16, 3, '#7a5030'); rr(ctx, o.x, o.y - 22, o.w, 10, 3, '#8a6040');
    rr(ctx, o.x + 6, o.y + 8, 6, 14, 2, '#333'); rr(ctx, o.x + o.w - 12, o.y + 8, 6, 14, 2, '#333');
  } },
  scaffold: { shape: 'rect', w: 130, h: 70, draw(ctx, o) {
    ctx.fillStyle = 'rgba(30,60,140,0.55)'; ctx.fillRect(o.x, o.y - 80, o.w, o.h + 80);
    ctx.strokeStyle = '#9aa'; ctx.lineWidth = 4;
    for (let i = 0; i <= 2; i++) { const xx = o.x + i * o.w / 2; ctx.beginPath(); ctx.moveTo(xx, o.y + o.h); ctx.lineTo(xx, o.y - 80); ctx.stroke(); }
    for (let j = 0; j < 3; j++) { const yy = o.y + o.h - j * 55; ctx.beginPath(); ctx.moveTo(o.x, yy); ctx.lineTo(o.x + o.w, yy); ctx.stroke(); }
    ctx.beginPath(); ctx.moveTo(o.x, o.y + o.h); ctx.lineTo(o.x + o.w, o.y - 80); ctx.stroke();
    rr(ctx, o.x - 4, o.y - 30, o.w + 8, 10, 2, '#a07040');
  } },
  table: { shape: 'circle', r: 24, low: true, draw(ctx, o) {
    for (let i = 0; i < 3; i++) { const a = i * 2.1; rr(ctx, o.x + Math.cos(a) * 30 - 8, o.y + Math.sin(a) * 20 - 10, 16, 16, 4, '#b04040'); }
    rr(ctx, o.x - 3, o.y - 22, 6, 24, 2, '#333'); ell(ctx, o.x, o.y - 24, 24, 12, '#e8e0d0');
  } },
  slide: { shape: 'rect', w: 60, h: 140, draw(ctx, o) {
    rr(ctx, o.x, o.y + o.h - 50, o.w, 50, 6, '#3a7ad0');
    ctx.beginPath(); ctx.moveTo(o.x + 8, o.y + o.h - 40); ctx.lineTo(o.x + 14, o.y); ctx.lineTo(o.x + o.w - 14, o.y); ctx.lineTo(o.x + o.w - 8, o.y + o.h - 40); ctx.closePath();
    ctx.fillStyle = '#ffd23a'; ctx.fill(); stroke(ctx);
    ctx.fillStyle = 'rgba(255,255,255,0.3)'; ctx.fillRect(o.x + 22, o.y + 10, 6, o.h - 60);
  } },
  swing: { shape: 'rect', w: 150, h: 26, draw(ctx, o, t) {
    line(ctx, o.x + 6, o.y + 20, o.x + 16, o.y - 80, '#d04040', 5); line(ctx, o.x + o.w - 6, o.y + 20, o.x + o.w - 16, o.y - 80, '#d04040', 5);
    line(ctx, o.x + 16, o.y - 80, o.x + o.w - 16, o.y - 80, '#d04040', 5);
    for (const k of [0.33, 0.66]) { const sx = o.x + o.w * k + Math.sin(t * 2 + k * 5) * 10; ctx.strokeStyle = '#999'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(o.x + o.w * k, o.y - 80); ctx.lineTo(sx, o.y - 12); ctx.stroke(); rr(ctx, sx - 12, o.y - 14, 24, 6, 2, '#222'); }
  } },
  sandbox: { shape: 'rect', w: 160, h: 110, walkable: true, floor: true, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 6, '#a0743a'); rr(ctx, o.x + 8, o.y + 8, o.w - 16, o.h - 16, 4, '#d8b878', true);
    ell(ctx, o.x + 50, o.y + 50, 14, 8, '#c0a060', 0, true); rr(ctx, o.x + 100, o.y + 40, 18, 16, 3, '#ff3a3a');
  } },
  pond: { shape: 'circle', r: 130, water: true, floor: true, draw(ctx, o, t) {
    ell(ctx, o.x, o.y, o.r + 10, o.r * 0.85 + 10, '#3a4a2a', 0, true);
    const g = ctx.createRadialGradient(o.x, o.y, 10, o.x, o.y, o.r);
    g.addColorStop(0, '#1a4a5a'); g.addColorStop(1, '#0e2a38');
    ctx.beginPath(); ctx.ellipse(o.x, o.y, o.r, o.r * 0.85, 0, 0, TAU); ctx.fillStyle = g; ctx.fill(); stroke(ctx, 3);
    ctx.strokeStyle = 'rgba(150,220,230,0.25)'; ctx.lineWidth = 2;
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.ellipse(o.x + Math.sin(t + i) * 20, o.y + i * 20 - 20, 30 + ((t * 20 + i * 15) % 40), 8, 0, 0, TAU); ctx.stroke(); }
    ctx.fillStyle = 'rgba(80,180,80,0.6)'; for (let i = 0; i < 5; i++) { ctx.beginPath(); ctx.ellipse(o.x - 60 + i * 30, o.y + 30 + (i % 2) * 25, 9, 6, 0, 0, TAU); ctx.fill(); }
  } },
  reeds: { shape: 'circle', r: 14, low: true, walkable: true, draw(ctx, o, t) {
    for (let i = 0; i < 7; i++) { const x = o.x - 14 + i * 5, s = Math.sin(t * 2 + i) * 3; line(ctx, x, o.y, x + s, o.y - 34 - (i % 3) * 6, '#5a7a2a', 2); if (i % 2) ell(ctx, x + s, o.y - 36 - (i % 3) * 6, 2.5, 6, '#5a3a1a', 0, true); }
  } },
  log: { shape: 'rect', w: 120, h: 30, low: true, draw(ctx, o) {
    rr(ctx, o.x, o.y - 10, o.w, 30, 14, '#6a4a2a'); ell(ctx, o.x + o.w - 6, o.y + 5, 10, 14, '#a08050');
    ctx.strokeStyle = '#5a3a1a'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(o.x + 14, o.y - 2); ctx.lineTo(o.x + 80, o.y - 2); ctx.stroke();
  } },
  shelf: { shape: 'rect', w: 230, h: 46, draw(ctx, o) {
    rr(ctx, o.x, o.y - 60, o.w, o.h + 60, 4, '#c8ccd4');
    rr(ctx, o.x, o.y + o.h - 14, o.w, 14, 2, '#8a8e98');
    const cols = ['#e83a3a', '#3a7ae8', '#ffd23a', '#3ac06a', '#ff8a2a', '#f4f4f4'];
    for (let r = 0; r < 3; r++) for (let i = 0; i < o.w - 12; i += 14) {
      if ((i * 7 + r * 13 + o.seed) % 5 === 0) continue;
      ctx.fillStyle = cols[(i + r * 3 + o.seed) % cols.length]; ctx.fillRect(o.x + 6 + i, o.y - 52 + r * 26, 11, 18);
    }
    ctx.fillStyle = '#9aa0aa'; for (let r = 0; r < 3; r++) ctx.fillRect(o.x, o.y - 34 + r * 26, o.w, 3);
  } },
  freezer: { shape: 'rect', w: 150, h: 64, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 6, '#e8eef4'); rr(ctx, o.x + 8, o.y + 6, o.w - 16, o.h - 18, 4, '#9ad8f0');
    ctx.fillStyle = 'rgba(255,255,255,0.5)'; ctx.fillRect(o.x + 14, o.y + 10, 30, 5);
    glowDot(ctx, o.x + o.w / 2, o.y + 28, 60, 'rgba(120,200,255,0.25)');
  } },
  pallet: { shape: 'rect', w: 72, h: 72, draw(ctx, o) {
    rr(ctx, o.x, o.y + o.h - 12, o.w, 12, 2, '#a07a40');
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) rr(ctx, o.x + i * 36, o.y - 10 + j * 30, 34, 30, 2, '#c8a060');
    ctx.fillStyle = '#7a5a2a'; ctx.font = 'bold 9px sans-serif'; ctx.fillText('ACQUA', o.x + 6, o.y + 8);
  } },
  checkout: { shape: 'rect', w: 140, h: 52, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 5, '#3a3a44'); rr(ctx, o.x + 6, o.y + 8, o.w - 50, o.h - 20, 3, '#1a1a1a');
    rr(ctx, o.x + o.w - 40, o.y - 20, 34, 30, 4, '#555'); ctx.fillStyle = '#5aff7a'; ctx.fillRect(o.x + o.w - 34, o.y - 14, 22, 10);
  } },
  pool: { shape: 'rect', w: 520, h: 250, water: true, floor: true, draw(ctx, o, t) {
    rr(ctx, o.x - 14, o.y - 14, o.w + 28, o.h + 28, 10, '#e8f4f8');
    const g = ctx.createLinearGradient(o.x, o.y, o.x, o.y + o.h); g.addColorStop(0, '#2ab0d8'); g.addColorStop(1, '#0a6a9a');
    ctx.fillStyle = g; ctx.fillRect(o.x, o.y, o.w, o.h);
    ctx.strokeStyle = 'rgba(255,255,255,0.18)'; ctx.lineWidth = 2;
    for (let i = 0; i < 8; i++) { ctx.beginPath(); for (let x = 0; x <= o.w; x += 20) ctx.lineTo(o.x + x, o.y + 15 + i * (o.h / 8) + Math.sin(x * 0.05 + t * 2 + i) * 4); ctx.stroke(); }
    for (let k = 1; k < 4; k++) { const yy = o.y + o.h * k / 4; ctx.setLineDash([10, 10]); ctx.strokeStyle = k % 2 ? '#ff3a3a' : '#ffffff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(o.x, yy); ctx.lineTo(o.x + o.w, yy); ctx.stroke(); ctx.setLineDash([]); }
    ctx.fillStyle = 'rgba(80,200,80,0.25)'; ctx.fillRect(o.x, o.y, o.w, o.h);
  } },
  chair: { shape: 'circle', r: 18, draw(ctx, o) {
    line(ctx, o.x - 14, o.y, o.x - 8, o.y - 80, '#f4f4f4', 4); line(ctx, o.x + 14, o.y, o.x + 8, o.y - 80, '#f4f4f4', 4);
    rr(ctx, o.x - 16, o.y - 90, 32, 12, 3, '#e81a2a'); rr(ctx, o.x - 16, o.y - 110, 32, 22, 3, '#f4f4f4');
  } },
  deckchair: { shape: 'rect', w: 44, h: 86, low: true, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 6, '#f4f4f4'); ctx.fillStyle = '#3ab0e8'; for (let i = 0; i < 5; i++) ctx.fillRect(o.x + 4, o.y + 6 + i * 16, o.w - 8, 7);
  } },
  umbrella: { shape: 'circle', r: 8, draw(ctx, o) { rr(ctx, o.x - 3, o.y - 90, 6, 92, 2, '#ddd'); }, over(ctx, o) {
    ctx.save(); ctx.globalAlpha = 0.93;
    for (let i = 0; i < 8; i++) { ctx.beginPath(); ctx.moveTo(o.x, o.y - 100); ctx.arc(o.x, o.y - 100, 70, i * TAU / 8, (i + 1) * TAU / 8); ctx.closePath(); ctx.fillStyle = i % 2 ? '#ff4a3a' : '#f8f4e8'; ctx.fill(); stroke(ctx, 1.5); }
    ctx.restore();
  } },
  desk: { shape: 'rect', w: 120, h: 60, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 4, '#6a4428'); rr(ctx, o.x, o.y + o.h - 10, o.w, 10, 2, '#4a2e1a');
    for (let i = 0; i < 4; i++) rr(ctx, o.x + 8 + i * 4, o.y + 8 - i * 4, 34, 24, 1, '#f4efe0');
    rr(ctx, o.x + 70, o.y - 24, 38, 30, 3, '#d8d8d0'); ctx.fillStyle = '#2a5a8a'; ctx.fillRect(o.x + 74, o.y - 20, 30, 20);
  } },
  cabinet: { shape: 'rect', w: 64, h: 44, draw(ctx, o) {
    rr(ctx, o.x, o.y - 50, o.w, o.h + 50, 4, '#7a8088');
    for (let i = 0; i < 3; i++) { rr(ctx, o.x + 6, o.y - 44 + i * 30, o.w - 12, 24, 2, '#8a9098'); ctx.fillStyle = '#333'; ctx.fillRect(o.x + o.w / 2 - 8, o.y - 34 + i * 30, 16, 3); }
  } },
  column: { shape: 'circle', r: 28, draw(ctx, o) {
    rr(ctx, o.x - 34, o.y - 10, 68, 20, 4, '#d8cfc0'); rr(ctx, o.x - 26, o.y - 150, 52, 145, 6, '#e8dfd0');
    ctx.strokeStyle = 'rgba(0,0,0,0.12)'; ctx.lineWidth = 3; for (let i = -16; i <= 16; i += 10) { ctx.beginPath(); ctx.moveTo(o.x + i, o.y - 145); ctx.lineTo(o.x + i, o.y - 12); ctx.stroke(); }
    rr(ctx, o.x - 34, o.y - 160, 68, 16, 4, '#d8cfc0');
  } },
  plant: { shape: 'circle', r: 16, draw(ctx, o) {
    rr(ctx, o.x - 15, o.y - 24, 30, 26, 5, '#a0502a');
    for (let i = 0; i < 6; i++) { const a = -Math.PI / 2 + (i - 2.5) * 0.4; ell(ctx, o.x + Math.cos(a) * 18, o.y - 30 + Math.sin(a) * 22, 6, 14, '#3a8a3a', a + Math.PI / 2); }
  } },
  fountain: { shape: 'circle', r: 72, draw(ctx, o, t) {
    ell(ctx, o.x, o.y, 80, 52, '#9a9488'); ell(ctx, o.x, o.y - 4, 68, 42, '#2a6a8a');
    ctx.strokeStyle = 'rgba(180,240,255,0.35)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(o.x, o.y - 4, 30 + (t * 20) % 35, 18 + ((t * 20) % 35) * 0.6, 0, 0, TAU); ctx.stroke();
    rr(ctx, o.x - 10, o.y - 60, 20, 56, 4, '#b8b0a0'); ell(ctx, o.x, o.y - 60, 26, 10, '#b8b0a0');
    for (let i = 0; i < 6; i++) { const a = t * 3 + i; FX.parts.length < 1500 && Math.random() < 0.08 && FX.add({ x: o.x + rand(-8, 8), y: o.y - 66, vx: rand(-40, 40), vy: rand(-80, -30), grav: 300, life: 0.6, size: 2.5, color: 'rgba(160,220,255,0.8)', add: false, drag: 0.5 }); }
  } },
  torch: { shape: 'circle', r: 10, light: true, fire: true, draw(ctx, o, t) {
    rr(ctx, o.x - 4, o.y - 60, 8, 62, 2, '#4a3020'); rr(ctx, o.x - 9, o.y - 66, 18, 10, 3, '#5a4030');
    if (Math.random() < 0.5) FX.add({ x: o.x + rand(-5, 5), y: o.y - 70, vx: rand(-10, 10), vy: rand(-90, -50), life: rand(0.3, 0.6), size: rand(3, 6), color: pick(['#ffb02a', '#ff6a1a', '#ffe08a']), drag: 1 });
  } },
  rack: { shape: 'rect', w: 90, h: 34, draw(ctx, o) {
    rr(ctx, o.x, o.y - 70, o.w, o.h + 70, 4, '#5a3a24'); rr(ctx, o.x + 6, o.y - 64, o.w - 12, o.h + 58, 3, '#3a2416');
    line(ctx, o.x + 20, o.y - 60, o.x + 20, o.y + 20, '#9aa4ae', 4); line(ctx, o.x + 45, o.y - 60, o.x + 45, o.y + 20, '#c0c8d0', 3); line(ctx, o.x + 70, o.y - 60, o.x + 70, o.y + 20, '#b8c0d0', 4);
  } },
  // botteghe di Villa Angeli (sprite da tools/negozi.py); senza sprite: bancone e insegna disegnati
  negozio: { shape: 'rect', w: 148, h: 40, draw(ctx, o) {
    const S = { armeria: ['ARMERIA', '#7a1a12'], tiro: ['TIRO A SEGNO', '#14406a'], bottega: ['BOTTEGA', '#1a5a2a'] }[o.v] || ['', '#333'];
    rr(ctx, o.x, o.y - 90, o.w, 90, 4, '#c8b8a0'); rr(ctx, o.x, o.y, o.w, o.h, 4, '#7a4a2a');
    rr(ctx, o.x + 8, o.y - 118, o.w - 16, 26, 4, S[1]); ctx.fillStyle = '#ffe9a0'; ctx.font = 'bold 14px Georgia'; ctx.textAlign = 'center'; ctx.fillText(S[0], o.x + o.w / 2, o.y - 100);
  } },
  shopdesk: { shape: 'rect', w: 160, h: 50, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 6, '#7a4a2a'); rr(ctx, o.x - 6, o.y - 8, o.w + 12, 14, 4, '#9a6a3a');
    for (let i = 0; i < 5; i++) { ell(ctx, o.x + 20 + i * 12, o.y - 6 - (i % 2) * 4, 6, 6, '#ffd23a'); }
    rr(ctx, o.x + 100, o.y - 30, 40, 28, 4, '#3a3a3a'); ctx.fillStyle = '#7aff7a'; ctx.fillRect(o.x + 106, o.y - 24, 28, 10);
  } },
  wheelrack: { shape: 'rect', w: 210, h: 44, draw(ctx, o) {
    rr(ctx, o.x, o.y - 96, o.w, o.h + 96, 3, '#7a5430');
    for (let r = 0; r < 3; r++) { ctx.fillStyle = '#5a3a20'; ctx.fillRect(o.x, o.y - 64 + r * 34, o.w, 5); for (let i = 0; i < 5; i++) { if ((i + r + o.seed) % 7 === 0) continue; const x = o.x + 24 + i * 40, y = o.y - 80 + r * 34; ell(ctx, x, y, 18, 13, '#e8c060'); ell(ctx, x, y, 13, 9, '#f4d88a', 0, true); ctx.fillStyle = 'rgba(140,90,30,0.6)'; ctx.font = 'bold 6px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('PR', x, y + 2); } }
  } },
  vat: { shape: 'circle', r: 54, draw(ctx, o, t) {
    ell(ctx, o.x, o.y, 58, 30, '#8a4a22'); rr(ctx, o.x - 58, o.y - 64, 116, 64, 10, '#c0703a'); ell(ctx, o.x, o.y - 64, 58, 26, '#d8884a'); ell(ctx, o.x, o.y - 64, 48, 20, '#f4ecd0');
    ctx.strokeStyle = 'rgba(200,180,120,0.6)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.ellipse(o.x, o.y - 64, 20 + (t * 15 + o.seed) % 26, 8 + ((t * 15 + o.seed) % 26) * 0.4, 0, 0, TAU); ctx.stroke();
    ctx.fillStyle = 'rgba(255,255,255,0.2)'; ctx.fillRect(o.x - 46, o.y - 56, 10, 46);
  } },
  milkcan: { shape: 'circle', r: 14, draw(ctx, o) { rr(ctx, o.x - 13, o.y - 40, 26, 42, 6, '#c8ccd4'); rr(ctx, o.x - 8, o.y - 50, 16, 12, 3, '#b0b4bc'); ctx.fillStyle = '#8a8e98'; ctx.fillRect(o.x - 13, o.y - 24, 26, 3); } },
  wheel: { shape: 'circle', r: 26, low: true, draw(ctx, o) { ell(ctx, o.x, o.y - 6, 28, 18, '#d0a040'); ell(ctx, o.x, o.y - 12, 28, 16, '#f0d080'); ctx.fillStyle = 'rgba(140,90,30,0.5)'; ctx.font = 'bold 8px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('PARMIGIANO', o.x, o.y - 9); } },
  stand: { shape: 'rect', w: 180, h: 56, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 4, '#8a5a30'); rr(ctx, o.x - 6, o.y - 6, o.w + 12, 14, 3, '#f4efe0');
    for (let i = 0; i < 6; i++) ell(ctx, o.x + 18 + i * 28, o.y - 6, 9, 5, i % 2 ? '#ffe0a0' : '#f0c870');
    line(ctx, o.x + 6, o.y, o.x + 6, o.y - 100, '#6a4020', 4); line(ctx, o.x + o.w - 6, o.y, o.x + o.w - 6, o.y - 100, '#6a4020', 4);
    for (let i = 0; i < 6; i++) { ctx.beginPath(); ctx.moveTo(o.x + i * 30, o.y - 104); ctx.lineTo(o.x + i * 30 + 30, o.y - 104); ctx.lineTo(o.x + i * 30 + 15, o.y - 80); ctx.closePath(); ctx.fillStyle = C(i % 2 ? '#d81a2a' : '#f4f4f4'); ctx.fill(); stroke(ctx, 1.5); }
    rr(ctx, o.x + 30, o.y - 122, o.w - 60, 20, 3, '#1a7a3a'); ctx.fillStyle = '#fff'; ctx.font = 'bold 12px Georgia'; ctx.textAlign = 'center'; ctx.fillText(['TORTELLI', 'GNOCCO FRITTO', 'LAMBRUSCO'][o.seed % 3], o.x + o.w / 2, o.y - 108);
  } },
  longtable: { shape: 'rect', w: 200, h: 40, low: true, draw(ctx, o) {
    rr(ctx, o.x, o.y, o.w, o.h, 3, '#d8d0b8'); ctx.fillStyle = 'rgba(200,40,40,0.35)'; for (let i = 0; i < o.w; i += 20) ctx.fillRect(o.x + i, o.y, 10, o.h);
    for (let i = 0; i < 5; i++) { ell(ctx, o.x + 20 + i * 40, o.y + 12, 8, 5, '#f4f4f4'); if ((i + o.seed) % 2) rr(ctx, o.x + 34 + i * 40, o.y - 10, 6, 18, 2, '#4a1a2a'); }
  } },
  speaker: { shape: 'rect', w: 60, h: 46, draw(ctx, o, t) {
    rr(ctx, o.x, o.y - 70, o.w, o.h + 70, 4, '#1a1a20'); const pul = 1 + Math.sin(t * 12 + o.seed) * 0.08;
    ell(ctx, o.x + 30, o.y - 42, 18 * pul, 18 * pul, '#333'); ell(ctx, o.x + 30, o.y - 42, 7, 7, '#555'); ell(ctx, o.x + 30, o.y - 4, 9, 9, '#333');
  } },
  crate: { shape: 'rect', w: 60, h: 50, draw(ctx, o) {
    rr(ctx, o.x, o.y - 10, o.w, o.h + 10, 3, '#8a6a3a'); ctx.strokeStyle = '#5a4020'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(o.x, o.y - 10); ctx.lineTo(o.x + o.w, o.y + o.h); ctx.stroke();
  } },
  // strutture grandi (tools/strutture.py): al centro delle stanze e sparse. I disegni qui sotto servono solo se manca lo sprite.
  bus: { shape: 'rect', w: 320, h: 60, draw(ctx, o) { rr(ctx, o.x, o.y - 80, o.w, o.h + 80, 10, '#e8782a'); ctx.fillStyle = '#16202c'; for (let i = 0; i < 7; i++) ctx.fillRect(o.x + 20 + i * 42, o.y - 66, 34, 30); } },
  edicola: { shape: 'rect', w: 130, h: 60, draw(ctx, o) { rr(ctx, o.x, o.y - 70, o.w, o.h + 70, 4, '#2a5a3a'); rr(ctx, o.x - 8, o.y - 84, o.w + 16, 16, 3, '#2a5a3a'); } },
  monumento: { shape: 'circle', r: 58, draw(ctx, o) { rr(ctx, o.x - 62, o.y - 20, 124, 44, 4, '#b8b0a0'); rr(ctx, o.x - 32, o.y - 80, 64, 70, 4, '#d8d0c0'); }, over(ctx, o) { rr(ctx, o.x - 14, o.y - 150, 28, 70, 8, '#5a6a4a'); } },
  fontanella: { shape: 'circle', r: 12, draw(ctx, o) { rr(ctx, o.x - 6, o.y - 48, 12, 50, 4, '#2a5a3a'); } },
  fioriera: { shape: 'rect', w: 140, h: 36, draw(ctx, o) { rr(ctx, o.x, o.y - 14, o.w, o.h + 14, 5, '#d8d0c0'); for (let i = 0; i < 9; i++) ell(ctx, o.x + 10 + i * 15, o.y - 16, 8, 7, i % 2 ? '#d81a2a' : '#3a8a3a'); } },
  gazebo: { shape: 'circle', r: 84, light: true, draw(ctx, o) { ell(ctx, o.x, o.y, 88, 56, '#b8b0a0'); }, over(ctx, o) { ctx.save(); ctx.globalAlpha = o.fade ?? 0.92; ell(ctx, o.x, o.y - 110, 96, 50, '#3a6a4a'); ctx.restore(); } },
  roccia: { shape: 'circle', r: 36, draw(ctx, o) { ell(ctx, o.x, o.y - 14, 38, 26, '#6a6a5a'); } },
  capanno: { shape: 'rect', w: 135, h: 60, draw(ctx, o) { rr(ctx, o.x, o.y - 70, o.w, o.h + 70, 3, '#6a5034'); } },
  pressa: { shape: 'rect', w: 140, h: 40, draw(ctx, o) { rr(ctx, o.x, o.y - 30, o.w, o.h + 30, 3, '#b8bcc4'); for (let i = 0; i < 4; i++) ell(ctx, o.x + 20 + i * 33, o.y - 30, 13, 7, '#f4e8c0'); } },
  piramide: { shape: 'circle', r: 30, draw(ctx, o) { ctx.fillStyle = '#d82a1a'; ctx.beginPath(); ctx.moveTo(o.x - 30, o.y + 8); ctx.lineTo(o.x, o.y - 50); ctx.lineTo(o.x + 30, o.y + 8); ctx.fill(); } },
  bagnino: { shape: 'rect', w: 60, h: 40, draw(ctx, o) { rr(ctx, o.x + 10, o.y - 80, 40, 30, 3, '#d82020'); line(ctx, o.x + 8, o.y + 36, o.x + 14, o.y - 50, '#f4f4f4', 4); line(ctx, o.x + 52, o.y + 36, o.x + 46, o.y - 50, '#f4f4f4', 4); } },
  botti: { shape: 'rect', w: 110, h: 40, draw(ctx, o) { for (let i = 0; i < 3; i++) ell(ctx, o.x + 18 + i * 37, o.y + 10, 18, 18, '#6a4428'); } },
  cuccagna: { shape: 'circle', r: 18, draw(ctx, o) { rr(ctx, o.x - 4, o.y - 240, 8, 242, 3, '#8a6a40'); }, over(ctx, o) { ell(ctx, o.x, o.y - 250, 38, 12, '#6a4428', 0, true); } },
  barile: { shape: 'circle', r: 17, draw(ctx, o) { rr(ctx, o.x - 16, o.y - 44, 32, 46, 5, '#c8281e'); ctx.fillStyle = '#f4c010'; ctx.fillRect(o.x - 6, o.y - 26, 12, 12); } },
  silos: { shape: 'circle', r: 55, draw(ctx, o) { rr(ctx, o.x - 52, o.y - 230, 104, 170, 10, '#b8c0c8'); } },
};
// strutture per zona: una al centro delle stanze normali (cy = y del centro) e qualcuna sparsa
const STRUTTURE = {
  resid: { centro: 'bus', cy: 520, sparse: ['edicola', 'fontanella', 'fioriera'], n: [1, 2] },
  piazza: { centro: 'monumento', cy: 500, sparse: ['edicola', 'fontanella', 'fioriera', 'fioriera'], n: [2, 3] },
  florida: { centro: 'gazebo', cy: 500, sparse: ['fontanella', 'fioriera', 'roccia'], n: [1, 2] },
  sanlorenzo: { sparse: ['capanno', 'roccia', 'roccia', 'fontanella'], n: [2, 3] },
  caseificio: { centro: 'pressa', cy: 520, sparse: ['pressa'], n: [0, 1] },
  super: { centro: 'piramide', cy: 520, sparse: ['piramide'], n: [1, 2] },
  piscina: { sparse: ['bagnino', 'fioriera'], n: [2, 3] },
  sagra: { centro: 'cuccagna', cy: 520, sparse: ['botti', 'botti'], n: [1, 2] },
  comune: { centro: 'monumento', cy: 500, extra: { sindaco: true }, sparse: ['fioriera', 'fioriera'], n: [1, 2] },
  porcilaia: { sparse: ['silos', 'roccia'], n: [2, 2] },
};

// ---- oggetti renderizzati in Blender (tools/props.py, assets/oggetti): stessa base dei disegni, con ritorno ai disegni se manca il foglio
const CAR_COLS = ['#b03a2a', '#2a5ab0', '#d8d8d0', '#2a8a5a', '#d0a020', '#555a66'];
const PROP_KEY = {
  car: o => o.burnt ? 'p_car_burnt' : 'p_car_' + Math.max(0, CAR_COLS.indexOf(o.color)),
  hedge: o => o.w > 200 ? 'p_hedge_long' : 'p_hedge',
  shelf: o => 'p_shelf_' + (o.seed % 2), negozio: o => 'p_negozio_' + o.v, wheelrack: o => 'p_wheelrack_' + (o.seed % 2), stand: o => 'p_stand_' + (o.seed % 3),
  pool: o => o.w > 600 ? 'p_pool_boss' : 'p_pool',
  monumento: o => o.sindaco ? 'p_monumento_sindaco' : 'p_monumento',
  barile: o => 'p_barile_' + (o.variant || 'bidone'),
};
const PROP_FX = {
  pond(ctx, o, t) {
    const k = o.r / 130; ctx.strokeStyle = 'rgba(150,220,230,0.22)'; ctx.lineWidth = 2;
    for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.ellipse(o.x + Math.sin(t + i) * 20 * k, o.y + (i * 20 - 20) * k, (30 + ((t * 20 + i * 15) % 40)) * k, 8 * k, 0, 0, TAU); ctx.stroke(); }
  },
  pool(ctx, o, t) {
    ctx.strokeStyle = 'rgba(255,255,255,0.16)'; ctx.lineWidth = 2;
    for (let i = 0; i < 8; i++) { ctx.beginPath(); for (let x = 0; x <= o.w; x += 20) ctx.lineTo(o.x + x, o.y + 15 + i * (o.h / 8) + Math.sin(x * 0.05 + t * 2 + i) * 4); ctx.stroke(); }
    ctx.fillStyle = 'rgba(80,200,80,0.12)'; ctx.fillRect(o.x, o.y, o.w, o.h);
  },
  fountain(ctx, o) {
    for (let i = 0; i < 6; i++) FX.parts.length < 1500 && Math.random() < 0.08 && FX.add({ x: o.x + rand(-8, 8), y: o.y - 80, vx: rand(-40, 40), vy: rand(-80, -30), grav: 300, life: 0.6, size: 2.5, color: 'rgba(160,220,255,0.8)', add: false, drag: 0.5 });
  },
  torch(ctx, o) {
    if (Math.random() < 0.5) FX.add({ x: o.x + rand(-5, 5), y: o.y - 62, vx: rand(-10, 10), vy: rand(-90, -50), life: rand(0.3, 0.6), size: rand(3, 6), color: pick(['#ffb02a', '#ff6a1a', '#ffe08a']), drag: 1 });
  },
  freezer(ctx, o) { glowDot(ctx, o.x + o.w / 2, o.y + 10, 60, 'rgba(120,200,255,0.2)'); },
};
for (const type in PROPS) {
  const P = PROPS[type], draw0 = P.draw, over0 = P.over;
  const key = o => (PROP_KEY[type] ? PROP_KEY[type](o) : 'p_' + type);
  P.draw = function (ctx, o, t) {
    const k = key(o);
    if (!SPR.has(k)) return draw0.call(this, ctx, o, t);
    const x = o.shape === 'rect' ? o.x + o.w / 2 : o.x, y = o.shape === 'rect' ? o.y + o.h / 2 : o.y;
    SPR.draw(ctx, k, 'idle', type === 'swing' ? t * 4 : 0, x, y, type === 'pond' ? o.r / 130 : 1);
    if (PROP_FX[type]) PROP_FX[type](ctx, o, t);
  };
  if (over0) P.over = function (ctx, o, t) {
    if (!SPR.has(key(o))) return over0.call(this, ctx, o, t);
    if (type === 'lamp') { glowDot(ctx, o.x, o.y - 106, 40, 'rgba(255,210,140,0.7)'); return; }
    const top = 'p_' + type + '_top';
    if (!SPR.has(top)) return over0.call(this, ctx, o, t);
    ctx.save(); ctx.globalAlpha = o.fade ?? 0.92;
    SPR.draw(ctx, top, 'idle', 0, o.x + (type === 'tree' ? Math.sin(t + o.x) * 3 : 0), o.y, type === 'tree' ? (o.canopy || 75) / 75 : 1);
    ctx.restore();
  };
}

// Personaggio di Villa Angeli (sopravvissuto)
function drawSurvivor(ctx, n, t) {
  drawPlayer(ctx, { sprite: 'npc' + n.seed, x: n.x, y: n.y, r: 15, aim: n.face, walk: 0, moving: false, color: n.color, scarf: n.scarf, lens: '#9fe', lensHex: '#99ffee', vx: 0, idx: n.seed, ghost: false }, t + n.seed);
}

// ============================================================
//  PAVIMENTI (pre-renderizzati)
// ============================================================
function paintFloor(kind, W, H, seed = 1, v = 0, zid = null) {
  const cv = document.createElement('canvas'); cv.width = W; cv.height = H;
  const g = cv.getContext('2d');
  let s = seed * 9301 + 49297; const R = () => { s = (s * 9301 + 49297) % 233280; return s / 233280; };
  const tex = (n, x, y, w, h, a = 1) => { const im = typeof FLOORS !== 'undefined' && FLOORS[n]; if (!im) return false; g.save(); g.globalAlpha = a; g.fillStyle = g.createPattern(im, 'repeat'); g.fillRect(x, y, w, h); g.restore(); return true; };
  const speck = (n, cols, a, sz) => { for (let i = 0; i < n; i++) { g.globalAlpha = a; g.fillStyle = cols[i % cols.length]; const z = R() * sz + 1; g.fillRect(R() * W, R() * H, z, z); } g.globalAlpha = 1; };
  if (kind === 'asphalt') {
    g.fillStyle = '#3a3c44'; g.fillRect(0, 0, W, H);
    speck(9000, ['#2a2c32', '#4a4c56', '#33353d'], 0.6, 3);
    tex('asfalto', 0, 0, W, H, 0.8);
    // marciapiedi
    g.fillStyle = '#6a6460'; g.fillRect(0, 0, W, 170); g.fillRect(0, H - 150, W, 150);
    tex('marciapiede', 0, 0, W, 170); tex('marciapiede', 0, H - 150, W, 150);
    g.strokeStyle = 'rgba(0,0,0,0.25)'; g.lineWidth = 2;
    for (let x = 0; x < W; x += 60) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 170); g.moveTo(x + 30, H - 150); g.lineTo(x + 30, H); g.stroke(); }
    g.fillStyle = '#8a827a'; g.fillRect(0, 162, W, 10); g.fillRect(0, H - 152, W, 10);
    // aiuole
    g.fillStyle = '#2f4a28'; for (let x = 40; x < W; x += 420) { g.fillRect(x, 20, 200, 110); tex('prato', x, 20, 200, 110); }
    if (v !== 2) { g.setLineDash([60, 50]); g.strokeStyle = 'rgba(240,230,200,0.75)'; g.lineWidth = 8; g.beginPath(); g.moveTo(0, H / 2 + 10); g.lineTo(W, H / 2 + 10); g.stroke(); g.setLineDash([]); }
    for (let i = 0; i < 3; i++) { g.fillStyle = '#2a2a2a'; g.beginPath(); g.arc(R() * W, 250 + R() * (H - 450), 22, 0, TAU); g.fill(); g.strokeStyle = '#555'; g.stroke(); }
  } else if (kind === 'dairy') {
    g.fillStyle = '#8a8676'; g.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 50) for (let x = 0; x < W; x += 50) { const c = 150 + R() * 18; g.fillStyle = `rgb(${c},${c - 6},${c - 22})`; g.fillRect(x + 1, y + 1, 48, 48); }
    speck(3000, ['#a8a490', '#e0dccc'], 0.5, 3);
    tex('piastrelle_caseificio', 0, 0, W, H, 0.9);
    g.fillStyle = '#6a6a6a'; for (const [x, y] of [[400, 500], [1200, 500], [800, 300], [800, 760]]) { g.beginPath(); g.ellipse(x, y, 18, 12, 0, 0, TAU); g.fill(); }
    g.globalAlpha = 0.25; g.fillStyle = '#f4f0d8'; for (let i = 0; i < 8; i++) { g.beginPath(); g.ellipse(R() * W, R() * H, 60 + R() * 80, 30 + R() * 30, R() * 3, 0, TAU); g.fill(); } g.globalAlpha = 1;
  } else if (kind === 'dance') {
    g.fillStyle = '#4a2e1a'; g.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 24) for (let x = ((y / 24) % 2) * 40; x < W; x += 80) { const c = R() * 30; g.fillStyle = `rgb(${110 + c},${70 + c * 0.7},${40 + c * 0.4})`; g.fillRect(x + 1, y + 1, 78, 22); }
    tex('parquet', 0, 0, W, H, 0.85);
    g.globalAlpha = 0.5; g.strokeStyle = '#2a1a0e'; g.lineWidth = 6; if (!v) g.strokeRect(300, 220, W - 600, H - 420); else if (v === 1) { g.beginPath(); g.ellipse(W / 2, H / 2, 420, 260, 0, 0, TAU); g.stroke(); } g.globalAlpha = 1;
    if (v === 2) for (let y = 300; y < H - 260; y += 60) for (let x = 440; x < W - 440; x += 60) { g.globalAlpha = 0.55; g.fillStyle = ((x + y) / 60) % 2 ? '#1a1018' : '#e8dcc8'; g.fillRect(x, y, 60, 60); g.globalAlpha = 1; }
    for (let i = 0; i < 14; i++) { const x = R() * W, y = R() * H, gr = g.createRadialGradient(x, y, 0, x, y, 120); const col = ['255,100,210', '120,210,255', '255,225,80'][i % 3]; gr.addColorStop(0, `rgba(${col},0.18)`); gr.addColorStop(1, `rgba(${col},0)`); g.fillStyle = gr; g.fillRect(x - 120, y - 120, 240, 240); }
  } else if (kind === 'mud') {
    g.fillStyle = '#3a2c1a'; g.fillRect(0, 0, W, H);
    speck(12000, ['#4a3a22', '#2e2214', '#55432a', '#3a4a1e'], 0.7, 5);
    tex('fango', 0, 0, W, H, 0.85);
    for (let i = 0; i < 26; i++) { g.globalAlpha = 0.35; g.fillStyle = i % 3 ? '#2a1e10' : '#4a5a22'; g.beginPath(); g.ellipse(R() * W, R() * H, 40 + R() * 90, 20 + R() * 40, R() * 3, 0, TAU); g.fill(); }
    g.globalAlpha = 0.5; g.strokeStyle = '#6a5034'; g.lineWidth = 6;
    for (let x = 120; x < W; x += 240) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x + 20, H); g.stroke(); }
    g.globalAlpha = 1;
  } else if (kind === 'cobble') {
    g.fillStyle = '#3a2c2a'; g.fillRect(0, 0, W, H);
    for (let y = 0; y < H; y += 22) for (let x = (y / 22 % 2) * 14; x < W; x += 28) {
      const c = 60 + R() * 40; g.fillStyle = `rgb(${c + 40},${c},${c - 10})`;
      g.beginPath(); g.roundRect(x + 2, y + 2, 24, 18, 6); g.fill();
    }
    tex('ciottoli', 0, 0, W, H, 0.9);
    if (!v) { g.globalAlpha = 0.5; g.strokeStyle = '#d8c8a8'; g.lineWidth = 10;
    g.beginPath(); g.arc(W / 2, H / 2, 260, 0, TAU); g.stroke(); g.beginPath(); g.arc(W / 2, H / 2, 160, 0, TAU); g.stroke(); g.globalAlpha = 1; }
  } else if (kind === 'park' || kind === 'grass') {
    const base = kind === 'park' ? '#2f4a26' : '#24401f';
    g.fillStyle = base; g.fillRect(0, 0, W, H);
    speck(14000, ['#3a5a2e', '#26401f', '#41632f', '#1e3418'], 0.7, 4);
    tex(kind === 'park' ? 'prato' : 'erba', 0, 0, W, H, 0.9);
    if (kind === 'park' && !v) {
      // pavimentazione antitrauma
      for (let y = 300; y < H - 300; y += 50) for (let x = 420; x < W - 420; x += 50) { g.fillStyle = ((x + y) / 50) % 2 ? '#a03a3a' : '#3a7a4a'; g.fillRect(x, y, 49, 49); }
      g.strokeStyle = '#2a1a1a'; g.lineWidth = 6; g.strokeRect(420, 300, Math.floor((W - 840) / 50) * 50, Math.floor((H - 600) / 50) * 50);
    } else if (kind === 'grass') {
      g.strokeStyle = '#6a5438'; g.lineWidth = 70; g.lineCap = 'round';
      g.beginPath();
      if (v === 1) { g.moveTo(W * 0.3, -50); g.bezierCurveTo(W * 0.1, H * 0.4, W * 0.7, H * 0.6, W * 0.55, H + 50); }
      else if (v === 2) { g.moveTo(-50, H * 0.35); g.bezierCurveTo(W * 0.4, H * 0.2, W * 0.5, H * 0.8, W + 50, H * 0.75); g.moveTo(W * 0.75, -50); g.quadraticCurveTo(W * 0.6, H * 0.5, W * 0.8, H + 50); }
      else { g.moveTo(-50, H * 0.7); g.bezierCurveTo(W * 0.3, H * 0.4, W * 0.6, H * 0.95, W + 50, H * 0.5); }
      g.stroke();
      if (typeof FLOORS !== 'undefined' && FLOORS.ghiaia) { g.save(); g.globalAlpha = 0.7; g.strokeStyle = g.createPattern(FLOORS.ghiaia, 'repeat'); g.stroke(); g.restore(); }
      speck(2000, ['#8a7048', '#5a4428'], 0.5, 3);
      for (let i = 0; i < 160; i++) { g.fillStyle = pick(['#f4f4f4', '#ffe14a', '#d070ff']); g.beginPath(); g.arc(R() * W, R() * H, 2.5, 0, TAU); g.fill(); }
    }
  } else if (kind === 'tiles') {
    for (let y = 0; y < H; y += 80) for (let x = 0; x < W; x += 80) { const c = 165 + R() * 20; g.fillStyle = `rgb(${c},${c + 4},${c + 10})`; g.fillRect(x, y, 80, 80); }
    tex('terrazzo', 0, 0, W, H, 0.85);
    g.strokeStyle = 'rgba(60,60,70,0.5)'; g.lineWidth = 2;
    for (let x = 0; x < W; x += 80) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); }
    for (let y = 0; y < H; y += 80) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    g.fillStyle = 'rgba(255,255,255,0.08)'; for (let i = 0; i < 20; i++) g.fillRect(R() * W, R() * H, 200, 6);
    speck(300, ['#ff3a3a', '#3a7ae8', '#ffd23a', '#7a5a2a'], 0.8, 6); // merce a terra
  } else if (kind === 'pool') {
    for (let y = 0; y < H; y += 32) for (let x = 0; x < W; x += 32) { const c = 200 + R() * 25; g.fillStyle = `rgb(${c - 20},${c + 10},${c + 25})`; g.fillRect(x, y, 32, 32); }
    tex('piastrelle_piscina', 0, 0, W, H, 0.8);
    g.strokeStyle = 'rgba(80,130,150,0.4)'; g.lineWidth = 1.5;
    for (let x = 0; x < W; x += 32) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, H); g.stroke(); }
    for (let y = 0; y < H; y += 32) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); }
    g.fillStyle = 'rgba(40,140,200,0.18)'; for (let i = 0; i < 25; i++) { g.beginPath(); g.ellipse(R() * W, R() * H, 40 + R() * 60, 20 + R() * 30, 0, 0, TAU); g.fill(); }
  } else if (kind === 'marble') {
    for (let y = 0; y < H; y += 100) for (let x = 0; x < W; x += 100) { const dk = ((x + y) / 100) % 2 === 0; g.fillStyle = dk ? '#5a2a24' : '#d8ccb4'; g.fillRect(x, y, 100, 100); tex(dk ? 'marmo_scuro' : 'marmo_chiaro', x, y, 100, 100); }
    g.strokeStyle = 'rgba(255,255,255,0.12)'; g.lineWidth = 1.5;
    for (let i = 0; i < 80; i++) { g.beginPath(); let x = R() * W, y = R() * H; g.moveTo(x, y); for (let k = 0; k < 5; k++) { x += R() * 60 - 30; y += R() * 60 - 30; g.lineTo(x, y); } g.stroke(); }
    const carpet = (x, y, w, h, vert) => { g.fillStyle = '#8a1a1a'; g.fillRect(x, y, w, h); g.fillStyle = '#d8a82a'; if (vert) { g.fillRect(x, y, 8, h); g.fillRect(x + w - 8, y, 8, h); } else { g.fillRect(x, y, w, 8); g.fillRect(x, y + h - 8, w, 8); } };
    if (v !== 1) carpet(W / 2 - 110, 0, 220, H, true);
    if (v >= 1) carpet(0, H / 2 - 90, W, 180, false);
    if (v === 2) { g.fillStyle = '#d8a82a'; g.beginPath(); g.arc(W / 2, H / 2, 120, 0, TAU); g.fill(); g.fillStyle = '#8a1a1a'; g.beginPath(); g.arc(W / 2, H / 2, 108, 0, TAU); g.fill(); g.fillStyle = '#d8a82a'; g.font = 'bold 40px Georgia'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('P', W / 2, H / 2); }
  } else if (kind === 'villa') {
    g.fillStyle = '#2a3a22'; g.fillRect(0, 0, W, H);
    speck(12000, ['#34482a', '#22301c', '#3e5430'], 0.7, 4);
    tex('prato', 0, 0, W, H, 0.75);
    g.fillStyle = '#8a7e6a'; g.beginPath(); g.ellipse(W / 2, H / 2 + 40, 360, 230, 0, 0, TAU); g.fill();
    if (typeof FLOORS !== 'undefined' && FLOORS.ciottoli) { g.save(); g.globalAlpha = 0.85; g.fillStyle = g.createPattern(FLOORS.ciottoli, 'repeat'); g.fill(); g.restore(); }
    speck(6000, ['#a09480', '#6a604e'], 0.5, 3);
    for (let y = H / 2 + 260; y < H; y += 46) { g.fillStyle = '#9a8e78'; g.beginPath(); g.roundRect(W / 2 - 60 + (y % 92 ? 10 : 0), y, 110, 38, 8); g.fill(); }
    for (let y = 0; y < H / 2 - 160; y += 46) { g.fillStyle = '#9a8e78'; g.beginPath(); g.roundRect(W / 2 - 60 + (y % 92 ? 10 : 0), y, 110, 38, 8); g.fill(); }
  }
  // varianti di stanza: segni a terra diversi a parità di zona
  if (v) {
    g.save();
    if (kind === 'asphalt' && v === 1) {
      for (const zx of [W * 0.3, W * 0.72]) for (let y = 190; y < H - 170; y += 44) { g.fillStyle = 'rgba(240,236,220,0.75)'; g.fillRect(zx - 70, y, 140, 24); }
      g.fillStyle = 'rgba(240,236,220,0.8)'; g.font = 'bold 60px Arial'; g.textAlign = 'center'; g.fillText('STOP', W * 0.5, H * 0.38);
    } else if (kind === 'asphalt' && v === 2) {
      g.strokeStyle = 'rgba(240,236,220,0.7)'; g.lineWidth = 6;
      for (let x = 60; x < W; x += 110) for (const [y0, y1] of [[190, 330], [H - 170, H - 310]]) { g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y1); g.stroke(); }
      g.fillStyle = 'rgba(80,140,230,0.85)'; g.fillRect(W / 2 - 50, H / 2 - 50, 100, 100); g.fillStyle = '#fff'; g.font = 'bold 70px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('P', W / 2, H / 2 + 4);
    } else if (kind === 'cobble' && v === 1) {
      g.globalAlpha = 0.2; g.fillStyle = '#d8ccb0';
      for (let k = -4; k < 10; k++) { g.beginPath(); g.moveTo(k * 220, 0); g.lineTo(k * 220 + 60, 0); g.lineTo(k * 220 + 60 + H * 0.6, H); g.lineTo(k * 220 + H * 0.6, H); g.fill(); }
    } else if (kind === 'cobble' && v === 2) {
      g.fillStyle = '#c8b8a0'; g.fillRect(W / 2 - 240, H / 2 - 170, 480, 340); tex('marmo_chiaro', W / 2 - 240, H / 2 - 170, 480, 340, 0.8);
      g.fillStyle = '#8a3a2a'; for (let i = 0; i < 8; i++) { const a = i * TAU / 8, r = i % 2 ? 70 : 150; g.beginPath(); g.moveTo(W / 2, H / 2); g.lineTo(W / 2 + Math.cos(a - 0.15) * 30, H / 2 + Math.sin(a - 0.15) * 30 * 0.7); g.lineTo(W / 2 + Math.cos(a) * r, H / 2 + Math.sin(a) * r * 0.7); g.lineTo(W / 2 + Math.cos(a + 0.15) * 30, H / 2 + Math.sin(a + 0.15) * 30 * 0.7); g.fill(); }
    } else if (kind === 'park') {
      g.strokeStyle = '#8a7a5a'; g.lineWidth = 60; g.lineCap = 'round'; g.beginPath();
      if (v === 1) g.ellipse(W / 2, H / 2 + 20, 480, 280, 0, 0, TAU); else { g.moveTo(-40, H * 0.3); g.lineTo(W + 40, H * 0.8); g.moveTo(-40, H * 0.85); g.lineTo(W + 40, H * 0.25); }
      g.stroke(); if (FLOORS.ghiaia) { g.globalAlpha = 0.7; g.strokeStyle = g.createPattern(FLOORS.ghiaia, 'repeat'); g.stroke(); g.globalAlpha = 1; }
      if (v === 2) for (const [x, y] of [[420, 360], [1180, 700], [760, 300]]) { g.fillStyle = '#a03a3a'; g.beginPath(); g.arc(x, y, 80, 0, TAU); g.fill(); g.fillStyle = '#3a7a4a'; g.beginPath(); g.arc(x, y, 50, 0, TAU); g.fill(); }
    } else if (kind === 'grass') {
      for (let i = 0; i < 30; i++) { g.globalAlpha = 0.3; g.fillStyle = v === 1 ? '#5a7a2a' : '#1a3014'; g.beginPath(); g.ellipse(R() * W, R() * H, 40 + R() * 70, 20 + R() * 30, R() * 3, 0, TAU); g.fill(); }
    } else if (kind === 'tiles') {
      g.fillStyle = v === 1 ? 'rgba(230,190,40,0.8)' : 'rgba(210,50,40,0.75)';
      if (v === 1) for (const y of [250, H - 200]) g.fillRect(0, y, W, 14); else for (const x of [380, W - 380]) g.fillRect(x, 0, 14, H);
      g.globalAlpha = 0.2; g.fillStyle = '#5a8ab8'; for (let i = 0; i < 6; i++) { g.beginPath(); g.ellipse(R() * W, R() * H, 90, 45, 0, 0, TAU); g.fill(); }
    } else if (kind === 'dairy') {
      g.fillStyle = '#4a4a48'; if (v === 1) g.fillRect(0, H / 2 - 14, W, 28); else g.fillRect(W / 2 - 14, 0, 28, H);
      g.strokeStyle = '#2a2a28'; g.lineWidth = 3; for (let k = 0; k < 80; k++) { g.beginPath(); if (v === 1) { g.moveTo(k * 20, H / 2 - 12); g.lineTo(k * 20, H / 2 + 12); } else { g.moveTo(W / 2 - 12, k * 20); g.lineTo(W / 2 + 12, k * 20); } g.stroke(); }
      g.fillStyle = 'rgba(240,200,40,0.7)'; g.fillRect(140, 220, W - 280, 10); g.fillRect(140, H - 180, W - 280, 10);
    } else if (kind === 'pool') {
      g.fillStyle = 'rgba(30,90,180,0.35)'; for (let y = 200; y < H; y += v === 1 ? 180 : 260) g.fillRect(0, y, W, 24);
    } else if (kind === 'mud') {
      g.globalAlpha = 0.9; for (let x = 0; x < W; x += 34) { const y = v === 1 ? H / 2 : H * 0.3 + x * 0.3; g.fillStyle = x % 68 ? '#6a4a2a' : '#5a3e22'; g.fillRect(x, y - 40, 30, 80); }
    }
    g.restore();
  }
  // dettagli a terra modellati in Blender (tools/decal.py), diversi in ogni stanza
  if (zid && typeof SPR !== 'undefined') {
    const keys = [0, 1, 2].map(k => `p_dec_${zid}_${k}`).filter(k => SPR.has(k));
    if (keys.length) for (let i = 0, n = 7 + Math.floor(R() * 5); i < n; i++) {
      const x = 120 + R() * (W - 240), y = 220 + R() * (H - 380);
      if (Math.abs(x - W / 2) < 160 && y > H - 260) continue;
      SPR.draw(g, keys[Math.floor(R() * keys.length)], 'idle', 0, x, y, 1 + R() * 0.4, R() < 0.5);
    }
  }
  // macchie di infezione verde e detriti
  for (let i = 0; i < (kind === 'villa' ? 0 : 14); i++) {
    const x = R() * W, y = R() * H, r = 10 + R() * 40;
    const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, 'rgba(120,200,60,0.35)'); gr.addColorStop(1, 'rgba(60,120,30,0)');
    g.fillStyle = gr; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill();
  }
  if (kind !== 'villa') {
    g.strokeStyle = 'rgba(0,0,0,0.35)'; g.lineWidth = 2;
    for (let i = 0; i < 12; i++) { g.beginPath(); let x = R() * W, y = R() * H; g.moveTo(x, y); for (let k = 0; k < 4; k++) { x += R() * 50 - 25; y += R() * 50 - 25; g.lineTo(x, y); } g.stroke(); }
  }
  return cv;
}
