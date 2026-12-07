"""Scarica texture PBR gratuite (CC0) da Poly Haven e ambientCG.

Uso:
  python tools/fetch_textures.py search mattoni brick      # cerca su entrambi i siti
  python tools/fetch_textures.py get polyhaven:brick_wall_001 ambientcg:Bricks076C [--res 1k]

Le texture finiscono in art/textures/<sorgente>_<id>/ con nomi uniformi:
  color.jpg  normal.jpg (OpenGL)  roughness.jpg  ao.jpg  height.jpg  metalness.jpg
Poi tools/build_material_library.py le trasforma in materiali Blender.
"""
import io, json, os, sys, urllib.request, zipfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'art', 'textures')
UA = {'User-Agent': 'padanes-texture-fetch/1.0'}


def http(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def jget(url):
    return json.loads(http(url))


# ---------- Poly Haven ----------
PH_MAPS = {'Diffuse': 'color', 'nor_gl': 'normal', 'Rough': 'roughness', 'AO': 'ao',
           'Displacement': 'height', 'Metal': 'metalness'}


def ph_search(words):
    d = jget('https://api.polyhaven.com/assets?t=textures')
    out = []
    for k, a in d.items():
        hay = ' '.join([k, a.get('name', '')] + a.get('tags', []) + a.get('categories', [])).lower()
        if all(w.lower() in hay for w in words):
            out.append((a.get('download_count', 0), 'polyhaven:' + k, a.get('name', '')))
    return sorted(out, reverse=True)


def ph_get(aid, res):
    files = jget('https://api.polyhaven.com/files/' + aid)
    dest = os.path.join(ROOT, 'polyhaven_' + aid)
    os.makedirs(dest, exist_ok=True)
    total = 0
    if 'Diffuse' not in files:  # alcune texture hanno varianti di colore (col_1, col_2...)
        cols = sorted(k for k in files if k.startswith('col_'))
        if cols:
            files['Diffuse'] = files[cols[0]]
    for key, name in PH_MAPS.items():
        f = files.get(key, {}).get(res, {}).get('jpg') or files.get(key, {}).get(res, {}).get('png')
        if not f:
            continue
        ext = os.path.splitext(f['url'])[1]
        data = http(f['url'])
        open(os.path.join(dest, name + ext), 'wb').write(data)
        total += len(data)
    return dest, total


# ---------- ambientCG ----------
ACG_MAPS = {'_Color': 'color', '_NormalGL': 'normal', '_Roughness': 'roughness',
            '_AmbientOcclusion': 'ao', '_Displacement': 'height', '_Metalness': 'metalness'}


def acg_search(words):
    q = urllib.parse.quote(' '.join(words))
    d = jget(f'https://ambientcg.com/api/v2/full_json?q={q}&type=Material&sort=Popular&limit=30')
    return [(a.get('downloadCount', 0), 'ambientcg:' + a['assetId'], ', '.join(a.get('tags', [])[:5]))
            for a in d.get('foundAssets', [])]


def acg_get(aid, res):
    url = f'https://ambientcg.com/get?file={aid}_{res.upper()}-JPG.zip'
    blob = http(url)
    dest = os.path.join(ROOT, 'ambientcg_' + aid)
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for n in z.namelist():
            base, ext = os.path.splitext(os.path.basename(n))
            for suf, name in ACG_MAPS.items():
                if base.endswith(suf) and ext.lower() in ('.jpg', '.png'):
                    open(os.path.join(dest, name + ext.lower()), 'wb').write(z.read(n))
    return dest, len(blob)


def main(argv):
    import urllib.parse  # noqa: F401  (usato da acg_search)
    if not argv or argv[0] not in ('search', 'get'):
        print(__doc__); return 1
    if argv[0] == 'search':
        for src in (ph_search, acg_search):
            for n, ident, label in src(argv[1:])[:8]:
                print(f'{ident:40s} {n:>8}  {label}')
        return 0
    res = '1k'
    ids = []
    it = iter(argv[1:])
    for a in it:
        if a == '--res':
            res = next(it).lower()
        else:
            ids.append(a)
    for ident in ids:
        src, aid = ident.split(':', 1)
        dest, size = (ph_get if src == 'polyhaven' else acg_get)(aid, res)
        maps = sorted(os.listdir(dest))
        print(f'OK {ident} -> {os.path.relpath(dest)}  {size/1e6:.1f} MB  {maps}')
    return 0


if __name__ == '__main__':
    import urllib.parse
    sys.exit(main(sys.argv[1:]))
