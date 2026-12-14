"""Tavole texture degli zombi (art/texture_zombi/*.jpg) -> texture pronte per i modelli 3D.

  python tools/tavole.py [chiavi...] [--overlay]

Per ogni tavola:
  - lo sfondo grigio (la parte collegata al bordo) e le scritte piccole diventano "vuoto";
  - il vuoto si riempie col colore del pezzo dipinto piu vicino, cosi una proiezione che sbava
    di qualche pixel prende il bordo del vestito e non il grigio;
  - i pezzi (testa, busto, pantaloni...) diventano rettangoli in art/texture_zombi/regioni.json.
Le texture finiscono in art/texture_zombi/pronte/<chiave>.png (1024 px).
--overlay salva art/texture_zombi/overlay/<chiave>.png con i rettangoli numerati, per assegnare i ruoli.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_zombi'))
OUT = os.path.join(SRC, 'pronte')
OVL = os.path.join(SRC, 'overlay')
REG = os.path.join(SRC, 'regioni.json')
IN = SRC
if '--personaggi' in sys.argv:      # tavole disegnate dei vivi: art/texture_personaggi/originali/<chiave>.jpg
    SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_personaggi'))
    IN, OUT, OVL, REG = os.path.join(SRC, 'originali'), os.path.join(SRC, 'pronte'), os.path.join(SRC, 'overlay'), os.path.join(SRC, 'regioni.json')


def background(a):
    """Maschera dello sfondo: pixel grigi vicini al colore del bordo, collegati al bordo."""
    h, w, _ = a.shape
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    # lo sfondo puo' sfumare un po': confronto col grigio locale (mediana larga) oltre che col bordo
    f = a.astype(np.float32)
    sat = f.max(axis=2) - f.min(axis=2)
    bg_col = np.median(border, axis=0)
    near = np.abs(f - bg_col).max(axis=2) < 26
    loc = ndi.median_filter(f.mean(axis=2), size=31)
    flat = (np.abs(f.mean(axis=2) - loc) < 10) & (sat < 16)
    cand = (near | flat) & (sat < 22)
    lab, n = ndi.label(cand)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    return bg


# tavole con lo sfondo scuro (soglia sul colore del bordo): lo sfondo grigio "piatto" non funziona
DARK = {'boss_poliziotto': 9}
FONT = 'C:/Windows/Fonts/arialbd.ttf'
# pezzi che toccano il riquadro di una sagoma (il riccio staccato accanto al contrabbasso)
ALPHA_CUT = {'boss_liscio_contrabbassista': [(704, 668, 762, 792)]}
ALPHA = {'boss_liscio_palco', 'boss_liscio_sassofonista', 'boss_liscio_cantante', 'boss_liscio_contrabbassista'}


def background_dark(a, th):
    f = a.astype(np.float32)
    sat = f.max(axis=2) - f.min(axis=2)
    border = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)])
    cand = (np.abs(f - np.median(border, axis=0)).max(axis=2) < th) & (sat < 10)
    lab, n = ndi.label(cand)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fg = ~np.isin(lab, list(edge))
    fg = ndi.binary_fill_holes(ndi.binary_closing(fg, iterations=8))
    return ~ndi.binary_opening(fg, iterations=2)


def _retext(a, rect, text, mask_fn, size, spacing=0):
    """Cancella (inpaint) i pixel della scritta in rect scelti da mask_fn e scrive text centrato."""
    import cv2
    from PIL import ImageFont
    x0, y0, x1, y1 = rect
    sub = a[y0:y1, x0:x1].astype(np.float32)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    m = mask_fn(sub, xx, yy)
    ink = np.median(sub[m], axis=0) if m.any() else np.array([220, 220, 220])
    full = np.zeros(a.shape[:2], np.uint8)
    full[y0:y1, x0:x1] = ndi.binary_dilation(m, iterations=2) * 255
    a = cv2.inpaint(np.ascontiguousarray(a), full, 5, cv2.INPAINT_TELEA)
    img = Image.fromarray(a)
    dr = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, size)
    bb = dr.multiline_textbbox((0, 0), text, font=font, spacing=spacing, align='center')
    tx = (x0 + x1 - (bb[2] - bb[0])) / 2 - bb[0]
    ty = (y0 + y1 - (bb[3] - bb[1])) / 2 - bb[1]
    dr.multiline_text((tx, ty), text, font=font, fill=tuple(int(v) for v in ink), spacing=spacing, align='center')
    return np.asarray(img)


def fix_text(key, a):
    """Scritte in italiano e scritte tagliate."""
    lum = lambda s: s.mean(axis=2)  # noqa: E731
    if key == 'boss_poliziotto':
        a = _retext(a, (476, 307, 561, 327), 'CAPITANO', lambda s, x, y: lum(s) > 95, 15)
        a = _retext(a, (461, 339, 576, 370), 'POLIZIA', lambda s, x, y: lum(s) > 95, 27)
    elif key == 'vigile':
        # la tracolla bianca taglia la scritta: la si riscrive piu' piccola a sinistra della tracolla
        edge = lambda y: 786.0 - (y - 404) * 0.53  # noqa: E731  bordo sinistro della tracolla (larga ~14 px)
        a = _retext(a, (672, 402, 812, 468), '', lambda s, x, y: (lum(s) > 120) & ((x < edge(y) - 2) | (x > edge(y) + 16)), 10)
        a = _retext(a, (668, 404, 752, 462), 'POLIZIA\nLOCALE', lambda s, x, y: np.zeros(x.shape, bool), 21, spacing=4)
    return a


def items(fg):
    """Pezzi: componenti del primo piano, senza le lettere delle didascalie, uniti se vicinissimi."""
    lab, n = ndi.label(fg)
    sl = ndi.find_objects(lab)
    keep = np.zeros(n + 1, bool)
    for i, s in enumerate(sl, start=1):
        hh, ww = s[0].stop - s[0].start, s[1].stop - s[1].start
        area = (lab[s] == i).sum()
        keep[i] = area > 700 and hh > 22 and ww > 14
    clean = keep[lab]
    grown = ndi.binary_dilation(clean, iterations=5)
    lab2, n2 = ndi.label(grown)
    boxes = []
    for s in ndi.find_objects(lab2):
        y0, y1, x0, x1 = s[0].start, s[0].stop, s[1].start, s[1].stop
        sub = clean[y0:y1, x0:x1]
        ys, xs = np.nonzero(sub)
        if len(ys) < 600:
            continue
        boxes.append([int(x0 + xs.min()), int(y0 + ys.min()), int(x0 + xs.max() + 1), int(y0 + ys.max() + 1)])
    boxes.sort(key=lambda b: (round(b[1] / 120), b[0]))
    return clean, boxes


def pad(a, fg):
    """Il vuoto prende il colore del pixel dipinto piu' vicino, preso un po' dentro al bordo
    (cosi' il contorno scuro e le ombre grigie dei disegni non si allungano sul vuoto)."""
    core = ndi.binary_erosion(fg, iterations=4)
    core |= fg & ~ndi.binary_dilation(core, iterations=6)   # pezzi sottili: tienili interi
    idx = ndi.distance_transform_edt(~core, return_distances=False, return_indices=True)
    out = a[idx[0], idx[1]]
    return np.where(core[..., None], a, out)


def process(key, overlay=False):
    img = Image.open(os.path.join(IN, key + '.jpg')).convert('RGB')
    if img.size != (1024, 1024):
        img = img.resize((1024, 1024), Image.LANCZOS)
    a = fix_text(key, np.asarray(img))
    bg = background_dark(a, DARK[key]) if key in DARK else background(a)
    fg, boxes = items(~bg)
    os.makedirs(OUT, exist_ok=True)
    padded = pad(a, fg)
    Image.fromarray(padded).save(os.path.join(OUT, key + '.png'))
    if key in ALPHA:   # versione ritagliata (alfa) per le sagome piatte: archi, tende, strumenti
        al = ndi.gaussian_filter(ndi.binary_dilation(fg, iterations=1).astype(np.float32), 0.7)
        for x0, y0, x1, y1 in ALPHA_CUT.get(key, ()):
            al[y0:y1, x0:x1] = 0
        rgba = np.dstack([padded, (np.clip(al, 0, 1) * 255).astype(np.uint8)])
        Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, key + '_a.png'))
    if overlay:
        os.makedirs(OVL, exist_ok=True)
        o = Image.fromarray(np.where(fg[..., None], a, (a * 0.35).astype(np.uint8)))
        dr = ImageDraw.Draw(o)
        for i, b in enumerate(boxes):
            dr.rectangle(b, outline=(255, 40, 40), width=3)
            dr.rectangle([b[0], b[1], b[0] + 52, b[1] + 40], fill=(255, 40, 40))
            dr.text((b[0] + 4, b[1] + 2), str(i), fill=(255, 255, 255), font_size=36)
        o.save(os.path.join(OVL, key + '.png'))
    return boxes


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    keys = args or sorted(os.path.splitext(f)[0] for f in os.listdir(SRC) if f.endswith('.jpg'))
    reg = json.load(open(REG)) if os.path.exists(REG) else {}
    for k in keys:
        b = process(k, '--overlay' in sys.argv)
        reg.setdefault(k, {})['boxes'] = b
        R = reg[k].get('roles', {})
        if 'arms' in R:
            # colore della pelle: mediana di una striscia al centro del primo braccio
            x0, y0, x1, y1 = b[R['arms'][0]]
            if len(R['arms']) == 1 and (x1 - x0) > 0.5 * (y1 - y0):
                x1 = (x0 + x1) // 2
            a = np.asarray(Image.open(os.path.join(OUT, k + '.png')).convert('RGB'))
            cx = (x0 + x1) // 2; w = max(3, (x1 - x0) // 8)
            patch = a[y0 + (y1 - y0) * 4 // 10: y0 + (y1 - y0) * 7 // 10, cx - w: cx + w].reshape(-1, 3)
            reg[k]['skin'] = [int(v) for v in np.median(patch, axis=0)]
        print(k, len(b))
    with open(REG, 'w') as f:
        json.dump(reg, f, indent=1)
