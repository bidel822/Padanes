'use strict';
// ============================================================
//  PADANES: L'ULTIMA MASCHERA — logica di gioco e rendering
// ============================================================

// ---------- Salvataggio ----------
const SAVE_KEY = 'pegognaga_save_v1';
let SAVE = { besi: 0, perm: {}, runs: 0, wins: 0, best: 0, loadout: [{ melee: 0, ranged: 0 }, { melee: 1, ranged: 1 }] };
try { const s = JSON.parse(localStorage.getItem(SAVE_KEY)); if (s) SAVE = Object.assign(SAVE, s); } catch (e) { }
function weaponOk(w) { return !w.unlock || !!(SAVE.beaten && SAVE.beaten[w.unlock]) || (w.unlock === 'verro' && SAVE.secret > 0); }
function saveGame() { try { localStorage.setItem(SAVE_KEY, JSON.stringify(SAVE)); } catch (e) { } }

const ROOM_W = 1600, ROOM_H = 1000, ROOMS_PER_ZONE = 4;
// personaggi, mostri e boss disegnati un po' più grandi della loro area di collisione (solo grafica)
const CHAR_SCALE = 1.18;
function scaleAt(ctx, x, y, k = CHAR_SCALE) { ctx.translate(x, y); ctx.scale(k, k); ctx.translate(-x, -y); }
// immagini pre-renderizzate (Blender). Se mancano si usa la grafica disegnata via codice.
const IMGS = {};
function loadImg(key, src) { const im = new Image(); im.onload = () => { IMGS[key] = im; }; im.src = src; }
loadImg('casolare', 'assets/facciate/casolare.webp');
for (const f of ['resid', 'piazza', 'florida', 'sanlorenzo', 'super', 'super_boss', 'piscina', 'caseificio', 'sagra', 'porcilaia', 'comune']) loadImg('facciata_' + f, 'assets/facciate/' + f + '.webp?v=' + ASSET_VER);
// cornici 3D delle stanze (tools/cornici.py): x di gioco da -560 a 2160, y di schermo da -340 a 1240;
// <zona>_fronte è la striscia sud (da y 860) da disegnare sopra i personaggi. Caricate solo quando servono.
const CORNICE = { x: -560, y: -340, w: 2720, h: 1580, fy: 860 };
function corniceDi(R) { return R.kind === 'hub' ? 'villa' : R.zone.id; }
function caricaCornice(id) {
  if (!id || IMGS['cornice_' + id] !== undefined) return;
  IMGS['cornice_' + id] = null;
  loadImg('cornice_' + id, 'assets/cornici/' + id + '.webp?v=' + ASSET_VER);
  loadImg('cornicef_' + id, 'assets/cornici/' + id + '_fronte.webp?v=' + ASSET_VER);
}
// casolare: render 1824×969 a 80 px/m, disegnato a metà; l'arco centrale del fienile è la porta "PARTI"
const CASOLARE = { s: 0.5, arco: [1392, 933], insegna: [600, 679], top: 470 };
// color grading per zona (moltiplicatori RGB)
const GRADES = {
  title: [1.08, 1.0, 0.92], hub: [1.1, 1.0, 0.86], resid: [1.04, 0.98, 1.02], piazza: [1.1, 0.98, 0.88], florida: [1.06, 0.94, 1.06],
  sanlorenzo: [0.92, 1.06, 1.0], super: [0.96, 1.0, 1.06], piscina: [0.9, 1.02, 1.1], comune: [1.1, 0.95, 0.86], porcilaia: [1.02, 1.08, 0.84], caseificio: [1.06, 1.02, 0.9], sagra: [1.1, 0.94, 1.06],
};
// particelle d'atmosfera per zona
const AMBIENT = {
  hub: [{ k: 'firefly', rate: 3 }, { k: 'ember', rate: 4 }],
  resid: [{ k: 'ash', rate: 8 }, { k: 'ember', rate: 3 }],
  piazza: [{ k: 'dust', rate: 12 }, { k: 'ember', rate: 4 }],
  florida: [{ k: 'petal', rate: 8 }, { k: 'firefly', rate: 3 }],
  sanlorenzo: [{ k: 'firefly', rate: 5 }, { k: 'spore', rate: 2 }],
  super: [{ k: 'dust', rate: 10 }, { k: 'spark', rate: 1.5 }],
  piscina: [{ k: 'bubble', rate: 10 }, { k: 'dust', rate: 4 }],
  comune: [{ k: 'ember', rate: 8 }, { k: 'ash', rate: 8 }],
  porcilaia: [{ k: 'spore', rate: 7 }, { k: 'ash', rate: 4 }],
  caseificio: [{ k: 'dust', rate: 9 }, { k: 'bubble', rate: 2 }],
  sagra: [{ k: 'petal', rate: 10 }, { k: 'ember', rate: 4 }],
};
function spawnAmbient(kind, x, y) {
  switch (kind) {
    case 'firefly': return FX.add({ x, y, vx: rand(-25, 25), vy: rand(-25, 25), life: rand(2.5, 4.5), size: rand(3, 4.2), color: pick(['#d8ff6a', '#aaff5a', '#fff08a']), drag: 0, wander: 60 });
    case 'ember': return FX.add({ x, y, vx: rand(-15, 15), vy: rand(-50, -20), life: rand(2, 3.5), size: rand(1.5, 2.6), color: pick(['#ffb04a', '#ff7a2a', '#ffd88a']), drag: 0, wander: 40 });
    case 'ash': return FX.add({ x, y, vx: rand(10, 35), vy: rand(15, 35), life: rand(3, 5), size: rand(1.5, 2.5), color: 'rgba(200,190,180,0.6)', drag: 0, add: false, wander: 20 });
    case 'dust': return FX.add({ x, y, vx: rand(-8, 8), vy: rand(-8, 8), life: rand(3, 5), size: rand(1, 2), color: 'rgba(255,240,200,0.35)', drag: 0, add: false, wander: 10 });
    case 'petal': return FX.add({ x, y, vx: rand(15, 45), vy: rand(20, 45), life: rand(3, 5), size: rand(3, 5), color: pick(['#ff9ac8', '#ffd0e8', '#ffe14a']), drag: 0, add: false, type: 'chunk', wander: 50 });
    case 'spore': return FX.add({ x, y, vx: rand(-10, 10), vy: rand(-20, -5), life: rand(3, 5), size: rand(1.5, 2.5), color: 'rgba(160,255,140,0.6)', drag: 0, wander: 30 });
    case 'bubble': return FX.add({ x, y, vx: rand(-6, 6), vy: rand(-40, -20), life: rand(2, 3.5), size: rand(2, 4), color: 'rgba(170,240,255,0.55)', drag: 0, type: 'ring', r0: 3, r1: 6, wander: 20 });
    case 'spark': for (let i = 0; i < 8; i++) FX.add({ x, y: y - 120, vx: rand(-120, 120), vy: rand(-60, 80), grav: 500, life: rand(0.4, 0.8), size: 2, color: '#e8f4ff', type: 'spark', drag: 1 }); return;
  }
}

const G = {
  mode: 'title', time: 0, players: [], enemies: [], projs: [], hazards: [], pickups: [], lobs: [], timers: [], bolts: [], decals: [], superFx: [], superBanner: null,
  boss: null, room: null, run: null, menu: null, card: null, trans: null, cam: { x: 800, y: 500, z: 1 }, timeScale: 1,
  combatAllowed: false, roomCleared: false, interact: [], npcs: [], deathT: 0, pendingBoons: [],

  init() {
    this.canvas = document.getElementById('game');
    this.scene = document.createElement('canvas'); this.ctx = this.scene.getContext('2d');
    this.hudCanvas = document.getElementById('hud'); this.hctx = this.hudCanvas.getContext('2d');
    this.usePost = Post.init(this.canvas);
    if (!this.usePost) this.direct = this.canvas.getContext('2d');
    this.light = document.createElement('canvas'); this.lctx = this.light.getContext('2d');
    Input.init(this.canvas); Touch.init(this.canvas);
    addEventListener('resize', () => this.resize()); this.resize();
    this.titleSky = this.makeSkyline();
    let last = performance.now();
    const loop = (now) => {
      const raw = Math.min(0.05, (now - last) / 1000); last = now;
      Input.poll();
      this.update(raw);
      this.render();
      Input.endFrame();
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
  },
  resize() {
    const dpr = Math.min(1.5, window.devicePixelRatio || 1);
    const w = Math.floor(innerWidth * dpr), h = Math.floor(innerHeight * dpr);
    for (const c of [this.canvas, this.scene, this.hudCanvas]) { c.width = w; c.height = h; }
    this.W = w; this.H = h;
    if (this.usePost) Post.resize(w, h);
    this.light.width = Math.ceil(this.W / 2); this.light.height = Math.ceil(this.H / 2);
    this.ui = Math.min(this.W / 1600, this.H / 900);
    if (typeof Touch !== 'undefined' && Touch.enabled) this.ui = Math.max(this.ui, Math.min(this.W / 1150, this.H / 620));
  },
  screenToWorld(sx, sy) { return { x: (sx - this.W / 2) / this.cam.z + this.cam.x, y: (sy - this.H / 2) / this.cam.z + this.cam.y }; },
  worldToScreen(x, y) { return { x: (x - this.cam.x) * this.cam.z + this.W / 2, y: (y - this.cam.y) * this.cam.z + this.H / 2 }; },
  later(t, fn) { this.timers.push({ t, fn }); },

  // ============================================================
  //  STANZE
  // ============================================================
  buildRoom(kind, zi, ri) {
    const zone = kind === 'secret' ? SECRET_ZONE : zi >= 0 ? ZONES[zi] : null;
    caricaCornice(kind === 'hub' ? 'villa' : zone.id); if (ZONES[zi + 1]) caricaCornice(ZONES[zi + 1].id);
    const R = { kind, zi, ri, zone, x0: 0, y0: 0, x1: ROOM_W, y1: ROOM_H, obstacles: [], props: [], doors: [], lights: [], fog: [], pool: null, seed: randi(1, 9999) };
    const floorKind = kind === 'hub' ? 'villa' : zone.floor;
    // variante del pavimento: le stanze consecutive di una zona non si somigliano mai
    const fv = kind === 'combat' && this.run ? (ri + (this.run.fOff || 0)) % 3 : 0;
    R.floorArgs = [floorKind, fv, kind === 'hub' ? null : zone.id];
    R.floor = paintFloor(floorKind, ROOM_W, ROOM_H, R.seed, fv, R.floorArgs[2]);
    const add = (type, x, y, extra = {}) => {
      const P = PROPS[type];
      const o = Object.assign({ type, shape: P.shape, low: !!P.low, water: !!P.water, walkable: !!P.walkable, isFloor: !!P.floor, light: !!P.light, fire: !!P.fire, seed: randi(0, 99) }, extra);
      if (P.shape === 'rect') { o.w = extra.w || P.w; o.h = extra.h || P.h; o.x = x - o.w / 2; o.y = y - o.h / 2; }
      else { o.r = extra.r || P.r; o.x = x; o.y = y; if (type === 'tree') o.canopy = rand(60, 85); }
      if (type === 'car') { o.color = pick(['#b03a2a', '#2a5ab0', '#d8d8d0', '#2a8a5a', '#d0a020', '#555a66']); o.burnt = Math.random() < 0.4; }
      if (type === 'tree') o.leaf = zi === 3 ? pick(['#1f4a2a', '#24502e', '#2a5a28']) : pick(['#28502a', '#30582c']);
      R.props.push(o); R.obstacles.push(o);
      if (o.light) R.lights.push({ x: o.x, y: o.y - (type === 'lamp' ? 108 : 66), r: type === 'lamp' ? 320 : 240, color: type === 'torch' ? '#ffa040' : zone ? zone.light : '#ffd28a', flicker: o.fire });
      return o;
    };
    const overlaps = (x, y, rad) => {
      if (Math.hypot(x - ROOM_W / 2, y - ROOM_H - 40) < 240) return true; // ingresso
      if (y < 230 && (Math.abs(x - ROOM_W * 0.33) < 140 || Math.abs(x - ROOM_W * 0.67) < 140 || Math.abs(x - ROOM_W / 2) < 140)) return true; // porte
      for (const o of R.obstacles) {
        const cx = o.shape === 'rect' ? o.x + o.w / 2 : o.x, cy = o.shape === 'rect' ? o.y + o.h / 2 : o.y;
        const or = o.shape === 'rect' ? Math.max(o.w, o.h) / 2 : o.r;
        if (Math.hypot(x - cx, y - cy) < rad + or + 50) return true;
      }
      return false;
    };
    const scatter = (types, n, centerFree = 230) => {
      let tries = 0;
      while (n > 0 && tries++ < 300) {
        const type = pick(types), P = PROPS[type];
        const rad = P.shape === 'rect' ? Math.max(P.w, P.h) / 2 : (type === 'tree' ? 40 : P.r);
        const x = rand(140, ROOM_W - 140), y = rand(240, ROOM_H - 150);
        if (Math.hypot(x - ROOM_W / 2, y - ROOM_H / 2) < centerFree) continue;
        if (overlaps(x, y, rad)) continue;
        add(type, x, y); n--;
      }
    };
    if (kind === 'hub') {
      add('fountain', 800, 540);
      add('negozio', 270, 400, { v: 'armeria' }); add('negozio', 1330, 400, { v: 'tiro' });
      add('negozio', 300, 790, { v: 'bottega' });
      for (const [x, y] of [[560, 330], [1040, 330], [560, 860], [1040, 860]]) add('torch', x, y);
      add('hedge', 150, 950, { w: 300 }); add('hedge', 1450, 950, { w: 300 });
      add('tree', 120, 640); add('tree', 1480, 660); add('tree', 1500, 880);
      add('crate', 1250, 800); add('crate', 1310, 830); add('bench', 1000, 940);
      R.doors.push({ x: ROOM_W / 2, reward: 'start', open: true });
      return R;
    }
    if (kind === 'secret') {
      for (const [x, y] of [[300, 330], [1300, 330], [300, 780], [1300, 780]]) add('crate', x, y);
      add('log', 520, 560); add('log', 1080, 560);
      for (const [x, y] of [[160, 250], [1440, 250], [160, 900], [1440, 900]]) add('torch', x, y);
      for (let i = 0; i < 6; i++) R.fog.push({ x: rand(0, ROOM_W), y: rand(0, ROOM_H), r: rand(220, 380), vx: rand(-14, 14), vy: rand(-6, 6), a: rand(0.07, 0.12) });
      return R;
    }
    // stanze per zona
    const props = zone.props;
    // luci fisse delle zone al chiuso / della sagra
    if (zone.id === 'super') { for (const x of [200, 1400]) R.lights.push({ x, y: 180, r: 420, color: '#e8f4ff' }); R.lights.push({ x: 800, y: 500, r: 500, color: '#e8f4ff' }); }
    else if (zone.id === 'piscina') R.lights.push({ x: 800, y: 480, r: 520, color: '#9fe8ff' });
    else if (zone.id === 'caseificio') for (const [x, y] of [[180, 230], [1420, 230]]) R.lights.push({ x, y, r: 380, color: '#fff0c0' });
    else if (zone.id === 'sagra') for (let i = 0; i < 7; i++) R.lights.push({ x: 140 + i * 220, y: 160 + (i % 2) * 40, r: 300, color: ['#ff8ae0', '#8ad8ff', '#ffe14a'][i % 3] });
    const ST = STRUTTURE[zone.id];
    const cx = (o) => o.shape === 'rect' ? o.x + o.w / 2 : o.x, cyo = (o) => o.shape === 'rect' ? o.y + o.h / 2 : o.y;
    const radOf = (type) => { const P = PROPS[type]; return P.shape === 'rect' ? Math.max(P.w, P.h) / 2 : (type === 'tree' ? 40 : P.r); };
    const tryAdd = (type, x, y, extra) => {
      const P = PROPS[type], hw = P.shape === 'rect' ? P.w / 2 : P.r;
      if (x - hw < 110 || x + hw > ROOM_W - 110 || y < 240 || y > ROOM_H - 140 || overlaps(x, y, radOf(type) * 0.75)) return null;
      return add(type, x, y, extra);
    };
    if (kind === 'boss') {
      if (zone.id === 'super') { for (const y of [330, 520, 710]) for (const x of [330, 1270]) if (Math.random() < 0.85) add('shelf', x, y); }
      else if (zone.id === 'piscina') { R.pool = add('pool', 800, 470, { w: 760, h: 380 }); scatter(['deckchair', 'umbrella', 'chair', 'deckchair'], 4, 420); }
      else if (zone.id === 'caseificio') { for (const [x, y] of [[260, 330], [1340, 330], [260, 800], [1340, 800]]) add('vat', x, y); }
      else if (zone.id === 'sagra') { add('speaker', 360, 250); add('speaker', 1180, 250); add('longtable', 300, 800); add('longtable', 1300, 800); }
      else if (zone.id === 'comune') { for (const [x, y] of [[350, 330], [1250, 330], [350, 760], [1250, 760]]) add('column', x, y); }
      else if (zone.id === 'sanlorenzo') { add('pond', 1250, 330, { r: 110 }); add('tree', 250, 300); add('tree', 300, 800); add('tree', 1350, 820); }
      else scatter(props.filter(p => p !== 'lamp'), 4, 380);
    } else {
      // disposizione diversa a ogni stanza: mai la stessa della stanza precedente
      const fill = { super: ['shelf', 'shelf', 'freezer', 'pallet', 'checkout'], caseificio: ['wheelrack', 'vat', 'milkcan', 'wheel', 'milkcan', 'vat'], sagra: ['stand', 'longtable', 'longtable', 'speaker'],
        piscina: ['deckchair', 'umbrella', 'chair', 'deckchair'], sanlorenzo: ['tree', 'tree', 'reeds', 'log', 'bench', 'reeds'] }[zone.id] || props.filter(p => p !== 'lamp');
      // elementi grandi fissi della zona, ma in posizioni che cambiano
      if (zone.id === 'piscina') { const w = pick([520, 440, 600]), h = pick([230, 260, 200]); R.pool = add('pool', pick([560, 800, 1040]), rand(470, 560), { w, h }); }
      if (zone.id === 'sanlorenzo') add('pond', pick([rand(420, 640), rand(960, 1180)]), rand(430, 640), { r: rand(110, 150) });
      const blocked = zone.id === 'piscina' || zone.id === 'sanlorenzo';
      const all = ['centro', 'corridoio', 'isole', 'anello', 'diagonale', 'lati'].filter(k => !(blocked && (k === 'centro' || k === 'anello')) && k !== this._lastLayout);
      const lay = R.layout = pick(all); this._lastLayout = lay;
      const pts = [];
      const C = { x: ROOM_W / 2, y: 540 };
      if (lay === 'corridoio') {
        const rows = [rand(320, 390), rand(690, 770)], step = rand(190, 240);
        for (const y of rows) { const gap = randi(1, 4); let i = 0; for (let x = 220 + rand(0, 60); x < ROOM_W - 200; x += step, i++) if (i !== gap && Math.random() > 0.15) pts.push([x, y + rand(-20, 20)]); }
      } else if (lay === 'isole') {
        const anchors = [];
        for (let t = 0; t < 200 && anchors.length < randi(3, 4); t++) { const a = [rand(300, ROOM_W - 300), rand(330, ROOM_H - 230)]; if (anchors.every(b => Math.hypot(a[0] - b[0], a[1] - b[1]) > 400)) anchors.push(a); }
        for (const [ax, ay] of anchors) { pts.push([ax, ay]); for (let k = 0; k < randi(1, 2); k++) { const an = rand(0, TAU); pts.push([ax + Math.cos(an) * 140, ay + Math.sin(an) * 95]); } }
      } else if (lay === 'anello') {
        const n = randi(8, 10), skip = new Set([randi(0, n - 1), randi(0, n - 1)]), off = rand(0, TAU);
        for (let i = 0; i < n; i++) if (!skip.has(i)) { const a = off + i * TAU / n; pts.push([C.x + Math.cos(a) * rand(430, 500), C.y + Math.sin(a) * rand(250, 290)]); }
      } else if (lay === 'diagonale') {
        const dir = Math.random() < 0.5 ? 1 : -1, x0 = dir > 0 ? 260 : ROOM_W - 260, x1 = ROOM_W - x0;
        for (let t = 0; t <= 1.001; t += rand(0.12, 0.16)) if (Math.random() > 0.2 && Math.abs(t - 0.5) > 0.08) pts.push([lerp(x0, x1, t) + rand(-30, 30), lerp(300, 820, t) + rand(-25, 25)]);
        for (let k = 0; k < 2; k++) pts.push([dir > 0 ? rand(1050, 1350) : rand(250, 550), rand(300, 420)], [dir > 0 ? rand(250, 550) : rand(1050, 1350), rand(700, 820)]);
      } else if (lay === 'lati') {
        for (const x of [rand(250, 340), ROOM_W - rand(250, 340)]) for (let y = 300 + rand(0, 40); y < ROOM_H - 170; y += rand(140, 180)) if (Math.random() > 0.2) pts.push([x + rand(-30, 30), y]);
      }
      if (lay === 'centro') scatter(fill, randi(7, 10));
      else {
        for (const [x, y] of pts) { for (let t = 0; t < 4; t++) if (tryAdd(pick(fill), x, y)) break; }
        if (R.props.length < 5) scatter(fill, 5 - R.props.length, 0);
      }
      if (zone.id === 'comune' && lay !== 'lati') { tryAdd('column', 450, 300); tryAdd('column', 1150, 300); }
      // struttura grande al centro solo quando il centro è libero per disegno
      if (ST && ST.centro && (lay === 'centro' || lay === 'anello') && !R.obstacles.some(o => Math.hypot(cx(o) - ROOM_W / 2, cyo(o) - ST.cy) < 190)) add(ST.centro, ROOM_W / 2 + rand(-30, 30), ST.cy, ST.extra || {});
    }
    // strutture renderizzate in Blender sparse
    if (ST) {
      const sparse = ST.centro && kind !== 'boss' && !['centro', 'anello'].includes(R.layout) && Math.random() < 0.5 ? [...ST.sparse, ST.centro] : ST.sparse;
      let n = kind === 'boss' ? Math.min(1, ST.n[0]) : randi(ST.n[0], ST.n[1]), tries = 0;
      while (n > 0 && tries++ < 250) {
        const type = pick(sparse), rad = radOf(type);
        const x = rand(170, ROOM_W - 170), y = rand(270, ROOM_H - 170);
        if (Math.hypot(x - ROOM_W / 2, y - ROOM_H / 2) < (kind === 'boss' ? 380 : 250) || overlaps(x, y, rad)) continue;
        add(type, x, y, type === ST.centro ? ST.extra || {} : {}); n--;
      }
    }
    // barili esplosivi: non in tutte le stanze, al massimo 3, del tipo adatto alla zona
    if (kind !== 'boss' && Math.random() < 0.55) {
      const vars = this.BARILI[zone.id] || ['bidone'];
      let n = pick([1, 2, 2, 3]), tries = 0;
      while (n > 0 && tries++ < 200) {
        const x = rand(200, ROOM_W - 200), y = rand(290, ROOM_H - 190);
        if (Math.hypot(x - ROOM_W / 2, y - ROOM_H + 120) < 330 || overlaps(x, y, 30)) continue;
        add('barile', x, y, { variant: pick(vars), explosive: true }); n--;
      }
    }
    if (!['super', 'piscina', 'caseificio', 'sagra'].includes(zone.id)) {
      if (!R.lights.length) for (const [x, y] of [[180, 230], [1420, 230], [180, 900], [1420, 900]]) if (!R.props.some(o => Math.hypot((o.x + (o.w || 0) / 2) - x, (o.y + (o.h || 0) / 2) - y) < 90)) add('lamp', x, y);
    }
    if (zone.id === 'piscina') for (const [x, y] of [[180, 230], [1420, 230]]) add('lamp', x, y);
    for (let i = 0; i < 6; i++) R.fog.push({ x: rand(0, ROOM_W), y: rand(0, ROOM_H), r: rand(200, 380), vx: rand(-14, 14), vy: rand(-6, 6), a: rand(0.05, 0.1) });
    return R;
  },

  enterRoom() {
    const run = this.run;
    const zi = run.zone, ri = run.room;
    const kind = ri === ROOMS_PER_ZONE - 1 ? 'boss' : 'combat';
    this.room = this.buildRoom(kind, zi, ri);
    this.enemies = []; this.projs = []; this.hazards = []; this.pickups = []; this.lobs = []; this.timers = []; this.bolts = []; this.decals = []; this.superFx = [];
    this.boss = null; FX.clear(); this.roomCleared = false; this.combatAllowed = true; this.interact = []; this.hatch = null;
    this.players.forEach((p, i) => {
      p.x = ROOM_W / 2 + (i - (this.players.length - 1) / 2) * 70; p.y = ROOM_H - 60; p.vx = 0; p.vy = -200; p.swing = null; p.slash = [];
      if (p.down && kind === 'boss') { p.down = false; p.ghost = false; p.hp = Math.round(p.maxHp * 0.3); }
    });
    this.cam.x = ROOM_W / 2; this.cam.y = ROOM_H - 200;
    const zone = ZONES[zi];
    if (kind === 'boss') {
      Music.set('boss', zone.music);
      for (const p of this.players) if (!p.down && p.hp < p.maxHp) p.heal(p.maxHp * 0.25);
      this.later(0.6, () => FX.text(ROOM_W / 2, ROOM_H - 160, 'Nonna Ines vi lancia un panino col salame: +25% salute', '#ff9aaa', 22));
      const info = BOSS_INFO[zone.boss];
      this.later(1.2, () => {
        const by = zone.boss === 'polpo' ? 470 : 380;
        this.boss = new Boss(zone.boss, ROOM_W / 2, by);
        FX.burst(this.boss.x, this.boss.y - 30, 60, zone.accent, 500, 0.9, 6); FX.kick(16); Sfx.play('boom');
      });
      this.card = { title: info.name, sub: info.title, t: 3.2, max: 3.2, boss: true };
    } else {
      Music.set('combat', zone.music);
      // ondate
      const nW = ri === 0 ? 2 : 3;
      const base = 3 + Math.floor(this.tier(zi) * 0.6) + ri;
      this.waves = [];
      for (let w = 0; w < nW; w++) {
        const n = base + w + (this.players.length > 1 ? 2 : 0);
        const list = []; for (let i = 0; i < n; i++) list.push(pick(zone.enemies));
        this.waves.push(list);
      }
      this.waveIdx = 0; this.waveDelay = 1.0;
      if (ri === 0) this.card = { title: zone.name.toUpperCase(), sub: zone.sub, t: 3.2, max: 3.2 };
    }
    if (this.pendingBoons.length) { const q = this.pendingBoons; this.pendingBoons = []; this.later(0.4, () => this.openBoonMenu(q)); }
  },
  spawnWave() {
    const list = this.waves[this.waveIdx++];
    const lvl = this.tier(this.run.zone) + this.run.room * 0.5;
    for (const type of list) {
      let x, y, tries = 0;
      do { x = rand(120, ROOM_W - 120); y = rand(200, ROOM_H - 140); tries++; }
      while (tries < 50 && (this.players.some(p => Math.hypot(p.x - x, p.y - y) < 330) || pointInObstacle(x, y, this.room.obstacles)));
      this.spawnEnemy(type, x, y, lvl);
    }
    Sfx.play('spawn');
  },
  spawnEnemy(type, x, y, lvl) {
    if (lvl === undefined) lvl = this.run ? this.tier(this.run.zone) : 0;
    for (let k = 0; k < 60 && !ENEMIES[type].flying && pointInObstacle(x, y, this.room.obstacles); k++) { x = rand(120, ROOM_W - 120); y = rand(200, ROOM_H - 140); }
    const e = new Enemy(type, x, y, lvl);
    this.enemies.push(e);
    FX.burst(x, y, 14, '#9fff6a', 160, 0.7, 10, { type: 'smoke', add: false });
    return e;
  },
  roomClearCheck() {
    if (this.roomCleared || this.room.kind !== 'combat') return;
    const alive = this.enemies.length;
    if (this.waveIdx < this.waves.length) {
      if (alive <= (this.waveIdx === 0 ? 0 : 1)) { this.waveDelay -= this.dt; if (this.waveDelay <= 0) { this.spawnWave(); this.waveDelay = 1.2; } }
      return;
    }
    if (alive === 0) this.clearRoom();
  },
  // punto libero vicino al personaggio (o al centro dei giocatori) per i premi di fine stanza:
  // un po' spostato verso il centro della stanza, lontano da ostacoli, acqua e bordi; dx sposta di lato (due premi affiancati)
  rewardSpot(dx = 0) {
    const ps = this.players.filter(p => p.alive && !p.down), L = ps.length ? ps : this.players;
    let px = ROOM_W / 2, py = ROOM_H / 2;
    if (L.length) { px = L.reduce((a, p) => a + p.x, 0) / L.length; py = L.reduce((a, p) => a + p.y, 0) / L.length; }
    const a = Math.atan2(ROOM_H / 2 - py, ROOM_W / 2 - px), off = Math.hypot(ROOM_W / 2 - px, ROOM_H / 2 - py) > 60 ? 110 : 0;
    const bx = px + Math.cos(a) * off + dx, by = py + Math.sin(a) * off;
    const free = (x, y) => x > 90 && x < ROOM_W - 90 && y > 230 && y < ROOM_H - 90 && !this.room.obstacles.some(o => {
      if (o.walkable && !o.water) return false;
      if (o.shape === 'rect') { const cx = clamp(x, o.x, o.x + o.w), cy = clamp(y, o.y, o.y + o.h); return Math.hypot(x - cx, y - cy) < 55; }
      return Math.hypot(x - o.x, y - o.y) < o.r + 55;
    });
    if (free(bx, by)) return { x: bx, y: by };
    // se verso il centro c'è un ostacolo, cerca il posto libero più vicino attorno al personaggio
    const ox = px + dx, oy = py;
    for (let r = 70; r <= 700; r += 30) for (let k = 0, n = Math.max(1, Math.round(r / 15)); k < n; k++) {
      const x = ox + Math.cos(k / n * TAU + a) * r, y = oy + Math.sin(k / n * TAU + a) * r;
      if (free(x, y)) return { x, y };
    }
    return { x: ROOM_W / 2 + dx, y: ROOM_H / 2 };
  },
  clearRoom() {
    this.roomCleared = true;
    Sfx.play('clear'); Music.set('explore');
    FX.text(this.cam.x, this.cam.y - 150, 'ZONA LIBERATA', '#ffe9a0', 44);
    for (const p of this.players) if (p.down) { p.down = false; p.ghost = false; p.hp = Math.round(p.maxHp * 0.3); p.inv = 1.5; FX.text(p.x, p.y - 80, 'RIANIMATO!', '#7fffd8', 26); Sfx.play('revive'); }
    for (const p of this.players) if (p.brindisi) p.heal(p.brindisi);
    const rw = this.run.reward;
    if (rw && rw !== 'none') { const q = this.rewardSpot(); this.pickups.push(Object.assign(new Pickup(rw, q.x, q.y), { vx: 0, vy: 0 })); }
    // tombino segreto: al massimo una volta per spedizione, dalla Piazza in poi
    const run = this.run;
    if (this.room.kind === 'combat' && !run.secretSeen && run.zone >= 1 && run.zone <= ZONES.length - 2 && (this.forceSecret || Math.random() < 0.16 + run.zone * 0.035)) this.spawnHatch();
    this.makeDoors();
  },
  // livello di difficoltà della zona, sempre su scala 0..6 qualunque sia il numero di zone
  tier(zi) { return zi * 6 / (ZONES.length - 1); },
  spawnHatch() {
    this.run.secretSeen = true;
    let x, y, k = 0;
    do { x = rand(260, ROOM_W - 260); y = rand(340, ROOM_H - 220); k++; } while (k < 80 && (pointInObstacle(x, y, this.room.obstacles) || Math.hypot(x - ROOM_W / 2, y - ROOM_H / 2 + 40) < 160));
    this.hatch = { x, y };
    this.interact.push({ x, y, r: 75, label: () => 'Scendi nel tombino che grugnisce...', act: () => { if (!this.trans) { Sfx.play('door'); this.transition(() => this.enterSecret()); } } });
    this.later(1.4, () => { FX.text(x, y - 70, 'Un tombino grugnisce...', '#c8ff5a', 24); Sfx.play('tele'); });
  },
  enterSecret() {
    const run = this.run;
    this.room = this.buildRoom('secret', run.zone, run.room);
    this.enemies = []; this.projs = []; this.hazards = []; this.pickups = []; this.lobs = []; this.timers = []; this.bolts = []; this.decals = []; this.superFx = [];
    this.boss = null; FX.clear(); this.roomCleared = false; this.combatAllowed = true; this.interact = []; this.hatch = null;
    this.players.forEach((p, i) => {
      p.x = ROOM_W / 2 + (i - (this.players.length - 1) / 2) * 70; p.y = ROOM_H - 60; p.vx = 0; p.vy = -200; p.swing = null; p.slash = [];
      if (p.down) { p.down = false; p.ghost = false; p.hp = Math.round(p.maxHp * 0.3); }
      if (p.hp < p.maxHp) p.heal(p.maxHp * 0.25);
    });
    this.cam.x = ROOM_W / 2; this.cam.y = ROOM_H - 200;
    Music.set('boss', SECRET_ZONE.music);
    this.later(0.6, () => FX.text(ROOM_W / 2, ROOM_H - 160, 'Che puzza! Meno male che hai la maschera... (+25% salute)', '#c8ff5a', 22));
    this.later(1.3, () => { this.boss = new Boss('verro', ROOM_W / 2, 400); FX.burst(this.boss.x, this.boss.y - 30, 70, '#9fff6a', 520, 1.0, 7); FX.kick(18); Sfx.play('boom'); });
    const info = BOSS_INFO.verro;
    this.card = { title: info.name, sub: info.title, t: 3.4, max: 3.4, boss: true };
  },
  makeDoors() {
    const R = this.room, run = this.run;
    R.doors = [];
    if (R.kind === 'boss') {
      if (run.zone < ZONES.length - 1) R.doors.push({ x: ROOM_W / 2, reward: 'next', open: true });
    } else if (run.room === ROOMS_PER_ZONE - 2) {
      R.doors.push({ x: ROOM_W / 2, reward: 'boss', open: true });
    } else {
      const opts = shuffle(['boon', 'besi', 'cure', 'boon']);
      const a = opts[0]; let b = opts.find(o => o !== a);
      R.doors.push({ x: ROOM_W * 0.33, reward: a, open: true }, { x: ROOM_W * 0.67, reward: b, open: true });
    }
    Sfx.play('door');
  },
  useDoor(d) {
    if (this.trans) return;
    const run = this.run;
    if (d.reward === 'start') { this.transition(() => this.startRun()); return; }
    this.transition(() => {
      if (d.reward === 'next') {
        run.zone++; run.room = 0; run.reward = 'boon';
        SAVE.best = Math.max(SAVE.best, run.zone); saveGame();
        const h = (SAVE.perm.heal || 0) * 0.15;
        if (h) for (const p of this.players) p.heal(p.maxHp * h);
      } else { run.room++; run.reward = d.reward === 'boss' ? 'none' : d.reward; }
      this.enterRoom();
    });
  },
  transition(fn) { this.trans = { t: 0, dur: 0.45, fn, done: false }; },

  // ============================================================
  //  VILLA ANGELI
  // ============================================================
  enterHub() {
    this.mode = 'hub'; this.run = null; this.menu = null; this.boss = null;
    this.room = this.buildRoom('hub', -1, 0);
    this.enemies = []; this.projs = []; this.hazards = []; this.pickups = []; this.lobs = []; this.timers = []; this.bolts = []; this.decals = []; this.superFx = [];
    FX.clear(); this.combatAllowed = false; this.roomCleared = true;
    this.players.forEach((p, i) => { p.resetRun(); p.x = ROOM_W / 2 + (i - (this.players.length - 1) / 2) * 70; p.y = ROOM_H - 120; });
    this.cam.x = ROOM_W / 2; this.cam.y = ROOM_H / 2;
    Music.set('hub', 45);
    this.npcs = this.hubNpcs();
    for (const n of this.npcs) this.room.obstacles.push({ shape: 'circle', x: n.x, y: n.y, r: 16 });
    this.interact = this.hubInteract();
  },
  saveLoadout(p) { SAVE.loadout[p.idx] = { melee: p.meleeIdx, ranged: p.rangedIdx }; saveGame(); },
  startRun() {
    SAVE.runs++; saveGame();
    this.mode = 'run';
    this.run = { zone: 0, room: 0, reward: 'boon', besi: 0, kills: 0, time: 0, fOff: randi(0, 2) };
    for (const p of this.players) p.resetRun();
    if (SAVE.perm.boon) this.pendingBoons = [...this.players];
    this.enterRoom();
  },

  // ============================================================
  //  COMBATTIMENTO: utilità
  // ============================================================
  nearestPlayer(e) { let b = null, bd = 1e9; for (const p of this.players) if (p.alive) { const d = dist(p, e); if (d < bd) { bd = d; b = p; } } return b; },
  // oggetti del livello che si rompono se colpiti (punti vita base)
  // tipo di barile esplosivo per zona
  BARILI: { resid: ['gpl', 'bidone'], piazza: ['tanica', 'gpl'], florida: ['gpl', 'fuochi'], sanlorenzo: ['bidone', 'tanica'], caseificio: ['gpl', 'biogas'],
    super: ['tanica', 'bidone'], piscina: ['cloro'], sagra: ['fuochi', 'gpl'], comune: ['tanica', 'bidone'], porcilaia: ['biogas'] },
  BARILE_COL: { bidone: '#c8281e', gpl: '#ec7a1a', tanica: '#d02018', cloro: '#1a5ab8', fuochi: '#8a5a2a', biogas: '#3a6a2a' },
  BREAKABLE: { barile: 1, bin: 30, cone: 14, barrier: 34, bench: 44, table: 38, chair: 18, deckchair: 24, plant: 20, milkcan: 24, wheel: 40, crate: 30, pallet: 34, speaker: 44, log: 50 },
  DEBRIS: { bin: '#4a5a4a', cone: '#ff7a2a', barrier: '#e8e0d0', bench: '#8a5a3a', table: '#9a6a3a', chair: '#f0f0f0', deckchair: '#3ab0e0', plant: '#3a8a3a', milkcan: '#d0d4d8', wheel: '#e8c060', crate: '#a07a4a', pallet: '#b08a5a', speaker: '#2a2a30', log: '#6a4a2a' },
  breakables() {
    if (this.mode !== 'run' || !this.room) return [];
    const l = [];
    for (const o of this.room.props) {
      if (!(o.type in this.BREAKABLE) || o.broken) continue;
      if (!o._hb) { const rect = o.shape === 'rect'; o._hb = { prop: o, x: rect ? o.x + o.w / 2 : o.x, y: rect ? o.y + o.h / 2 : o.y, r: rect ? Math.min(o.w, o.h) / 2 + 8 : o.r }; }
      l.push(o._hb);
    }
    return l;
  },
  targets() { return this.hittables().concat(this.breakables()); },
  damageProp(o, dmg, ang = 0, src = null) {
    if (o.broken) return;
    if (o.explosive) { this.armBarrel(o, 3, src); return; }
    if (o.hp === undefined) o.hp = this.BREAKABLE[o.type] * (1 + (this.run ? this.run.zone * 0.1 : 0));
    o.hp -= dmg; o.hitT = 0.25; o.hitAng = ang;
    const h = o._hb, col = this.DEBRIS[o.type] || '#8a7a6a';
    FX.burst(h.x, h.y - 20, 5, col, 220, 0.5, 4, { type: 'chunk', add: false, grav: 700, ang, spread: 1.2 });
    Sfx.play('ehit');
    if (o.hp <= 0) this.breakProp(o);
  },
  // barile colpito: miccia di 3 secondi (più breve se innescato da un'altra esplosione)
  armBarrel(o, fuse, src) {
    if (o.fuse !== undefined) { if (fuse < o.fuse) o.fuse = fuse; return; }
    o.fuse = fuse; o.fuseMax = fuse; o.beep = 0; o.armer = src || this.players[0];
    FX.text(o.x, o.y - 70, '!', '#ff3a2a', 34, true); Sfx.play('tele');
  },
  updateBarrels(dt) {
    const R = this.room; if (!R) return;
    for (const o of R.props) {
      if (o.fuse === undefined || o.broken) continue;
      o.fuse -= dt; o.beep -= dt;
      const k = 1 - o.fuse / o.fuseMax;
      if (o.beep <= 0) { o.beep = 0.08 + o.fuse * 0.16; Sfx.beep(600 + k * 900); }
      // scintille della miccia e fumo
      if (Math.random() < dt * 30) FX.add({ x: o.x + rand(-6, 6), y: o.y - 46, vx: rand(-90, 90), vy: rand(-160, -60), grav: 400, life: rand(0.2, 0.4), size: rand(2, 3), color: pick(['#ffe08a', '#ffb02a', '#ffffff']), type: 'spark' });
      if (Math.random() < dt * 6) FX.add({ x: o.x + rand(-5, 5), y: o.y - 48, vx: rand(-10, 10), vy: rand(-50, -30), life: rand(0.6, 1), size: rand(8, 12), type: 'smoke', color: '#555', add: false });
      if (o.fuse <= 0) this.explodeBarrel(o);
    }
  },
  explodeBarrel(o) {
    const R = this.room, v = o.variant || 'bidone', col = this.BARILE_COL[v], src = o.armer;
    const zoneMul = 1 + (this.run ? this.run.zone * 0.15 : 0);
    const rad = v === 'gpl' ? 200 : v === 'fuochi' ? 185 : 170, dmg = 95 * zoneMul;
    o.broken = true; R.props = R.props.filter(q => q !== o); R.obstacles = R.obstacles.filter(q => q !== o);
    const x = o.x, y = o.y;
    // danni: nemici, giocatori vicini (meno), oggetti e altri barili (reazione a catena)
    for (const e of this.hittables()) { const d = dist(e, o); if (d < rad + e.r * 0.5) this.damageEnemy(e, dmg * (d < rad * 0.5 ? 1 : 0.7), src, { ang: Math.atan2(e.y - y, e.x - x), knock: 700, noCrit: true, fin: true }); }
    for (const p of this.players) if (p.alive && dist(p, o) < rad * 0.85) p.hurt(16, null, { barrel: true });
    for (const b of this.breakables()) { if (dist(b, o) > rad + b.r) continue; if (b.prop.explosive) this.armBarrel(b.prop, 0.25 + Math.random() * 0.2, src); else this.damageProp(b.prop, 999, Math.atan2(b.y - y, b.x - x)); }
    // effetto speciale dell'esplosione
    this.superFx.push({ t: 0, dur: 0.9, draw(ctx, f) {
      const t = f.t, k = Math.min(1, t / 0.12), fade = Math.max(0, 1 - t / f.dur);
      ctx.save(); ctx.globalCompositeOperation = 'lighter';
      // palla di fuoco
      const fr = rad * (0.35 + 0.75 * k), fy = y - 30 - t * 60;
      const g = ctx.createRadialGradient(x, fy, 0, x, fy, fr);
      g.addColorStop(0, `rgba(255,255,230,${0.95 * fade})`); g.addColorStop(0.25, `rgba(255,220,110,${0.85 * fade})`);
      g.addColorStop(0.6, `rgba(255,110,30,${0.6 * fade})`); g.addColorStop(1, 'rgba(120,20,0,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, fy, fr, 0, TAU); ctx.fill();
      // anello d'urto a terra
      const sr = rad * (0.2 + 1.4 * Math.min(1, t / 0.35)), sa = Math.max(0, 1 - t / 0.35);
      ctx.strokeStyle = `rgba(255,230,170,${0.9 * sa})`; ctx.lineWidth = 10 * sa + 1;
      ctx.beginPath(); ctx.ellipse(x, y, sr, sr * 0.45, 0, 0, TAU); ctx.stroke();
      ctx.restore();
    } });
    FXS.play(v === 'cloro' || v === 'biogas' ? 'acid' : 'explosion', x, y, { add: false, scale: rad / 70, speed: 1.7 });
    FXS.play('explosion', x, y - 20, { add: true, scale: rad / 95, speed: 2.2, alpha: 0.8 });
    FX.burst(x, y - 30, 40, '#ffb02a', 620, 0.6, 4, { type: 'spark' });
    FX.burst(x, y - 30, 16, col, 520, 1.1, 8, { type: 'chunk', add: false, grav: 1000 });
    for (let i = 0; i < 14; i++) { const a = rand(0, TAU), d = rand(0, rad * 0.6); FX.add({ x: x + Math.cos(a) * d, y: y - 20 + Math.sin(a) * d * 0.5, vx: rand(-40, 40), vy: rand(-110, -40), life: rand(1.2, 2.2), size: rand(18, 34), type: 'smoke', color: pick(['#3a3430', '#4a4440', '#2a2624']), add: false, drag: 1 }); }
    for (let i = 0; i < 18; i++) { const a = rand(0, TAU), d = rand(0, rad * 0.7); FX.add({ x: x + Math.cos(a) * d, y: y + Math.sin(a) * d * 0.5, vx: 0, vy: rand(-60, -20), life: rand(0.6, 1.6), size: rand(3, 6), color: pick(['#ff8a2a', '#ffcf4a', '#ff5a1a']), drag: 2 }); }
    // effetti particolari per tipo
    if (v === 'fuochi') {
      for (let i = 0; i < 70; i++) { const a = rand(-Math.PI, 0), s = rand(300, 900); FX.add({ x, y: y - 30, vx: Math.cos(a) * s * 0.7, vy: Math.sin(a) * s, grav: 500, life: rand(0.6, 1.3), size: rand(2, 4), color: pick(['#ff3a5a', '#3ad8ff', '#ffe14a', '#7aff6a', '#ff8ae0', '#ffffff']), type: 'spark', drag: 1.2 }); }
      for (let i = 0; i < 4; i++) this.later(0.25 + i * 0.18, () => { const bx = x + rand(-160, 160), by = y - rand(140, 260); FX.burst(bx, by, 26, pick(['#ff3a5a', '#3ad8ff', '#ffe14a', '#ff8ae0']), 300, 0.7, 3, { type: 'spark', grav: 200 }); FX.ring(bx, by, 60, '#ffffff', 0.25, 3); Sfx.play('crit'); });
    } else if (v === 'tanica') {
      this.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x, y, r: rad * 0.6, delay: 0, dur: 3, tick: 0.4, dmg: 8 * zoneMul, team: 'player', color: '#ff7a1a', owner: src, knock: 0 }));
      this.burnZone(x, y, rad * 0.6, 3);
    } else if (v === 'cloro' || v === 'biogas') {
      const gc = v === 'cloro' ? '#c8ffe8' : '#8adc3a';
      this.addHazard(new Hazard({ type: 'circle', kind: 'puddle', x, y, r: rad * 0.75, delay: 0, dur: 4, tick: 0.5, dmg: 7 * zoneMul, slow: 0.4, team: 'player', color: gc, owner: src, knock: 0 }));
      for (let i = 0; i < 16; i++) { const a = rand(0, TAU), d = rand(0, rad * 0.7); FX.add({ x: x + Math.cos(a) * d, y: y + Math.sin(a) * d * 0.5, vx: rand(-20, 20), vy: rand(-30, -10), life: rand(2, 3.5), size: rand(22, 40), type: 'smoke', color: gc, add: false, drag: 0.5 }); }
    } else if (v === 'gpl') {
      FX.ring(x, y - 30, rad * 1.6, '#9ad8ff', 0.4, 6);
    }
    this.decals.push({ x, y, r: rad * 0.55, a: rand(0, TAU), scorch: true });
    if (this.decals.length > 60) this.decals.shift();
    // lampo di luce nella stanza
    const L = { x, y: y - 40, r: rad * 3, color: '#ffb050' }; R.lights.push(L); this.later(0.35, () => { R.lights = R.lights.filter(l => l !== L); });
    FX.shock(x, y - 20, rad * 6, 1.3, 0.6); FX.kick(20); FX.stop(0.05); FX.flash = 0.22; FX.flashColor = '#ffa040';
    Sfx.play('barrel');
  },
  // barile innescato: trema sempre di più, lampeggia rosso, cerchio del raggio d'esplosione e conto alla rovescia
  drawArmedBarrel(ctx, o, t) {
    const k = 1 - o.fuse / o.fuseMax, v = o.variant || 'bidone', rad = v === 'gpl' ? 200 : v === 'fuochi' ? 185 : 170;
    const blink = Math.sin(t * (8 + k * 30)) > 0;
    ctx.save();
    ctx.strokeStyle = `rgba(255,60,40,${0.35 + 0.35 * k})`; ctx.lineWidth = 3; ctx.setLineDash([16, 12]); ctx.lineDashOffset = -t * 90;
    ctx.beginPath(); ctx.ellipse(o.x, o.y, rad, rad * 0.5, 0, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = `rgba(255,40,20,${0.05 + 0.12 * k * (blink ? 1 : 0.5)})`; ctx.beginPath(); ctx.ellipse(o.x, o.y, rad * k, rad * 0.5 * k, 0, 0, TAU); ctx.fill();
    ctx.restore();
    const sh = 1 + k * 4, dx = Math.sin(t * 70) * sh, sc = 1 + k * 0.12 + (blink ? 0.03 : 0), key = 'p_barile_' + v;
    if (SPR.has(key)) {
      SPR.draw(ctx, key, 'idle', 0, o.x + dx, o.y, sc);
      if (blink) { ctx.save(); ctx.globalAlpha = 0.35 + 0.5 * k; SPR.draw(ctx, key, 'idle', 0, o.x + dx, o.y, sc, false, false, 0, '#ff2a1a'); ctx.restore(); }
    } else PROPS.barile.draw(ctx, o, t);
    glowDot(ctx, o.x + dx, o.y - 46, 22 + k * 20, `rgba(255,${blink ? 80 : 160},40,${0.5 + 0.4 * k})`);
    const n = Math.ceil(o.fuse);
    ctx.save(); ctx.font = `900 ${26 + (1 - (o.fuse % 1)) * 10}px Georgia, serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 5; ctx.strokeStyle = '#000'; ctx.strokeText(n, o.x, o.y - 88); ctx.fillStyle = blink ? '#ffffff' : '#ff4a2a'; ctx.fillText(n, o.x, o.y - 88); ctx.restore();
  },
  // fiammelle che restano a terra per qualche secondo
  burnZone(x, y, r, dur) {
    for (let i = 0; i < Math.ceil(dur / 0.15); i++) this.later(i * 0.15, () => { for (let k = 0; k < 3; k++) { const a = rand(0, TAU), d = rand(0, r); FX.add({ x: x + Math.cos(a) * d, y: y + Math.sin(a) * d * 0.55, vx: rand(-10, 10), vy: rand(-90, -50), life: rand(0.3, 0.6), size: rand(4, 8), color: pick(['#ffb02a', '#ff6a1a', '#ffe08a']), drag: 1 }); } });
  },
  breakProp(o) {
    const R = this.room, h = o._hb, col = this.DEBRIS[o.type] || '#8a7a6a';
    o.broken = true;
    R.props = R.props.filter(q => q !== o); R.obstacles = R.obstacles.filter(q => q !== o);
    FX.burst(h.x, h.y - 20, 16, col, 380, 0.9, 7, { type: 'chunk', add: false, grav: 900 });
    FX.burst(h.x, h.y - 20, 8, '#d8cdb8', 140, 0.8, 14, { type: 'smoke', add: false });
    FXS.play('poof', h.x, h.y, { add: false, scale: Math.max(0.6, h.r / 30), speed: 1.4, alpha: 0.9 });
    FX.kick(4); Sfx.play('crash');
    this.decals.push({ x: h.x, y: h.y, r: h.r * 0.7, a: rand(0, TAU), debris: col });
    if (this.decals.length > 60) this.decals.shift();
    // bottino casuale: Bèsi oppure una piccola cura
    const r = Math.random();
    if (r < 0.45) { const n = randi(1, 3); for (let i = 0; i < n; i++) this.pickups.push(new Pickup('coin', h.x, h.y, 1)); }
    else if (r < 0.7) this.pickups.push(new Pickup('cura', h.x, h.y, 8));
  },
  hittables() { const l = this.enemies.filter(e => !e.dead && e.state !== 'spawn'); if (this.boss && !this.boss.dead) l.push(this.boss); return l; },
  autoAimTarget(p, aim) {
    let best = null, bs = 1e9;
    for (const e of this.hittables()) { const d = dist(p, e); if (d > 520) continue; const da = Math.abs(angDiff(aim, angTo(p, e))); if (da > 0.65) continue; const s = da * 300 + d; if (s < bs) { bs = s; best = e; } }
    return best;
  },
  addProj(p) { this.projs.push(p); return p; },
  addHazard(h) { this.hazards.push(h); return h; },
  enemyShot(x, y, ang, spd, dmg, o = {}) {
    return this.addProj(new Proj(Object.assign({ x, y: y + 22, vx: Math.cos(ang) * spd, vy: Math.sin(ang) * spd, r: o.r || 9, dmg, team: 'enemy', life: 4, z: 22 }, o)));
  },
  lob(x, y, tx, ty, T, r, dmg, kind, color) {
    this.lobs.push({ x0: x, y0: y + 30, x1: tx, y1: ty, T, t: 0, kind, color });
    if (r > 0) this.addHazard(new Hazard({ type: 'circle', kind: 'lob', x: tx, y: ty, r, delay: T, dmg, color: color || '#ff7a3a' }));
  },
  clearEnemyShots(p, r) { for (const pr of this.projs) if (pr.team === 'enemy' && dist(pr, p) < r) { pr.dead = true; FX.burst(pr.x, pr.y - pr.z, 3, '#7fffd8', 100, 0.3, 3); } },
  // scia della schivata: copie del personaggio nel colore delle lenti che svaniscono, più una striscia di luce lungo il percorso
  afterimage(p) {
    const key = p.sprite || 'giocatore' + (p.idx + 1), spr = SPR.has(key);
    const s = p.r / 16 * CHAR_SCALE, flip = Math.cos(p.aim) < 0, f = this.time * 14, prev = p._trail;
    p._trail = { x: p.x, y: p.y };
    FX.add({ type: 'ghost', x: p.x, y: p.y, life: 0.34, drag: 0, add: true, color: p.lensHex, draw(ctx, q, t) {
      if (spr) {
        ctx.globalAlpha = t * 0.6;
        const sc = s * (1 + (1 - t) * 0.12);
        SPR.draw(ctx, key, 'dash', f, q.x, q.y, sc, flip, false, 0, q.color);
      } else {
        ctx.fillStyle = hexA(q.color, 0.5); ctx.beginPath(); ctx.ellipse(q.x, q.y - 22, 13, 20, 0, 0, TAU); ctx.fill(); ctx.beginPath(); ctx.arc(q.x + 2, q.y - 50, 11, 0, TAU); ctx.fill();
      }
    } });
    if (prev && Math.hypot(p.x - prev.x, p.y - prev.y) < 80) {
      FX.add({ type: 'ghost', x: p.x, y: p.y, x0: prev.x, y0: prev.y, life: 0.3, drag: 0, add: true, color: p.lensHex, draw(ctx, q, t) {
        ctx.globalAlpha = t * 0.9; ctx.lineCap = 'round';
        for (const [w, a, h] of [[26 * t, 0.18, 30], [10 * t, 0.45, 30], [4 * t, 0.9, 30]]) {
          ctx.strokeStyle = hexA(q.color, a); ctx.lineWidth = w;
          ctx.beginPath(); ctx.moveTo(q.x0, q.y0 - h); ctx.lineTo(q.x, q.y - h); ctx.stroke();
        }
      } });
    }
    if (Math.random() < 0.7) FX.add({ x: p.x + rand(-10, 10), y: p.y - rand(10, 60), vx: rand(-40, 40), vy: rand(-60, -10), life: rand(0.25, 0.5), size: rand(2, 3.5), color: p.lensHex, drag: 2 });
  },
  addBesi(v) {
    const m = 1 + 0.15 * (SAVE.perm.besi || 0);
    const g = Math.max(1, Math.round(v * m));
    SAVE.besi += g; if (this.run) this.run.besi += g;
    this.besiPulse = 0.3;
  },
  damageEnemy(e, dmg, src, o = {}) {
    if (e.dead || e.state === 'spawn') return;
    if (o.melee && src && src.addSuper) src.addSuper(dmg);
    let crit = false;
    if (src && src.idx !== undefined) {
      if (src.execute && e.hp / e.maxHp < 0.3) dmg *= 1 + src.execute;
      if (src.firstStrike && e.hp >= e.maxHp) dmg *= 1 + src.firstStrike;
      if (src.lastStand && src.hp / src.maxHp < 0.35) dmg *= 1 + src.lastStand;
      if (src.aged && this.run) dmg *= 1 + src.aged * this.run.zone;
    }
    if (src && !o.noCrit && Math.random() < (src.crit || 0)) { crit = true; dmg *= 2.5; }
    if (e.def && e.def.armor && o.ang !== undefined && (o.melee || o.ranged) && Math.abs(angDiff(e.face, o.ang + Math.PI)) < 1.15) {
      dmg *= 1 - e.def.armor;
      if (!e.blockT || this.time - e.blockT > 0.5) { e.blockT = this.time; FX.text(e.x, e.y - 80, 'PARATO!', '#cfd8e0', 18); FX.burst(e.x + Math.cos(e.face) * 20, e.y - 30, 8, '#e0e8f0', 260, 0.25, 3, { type: 'spark' }); Sfx.play('deny'); }
    }
    e.hp -= dmg; e.flash = 0.1;
    const kb = (o.knock || 100) * (e.isBoss ? 0.08 : 1);
    e.kx += Math.cos(o.ang || 0) * kb; e.ky += Math.sin(o.ang || 0) * kb;
    if (e.isBoss && e.id === 'giostra') { const kids = e.kids.filter(k => k.alive); if (kids.length) pick(kids).hurt = 0.15; }
    FX.text(e.x, e.y - (e.isBoss ? 90 : 55), Math.round(dmg), crit ? '#ffe14a' : (o.ranged ? '#cfe8ff' : '#ffffff'), crit ? 30 : 20, crit);
    const goo = e.look && e.look.kind === 'cart' ? '#ccc' : '#8fdc4a';
    FX.burst(e.x, e.y - 25, crit ? 14 : 7, goo, 260, 0.45, 4, { ang: o.ang, spread: 0.8, add: false, grav: 400 });
    FX.burst(e.x, e.y - 25, 5, '#fff6c0', 340, 0.18, 2, { ang: o.ang, spread: 0.6, type: 'spark' });
    if (!o.chained) FXS.play(crit ? 'crit' : 'hit', e.x - Math.cos(o.ang || 0) * e.r * 0.6, e.y - Math.sin(o.ang || 0) * e.r * 0.6, { ang: o.ang || 0, oy: e.isBoss ? 45 : 25, scale: crit ? 0.95 : (o.fin ? 0.9 : 0.7), speed: 1.3 });
    Sfx.play(crit ? 'crit' : 'hit');
    if (o.charged) FXS.play('impact', e.x, e.y, { ang: o.ang || 0, oy: e.isBoss ? 45 : 25, scale: 1.1, speed: 1.3, add: true });
    if (o.melee) { FX.stop(o.fin ? 0.075 : 0.035); FX.kick(o.fin ? 7 : 3); if (o.fin) FX.shock(e.x, e.y - 20, 260, 0.5, 0.3); }
    if (o.melee && src && src.burn) { e.burnT = 3; e.burnDps = src.burn; e.burnSrc = src; e.poisoned = false; }
    if (o.poison) { e.burnT = 3; e.burnDps = Math.max(e.poisoned && e.burnT > 0 ? e.burnDps : 0, o.poison); e.burnSrc = src; e.poisoned = true; e.bleeding = !!o.bleed; }
    if (o.ranged && src && src.freeze && !e.isBoss) { e.slowT = 2; e.slow = src.freeze; }
    if (o.slow && !e.isBoss) { e.slowT = Math.max(e.slowT || 0, 1.5); e.slow = Math.max(e.slowT > 1.5 ? e.slow || 0 : 0, o.slow); }
    if (src && src.chain && !o.chained && (o.melee || o.ranged)) {
      let best = null, bd = 240; for (const t of this.hittables()) if (t !== e) { const d = dist(t, e); if (d < bd) { bd = d; best = t; } }
      if (best) { this.bolts.push({ x0: e.x, y0: e.y - 25, x1: best.x, y1: best.y - 25, t: 0.15 }); FXS.play('zap', best.x, best.y, { oy: 25, scale: 0.8, speed: 1.4 }); this.damageEnemy(best, src.chain, src, { ang: angTo(e, best), knock: 50, chained: true, noCrit: true }); }
    }
    if (e.state === 'wind' && o.fin && !e.isBoss) { e.state = 'recover'; e.st = 0.5; }
    if (e.hp <= 0) e.isBoss ? this.killBoss(e) : this.killEnemy(e, src);
  },
  killEnemy(e, src, exploded) {
    if (e.dead) return; e.dead = true;
    FX.burst(e.x, e.y - 20, 22, '#7fcf3a', 320, 0.7, 6, { add: false, grav: 500 });
    FX.burst(e.x, e.y - 20, 10, '#5a7a3a', 220, 0.8, 7, { type: 'chunk', add: false, grav: 600 });
    FX.burst(e.x, e.y - 20, 6, '#9fff6a', 120, 0.9, 16, { type: 'smoke', add: false });
    this.decals.push({ x: e.x + rand(-6, 6), y: e.y + rand(-4, 4), r: rand(14, 26), a: rand(0, TAU) });
    if (this.decals.length > 60) this.decals.shift();
    Sfx.play('die');
    FXS.play(this.room && this.room.zone && this.room.zone.id === 'piscina' ? 'splash' : 'acid', e.x, e.y + 4, { add: false, scale: clamp(e.r / 26, 0.6, 1.4), speed: 1.4 });
    if (this.run) this.run.kills++;
    if (!exploded) { let n = e.def.besi; if (n === 0 && Math.random() < 0.3) n = 1; for (let i = 0; i < n; i++) this.pickups.push(new Pickup('coin', e.x, e.y, 1)); }
    if (e.def.split && !exploded) {
      const sp = e.def.split, lvl = this.run ? this.tier(this.run.zone) : 0;
      for (let i = 0; i < sp.n; i++) { const a = i * TAU / sp.n + rand(-0.3, 0.3); const c = this.spawnEnemy(sp.type, e.x + Math.cos(a) * 30, e.y + Math.sin(a) * 24, lvl); c.st = 0.35; c.kx = Math.cos(a) * 300; c.ky = Math.sin(a) * 300; }
    }
    if (src && src.lifesteal) src.heal(src.lifesteal);
    if (src && src.confetti) for (let i = 0; i < src.confetti; i++) { const a = rand(0, TAU); this.addProj(new Proj({ x: e.x, y: e.y, vx: Math.cos(a) * 380, vy: Math.sin(a) * 380, r: 8, dmg: 9 * src.rangedMul, team: 'player', life: 1.3, kind: 'note', color: pick(['#ff8ae0', '#8ad8ff', '#ffe14a']), owner: src, homing: 7, z: 22 })); }
    if (src && src.poisonCloud) this.addHazard(new Hazard({ type: 'circle', kind: 'gas', x: e.x, y: e.y, r: 75, delay: 0, dur: 2.2, tick: 0.5, dmg: src.poisonCloud, team: 'player', color: '#6aff8a', owner: src }));
  },
  killBoss(b) {
    if (b.dead) return; b.dead = true;
    Sfx.play('bossdie'); FX.kick(26); FX.shock(b.x, b.y - 30, 2000, 2, 1.2); this.timeScale = 0.25; this.later(0.6, () => this.timeScale = 1);
    for (let i = 0; i < 6; i++) this.later(i * 0.12, () => { FX.burst(b.x + rand(-40, 40), b.y - rand(10, 80), 40, pick(['#9fff6a', '#ffe14a', '#ff8a3a']), 600, 1.0, 7); FX.ring(b.x, b.y - 30, 300 + i * 40, '#ffe9a0', 0.6, 10); });
    for (const e of this.enemies) this.killEnemy(e, null, true);
    this.projs = this.projs.filter(p => p.team !== 'enemy'); this.hazards = [];
    b.say('Noooo...!');
    this.roomCleared = true;
    const zi = this.run.zone;
    for (let i = 0; i < 25 + zi * 6; i++) this.pickups.push(new Pickup('coin', b.x, b.y, 1));
    const last = zi === ZONES.length - 1 && b.id !== 'verro';
    for (const p of this.players) if (p.brindisi && p.alive) p.heal(p.brindisi);
    SAVE.beaten = SAVE.beaten || {};
    const firstKill = !SAVE.beaten[b.id]; SAVE.beaten[b.id] = true; saveGame();
    const unlocked = [...WEAPONS.melee, ...WEAPONS.ranged].filter(w => w.unlock === b.id && b.id !== 'verro');
    if (firstKill && unlocked.length) this.later(2.4, () => { this.card = { title: 'NUOVE ARMI SBLOCCATE', sub: unlocked.map(w => w.name).join(' e ') + ': le trovi sulle rastrelliere di Villa Angeli', t: 4.5, max: 4.5 }; Sfx.play('revive'); });
    if (b.id === 'verro') this.secretWin();
    this.later(1.2, () => {
      if (last) { const q = this.rewardSpot(); this.pickups.push(Object.assign(new Pickup('antidoto', q.x, q.y), { vx: 0, vy: 0 })); }
      else { const q1 = this.rewardSpot(-80), q2 = this.rewardSpot(80); this.pickups.push(Object.assign(new Pickup('boon', q1.x, q1.y), { vx: 0, vy: 0 })); this.pickups.push(Object.assign(new Pickup('cure', q2.x, q2.y), { vx: 0, vy: 0 })); }
      for (const p of this.players) if (p.down) { p.down = false; p.ghost = false; p.hp = Math.round(p.maxHp * 0.4); FX.text(p.x, p.y - 80, 'RIANIMATO!', '#7fffd8', 26); }
      Music.set('explore'); Sfx.play('clear');
      this.makeDoors();
      FX.text(ROOM_W / 2, ROOM_H / 2 - 150, `${b.name} SCONFITTO!`, '#ffe14a', 40);
    });
    this.boss = b; // resta per il fumetto, poi rimosso
    this.later(2.0, () => { if (this.boss === b) this.boss = null; });
  },
  secretWin() {
    const first = !SAVE.secret;
    SAVE.secret = (SAVE.secret || 0) + 1; saveGame();
    for (let i = 0; i < 30; i++) this.pickups.push(new Pickup('coin', ROOM_W / 2, 420, 1));
    this.later(2.2, () => {
      if (first) { this.card = { title: 'ARMA SEGRETA SBLOCCATA', sub: 'La Mannaia del Norcino ti aspetta sulla rastrelliera di Villa Angeli', t: 4, max: 4 }; Sfx.play('revive'); }
      else FX.text(ROOM_W / 2, ROOM_H / 2 - 110, `Verro Zero abbattuto ${SAVE.secret} volte!`, '#c8ff5a', 26);
    });
  },
  collectReward(pk, p) {
    pk.dead = true;
    if (pk.type === 'boon') { this.openBoonMenu(this.players.filter(q => q.alive)); }
    else if (pk.type === 'besi') { const v = 25 + this.run.zone * 10; this.addBesi(v); FX.text(pk.x, pk.y - 60, `+${v} Bèsi`, '#ffd23a', 32); Sfx.play('buy'); }
    else if (pk.type === 'cure') { for (const q of this.players) if (q.alive) q.heal(q.maxHp * 0.4); FX.text(pk.x, pk.y - 60, 'Cotechino con purè! +40% salute', '#ff9aaa', 26); Sfx.play('heal'); }
    else if (pk.type === 'antidoto') { this.win(); }
    FX.burst(pk.x, pk.y - 20, 40, '#ffe9a0', 400, 0.8, 5); FX.ring(pk.x, pk.y, 160, '#ffe9a0', 0.5, 8);
  },
  // ---------- menu potenziamenti ----------
  openBoonMenu(queue) {
    queue = queue.filter(Boolean); if (!queue.length) return;
    const p = queue[0];
    const avail = BOONS.filter(b => (p.boons[b.id] || []).length < b.max && (!b.zone || this.run.zone >= ZONES.findIndex(z => z.id === b.zone)));
    const choices = shuffle(avail.slice()).slice(0, 3).map(b => {
      let r = Math.random() * 100, rar = 0; if (r < RARITY[2].w + this.run.zone * 1.5) rar = 2; else if (r < RARITY[2].w + RARITY[1].w + this.run.zone * 2) rar = 1;
      return { b, rar };
    });
    this.menu = { type: 'boon', p, queue: queue.slice(1), choices, sel: 0, t: 0 };
    Sfx.play('boon');
  },
  pickBoon(c) {
    const m = this.menu, p = m.p;
    (p.boons[c.b.id] ||= []).push(c.rar);
    p.recalc();
    if (c.b.id === 'maxHp') p.heal(c.b.vals[c.rar]);
    if (c.b.id === 'ammo') p.ammo = p.ammoMax;
    if (c.b.id === 'dashCharge') p.dashCharges = p.dashMax;
    FX.text(p.x, p.y - 90, c.b.name + '!', PATRONS[c.b.patron].color, 28);
    FX.burst(p.x, p.y - 30, 40, PATRONS[c.b.patron].color, 380, 0.8, 5); FX.ring(p.x, p.y, 140, PATRONS[c.b.patron].color, 0.5, 8);
    Sfx.play('buy');
    this.menu = null;
    if (m.queue.length) this.later(0.25, () => this.openBoonMenu(m.queue));
  },
  win() {
    SAVE.wins++; SAVE.best = ZONES.length; saveGame();
    this.recordEnd(true); this.mode = 'win'; this.deathT = 0; Music.set('hub', 52);
    Sfx.play('revive');
  },
  die() { this.recordEnd(false); this.mode = 'dead'; this.deathT = 0; saveGame(); Music.set('hub', 40); },

  // ============================================================
  //  UPDATE
  // ============================================================
  update(raw) {
    this.time += raw;
    FX.update(raw * (this.menu ? 0 : 1));
    if (Input.keyP('KeyM')) Sfx.toggleMute();
    if (this.trans) {
      const t = this.trans; t.t += raw;
      if (!t.done && t.t >= t.dur) { t.done = true; t.fn(); }
      if (t.t >= t.dur * 2) this.trans = null;
    }
    if (this.card) { this.card.t -= raw; if (this.card.t <= 0) this.card = null; }
    if (this.besiPulse) this.besiPulse = Math.max(0, this.besiPulse - raw);

    if (this.mode === 'title') {
      const j = Input.joinPresses();
      if (j.length) { Sfx.unlock(); this.players = [new Player(0, j[0])]; if (j[0] === 'kb2') Input.kb2Active = true; this.transition(() => this.enterHub()); this.mode = 'titleout'; }
      return;
    }
    if (this.mode === 'titleout') return;
    if (this.mode === 'dead' || this.mode === 'win') {
      this.deathT += raw;
      if (this.deathT > 1.2 && Input.menu().ok) { this.mode = 'busy'; this.transition(() => this.enterHub()); }
      return;
    }
    if (this.mode === 'busy') return;
    // menu aperti
    if (this.menu) { this.updateMenu(raw); return; }
    // pausa
    for (const p of this.players) if (Input.read(p.dev).startP) { this.menu = { type: 'pause', sel: 0, dev: p.dev }; Sfx.play('select'); return; }
    // ingresso coop
    if (this.mode === 'hub' && this.players.length < 2) {
      for (const d of Input.joinPresses()) {
        if (this.players.some(p => p.dev === d)) continue;
        if (d === 'kb' && this.players[0].dev === 'kb2') continue;
        const np = new Player(this.players.length, d); np.x = this.players[0].x + 60; np.y = this.players[0].y;
        this.players.push(np); if (d === 'kb2') Input.kb2Active = true;
        FX.text(np.x, np.y - 80, 'GIOCATORE 2 PRONTO!', np.lensHex, 30); FX.ring(np.x, np.y, 120, np.lensHex, 0.5, 8); Sfx.play('revive');
        break;
      }
    }
    if (FX.hitstop > 0) { FX.hitstop -= raw; return; }
    const dt = raw * this.timeScale; this.dt = dt;
    if (this.run) this.run.time += dt;
    // timer
    for (let i = this.timers.length - 1; i >= 0; i--) { const t = this.timers[i]; t.t -= dt; if (t.t <= 0) { this.timers.splice(i, 1); t.fn(); } }
    // giocatori
    for (const p of this.players) {
      const c = Input.read(p.dev);
      p.update(dt, c);
      if (c.interactP && !p.down) {
        const it = this.nearInteract(p); if (it) it.act(p);
      }
    }
    // rianimazione del compagno
    for (const p of this.players) if (p.down) {
      const helper = this.players.find(q => q !== p && q.alive && dist(q, p) < 70);
      if (helper) { p.reviveProg += dt / 2.2; if (p.reviveProg >= 1) { p.down = false; p.ghost = false; p.hp = Math.round(p.maxHp * 0.35); p.inv = 2; Sfx.play('revive'); FX.ring(p.x, p.y, 150, '#7fffd8', 0.5, 8); FX.text(p.x, p.y - 80, 'RIANIMATO!', '#7fffd8', 26); } }
      else p.reviveProg = Math.max(0, p.reviveProg - dt * 0.5);
    }
    // porte
    if (this.roomCleared && !this.trans) {
      for (const d of this.room.doors) {
        if (!d.open) continue;
        if (this.players.some(p => p.alive && p.y < 70 && Math.abs(p.x - d.x) < 70)) { if (this.pickups.some(q => q.type !== 'coin') && d.reward !== 'start') { if (!this.warnT || this.time - this.warnT > 2) { this.warnT = this.time; FX.text(d.x, 140, 'Raccogli prima la ricompensa!', '#ffe9a0', 22); } continue; } this.useDoor(d); break; }
      }
    }
    // nemici
    for (const e of this.enemies) e.update(dt);
    // separazione
    const E = this.enemies;
    for (let i = 0; i < E.length; i++) for (let j = i + 1; j < E.length; j++) {
      const a = E[i], b = E[j]; const dx = b.x - a.x, dy = b.y - a.y, d = Math.hypot(dx, dy), m = a.r + b.r;
      if (d < m && d > 0) { const push = (m - d) / 2; a.x -= dx / d * push; a.y -= dy / d * push; b.x += dx / d * push; b.y += dy / d * push; }
    }
    if (this.boss && !this.boss.dead) this.boss.update(dt);
    for (const p of this.projs) p.update(dt);
    for (const h of this.hazards) h.update(dt);
    this.updateBarrels(dt);
    for (const f of this.superFx) { f.t += dt; if (f.update) f.update(dt, f); }
    this.superFx = this.superFx.filter(f => f.t < f.dur);
    for (const pk of this.pickups) pk.update(dt);
    for (const l of this.lobs) l.t += dt;
    for (const b of this.bolts) b.t -= dt;
    this.enemies = this.enemies.filter(e => !e.dead);
    for (const p of this.projs) if (p.dead && p.explode && !p.boomed) {
      p.boomed = true;
      this.addHazard(new Hazard({ type: 'circle', x: p.x, y: p.y, r: p.explode.r, delay: 0, dmg: p.explode.dmg, team: 'player', color: p.charged ? p.color : '#ff9a6a', owner: p.owner }));
      if (p.charged) { FX.ring(p.x, p.y - p.z, p.explode.r * 1.3, p.color, 0.4, 8); FX.burst(p.x, p.y - p.z, 30, p.color, 520, 0.5, 5, { type: 'spark' }); FX.kick(10); }
      FXS.play('explosion', p.x, p.y, { add: false, scale: p.explode.r / 120, speed: 2.4 }); FX.shock(p.x, p.y, p.explode.r * 3, 0.7, 0.4);
      FX.burst(p.x, p.y, 20, '#ffb07a', 360, 0.5, 5); FX.kick(6); Sfx.play('boom');
    }
    this.projs = this.projs.filter(p => !p.dead);
    this.hazards = this.hazards.filter(h => !h.dead);
    this.pickups = this.pickups.filter(p => !p.dead);
    this.lobs = this.lobs.filter(l => l.t < l.T);
    this.bolts = this.bolts.filter(b => b.t > 0);
    const amb = AMBIENT[this.room.zone ? this.room.zone.id : 'hub'];
    if (amb) { const vw = this.W / this.cam.z, vh = this.H / this.cam.z; for (const a of amb) if (Math.random() < a.rate * dt) spawnAmbient(a.k, this.cam.x + rand(-vw / 2, vw / 2), this.cam.y + rand(-vh / 2, vh / 2)); }
    for (const f of this.room.fog || []) { f.x += f.vx * dt; f.y += f.vy * dt; if (f.x < -300) f.x = ROOM_W + 300; if (f.x > ROOM_W + 300) f.x = -300; }
    if (this.mode === 'run') {
      this.roomClearCheck();
      if (this.players.every(p => p.down) && this.mode === 'run') { this.mode = 'dying'; this.timeScale = 0.3; this.later(0.5, () => { this.timeScale = 1; this.die(); }); }
    }
    if (this.mode === 'dying') { /* attende il timer */ }
    // il gioco in modalità 'dying' deve continuare a far scorrere i timer
    this.updateCamera(raw);
  },
  nearInteract(p) {
    let best = null, bd = 1e9;
    for (const it of this.interact) { const d = Math.hypot(p.x - it.x, p.y - it.y); if (d < it.r && d < bd) { bd = d; best = it; } }
    return this.mode === 'hub' || this.mode === 'run' ? best : null;
  },
  updateCamera(dt) {
    const ps = this.players.filter(p => p.alive); const L = ps.length ? ps : this.players;
    if (!L.length) return;
    let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9;
    for (const p of L) { minX = Math.min(minX, p.x); maxX = Math.max(maxX, p.x); minY = Math.min(minY, p.y); maxY = Math.max(maxY, p.y); }
    const base = this.H / 900;
    let z = Math.min(base, this.W / (maxX - minX + 700), this.H / (maxY - minY + 520));
    z = Math.max(base * 0.62, z);
    this.cam.z = lerp(this.cam.z, z, 1 - Math.exp(-4 * dt));
    let tx = (minX + maxX) / 2, ty = (minY + maxY) / 2 - 30;
    // anticipo verso la mira (solo giocatore singolo)
    if (L.length === 1) { tx += Math.cos(L[0].aim) * 60; ty += Math.sin(L[0].aim) * 40; }
    const vw = this.W / this.cam.z, vh = this.H / this.cam.z;
    const R = this.room;
    const mx = IMGS['cornice_' + corniceDi(R)] ? 190 : 80, my = mx > 80 ? 170 : 90; // con la cornice 3D si vede di più intorno
    const minCx = R.x0 - mx + vw / 2, maxCx = R.x1 + mx - vw / 2, minCy = R.y0 - (R.kind === 'hub' && IMGS.casolare ? CASOLARE.top : 230) + vh / 2, maxCy = R.y1 + my - vh / 2;
    tx = minCx > maxCx ? (R.x0 + R.x1) / 2 : clamp(tx, minCx, maxCx);
    ty = minCy > maxCy ? (R.y0 + R.y1) / 2 - 70 : clamp(ty, minCy, maxCy);
    const k = 1 - Math.exp(-6 * dt);
    this.cam.x = lerp(this.cam.x, tx, k); this.cam.y = lerp(this.cam.y, ty, k);
  },
  updateMenu(dt) {
    const m = this.menu; m.t = (m.t || 0) + dt;
    if (m.type === 'arms') return this.updateArms(m, dt);
    if (m.type === 'talk') return this.updateTalk(m, dt);
    if (m.type === 'boon') {
      const nav = Input.menu(m.p.dev);
      const any = Input.menu();
      if (nav.left || nav.up) { m.sel = (m.sel + m.choices.length - 1) % m.choices.length; Sfx.play('select'); }
      if (nav.right || nav.down) { m.sel = (m.sel + 1) % m.choices.length; Sfx.play('select'); }
      if (Input.pointer(m.p.dev) && m.hover !== undefined && m.hover >= 0) m.sel = m.hover;
      if (m.t > 0.35 && (nav.ok || (Input.pointer(m.p.dev) && Input.clickP() && m.hover >= 0))) this.pickBoon(m.choices[m.sel]);
      void any;
    } else if (m.type === 'shop') {
      const nav = Input.menu(m.dev);
      if (nav.up) { m.sel = (m.sel + PERMS.length - 1) % PERMS.length; Sfx.play('select'); }
      if (nav.down) { m.sel = (m.sel + 1) % PERMS.length; Sfx.play('select'); }
      if (m.hover !== undefined && m.hover >= 0 && Input.pointer(m.dev)) m.sel = m.hover;
      if (nav.back || Input.read(m.dev).startP) { this.menu = null; return; }
      if (m.t > 0.2 && (nav.ok || (Input.pointer(m.dev) && Input.clickP() && m.hover >= 0))) {
        const P = PERMS[m.sel], lvl = SAVE.perm[P.id] || 0;
        if (lvl >= P.costs.length) { Sfx.play('deny'); }
        else if (SAVE.besi < P.costs[lvl]) { Sfx.play('deny'); m.err = 0.5; }
        else {
          SAVE.besi -= P.costs[lvl]; SAVE.perm[P.id] = lvl + 1; saveGame(); Sfx.play('buy');
          for (const p of this.players) { p.recalc(); p.hp = p.maxHp; p.dashCharges = p.dashMax; p.revives = SAVE.perm.revive || 0; }
          m.bought = 0.4;
        }
      }
      if (m.err) m.err = Math.max(0, m.err - dt); if (m.bought) m.bought = Math.max(0, m.bought - dt);
    } else if (m.type === 'pause') {
      const nav = Input.menu(m.dev);
      const opts = this.pauseOptions();
      if (nav.up) { m.sel = (m.sel + opts.length - 1) % opts.length; Sfx.play('select'); }
      if (nav.down) { m.sel = (m.sel + 1) % opts.length; Sfx.play('select'); }
      if (m.hover !== undefined && m.hover >= 0 && Input.pointer(m.dev)) m.sel = m.hover;
      if (Input.read(m.dev).startP || nav.back) { this.menu = null; return; }
      if (m.t > 0.15 && (nav.ok || (Input.pointer(m.dev) && Input.clickP() && m.hover >= 0))) opts[m.sel].fn();
    }
  },
  pauseOptions() {
    const o = [{ label: 'Riprendi', fn: () => { this.menu = null; } }];
    o.push({ label: Sfx.muted ? 'Audio: SPENTO' : 'Audio: ACCESO', fn: () => Sfx.toggleMute() });
    if (this.mode === 'run') o.push({ label: 'Abbandona e torna a Villa Angeli', fn: () => { this.menu = null; this.die(); } });
    if (this.players.length > 1) o.push({ label: 'Rimuovi Giocatore 2', fn: () => { const p2 = this.players.pop(); if (p2.dev === 'kb2') Input.kb2Active = false; this.menu = null; } });
    return o;
  },

  // ============================================================
  //  RENDER
  // ============================================================
  render() {
    const ctx = this.ctx, W = this.W, H = this.H, hud = this.hctx;
    hud.setTransform(1, 0, 0, 1, 0, 0); hud.clearRect(0, 0, W, H);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#07050c'; ctx.fillRect(0, 0, W, H);
    if (this.mode === 'title' || this.mode === 'titleout') { this.renderTitle(ctx, hud); this.renderTrans(hud); this.present(); return; }
    if (!this.room) return;
    const sh = FX.shake;
    const sx = rand(-sh, sh) * this.cam.z, sy = rand(-sh, sh) * this.cam.z;
    ctx.setTransform(this.cam.z, 0, 0, this.cam.z, W / 2 - this.cam.x * this.cam.z + sx, H / 2 - this.cam.y * this.cam.z + sy);
    this.renderWorld(ctx);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    this.renderLighting(ctx, sx, sy);
    ctx.setTransform(this.cam.z, 0, 0, this.cam.z, W / 2 - this.cam.x * this.cam.z + sx, H / 2 - this.cam.y * this.cam.z + sy);
    FX.draw(ctx, true);
    this.renderBolts(ctx);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    hud.setTransform(this.cam.z, 0, 0, this.cam.z, W / 2 - this.cam.x * this.cam.z + sx, H / 2 - this.cam.y * this.cam.z + sy);
    FX.drawTexts(hud);
    this.renderBubbles(hud);
    hud.setTransform(1, 0, 0, 1, 0, 0);
    this.renderVignette(ctx);
    if (FX.flash > 0) { ctx.fillStyle = hexA(FX.flashColor === '#ff2020' ? '#ff2020' : '#ffffff', FX.flash * 0.25); ctx.fillRect(0, 0, W, H); }
    this.renderHUD(hud);
    this.renderCard(hud);
    if (this.menu) this.renderMenu(hud);
    if (this.mode === 'dead' || this.mode === 'win') this.renderEnd(hud);
    Touch.draw(hud);
    this.renderTrans(hud);
    this.present();
  },
  present() {
    if (!this.usePost) { this.direct.drawImage(this.scene, 0, 0); return; }
    const z = this.room && this.room.zone ? this.room.zone.id : 'hub';
    const shocks = FX.shocks.map(s => { const p = this.worldToScreen(s.x, s.y); const k = 1 - s.t / s.max; return [p.x / this.W, 1 - p.y / this.H, (s.t / s.max) * s.size * this.cam.z / this.H, s.str * k]; });
    const hurt = this.players.some(p => p.hurtFlash > 0) ? 0.006 : 0;
    Post.render(this.scene, {
      time: this.time, thr: this.mode === 'title' || this.mode === 'titleout' ? 0.62 : ({ super: 0.88, piscina: 0.85, comune: 0.82, hub: 0.7, caseificio: 0.9, sagra: 0.74 }[z] || 0.68), bloom: 1.0,
      ca: 0.0011 + FX.shake * 0.00025 + hurt, sat: 1.18, contrast: 1.07, grain: 0.035,
      grade: GRADES[this.mode === 'title' || this.mode === 'titleout' ? 'title' : z] || [1, 1, 1], shocks,
    });
  },
  renderWorld(ctx) {
    const R = this.room, t = this.time, zone = R.zone;
    // fondale esterno
    const cid = corniceDi(R), cim = IMGS['cornice_' + cid];
    ctx.fillStyle = cim ? shade(zone ? zone.accent : '#c89a4a', -0.9) : '#0a0710'; ctx.fillRect(-1200, -900, ROOM_W + 2400, ROOM_H + 1800);
    ctx.drawImage(R.floor, 0, 0);
    // pavimento: chiazze dei nemici uccisi
    for (const d of this.decals) {
      if (d.scorch) { const g = ctx.createRadialGradient(d.x, d.y, 0, d.x, d.y, d.r); g.addColorStop(0, 'rgba(10,6,4,0.7)'); g.addColorStop(0.7, 'rgba(20,12,8,0.4)'); g.addColorStop(1, 'rgba(20,12,8,0)'); ctx.save(); ctx.translate(d.x, d.y); ctx.scale(1, 0.55); ctx.translate(-d.x, -d.y); ctx.fillStyle = g; ctx.beginPath(); ctx.arc(d.x, d.y, d.r, 0, TAU); ctx.fill(); ctx.restore(); continue; }
      if (d.debris) { ctx.fillStyle = hexA(d.debris, 0.55); for (let i = 0; i < 7; i++) { const a = d.a + i * 2.4, rr2 = d.r * (0.3 + (i * 37 % 10) / 14); ctx.fillRect(d.x + Math.cos(a) * rr2 - 3, d.y + Math.sin(a) * rr2 * 0.55 - 2, 6 + (i % 3) * 2, 4); } continue; }
      ctx.fillStyle = 'rgba(90,150,40,0.35)'; ctx.beginPath(); ctx.ellipse(d.x, d.y, d.r, d.r * 0.55, d.a, 0, TAU); ctx.fill();
    }
    // bordi: la cornice 3D (muri, strade e stanze vicine + ombre sul pavimento), se no i muri disegnati
    if (cim) ctx.drawImage(cim, CORNICE.x, CORNICE.y, CORNICE.w, CORNICE.h);
    else { caricaCornice(cid); this.renderWalls(ctx); }
    this.renderFacade(ctx);
    // oggetti a pavimento
    for (const o of R.props) if (o.isFloor) PROPS[o.type].draw(ctx, o, t);
    if (this.hatch) this.renderHatch(ctx, this.hatch, t);
    // pericoli
    for (const h of this.hazards) this.renderHazard(ctx, h);
    // raccoglibili
    for (const pk of this.pickups) this.renderPickup(ctx, pk);
    // interazioni hub (cerchi)
    if (this.mode === 'hub') this.renderHubFloor(ctx);
    // ordinamento per profondità
    const list = [];
    for (const o of R.props) if (!o.isFloor) list.push({ y: o.shape === 'rect' ? o.y + o.h : o.y, f: () => { if (o.fuse !== undefined) return this.drawArmedBarrel(ctx, o, t); if (o.hitT > 0) { o.hitT -= 1 / 60; const k = o.hitT * 24; ctx.save(); ctx.translate(Math.cos(o.hitAng || 0) * k * 0.6 + Math.sin(t * 90) * k * 0.3, 0); PROPS[o.type].draw(ctx, o, t); ctx.restore(); } else PROPS[o.type].draw(ctx, o, t); } });
    for (const e of this.enemies) list.push({ y: e.y, f: () => this.renderEnemy(ctx, e) });
    if (this.boss) list.push({ y: this.boss.y, f: () => this.renderBossEnt(ctx, this.boss) });
    for (const p of this.players) list.push({ y: p.y, f: () => this.renderPlayer(ctx, p) });
    if (this.mode === 'hub') for (const n of this.npcs) list.push({ y: n.y, f: () => { ctx.save(); scaleAt(ctx, n.x, n.y); drawSurvivor(ctx, n, t); ctx.restore(); this.npcTag(ctx, n); } });
    list.sort((a, b) => a.y - b.y);
    for (const it of list) it.f();
    // muro sud e quello che c'è oltre: davanti ai personaggi
    const cfr = cim && IMGS['cornicef_' + cid];
    if (cfr) ctx.drawImage(cfr, CORNICE.x, CORNICE.fy, CORNICE.w, CORNICE.y + CORNICE.h - CORNICE.fy);
    // fendenti (additivi)
    for (const p of this.players) this.renderSlash(ctx, p);
    // proiettili
    for (const l of this.lobs) this.renderLob(ctx, l);
    for (const p of this.projs) this.renderProj(ctx, p);
    for (const f of this.superFx) if (f.draw) f.draw(ctx, f);
    for (const p of this.players) if (p.sup && SUPERS[p.sup.id].draw) SUPERS[p.sup.id].draw(ctx, p, p.sup);
    // chiome e oggetti sopra
    for (const o of R.props) {
      const P = PROPS[o.type]; if (!P.over) continue;
      const under = this.players.some(p => Math.abs(p.x - o.x) < (o.canopy || 60) && p.y < o.y + 10 && p.y > o.y - 170);
      o.fade = lerp(o.fade ?? 0.92, under ? 0.35 : 0.92, 0.15);
      P.over(ctx, o, t);
    }
    FX.draw(ctx, false);
    // nebbia tossica
    if (zone) {
      ctx.save(); ctx.globalCompositeOperation = 'screen';
      for (const f of R.fog) { const g = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, f.r); g.addColorStop(0, hexA(zone.fog, f.a)); g.addColorStop(1, hexA(zone.fog, 0)); ctx.fillStyle = g; ctx.fillRect(f.x - f.r, f.y - f.r, f.r * 2, f.r * 2); }
      ctx.restore();
    }
  },
  renderWalls(ctx) {
    // muri laterali e inferiore
    const wall = this.room.zone ? shade(this.room.zone.accent, -0.85) : '#1a1410';
    ctx.fillStyle = wall;
    ctx.fillRect(-60, 0, 60, ROOM_H + 60); ctx.fillRect(ROOM_W, 0, 60, ROOM_H + 60); ctx.fillRect(-60, ROOM_H, ROOM_W + 120, 60);
    const g1 = ctx.createLinearGradient(0, 0, 40, 0); g1.addColorStop(0, 'rgba(0,0,0,0.6)'); g1.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g1; ctx.fillRect(0, 0, 40, ROOM_H);
    const g2 = ctx.createLinearGradient(ROOM_W, 0, ROOM_W - 40, 0); g2.addColorStop(0, 'rgba(0,0,0,0.6)'); g2.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g2; ctx.fillRect(ROOM_W - 40, 0, 40, ROOM_H);
    const g3 = ctx.createLinearGradient(0, 0, 0, 60); g3.addColorStop(0, 'rgba(0,0,0,0.7)'); g3.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g3; ctx.fillRect(0, 0, ROOM_W, 60);
    ctx.strokeStyle = INK; ctx.lineWidth = 6; ctx.strokeRect(0, 0, ROOM_W, ROOM_H);
    // ingresso in basso
    ctx.fillStyle = '#05040a'; ctx.fillRect(ROOM_W / 2 - 80, ROOM_H, 160, 60);
  },
  renderFacade(ctx) {
    const R = this.room, z = R.zone, t = this.time, top = -190;
    const id = R.kind === 'hub' ? 'villa' : z.id;
    ctx.save();
    // base
    const base = { villa: '#c89a4a', resid: '#5a4a5a', piazza: '#8a5a3a', florida: '#2a3a2a', sanlorenzo: '#1a2a1a', super: '#d8dce4', piscina: '#b8d8e0', comune: '#c8b090', porcilaia: '#5a4a32', caseificio: '#e0d8c4', sagra: '#3a1a3a' }[id];
    ctx.fillStyle = shade(base, -0.35); ctx.fillRect(-60, top, ROOM_W + 120, -top);
    const fim = id !== 'villa' && IMGS['facciata_' + (id === 'super' && R.kind === 'boss' ? 'super_boss' : id)];
    if (fim) ctx.drawImage(fim, -60, -300, 1720, 310);
    if (id === 'villa' && IMGS.casolare) {
      this.renderCasolare(ctx, t);
    } else if (id === 'villa') {
      ctx.fillStyle = base; ctx.fillRect(100, top + 10, ROOM_W - 200, -top - 10);
      ctx.fillStyle = '#8a3a2a'; ctx.beginPath(); ctx.moveTo(60, top + 14); ctx.lineTo(ROOM_W / 2, top - 70); ctx.lineTo(ROOM_W - 60, top + 14); ctx.fill(); stroke(ctx, 4);
      for (let i = 0; i < 10; i++) {
        const x = 160 + i * 140; if (Math.abs(x + 30 - ROOM_W / 2) < 120) continue;
        rr(ctx, x, top + 50, 60, 90, 4, '#3a2a1a');
        const lit = (i * 7) % 3 !== 0; ctx.fillStyle = lit ? `rgba(255,${200 + Math.sin(t * 3 + i) * 20},120,0.9)` : '#1a1410'; ctx.fillRect(x + 6, top + 56, 48, 78);
        rr(ctx, x - 14, top + 46, 14, 98, 2, '#3a6a3a'); rr(ctx, x + 60, top + 46, 14, 98, 2, '#3a6a3a');
        ctx.strokeStyle = '#6a4a2a'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(x - 4, top + 70); ctx.lineTo(x + 64, top + 120); ctx.stroke();
      }
      this.signText(ctx, 'VILLA ANGELI', ROOM_W / 2, top + 30, 34, '#ffe9a0', '#3a2a1a');
    } else if (id === 'resid') {
      if (!fim) for (let i = 0; i < 7; i++) {
        const x = 20 + i * 230, w = 200, hh = 120 + (i % 3) * 20, c = ['#d8b890', '#c89a8a', '#b8c8a0', '#e0d0b0'][i % 4];
        rr(ctx, x, -hh, w, hh, 2, c);
        ctx.fillStyle = '#7a3a2a'; ctx.beginPath(); ctx.moveTo(x - 10, -hh); ctx.lineTo(x + w / 2, -hh - 50); ctx.lineTo(x + w + 10, -hh); ctx.fill(); stroke(ctx);
        for (let k = 0; k < 2; k++) { const lit = (i + k) % 3 === 0; ctx.fillStyle = lit ? '#ffd27a' : '#1a1a24'; ctx.fillRect(x + 30 + k * 100, -hh + 30, 40, 40); }
        if (i % 2) { ctx.fillStyle = '#5a4a3a'; ctx.fillRect(x + 20, -60, 160, 60); for (let k = 0; k < 8; k++) { ctx.fillStyle = '#8a8070'; ctx.fillRect(x + 22 + k * 20, -58, 6, 58); } }
      }
      this.signText(ctx, z.sign, 200, -30, 18, '#fff', '#2a5aa0');
    } else if (id === 'piazza') {
      if (!fim) { ctx.fillStyle = '#b8805a'; ctx.fillRect(0, top + 20, ROOM_W, -top - 20); }
      for (let i = 0; i < 12; i++) {
        const x = 20 + i * 135; if (!fim) { ctx.fillStyle = '#2a1a14'; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, -80); ctx.arc(x + 55, -80, 55, Math.PI, 0); ctx.lineTo(x + 110, 0); ctx.fill(); }
        const shops = ['BAR', 'TABACCHI', 'FARMACIA', 'PANIFICIO', 'EDICOLA', 'ALIMENTARI'];
        if (i % 2 === 0) { const s = shops[(i / 2) % shops.length]; const fl = Math.sin(t * 7 + i * 3) > -0.6; this.signText(ctx, s, x + 55, -96, 13, fl ? '#ffe9a0' : '#665', '#3a1a1a'); }
        if (!fim) { ctx.fillStyle = '#d8a87a'; ctx.fillRect(x + 110, -150, 25, 150); }
      }
      this.signText(ctx, z.sign, ROOM_W / 2, top + 10, 22, '#fff', '#1a3a6a');
    } else if (id === 'florida' || id === 'sanlorenzo') {
      if (!fim) { for (let i = 0; i < 30; i++) ell(ctx, i * 60 + Math.sin(i) * 20, -60 - (i % 3) * 30, 70, 60, id === 'florida' ? (i % 2 ? '#2a4a2a' : '#24402a') : (i % 2 ? '#14281a' : '#1a301e'), 0, true); }
      if (!fim) { ctx.strokeStyle = '#3a3a44'; ctx.lineWidth = 4; }
      if (!fim) { for (let x = 0; x <= ROOM_W; x += 30) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, -60); ctx.stroke(); } }
      if (!fim) { ctx.beginPath(); ctx.moveTo(0, -55); ctx.lineTo(ROOM_W, -55); ctx.moveTo(0, -20); ctx.lineTo(ROOM_W, -20); ctx.stroke(); }
      if (!fim) { if (id === 'florida') for (let i = 0; i < 20; i++) { ctx.fillStyle = ['#ff5fa8', '#ffe14a', '#3ac0ff', '#7aff7a'][i % 4]; ctx.beginPath(); ctx.moveTo(i * 80, -110); ctx.lineTo(i * 80 + 20, -110); ctx.lineTo(i * 80 + 10, -92); ctx.fill(); } }
      this.signText(ctx, z.sign, 260, -100, 22, '#fff', id === 'florida' ? '#c02a6a' : '#5a3a1a');
    } else if (id === 'super') {
      if (!fim) { ctx.fillStyle = '#e8ecf0'; ctx.fillRect(0, top + 20, ROOM_W, -top - 20); }
      if (!fim) { ctx.fillStyle = '#c8ccd4'; for (let x = 0; x < ROOM_W; x += 80) ctx.fillRect(x, top + 20, 2, -top - 20); }
      const boss = R.kind === 'boss', sign = boss ? 'FAMILA' : 'COOP';
      this.signText(ctx, sign, ROOM_W / 2, top + 50, 46, boss ? '#ffffff' : '#e8202a', boss ? '#d8202a' : '#ffffff');
      if (!fim) { for (const x of [200, 1400]) { ctx.fillStyle = '#1a2a3a'; ctx.fillRect(x - 70, -120, 140, 120); ctx.fillStyle = 'rgba(150,200,255,0.25)'; ctx.fillRect(x - 64, -114, 60, 114); ctx.fillRect(x + 4, -114, 60, 114); } }
      ctx.fillStyle = '#ffe14a'; ctx.font = 'bold 18px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('OFFERTE  -50%  OFFERTE', 380, -60); ctx.fillText('SOTTOCOSTO!', 1220, -60);
    } else if (id === 'piscina') {
      if (!fim) { for (let y = top + 20; y < 0; y += 24) for (let x = 0; x < ROOM_W; x += 24) { ctx.fillStyle = ((x + y) / 24) % 2 ? '#c8e8f0' : '#b0d8e4'; ctx.fillRect(x, y, 23, 23); } }
      if (!fim) { for (let i = 0; i < 6; i++) { ctx.fillStyle = '#1a3a4a'; ctx.fillRect(80 + i * 260, -150, 160, 80); ctx.fillStyle = 'rgba(120,200,255,0.3)'; ctx.fillRect(86 + i * 260, -144, 148, 68); } }
      this.signText(ctx, z.sign, ROOM_W / 2, top + 36, 28, '#fff', '#1a7ab0');
    } else if (id === 'caseificio') {
      if (!fim) { ctx.fillStyle = base; ctx.fillRect(60, top + 20, ROOM_W - 120, -top - 20); }
      if (!fim) { ctx.fillStyle = '#a03a2a'; ctx.fillRect(40, top, ROOM_W - 80, 24); }
      if (!fim) { for (let i = 0; i < 9; i++) { const x = 140 + i * 160; if (Math.abs(x + 30 - ROOM_W / 2) < 150) continue; rr(ctx, x, top + 60, 60, 80, 3, '#5a6a7a'); ctx.fillStyle = 'rgba(255,240,190,0.5)'; ctx.fillRect(x + 6, top + 66, 48, 68); } }
      if (!fim) { for (let i = 0; i < 6; i++) { ell(ctx, ROOM_W / 2 - 90 + (i % 3) * 90, -30 - Math.floor(i / 3) * 34, 40, 16, '#d8a840'); ell(ctx, ROOM_W / 2 - 90 + (i % 3) * 90, -36 - Math.floor(i / 3) * 34, 40, 14, '#f0d080'); } }
      this.signText(ctx, z.sign, 560, -150, 22, '#fff', '#a03a2a');
    } else if (id === 'sagra') {
      if (!fim) { ctx.fillStyle = '#2a1030'; ctx.fillRect(-60, top, ROOM_W + 120, -top); }
      if (!fim) { rr(ctx, ROOM_W / 2 - 300, top + 40, 600, 150, 8, '#4a2a1a'); rr(ctx, ROOM_W / 2 - 280, top + 50, 560, 100, 6, '#1a0a1a'); }
      for (let i = 0; i < 6; i++) glowDot(ctx, ROOM_W / 2 - 250 + i * 100, top + 60, 50, ['rgba(255,100,210,0.6)', 'rgba(120,210,255,0.6)', 'rgba(255,225,80,0.6)'][i % 3]);
      ctx.strokeStyle = '#222'; ctx.lineWidth = 2; ctx.beginPath(); for (let x = -40; x <= ROOM_W + 40; x += 20) ctx.lineTo(x, -40 + Math.sin(x / 120) * 18); ctx.stroke();
      for (let x = -40, i = 0; x <= ROOM_W + 40; x += 40, i++) { const on = Math.sin(t * 4 + i) > -0.3; ell(ctx, x, -36 + Math.sin(x / 120) * 18, 5, 6, on ? ['#ff6ad0', '#8ad8ff', '#ffe14a', '#7aff7a'][i % 4] : '#333', 0, true); }
      this.signText(ctx, 'SAGRA DEL TORTELLO', ROOM_W / 2 - 150, -150, 22, '#ffe14a', '#a01a5a');
    } else if (id === 'porcilaia') {
      if (!fim) { for (let x = -60; x < ROOM_W + 60; x += 34) { ctx.fillStyle = (x / 34) % 2 ? '#5a4228' : '#4e3a22'; ctx.fillRect(x, top + 20, 32, -top - 20); } }
      if (!fim) { ctx.fillStyle = '#3a2a18'; ctx.fillRect(-60, top + 60, ROOM_W + 120, 10); ctx.fillRect(-60, -60, ROOM_W + 120, 10); }
      if (!fim) { for (const x of [300, 800, 1300]) { rr(ctx, x - 70, top + 70, 140, 120, 4, '#2a1e12'); ctx.strokeStyle = '#6a5034'; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(x - 66, top + 74); ctx.lineTo(x + 66, top + 186); ctx.moveTo(x + 66, top + 74); ctx.lineTo(x - 66, top + 186); ctx.stroke(); } }
      glowDot(ctx, 800, top + 130, 120, 'rgba(160,255,80,0.25)');
      this.signText(ctx, z.sign, 560, -150, 22, '#2a1a0a', '#c8ff5a');
    } else if (id === 'comune') {
      if (!fim) { ctx.fillStyle = '#d8c8a8'; ctx.fillRect(0, top + 20, ROOM_W, -top - 20); }
      if (!fim) { for (let i = 0; i < 9; i++) { const x = 60 + i * 190; rr(ctx, x, -150, 40, 150, 3, '#e8dcc0'); rr(ctx, x - 6, -160, 52, 12, 2, '#c8b898'); } }
      if (!fim) { ctx.fillStyle = '#b8a888'; ctx.beginPath(); ctx.moveTo(300, top + 20); ctx.lineTo(ROOM_W / 2, top - 50); ctx.lineTo(ROOM_W - 300, top + 20); ctx.fill(); stroke(ctx, 3); }
      ell(ctx, ROOM_W / 2, top - 6, 22, 22, '#f4f0e0'); ctx.strokeStyle = '#111'; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(ROOM_W / 2, top - 6); ctx.lineTo(ROOM_W / 2 + Math.cos(t) * 14, top - 6 + Math.sin(t) * 14); ctx.stroke();
      this.signText(ctx, z.sign, ROOM_W / 2, top + 44, 30, '#3a2a1a', '#e8dcc0');
      // bandiera
      line(ctx, 1450, -10, 1450, -180, '#888', 3);
      for (let k = 0; k < 3; k++) { ctx.fillStyle = ['#1a9a4a', '#f4f4f4', '#d81a2a'][k]; ctx.beginPath(); for (let y = 0; y <= 40; y += 8) { const xx = 1452 + k * 22 + Math.sin(t * 4 + y * 0.1 + k) * 3; ctx.lineTo(xx, -180 + y); } for (let y = 40; y >= 0; y -= 8) { const xx = 1474 + k * 22 + Math.sin(t * 4 + y * 0.1 + k + 0.5) * 3; ctx.lineTo(xx, -180 + y); } ctx.fill(); }
    }
    // porte
    for (const d of R.doors) {
      const x = d.x;
      if (id === 'villa' && IMGS.casolare) { this.renderCasolareDoor(ctx, d, t); continue; }
      ctx.fillStyle = '#050308'; ctx.beginPath(); ctx.moveTo(x - 66, 6); ctx.lineTo(x - 66, -90); ctx.arc(x, -90, 66, Math.PI, 0); ctx.lineTo(x + 66, 6); ctx.fill();
      ctx.lineWidth = 8; ctx.strokeStyle = this.roomCleared ? (z ? z.accent : '#ffb347') : '#3a3a44'; ctx.stroke();
      if (this.roomCleared) {
        const g = ctx.createRadialGradient(x, -60, 5, x, -60, 90); g.addColorStop(0, 'rgba(255,230,160,0.45)'); g.addColorStop(1, 'rgba(255,200,100,0)');
        ctx.fillStyle = g; ctx.fillRect(x - 90, -150, 180, 160);
        drawRewardIcon(ctx, d.reward, x, -100 + Math.sin(t * 3) * 5, 1.3, t);
      } else {
        for (let k = 0; k < 4; k++) { ctx.save(); ctx.translate(x, -60 + k * 18); ctx.rotate((k % 2 ? 0.15 : -0.15)); rr(ctx, -70, -6, 140, 14, 2, '#6a4a2a'); ctx.restore(); }
      }
    }
    ctx.restore();
  },
  renderCasolare(ctx, t) {
    const C = CASOLARE, im = IMGS.casolare, s = C.s, top = -C.top - 40;
    const ox = ROOM_W / 2 - C.arco[0] * s, oy = 4 - C.arco[1] * s;
    // cielo serale e campagna padana
    const sky = ctx.createLinearGradient(0, top, 0, 0);
    sky.addColorStop(0, '#120c2a'); sky.addColorStop(0.55, '#3a2546'); sky.addColorStop(1, '#6a3a3a');
    ctx.fillStyle = sky; ctx.fillRect(-60, top, ROOM_W + 120, -top);
    for (let i = 0; i < 40; i++) { const sx = (i * 397) % (ROOM_W + 120) - 60, sy = top + ((i * 211) % 260); ctx.fillStyle = `rgba(255,240,210,${0.25 + 0.25 * Math.sin(t * 2 + i)})`; ctx.fillRect(sx, sy, 2, 2); }
    glowDot(ctx, 1400, top + 80, 60, 'rgba(255,236,200,0.18)'); ell(ctx, 1400, top + 80, 18, 18, '#f4ead0', 0, true);
    ctx.fillStyle = '#1c1a24'; ctx.fillRect(-60, -70, ROOM_W + 120, 70);
    // filari di pioppi all'orizzonte
    for (let i = 0; i < 34; i++) {
      const px = -40 + i * 52 + Math.sin(i * 2.1) * 14, h = 120 + (i * 37) % 70;
      if (px > ox + 40 && px < ox + 1780 * s) continue;
      ell(ctx, px, -60 - h / 2, 16, h / 2, i % 2 ? '#1f2a22' : '#243026', 0, true);
    }
    ctx.fillStyle = '#2a2a1e'; ctx.fillRect(-60, -26, ROOM_W + 120, 26);
    // il casolare (render 3D)
    ctx.drawImage(im, ox, oy, im.width * s, im.height * s);
    this.signText(ctx, 'VILLA ANGELI', ox + C.insegna[0] * s, oy + C.insegna[1] * s, 26, '#ffe9a0', '#3a2a1a');
  },
  renderCasolareDoor(ctx, d, t) {
    const x = d.x;
    const g = ctx.createRadialGradient(x, -50, 5, x, -50, 110); g.addColorStop(0, `rgba(255,200,120,${0.35 + Math.sin(t * 3) * 0.08})`); g.addColorStop(1, 'rgba(255,170,80,0)');
    ctx.fillStyle = g; ctx.fillRect(x - 110, -170, 220, 180);
    if (this.roomCleared) drawRewardIcon(ctx, d.reward, x, -85 + Math.sin(t * 3) * 5, 0.9, t);
  },
  // targhetta col nome sopra i sopravvissuti (più evidente quando ci si avvicina)
  npcTag(ctx, n) {
    const near = this.players.some(p => Math.hypot(p.x - n.x, p.y - n.y) < 140);
    ctx.save(); ctx.globalAlpha = near ? 1 : 0.6; ctx.font = `bold ${near ? 15 : 13}px "Trebuchet MS", sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const w = ctx.measureText(n.name).width + 14, y = n.y - 92;
    ctx.fillStyle = 'rgba(14,8,18,0.78)'; ctx.beginPath(); ctx.roundRect(n.x - w / 2, y - 10, w, 20, 6); ctx.fill();
    ctx.fillStyle = n.scarf; ctx.fillText(n.name, n.x, y + 1);
    if (near) { ctx.fillStyle = '#ffe9a0'; ctx.font = 'bold 18px Georgia'; ctx.fillText('💬', n.x + w / 2 + 12, y - 2); }
    ctx.restore();
  },
  signText(ctx, txt, x, y, size, fg, bg) {
    ctx.save(); ctx.font = `900 ${size}px Georgia, serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const w = ctx.measureText(txt).width + size;
    rr(ctx, x - w / 2, y - size * 0.75, w, size * 1.5, 6, bg);
    ctx.fillStyle = fg; ctx.fillText(txt, x, y + 1); ctx.restore();
  },
  renderHubFloor(ctx) {
    const t = this.time;
    for (const it of this.interact) {
      const near = this.players.some(p => Math.hypot(p.x - it.x, p.y - it.y) < it.r);
      ctx.save(); ctx.globalAlpha = near ? 0.8 : 0.3; ctx.strokeStyle = '#ffe9a0'; ctx.lineWidth = 3; ctx.setLineDash([10, 8]); ctx.lineDashOffset = -t * 30;
      ctx.beginPath(); ctx.ellipse(it.x, it.y + (it.npc ? 4 : 20), it.npc ? 34 : 70, it.npc ? 14 : 30, 0, 0, TAU); ctx.stroke(); ctx.restore();
    }
    // lavagna statistiche
    ctx.save(); rr(ctx, 1150, 870, 330, 100, 6, '#2a3a2a'); ctx.fillStyle = '#e8e8d8'; ctx.font = 'bold 18px Georgia, serif'; ctx.textAlign = 'left';
    ctx.fillText(`Spedizioni: ${SAVE.runs}`, 1170, 900); ctx.fillText(`Antidoti recuperati: ${SAVE.wins}`, 1170, 925);
    ctx.fillText(`Zona più lontana: ${SAVE.best >= ZONES.length ? 'Tutte!' : (ZONES[SAVE.best] || ZONES[0]).name}`, 1170, 950); ctx.restore();
  },
  renderPlayer(ctx, p) {
    if (p.inv > 0 && !p.dashT && !p.down && Math.sin(this.time * 40) > 0.3) ctx.globalAlpha = 0.5;
    _flash = p.hurtFlash > 0.2 ? 1 : 0;
    // anello giocatore
    ctx.save(); ctx.strokeStyle = hexA(p.lensHex, 0.6); ctx.lineWidth = 3; ctx.beginPath(); ctx.ellipse(p.x, p.y + 2, 22, 9, 0, 0, TAU); ctx.stroke(); ctx.restore();
    if (p.orbitN && !p.down) for (let i = 0; i < p.orbitN; i++) { const o = p.orbPos(i); glowDot(ctx, o.x, o.y, 16, 'rgba(255,240,120,0.9)'); ell(ctx, o.x, o.y, 4, 4, '#fff6b0', 0, true); }
    if (p.shieldInt && p.shieldT <= 0 && !p.down) { ctx.save(); ctx.globalAlpha = 0.35 + Math.sin(this.time * 4) * 0.12; ctx.strokeStyle = '#8ad8ff'; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.ellipse(p.x, p.y - 22, 26, 34, 0, 0, TAU); ctx.stroke(); ctx.restore(); }
    if (p.chg && !p.down) this.renderCharge(ctx, p, false);
    if (!p.down && (p.sup || p.superE >= 1) && this.mode === 'run') { const col = p.melee.glow, k = p.sup ? 0.5 : 0.18 + Math.sin(this.time * 6) * 0.08; ctx.save(); ctx.globalCompositeOperation = 'lighter'; const g = ctx.createRadialGradient(p.x, p.y - 26, 0, p.x, p.y - 26, 64); g.addColorStop(0, hexA(col, k)); g.addColorStop(1, hexA(col, 0)); ctx.fillStyle = g; ctx.fillRect(p.x - 64, p.y - 90, 128, 128); ctx.restore(); }
    const behind = Math.sin(p.weaponAng) < -0.2;
    const ga = ctx.globalAlpha; ctx.save(); scaleAt(ctx, p.x, p.y); ctx.globalAlpha = ga;
    // schivata: il personaggio si dissolve nella scia e si ricompone subito dopo
    const dz = p.dashT > 0 ? 1 : Math.max(0, (p.dashFade || 0) / 0.16);
    if (dz > 0) ctx.globalAlpha = ga * (1 - 0.72 * dz);
    if (behind && !p.down) drawHeldWeapon(ctx, p);
    drawPlayer(ctx, p, this.time);
    if (!behind && !p.down) drawHeldWeapon(ctx, p);
    ctx.restore();
    _flash = 0; ctx.globalAlpha = 1;
    if (p.chg && !p.down) this.renderCharge(ctx, p, true);
    if (p.down) {
      ctx.save(); ctx.fillStyle = '#9fff6a'; ctx.font = 'bold 14px sans-serif'; ctx.textAlign = 'center';
      ctx.fillText(this.players.length > 1 ? 'Avvicinati per rianimare' : '', p.x, p.y - 80);
      if (p.reviveProg > 0) { ctx.strokeStyle = '#7fffd8'; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(p.x, p.y - 30, 34, -Math.PI / 2, -Math.PI / 2 + TAU * p.reviveProg); ctx.stroke(); }
      ctx.restore();
    }
    // prompt interazione
    const it = this.nearInteract(p);
    if (it && !this.menu) {
      const key = p.dev === 'kb' ? 'E' : p.dev === 'kb2' ? 'INVIO' : p.dev === 'touch' ? 'AZIONE' : 'B';
      ctx.save(); ctx.font = 'bold 16px "Trebuchet MS", sans-serif'; ctx.textAlign = 'center';
      const txt = `[${key}] ${it.label(p)}`; const w = ctx.measureText(txt).width + 20;
      ctx.fillStyle = 'rgba(10,6,16,0.85)'; ctx.fillRect(p.x - w / 2, p.y - 108, w, 26); ctx.strokeStyle = '#ffe9a0'; ctx.strokeRect(p.x - w / 2, p.y - 108, w, 26);
      ctx.fillStyle = '#ffe9a0'; ctx.fillText(txt, p.x, p.y - 90); ctx.restore();
    }
    if (this.players.length > 1) { ctx.save(); ctx.fillStyle = p.lensHex; ctx.font = '900 14px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('G' + (p.idx + 1), p.x, p.y - 72); ctx.restore(); }
  },
  // carica del colpo potente: cerchio a terra che si chiude, alone e corona di carica sopra la testa
  renderCharge(ctx, p, front) {
    const k = p.chargeK(), col = p.chargeColor(), full = p.chg.full, t = this.time;
    if (k <= 0 && !full) return;
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    if (!front) {
      // cerchio runico a terra: si stringe man mano che la carica sale
      const R = lerp(95, 46, k) + (full ? Math.sin(t * 18) * 4 : 0);
      ctx.translate(p.x, p.y); ctx.scale(1, 0.42);
      const g = ctx.createRadialGradient(0, 0, 0, 0, 0, R * 1.2); g.addColorStop(0, hexA(col, 0.35 * k + (full ? 0.2 : 0))); g.addColorStop(1, hexA(col, 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(0, 0, R * 1.2, 0, TAU); ctx.fill();
      ctx.strokeStyle = hexA(col, 0.4 + 0.5 * k); ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(0, 0, R, 0, TAU); ctx.stroke();
      ctx.lineWidth = 6; ctx.setLineDash([14, 12]); ctx.lineDashOffset = -t * 120;
      ctx.beginPath(); ctx.arc(0, 0, R * 0.78, 0, TAU); ctx.stroke(); ctx.setLineDash([]);
      for (let i = 0; i < 6; i++) { const a = t * (1.5 + k * 4) + i * TAU / 6; ell(ctx, Math.cos(a) * R, Math.sin(a) * R, 6, 6, hexA('#ffffff', 0.5 + 0.5 * k)); }
    } else {
      // alone sul personaggio
      const pulse = full ? 0.3 + Math.sin(t * 22) * 0.14 : 0.25 * k;
      const g = ctx.createRadialGradient(p.x, p.y - 30, 0, p.x, p.y - 30, 70); g.addColorStop(0, hexA(col, pulse)); g.addColorStop(1, hexA(col, 0));
      ctx.fillStyle = g; ctx.fillRect(p.x - 70, p.y - 100, 140, 140);
      // anello di carica sopra la testa
      const hy = p.y - 98, r = 13;
      ctx.globalCompositeOperation = 'source-over';
      ctx.lineWidth = 5; ctx.strokeStyle = 'rgba(10,6,16,0.75)'; ctx.beginPath(); ctx.arc(p.x, hy, r, 0, TAU); ctx.stroke();
      ctx.strokeStyle = full ? (Math.sin(t * 22) > 0 ? '#ffffff' : col) : col; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.arc(p.x, hy, r, -Math.PI / 2, -Math.PI / 2 + TAU * (full ? 1 : k)); ctx.stroke();
      if (full) { ctx.globalCompositeOperation = 'lighter'; glowDot(ctx, p.x, hy, 26, hexA(col, 0.7)); }
    }
    ctx.restore();
  },
  renderEnemy(ctx, e) {
    ctx.save();
    if (e.state === 'spawn') {
      const k = 1 - e.st / 0.7;
      const g = ctx.createRadialGradient(e.x, e.y, 0, e.x, e.y, 50); g.addColorStop(0, 'rgba(150,255,90,0.5)'); g.addColorStop(1, 'rgba(80,160,40,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(e.x, e.y, 50 * k + 10, 20 * k + 5, 0, 0, TAU); ctx.fill();
      ctx.globalAlpha = k;
    }
    if (e.z > 0) { shadow(ctx, e.x, e.y, e.r); ctx.translate(0, -e.z); }
    _flash = e.flash > 0 ? 1 : 0;
    scaleAt(ctx, e.x, e.y);
    if (e.spinning) { ctx.save(); ctx.translate(e.x, e.y - 8); ctx.scale(1, 0.55); ctx.globalCompositeOperation = 'lighter'; for (let i = 0; i < 3; i++) { ctx.beginPath(); ctx.arc(0, 0, 82, this.time * 18 + i * 2.1, this.time * 18 + i * 2.1 + 1.2); ctx.lineWidth = 7; ctx.strokeStyle = 'rgba(170,255,90,0.55)'; ctx.stroke(); } ctx.restore(); }
    if (e.look.kind === 'zombie') drawHumanoid(ctx, e); else drawCreature(ctx, e, this.time);
    _flash = 0;
    if (e.look.kind === 'zombie' && e.state !== 'spawn') {
      const s = (e.r / 18) * (e.look.big ? 1.05 : 1) * (e.look.small ? 0.95 : 1), dir = Math.cos(e.face) < 0 ? -1 : 1;
      glowDot(ctx, e.x + 9 * s * dir, e.y - 49 * s, 9 * s, e.windup ? 'rgba(255,40,40,0.9)' : 'rgba(255,220,60,0.7)');
    }
    ctx.restore();
    if (e.hp < e.maxHp && e.state !== 'spawn') {
      const w = e.r * 2.4, x = e.x - w / 2, y = e.y - (e.flying ? 80 : 68) * (e.r / 18) * CHAR_SCALE - 6;
      ctx.fillStyle = 'rgba(0,0,0,0.7)'; ctx.fillRect(x - 1, y - 1, w + 2, 6);
      ctx.fillStyle = '#e03a3a'; ctx.fillRect(x, y, w * Math.max(0, e.hp / e.maxHp), 4);
      if (e.burnT > 0) { ctx.fillStyle = '#ff9a2a'; ctx.fillRect(x, y + 5, w, 2); }
    }
  },
  renderBossEnt(ctx, b) {
    ctx.save();
    if (b.z > 0) { shadow(ctx, b.x, b.y, b.r * 1.2); ctx.translate(0, -b.z); }
    if (b.dead) ctx.globalAlpha = 0.6;
    _flash = b.flash > 0 ? 1 : 0;
    scaleAt(ctx, b.x, b.y);
    drawBoss(ctx, b, this.time);
    _flash = 0;
    ctx.restore();
  },
  renderBubbles(ctx) {
    const b = this.boss; if (!b || !b.speech) return;
    const s = b.speech; const a = Math.min(1, s.t * 3);
    ctx.save(); ctx.globalAlpha = a; ctx.font = 'italic 900 22px Georgia, serif'; ctx.textAlign = 'center';
    const w = ctx.measureText(s.txt).width + 30, x = b.x, y = b.y - b.r * 2.2 - 70 - (b.z || 0);
    ctx.fillStyle = '#fff8e8'; ctx.beginPath(); ctx.roundRect(x - w / 2, y - 22, w, 40, 14); ctx.fill(); stroke(ctx, 3);
    ctx.beginPath(); ctx.moveTo(x - 10, y + 17); ctx.lineTo(x, y + 34); ctx.lineTo(x + 8, y + 17); ctx.fillStyle = '#fff8e8'; ctx.fill();
    ctx.fillStyle = '#2a1018'; ctx.fillText(s.txt, x, y + 6); ctx.restore();
  },
  renderSlash(ctx, p) {
    if (!p.slash.length) return;
    const m = p.melee, cx = p.x, cy = p.y - 18;
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.translate(cx, cy); ctx.scale(1, 0.82);
    const S = p.slash;
    if (S[0].type === 'thrust') {
      for (const s of S) {
        const a = s.life / s.max, w = (s.fin ? 26 : 16) * a;
        const g = ctx.createLinearGradient(0, 0, Math.cos(s.a) * s.r, Math.sin(s.a) * s.r);
        g.addColorStop(0, hexA(m.color, 0)); g.addColorStop(0.6, hexA(m.color, 0.5 * a)); g.addColorStop(1, hexA(m.glow, 0.95 * a));
        ctx.fillStyle = g; ctx.beginPath();
        ctx.moveTo(Math.cos(s.a + 1.57) * w * 0.3, Math.sin(s.a + 1.57) * w * 0.3);
        ctx.lineTo(Math.cos(s.a) * (s.r + 20) , Math.sin(s.a) * (s.r + 20));
        ctx.lineTo(Math.cos(s.a - 1.57) * w * 0.3, Math.sin(s.a - 1.57) * w * 0.3); ctx.fill();
        ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(s.a + 0.12) * s.r, Math.sin(s.a + 0.12) * s.r); ctx.lineTo(Math.cos(s.a) * (s.r + 30), Math.sin(s.a) * (s.r + 30)); ctx.lineTo(Math.cos(s.a - 0.12) * s.r, Math.sin(s.a - 0.12) * s.r); ctx.closePath();
        ctx.fillStyle = hexA(m.glow, 0.25 * a); ctx.fill();
      }
    } else {
      for (let i = 1; i < S.length; i++) {
        const s0 = S[i - 1], s1 = S[i];
        const a = s1.life / s1.max;
        const rIn = s1.r * 0.3, rOut = s1.r * (s1.fin ? 1.08 : 1);
        const steps = 3;
        for (let k = 0; k < steps; k++) {
          const a0 = lerp(s0.a, s1.a, k / steps), a1 = lerp(s0.a, s1.a, (k + 1) / steps);
          ctx.beginPath();
          ctx.moveTo(Math.cos(a0) * rIn, Math.sin(a0) * rIn); ctx.lineTo(Math.cos(a0) * rOut, Math.sin(a0) * rOut);
          ctx.lineTo(Math.cos(a1) * rOut, Math.sin(a1) * rOut); ctx.lineTo(Math.cos(a1) * rIn, Math.sin(a1) * rIn); ctx.closePath();
          const g = ctx.createRadialGradient(0, 0, rIn, 0, 0, rOut);
          g.addColorStop(0, hexA(m.color, 0)); g.addColorStop(0.5, hexA(m.color, 0.35 * a)); g.addColorStop(0.75, hexA(m.color, 0.85 * a)); g.addColorStop(0.93, s1.ch ? `rgba(255,255,255,${a})` : hexA(m.glow, 1.0 * a)); g.addColorStop(1, hexA(m.glow, 0));
          ctx.fillStyle = g; ctx.fill();
        }
      }
      // bordo luminoso della lama
      const s = S[S.length - 1];
      ctx.strokeStyle = hexA('#ffffff', 0.8 * s.life / s.max); ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(Math.cos(s.a) * s.r * 0.4, Math.sin(s.a) * s.r * 0.4); ctx.lineTo(Math.cos(s.a) * s.r, Math.sin(s.a) * s.r); ctx.stroke();
    }
    ctx.restore();
    // scintille sulla punta
    if (p.swing && Math.random() < 0.7) {
      const s = S[S.length - 1];
      FX.add({ x: cx + Math.cos(s.a) * s.r, y: cy + Math.sin(s.a) * s.r * 0.82, vx: rand(-60, 60), vy: rand(-90, -20), life: 0.3, size: 3, color: m.glow, type: 'dot' });
    }
  },
  renderProj(ctx, p) {
    const x = p.x, y = p.y - p.z;
    ctx.save();
    // scia
    if (p.trail.length > 1 && !['mixer', 'cartp'].includes(p.kind)) {
      ctx.globalCompositeOperation = 'lighter';
      for (let i = 1; i < p.trail.length; i++) {
        const a = i / p.trail.length;
        ctx.strokeStyle = hexA(p.color.startsWith('#') ? p.color : '#ffffff', a * 0.55); ctx.lineWidth = p.r * (p.charged ? 1.3 : 1.6) * a; ctx.lineCap = 'round';
        ctx.beginPath(); ctx.moveTo(p.trail[i - 1].x, p.trail[i - 1].y); ctx.lineTo(p.trail[i].x, p.trail[i].y); ctx.stroke();
      }
      ctx.globalCompositeOperation = 'source-over';
    }
    const ang = Math.atan2(p.vy, p.vx);
    if (p.team === 'enemy' && !['mixer', 'cartp', 'axe', 'wheelp'].includes(p.kind)) {
      // alone rosso per leggibilità
      const g = ctx.createRadialGradient(x, y, 0, x, y, p.r * 2.6); g.addColorStop(0, 'rgba(255,60,90,0.55)'); g.addColorStop(1, 'rgba(255,40,80,0)');
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(x, y, p.r * 2.6, 0, TAU); ctx.fill();
    }
    ctx.translate(x, y);
    switch (p.kind) {
      case 'stone': ell(ctx, 0, 0, p.r, p.r * 0.85, '#bbb0a0'); break;
      case 'nail': ctx.rotate(ang); line(ctx, -8, 0, 6, 0, '#e0e8f0', 2); break;
      case 'pellet': ell(ctx, 0, 0, p.r * 0.8, p.r * 0.8, '#ffcf8a', 0, true); break;
      case 'wheelp': ctx.translate(0, -10); shadow(ctx, 0, 12, 34); ctx.rotate(p.t * 12 * Math.sign(p.vx || p.vy || 1)); ell(ctx, 0, 0, 32, 32, '#d8a840'); ell(ctx, 0, 0, 25, 25, '#f0d080', 0, true); ctx.fillStyle = 'rgba(140,90,30,0.6)'; ctx.font = 'bold 11px sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('PARMIGIANO', 0, 0); break;
      case 'curd': ctx.rotate(p.t * 5); ell(ctx, 0, 0, 8, 6.5, '#fff8e0'); ctx.fillStyle = 'rgba(200,180,120,0.6)'; ctx.fillRect(-2, -2, 3, 3); break;
      case 'tortello': ctx.rotate(p.t * 7); ctx.beginPath(); ctx.arc(0, 0, 8, Math.PI, 0); ctx.closePath(); ctx.fillStyle = '#f0d890'; ctx.fill(); stroke(ctx, 1.5); break;
      case 'note': { const ny = Math.sin(p.t * 14) * 3; glowDot(ctx, 0, ny, 18, hexA(p.color, 0.6)); ell(ctx, -3, ny + 4, 6, 4.5, p.color, -0.3); line(ctx, 2, ny + 3, 2, ny - 12, p.color, 2); line(ctx, 2, ny - 12, 9, ny - 8, p.color, 2); break; }
      case 'spore': ctx.rotate(p.t * 6); glowDot(ctx, 0, 0, 16, hexA(p.color, 0.7)); ell(ctx, 0, 0, 7, 7, p.color); ctx.fillStyle = '#2a4a1a'; ctx.fillRect(-2, -2, 2, 2); ctx.fillRect(2, 1, 2, 2); break;
      case 'cotechino': ctx.rotate(p.t * 12); ell(ctx, 0, 0, 12, 6, '#d06a7a', 0, true); ctx.fillStyle = '#f0c0c8'; ctx.fillRect(-3, -2, 2, 2); ctx.fillRect(3, 1, 2, 2); line(ctx, 12, 0, 16, -3, '#a04a5a', 2); break;
      case 'bolt': ctx.rotate(ang); line(ctx, -16, 0, 10, 0, '#8a6a3a', 2.5); ctx.fillStyle = '#d0d8e0'; ctx.beginPath(); ctx.moveTo(16, 0); ctx.lineTo(8, -4); ctx.lineTo(8, 4); ctx.fill(); line(ctx, -16, 0, -11, -4, '#e84a4a', 2); line(ctx, -16, 0, -11, 4, '#e84a4a', 2); break;
      case 'acidp': ctx.rotate(ang); glowDot(ctx, 0, 0, p.r * 1.6, '#5aff8a'); ell(ctx, 0, 0, p.r, p.r * 0.75, '#3ad87a'); break;
      case 'letter': ctx.rotate(p.t * 8); rr(ctx, -9, -6, 18, 12, 2, '#fff4d0'); ctx.strokeStyle = '#c33'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(-9, -6); ctx.lineTo(0, 1); ctx.lineTo(9, -6); ctx.stroke(); break;
      case 'brick': ctx.rotate(p.t * 6); rr(ctx, -10, -6, 20, 12, 2, '#c0583a'); break;
      case 'sting': ctx.rotate(ang); ctx.fillStyle = '#ff5a5a'; ctx.beginPath(); ctx.moveTo(10, 0); ctx.lineTo(-8, -4); ctx.lineTo(-8, 4); ctx.fill(); stroke(ctx, 1.5); break;
      case 'hook': ctx.rotate(p.t * 10); ctx.strokeStyle = '#dde'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(0, 2, 6, 0, Math.PI * 1.4); ctx.stroke(); break;
      case 'can': ctx.rotate(p.t * 9); rr(ctx, -6, -9, 12, 18, 3, '#e83a3a'); ctx.fillStyle = '#fff'; ctx.fillRect(-6, -2, 12, 4); break;
      case 'bottle': ctx.rotate(p.t * 9); rr(ctx, -5, -10, 10, 16, 3, '#3ac06a'); rr(ctx, -2.5, -15, 5, 6, 1, '#3ac06a'); break;
      case 'tomato': ell(ctx, 0, 0, 8, 7, '#e8302a'); ctx.fillStyle = '#3a8a2a'; ctx.fillRect(-2, -9, 4, 3); break;
      case 'stamp': ctx.rotate(ang); rr(ctx, -10, -7, 20, 14, 2, '#e8302a'); ctx.fillStyle = '#fff'; ctx.font = 'bold 7px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('VISTO', 0, 3); break;
      case 'candy': ctx.rotate(p.t * 8); ell(ctx, 0, 0, 7, 6, p.color); ctx.fillStyle = p.color; ctx.beginPath(); ctx.moveTo(-6, 0); ctx.lineTo(-12, -5); ctx.lineTo(-12, 5); ctx.fill(); ctx.beginPath(); ctx.moveTo(6, 0); ctx.lineTo(12, -5); ctx.lineTo(12, 5); ctx.fill(); break;
      case 'coupon': ctx.rotate(p.t * 5); rr(ctx, -11, -7, 22, 14, 2, '#ffe14a'); ctx.fillStyle = '#c02a2a'; ctx.font = 'bold 8px sans-serif'; ctx.textAlign = 'center'; ctx.fillText('-50%', 0, 3); break;
      case 'word': ctx.font = 'italic 900 16px Georgia, serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.lineWidth = 4; ctx.strokeStyle = '#2a1018'; const wd = ['BAH', 'MAH', 'NO', 'BOH', 'EH'][Math.floor(p.r + p.dmg + (p.trail[0] ? p.trail[0].x : 0)) % 5]; ctx.strokeText(wd, 0, 0); ctx.fillStyle = '#fff4d0'; ctx.fillText(wd, 0, 0); break;
      case 'drop': ctx.rotate(ang); ell(ctx, 0, 0, 9, 6, '#7ae8ff'); break;
      case 'paper': ctx.rotate(p.t * 7); rr(ctx, -8, -10, 16, 20, 1, p.color); ctx.fillStyle = '#999'; for (let i = 0; i < 3; i++) ctx.fillRect(-5, -6 + i * 5, 10, 1.5); break;
      case 'axe': ctx.rotate(p.t * 18); line(ctx, -14, 0, 14, 0, '#6a4a2a', 4); ctx.beginPath(); ctx.moveTo(8, -4); ctx.lineTo(18, -14); ctx.lineTo(22, 0); ctx.lineTo(18, 14); ctx.lineTo(8, 4); ctx.closePath(); ctx.fillStyle = '#ccd'; ctx.fill(); stroke(ctx, 2); break;
      case 'mixer': ctx.translate(0, p.z); shadow(ctx, 0, 0, 40); ctx.translate(0, -30); rr(ctx, -46, 0, 92, 18, 4, '#ff8a1e'); ctx.rotate(p.t * 6 * Math.sign(p.vx)); ell(ctx, 0, 0, 38, 34, '#d8d8c8'); ctx.strokeStyle = '#ff8a1e'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(-30, -18); ctx.quadraticCurveTo(0, 0, 30, 18); ctx.stroke(); break;
      case 'cartp': ctx.translate(0, p.z); drawCreature(ctx, { x: 0, y: 0, r: 26, face: ang, look: { kind: 'cart' }, walk: 0, seed: 0, charging: true }, this.time); break;
      case 'charged': {
        const pr = p.r * (1 + Math.sin(p.t * 40) * 0.12);
        glowDot(ctx, 0, 0, pr * 3.4, hexA(p.color, 0.55)); glowDot(ctx, 0, 0, pr * 1.8, 'rgba(255,255,255,0.8)');
        ctx.rotate(ang); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = hexA(p.color, 0.9); ctx.lineWidth = 3;
        for (let i = 0; i < 2; i++) { ctx.beginPath(); ctx.ellipse(-4, 0, pr * 0.55, pr * 1.35, 0, p.t * 14 + i * 3, p.t * 14 + i * 3 + 2.2); ctx.stroke(); }
        ell(ctx, 0, 0, pr * 0.85, pr * 0.62, '#ffffff'); ctx.globalCompositeOperation = 'source-over'; break;
      }
      case 'fish': drawFish(ctx, 0, 0, p.r / 9, ang + Math.sin(p.t * 22) * 0.25, p.color, Math.sin(p.t * 30)); break;
      case 'bullet': ctx.rotate(ang); ell(ctx, 0, 0, p.r * 1.3, p.r * 0.7, p.color); ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.ellipse(0, 0, p.r * 0.7, p.r * 0.35, 0, 0, TAU); ctx.fill(); break;
      default: ell(ctx, 0, 0, p.r, p.r, p.color);
    }
    ctx.restore();
  },
  renderHatch(ctx, h, t) {
    const g = ctx.createRadialGradient(h.x, h.y, 0, h.x, h.y, 90); g.addColorStop(0, `rgba(160,255,80,${0.25 + Math.sin(t * 3) * 0.1})`); g.addColorStop(1, 'rgba(160,255,80,0)');
    ctx.fillStyle = g; ctx.beginPath(); ctx.ellipse(h.x, h.y, 90, 60, 0, 0, TAU); ctx.fill();
    ell(ctx, h.x, h.y, 38, 26, '#3a3a40'); ell(ctx, h.x, h.y, 31, 20, '#55555c', 0, true);
    ctx.save(); ctx.beginPath(); ctx.ellipse(h.x, h.y, 31, 20, 0, 0, TAU); ctx.clip(); ctx.strokeStyle = '#2a2a30'; ctx.lineWidth = 3;
    for (let i = -30; i <= 30; i += 10) { ctx.beginPath(); ctx.moveTo(h.x + i, h.y - 22); ctx.lineTo(h.x + i, h.y + 22); ctx.stroke(); ctx.beginPath(); ctx.moveTo(h.x - 32, h.y + i * 0.66); ctx.lineTo(h.x + 32, h.y + i * 0.66); ctx.stroke(); }
    ctx.restore();
    if (Math.random() < 0.25) FX.add({ x: h.x + rand(-20, 20), y: h.y - 5, vx: rand(-10, 10), vy: rand(-50, -25), life: rand(1, 1.6), size: rand(10, 16), type: 'smoke', color: '#9fdc5a', add: false });
  },
  renderLob(ctx, l) {
    const k = l.t / l.T, x = lerp(l.x0, l.x1, k), y = lerp(l.y0, l.y1, k) - Math.sin(k * Math.PI) * 200;
    shadow(ctx, lerp(l.x0, l.x1, k), lerp(l.y0, l.y1, k), 10, 0.3);
    ctx.save(); ctx.translate(x, y); ctx.rotate(l.t * 8);
    if (l.kind === 'brick') rr(ctx, -12, -7, 24, 14, 2, '#c0583a');
    else if (l.kind === 'mud') ell(ctx, 0, 0, 14, 11, '#6a4a2a');
    else if (l.kind === 'curd') ell(ctx, 0, 0, 13, 11, '#fff8e0');
    else if (l.kind === 'carp') { ctx.rotate(-l.t * 8 + Math.sin(l.t * 20) * 0.3); drawFish(ctx, 0, 0, 2.4, 0, '#e8a040', Math.sin(l.t * 25)); }
    else if (l.kind === 'tortello') { ctx.beginPath(); ctx.arc(0, 0, 12, Math.PI, 0); ctx.closePath(); ctx.fillStyle = '#f0d890'; ctx.fill(); stroke(ctx, 2); }
    else ell(ctx, 0, 0, 12, 10, '#1a1028');
    ctx.restore();
  },
  renderHazard(ctx, h) {
    const t = this.time;
    ctx.save();
    if (h.team === 'player') {
      if (h.active) { const a = 1 - (h.t - h.delay) / (h.dur + 0.25); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = hexA(h.color, 0.35 * a); ctx.beginPath(); ctx.arc(h.x, h.y, h.r, 0, TAU); ctx.fill(); }
      ctx.restore(); return;
    }
    const prog = Math.min(1, h.t / Math.max(0.01, h.delay));
    const col = h.color;
    if (h.type === 'circle') {
      if (!h.active) {
        ctx.fillStyle = hexA(col, h.tele ? 0.08 : 0.14); ctx.beginPath(); ctx.ellipse(h.x, h.y, h.r, h.r * 0.75, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = hexA(col, 0.8); ctx.lineWidth = 3; ctx.stroke();
        ctx.fillStyle = hexA(col, 0.3); ctx.beginPath(); ctx.ellipse(h.x, h.y, h.r * prog, h.r * 0.75 * prog, 0, 0, TAU); ctx.fill();
        if (h.kind === 'fishrain') { shadow(ctx, h.x, h.y, 16 * prog + 4, 0.4); drawFish(ctx, h.x, h.y - (1 - prog) * 340 - 14, 1.6, Math.PI / 2 + Math.sin(t * 9 + h.x) * 0.5, ['#9ab8c8', '#e8a040', '#8ac06a'][Math.floor(h.x) % 3], Math.sin(t * 30)); }
        if (h.kind === 'stamp') { ctx.globalAlpha = prog * 0.8; ctx.font = `900 ${h.r * 0.4}px Georgia, serif`; ctx.textAlign = 'center'; ctx.fillStyle = col; ctx.fillText('APPROVATO', h.x, h.y + h.r * 0.12); }
      } else if (h.kind === 'puddle') {
        const a = Math.min(1, (h.delay + h.dur - h.t + 0.25) * 2);
        ctx.globalAlpha = a * 0.85; ctx.fillStyle = hexA(h.color, 0.55); ctx.beginPath(); ctx.ellipse(h.x, h.y, h.r, h.r * 0.72, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = hexA(h.color, 0.9); ctx.lineWidth = 3; ctx.stroke();
        for (let i = 0; i < 3; i++) { ctx.fillStyle = hexA(h.color, 0.8); ctx.beginPath(); ctx.arc(h.x + Math.sin(t * 2 + i * 2 + h.x) * h.r * 0.5, h.y + Math.cos(t * 3 + i) * h.r * 0.3, 3 + ((t * 4 + i) % 3), 0, TAU); ctx.fill(); }
      } else if (h.kind === 'ink') {
        const a = Math.min(1, (h.delay + h.dur - h.t + 0.25) * 2);
        ctx.globalAlpha = a; ctx.fillStyle = '#1a1028'; ctx.beginPath(); ctx.ellipse(h.x, h.y, h.r, h.r * 0.72, 0, 0, TAU); ctx.fill();
        ctx.strokeStyle = '#6a3a9a'; ctx.lineWidth = 3; ctx.stroke();
        for (let i = 0; i < 3; i++) { ctx.fillStyle = 'rgba(120,80,180,0.6)'; ctx.beginPath(); ctx.arc(h.x + Math.sin(t * 2 + i * 2) * h.r * 0.5, h.y + Math.cos(t * 3 + i) * h.r * 0.3, 4 + ((t * 5 + i) % 3), 0, TAU); ctx.fill(); }
      } else if (h.kind === 'trap' && h.t < h.delay + 0.6) {
        ctx.strokeStyle = '#aaa'; ctx.lineWidth = 4; ctx.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * TAU; ctx.lineTo(h.x + Math.cos(a) * 28, h.y + Math.sin(a) * 18 - (i % 2) * 10); } ctx.closePath(); ctx.stroke();
      }
    } else if (h.type === 'line') {
      ctx.translate(h.x, h.y); ctx.rotate(h.ang);
      if (!h.active) {
        ctx.fillStyle = hexA(col, h.tele ? 0.1 : 0.14); ctx.fillRect(0, -h.w / 2, h.len, h.w);
        ctx.strokeStyle = hexA(col, h.tele ? 0.5 : 0.8); ctx.lineWidth = 2; ctx.strokeRect(0, -h.w / 2, h.len, h.w);
        ctx.fillStyle = hexA(col, h.tele ? 0.2 : 0.35); ctx.fillRect(0, -h.w / 2, h.len * prog, h.w);
        if (h.tele) { ctx.fillStyle = hexA(col, 0.6); for (let d = 40; d < h.len; d += 70) { ctx.beginPath(); ctx.moveTo(d, -10); ctx.lineTo(d + 16, 0); ctx.lineTo(d, 10); ctx.fill(); } }
      } else if (!h.tele && h.t < h.delay + h.dur + 0.25) {
        const a = h.t < h.delay + h.dur ? 1 : 1 - (h.t - h.delay - h.dur) / 0.25;
        ctx.globalCompositeOperation = 'lighter';
        if (h.kind === 'tentacle') { ctx.globalCompositeOperation = 'source-over'; ctx.globalAlpha = a; ctx.lineCap = 'round'; ctx.lineWidth = h.w * 0.8; ctx.strokeStyle = INK; ctx.beginPath(); ctx.moveTo(0, 0); ctx.quadraticCurveTo(h.len / 2, Math.sin(t * 8) * 20, h.len, 0); ctx.stroke(); ctx.lineWidth = h.w * 0.6; ctx.strokeStyle = '#e0503a'; ctx.stroke(); ctx.lineWidth = 8; ctx.strokeStyle = '#ffb0a0'; ctx.setLineDash([4, 18]); ctx.stroke(); ctx.setLineDash([]); }
        else { const g = ctx.createLinearGradient(0, -h.w / 2, 0, h.w / 2); g.addColorStop(0, hexA(col, 0)); g.addColorStop(0.5, hexA(col, 0.95 * a)); g.addColorStop(1, hexA(col, 0)); ctx.fillStyle = g; ctx.fillRect(0, -h.w / 2, h.len, h.w); ctx.fillStyle = hexA('#ffffff', 0.8 * a); ctx.fillRect(0, -h.w * 0.12, h.len, h.w * 0.24); }
      }
    } else if (h.type === 'ring' && h.active) {
      ctx.globalCompositeOperation = 'lighter';
      const a = 1 - h.r / h.maxR;
      ctx.strokeStyle = hexA(col, 0.9 * a); ctx.lineWidth = h.w; ctx.beginPath(); ctx.ellipse(h.x, h.y, h.r, h.r * 0.75, 0, 0, TAU); ctx.stroke();
      ctx.strokeStyle = hexA('#ffffff', 0.6 * a); ctx.lineWidth = 4; ctx.stroke();
    } else if (h.type === 'ring') {
      ctx.strokeStyle = hexA(col, 0.6 * prog); ctx.lineWidth = 4; ctx.beginPath(); ctx.ellipse(h.x, h.y, 60, 45, 0, 0, TAU); ctx.stroke();
    }
    ctx.restore();
  },
  renderPickup(ctx, pk) {
    const t = this.time + pk.x;
    if (pk.type === 'cura') {
      const b = Math.abs(Math.sin(t * 4)) * 5, s = 1 + Math.sin(t * 8) * 0.08, y = pk.y - 14 - b;
      shadow(ctx, pk.x, pk.y, 8, 0.35); glowDot(ctx, pk.x, y, 24, 'rgba(255,90,110,0.45)');
      ctx.save(); ctx.translate(pk.x, y); ctx.scale(s, s);
      ctx.beginPath(); ctx.moveTo(0, 8); ctx.bezierCurveTo(-14, -2, -8, -14, 0, -6); ctx.bezierCurveTo(8, -14, 14, -2, 0, 8); ctx.closePath();
      ctx.fillStyle = '#ff4a5e'; ctx.fill(); ctx.lineWidth = 2; ctx.strokeStyle = '#5a0a14'; ctx.stroke();
      ctx.fillStyle = 'rgba(255,255,255,0.7)'; ctx.beginPath(); ctx.ellipse(-4, -5, 2.5, 1.8, -0.5, 0, TAU); ctx.fill();
      ctx.restore(); return;
    }
    if (pk.type === 'coin') {
      const b = Math.abs(Math.sin(t * 6)) * 6;
      shadow(ctx, pk.x, pk.y, 6, 0.35);
      ctx.save(); ctx.translate(pk.x, pk.y - 8 - b); ctx.scale(Math.abs(Math.cos(t * 4)) * 0.7 + 0.3, 1);
      ell(ctx, 0, 0, 8, 8, '#ffcf2a'); ctx.fillStyle = '#a87a10'; ctx.font = 'bold 10px Georgia'; ctx.textAlign = 'center'; ctx.fillText('B', 0, 4); ctx.restore();
      glowDot(ctx, pk.x, pk.y - 8 - b, 18, 'rgba(255,210,80,0.4)');
      return;
    }
    const b = Math.sin(this.time * 3) * 8;
    shadow(ctx, pk.x, pk.y, 24, 0.4);
    glowDot(ctx, pk.x, pk.y - 40 + b, 80, pk.type === 'antidoto' ? 'rgba(100,255,150,0.6)' : 'rgba(255,220,140,0.45)');
    drawRewardIcon(ctx, pk.type, pk.x, pk.y - 40 + b, 1.3, this.time);
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.strokeStyle = 'rgba(255,230,160,0.5)'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.ellipse(pk.x, pk.y, 34 + Math.sin(this.time * 4) * 4, 13, 0, 0, TAU); ctx.stroke(); ctx.restore();
  },
  renderBolts(ctx) {
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    for (const b of this.bolts) {
      ctx.strokeStyle = `rgba(160,220,255,${b.t / 0.15})`; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(b.x0, b.y0);
      for (let i = 1; i < 6; i++) ctx.lineTo(lerp(b.x0, b.x1, i / 6) + rand(-12, 12), lerp(b.y0, b.y1, i / 6) + rand(-12, 12));
      ctx.lineTo(b.x1, b.y1); ctx.stroke();
    }
    ctx.restore();
  },
  renderLighting(ctx, sx, sy) {
    const L = this.lctx, lw = this.light.width, lh = this.light.height, s = 0.5;
    const amb = this.room.zone ? this.room.zone.ambient : 'rgba(16,10,24,0.5)';
    L.globalCompositeOperation = 'source-over'; L.clearRect(0, 0, lw, lh); L.fillStyle = amb; L.fillRect(0, 0, lw, lh);
    L.globalCompositeOperation = 'destination-out';
    const hole = (x, y, r, a = 1) => {
      const p = this.worldToScreen(x, y); const px = (p.x + sx) * s, py = (p.y + sy) * s, pr = r * this.cam.z * s;
      if (px < -pr || py < -pr || px > lw + pr || py > lh + pr) return;
      const g = L.createRadialGradient(px, py, 0, px, py, pr); g.addColorStop(0, `rgba(0,0,0,${a})`); g.addColorStop(1, 'rgba(0,0,0,0)');
      L.fillStyle = g; L.fillRect(px - pr, py - pr, pr * 2, pr * 2);
    };
    const t = this.time;
    for (const p of this.players) hole(p.x, p.y - 20, p.down ? 160 : 300, 0.95);
    for (const l of this.room.lights) hole(l.x, l.y + 60, l.r * (l.flicker ? 1 + Math.sin(t * 13 + l.x) * 0.05 : 1), 0.9);
    for (const p of this.projs) hole(p.x, p.y - p.z, 70, 0.6);
    for (const h of this.hazards) if (!h.tele && h.type === 'circle' && h.active && h.kind !== 'ink') hole(h.x, h.y, h.r * 2.5, 0.9);
    for (const pk of this.pickups) if (pk.type !== 'coin') hole(pk.x, pk.y - 30, 200, 0.8);
    if (this.boss && this.boss.phase > 1) hole(this.boss.x, this.boss.y - 40, 200, 0.5);
    if (this.room.kind === 'hub') hole(800, 300, 900, 0.5);
    ctx.drawImage(this.light, 0, 0, this.W, this.H);
    // colore delle luci
    ctx.save(); ctx.globalCompositeOperation = 'lighter';
    ctx.setTransform(this.cam.z, 0, 0, this.cam.z, this.W / 2 - this.cam.x * this.cam.z + sx, this.H / 2 - this.cam.y * this.cam.z + sy);
    for (const l of this.room.lights) {
      if (l.flicker || l.r < 300 || this.room.zone && this.room.zone.id === 'super') continue;
      const g = ctx.createLinearGradient(0, l.y, 0, l.y + 120);
      g.addColorStop(0, hexA(l.color, 0.22)); g.addColorStop(1, hexA(l.color, 0));
      ctx.fillStyle = g; ctx.beginPath(); ctx.moveTo(l.x - 10, l.y); ctx.lineTo(l.x + 10, l.y); ctx.lineTo(l.x + 75, l.y + 118); ctx.lineTo(l.x - 75, l.y + 118); ctx.closePath(); ctx.fill();
      ctx.fillStyle = hexA(l.color, 0.12); ctx.beginPath(); ctx.ellipse(l.x, l.y + 118, 80, 26, 0, 0, TAU); ctx.fill();
    }
    for (const l of this.room.lights) {
      const r = l.r * 0.8 * (l.flicker ? 1 + Math.sin(t * 17 + l.y) * 0.08 : 1);
      const g = ctx.createRadialGradient(l.x, l.y + 60, 0, l.x, l.y + 60, r); g.addColorStop(0, hexA(l.color, 0.16)); g.addColorStop(1, hexA(l.color, 0));
      ctx.fillStyle = g; ctx.fillRect(l.x - r, l.y + 60 - r, r * 2, r * 2);
    }
    ctx.restore();
  },
  renderVignette(ctx) {
    const W = this.W, H = this.H;
    if (!this.vig || this.vig.w !== W || this.vig.h !== H) {
      const c = document.createElement('canvas'); c.width = W; c.height = H; const g = c.getContext('2d');
      const gr = g.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.35, W / 2, H / 2, Math.max(W, H) * 0.75);
      gr.addColorStop(0, 'rgba(0,0,0,0)'); gr.addColorStop(1, 'rgba(0,0,0,0.75)'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
      this.vig = { c, w: W, h: H };
    }
    ctx.drawImage(this.vig.c, 0, 0);
    // bordo rosso quando la salute è bassa
    const low = this.players.some(p => p.alive && p.hp / p.maxHp < 0.3) && this.mode === 'run';
    if (low) { ctx.save(); ctx.globalAlpha = 0.25 + Math.sin(this.time * 5) * 0.12; const gr = ctx.createRadialGradient(W / 2, H / 2, Math.min(W, H) * 0.4, W / 2, H / 2, Math.max(W, H) * 0.7); gr.addColorStop(0, 'rgba(255,0,0,0)'); gr.addColorStop(1, 'rgba(200,0,0,0.9)'); ctx.fillStyle = gr; ctx.fillRect(0, 0, W, H); ctx.restore(); }
  },

  // ============================================================
  //  HUD & MENU
  // ============================================================
  renderHUD(ctx) {
    const u = this.ui, W = this.W, H = this.H;
    ctx.save();
    // pannelli giocatori
    this.players.forEach((p, i) => {
      const x = i === 0 ? 24 * u : W - 24 * u - 380 * u, y = H - 120 * u;
      this.playerPanel(ctx, p, x, y, u);
    });
    // Bèsi
    const bp = this.besiPulse ? 1 + this.besiPulse : 1;
    ctx.save(); ctx.translate(W - 40 * u, 46 * u); ctx.scale(bp, bp);
    ctx.font = `900 ${30 * u}px Georgia, serif`; ctx.textAlign = 'right'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 6 * u; ctx.strokeStyle = '#000'; ctx.strokeText(`${SAVE.besi}`, -36 * u, 0); ctx.fillStyle = '#ffd23a'; ctx.fillText(`${SAVE.besi}`, -36 * u, 0);
    ell(ctx, -14 * u, 0, 14 * u, 14 * u, '#ffcf2a'); ctx.fillStyle = '#a87a10'; ctx.font = `bold ${16 * u}px Georgia`; ctx.textAlign = 'center'; ctx.fillText('B', -14 * u, 1 * u);
    ctx.restore();
    ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`; ctx.textAlign = 'right'; ctx.fillStyle = '#c8b890';
    ctx.fillText('Bèsi', W - 40 * u, 78 * u);
    // zona
    if (this.run) {
      const z = this.room && this.room.kind === 'secret' ? SECRET_ZONE : ZONES[this.run.zone];
      ctx.textAlign = 'left'; ctx.font = `900 ${24 * u}px Georgia, serif`; ctx.lineWidth = 5 * u; ctx.strokeStyle = '#000';
      ctx.strokeText(z.name, 28 * u, 44 * u); ctx.fillStyle = z.accent; ctx.fillText(z.name, 28 * u, 44 * u);
      // progresso
      for (let k = 0; k < ZONES.length; k++) for (let r = 0; r < ROOMS_PER_ZONE; r++) {
        const idx = k * ROOMS_PER_ZONE + r, cur = this.run.zone * ROOMS_PER_ZONE + this.run.room;
        const xx = 30 * u + idx * 15 * u, yy = 66 * u, isBoss = r === ROOMS_PER_ZONE - 1;
        ctx.fillStyle = idx < cur ? '#ffe9a0' : idx === cur ? '#ffffff' : '#3a3440';
        ctx.beginPath(); if (isBoss) { ctx.moveTo(xx, yy - 6 * u); ctx.lineTo(xx + 6 * u, yy); ctx.lineTo(xx, yy + 6 * u); ctx.lineTo(xx - 6 * u, yy); } else ctx.arc(xx, yy, 4 * u, 0, TAU); ctx.fill();
      }
      ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#aaa';
      const tm = Math.floor(this.run.time); ctx.fillText(`${Math.floor(tm / 60)}:${String(tm % 60).padStart(2, '0')}  ·  Abbattuti: ${this.run.kills}`, 28 * u, 92 * u);
    } else if (this.mode === 'hub') {
      ctx.textAlign = 'left'; ctx.font = `900 ${26 * u}px Georgia, serif`; ctx.lineWidth = 5 * u; ctx.strokeStyle = '#000';
      ctx.strokeText('Villa Angeli', 28 * u, 46 * u); ctx.fillStyle = '#ffe9a0'; ctx.fillText('Villa Angeli', 28 * u, 46 * u);
      ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#c8b890'; ctx.fillText('Ultimo avamposto della resistenza', 28 * u, 70 * u);
      // aiuto comandi
      const lines = Touch.enabled ? ['Joystick a sinistra · COLPO e SPARO mirano da soli (trascinali per mirare) · SCATTO schiva · SUPER quando la barra è piena'] : [
        'Tastiera: WASD muovi · Mouse mira · Clic SX mischia · Clic DX distanza · tieni premuto un attacco 2 s: colpo caricato · Q super · SPAZIO schivata · E interagisci · ESC pausa · M audio',
        'Joypad: Stick SX muovi · Stick DX mira · X/RB mischia · Y/RT distanza · tieni premuto 2 s: caricato · LT super · A/LB schivata · B interagisci · START pausa',
        this.players.length < 2 ? 'COOP: premi START/A su un altro joypad, oppure INVIO del tastierino o VIRGOLA (giocatore 2 su frecce + , . -)' : 'Coop attiva! Uscite dal cancello di Villa Angeli per partire.',
      ];
      ctx.textAlign = 'center'; ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`;
      lines.forEach((l, k) => { const yy = Touch.enabled ? 112 * u : H - 170 * u + k * 22 * u; ctx.fillStyle = 'rgba(0,0,0,0.55)'; const w = ctx.measureText(l).width + 20 * u; ctx.fillRect(W / 2 - w / 2, yy - 15 * u, w, 21 * u); ctx.fillStyle = k === 2 ? '#7fffd8' : '#e8dcc0'; ctx.fillText(l, W / 2, yy); });
    }
    this.renderSuperBanner(ctx, W, H, u);
    // barra boss
    const b = this.boss;
    if (b && !b.dead) {
      const bw = 640 * u, bx = W / 2 - bw / 2, by = 40 * u;
      ctx.textAlign = 'center'; ctx.font = `900 ${24 * u}px Georgia, serif`; ctx.lineWidth = 5 * u; ctx.strokeStyle = '#000';
      ctx.strokeText(b.name, W / 2, by - 6 * u); ctx.fillStyle = '#ffe9a0'; ctx.fillText(b.name, W / 2, by - 6 * u);
      ctx.fillStyle = 'rgba(0,0,0,0.75)'; ctx.fillRect(bx - 4 * u, by + 4 * u, bw + 8 * u, 22 * u);
      b.shownHp = lerp(b.shownHp ?? b.hp, b.hp, 0.06);
      ctx.fillStyle = '#ffffff'; ctx.fillRect(bx, by + 8 * u, bw * Math.max(0, b.shownHp / b.maxHp), 14 * u);
      const g = ctx.createLinearGradient(0, by, 0, by + 22 * u); g.addColorStop(0, '#ff5a3a'); g.addColorStop(1, '#a01a2a');
      ctx.fillStyle = g; ctx.fillRect(bx, by + 8 * u, bw * Math.max(0, b.hp / b.maxHp), 14 * u);
      const th = b.id === 'sindaco' ? [0.66, 0.33] : [0.5];
      ctx.fillStyle = '#000'; for (const q of th) ctx.fillRect(bx + bw * q - 1, by + 6 * u, 3 * u, 18 * u);
      ctx.font = `italic ${14 * u}px Georgia, serif`; ctx.fillStyle = '#c8b890'; ctx.fillText(b.title, W / 2, by + 44 * u);
    }
    ctx.restore();
  },
  // fascia col nome della super attivata
  renderSuperBanner(ctx, W, H, u) {
    const b = this.superBanner; if (!b) return;
    b.t += 1 / 60; if (b.t > 1.4) { this.superBanner = null; return; }
    const kin = Math.min(1, b.t / 0.18), kout = b.t > 1.1 ? (b.t - 1.1) / 0.3 : 0, ease = 1 - Math.pow(1 - kin, 3);
    const y = H * 0.3, hgt = 74 * u, off = (1 - ease) * W - kout * W;
    ctx.save(); ctx.globalAlpha = 1 - kout;
    ctx.translate(off, 0);
    ctx.fillStyle = 'rgba(8,5,14,0.82)'; ctx.beginPath(); ctx.moveTo(0, y - hgt / 2 + 12 * u); ctx.lineTo(W, y - hgt / 2 - 12 * u); ctx.lineTo(W, y + hgt / 2 - 12 * u); ctx.lineTo(0, y + hgt / 2 + 12 * u); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = b.col; ctx.lineWidth = 4 * u; ctx.stroke();
    ctx.font = `italic 900 ${44 * u}px Georgia, serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.lineWidth = 8 * u; ctx.strokeStyle = '#000'; ctx.strokeText(b.name, W / 2, y - 4 * u);
    ctx.fillStyle = b.col; ctx.fillText(b.name, W / 2, y - 4 * u);
    ctx.font = `bold ${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#e8dcc0'; ctx.fillText('SUPER · ' + b.sub, W / 2, y + 26 * u);
    ctx.restore();
  },
  playerPanel(ctx, p, x, y, u) {
    ctx.save();
    ctx.fillStyle = 'rgba(8,5,14,0.7)'; ctx.beginPath(); ctx.roundRect(x, y, 380 * u, 100 * u, 14 * u); ctx.fill();
    ctx.strokeStyle = hexA(p.lensHex, 0.6); ctx.lineWidth = 2 * u; ctx.stroke();
    // ritratto
    ctx.save(); ctx.translate(x + 50 * u, y + 50 * u); ctx.beginPath(); ctx.arc(0, 0, 38 * u, 0, TAU); ctx.fillStyle = p.color; ctx.fill(); stroke(ctx, 3 * u);
    ctx.beginPath(); ctx.arc(0, 0, 38 * u, 0, TAU); ctx.clip();
    ctx.scale(u * 1.6, u * 1.6); drawPlayer(ctx, { ...p, x: -2, y: 44, aim: 0, walk: 0, moving: false, ghost: p.down, vx: 0 }, this.time);
    ctx.restore();
    // barra della super attorno al ritratto
    if (this.mode === 'run' && !p.down) {
      const col = p.melee.glow, full = p.superE >= 1, cx = x + 50 * u, cy = y + 50 * u;
      ctx.lineWidth = 6 * u; ctx.strokeStyle = 'rgba(0,0,0,0.6)'; ctx.beginPath(); ctx.arc(cx, cy, 43 * u, 0, TAU); ctx.stroke();
      ctx.strokeStyle = full ? (Math.sin(this.time * 10) > 0 ? '#ffffff' : col) : col; ctx.lineWidth = 5 * u;
      ctx.beginPath(); ctx.arc(cx, cy, 43 * u, Math.PI / 2, Math.PI / 2 + TAU * (p.sup ? 0 : p.superE)); ctx.stroke();
      if (full) {
        const key = p.dev === 'kb' ? 'Q' : p.dev === 'kb2' ? 'Ò' : p.dev === 'touch' ? '' : 'LT';
        ctx.font = `900 ${13 * u}px "Trebuchet MS", sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        const txt = key ? 'SUPER [' + key + ']' : 'SUPER!'; const w = ctx.measureText(txt).width + 10 * u;
        ctx.fillStyle = 'rgba(8,5,14,0.9)'; ctx.fillRect(cx - w / 2, cy + 36 * u, w, 17 * u); ctx.strokeStyle = col; ctx.lineWidth = 1.5; ctx.strokeRect(cx - w / 2, cy + 36 * u, w, 17 * u);
        ctx.fillStyle = col; ctx.fillText(txt, cx, cy + 45 * u);
      }
    }
    // salute
    const hx = x + 100 * u, hy = y + 16 * u, hw = 262 * u, hh = 22 * u;
    ctx.fillStyle = '#1a0a10'; ctx.fillRect(hx, hy, hw, hh);
    p.shownHp = lerp(p.shownHp ?? p.hp, p.hp, 0.08);
    ctx.fillStyle = '#ffe0e0'; ctx.fillRect(hx, hy, hw * clamp(p.shownHp / p.maxHp, 0, 1), hh);
    const g = ctx.createLinearGradient(0, hy, 0, hy + hh); g.addColorStop(0, '#ff5a5a'); g.addColorStop(1, '#b01a2a');
    ctx.fillStyle = p.down ? '#4a6a3a' : g; ctx.fillRect(hx, hy, hw * clamp(p.hp / p.maxHp, 0, 1), hh);
    ctx.strokeStyle = '#000'; ctx.lineWidth = 2; ctx.strokeRect(hx, hy, hw, hh);
    ctx.font = `bold ${15 * u}px "Trebuchet MS", sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillStyle = '#fff';
    ctx.fillText(p.down ? 'CONTAGIATO' : `${Math.ceil(p.hp)} / ${p.maxHp}`, hx + hw / 2, hy + hh / 2 + 1);
    // schivate
    for (let i = 0; i < p.dashMax; i++) { const cx = hx + 10 * u + i * 22 * u, cy = hy + 38 * u; ctx.beginPath(); ctx.moveTo(cx, cy - 8 * u); ctx.lineTo(cx + 8 * u, cy); ctx.lineTo(cx, cy + 8 * u); ctx.lineTo(cx - 8 * u, cy); ctx.closePath(); ctx.fillStyle = i < p.dashCharges ? '#7fe8ff' : '#2a3a44'; ctx.fill(); ctx.strokeStyle = '#000'; ctx.stroke(); }
    // munizioni
    const am = p.ammoMax, aw = Math.min(10 * u, (hw - 80 * u) / am);
    for (let i = 0; i < am; i++) { ctx.fillStyle = i < p.ammo ? p.ranged.color : '#2a2a30'; ctx.fillRect(hx + 80 * u + i * aw, hy + 32 * u, aw - 2 * u, 12 * u); }
    if (p.revives > 0) { ctx.fillStyle = '#7fffd8'; ctx.font = `bold ${12 * u}px sans-serif`; ctx.textAlign = 'right'; ctx.fillText('♥'.repeat(p.revives), hx + hw, hy + 38 * u); }
    // potenziamenti
    let bx = hx; const ids = Object.keys(p.boons);
    ctx.font = `bold ${11 * u}px sans-serif`; ctx.textAlign = 'center';
    for (const id of ids) {
      const b = BOONS.find(q => q.id === id), col = PATRONS[b.patron].color, lv = p.boons[id].length;
      ctx.beginPath(); ctx.arc(bx + 10 * u, hy + 64 * u, 10 * u, 0, TAU); ctx.fillStyle = hexA(col, 0.85); ctx.fill(); ctx.strokeStyle = RARITY[Math.max(...p.boons[id])].color; ctx.lineWidth = 2; ctx.stroke();
      if (SPR.has('i_' + id)) {
        SPR.icon(ctx, 'i_' + id, bx + 10 * u, hy + 64 * u, 17 * u);
        if (lv > 1) { ctx.font = `bold ${9 * u}px sans-serif`; ctx.lineWidth = 3; ctx.strokeStyle = '#000'; ctx.strokeText(lv, bx + 17 * u, hy + 71 * u); ctx.fillStyle = '#fff'; ctx.fillText(lv, bx + 17 * u, hy + 71 * u); ctx.font = `bold ${11 * u}px sans-serif`; }
      } else { ctx.fillStyle = '#000'; ctx.fillText(b.name[0] + (lv > 1 ? lv : ''), bx + 10 * u, hy + 65 * u); }
      bx += 24 * u; if (bx > hx + hw - 10 * u) break;
    }
    if (!ids.length) { ctx.font = `${12 * u}px "Trebuchet MS", sans-serif`; ctx.textAlign = 'left'; ctx.fillStyle = '#8a8070'; ctx.fillText(`${p.melee.name} · ${p.ranged.name}`, hx, hy + 64 * u); }
    ctx.restore();
  },
  renderCard(ctx) {
    const c = this.card; if (!c) return;
    const u = this.ui, W = this.W, H = this.H;
    const k = c.t / c.max, a = Math.min(1, (1 - k) * 5, k * 3);
    ctx.save(); ctx.globalAlpha = a; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const y = H * 0.3;
    const g = ctx.createLinearGradient(0, y - 60 * u, 0, y + 60 * u); g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.5, 'rgba(0,0,0,0.65)'); g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g; ctx.fillRect(0, y - 70 * u, W, 140 * u);
    ctx.font = `900 ${(c.boss ? 58 : 52) * u}px Georgia, serif`;
    const tg = ctx.createLinearGradient(0, y - 30 * u, 0, y + 20 * u); tg.addColorStop(0, '#fff4c0'); tg.addColorStop(1, c.boss ? '#ff6a3a' : '#e8b04a');
    ctx.lineWidth = 8 * u; ctx.strokeStyle = '#000'; ctx.strokeText(c.title, W / 2, y - 6 * u); ctx.fillStyle = tg; ctx.fillText(c.title, W / 2, y - 6 * u);
    ctx.font = `italic ${22 * u}px Georgia, serif`; ctx.fillStyle = '#e8dcc0'; ctx.fillText(c.sub, W / 2, y + 40 * u);
    ctx.strokeStyle = 'rgba(255,230,160,0.6)'; ctx.lineWidth = 2; const lw = 300 * u * Math.min(1, (1 - k) * 3);
    ctx.beginPath(); ctx.moveTo(W / 2 - lw, y + 62 * u); ctx.lineTo(W / 2 + lw, y + 62 * u); ctx.stroke();
    ctx.restore();
  },
  wrap(ctx, text, x, y, maxW, lh) {
    const words = text.split(' '); let lineT = '', yy = y;
    for (const w of words) { const test = lineT ? lineT + ' ' + w : w; if (ctx.measureText(test).width > maxW && lineT) { ctx.fillText(lineT, x, yy); lineT = w; yy += lh; } else lineT = test; }
    if (lineT) ctx.fillText(lineT, x, yy); return yy;
  },
  renderMenu(ctx) {
    const m = this.menu, u = this.ui, W = this.W, H = this.H;
    ctx.save();
    ctx.fillStyle = 'rgba(4,2,8,0.72)'; ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const mx = Input.mouse.x, my = Input.mouse.y; m.hover = -1;
    if (m.type === 'arms' || m.type === 'talk') { m.type === 'arms' ? this.renderArms(ctx, m) : this.renderTalk(ctx, m); ctx.restore(); return; }
    if (m.type === 'boon') {
      ctx.font = `900 ${40 * u}px Georgia, serif`; ctx.fillStyle = '#ffe9a0'; ctx.fillText('Un aiuto da Villa Angeli', W / 2, H * 0.14);
      ctx.font = `italic ${20 * u}px Georgia, serif`; ctx.fillStyle = m.p.lensHex;
      ctx.fillText(`${this.players.length > 1 ? m.p.name + ' — ' : ''}scegli un potenziamento (vale solo per questa spedizione)`, W / 2, H * 0.14 + 40 * u);
      const cw = 330 * u, chh = 440 * u, gap = 36 * u, total = m.choices.length * cw + (m.choices.length - 1) * gap;
      m.choices.forEach((c, i) => {
        const pat = PATRONS[c.b.patron], rar = RARITY[c.rar], sel = i === m.sel;
        const x = W / 2 - total / 2 + i * (cw + gap), y = H * 0.25 + (sel ? -14 * u : 0);
        if (mx > x && mx < x + cw && my > y && my < y + chh && Input.mouseActive()) m.hover = i;
        const appear = Math.min(1, m.t * 4 - i * 0.3); if (appear <= 0) return;
        ctx.save(); ctx.globalAlpha = appear; ctx.translate(0, (1 - appear) * 40 * u);
        if (sel) { ctx.shadowColor = pat.color; ctx.shadowBlur = 30 * u; }
        ctx.fillStyle = '#1a1220'; ctx.beginPath(); ctx.roundRect(x, y, cw, chh, 18 * u); ctx.fill(); ctx.shadowBlur = 0;
        ctx.lineWidth = (sel ? 5 : 2) * u; ctx.strokeStyle = sel ? rar.color : hexA(pat.color, 0.5); ctx.stroke();
        ctx.fillStyle = hexA(pat.color, 0.25); ctx.beginPath(); ctx.roundRect(x, y, cw, 110 * u, [18 * u, 18 * u, 0, 0]); ctx.fill();
        if (SPR.has('i_' + c.b.id)) {
          // icona 3D del potenziamento, con piccola icona del benefattore nell'angolo
          glowDot(ctx, x + cw / 2, y + 58 * u, 70 * u, hexA(pat.color, sel ? 0.55 : 0.35));
          SPR.icon(ctx, 'i_' + c.b.id, x + cw / 2, y + 56 * u + Math.sin(m.t * 3 + i) * 3 * u, (sel ? 100 : 92) * u);
          drawPatronIcon(ctx, pat.icon, x + 30 * u, y + 30 * u, 15 * u, pat.color);
        } else drawPatronIcon(ctx, pat.icon, x + cw / 2, y + 58 * u, 34 * u, pat.color);
        ctx.font = `bold ${16 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = pat.color; ctx.fillText(pat.name, x + cw / 2, y + 132 * u);
        ctx.font = `900 ${28 * u}px Georgia, serif`; ctx.fillStyle = '#fff4e0'; ctx.fillText(c.b.name, x + cw / 2, y + 176 * u);
        ctx.font = `bold ${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = rar.color; ctx.fillText(rar.name.toUpperCase(), x + cw / 2, y + 208 * u);
        ctx.font = `${19 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#e8dcc0'; this.wrap(ctx, c.b.desc(c.rar), x + cw / 2, y + 252 * u, cw - 40 * u, 26 * u);
        const lv = (m.p.boons[c.b.id] || []).length;
        ctx.font = `${14 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#8a8070'; ctx.fillText(lv ? `Già posseduto: livello ${lv} → ${lv + 1}` : 'Nuovo!', x + cw / 2, y + 360 * u);
        ctx.font = `italic ${14 * u}px Georgia, serif`; ctx.fillStyle = hexA(pat.color, 0.9); ctx.fillText(pat.motto, x + cw / 2, y + 400 * u);
        ctx.restore();
      });
      ctx.font = `${16 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#aaa';
      ctx.fillText('◀ ▶ scegli  ·  A / INVIO / clic per confermare', W / 2, H * 0.25 + chh + 50 * u);
    } else if (m.type === 'shop') {
      const pw = 980 * u, ph = 700 * u, px = W / 2 - pw / 2, py = H / 2 - ph / 2;
      ctx.fillStyle = '#1a1210'; ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 20 * u); ctx.fill(); ctx.strokeStyle = '#c8a060'; ctx.lineWidth = 3 * u; ctx.stroke();
      ctx.font = `900 ${36 * u}px Georgia, serif`; ctx.fillStyle = '#ffe9a0'; ctx.fillText('La Bottega di Nonna Ines', W / 2, py + 44 * u);
      ctx.font = `italic ${16 * u}px Georgia, serif`; ctx.fillStyle = '#c8b890'; ctx.fillText('"I Bèsi non vanno sprecati! Ti preparo qualcosa che dura."  — potenziamenti permanenti', W / 2, py + 80 * u);
      ctx.font = `900 ${24 * u}px Georgia, serif`; ctx.textAlign = 'right'; ctx.fillStyle = m.err ? '#ff5a5a' : '#ffd23a'; ctx.fillText(`${SAVE.besi} Bèsi`, px + pw - 30 * u, py + 44 * u);
      const rh = 60 * u, ry0 = py + 110 * u;
      PERMS.forEach((P, i) => {
        const y = ry0 + i * rh, lvl = SAVE.perm[P.id] || 0, max = lvl >= P.costs.length, cost = max ? 0 : P.costs[lvl], afford = !max && SAVE.besi >= cost;
        if (mx > px && mx < px + pw && my > y && my < y + rh - 6 * u && Input.mouseActive()) m.hover = i;
        const sel = i === m.sel;
        ctx.fillStyle = sel ? 'rgba(255,220,140,0.16)' : 'rgba(255,255,255,0.03)'; ctx.fillRect(px + 20 * u, y, pw - 40 * u, rh - 6 * u);
        if (sel) { ctx.strokeStyle = '#ffe9a0'; ctx.lineWidth = 2; ctx.strokeRect(px + 20 * u, y, pw - 40 * u, rh - 6 * u); }
        ctx.textAlign = 'left'; ctx.font = `bold ${20 * u}px Georgia, serif`; ctx.fillStyle = max ? '#9a9080' : '#fff4e0'; ctx.fillText(P.name, px + 40 * u, y + 18 * u);
        ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#c8b890'; ctx.fillText(P.desc, px + 40 * u, y + 40 * u);
        for (let k = 0; k < P.costs.length; k++) { ctx.fillStyle = k < lvl ? '#ffd23a' : '#3a3030'; ctx.beginPath(); ctx.arc(px + 600 * u + k * 22 * u, y + 27 * u, 7 * u, 0, TAU); ctx.fill(); }
        ctx.textAlign = 'right'; ctx.font = `bold ${20 * u}px Georgia, serif`; ctx.fillStyle = max ? '#7fffd8' : afford ? '#ffd23a' : '#7a5a4a';
        ctx.fillText(max ? 'MASSIMO' : `${cost} B`, px + pw - 40 * u, y + 27 * u);
      });
      ctx.textAlign = 'center'; ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#aaa';
      ctx.fillText('▲ ▼ scegli  ·  A / INVIO / clic compra  ·  B / ESC esci', W / 2, py + ph - 24 * u);
      if (m.bought) { ctx.globalAlpha = m.bought / 0.4; ctx.font = `900 ${40 * u}px Georgia, serif`; ctx.fillStyle = '#7fffd8'; ctx.fillText('Comprato!', W / 2, H / 2); }
    } else if (m.type === 'pause') {
      ctx.font = `900 ${48 * u}px Georgia, serif`; ctx.fillStyle = '#ffe9a0'; ctx.fillText('PAUSA', W / 2, H * 0.3);
      const opts = this.pauseOptions();
      opts.forEach((o, i) => {
        const y = H * 0.42 + i * 56 * u, sel = i === m.sel, w = 520 * u;
        if (mx > W / 2 - w / 2 && mx < W / 2 + w / 2 && my > y - 22 * u && my < y + 22 * u && Input.mouseActive()) m.hover = i;
        ctx.fillStyle = sel ? 'rgba(255,220,140,0.2)' : 'rgba(255,255,255,0.05)'; ctx.fillRect(W / 2 - w / 2, y - 22 * u, w, 44 * u);
        ctx.font = `bold ${22 * u}px Georgia, serif`; ctx.fillStyle = sel ? '#fff4e0' : '#a89880'; ctx.fillText(o.label, W / 2, y);
      });
      if (this.run) {
        ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#c8b890';
        this.players.forEach((p, i) => {
          const list = Object.keys(p.boons).map(id => { const b = BOONS.find(q => q.id === id); return `${b.name} ${p.boons[id].length}`; }).join(' · ') || 'nessun potenziamento';
          ctx.fillText(`${p.name}: ${list}`, W / 2, H * 0.78 + i * 24 * u);
        });
      }
    }
    ctx.restore();
  },
  renderEnd(ctx) {
    const u = this.ui, W = this.W, H = this.H, win = this.mode === 'win', a = Math.min(1, this.deathT * 1.5);
    ctx.save(); ctx.globalAlpha = a;
    ctx.fillStyle = win ? 'rgba(20,16,4,0.8)' : 'rgba(6,14,4,0.82)'; ctx.fillRect(0, 0, W, H);
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `900 ${70 * u}px Georgia, serif`;
    const g = ctx.createLinearGradient(0, H * 0.3 - 40 * u, 0, H * 0.3 + 30 * u);
    if (win) { g.addColorStop(0, '#fff4c0'); g.addColorStop(1, '#e8b04a'); } else { g.addColorStop(0, '#d0ff9a'); g.addColorStop(1, '#4a9a2a'); }
    ctx.lineWidth = 8 * u; ctx.strokeStyle = '#000';
    const title = win ? 'L\'ANTIDOTO È VOSTRO!' : 'SEI STATO CONTAGIATO';
    ctx.strokeText(title, W / 2, H * 0.3); ctx.fillStyle = g; ctx.fillText(title, W / 2, H * 0.3);
    ctx.font = `italic ${24 * u}px Georgia, serif`; ctx.fillStyle = '#e8dcc0';
    ctx.fillText(win ? 'Pegognaga può respirare di nuovo... almeno fino alla prossima nebbia.' : 'La maschera ha ceduto. Villa Angeli ti rimette in piedi: si riparte.', W / 2, H * 0.3 + 60 * u);
    if (this.run) {
      const r = this.run, tm = Math.floor(r.time);
      ctx.font = `${22 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#fff';
      ctx.fillText(`Zona raggiunta: ${ZONES[r.zone].name}`, W / 2, H * 0.5);
      ctx.fillText(`Zombi abbattuti: ${r.kills}   ·   Tempo: ${Math.floor(tm / 60)}:${String(tm % 60).padStart(2, '0')}`, W / 2, H * 0.5 + 36 * u);
      ctx.fillStyle = '#ffd23a'; ctx.fillText(`Bèsi raccolti: ${r.besi}  (totale: ${SAVE.besi})`, W / 2, H * 0.5 + 72 * u);
      ctx.fillStyle = '#c8b890'; ctx.font = `${17 * u}px "Trebuchet MS", sans-serif`;
      ctx.fillText('I potenziamenti della spedizione sono perduti, ma i Bèsi restano: spendili da Nonna Ines.', W / 2, H * 0.5 + 112 * u);
    }
    if (this.deathT > 1.2) { ctx.globalAlpha = 0.6 + Math.sin(this.time * 4) * 0.4; ctx.font = `bold ${22 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#ffe9a0'; ctx.fillText(Touch.enabled ? 'Tocca lo schermo per tornare a Villa Angeli' : 'Premi A / INVIO per tornare a Villa Angeli', W / 2, H * 0.8); }
    ctx.restore();
  },
  renderTrans(ctx) {
    const t = this.trans; if (!t) return;
    const k = t.t < t.dur ? t.t / t.dur : 1 - (t.t - t.dur) / t.dur;
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.fillStyle = `rgba(0,0,0,${clamp(k, 0, 1)})`; ctx.fillRect(0, 0, this.W, this.H); ctx.restore();
  },
  makeSkyline() {
    const els = []; let x = 0;
    while (x < 1600) {
      const w = rand(60, 160), h = rand(60, 180), type = Math.random() < 0.15 ? 'tree' : 'house';
      els.push({ x, w, h, type, win: Array.from({ length: 6 }, () => Math.random() < 0.25) }); x += w + rand(-10, 20);
    }
    return els;
  },
  renderTitle(ctx) {
    const W = this.W, H = this.H, u = this.ui, t = this.time;
    const g = ctx.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#0a0614'); g.addColorStop(0.55, '#2a1a2a'); g.addColorStop(1, '#4a3a1a');
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // luna verde
    const mx = W * 0.75, my = H * 0.22;
    const mg = ctx.createRadialGradient(mx, my, 10 * u, mx, my, 260 * u); mg.addColorStop(0, 'rgba(200,255,150,0.5)'); mg.addColorStop(1, 'rgba(100,200,80,0)');
    ctx.fillStyle = mg; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = '#d8ffb0'; ctx.beginPath(); ctx.arc(mx, my, 70 * u, 0, TAU); ctx.fill();
    // skyline: case, campanile, silos
    const base = H * 0.72, sc = W / 1600;
    ctx.fillStyle = '#0c0810';
    for (const e of this.titleSky) {
      const x = e.x * sc, w = e.w * sc, h = e.h * u;
      if (e.type === 'tree') { ctx.beginPath(); ctx.arc(x + w / 2, base - h * 0.6, w * 0.5, 0, TAU); ctx.fill(); ctx.fillRect(x + w / 2 - 4, base - h * 0.5, 8, h * 0.5); }
      else { ctx.fillRect(x, base - h, w, h); ctx.beginPath(); ctx.moveTo(x - 6, base - h); ctx.lineTo(x + w / 2, base - h - 30 * u); ctx.lineTo(x + w + 6, base - h); ctx.fill();
        e.win.forEach((on, i) => { if (on) { ctx.fillStyle = `rgba(255,200,100,${0.6 + Math.sin(t * 2 + i + e.x) * 0.2})`; ctx.fillRect(x + 12 + (i % 3) * (w / 3.4), base - h + 20 * u + Math.floor(i / 3) * 34 * u, 12 * u, 16 * u); ctx.fillStyle = '#0c0810'; } });
      }
    }
    // campanile
    ctx.fillStyle = '#0c0810'; ctx.fillRect(W * 0.3, base - 360 * u, 70 * u, 360 * u); ctx.beginPath(); ctx.moveTo(W * 0.3 - 8 * u, base - 360 * u); ctx.lineTo(W * 0.3 + 35 * u, base - 450 * u); ctx.lineTo(W * 0.3 + 78 * u, base - 360 * u); ctx.fill();
    ctx.fillStyle = 'rgba(255,200,100,0.7)'; ctx.fillRect(W * 0.3 + 22 * u, base - 330 * u, 26 * u, 36 * u);
    // silos
    ctx.fillStyle = '#0c0810'; for (let i = 0; i < 3; i++) { ctx.fillRect(W * 0.08 + i * 60 * u, base - 260 * u, 50 * u, 260 * u); ctx.beginPath(); ctx.arc(W * 0.08 + i * 60 * u + 25 * u, base - 260 * u, 25 * u, Math.PI, 0); ctx.fill(); }
    ctx.fillStyle = '#100a08'; ctx.fillRect(0, base, W, H - base);
    // nebbia
    for (let i = 0; i < 8; i++) {
      const fx = ((i * 300 + t * 20 * (i % 2 ? 1 : -1)) % (W + 600)) - 300, fy = base - 40 * u + Math.sin(t * 0.3 + i) * 30 * u;
      const fg = ctx.createRadialGradient(fx, fy, 0, fx, fy, 300 * u); fg.addColorStop(0, 'rgba(150,200,120,0.18)'); fg.addColorStop(1, 'rgba(150,200,120,0)');
      ctx.fillStyle = fg; ctx.fillRect(fx - 300 * u, fy - 300 * u, 600 * u, 600 * u);
    }
    // sopravvissuto in primo piano
    ctx.save(); ctx.translate(W * 0.5, H * 0.92); ctx.scale(u * 3.2, u * 3.2);
    drawPlayer(ctx, { x: 0, y: 0, r: 16, aim: 0.3, walk: 0, moving: false, color: '#c8502a', scarf: '#ffd23a', lens: '#7fffd8', lensHex: '#7fffd8', vx: 0, idx: 0 }, t);
    drawHeldWeapon(ctx, { x: 0, y: 0, melee: WEAPONS.melee[0], ranged: WEAPONS.ranged[0], weaponAng: -1.2, aim: 0.3, recoil: 0, swing: null });
    ctx.restore();
    // titolo
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    ctx.font = `900 ${120 * u}px Georgia, serif`;
    const tg = ctx.createLinearGradient(0, H * 0.2 - 60 * u, 0, H * 0.2 + 50 * u); tg.addColorStop(0, '#fff4c0'); tg.addColorStop(0.5, '#e8b04a'); tg.addColorStop(1, '#8a4a1a');
    ctx.lineWidth = 12 * u; ctx.strokeStyle = '#140a08'; ctx.strokeText('PADANES', W / 2, H * 0.2);
    ctx.shadowColor = 'rgba(255,160,60,0.6)'; ctx.shadowBlur = 30 * u; ctx.fillStyle = tg; ctx.fillText('PADANES', W / 2, H * 0.2); ctx.shadowBlur = 0;
    ctx.font = `italic 700 ${36 * u}px Georgia, serif`; ctx.fillStyle = '#9fff6a'; ctx.lineWidth = 6 * u; ctx.strokeText("L'Ultima Maschera", W / 2, H * 0.2 + 84 * u); ctx.fillText("L'Ultima Maschera", W / 2, H * 0.2 + 84 * u);
    ctx.font = `${20 * u}px Georgia, serif`; ctx.fillStyle = '#e8dcc0';
    ctx.fillText('Pegognaga, bassa padana. Il virus è nell\'aria. Il Sindaco ha l\'antidoto. Villa Angeli resiste.', W / 2, H * 0.2 + 134 * u);
    ctx.globalAlpha = 0.6 + Math.sin(t * 3) * 0.4; ctx.font = `bold ${26 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#ffe9a0';
    ctx.fillText(Touch.enabled || matchMedia('(pointer: coarse)').matches ? 'Tocca lo schermo per iniziare' : 'Premi INVIO / SPAZIO o A sul joypad', W / 2, H * 0.62);
    ctx.globalAlpha = 1; ctx.font = `${15 * u}px "Trebuchet MS", sans-serif`; ctx.fillStyle = '#a89880';
    ctx.fillText(`Bèsi in cassaforte: ${SAVE.besi}   ·   Spedizioni: ${SAVE.runs}   ·   Antidoti: ${SAVE.wins}`, W / 2, H * 0.62 + 40 * u);
    this.renderVignette(ctx);
  },
};

// ---------- icone ----------
function drawRewardIcon(ctx, type, x, y, s, t) {
  ctx.save(); ctx.translate(x, y); ctx.scale(s, s);
  const ik = 'i_r_' + type;
  if (SPR.has(ik)) {
    const gl = { boon: 'rgba(255,210,80,0.5)', antidoto: 'rgba(120,255,160,0.45)', boss: 'rgba(255,60,60,0.4)', besi: 'rgba(255,210,80,0.35)', cure: 'rgba(255,170,190,0.35)' }[type];
    if (gl) glowDot(ctx, 0, 0, 44, gl);
    SPR.icon(ctx, ik, 0, 0, type === 'cure' ? 66 : 64, t * 7);
  } else if (type === 'boon') {
    ctx.rotate(t); for (let i = 0; i < 8; i++) { ctx.rotate(TAU / 8); ctx.fillStyle = '#ffd23a'; ctx.fillRect(-4, -24, 8, 10); }
    ctx.rotate(-t * 2);
    ell(ctx, 0, 0, 18, 18, '#ffd23a'); ell(ctx, 0, 0, 9, 9, '#7fffd8');
  } else if (type === 'besi') {
    for (let i = 0; i < 4; i++) ell(ctx, (i % 2) * 8 - 4, 8 - i * 7, 16, 6, '#ffcf2a');
    ctx.fillStyle = '#a87a10'; ctx.font = 'bold 14px Georgia'; ctx.textAlign = 'center'; ctx.fillText('B', 0, -14);
  } else if (type === 'cure') {
    ell(ctx, 0, 4, 26, 12, '#e8e0c0'); // purè
    rr(ctx, -20, -10, 40, 16, 8, '#c8607a'); ctx.fillStyle = '#f0a0b0'; for (let i = 0; i < 4; i++) { ctx.beginPath(); ctx.arc(-12 + i * 8, -3, 2.2, 0, TAU); ctx.fill(); }
  } else if (type === 'boss') {
    ell(ctx, 0, -4, 20, 18, '#e8e0d0'); rr(ctx, -10, 8, 20, 10, 3, '#e8e0d0');
    ctx.fillStyle = '#000'; ctx.beginPath(); ctx.arc(-7, -4, 5, 0, TAU); ctx.arc(7, -4, 5, 0, TAU); ctx.fill();
    ctx.fillStyle = '#ff3a3a'; ctx.beginPath(); ctx.arc(-7, -4, 2, 0, TAU); ctx.arc(7, -4, 2, 0, TAU); ctx.fill();
  } else if (type === 'next') {
    ctx.fillStyle = '#ffe9a0'; ctx.beginPath(); ctx.moveTo(0, -24); ctx.lineTo(20, 0); ctx.lineTo(8, 0); ctx.lineTo(8, 20); ctx.lineTo(-8, 20); ctx.lineTo(-8, 0); ctx.lineTo(-20, 0); ctx.closePath(); ctx.fill(); stroke(ctx, 3);
  } else if (type === 'start') {
    ctx.fillStyle = '#ffe9a0'; ctx.font = '900 18px Georgia'; ctx.textAlign = 'center'; ctx.lineWidth = 4; ctx.strokeStyle = '#000'; ctx.strokeText('PARTI', 0, 6); ctx.fillText('PARTI', 0, 6);
  } else if (type === 'antidoto') {
    rr(ctx, -12, -26, 24, 44, 8, 'rgba(120,255,160,0.9)'); rr(ctx, -8, -34, 16, 10, 3, '#888');
    ctx.fillStyle = '#fff'; ctx.fillRect(-6, -16, 4, 24);
  }
  ctx.restore();
}
function drawPatronIcon(ctx, icon, x, y, r, col) {
  ctx.save(); ctx.translate(x, y);
  glowDot(ctx, 0, 0, r * 1.6, hexA(col, 0.4));
  if (SPR.has('i_pat_' + icon)) { SPR.icon(ctx, 'i_pat_' + icon, 0, 0, r * 2); ctx.restore(); return; }
  ctx.fillStyle = col; ctx.strokeStyle = INK; ctx.lineWidth = 3;
  if (icon === 'heart') { ctx.beginPath(); ctx.moveTo(0, r * 0.7); ctx.bezierCurveTo(-r * 1.2, -r * 0.1, -r * 0.6, -r * 0.9, 0, -r * 0.35); ctx.bezierCurveTo(r * 0.6, -r * 0.9, r * 1.2, -r * 0.1, 0, r * 0.7); ctx.fill(); ctx.stroke(); }
  else if (icon === 'gear') { for (let i = 0; i < 8; i++) { ctx.save(); ctx.rotate(i * TAU / 8); ctx.fillRect(-r * 0.15, -r, r * 0.3, r * 0.4); ctx.restore(); } ctx.beginPath(); ctx.arc(0, 0, r * 0.7, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#1a1220'; ctx.beginPath(); ctx.arc(0, 0, r * 0.28, 0, TAU); ctx.fill(); }
  else if (icon === 'cross') { ctx.fillRect(-r * 0.2, -r * 0.9, r * 0.4, r * 1.8); ctx.fillRect(-r * 0.65, -r * 0.45, r * 1.3, r * 0.4); ctx.strokeRect(-r * 0.2, -r * 0.9, r * 0.4, r * 1.8); }
  else if (icon === 'bottle') { ctx.beginPath(); ctx.roundRect(-r * 0.35, -r * 0.3, r * 0.7, r * 1.1, 6); ctx.fill(); ctx.stroke(); ctx.fillRect(-r * 0.14, -r * 0.9, r * 0.28, r * 0.65); ctx.strokeRect(-r * 0.14, -r * 0.9, r * 0.28, r * 0.65); }
  else if (icon === 'cheese') { ctx.beginPath(); ctx.ellipse(0, r * 0.15, r * 0.9, r * 0.55, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = '#fff0b0'; ctx.beginPath(); ctx.ellipse(0, -r * 0.05, r * 0.9, r * 0.45, 0, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillStyle = 'rgba(140,90,30,0.7)'; ctx.font = `bold ${r * 0.4}px sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('PR', 0, -r * 0.05); }
  else if (icon === 'note') { ctx.beginPath(); ctx.ellipse(-r * 0.25, r * 0.5, r * 0.4, r * 0.3, -0.4, 0, TAU); ctx.fill(); ctx.stroke(); ctx.fillRect(r * 0.08, -r * 0.9, r * 0.2, r * 1.4); ctx.strokeRect(r * 0.08, -r * 0.9, r * 0.2, r * 1.4); ctx.beginPath(); ctx.moveTo(r * 0.28, -r * 0.9); ctx.quadraticCurveTo(r * 0.9, -r * 0.6, r * 0.6, -r * 0.1); ctx.lineWidth = 4; ctx.strokeStyle = col; ctx.stroke(); }
  else if (icon === 'flask') { ctx.beginPath(); ctx.moveTo(-r * 0.2, -r * 0.9); ctx.lineTo(r * 0.2, -r * 0.9); ctx.lineTo(r * 0.2, -r * 0.3); ctx.lineTo(r * 0.75, r * 0.75); ctx.lineTo(-r * 0.75, r * 0.75); ctx.lineTo(-r * 0.2, -r * 0.3); ctx.closePath(); ctx.fill(); ctx.stroke(); }
  ctx.restore();
}

window.addEventListener('load', () => G.init());
