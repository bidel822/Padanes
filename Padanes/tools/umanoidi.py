"""Umanoidi di Padanes in Blender: giocatori, sopravvissuti del rifugio e zombi.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/umanoidi.py -- [chiavi...] [--preview]
Senza chiavi renderizza tutto. Fotogrammi in art/sprites_tmp/<chiave>/<anim>_<n>.png,
poi tools/pack_sprites.py crea assets/personaggi/<chiave>.webp + index.json.
--preview  salva art/umanoidi_<chiave>.blend e un render grande art/anteprime/<chiave>.png

Ogni personaggio è un manichino a parti rigide appese a perni (niente armature):
le pose si impostano da Python, fotogramma per fotogramma. Guarda verso +X; la camera è a sud, 35° dall'alto.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import casolare as K  # noqa: E402

ART = K.ART
OUT = os.path.join(ART, 'sprites_tmp')
PX, ORTHO, ELEV = 176, 2.5, math.radians(35)
d = math.radians


def lin(hexcol):
    h = hexcol.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


# ------------------------------------------------------------------ elenco personaggi
MASK = {'idle': 8, 'run': 8, 'dash': 4, 'down': 4}
ZOMB = {'walk': 8, 'windup': 2, 'strike': 2}
SPECS = {
    'giocatore1': dict(kind='mask', coat='#c8502a', scarf='#ffd23a', lens='#7fffd8', anims=MASK),
    'giocatore2': dict(kind='mask', coat='#2a7a9a', scarf='#ff5fa8', lens='#ffb84a', anims=MASK),
}
for i, (c, s) in enumerate([('#8a4a6a', '#ff6b8b'), ('#4a5a6a', '#ff9a2a'), ('#222230', '#f4f4f4'), ('#e8e8e8', '#8cff8a'),
                            ('#6a2a3a', '#c03a6a'), ('#f4f4ec', '#ffd86a'), ('#b02a8a', '#ff6ad0')], start=1):
    SPECS[f'npc{i}'] = dict(kind='mask', coat=c, scarf=s, lens='#99ffee', anims={'idle': 8})
SPECS['npc8'] = dict(kind='mask', coat='#5a6a3a', scarf='#d8a040', lens='#99ffee', anims={'idle': 8})  # Ivano
# a viso scoperto in Villa Angeli; in --glb giocatori e sopravvissuti li costruisce tools/personaggi_vivi.py
for _n in (1, 2):
    SPECS[f'giocatore{_n}_sicuro'] = dict(SPECS[f'giocatore{_n}'])
# zombi: stessi campi di "look" in js/data.js
ZLOOKS = {
    'ciabattone': dict(skin='#8fa77a', shirt='#c98fbf', pants='#6a5c7a', extra='slippers', custom='misura', sheet='ciabattone'),
    'postino': dict(skin='#97a983', shirt='#4a6aa8', pants='#2e3a5a', hat='cap', capColor='#2e3a5a', extra='bag', custom='postino'),
    'muratore': dict(skin='#8ea07a', shirt='#ff8a1e', pants='#4a4a3a', hat='helmet', extra='vest', big=True),
    'bimbo': dict(skin='#9ab884', shirt='#ffd23a', pants='#3a7ad0', hat='cap', capColor='#c8b090', small=True),
    'pescatore': dict(skin='#869c78', shirt='#5a7a4a', pants='#3a4a3a', hat='bucket', extra='rod', ortho=4.0),
    'commesso': dict(skin='#8aa07c', shirt='#e03a3a', pants='#2a2a3a', hat='cap', capColor='#e8e0c8', extra='apron', big=True),
    'scaffalista': dict(skin='#94a57e', shirt='#ffffff', pants='#5a5a6a', hat='cap', capColor='#e03a3a'),
    'nuotatore': dict(skin='#86a88a', shirt=None, pants='#2a60c0', hat='swimcap'),
    'tuffatore': dict(skin='#7fa38a', shirt=None, pants='#d02a2a', hat='goggles'),
    'impiegato': dict(skin='#8f9f80', shirt='#d8d8c8', pants='#3a3a4a', extra='tie'),
    'vigile': dict(skin='#8b9c7c', shirt='#1a2a4a', pants='#1a2a4a', hat='vigile', extra='belt', big=True),
    'giardiniere': dict(skin='#8fa37c', shirt='#3a7a3a', pants='#5a4a3a', hat='bucket', extra='strimmer', custom='misura', sheet='giardiniere'),
    'signora': dict(skin='#93a483', shirt='#8a5a8a', pants='#4a3a4a', extra='trolley', skirt=0.62),
    'clown': dict(skin='#b4c8a0', shirt='#ff3a6a', pants='#3a7aff', hat='clown', extra='ruff'),
    'cacciatore': dict(skin='#869c78', shirt='#ff7a1a', pants='#4a4a2a', hat='cap', capColor='#5a6a3a', gun='rifle'),
    'macellaio': dict(skin='#8aa07c', shirt='#e8e8e8', pants='#3a3a4a', hat='swimcap', extra='apron', gun='cleaver', big=True),
    'garzone': dict(skin='#8fa47e', shirt='#f4f4ec', pants='#e8e8e0', hat='swimcap', extra='apron'),
    'ballerini': dict(skin='#94a884', shirt='#d02a6a', pants='#2a2a3a', skirt=0.42),
    'rezdora': dict(skin='#93a483', shirt='#4a6a9a', pants='#3a3a4a', hat='headscarf', extra='apron', skirt=0.62),
    'fisarmonica': dict(skin='#8a9e7c', shirt='#1a1a2a', pants='#1a1a2a', extra='accordion'),
    'ubriaco': dict(skin='#a0a07c', shirt='#7a2a3a', pants='#3a3a2a', gun='bottle'),
}
# tavola texture di ogni zombi (art/texture_zombi/<nome>.jpg) quando il nome e' diverso, e ritocchi
TAVOLE = {'fisarmonica': 'fisarmonicista'}
ATLAS_OPTS = {
    'fisarmonica': dict(keep=('Tastiera',)),
    'clown': dict(drop_extra=('Cono', 'Pompon')),
    'commesso': dict(extra=('Grembiule',)),
    'garzone': dict(extra=('Grembiule',)),
    'rezdora': dict(extra=('Grembiule',)),
    'macellaio': dict(extra=('Grembiule',)),
}
# zombi rifatti su misura dalle sagome della tavola (vedi su_misura): maniche, calzature e regole delle calzature
MISURA = {
    'ciabattone': dict(sleeve='elbow', feet='slipper', waist=0.36, hem=0.8, rules=[
        dict(objs=(f'Ciabatta{s}', f'CiabattaTomaia{s}'), mode='box6', stretch=True,
             faces={'z': [7, 0, 1, 1, 0], 'y': [11, 0, 0, 1, 1], 'x': [11, 0, 0.2, 0.12, 0.9]}) for s in 'SD']),
    'giardiniere': dict(sleeve='elbow', feet='welly', glove=True, hem=0.93, strimmer=True, drop=('Cappello', 'Tesa', 'Asta', 'Testina'), rules=[
        dict(objs=(f'Stivale{s}', f'StivaleGambale{s}'), mode='side', L=20, R=20, lh=True, rh=True) for s in 'SD']),
}
for k, v in ZLOOKS.items():
    SPECS[k] = dict(kind='zombie', anims=ZOMB, **v)


# ------------------------------------------------------------------ materiali
MATS = {}


def plain(name, col, rough=0.6, metal=0.0, emit=None, strength=0.0, sss=0.0):
    if name in MATS:
        return MATS[name]
    m, nt, out = K.new_mat(name)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.3, 0.12, 0.08)
        b.inputs['Subsurface Scale'].default_value = 0.02
    if emit:
        b.inputs['Emission Color'].default_value = (*emit, 1)
        b.inputs['Emission Strength'].default_value = strength
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    MATS[name] = m
    return m


def cloth(name, folder, tile, tint):
    key = f'{name}|{tint}'
    if key not in MATS:
        MATS[key] = K.mat_simple(name, folder, tile, tint=tint)
    return MATS[key]


def mats_for(spec):
    M = {
        'leather': cloth('Cuoio', 'polyhaven_brown_leather', 0.4, (0.55, 0.45, 0.4)),
        'boots': cloth('Stivali', 'polyhaven_brown_leather', 0.4, (0.22, 0.2, 0.2)),
        'metal': plain('Metallo filtro', (0.12, 0.14, 0.10), rough=0.38, metal=0.85),
        'dark': plain('Scuro', (0.02, 0.015, 0.02), rough=0.7),
        'white': cloth('Tessuto bianco', 'polyhaven_rough_linen', 0.3, (1.6, 1.6, 1.55)),
    }
    if spec['kind'] == 'mask':
        coat = lin(spec['coat'])
        M['coat'] = cloth('Cappotto', 'polyhaven_rough_linen', 0.35, tuple(min(1.6, c * 2.0 + 0.02) for c in coat))
        M['coat_dark'] = cloth('Cappuccio', 'polyhaven_rough_linen', 0.35, tuple(min(1.2, c * 1.2 + 0.01) for c in coat))
        M['scarf'] = cloth('Sciarpa', 'polyhaven_knitted_fleece', 0.25, tuple(min(1.6, c * 1.5) for c in lin(spec['scarf'])))
        M['pants'] = cloth('Pantaloni', 'polyhaven_denmin_fabric_02', 0.3, (0.5, 0.5, 0.58))
        M['rubber'] = cloth('Gomma', 'ambientcg_Rubber004', 0.3, (0.55, 0.55, 0.6))
        M['lens'] = plain(f'Lenti {spec["lens"]}', (0.02, 0.02, 0.02), rough=0.05, emit=lin(spec['lens']), strength=8.0)
        M['pack'] = cloth('Zaino', 'polyhaven_rough_linen', 0.35, (0.36, 0.33, 0.2))
    else:
        M['skin'] = plain(f'Pelle {spec["skin"]}', lin(spec['skin']), rough=0.55, sss=0.15)
        M['shirt'] = cloth('Maglia', 'polyhaven_rough_linen', 0.3, tuple(min(1.6, c * 1.8 + 0.01) for c in lin(spec['shirt']))) if spec.get('shirt') else M['skin']
        M['pants'] = cloth('Calzoni', 'polyhaven_denmin_fabric_02', 0.3, tuple(min(1.6, c * 2.2 + 0.01) for c in lin(spec['pants'])))
        M['eye'] = plain('Occhi zombi', (0.05, 0.04, 0), emit=lin('#ffe14a'), strength=10.0)
        M['mouth'] = plain('Bocca', (0.05, 0.01, 0.015), rough=0.4)
        M['rot'] = plain('Marcio', (0.08, 0.14, 0.04), rough=0.8)
    return M


# ------------------------------------------------------------------ primitive (perni + parti)
COLL = None
PIV = {}
ROD = [False]  # il personaggio corrente ha la canna da pesca
STRIM = [False]  # ... o il decespugliatore


def pivot(name, parent=None, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None)
    COLL.objects.link(e)
    e.parent = parent; e.location = loc; e.rotation_mode = 'XYZ'
    PIV[name] = e
    return e


def finish(name, bm, mat, parent, loc, rot, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = smooth
    K.box_uv(me)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    COLL.objects.link(ob)
    ob.parent = parent; ob.location = loc; ob.rotation_euler = rot
    return ob


def ellipsoid(name, r, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), segs=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(8, segs // 2), radius=1.0)
    bmesh.ops.scale(bm, vec=r, verts=bm.verts)
    return finish(name, bm, mat, parent, loc, rot)


def loft(name, secs, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), n=18):
    """Superficie da anelli ellittici: secs = [(z, rx, ry, cx), ...] dal basso all'alto, chiusa."""
    bm = bmesh.new()
    rings = []
    for z, rx, ry, cx in secs:
        rings.append([bm.verts.new((cx + rx * math.cos(2 * math.pi * i / n), ry * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, parent, loc, rot)


def tube(name, r1, r2, length, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), down=True, sx=1.0, sy=1.0):
    z0, z1 = (0, -length) if down else (0, length)
    return loft(name, [(min(z0, z1), (r2 if down else r1) * sx, (r2 if down else r1) * sy, 0),
                       (max(z0, z1), (r1 if down else r2) * sx, (r1 if down else r2) * sy, 0)], mat, parent, loc, rot, n=16)


def rbox(name, size, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.015):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bevel, min(size) * 0.45), segments=2, affect='EDGES', profile=0.5)
    return finish(name, bm, mat, parent, loc, rot, smooth=False)


def torus(name, R, r, mat, parent, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    bm = bmesh.new()
    S, T = 20, 8
    vs = [[bm.verts.new((((R + r * math.cos(2 * math.pi * j / T)) * math.cos(2 * math.pi * i / S)) * sc[0],
                         ((R + r * math.cos(2 * math.pi * j / T)) * math.sin(2 * math.pi * i / S)) * sc[1],
                         r * math.sin(2 * math.pi * j / T) * sc[2])) for j in range(T)] for i in range(S)]
    for i in range(S):
        for j in range(T):
            bm.faces.new((vs[i][j], vs[(i + 1) % S][j], vs[(i + 1) % S][(j + 1) % T], vs[i][(j + 1) % T]))
    return finish(name, bm, mat, parent, loc, rot)


# ------------------------------------------------------------------ corpo
def build(spec):
    M = mats_for(spec)
    mask = spec['kind'] == 'mask'
    big, small = spec.get('big'), spec.get('small')
    root = pivot('Radice')
    sc = 1.1 if big else 0.72 if small else 1.0
    root.scale = (sc, sc * (1.12 if big else 1.0), sc)
    hips = pivot('Bacino', root, (0, 0, 0.95))
    shirt = M['coat'] if mask else M['shirt']
    bare = not mask and spec.get('shirt') is None
    legs_low = M['skin'] if bare else M['pants']
    for side, sy in (('S', 0.095), ('D', -0.095)):
        hip = pivot(f'Anca{side}', hips, (0, sy, 0))
        tube(f'Coscia{side}', 0.085, 0.064, 0.46, M['pants'], hip)
        knee = pivot(f'Ginocchio{side}', hip, (0, 0, -0.45))
        tube(f'Stinco{side}', 0.062, 0.048, 0.42, legs_low, knee)
        ankle = pivot(f'Caviglia{side}', knee, (0, 0, -0.42))
        if mask:
            tube(f'Gambale{side}', 0.07, 0.064, 0.2, M['boots'], knee, (0, 0, -0.24))
        foot = M['white'] if spec.get('extra') == 'slippers' else (M['skin'] if bare else M['boots'])
        if spec.get('extra') == 'slippers':
            foot = plain('Ciabatte', lin('#ff9ad0'), rough=0.7)
        ellipsoid(f'Piede{side}', (0.13, 0.06, 0.055), foot, ankle, (0.05, 0, -0.025))
    spine = pivot('Schiena', hips, (0, 0, 0.02))
    # busto modellato (vita stretta, petto, spalle)
    loft('Busto', [(-0.04, 0.14, 0.165, 0), (0.1, 0.13, 0.155, 0.005), (0.28, 0.15, 0.19, 0.015), (0.42, 0.13, 0.2, 0), (0.5, 0.07, 0.09, 0)], shirt, spine)
    if mask:
        torus('Cintura', 0.16, 0.022, M['leather'], hips, (0, 0, 0.02), sc=(0.95, 1.08, 1))
        skirt = pivot('Falde', hips, (0, 0, 0.03))
        loft('Falde', [(-0.56, 0.24, 0.23, -0.02), (-0.3, 0.2, 0.2, -0.01), (0.0, 0.16, 0.175, 0)], M['coat'], skirt)
    else:
        pivot('Falde', hips)
        loft('Bacino', [(-0.1, 0.13, 0.15, 0), (0.06, 0.14, 0.165, 0)], M['pants'], hips)
        if spec.get('skirt'):
            # gonna svasata dal fianco all'orlo (frazione della gamba)
            zb = 0.06 - 0.9 * spec['skirt']
            loft('Gonna', [(zb, 0.2 + 0.06 * spec['skirt'], 0.23 + 0.07 * spec['skirt'], 0.01), ((zb + 0.06) / 2, 0.17, 0.2, 0.005), (0.07, 0.145, 0.17, 0)], M['pants'], hips)
    chest = pivot('Petto', spine, (0, 0, 0.42))
    neck = pivot('Collo', chest, (0.015, 0, 0.1))
    head = pivot('Testa', neck, (0, 0, 0.13))
    tail = pivot('CodaSciarpa', chest, (-0.08, 0.02, 0.07))
    if mask:
        rbox('Zaino', (0.15, 0.28, 0.36), M['pack'], chest, (-0.2, 0, -0.12), bevel=0.04)
        tube('Filtro zaino', 0.05, 0.05, 0.15, M['metal'], chest, (-0.22, 0.06, 0.05), down=False)
        for sy in (0.09, -0.09):
            rbox(f'Spallaccio{sy}', (0.035, 0.035, 0.34), M['leather'], chest, (0.02, sy, -0.08), rot=(0, 0.3, 0), bevel=0.01)
        torus('Sciarpa', 0.075, 0.042, M['scarf'], chest, (0.01, 0, 0.07))
        rbox('Coda sciarpa', (0.05, 0.11, 0.3), M['scarf'], tail, (0, 0, -0.14), bevel=0.02)
        # cappuccio e maschera antigas a pieno viso
        ellipsoid('Cappuccio', (0.13, 0.125, 0.14), M['coat_dark'], head, (-0.03, 0, 0.02))
        loft('Maschera', [(-0.11, 0.05, 0.06, 0.075), (-0.06, 0.085, 0.095, 0.06), (0.03, 0.09, 0.105, 0.05), (0.1, 0.06, 0.08, 0.03)], M['rubber'], head)
        for sy in (0.048, -0.048):
            tube(f'Ghiera{sy}', 0.04, 0.04, 0.03, M['metal'], head, (0.125, sy, 0.025), rot=(0, d(90), 0), down=False)
            tube(f'Lente{sy}', 0.031, 0.031, 0.035, M['lens'], head, (0.127, sy, 0.025), rot=(0, d(90), 0), down=False)
        tube('Filtro maschera', 0.05, 0.046, 0.09, M['metal'], head, (0.13, 0, -0.07), rot=(0, d(118), 0), down=False)
        tube('Bocchettone', 0.03, 0.03, 0.03, M['dark'], head, (0.2, 0, -0.105), rot=(0, d(118), 0), down=False)
    else:
        tube('Collo', 0.05, 0.05, 0.12, M['skin'], neck, (0, 0, 0.0), down=False)
        ellipsoid('Testa', (0.1, 0.095, 0.115), M['skin'], head, (0.01, 0, 0.01))
        ellipsoid('Mascella', (0.07, 0.07, 0.05), M['skin'], head, (0.04, 0, -0.07))
        for sy in (0.036, -0.036):
            ellipsoid(f'Orbita{sy}', (0.025, 0.028, 0.022), M['mouth'], head, (0.085, sy, 0.025))
            ellipsoid(f'Occhio{sy}', (0.016, 0.017, 0.016), M['eye'], head, (0.098, sy, 0.025))
        ellipsoid('Bocca', (0.02, 0.04, 0.012), M['mouth'], head, (0.1, 0, -0.065))
        ellipsoid('Macchia', (0.04, 0.03, 0.03), M['rot'], spine, (0.12, -0.05, 0.25))
    # braccia
    for side, sy in (('S', 0.2), ('D', -0.2)):
        sh = pivot(f'Spalla{side}', chest, (0.0, sy, 0.0))
        sleeve = M['coat'] if mask else (M['skin'] if bare else M['shirt'])
        ellipsoid(f'Deltoide{side}', (0.07, 0.065, 0.07), sleeve, sh)
        tube(f'Braccio{side}', 0.058, 0.05, 0.3, sleeve, sh)
        el = pivot(f'Gomito{side}', sh, (0, 0, -0.29))
        fore = M['coat'] if mask else (M['skin'] if bare or spec.get('extra') in ('vest',) else M['skin'])
        tube(f'Avambraccio{side}', 0.05 if mask else 0.044, 0.044 if mask else 0.036, 0.26, fore, el)
        if mask:
            tube(f'Polsino{side}', 0.052, 0.052, 0.05, M['coat_dark'], el, (0, 0, -0.21))
        hand = pivot(f'Mano{side}', el, (0, 0, -0.29))
        ellipsoid(f'Mano{side}', (0.05, 0.04, 0.065), M['leather'] if mask else M['skin'], hand, (0.01, 0, 0))
    if not mask:
        accessories(spec, M)
    if spec.get('custom') == 'postino':
        postino_rifai(M)
    elif spec.get('custom') == 'misura':
        su_misura(M, spec['sheet'], MISURA[spec['sheet']])
    return M


# ------------------------------------------------------------------ cappelli e oggetti degli zombi
def accessories(spec, M):
    H, Ch, Hp = PIV['Testa'], PIV['Petto'], PIV['Bacino']
    hat, extra, gun = spec.get('hat'), spec.get('extra'), spec.get('gun')
    P = lambda n, c, **kw: plain(n, lin(c), **kw)  # noqa: E731
    cap = lin(spec.get('capColor', '#333355'))
    if hat == 'curlers':
        for i in range(5):
            tube(f'Bigodino{i}', 0.022, 0.022, 0.1, P('Bigodini', '#ff8acb', rough=0.4), H, (-0.06 + i * 0.03, -0.05, 0.11 - abs(i - 2) * 0.012), rot=(d(90), 0, 0), down=False)
    elif hat == 'cap':
        m = plain(f'Berretto {spec["capColor"]}', cap, rough=0.7)
        ellipsoid('Berretto', (0.105, 0.1, 0.06), m, H, (0.0, 0, 0.075))
        rbox('Visiera', (0.1, 0.13, 0.012), m, H, (0.1, 0, 0.065), rot=(0, d(-8), 0), bevel=0.005)
    elif hat == 'helmet':
        m = P('Casco giallo', '#ffd21a', rough=0.35)
        ellipsoid('Casco', (0.12, 0.115, 0.08), m, H, (0, 0, 0.07))
        torus('Tesa casco', 0.12, 0.014, m, H, (0.01, 0, 0.055), sc=(1.05, 1, 1))
    elif hat == 'propeller':
        ellipsoid('Cappellino', (0.1, 0.095, 0.06), P('Rosso elica', '#ff3a3a', rough=0.5), H, (0, 0, 0.08))
        tube('Perno elica', 0.008, 0.008, 0.05, P('Grigio', '#888888'), H, (0, 0, 0.13), down=False)
        rbox('Elica', (0.04, 0.22, 0.008), P('Blu elica', '#3aa0ff', rough=0.4), H, (0, 0, 0.18), rot=(0, 0, d(20)), bevel=0.003)
    elif hat == 'bucket':
        m = P('Cappello pesca', '#6a7a4a', rough=0.8)
        tube('Cappello', 0.095, 0.1, 0.08, m, H, (0, 0, 0.06), down=False)
        tube('Tesa', 0.16, 0.16, 0.012, m, H, (0, 0, 0.055), down=False)
    elif hat in ('swimcap', 'goggles'):
        m = P('Cuffia', '#ffffff' if hat == 'swimcap' else '#1a1a1a', rough=0.3)
        ellipsoid('Cuffia', (0.108, 0.103, 0.1), m, H, (0.0, 0, 0.035))
        if hat == 'goggles':
            for sy in (0.035, -0.035):
                tube(f'Occhialino{sy}', 0.025, 0.025, 0.02, P('Lente occhialini', '#3ad0ff', rough=0.05, emit=lin('#3ad0ff'), strength=1.5), H, (0.1, sy, 0.025), rot=(0, d(90), 0), down=False)
    elif hat == 'headscarf':
        m = P('Foulard', '#c03a5a', rough=0.7)
        ellipsoid('Foulard', (0.112, 0.108, 0.105), m, H, (-0.01, 0, 0.035))
        ellipsoid('Nodo', (0.03, 0.03, 0.03), m, H, (0.02, 0, -0.1))
    elif hat == 'clown':
        hair = P('Capelli clown', '#ff3a2a', rough=0.9)
        for sy in (0.09, -0.09):
            ellipsoid(f'Ciuffo{sy}', (0.06, 0.05, 0.06), hair, H, (-0.02, sy, 0.03))
        ellipsoid('Naso', (0.03, 0.03, 0.03), P('Naso rosso', '#ff1a1a', rough=0.3), H, (0.11, 0, -0.01))
        tube('Cono', 0.07, 0.005, 0.2, P('Cappello clown', '#3ac0ff', rough=0.5), H, (0, 0, 0.08), down=False)
        ellipsoid('Pompon', (0.025, 0.025, 0.025), P('Pompon', '#ffe14a'), H, (0, 0, 0.29))
    elif hat == 'chef':
        tube('Cappello cuoco', 0.09, 0.095, 0.12, M['white'], H, (0, 0, 0.06), down=False)
        ellipsoid('Sbuffo', (0.115, 0.115, 0.07), M['white'], H, (0, 0, 0.2))
    elif hat == 'vigile':
        tube('Elmetto vigile', 0.1, 0.105, 0.09, M['white'], H, (0, 0, 0.06), down=False)
        rbox('Visiera vigile', (0.09, 0.13, 0.01), M['dark'], H, (0.1, 0, 0.065), bevel=0.004)
        ellipsoid('Stemma', (0.01, 0.02, 0.02), P('Oro', '#ffd54a', metal=0.9, rough=0.3), H, (0.105, 0, 0.11))
    if extra == 'bag':
        rbox('Borsa', (0.12, 0.08, 0.16), M['leather'], Hp, (0.0, -0.2, 0.0), bevel=0.02)
        rbox('Tracolla', (0.025, 0.02, 0.6), M['leather'], Ch, (0.02, -0.03, -0.12), rot=(d(28), 0, 0), bevel=0.005)
    elif extra == 'vest':
        y = P('Rifrangente', '#ffe93a', rough=0.3, emit=lin('#ffe93a'), strength=0.3)
        for z in (0.12, 0.25):
            torus(f'Banda{z}', 0.15, 0.012, y, PIV['Schiena'], (0.005, 0, z), sc=(1.0, 1.2, 1))
    elif extra == 'apron':
        rbox('Grembiule', (0.025, 0.28, 0.6), M['white'], PIV['Schiena'], (0.145, 0, 0.12), bevel=0.01)
    elif extra == 'tie':
        rbox('Cravatta', (0.012, 0.05, 0.28), P('Cravatta', '#a02030', rough=0.4), Ch, (0.15, 0, -0.12), bevel=0.004)
    elif extra == 'belt':
        w = P('Cinturone', '#f2f2f2', rough=0.3)
        torus('Cinturone', 0.155, 0.02, w, Hp, (0, 0, 0.05), sc=(0.98, 1.1, 1))
        rbox('Bandoliera', (0.02, 0.05, 0.55), w, Ch, (0.13, 0, -0.15), rot=(d(35), 0, 0), bevel=0.005)
    elif extra == 'floaties':
        f = P('Braccioli', '#ff9a2a', rough=0.25)
        for s in ('S', 'D'):
            torus(f'Bracciolo{s}', 0.06, 0.035, f, PIV[f'Spalla{s}'], (0, 0, -0.14))
    elif extra == 'rod':
        # canna da pesca lunga e chiara: impugnatura di sughero, mulinello, filo e galleggiante
        g = pivot('Canna', PIV['ManoD'], (0.0, 0, -0.02))
        tube('Sughero', 0.034, 0.03, 0.32, P('Sughero', '#b8864a', rough=0.8), g, (-0.12, 0, 0), rot=(0, d(90), 0), down=False)
        tube('Fusto canna', 0.03, 0.012, 1.3, P('Vetroresina', '#f0e6c0', rough=0.3), g, (0.2, 0, 0), rot=(0, d(90), 0), down=False)
        for k, x in enumerate((0.5, 0.85, 1.2)):
            tube(f'Anello{k}', 0.03, 0.026, 0.04, P('Fascia rossa', '#d82a2a'), g, (x, 0, 0), rot=(0, d(90), 0), down=False)
        tube('Mulinello', 0.05, 0.05, 0.05, P('Mulinello', '#2a2a30', metal=0.6, rough=0.3), g, (0.02, -0.025, -0.06), rot=(d(-90), 0, 0), down=False)
        tip = pivot('PuntaCanna', g, (1.5, 0, 0))
        tube('Filo', 0.006, 0.006, 0.45, P('Filo', '#e8f0ff', rough=0.2), tip, (0, 0, 0), down=True)
        ellipsoid('Galleggiante', (0.055, 0.055, 0.075), P('Galleggiante rosso', '#ff2a2a', rough=0.3), tip, (0, 0, -0.5))
        ellipsoid('GalleggianteB', (0.045, 0.045, 0.04), P('Galleggiante bianco', '#ffffff', rough=0.3), tip, (0, 0, -0.43))
        ROD[0] = True
    elif extra == 'strimmer':
        o = P('Decespugliatore', '#ff8a1a', rough=0.4)
        tube('Asta', 0.015, 0.015, 0.9, o, PIV['ManoD'], (0.0, 0, 0), rot=(0, d(-120), 0))
        tube('Testina', 0.07, 0.07, 0.03, M['dark'], PIV['ManoD'], (0.75, 0, -0.45), down=False)
    elif extra == 'trolley':
        b = P('Carrello spesa', '#3a5aa8', rough=0.6)
        rbox('Carrello', (0.2, 0.18, 0.32), b, Hp, (0.42, -0.05, -0.6), bevel=0.03)
        for dx in (-0.06, 0.06):
            tube(f'Ruota{dx}', 0.045, 0.045, 0.03, M['dark'], Hp, (0.42 + dx, -0.13, -0.79), rot=(d(90), 0, 0), down=False)
        tube('Manico', 0.01, 0.01, 0.45, P('Grigio', '#888888'), Hp, (0.33, -0.08, -0.43), rot=(0, d(25), 0), down=False)
    elif extra == 'ruff':
        torus('Gorgiera', 0.11, 0.035, M['white'], Ch, (0.01, 0, 0.08), sc=(1, 1, 0.8))
    elif extra == 'accordion':
        r = P('Fisarmonica', '#e8e2d4', rough=0.25)
        rbox('Mantice A', (0.08, 0.2, 0.26), r, Ch, (0.24, 0, -0.18), bevel=0.01)
        rbox('Soffietto', (0.12, 0.18, 0.24), P('Soffietto', '#222222'), Ch, (0.33, 0, -0.18), bevel=0.005)
        rbox('Mantice B', (0.08, 0.2, 0.26), r, Ch, (0.42, 0, -0.18), bevel=0.01)
        rbox('Tastiera', (0.02, 0.06, 0.22), M['white'], Ch, (0.2, -0.07, -0.18), bevel=0.003)
    if gun == 'bottle':
        g = P('Vetro bottiglia', '#2a4a2a', rough=0.1)
        tube('Bottiglia', 0.035, 0.035, 0.2, g, PIV['ManoD'], (0.02, 0, 0.0), rot=(0, d(-30), 0), down=False)
        tube('Collo bottiglia', 0.015, 0.015, 0.08, g, PIV['ManoD'], (0.12, 0, 0.17), rot=(0, d(-30), 0), down=False)
    elif gun == 'rifle':
        w = P('Calcio', '#4a2a1a', rough=0.6)
        tube('Fucile', 0.02, 0.02, 0.6, w, PIV['ManoD'], (-0.1, 0, 0.02), rot=(0, d(90), 0), down=False)
        tube('Canne', 0.012, 0.012, 0.5, plain('Acciaio', (0.2, 0.2, 0.22), metal=0.9, rough=0.35), PIV['ManoD'], (0.45, 0, 0.03), rot=(0, d(90), 0), down=False)
    elif gun == 'cleaver':
        tube('Manico mannaia', 0.016, 0.016, 0.12, M['leather'], PIV['ManoD'], (0.02, 0, 0), down=False)
        rbox('Lama', (0.14, 0.01, 0.12), plain('Lama', (0.75, 0.78, 0.8), metal=0.9, rough=0.25), PIV['ManoD'], (0.07, 0, 0.17), bevel=0.003)


# ------------------------------------------------------------------ postino su misura (tavola art/texture_zombi/postino)
# Le misure seguono i disegni della tavola (circa 1,15 mm per pixel): testa con berretto a visiera,
# polo a maniche corte, bermuda cargo al ginocchio, polpacci e braccia nudi, scarpe da ginnastica,
# borsa a tracolla sul fianco destro e una lettera in mano.
def _del(*prefixes):
    for o in [o for o in COLL.objects if o.type == 'MESH' and o.name.startswith(prefixes)]:
        bpy.data.objects.remove(o)


def band(name, pts, w, th, mat, parent):
    """Cinghia piatta lungo una spezzata: pts = [(punto, normale fuori dal corpo), ...] nel perno."""
    bm = bmesh.new()
    P = [Vector(p) for p, _ in pts]
    rings = []
    for i, (p, nrm) in enumerate(zip(P, [Vector(n).normalized() for _, n in pts])):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        o = (nrm - t * nrm.dot(t)).normalized()
        sd = t.cross(o).normalized()
        rings.append([bm.verts.new(p + sd * a * w / 2 + o * b * th / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a, b in zip(rings, rings[1:]):
        for i in range(4):
            bm.faces.new((a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, parent, (0, 0, 0), (0, 0, 0), smooth=False)


def postino_rifai(M):
    _del('Busto', 'Bacino', 'Coscia', 'Stinco', 'Piede', 'Deltoide', 'Braccio', 'Mano', 'Collo', 'Testa', 'Mascella',
         'Orbita', 'Occhio', 'Bocca', 'Macchia', 'Berretto', 'Visiera', 'Borsa', 'Tracolla')
    nudo = plain('Nudo postino', lin('#97a983'), rough=0.6)      # polpacci e braccia: tavola via regole
    scarpa = plain('Scarpe postino', lin('#d8d0c0'), rough=0.7)
    cuoio = plain('Cinghia postino', lin('#7a4a26'), rough=0.6)
    cap = plain('Berretto postino', lin('#2e3a5a'), rough=0.7)
    Hp, Sp, Ch, Nk, H = PIV['Bacino'], PIV['Schiena'], PIV['Petto'], PIV['Collo'], PIV['Testa']
    # polo larga e un po' lunga, colletto
    loft('Busto', [(-0.09, 0.125, 0.185, 0.01), (0.1, 0.12, 0.175, 0.01), (0.3, 0.13, 0.18, 0.02), (0.4, 0.12, 0.2, 0.0),
                   (0.47, 0.09, 0.13, 0.0), (0.51, 0.06, 0.07, 0.01)], M['shirt'], Sp, n=24)
    torus('Colletto', 0.062, 0.017, M['shirt'], Ch, (0.012, 0, 0.088), sc=(1.05, 1.15, 0.8))
    # bermuda: vita e due gambe larghe fin sotto il ginocchio
    loft('Bacino', [(-0.1, 0.135, 0.19, 0), (0.06, 0.135, 0.178, 0)], M['pants'], Hp, n=22)
    for side, k in (('S', 1), ('D', -1)):
        loft(f'Coscia{side}', [(-0.5, 0.093, 0.098, 0.012), (-0.25, 0.1, 0.103, 0.0), (0.0, 0.1, 0.106, 0.0), (0.05, 0.088, 0.094, 0.0)],
             M['pants'], PIV[f'Anca{side}'], n=20)
        loft(f'Polpaccio{side}', [(-0.43, 0.033, 0.033, 0.0), (-0.36, 0.036, 0.036, 0.0), (-0.14, 0.055, 0.05, -0.008),
                                  (-0.03, 0.05, 0.048, 0.0), (0.0, 0.046, 0.046, 0.0)], nudo, PIV[f'Ginocchio{side}'])
        # scarpa da ginnastica (anelli lungo il piede: tacco -> punta)
        loft(f'Scarpa{side}', [(-0.07, 0.028, 0.033, 0.045), (-0.04, 0.045, 0.044, 0.03), (0.03, 0.046, 0.049, 0.028),
                               (0.11, 0.032, 0.048, 0.04), (0.17, 0.023, 0.04, 0.048), (0.195, 0.012, 0.024, 0.055)],
             scarpa, PIV[f'Caviglia{side}'], rot=(0, d(90), 0))
        # manica corta svasata, braccio nudo, mano con dita e pollice
        loft(f'Manica{side}', [(-0.17, 0.072, 0.07, 0.0), (-0.05, 0.076, 0.073, 0.0), (0.02, 0.07, 0.068, 0.0), (0.05, 0.04, 0.04, 0.0)],
             M['shirt'], PIV[f'Spalla{side}'])
        tube(f'Braccio{side}', 0.05, 0.043, 0.3, nudo, PIV[f'Spalla{side}'])
        hand = PIV[f'Mano{side}']
        rbox(f'Mano{side}', (0.07, 0.03, 0.085), M['skin'], hand, (0.005, 0, -0.035), bevel=0.012)
        rbox(f'ManoDita{side}', (0.066, 0.026, 0.07), M['skin'], hand, (0.012, 0, -0.1), rot=(0, d(-12), 0), bevel=0.01)
        ellipsoid(f'ManoPollice{side}', (0.016, 0.013, 0.03), M['skin'], hand, (0.04, 0.014 * k, -0.04), rot=(0, d(-30), 0), segs=10)
    # collo e testa magri, naso, orecchie (misure prese dal fronte e dal profilo della tavola)
    loft('Collo', [(-0.011, 0.05, 0.05, -0.012), (0.06, 0.048, 0.046, -0.01), (0.12, 0.045, 0.045, -0.005)], M['skin'], Nk)
    loft('Testa', [(-0.09, 0.018, 0.022, 0.066), (-0.075, 0.043, 0.035, 0.043), (-0.049, 0.05, 0.056, 0.042), (-0.015, 0.082, 0.066, 0.012),
                   (0.02, 0.084, 0.068, 0.008), (0.045, 0.0835, 0.069, 0.0065), (0.08, 0.078, 0.066, 0.0065), (0.11, 0.065, 0.056, 0.005),
                   (0.135, 0.035, 0.03, 0.005)], M['skin'], H, n=24)
    ellipsoid('TestaNaso', (0.017, 0.014, 0.022), M['skin'], H, (0.095, 0, -0.005), segs=12)
    for sy in (0.069, -0.069):
        ellipsoid(f'TestaOrecchio{sy}', (0.012, 0.012, 0.027), M['skin'], H, (-0.013, sy, 0.006), segs=12)
    # berretto da postino inclinato all'indietro: fascia, cupola che si allarga, visiera calata sugli occhi
    loft('Berretto', [(0.0, 0.088, 0.084, 0.0), (0.016, 0.089, 0.085, 0.0), (0.04, 0.106, 0.096, 0.01), (0.062, 0.104, 0.094, 0.016),
                      (0.07, 0.085, 0.078, 0.018)], cap, H, loc=(0.003, 0, 0.056), rot=(0, d(-17), 0), n=24)
    rbox('Visiera', (0.1, 0.15, 0.008), cap, H, (0.095, 0, 0.06), rot=(0, d(18), 0), bevel=0.004)
    # borsa sul fianco destro, tracolla dalla spalla sinistra (davanti in diagonale, dietro sulla schiena)
    rbox('Borsa', (0.3, 0.08, 0.23), cuoio, Hp, (0.02, -0.255, -0.08), bevel=0.02)
    band('Tracolla', [((0.1, -0.245, -0.4), (0.3, -1, 0)), ((0.095, -0.15, -0.3), (1, -0.6, 0)), ((0.152, 0.0, -0.15), (1, 0, 0)),
                      ((0.1, 0.11, 0.0), (1, 0.3, 0.3)), ((0.05, 0.145, 0.05), (0.4, 0.3, 1)), ((-0.02, 0.15, 0.055), (0, 0.3, 1)),
                      ((-0.095, 0.11, 0.0), (-1, 0.3, 0.3)), ((-0.118, 0.0, -0.15), (-1, 0, 0)), ((-0.07, -0.15, -0.3), (-1, -0.6, 0)),
                      ((-0.07, -0.245, -0.4), (-0.3, -1, 0))], 0.042, 0.008, cuoio, Ch)
    # la lettera da consegnare, stretta tra le dita
    rbox('Lettera', (0.12, 0.005, 0.08), plain('Lettera', lin('#f0e6cc')), PIV['ManoD'], (0.07, 0.0, -0.105), rot=(0, d(-12), 0), bevel=0.002)


def postino_texture():
    import atlas
    atlas.apply('postino', COLL)
    atlas.apply_rules('postino', COLL, [
        # braccia e polpacci nudi: l'avambraccio disegnato (senza la mano)
        dict(objs=('Braccio', 'Polpaccio'), mode='limb', box=[[7, 0.04, 0.02, 0.48, 0.62], [7, 0.52, 0.02, 0.96, 0.62]], dir='D'),
        dict(objs=('Scarpa',), mode='side', L=13, R=13, lh=False, rh=False),
        dict(objs=('Borsa',), mode='box6', stretch=True, faces={'y': [8, 0.04, 0.33, 0.96, 0.99], 'x': [8, 0.02, 0.5, 0.1, 0.95], 'z': [8, 0.1, 0.34, 0.9, 0.42]}),
        dict(objs=('Lettera',), mode='box6', stretch=True, faces={'y': 16, 'x': [16, 0, 0, 0.1, 1], 'z': [16, 0, 0, 1, 0.1]}),
    ])


# ------------------------------------------------------------------ su misura dalle sagome delle tavole
# tools/sagome.py misura riga per riga i disegni (testa fronte/profilo/retro, busto, pantaloni). Qui le stesse
# misure diventano anelli di loft e ogni pezzo ricorda come i suoi punti tornano nei pixel della tavola, cosi'
# la texture combacia per costruzione. Braccia, mani e calzature restano a parti rigide sui perni di sempre:
# le animazioni (e la loro fluidita') non cambiano.
SAG = {}
MAPS = {}   # nome oggetto -> (perno di riferimento o None = Radice, funzione(punto, normale) -> (px, py))


def sagome(sheet):
    if not SAG:
        for d_ in ('texture_zombi', 'texture_personaggi'):      # zombi e tavole disegnate dei vivi
            p_ = os.path.join(ART, d_, 'sagome.json')
            if os.path.exists(p_):
                with open(p_, encoding='utf-8') as f:
                    SAG.update(json.load(f))
    return SAG[sheet]


def _outer(sheet, role):
    import numpy as np
    r = sagome(sheet)[role]['rows']
    return (np.array([q[0] for q in r], float), np.array([q[1][0][0] for q in r], float), np.array([q[1][-1][1] for q in r], float))


def _central(sheet, role):
    import numpy as np
    S = sagome(sheet)[role]
    cx = (S['box'][0] + S['box'][2]) / 2
    A, B = [], []
    for _, runs in S['rows']:
        u = min(runs, key=lambda u: 0 if u[0] <= cx <= u[1] else min(abs(u[0] - cx), abs(u[1] - cx)))
        A.append(u[0]); B.append(u[1])
    return np.array([q[0] for q in S['rows']], float), np.array(A, float), np.array(B, float)


def _liscia(a, w=3):
    """Mediana (toglie ciuffi e sbavature di una riga) poi media mobile corta: le tese dei cappelli restano."""
    import numpy as np
    a = np.asarray(a, float)
    p = np.pad(a, w // 2, mode='edge')
    med = np.median(np.lib.stride_tricks.sliding_window_view(p, w), axis=1)
    p = np.pad(med, 1, mode='edge')
    return (p[:-2] + p[1:-1] + p[2:]) / 3


def loft2(name, secs, mat, parent, n=22):
    """Anelli ellittici (z, rx, ry, cx, cy) dal basso all'alto, chiusi."""
    bm = bmesh.new()
    rings = []
    for z, rx, ry, cx, cy in secs:
        rx, ry = max(rx, 0.003), max(ry, 0.003)
        rings.append([bm.verts.new((cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n), z)) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, parent, (0, 0, 0), (0, 0, 0))


def testa_sagoma(sheet, mat, k=0.0013, left=False, zbot=-0.141, neck_x=-0.012, N=96, no_back=False, views=('head_f', 'head_p', 'head_b'),
                 neck_r=None, neck_ext=0.0, neck_t=(0.62, 0.97)):
    """Testa (con cappello) e collo dalle sagome di fronte e profilo; coordinate nel perno Testa."""
    import numpy as np
    yF, aF, bF = _outer(sheet, views[0]); yP, aP, bP = _outer(sheet, views[1]); yB, aB, bB = _outer(sheet, views[2])
    hF, hP, hB = yF[-1] - yF[0], yP[-1] - yP[0], yB[-1] - yB[0]
    Hh = hF * k; kP, kB = Hh / hP, Hh / hB
    ztop = zbot + Hh
    T = np.linspace(0, 1, N)
    fy, py = yF[0] + T * hF, yP[0] + T * hP
    ry = _liscia((np.interp(fy, yF, bF) - np.interp(fy, yF, aF)) * k / 2)
    pa, pb = _liscia(np.interp(py, yP, aP)), _liscia(np.interp(py, yP, bP))
    sg = -1.0 if left else 1.0
    fr, bk = (pa, pb) if left else (pb, pa)
    idx = np.where((T >= neck_t[0]) & (T <= neck_t[1]))[0]
    tn = int(idx[np.argmin(ry[idx])])           # collo: il punto piu' stretto in basso
    cn = float((pa[tn] + pb[tn]) / 2)
    xf, xb = neck_x + (fr - cn) * kP * sg, neck_x + (bk - cn) * kP * sg
    rx, cx = np.abs(xf - xb) / 2, (xf + xb) / 2
    for i in range(tn, N):                      # niente spalle del disegno sotto il collo
        ry[i] = min(ry[i], ry[tn] * 1.06); rx[i] = min(rx[i], rx[tn] * 1.06); cx[i] = cx[tn]
        if neck_t[1] < 0.9:                     # disegni senza collo sotto: collo dritto fino in fondo
            ry[i], rx[i] = ry[tn], rx[tn]
    z = ztop - T * Hh
    ring = lambda i, dz=0.0: (float(z[i] + dz), float(rx[i]), float(ry[i]), float(cx[i]), 0.0)  # noqa: E731
    loft2('Testa', [ring(i) for i in reversed(range(0, min(N, tn + 5)))], mat, PIV['Testa'], n=28)
    neck = [ring(i, 0.13) for i in reversed(range(max(0, tn - 8), N))]
    if neck_r:      # collo fisso (sotto un casco: la sagoma finisce con la maschera)
        neck = [(q[0], neck_r * 0.95, neck_r, neck_x, 0.0) for q in neck]
    neck = [(neck[0][0] - neck_ext,) + neck[0][1:]] + neck       # dentro il colletto: niente fessure quando il petto si piega
    loft2('Collo', neck, mat, PIV['Collo'], n=18)
    cF, cB = float(np.mean((aF + bF) / 2)), float(np.mean((aB + bB) / 2))
    y0F, y0P, y0B = float(yF[0]), float(yP[0]), float(yB[0])

    def m(p, n):
        if n.x > 0.55:
            return cF + p.y / k, y0F + (ztop - p.z) / k
        if n.x < -0.55 and not no_back:
            return cB - p.y / kB, y0B + (ztop - p.z) / kB
        return cn + (p.x - neck_x) / (kP * sg), y0P + (ztop - p.z) / kP   # (senza retro: la nuca dal profilo)
    MAPS['Testa'] = MAPS['Collo'] = ('Testa', m)


def busto_sagoma(sheet, mat, waist=0.33, ztop=1.49, hem=None, N=64):
    """Busto (e falde di vestaglie e giacche) dalla sagoma centrale del busto: nel riferimento della Radice."""
    import numpy as np
    y, a, b = _central(sheet, 'torso_f')
    h = y[-1] - y[0]
    T = np.linspace(0, 1, N); yy = y[0] + T * h
    A, B = np.interp(yy, y, a), np.interp(yy, y, b)
    w = _liscia(B - A)
    k = waist / float(w[(T >= 0.3) & (T <= 0.75)].min())     # in larghezza: la vita
    kz = (ztop - hem) / h if hem else k                        # in altezza: fino all'orlo voluto (vestaglie, camicie)
    c = float(np.mean((A + B) / 2))
    hw = w * k / 2
    hw = np.where(T < 0.12, np.minimum(hw, 0.215), np.minimum(hw, waist / 2 * 1.35))
    Ht = h * kz
    z = ztop - T * Ht
    rx = np.maximum(hw * 0.66, 0.035)
    up = [(float(z[i] - 0.97), float(rx[i]), float(hw[i]), 0.01, 0.0) for i in reversed(range(N)) if z[i] >= 0.89]
    lo = [(float(z[i] - 0.95), float(rx[i]), float(hw[i]), 0.01, 0.0) for i in reversed(range(N)) if z[i] <= 0.96]
    loft2('Busto', up, mat, PIV['Schiena'], n=26)
    names = ['Busto']
    if len(lo) >= 2:
        loft2('Giaccone', lo, mat, PIV['Falde'], n=26); names.append('Giaccone')
    yb, ab, bb = _central(sheet, 'torso_b')
    kb = Ht / (yb[-1] - yb[0]); kbx = kb * k / kz
    cb = float(np.mean((ab + bb) / 2)); y0, yb0 = float(y[0]), float(yb[0])

    def m(p, n):
        if n.x >= 0:
            return c + p.y / k, y0 + (ztop - p.z) / kz
        return cb - p.y / kbx, yb0 + (ztop - p.z) / kb
    for nm in names:
        MAPS[nm] = (None, m)
    return z[-1]


def gambe_sagoma(sheet, mat, waist_w=0.36, zw=1.02, hem=None):
    """Bacino e gambe (coscia sull'anca, stinco sul ginocchio) dalla sagoma dei pantaloni; restituisce l'orlo."""
    import numpy as np
    rows = sagome(sheet)['pants_f']['rows']
    y0, y1 = rows[0][0], rows[-1][0]
    tops = rows[:max(3, len(rows) // 25)]
    wtop = float(np.mean([r[1][-1][1] - r[1][0][0] for r in tops]))
    k = waist_w / wtop
    c = float(np.mean([(r[1][0][0] + r[1][-1][1]) / 2 for r in tops]))
    kz = (zw - hem) / (y1 - y0) if hem else k       # in altezza: fino all'orlo voluto (pantaloni disegnati tozzi)
    Z = lambda yy: zw - (yy - y0) * kz  # noqa: E731
    crotch = None
    for yy, runs in rows:
        big = [u for u in runs if u[1] - u[0] > wtop * 0.18]
        if yy > y0 + 0.06 * (y1 - y0) and len(big) >= 2:
            crotch = yy; break
    step = max(1, len(rows) // 80)
    hips, legs = [], {'D': [], 'S': []}
    for yy, runs in rows[::step] + [rows[-1]]:
        zz = Z(yy)
        if crotch is None or yy < crotch:
            a, b = runs[0][0], runs[-1][1]
            hw = (b - a) / 2 * k
            hips.append((zz, hw * 0.72, hw, 0.0, ((a + b) / 2 - c) * k))
        else:
            big = sorted(sorted(runs, key=lambda u: u[0] - u[1])[:2])
            if len(big) < 2:
                continue
            for side, (a, b) in zip(('D', 'S'), big):
                hw = (b - a) / 2 * k
                legs[side].append((zz, min(hw * 0.95, 0.12), hw, 0.0, ((a + b) / 2 - c) * k))
    if crotch is not None and hips:
        hips.append((Z(crotch) - 0.03,) + hips[-1][1:])
    loft2('Bacino', [(q[0] - 0.95,) + q[1:] for q in reversed(hips)], mat, PIV['Bacino'], n=24)
    names = ['Bacino']
    for side, sy in (('S', 0.095), ('D', -0.095)):
        L = legs[side]
        if not L:
            continue
        L = [(L[0][0] + 0.08,) + L[0][1:]] + L
        th = [(q[0] - 0.95, q[1], q[2], q[3], q[4] - sy) for q in L if q[0] >= 0.47]
        sh = [(q[0] - 0.50, q[1], q[2], q[3], q[4] - sy) for q in L if q[0] <= 0.53]
        if len(th) >= 2:
            loft2(f'Coscia{side}', list(reversed(th)), mat, PIV[f'Anca{side}'], n=20); names.append(f'Coscia{side}')
        if len(sh) >= 2:
            loft2(f'Stinco{side}', list(reversed(sh)), mat, PIV[f'Ginocchio{side}'], n=20); names.append(f'Stinco{side}')
    rb = sagome(sheet)['pants_b']['rows']
    tb = rb[:max(3, len(rb) // 25)]
    kb = (y1 - y0) * kz / (rb[-1][0] - rb[0][0])
    cb = float(np.mean([(r[1][0][0] + r[1][-1][1]) / 2 for r in tb])); yb0 = rb[0][0]

    def m(p, n):
        if n.x >= 0:
            return c + p.y / k, y0 + (zw - p.z) / kz
        return cb - p.y / (kb * k / kz), yb0 + (zw - p.z) / kb
    for nm in names:
        MAPS[nm] = (None, m)
    return Z(y1)


def braccia_misura(M, sleeve='short', glove=False):
    nudo = plain('Nudo su misura', lin('#97a983'), rough=0.6)
    for side, k in (('S', 1), ('D', -1)):
        sh = PIV[f'Spalla{side}']
        if sleeve == 'short':
            loft(f'Manica{side}', [(-0.17, 0.072, 0.07, 0.0), (-0.05, 0.076, 0.073, 0.0), (0.02, 0.07, 0.068, 0.0), (0.05, 0.04, 0.04, 0.0)], M['shirt'], sh)
            tube(f'Braccio{side}', 0.05, 0.043, 0.3, nudo, sh)
        elif sleeve == 'long':   # manica lunga: il braccio e' tutto stoffa (tavola delle braccia, parte alta)
            tube(f'Braccio{side}', 0.058, 0.05, 0.3, M['shirt'], sh)
        else:   # fino al gomito (vestaglia, maniche arrotolate)
            loft(f'Manica{side}', [(-0.3, 0.056, 0.054, 0.0), (-0.17, 0.064, 0.062, 0.0), (-0.05, 0.075, 0.072, 0.0), (0.02, 0.07, 0.068, 0.0),
                                   (0.05, 0.04, 0.04, 0.0)], M['shirt'], sh)
        hand = PIV[f'Mano{side}']
        g = 1.18 if glove else 1.0
        rbox(f'Mano{side}', (0.07 * g, 0.03 * g, 0.085 * g), M['skin'], hand, (0.005, 0, -0.035), bevel=0.012)
        rbox(f'ManoDita{side}', (0.066 * g, 0.026 * g, 0.07 * g), M['skin'], hand, (0.012, 0, -0.1 * g), rot=(0, d(-12), 0), bevel=0.01)
        ellipsoid(f'ManoPollice{side}', (0.016 * g, 0.013 * g, 0.03 * g), M['skin'], hand, (0.04, 0.014 * k, -0.04), rot=(0, d(-30), 0), segs=10)
        if glove:
            loft(f'ManoPolsino{side}', [(-0.01, 0.052, 0.05, 0.0), (0.06, 0.06, 0.058, 0.0), (0.075, 0.056, 0.054, 0.0)], M['skin'], hand)


def piedi_misura(kind, hem):
    """Calzature sulla caviglia (e gambale sul ginocchio per gli stivali); polpacci nudi se l'orlo resta sopra."""
    m = plain(f'Calzature {kind}', lin('#6a6050'), rough=0.7)
    nudo = plain('Nudo su misura', lin('#97a983'), rough=0.6)
    top = 0.13
    for side in ('S', 'D'):
        ank, knee = PIV[f'Caviglia{side}'], PIV[f'Ginocchio{side}']
        if kind == 'slipper':
            loft(f'Ciabatta{side}', [(-0.075, 0.012, 0.036, 0.062), (-0.03, 0.013, 0.046, 0.062), (0.09, 0.013, 0.052, 0.062),
                                     (0.17, 0.012, 0.042, 0.062), (0.2, 0.008, 0.024, 0.064)], m, ank, rot=(0, d(90), 0))
            loft(f'CiabattaTomaia{side}', [(0.02, 0.022, 0.05, 0.045), (0.1, 0.036, 0.055, 0.035), (0.165, 0.03, 0.047, 0.04),
                                           (0.195, 0.014, 0.028, 0.052)], m, ank, rot=(0, d(90), 0))
            ellipsoid(f'PiedeNudo{side}', (0.11, 0.042, 0.032), nudo, ank, (0.04, 0, -0.035), segs=14)
            top = 0.09
        elif kind in ('welly', 'combat'):
            big = 1.08 if kind == 'combat' else 1.04
            loft(f'Stivale{side}', [(-0.075, 0.032, 0.037 * big, 0.043), (-0.04, 0.05, 0.047 * big, 0.027), (0.03, 0.05, 0.052 * big, 0.026),
                                    (0.12, 0.035, 0.05 * big, 0.04), (0.18, 0.025, 0.042 * big, 0.05), (0.205, 0.013, 0.026 * big, 0.058)],
                 m, ank, rot=(0, d(90), 0))
            top = 0.42 if kind == 'welly' else 0.27
            zt = top - 0.5
            r0 = 0.066 if kind == 'welly' else 0.058
            loft2(f'StivaleGambale{side}', [(-0.39, 0.05, 0.05, -0.012, 0.0), (-0.3, r0 * 0.9, r0 * 0.88, 0.0, 0.0), (zt - 0.01, r0, r0 * 0.97, 0.0, 0.0),
                                            (zt, r0 * 1.04, r0, 0.0, 0.0)], m, knee, n=18)
        else:
            loft(f'Scarpa{side}', [(-0.07, 0.028, 0.033, 0.045), (-0.04, 0.045, 0.044, 0.03), (0.03, 0.046, 0.049, 0.028),
                                   (0.11, 0.032, 0.048, 0.04), (0.17, 0.023, 0.04, 0.048), (0.195, 0.012, 0.024, 0.055)], m, ank, rot=(0, d(90), 0))
        if hem > top + 0.01:
            zt = min(0.0, hem - 0.5 + 0.04)
            R0 = [(-0.43, 0.033, 0.033, 0.0), (-0.36, 0.036, 0.036, 0.0), (-0.14, 0.055, 0.05, -0.008), (-0.03, 0.05, 0.048, 0.0), (0.0, 0.046, 0.046, 0.0)]
            rr = [q for q in R0 if q[0] < zt] + [(zt,) + R0[-1][1:]]
            loft(f'Polpaccio{side}', rr, nudo, knee)
    return top


def decespugliatore():
    """Decespugliatore: motore dietro il fianco destro, asta lunga inclinata verso terra, manubrio a meta' strada,
    testina con protezione davanti a terra. E' appeso al bacino (stabile in ogni posa); le mani lo raggiungono."""
    o = plain('Arancio decespugliatore', lin('#ff7a12'), rough=0.4)
    nero = plain('Nero gomma', lin('#1c1c1c'), rough=0.7)
    acc = plain('Acciaio', (0.2, 0.2, 0.22), metal=0.9, rough=0.35)
    g = pivot('Decespugliatore', PIV['Bacino'], (0.02, -0.2, 0.0))
    tube('Asta decespugliatore', 0.017, 0.015, 1.8, acc, g, (-0.22, 0, 0), rot=(0, d(90), 0), down=False)
    rbox('Motore', (0.2, 0.15, 0.17), o, g, (-0.33, 0, 0.03), bevel=0.03)
    rbox('Serbatoio', (0.12, 0.13, 0.07), plain('Serbatoio', lin('#f0e8d8'), rough=0.3), g, (-0.35, 0, -0.08), bevel=0.02)
    tube('Avviamento', 0.045, 0.045, 0.04, nero, g, (-0.45, 0, 0.03), rot=(0, d(90), 0), down=False)
    tube('Montante manubrio', 0.012, 0.012, 0.14, nero, g, (0.4, 0, 0), down=False)
    tube('Manubrio decespugliatore', 0.014, 0.014, 0.5, nero, g, (0.4, -0.25, 0.14), rot=(d(-90), 0, 0), down=False)
    for sy in (0.21, -0.21):
        tube(f'Manopola{sy}', 0.02, 0.02, 0.09, o, g, (0.4, sy - 0.045, 0.14), rot=(d(-90), 0, 0), down=False)
    tube('Rinvio', 0.03, 0.026, 0.09, acc, g, (1.56, 0, 0), rot=(0, d(90), 0), down=False)
    head = pivot('Testina decespugliatore', g, (1.64, 0, -0.03))
    tube('Testina filo', 0.055, 0.05, 0.045, o, head, (0, 0, -0.02), down=True)
    tube('Filo', 0.2, 0.2, 0.004, plain('Filo nylon', lin('#ffe14a'), rough=0.4), head, (0, 0, -0.05), down=True)
    loft('Protezione', [(-0.005, 0.11, 0.14, -0.06), (0.03, 0.1, 0.13, -0.06)], o, head)
    STRIM[0] = True


def strimmer_pose(anim, i, n, s):
    """Asta radente che oscilla in cammino, alzata nella carica, falciata di lato nel colpo; mani sull'asta e sul manubrio."""
    if anim == 'walk':
        pitch, yaw = 32 - 2 * s, 14 * s
    elif anim == 'windup':
        pitch, yaw = 14 - 6 * i, -38 - 8 * i
    else:
        pitch, yaw = 36, 30 - 70 * i
    PIV['Decespugliatore'].rotation_euler = (0, d(pitch), d(yaw))
    PIV['Testina decespugliatore'].rotation_euler = (0, d(-pitch), 0)       # disco parallelo a terra
    R('SpallaD', x=d(-2), y=d(-24 - 0.3 * yaw), z=d(0)); R('GomitoD', y=d(-12))
    R('SpallaS', x=d(-16), y=d(-36 - 0.2 * yaw), z=d(20)); R('GomitoS', y=d(-22))


def su_misura(M, sheet, cfg):
    MAPS.clear()
    _del('Busto', 'Bacino', 'Coscia', 'Stinco', 'Piede', 'Deltoide', 'Braccio', 'Mano', 'Collo', 'Testa', 'Mascella', 'Orbita', 'Occhio',
         'Bocca', 'Macchia', 'Falde', 'Gonna', *cfg.get('drop', ()))
    testa_sagoma(sheet, M['skin'], k=cfg.get('k_head', 0.0013), left=cfg.get('left', False), no_back=cfg.get('no_back', False),
                 zbot=cfg.get('zbot', -0.141), views=cfg.get('views', ('head_f', 'head_p', 'head_b')),
                 neck_r=cfg.get('neck_r'), neck_ext=cfg.get('neck_ext', 0.0), neck_t=cfg.get('neck_t', (0.62, 0.97)))
    busto_sagoma(sheet, M['shirt'], waist=cfg.get('waist', 0.33), hem=cfg.get('hem'))
    hem = gambe_sagoma(sheet, M['pants'], hem=cfg.get('leg_hem'))
    braccia_misura(M, cfg.get('sleeve', 'short'), cfg.get('glove', False))
    piedi_misura(cfg.get('feet', 'sneaker'), hem)
    if cfg.get('strimmer'):
        decespugliatore()


def su_misura_texture(sheet, cfg):
    import atlas
    atlas.apply(sheet, COLL)
    mat = atlas.material(sheet)
    root = PIV['Radice']
    for o in [o for o in COLL.objects if o.type == 'MESH' and o.name.split('.')[0] in MAPS]:
        ref, fn = MAPS[o.name.split('.')[0]]
        Mx = (PIV[ref] if ref else root).matrix_world.inverted() @ o.matrix_world
        Nx = Mx.to_3x3().inverted().transposed()
        bm = bmesh.new(); bm.from_mesh(o.data)
        uvl = bm.loops.layers.uv.verify()
        for f in bm.faces:
            n = (Nx @ f.normal).normalized()
            f.material_index = 0
            for l in f.loops:
                px, py = fn(Mx @ l.vert.co, n)
                l[uvl].uv = (px / atlas.PX, 1.0 - py / atlas.PX)
        bm.to_mesh(o.data); bm.free()
        o.data.materials.clear(); o.data.materials.append(mat)
    R = atlas.regions(sheet)
    crop = lambda b, f0, f1: [b[0], b[1] + f0 * (b[3] - b[1]), b[2], b[1] + f1 * (b[3] - b[1])]  # noqa: E731
    skin = cfg.get('skin_box') or [crop(R['arm_D'], 0.02, 0.6), crop(R['arm_S'], 0.02, 0.6)]
    objs = ('Braccio', 'Polpaccio', 'Avambraccio') if cfg.get('fore_cloth') else ('Braccio', 'Polpaccio')   # maniche lunghe fino al polso
    rules = [dict(objs=objs, mode='limb', box=skin, dir='D')] + cfg.get('rules', [])
    atlas.apply_rules(sheet, COLL, rules)



# ------------------------------------------------------------------ pose
def R(name, x=0.0, y=0.0, z=0.0):
    if name in PIV:
        PIV[name].rotation_euler = (x, y, z)


def reset():
    for e in PIV.values():
        e.rotation_euler = (0, 0, 0)
    PIV['Bacino'].location = (0, 0, 0.95)


def pose(anim, i, n):
    reset()
    ph = 2 * math.pi * i / max(1, n)
    s, c = math.sin(ph), math.cos(ph)
    B = PIV['Bacino']
    if anim == 'idle':
        B.location.z = 0.95 - 0.006 * (1 - s)
        R('Petto', y=d(2 + 1.5 * s)); R('Testa', y=d(-2 * s))
        for side, k in (('S', 1), ('D', -1)):
            R(f'Spalla{side}', x=d(6 * k), y=d(-6 + 2 * s)); R(f'Gomito{side}', y=d(-22))
            R(f'Anca{side}', x=d(2 * k), y=d(5 * k)); R(f'Ginocchio{side}', y=d(5))
        R('CodaSciarpa', y=d(10 + 4 * s))
    elif anim == 'run':
        B.location.z = 0.93 + 0.035 * abs(c)
        R('Schiena', y=d(12)); R('Testa', y=d(-10))
        for side, k in (('S', 1), ('D', -1)):
            sw = s * k
            R(f'Anca{side}', y=d(-38 * sw))
            back = math.sin(ph + (0 if k > 0 else math.pi) - math.pi / 2)
            R(f'Ginocchio{side}', y=d(15 + 60 * max(0, back)))
            R(f'Caviglia{side}', y=d(-10 * sw))
            R(f'Spalla{side}', x=d(8 * k), y=d(35 * sw)); R(f'Gomito{side}', y=d(-75))
        R('Falde', y=d(8)); R('CodaSciarpa', y=d(55 + 10 * s))
    elif anim == 'dash':
        B.location.z = 0.86
        R('Schiena', y=d(32)); R('Testa', y=d(-26))
        R('AncaS', y=d(-55)); R('GinocchioS', y=d(80)); R('AncaD', y=d(30)); R('GinocchioD', y=d(45))
        for side, k in (('S', 1), ('D', -1)):
            R(f'Spalla{side}', x=d(12 * k), y=d(60 + 5 * s)); R(f'Gomito{side}', y=d(-20))
        R('Falde', y=d(22)); R('CodaSciarpa', y=d(80 + 8 * s))
    elif anim == 'down':
        B.location.z = 0.48
        R('AncaS', y=d(-85)); R('GinocchioS', y=d(100)); R('AncaD', y=d(-30)); R('GinocchioD', y=d(130))
        R('Schiena', y=d(42 + 3 * s)); R('Testa', y=d(30))
        for side, k in (('S', 1), ('D', -1)):
            R(f'Spalla{side}', x=d(10 * k), y=d(-5)); R(f'Gomito{side}', y=d(-15))
    elif anim in ('walk', 'windup', 'strike'):
        # zombi: curvo, braccia protese, passo trascinato
        R('Schiena', y=d(16)); R('Testa', y=d(-6), x=d(8))
        if anim == 'walk':
            # passo strascicato ma ampio: anca che rolla, ginocchio che si piega sulla gamba in volo,
            # piede che striscia, testa che ciondola in ritardo
            B.location.z = 0.93 + 0.035 * abs(c)
            B.rotation_euler = (d(4 * s), 0, d(-6 * s))
            R('Schiena', y=d(18), x=d(-6 * s), z=d(8 * s)); R('Testa', y=d(-8), x=d(8 + 6 * c), z=d(-6 * s))
            for side, k in (('S', 1), ('D', -1)):
                sw = s * k
                back = math.sin(ph + (0 if k > 0 else math.pi) - math.pi / 2)
                R(f'Anca{side}', y=d(-32 * sw), x=d(3 * k))
                R(f'Ginocchio{side}', y=d(10 + 48 * max(0, back)))
                R(f'Caviglia{side}', y=d(-12 * sw + 10 * max(0, back)))
                R(f'Spalla{side}', x=d(8 * k), y=d(-72 + 14 * sw), z=d(-6 * k)); R(f'Gomito{side}', y=d(-18 - 10 * max(0, sw)))
        elif anim == 'windup':
            # carica: busto all'indietro, braccia alzate sopra la testa
            B.location.z = 0.92 - 0.02 * i
            R('Schiena', y=d(-6 - 8 * i)); R('Testa', y=d(-14))
            R('AncaS', y=d(-18)); R('AncaD', y=d(20)); R('GinocchioS', y=d(18)); R('GinocchioD', y=d(12))
            for side, k in (('S', 1), ('D', -1)):
                R(f'Spalla{side}', x=d(14 * k), y=d(-140 - 30 * i)); R(f'Gomito{side}', y=d(-55))
        else:
            # colpo: dall'alto si abbatte in avanti col peso di tutto il corpo
            B.location.z = 0.9 - 0.06 * i
            R('Schiena', y=d(-14 + 56 * i)); R('Testa', y=d(-14 - 14 * i))
            R('AncaS', y=d(-18 - 30 * i)); R('GinocchioS', y=d(18 + 30 * i)); R('AncaD', y=d(20 + 8 * i)); R('GinocchioD', y=d(12 + 12 * i))
            for side, k in (('S', 1), ('D', -1)):
                R(f'Spalla{side}', x=d(10 * k), y=d(-170 + 115 * i)); R(f'Gomito{side}', y=d(-50 + 45 * i))
        if ROD[0]:
            rod_pose(anim, i, n, s)
        if STRIM[0]:
            strimmer_pose(anim, i, n, s)


def _world_y(p):
    tot = 0.0
    while p is not None:
        tot += p.rotation_euler.y; p = p.parent
    return tot


def rod_pose(anim, i, n, s):
    """Braccia sulla canna e canna orientata nel mondo: avanti in cammino, indietro sopra la testa nella carica, frustata nel lancio."""
    if anim == 'walk':
        R('SpallaD', x=d(-6), y=d(-55 + 4 * s)); R('GomitoD', y=d(-45)); R('SpallaS', x=d(8), y=d(-35)); R('GomitoS', y=d(-55))
        ang = -38 + 4 * s
    elif anim == 'windup':
        R('SpallaD', x=d(-10), y=d(-160 - 8 * i)); R('GomitoD', y=d(-40)); R('SpallaS', x=d(10), y=d(-130)); R('GomitoS', y=d(-50))
        ang = -150 - 10 * i
    else:
        R('SpallaD', x=d(-6), y=d(-95 + 10 * i)); R('GomitoD', y=d(-5)); R('SpallaS', x=d(8), y=d(-80)); R('GomitoS', y=d(-20))
        ang = -12 + 6 * i
    bpy.context.view_layer.update()
    g = PIV['Canna']
    g.rotation_euler = (0, d(ang) - _world_y(g.parent), 0)
    tip = PIV['PuntaCanna']
    tip.rotation_euler = (0, -_world_y(g), 0)


# ------------------------------------------------------------------ scena e render
def stage():
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Studio'); scn.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.14, 0.13, 0.18, 1); bg.inputs['Strength'].default_value = 0.9
    for name, e, col, rx, rz in (('Chiave', 3.4, (1.0, 0.86, 0.7), 45, -150), ('Contorno', 1.6, (0.6, 0.72, 1.0), 60, 110),
                                 ('Riempimento', 0.7, (0.85, 0.85, 1.0), 70, 10)):
        l = bpy.data.lights.new(name, 'SUN'); l.energy = e; l.color = col; l.angle = d(5)
        o = bpy.data.objects.new(name, l); scn.collection.objects.link(o); o.rotation_euler = (d(rx), 0, d(rz))
    cam = bpy.data.cameras.new('SpriteCam'); cam.type = 'ORTHO'; cam.ortho_scale = ORTHO
    co = bpy.data.objects.new('SpriteCam', cam); scn.collection.objects.link(co)
    tgt = Vector((0, 0, 0.85))
    co.location = tgt + Vector((0, -math.cos(ELEV), math.sin(ELEV))) * 20
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = co
    r = scn.render
    r.engine = 'BLENDER_EEVEE'
    try:
        scn.eevee.taa_render_samples = 24
    except AttributeError:
        pass
    r.resolution_x = r.resolution_y = PX
    r.film_transparent = True
    r.use_freestyle = True
    r.line_thickness_mode = 'ABSOLUTE'; r.line_thickness = 1.5
    vl = scn.view_layers[0]; vl.use_freestyle = True
    fs = vl.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new('Contorni')
    ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = False
    ls.linestyle.color = (0.078, 0.043, 0.086); ls.linestyle.thickness = 1.7
    try:
        scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    return co


def clear():
    global COLL
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for me in list(bpy.data.meshes):
        bpy.data.meshes.remove(me)
    PIV.clear()
    COLL = bpy.data.collections.new('Personaggio'); bpy.context.scene.collection.children.link(COLL)


def run(keys, preview=False, glb=False):
    done = {}
    co = None
    for key in keys:
        if glb:
            import personaggi_vivi as PV
            if key in PV.VIVI:   # tuta/casco, viso scoperto e sopravvissuti con le tavole di art/texture_personaggi
                done[key] = PV.export(key)
                continue
        spec = SPECS[key]
        clear(); ROD[0] = False; STRIM[0] = False
        co = stage()
        build(spec)
        if glb:
            import glb_export as GX
            tav = TAVOLE.get(key, key)
            if spec['kind'] == 'zombie' and os.path.exists(os.path.join(ART, 'texture_zombi', 'pronte', tav + '.png')):
                import atlas
                reset(); bpy.context.view_layer.update()
                if spec.get('custom') == 'postino':
                    postino_texture()
                elif spec.get('custom') == 'misura':
                    su_misura_texture(tav, MISURA[tav])
                else:
                    atlas.apply(tav, COLL, **ATLAS_OPTS.get(key, {}))
            GX.bake_anims(list(PIV.values()), spec['anims'], lambda a, i, n: pose(a, i, n))
            reset()
            done[key] = GX.export(key, COLL, spec['anims'], {'kind': spec['kind']})
            continue
        orth = spec.get('ortho', ORTHO); px = round(PX * orth / ORTHO)
        co.data.ortho_scale = orth; bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = px
        scn = bpy.context.scene
        bpy.context.view_layer.update()
        if preview:
            anim = next(iter(spec['anims']))
            pose('run' if 'run' in spec['anims'] else anim, 1, 8)
            os.makedirs(os.path.join(ART, 'anteprime'), exist_ok=True)
            r = scn.render
            r.resolution_x = r.resolution_y = 600; r.film_transparent = False; co.data.ortho_scale = 2.2
            r.filepath = os.path.join(ART, 'anteprime', key + '.png')
            bpy.ops.render.render(write_still=True)
            r.resolution_x = r.resolution_y = px; r.film_transparent = True; co.data.ortho_scale = orth
        else:
            for anim, n in spec['anims'].items():
                for i in range(n):
                    pose(anim, i, n)
                    bpy.context.view_layer.update()
                    scn.render.filepath = os.path.join(OUT, key, f'{anim}_{i}.png')
                    bpy.ops.render.render(write_still=True)
        feet = world_to_camera_view(scn, co, Vector((0, 0, 0)))
        done[key] = {'feet': [round(feet.x * px, 1), round((1 - feet.y) * px, 1)], 'ppm': round(px / orth, 2),
                     'anims': spec['anims'], 'tris': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in COLL.objects if o.type == 'MESH')}
        os.makedirs(os.path.join(OUT, key), exist_ok=True)
        with open(os.path.join(OUT, key, 'meta.json'), 'w') as f:
            json.dump(done[key], f)
    if glb:
        import glb_export as GX
        GX.write_index()
        return {'ok': True, 'glb': done}
    return {'ok': True, 'done': {k: v['tris'] for k, v in done.items()}}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(SPECS)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv, glb='--glb' in argv)))
