"""Regola la luminosità/tinta delle piastrelle di pavimento (art/pavimenti_tmp) sui colori di base del gioco
e le salva in assets/pavimenti/<nome>.webp. La variazione della texture resta, la media diventa il colore target."""
import os
from PIL import Image, ImageStat

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC, DST = os.path.join(ROOT, 'art', 'pavimenti_tmp'), os.path.join(ROOT, 'assets', 'pavimenti')
TARGET = {
    'asfalto': '#3c3e46', 'marciapiede': '#6e6862', 'prato': '#33502a', 'erba': '#2a4622', 'piastrelle_caseificio': '#9c9686',
    'parquet': '#7a5030', 'fango': '#433220', 'ciottoli': '#6e5048', 'terrazzo': '#aeb2b8', 'piastrelle_piscina': '#bcdcec',
    'marmo_chiaro': '#d8ccb4', 'marmo_scuro': '#5a2a24', 'ghiaia': '#8a7e6a',
}
os.makedirs(DST, exist_ok=True)
for name, hexc in TARGET.items():
    im = Image.open(os.path.join(SRC, name + '.png')).convert('RGB')
    mean = ImageStat.Stat(im).mean
    tgt = [int(hexc[i:i + 2], 16) for i in (1, 3, 5)]
    bands = [b.point(lambda v, g=t / max(1.0, m): min(255, int(v * g))) for b, t, m in zip(im.split(), tgt, mean)]
    out = Image.merge('RGB', bands)
    out.save(os.path.join(DST, name + '.webp'), 'WEBP', quality=86, method=6)
    print(name, out.size, os.path.getsize(os.path.join(DST, name + '.webp')) // 1024, 'KB')
