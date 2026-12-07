// ============================================================
// Personaggi, mostri e oggetti renderizzati in Blender (tools/umanoidi.py, tools/creature.py, ...)
// assets/personaggi/<chiave>.webp + index.json. Se un foglio manca resta la grafica disegnata via codice.
// ============================================================
const ASSET_VER = '20261219';
const SPR = {
  idx: {}, img: {}, white: {},
  K: 35, // unità di gioco per metro (giocatore alto ~1,75 m = ~62 unità)
  async load(base = 'assets/personaggi/') {
    let idx;
    try { idx = await (await fetch(base + 'index.json?v=' + ASSET_VER)).json(); } catch (e) { return; }
    for (const k in idx) {
      const im = new Image();
      im.onload = () => { this.idx[k] = idx[k]; this.img[k] = im; };
      im.src = base + k + '.webp?v=' + ASSET_VER;
    }
  },
  has(k) { return !!this.img[k]; },
  // silhouette bianca per il lampo quando si viene colpiti (creata una volta sola)
  whiteOf(k) {
    if (this.white[k]) return this.white[k];
    const im = this.img[k], c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
    const x = c.getContext('2d'); x.drawImage(im, 0, 0); x.globalCompositeOperation = 'source-in'; x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height);
    return (this.white[k] = c);
  },
  // sagoma tinta di un colore (scie della schivata), creata una volta per chiave e colore
  tintOf(k, col) {
    const id = k + col;
    if (this.white[id]) return this.white[id];
    const im = this.img[k], c = document.createElement('canvas'); c.width = im.width; c.height = im.height;
    const x = c.getContext('2d'); x.drawImage(im, 0, 0); x.globalCompositeOperation = 'source-atop'; x.globalAlpha = 0.75; x.fillStyle = col; x.fillRect(0, 0, c.width, c.height);
    return (this.white[id] = c);
  },
  // disegna il fotogramma f dell'animazione anim con i piedi in (x, y); size = moltiplicatore sulla scala reale
  draw(ctx, k, anim, f, x, y, size = 1, flip = false, flash = false, sq = 0, tint = null) {
    const m = this.idx[k], a = m.anims[anim] || m.anims[Object.keys(m.anims)[0]];
    const n = a[1], i = ((Math.floor(f) % n) + n) % n;
    const s = (this.K / m.ppm) * size;
    ctx.save();
    ctx.translate(x, y);
    if (sq) ctx.scale(1 + sq, 1 - sq);
    ctx.scale(flip ? -s : s, s);
    ctx.drawImage(tint ? this.tintOf(k, tint) : flash ? this.whiteOf(k) : this.img[k], i * m.fw, a[0] * m.fh, m.fw, m.fh, -m.fx, -m.fy, m.fw, m.fh);
    ctx.restore();
  },
  // icona (potenziamenti, benefattori, ricompense): fotogramma f centrato in (x, y), lato maggiore = s
  icon(ctx, k, x, y, s, f = 0) {
    const m = this.idx[k], a = m.anims.idle || m.anims[Object.keys(m.anims)[0]];
    const i = ((Math.floor(f) % a[1]) + a[1]) % a[1], sc = s / Math.max(m.fw, m.fh);
    ctx.drawImage(this.img[k], i * m.fw, a[0] * m.fh, m.fw, m.fh, x - m.fw * sc / 2, y - m.fh * sc / 2, m.fw * sc, m.fh * sc);
  },
};
SPR.load();
SPR.load('assets/oggetti/');
SPR.load('assets/icone/');
SPR.load('assets/armi/');

// piastrelle di pavimento renderizzate in Blender (tools/pavimenti.py): usate da paintFloor come motivi ripetuti
const FLOORS = {};
Promise.all(['asfalto', 'marciapiede', 'prato', 'erba', 'piastrelle_caseificio', 'parquet', 'fango', 'ciottoli', 'terrazzo',
  'piastrelle_piscina', 'marmo_chiaro', 'marmo_scuro', 'ghiaia'].map(n => new Promise(ok => {
  const im = new Image(); im.onload = () => { FLOORS[n] = im; ok(); }; im.onerror = ok; im.src = 'assets/pavimenti/' + n + '.webp?v=' + ASSET_VER;
}))).then(() => {
  // la stanza già costruita prima del caricamento viene ridipinta con le texture
  if (typeof G !== 'undefined' && G.room && G.room.floor) {
    const R = G.room, A = R.floorArgs || [R.kind === 'hub' ? 'villa' : R.zone.floor, 0, null]; R.floor = paintFloor(A[0], ROOM_W, ROOM_H, R.seed, A[1], A[2]);
  }
});
