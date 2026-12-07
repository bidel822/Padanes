BOT.setup = function () {
  if (BOT.wrapped) return; BOT.wrapped = 1;
  const wrap = (C, name, lab) => { const o = C.prototype[name]; C.prototype[name] = function (...a) { const prev = BOT.cur; BOT.cur = lab(this); const r = o.apply(this, a); BOT.cur = prev; return r; }; };
  wrap(Proj, 'update', p => 'proj:' + p.kind); wrap(Hazard, 'update', h => 'haz:' + h.type + (h.kind ? '/' + h.kind : '')); wrap(Enemy, 'update', e => 'en:' + e.type); wrap(Boss, 'update', b => 'boss:' + b.id + ':' + (b.act ? b.act.name : 'contatto'));
  const oh = Player.prototype.hurt;
  Player.prototype.hurt = function (d, s) { const hp = this.hp; const r = oh.call(this, d, s); if (r) { const k = BOT.cur || '?'; BOT.dmg[k] = (BOT.dmg[k] || 0) + (hp - this.hp); const z = 'z' + G.run.zone + (G.room.kind === 'boss' ? 'B' : ''); BOT.zd[z] = (BOT.zd[z] || 0) + (hp - this.hp); } return r; };
};
BOT.report = function (n, skill) {
  BOT.setup(); BOT.dmg = {}; BOT.zd = {}; BOT.stuck = [];
  const r = BOT.runs(n, skill); const ends = {}; r.forEach(x => ends[x.end] = (ends[x.end] || 0) + 1);
  return { ends, zd: Object.fromEntries(Object.entries(BOT.zd).sort().map(([k, v]) => [k, Math.round(v)])), top: Object.entries(BOT.dmg).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([k, v]) => k + ' ' + Math.round(v)), stuck: BOT.stuck.slice(0, 5) };
};
