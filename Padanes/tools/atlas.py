"""Texture delle tavole (art/texture_zombi) proiettate sui modelli a parti rigide.

Ogni parte del corpo prende la sua zona della tavola (regioni.json, scritte da tools/tavole.py):
  testa  -> fronte / profilo / retro secondo la normale della faccia
  busto e maniche alte -> busto fronte / retro
  bacino e gambe -> pantaloni fronte / retro
  avambraccio e mano -> braccia (una immagine per lato, o mezza immagine)
  piede -> scarpa vista di lato
La proiezione conserva le proporzioni: l'altezza del gruppo riempie l'altezza della zona, la larghezza
segue in scala, centrata. Lo sfondo della tavola e' gia' riempito col colore del bordo (tools/tavole.py),
cosi' le sbavature prendono il colore del vestito.
Le parti create in modelli diversi (umanoidi, boss) si riconoscono dal perno a cui sono appese.
"""
import bpy, bmesh, json, math, os
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', 'art', 'texture_zombi'))
PX = 1024

# profili disegnati guardando a sinistra (gli altri guardano a destra)
PROF_LEFT = {'ballerini', 'bimbo', 'clown', 'boss_pescatorone', 'boss_sindaco', 'boss_verro', 'boss_liscio_cantante', 'boss_liscio_contrabbassista', 'pescatore', 'scaffalista', 'tuffatore'}
# parti che restano col loro materiale (occhi accesi, oggetti in mano...) anche se appese al corpo
# pantaloni corti e gonne: frazione della gamba (dal fianco alla caviglia) coperta dall'immagine; sotto, pelle nuda
PANTS_LEN = {'bimbo': 0.58, 'nuotatore': 0.34, 'ballerini': 0.5, 'rezdora': 0.68, 'signora': 0.68,
             'boss_cassiera': 0.62, 'ciclista': 0.5}
SKIP = ('Occhio', 'Orbita', 'Bocca', 'Macchia')
# sul corpo prendono la tavola solo le parti con questi materiali (gli oggetti hanno i loro)
BODY = ('Pelle', 'Maglia', 'Calzoni', 'Stivali', 'Ciabatte', 'Tessuto bianco', 'Rifrangente', 'Cravatta', 'Cinturone')
# in testa restano col loro materiale
HEAD_OWN = ('Lente', 'Ponte', 'Riflesso', 'Occhiali', 'Occhialino', 'Naso', 'Elica', 'Perno elica', 'Pompon', 'Fregio', 'Stemma')


def regions(key):
    with open(os.path.join(SRC, 'regioni.json')) as f:
        r = json.load(f)[key]
    B, R = r['boxes'], r['roles']

    def box(v):
        """indice di un riquadro, [x0, y0, x1, y1] in pixel, oppure [indice, fx0, fy0, fx1, fy1] (ritaglio)"""
        if isinstance(v, int):
            return B[v]
        if len(v) == 4:
            return list(v)
        i, fx0, fy0, fx1, fy1 = v
        x0, y0, x1, y1 = B[i]
        return [x0 + fx0 * (x1 - x0), y0 + fy0 * (y1 - y0), x0 + fx1 * (x1 - x0), y0 + fy1 * (y1 - y0)]
    out = {k: box(v) for k, v in R.items() if k != 'arms'}
    arms = [box(v) for v in R['arms']]
    if len(arms) == 1:
        x0, y0, x1, y1 = arms[0]
        if (x1 - x0) > 0.5 * (y1 - y0):  # tutte e due le braccia nello stesso riquadro
            m = (x0 + x1) // 2
            arms = [[x0, y0, m, y1], [m, y0, x1, y1]]
        else:
            arms = [arms[0], arms[0]]
    out['arm_D'], out['arm_S'] = arms[0], arms[1]
    if 'skin' in r:
        out['skin'] = r['skin']
    return out


def material(key):
    name = f'Tavola {key}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = 0.78
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(os.path.join(SRC, 'pronte', key + '.png'), check_existing=True)
    tx.interpolation = 'Linear'
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    m['_glb'] = True      # glb_export non la semplifica
    m['_atlas'] = True    # ne' la rimpicciolisce a 256 px
    return m


def skin_material(key, R):
    """Pelle in tinta unita col colore medio del braccio della tavola (tools/tavole.py lo scrive in regioni.json)."""
    name = f'Pelle tavola {key}'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    srgb = [c / 255 for c in R.get('skin', (150, 160, 130))]
    col = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    m = bpy.data.materials.new(name)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = 0.6
    return m


def _anc(o):
    """Nome del primo perno 'significativo' sopra all'oggetto."""
    p = o.parent
    while p is not None:
        n = p.name
        for tag in ('Testa', 'Collo', 'Mano', 'Gomito', 'Spalla', 'Caviglia', 'Ginocchio', 'Anca', 'Falde', 'Bacino', 'Petto', 'Schiena'):
            if n in (tag, tag + 'S', tag + 'D'):   # solo i perni dello scheletro (non 'Testa spino'...)
                return n
        p = p.parent
    return ''


def group_of(o):
    a = _anc(o)
    if a.startswith(('Testa', 'Collo')):
        return 'head'
    if a.startswith(('Mano', 'Gomito')):
        return 'arm_' + a[-1]
    if a.startswith('Caviglia'):
        return 'shoe'
    if a.startswith(('Ginocchio', 'Anca')):
        return 'pants'
    if o.name.startswith('Gonna'):
        return 'pants'
    if a.startswith('Bacino'):
        return 'pants' if o.name.startswith(('Bacino', 'Cintur')) else 'torso'
    if a.startswith('Spalla'):
        return 'sleeve_' + a[-1]
    if a.startswith(('Petto', 'Schiena', 'Falde')):
        return 'torso'
    return ''


def _world_pts(o):
    M = o.matrix_world
    return [M @ v.co for v in o.data.vertices]


def _bbox(objs):
    pts = [p for o in objs for p in _world_pts(o)]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _fit(box, lo, hi, h_axis):
    """Scala px/m e centri per un gruppo nella zona: l'altezza riempie la zona, la larghezza in scala."""
    x0, y0, x1, y1 = box
    s = (y1 - y0) / max(1e-4, hi.z - lo.z)
    if h_axis is not None:
        w_model = (hi[h_axis] - lo[h_axis]) * s
        if w_model > (x1 - x0):           # gruppo piu' largo della zona: allarga per starci
            s = (x1 - x0) / max(1e-4, hi[h_axis] - lo[h_axis])
    return s


def _uv(px, py):
    return (px / PX, 1.0 - py / PX)


def apply(key, coll, drop_extra=(), keep=(), extra=()):
    """Assegna la tavola di key alle parti del corpo nella collezione."""
    R = regions(key)
    mat = material(key)
    left = key in PROF_LEFT
    for o in [o for o in coll.objects if o.type == 'MESH' and (o.name.startswith(SKIP) or (drop_extra and o.name.startswith(tuple(drop_extra))))]:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    groups = {}
    for o in coll.objects:
        if o.type != 'MESH' or (keep and o.name.startswith(tuple(keep))):
            continue
        g = group_of(o)
        if not g:
            continue
        mname = o.data.materials[0].name if o.data.materials else ''
        if g == 'head':
            if o.name.startswith(HEAD_OWN):
                continue
        elif not (mname.startswith(BODY) or (extra and o.name.startswith(tuple(extra)))):
            continue
        groups.setdefault(g, []).append(o)
    # oggetti che segnano l'ingombro di ogni gruppo (gli altri seguono la stessa proiezione)
    ref = {
        'head': lambda o: True,
        'torso': lambda o: o.name in ('Busto', 'Pancia', 'Giaccone', 'Pancione'),
        'pants': lambda o: o.name.startswith(('Bacino', 'Coscia', 'Stinco', 'Gonna')),
        'shoe': lambda o: True,
        'arm_D': lambda o: True, 'arm_S': lambda o: True,
    }
    done = []
    for g, objs in groups.items():
        refs = [o for o in objs if ref.get(g, lambda o: True)(o)] or objs
        if g in ('arm_D', 'arm_S'):
            refs = [o for o in objs if o.name.startswith(('Avambraccio', 'Mano'))] or objs
        lo, hi = _bbox(refs)
        c = (lo + hi) * 0.5
        hem = None
        gonna = [o for o in objs if o.name.startswith('Gonna')]
        if g == 'pants' and gonna:
            lo, hi = _bbox(gonna + [o for o in objs if o.name.startswith('Bacino')])
            c = (lo + hi) * 0.5
        if g == 'pants' and gonna:
            hem = lo.z
        elif g == 'pants' and key in PANTS_LEN:
            hem = hi.z - PANTS_LEN[key] * (hi.z - lo.z)
            lo = Vector((lo.x, lo.y, hem))
        for o in objs:
            _project(o, g, R, lo, hi, c, left)
            o.data.materials.clear()
            o.data.materials.append(mat)
            if hem is not None:
                o.data.materials.append(skin_material(key, R))
                M = o.matrix_world
                for p in o.data.polygons:
                    p.material_index = 1 if (M @ p.center).z < hem or (gonna and o.name.startswith(('Coscia', 'Stinco'))) else 0
            done.append(o.name)
    return done


def _project(o, g, R, lo, hi, c, left):
    M = o.matrix_world
    N = M.to_3x3().inverted().transposed()
    me = o.data
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = (N @ f.normal).normalized()
        for l in f.loops:
            p = M @ l.vert.co
            l[uvl].uv = _map(g, R, p, n, lo, hi, c, left)
    bm.to_mesh(me); bm.free()


def _map(g, R, p, n, lo, hi, c, left):
    if g == 'head':
        if n.x > 0.55:
            box, h, sign = R['head_f'], 1, 1        # davanti: destra dello schermo = +Y (sinistra del personaggio)
        elif n.x < -0.55:
            box, h, sign = R['head_b'], 1, -1
        else:
            box, h = R['head_p'], 0
            # profilo che guarda a destra: visto dal lato -Y (destro del personaggio) +X va a destra
            sign = 1 if (n.y < 0) != left else -1
        return _planar(box, p, lo, hi, c, h, sign)
    if g in ('torso', 'pants'):
        k = 'torso' if g == 'torso' else 'pants'
        if n.x >= 0:
            return _planar(R[k + '_f'], p, lo, hi, c, 1, 1)
        return _planar(R[k + '_b'], p, lo, hi, c, 1, -1)
    if g.startswith('sleeve_'):
        return _sleeve(g[-1], R, p, n, lo, hi, c)
    if g.startswith('arm_'):
        box = R[g]
        x0, y0, x1, y1 = box
        t = (p.z - lo.z) / max(1e-4, hi.z - lo.z)           # 0 = punta della mano, 1 = gomito
        across = (p.y - c.y) if abs(n.x) >= abs(n.y) else (p.x - c.x) * (1 if n.y > 0 else -1)
        if (x1 - x0) > (y1 - y0):                            # braccio disegnato in orizzontale
            s = (y1 - y0) / max(1e-4, 2.2 * max(hi.y - lo.y, hi.x - lo.x))
            along = x0 + t * (x1 - x0) if g == 'arm_D' else x1 - t * (x1 - x0)
            return _uv(along, (y0 + y1) / 2 + across * s)
        s = (x1 - x0) / max(1e-4, 1.15 * max(hi.y - lo.y, hi.x - lo.x))
        return _uv((x0 + x1) / 2 + across * s * (1 if n.x >= 0 else -1), y1 - t * (y1 - y0))
    if g == 'shoe':
        x0, y0, x1, y1 = R['shoe']
        u = (p.x - lo.x) / max(1e-4, hi.x - lo.x)
        v = (p.z - lo.z) / max(1e-4, hi.z - lo.z)
        return _uv(x0 + u * (x1 - x0), y1 - v * (y1 - y0))
    return (0.0, 0.0)


# manica nel disegno del busto (braccia aperte verso il basso), per il braccio che sta a sinistra
# nell'immagine: spalla (x, y) -> gomito (x, y) in frazioni del riquadro, e larghezza della manica
SLEEVE = (0.27, 0.12, 0.17, 0.5)
SLEEVE_W = 0.13


def _sleeve(side, R, p, n, lo, hi, c):
    """Braccio (spalla-gomito): segue la manica disegnata nel busto fronte (o retro per le facce dietro)."""
    front = n.x >= -0.2
    x0, y0, x1, y1 = R['torso_f'] if front else R['torso_b']
    w, h = x1 - x0, y1 - y0
    sx, sy, ex, ey = SLEEVE
    if (side == 'D') != front:        # braccio destro: a sinistra davanti, a destra di schiena
        sx, ex = 1 - sx, 1 - ex
    t = (hi.z - p.z) / max(1e-4, hi.z - lo.z)
    across = (p.y - c.y) if abs(n.x) >= abs(n.y) else (p.x - c.x) * (1 if n.y > 0 else -1)
    span = max(1e-4, hi.y - lo.y, hi.x - lo.x)
    u = x0 + w * (sx + (ex - sx) * t) + across / span * SLEEVE_W * w * (1 if front else -1)
    v = y0 + h * (sy + (ey - sy) * t)
    return _uv(u, v)


def _planar(box, p, lo, hi, c, h, sign):
    """h = asse orizzontale (1 = y del modello, 0 = x). sign = verso: +1 se +asse va a destra nell'immagine."""
    x0, y0, x1, y1 = box
    s = _fit(box, lo, hi, h)
    cx = (x0 + x1) / 2
    px = cx + (p[h] - c[h]) * s * sign
    py = y1 - (p.z - lo.z) * s
    return _uv(px, py)


# ================================================================== creature e oggetti: regole per parte
# Ogni regola: dict(objs=(prefissi nomi), mode=..., sheet=tavola (facoltativa), frame=oggetto di riferimento,
#   e i riquadri: indice in regioni.json oppure (indice, fx0, fy0, fx1, fy1) per ritagliarne una parte).
# mode:
#   head   f, p, b, left  -> fronte/profilo/retro dalla normale (come la testa degli umanoidi)
#   fb     f, b           -> fronte (normale +X) / retro
#   side   L, R, lh, rh   -> fianchi; lh/rh = True se nell'immagine la testa (+X) guarda a sinistra
#   topbot top, bot, dir  -> dorso / ventre; dir = dove punta la testa nell'immagine: 'L', 'R', 'U'
#   limb   box, dir       -> zampe, code, tentacoli lungo l'asse locale (la punta e' verso -Z locale)
#   planar box, right, up -> proiezione fissa (assi del modello per destra e su dell'immagine)
#   wrap   box, axis      -> fascia cilindrica attorno a un asse (crosta della forma)
#   disc   pos, neg, axis -> facce piatte di un cilindro
#   dome   top, side, bot -> cupola (medusa)
#   cube   faces={'-y': box, '+y': box, 'x': box, 'z': box} -> scatola
from mathutils import Matrix  # noqa: E402

_REG = None


def _boxes(sheet):
    global _REG
    if _REG is None:
        with open(os.path.join(SRC, 'regioni.json')) as f:
            _REG = json.load(f)
    return _REG[sheet]['boxes']


def _box(sheet, spec):
    B = _boxes(sheet)
    if isinstance(spec, int):
        return B[spec]
    if len(spec) == 4:                       # riquadro in pixel
        return list(spec)
    i, fx0, fy0, fx1, fy1 = spec
    x0, y0, x1, y1 = B[i]
    w, h = x1 - x0, y1 - y0
    return [x0 + fx0 * w, y0 + fy0 * h, x0 + fx1 * w, y0 + fy1 * h]


def material_glow(sheet, strength):
    name = f'Tavola {sheet} luce'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = material(sheet).copy()
    m.name = name
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    return m


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def _view(rule, n, sheet):
    """Riquadro, asse destro, asse su (nello spazio della proiezione) per una faccia con normale n."""
    m = rule['mode']
    bx = lambda k: _box(sheet, rule[k])  # noqa: E731
    if m == 'head':
        th = rule.get('fthr', 0.55)
        if n.x > th:
            return bx('f'), Y, Z
        if n.x < -th:
            return bx('b'), -Y, Z
        return bx('p'), (X if (n.y < 0) != rule.get('left', False) else -X), Z
    if m == 'fb':
        return (bx('f'), Y, Z) if n.x >= 0 else (bx('b'), -Y, Z)
    if m == 'side':
        if n.y >= 0:
            return bx('L'), (-X if rule.get('lh', True) else X), Z
        return bx('R' if 'R' in rule else 'L'), (-X if rule.get('rh', rule.get('lh', True)) else X), Z
    if m == 'topbot':
        k = 'top' if n.z >= rule.get('thr', -0.25) else 'bot'
        dr = rule.get('dir', 'L')
        right, up = {'L': (-X, Y), 'R': (X, -Y), 'U': (-Y, X), 'D': (Y, -X)}[dr]
        return bx(k), right, up
    if m == 'planar':
        return bx('box'), rule['right'], rule['up']
    if m == 'dome':
        if n.z > 0.45:
            return bx('top'), Y, X
        if n.z < -0.45:
            return bx('bot'), Y, -X
        return bx('side'), (X if n.y < 0 else -X), Z
    if m == 'cube':
        F = rule['faces']
        a = max(range(3), key=lambda i: abs(n[i]))
        if a == 1:
            return (_box(sheet, F['-y']), X, Z) if n.y < 0 else (_box(sheet, F.get('+y', F['-y'])), -X, Z)
        if a == 0:
            return _box(sheet, F['x']), (Y if n.x > 0 else -Y), Z
        return _box(sheet, F['z']), X, (Y if n.z > 0 else -Y)
    if m == 'box6':
        F = rule['faces']
        a = max(range(3), key=lambda i: abs(n[i]))
        k = ('+' if n[a] >= 0 else '-') + 'xyz'[a]
        AX = {'+x': (Y, Z), '-x': (-Y, Z), '-y': (X, Z), '+y': (-X, Z), '+z': (-Y, X), '-z': (Y, X)}
        return _box(sheet, F.get(k, F.get(k[1]))), AX[k][0], AX[k][1]
    if m == 'disc':
        ax = rule.get('axis', Y)
        if n.dot(ax) >= 0:
            return bx('pos'), X, Z
        return bx('neg'), -X, Z
    raise ValueError(m)


def _fitbox(box, ext_r, ext_u, stretch):
    x0, y0, x1, y1 = box
    sr = (x1 - x0) / max(1e-4, ext_r)
    su = (y1 - y0) / max(1e-4, ext_u)
    if not stretch:
        sr = su = min(sr, su)
    return sr, su


def apply_rules(sheet, coll, rules, drop=()):
    """Assegna la tavola alle parti secondo le regole; drop = prefissi di parti da togliere."""
    for o in [o for o in coll.objects if o.type == 'MESH' and o.name.startswith(tuple(drop))] if drop else []:
        bpy.data.objects.remove(o)
    bpy.context.view_layer.update()
    done = []
    for rule in rules:
        sh = rule.get('sheet', sheet)
        objs = [o for o in coll.objects if o.type == 'MESH' and o.name.startswith(tuple(rule['objs']))]
        if not objs:
            continue
        mat = material_glow(sh, rule['glow']) if rule.get('glow') else material(sh)
        if rule['mode'] == 'limb':
            boxes = rule['box'] if isinstance(rule['box'], list) else [rule['box']] * len(objs)
            for o, b in zip(sorted(objs, key=lambda o: o.name), boxes * (1 + len(objs) // max(1, len(boxes)))):
                _limb(o, _box(sh, b), rule.get('dir', 'D'))
                o.data.materials.clear(); o.data.materials.append(mat); done.append(o.name)
            continue
        fr = bpy.data.objects.get(rule['frame']) if rule.get('frame') else None
        Finv = fr.matrix_world.inverted() if fr else Matrix.Identity(4)
        pts = [Finv @ (o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
        c = sum(pts, Vector()) / len(pts)
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        c = (lo + hi) * 0.5
        for o in objs:
            M = Finv @ o.matrix_world
            N = M.to_3x3().inverted().transposed()
            bm = bmesh.new(); bm.from_mesh(o.data)
            uvl = bm.loops.layers.uv.verify()
            for f in bm.faces:
                n = (N @ f.normal).normalized()
                if rule['mode'] == 'wrap':
                    for l in f.loops:
                        l[uvl].uv = _wrap(_box(sh, rule['box']), M @ l.vert.co, c, lo, hi, rule.get('axis', Y))
                    continue
                if rule['mode'] == 'topbot':
                    fc = M @ f.calc_center_median() - c
                    top = abs(math.atan2(fc.y, fc.z)) <= math.pi / 2
                    box = _box(sh, rule['top' if top else 'bot'])
                    for l in f.loops:
                        l[uvl].uv = _pelt(box, M @ l.vert.co, c, lo, hi, top, rule.get('dir', 'L'))
                    continue
                box, right, up = _view(rule, n, sh)
                ext_r = abs((hi - lo).dot(Vector((abs(right.x), abs(right.y), abs(right.z)))))
                ext_u = abs((hi - lo).dot(Vector((abs(up.x), abs(up.y), abs(up.z)))))
                sr, su = _fitbox(box, ext_r, ext_u, rule.get('stretch', False))
                cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                for l in f.loops:
                    q = M @ l.vert.co - c
                    l[uvl].uv = _uv(cx + q.dot(right) * sr, cy - q.dot(up) * su)
            bm.to_mesh(o.data); bm.free()
            o.data.materials.clear(); o.data.materials.append(mat); done.append(o.name)
    return done


def _pelt(box, p, c, lo, hi, top, dr):
    """Dorso e ventre avvolti attorno all'asse lungo (X): dal centro del dorso ai fianchi e' meta' immagine."""
    x0, y0, x1, y1 = box
    q = p - c
    th = math.atan2(q.y, q.z)                       # 0 in cima, +-pi/2 ai fianchi, +-pi sotto
    if not top:
        th = th - math.copysign(math.pi, th)
    a = max(-0.5, min(0.5, th / math.pi))          # -0.5..0.5 di traverso
    t = (p.x - lo.x) / max(1e-4, hi.x - lo.x)      # 0 = coda, 1 = testa
    w, h = x1 - x0, y1 - y0
    if dr == 'L':
        return _uv(x1 - t * w, (y0 + y1) / 2 + a * h)
    if dr == 'R':
        return _uv(x0 + t * w, (y0 + y1) / 2 - a * h)
    if dr == 'U':
        return _uv((x0 + x1) / 2 + a * w, y1 - t * h)
    return _uv((x0 + x1) / 2 - a * w, y0 + t * h)


def _wrap(box, p, c, lo, hi, axis):
    x0, y0, x1, y1 = box
    q = p - c
    if axis.y:
        ang, t = math.atan2(q.z, q.x), (p.y - lo.y) / max(1e-4, hi.y - lo.y)
    else:
        ang, t = math.atan2(q.y, q.x), (p.z - lo.z) / max(1e-4, hi.z - lo.z)
    u = (ang / math.tau) % 1.0
    # due giri della fascia attorno alla forma: il disegno resta in scala
    u = (u * 2.0) % 1.0
    return _uv(x0 + u * (x1 - x0), y1 - t * (y1 - y0))


def _limb(o, box, dr):
    """Parte allungata lungo il suo asse locale Z: radice in alto, punta (verso -Z) dove dice dr."""
    me = o.data
    vs = [v.co for v in me.vertices]
    zlo, zhi = min(v.z for v in vs), max(v.z for v in vs)
    w = max(max(abs(v.x) for v in vs), max(abs(v.y) for v in vs)) * 2.3
    x0, y0, x1, y1 = box
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            p = l.vert.co
            t = (zhi - p.z) / max(1e-4, zhi - zlo)         # 0 = radice, 1 = punta
            a = (p.y if abs(n.x) >= abs(n.y) else p.x) / w  # -0.5..0.5 di traverso
            if abs(n.x) >= abs(n.y) and n.x < 0:
                a = -a
            if dr in ('D', 'U'):
                px = (x0 + x1) / 2 + a * (x1 - x0)
                py = y0 + (t if dr == 'D' else 1 - t) * (y1 - y0)
            else:
                py = (y0 + y1) / 2 + a * (y1 - y0)
                px = x0 + (t if dr == 'R' else 1 - t) * (x1 - x0)
            l[uvl].uv = _uv(px, py)
    bm.to_mesh(me); bm.free()
