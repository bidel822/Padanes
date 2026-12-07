// ============================================================
// Effetti a fogli di sprite (generati con pixelfx, MIT)
// assets/fx/<nome>.png + assets/fx/fx.json (fps, fotogrammi, misure, pivot)
// Se un file manca, FXS.play non fa niente: restano gli effetti procedurali.
// ============================================================
const FXS = {
  defs: {}, ready: false,
  // modo: 'arc' ruota il centro dell'effetto verso la mira attorno al pivot (fendenti),
  //       'dir' ruota attorno alla riga centrale (affondi, vampate, scintille),
  //       'ground' non ruota, pivot ai piedi (esplosioni, schizzi, cure).
  modes: {
    slash_badile: 'arc', cleave_badile: 'arc', reap_falce: 'arc', spin_falce: 'ground',
    thrust_forcone: 'dir', hit: 'dir', crit: 'dir', impact: 'dir', muzzle: 'dir', muzzle_big: 'dir',
    zap: 'ground', explosion: 'ground', acid: 'ground', poof: 'ground', heal: 'ground', besi: 'ground', splash: 'ground',
  },
  async load(base = 'assets/fx/') {
    let man;
    try { man = await (await fetch(base + 'fx.json')).json(); } catch (e) { console.warn('FXS: manifest mancante', e); return; }
    await Promise.all(Object.entries(man).map(([name, d]) => new Promise(res => {
      const img = new Image();
      img.onload = () => { d.img = img; d.mode = this.modes[name] || 'ground'; this.analyse(d); this.defs[name] = d; res(); };
      img.onerror = () => { console.warn('FXS: manca', name); res(); };
      img.src = base + name + '.png';
    })));
    this.ready = true;
  },
  // baricentro dei pixel visibili su tutti i fotogrammi: serve a orientare l'effetto
  analyse(d) {
    const c = document.createElement('canvas'); c.width = d.img.width; c.height = d.img.height;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(d.img, 0, 0);
    let data; try { data = x.getImageData(0, 0, c.width, c.height).data; } catch (e) { d.cx = d.px + d.w * 0.25; d.cy = d.py - d.h * 0.3; return; }
    let sx = 0, sy = 0, sw = 0, ext = 0;
    for (let i = 0; i < d.n; i++) {
      const ox = (i % d.cols) * d.w, oy = Math.floor(i / d.cols) * d.h;
      for (let yy = 0; yy < d.h; yy += 2) for (let xx = 0; xx < d.w; xx += 2) {
        const a = data[((oy + yy) * c.width + ox + xx) * 4 + 3];
        if (a > 40) { sx += xx * a; sy += yy * a; sw += a; }
        if (a > 140) ext = Math.max(ext, Math.hypot(xx - d.px, yy - d.py));
      }
    }
    d.cx = sw ? sx / sw : d.px; d.cy = sw ? sy / sw : d.py;
    d.base = Math.atan2(d.cy - d.py, d.cx - d.px); d.ext = ext || d.w / 2;
  },
  // o: { ang, scale, flip, speed, add, follow, oy (altezza da terra), alpha, life }
  play(name, x, y, o = {}) {
    const d = this.defs[name]; if (!d) return null;
    const speed = o.speed || 1;
    return FX.add({
      type: 'sheet', sheet: d, x, y, vx: o.vx || 0, vy: o.vy || 0, drag: o.drag ?? 0,
      life: d.n / (d.fps * speed), speed, ang: o.ang || 0, scale: o.scale || 1, flip: o.flip ? -1 : 1,
      add: o.add ?? false, follow: o.follow || null, oy: o.oy || 0, alpha: o.alpha ?? 1, size: 0,
    });
  },
  drawPart(ctx, p) {
    const d = p.sheet;
    const f = Math.min(d.n - 1, Math.floor((p.max - p.life) * d.fps * p.speed));
    const sx = (f % d.cols) * d.w, sy = Math.floor(f / d.cols) * d.h;
    let x = p.x, y = p.y;
    if (p.follow) { x = p.follow.x; y = p.follow.y; }
    ctx.save();
    ctx.globalAlpha = p.alpha;
    ctx.imageSmoothingEnabled = false;
    ctx.translate(x, y - p.oy);
    const s = p.scale;
    if (d.mode === 'ground') {
      ctx.scale(s * (p.flip < 0 ? -1 : 1), s);
      ctx.drawImage(d.img, sx, sy, d.w, d.h, -d.px, -d.py, d.w, d.h);
    } else if (d.mode === 'dir') {
      ctx.rotate(p.ang);
      ctx.scale(s, s * (Math.cos(p.ang) < 0 ? -1 : 1) * p.flip);
      ctx.drawImage(d.img, sx, sy, d.w, d.h, -d.px, -d.cy, d.w, d.h);
    } else {
      // arc: la mira punta al baricentro; flip ribalta il verso del fendente
      ctx.rotate(p.ang);
      ctx.scale(s, s * p.flip);
      ctx.rotate(-d.base);
      ctx.drawImage(d.img, sx, sy, d.w, d.h, -d.px, -d.py, d.w, d.h);
    }
    ctx.restore();
  },
  // portata (in pixel del foglio): distanza massima dei pixel pieni dal pivot, per scalare sulle armi
  reach(name) { const d = this.defs[name]; return d ? d.ext : 1; },
};
FXS.load();
