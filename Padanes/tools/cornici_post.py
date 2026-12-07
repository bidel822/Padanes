"""Converte i render di tools/cornici.py in webp: art/cornici_tmp/<zona>.png -> assets/cornici/<zona>.webp
e la striscia sud <zona>_fronte.png (da y di schermo 860 in giù) -> assets/cornici/<zona>_fronte.webp.

  python tools/cornici_post.py [zona...]
"""
import os, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(HERE, '..', 'art', 'cornici_tmp')
DST = os.path.join(HERE, '..', 'assets', 'cornici')
YA, S, FV = -340, 0.8, 860

os.makedirs(DST, exist_ok=True)
keys = sys.argv[1:] or sorted(f[:-4] for f in os.listdir(TMP) if f.endswith('.png') and not f.endswith('_fronte.png'))
for k in keys:
    base = Image.open(os.path.join(TMP, k + '.png')).convert('RGBA')
    base.save(os.path.join(DST, k + '.webp'), 'WEBP', quality=80, method=6, alpha_quality=70)
    fr = Image.open(os.path.join(TMP, k + '_fronte.png')).convert('RGBA')
    fr = fr.crop((0, round((FV - YA) * S), fr.width, fr.height))
    fr.save(os.path.join(DST, k + '_fronte.webp'), 'WEBP', quality=80, method=6, alpha_quality=70)
    print(k, base.size, fr.size, os.path.getsize(os.path.join(DST, k + '.webp')) // 1024, 'KB +',
          os.path.getsize(os.path.join(DST, k + '_fronte.webp')) // 1024, 'KB')
