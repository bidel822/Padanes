"""Unisce i fotogrammi renderizzati (art/sprites_tmp/<chiave>/) in fogli WebP per il gioco.

  python tools/pack_sprites.py [chiavi...]
Scrive assets/personaggi/<chiave>.webp e aggiorna assets/personaggi/index.json:
  { chiave: { "fw", "fh": misura fotogramma, "fx", "fy": piedi nel fotogramma, "ppm": pixel per metro,
              "anims": { nome: [riga, fotogrammi] } } }
Tutti i fotogrammi di un personaggio sono ritagliati con lo stesso riquadro, così i piedi restano fermi.
"""
import json, os, sys
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'art', 'sprites_tmp')
DST = os.path.join(ROOT, 'assets', 'personaggi')
PAD = 2


def pack(key):
    folder = os.path.join(SRC, key)
    meta = json.load(open(os.path.join(folder, 'meta.json')))
    frames = {a: [Image.open(os.path.join(folder, f'{a}_{i}.png')).convert('RGBA') for i in range(n)] for a, n in meta['anims'].items()}
    box = None
    for fl in frames.values():
        for im in fl:
            b = im.getbbox()
            if b:
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    x0, y0 = max(0, box[0] - PAD), max(0, box[1] - PAD)
    x1, y1 = box[2] + PAD, box[3] + PAD
    fw, fh = x1 - x0, y1 - y0
    cols = max(meta['anims'].values())
    sheet = Image.new('RGBA', (fw * cols, fh * len(frames)), (0, 0, 0, 0))
    anims = {}
    for row, (a, fl) in enumerate(frames.items()):
        anims[a] = [row, len(fl)]
        for i, im in enumerate(fl):
            sheet.paste(im.crop((x0, y0, x1, y1)), (i * fw, row * fh))
    os.makedirs(DST, exist_ok=True)
    sheet.save(os.path.join(DST, key + '.webp'), 'WEBP', quality=88, method=6)
    return {'fw': fw, 'fh': fh, 'fx': round(meta['feet'][0] - x0, 1), 'fy': round(meta['feet'][1] - y0, 1),
            'ppm': meta['ppm'], 'anims': anims}


def main(keys):
    global DST
    if '--dst' in keys:
        i = keys.index('--dst'); DST = os.path.join(ROOT, keys[i + 1]); keys = keys[:i] + keys[i + 2:]
    idx_path = os.path.join(DST, 'index.json')
    index = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    keys = keys or sorted(k for k in os.listdir(SRC) if os.path.exists(os.path.join(SRC, k, 'meta.json')))
    for k in keys:
        index[k] = pack(k)
        print(k, index[k]['fw'], index[k]['fh'], os.path.getsize(os.path.join(DST, k + '.webp')) // 1024, 'KB')
    json.dump(index, open(idx_path, 'w'), separators=(',', ':'), sort_keys=True)


if __name__ == '__main__':
    main(sys.argv[1:])
