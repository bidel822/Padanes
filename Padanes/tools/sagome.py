"""Sagome dei disegni delle tavole (art/texture_zombi/<tavola>.jpg) riga per riga.

Per ogni riquadro (testa fronte/profilo/retro, busto, pantaloni) separa il disegno dallo sfondo e scrive in
art/texture_zombi/sagome.json, per ogni riga y, i tratti [x0, x1] coperti dal disegno (solo la parte piu' grande,
cosi' toppe e scritte vicine restano fuori). umanoidi.py costruisce da qui teste, busti e gambe con le stesse
proporzioni dei disegni, e la proiezione della tavola ci combacia sopra.

  python tools/sagome.py [tavola...]     (--debug salva le maschere in art/texture_zombi/sagome/)
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_zombi'))
IN = SRC
if '--personaggi' in sys.argv:      # tavole disegnate dei vivi (originali in art/texture_personaggi/originali)
    SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_personaggi'))
    IN = os.path.join(SRC, 'originali')
ROLES = ('head_f', 'head_p', 'head_b', 'torso_f', 'torso_b', 'pants_f', 'pants_b', 'corpo_s', 'corpo_d', 'zampe_a', 'zampe_p', 'coda', 'casco_f', 'casco_p', 'casco_b')
# tavole senza ruoli in regioni.json (creature): riquadri per indice
EXTRA = {'cane': {'head_f': 0, 'head_p': 1, 'head_b': 2, 'corpo_s': 3, 'corpo_d': 4, 'zampe_a': 5, 'zampe_p': 6, 'coda': 7}}


def _box(B, v):
    if isinstance(v, int):
        return B[v]
    if len(v) == 4:
        return list(v)
    i, fx0, fy0, fx1, fy1 = v
    x0, y0, x1, y1 = B[i]
    return [x0 + fx0 * (x1 - x0), y0 + fy0 * (y1 - y0), x0 + fx1 * (x1 - x0), y0 + fy1 * (y1 - y0)]


def mask(img, box, pad=6):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    H, W = img.shape[:2]
    X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
    a = img[Y0:Y1, X0:X1].astype(float)
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((a - bg) ** 2).sum(-1))
    thr = 16 if bg.mean() < 60 else 24
    m = dist > thr
    m = ndimage.binary_closing(m, iterations=2)
    m = ndimage.binary_fill_holes(m)
    m = ndimage.binary_opening(m, iterations=1)
    lab, n = ndimage.label(m)
    if n == 0:
        return m, (X0, Y0)
    sizes = ndimage.sum(m, lab, range(1, n + 1))
    m = lab == (1 + int(np.argmax(sizes)))
    m = ndimage.binary_fill_holes(m)
    return m, (X0, Y0)


def rows(m, off):
    out = []
    for yy in range(m.shape[0]):
        r = m[yy]
        if not r.any():
            continue
        d = np.diff(np.concatenate([[0], r.astype(int), [0]]))
        st, en = np.where(d == 1)[0], np.where(d == -1)[0] - 1
        out.append([int(yy + off[1]), [[int(a + off[0]), int(b + off[0])] for a, b in zip(st, en) if b - a >= 2]])
    return [r for r in out if r[1]]


def run(keys, debug=False):
    with open(os.path.join(SRC, 'regioni.json'), encoding='utf-8') as f:
        REG = json.load(f)
    path = os.path.join(SRC, 'sagome.json')
    out = json.load(open(path, encoding='utf-8')) if os.path.exists(path) else {}
    for key in keys:
        r = REG[key]
        roles = r.get('roles') or EXTRA.get(key, {})
        img = np.asarray(Image.open(os.path.join(IN, key + '.jpg')).convert('RGB'))
        out[key] = {}
        for role in ROLES:
            if role not in roles:
                continue
            box = _box(r['boxes'], roles[role])
            m, off = mask(img, box)
            out[key][role] = {'box': box, 'rows': rows(m, off)}
            if debug:
                os.makedirs(os.path.join(SRC, 'sagome'), exist_ok=True)
                Image.fromarray((m * 255).astype(np.uint8)).save(os.path.join(SRC, 'sagome', f'{key}_{role}.png'))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(out, f)
    return {k: {ro: len(v['rows']) for ro, v in out[k].items()} for k in keys}


if __name__ == '__main__':
    a = sys.argv[1:]
    print(json.dumps(run([k for k in a if not k.startswith('--')], debug='--debug' in a)))
