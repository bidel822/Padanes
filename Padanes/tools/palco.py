"""Palco dell'Orchestra di Liscio (arena del Re del Liscio): scenografia e tre musicisti zombi che suonano.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/palco.py -- [palco sax cantante basso]

Esporta in godot/assets/modelli:
  p_palco           pedana, tende, insegna ad arco, casse, leggio, tamburo (tavola boss_liscio_palco)
  p_musico_sax      sassofonista   (tavola boss_liscio_sassofonista), animazione idle
  p_musico_cantante cantante       (tavola boss_liscio_cantante), animazione idle
  p_musico_basso    contrabbassista (tavola boss_liscio_contrabbassista), animazione idle
Le sagome piatte (arco, tende, strumenti, asta del microfono) usano la versione ritagliata delle tavole
(pronte/<tavola>_a.png, alfa a soglia); i musicisti stanno gia' all'altezza della pedana e guardano la camera.
"""
import bpy, bmesh, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
from umanoidi import pivot, ellipsoid, tube, rbox, plain, lin, d  # noqa: E402
import atlas  # noqa: E402

P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
STAGE_H = 0.9                                   # altezza della pedana (m)
MUS_SCALE = 15.0 / 16.0 * 1.18 * 1.2            # stessa scala dei personaggi nel gioco (view3d: CS)
PALCO = 'boss_liscio_palco'


# ------------------------------------------------------------------ sagome ritagliate
def cut_material(sheet):
    name = f'Tavola {sheet} ritaglio'
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Roughness'].default_value = 0.75
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.image = bpy.data.images.load(os.path.join(atlas.SRC, 'pronte', sheet + '_a.png'), check_existing=True)
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'
    gt.inputs[1].default_value = 0.5
    nt.links.new(tx.outputs['Alpha'], gt.inputs[0])
    nt.links.new(gt.outputs[0], b.inputs['Alpha'])
    m['_glb'] = True
    m['_atlas'] = True
    return m


def card(name, sheet, box, parent, loc, w=None, h=None, rot=(0, 0, 0), glow=0.0):
    """Sagoma piatta verso -Y (la camera): base al centro in loc, larghezza w (o altezza h) in metri."""
    if isinstance(box, int):
        box = atlas._boxes(sheet)[box]
    elif len(box) == 5:
        box = atlas._box(sheet, tuple(box))
    x0, y0, x1, y1 = box
    asp = (y1 - y0) / (x1 - x0)
    if w is None:
        w = h / asp
    if h is None:
        h = w * asp
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in ((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h))]
    f = bm.faces.new(vs)
    uvl = bm.loops.layers.uv.verify()
    for l, (u, v) in zip(f.loops, ((x0, y1), (x1, y1), (x1, y0), (x0, y0))):
        l[uvl].uv = (u / atlas.PX, 1 - v / atlas.PX)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    U.COLL.objects.link(ob)
    ob.parent = parent; ob.location = loc; ob.rotation_euler = rot
    m = cut_material(sheet)
    if glow:
        m = m.copy(); m.name = f'{m.name} luce'
        nt = m.node_tree
        bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
        nt.links.new(tx.outputs['Color'], bs.inputs['Emission Color'])
        bs.inputs['Emission Strength'].default_value = glow
    me.materials.append(m)
    return ob


# ------------------------------------------------------------------ palco
def build_palco():
    U.clear(); U.stage()
    root = pivot('Radice')
    planks = P('Pedana', '#7a5a3a', rough=0.8)
    rbox('Pedana', (11.0, 3.2, STAGE_H), planks, root, (0, 0, STAGE_H / 2), bevel=0.03)
    rbox('Gradino', (2.2, 0.6, STAGE_H * 0.5), planks, root, (0, -1.9, STAGE_H * 0.25), bevel=0.02)
    blk = P('Cassa', '#1a1a1e', rough=0.6)
    for k, x in enumerate((-4.9, 4.9)):
        rbox(f'Cassa{k}', (1.0, 0.8, 1.45), blk, root, (x, -0.95, STAGE_H + 0.725), bevel=0.04)
    atlas.apply_rules(PALCO, U.COLL, [
        dict(objs=('Pedana', 'Gradino'), mode='cube', stretch=True,
             faces={'-y': (4, 0, 0.42, 1, 1), '+y': (9, 0, 0.42, 1, 1), 'x': (4, 0, 0.42, 0.12, 1), 'z': (9, 0.08, 0.0, 0.92, 0.38)}),
        dict(objs=('Cassa0',), mode='cube', stretch=True, faces={'-y': 5, 'x': (5, 0, 0, 0.22, 1), 'z': (5, 0, 0, 1, 0.1)}),
        dict(objs=('Cassa1',), mode='cube', stretch=True, faces={'-y': 5, 'x': (5, 0, 0, 0.22, 1), 'z': (5, 0, 0, 1, 0.1)}),
    ])
    # fondale: tre tende chiuse, l'insegna ad arco davanti, leggio e tamburo
    for k, x in enumerate((-3.7, 0.0, 3.7)):
        card(f'Tenda{k}', PALCO, 3, root, (x, 1.5, STAGE_H), w=3.75, h=4.4)
    card('Insegna', PALCO, 0, root, (0, 1.2, STAGE_H), w=6.4, glow=0.35)
    card('Leggio', PALCO, (8, 0.5, 0, 1, 1), root, (-3.2, -0.75, STAGE_H), h=1.35)
    card('Tamburo', PALCO, 14, root, (1.7, 0.6, STAGE_H), w=0.8)
    bulb = P('Lampadine palco', '#fff2c0', emit=lin('#ffd88a'), strength=6.0)
    for k in range(15):
        ellipsoid(f'Lampadina{k}', (0.06, 0.06, 0.06), bulb, root, (-5.25 + k * 0.75, -1.62, STAGE_H - 0.06), segs=8)


# ------------------------------------------------------------------ musicisti
MUSICI = {
    'sax': dict(sheet='boss_liscio_sassofonista', spec=dict(skin='#8a9e7c', shirt='#b02a2a', pants='#1a1a1a')),
    'cantante': dict(sheet='boss_liscio_cantante', spec=dict(skin='#93a483', shirt='#d8d0c0', pants='#d8d0c0', skirt=0.92)),
    'basso': dict(sheet='boss_liscio_contrabbassista', spec=dict(skin='#8a9e7c', shirt='#2a8a4a', pants='#1a1a1a')),
}


def build_musico(key):
    info = MUSICI[key]
    U.clear(); U.stage()
    spec = dict(kind='zombie', anims={'idle': 8}, **info['spec'])
    U.build(spec)
    H = U.PIV['Testa']
    sheet = info['sheet']
    if key == 'cantante':
        hair = P('Capelli cantante', '#8a6a3a', rough=0.8)
        ellipsoid('Capelli', (0.13, 0.135, 0.12), hair, H, (-0.02, 0, 0.05))
        for sy in (0.1, -0.1):
            ellipsoid(f'Boccolo{sy}', (0.07, 0.06, 0.09), hair, H, (-0.03, sy, -0.04))
    U.reset(); bpy.context.view_layer.update()
    atlas.apply(sheet, U.COLL)
    # gira tutto verso la camera (-Y) e alza sulla pedana; il perno non e' animato
    stand = bpy.data.objects.new('Sul palco', None)
    U.COLL.objects.link(stand)
    stand.location = (0, 0, STAGE_H)
    stand.rotation_euler = (0, 0, d(-90))
    stand.scale = (MUS_SCALE,) * 3
    U.PIV['Radice'].parent = stand
    # strumenti (sagome nel riferimento del musicista: +X = verso la camera, +Y = sua sinistra)
    face = (0, 0, d(90))
    if key == 'sax':
        card('Sax', sheet, (8, 0.0, 0.0, 0.5, 1.0), U.PIV['Petto'], (0.24, 0.0, -0.52), h=0.78, rot=face)
    elif key == 'cantante':
        card('Asta microfono', sheet, 10, U.PIV['Radice'], (0.32, 0.02, 0.0), h=1.62, rot=face)
    else:
        bass = pivot('Contrabbasso', U.PIV['Radice'], (0.28, 0.3, 0.0))
        card('Contrabbasso', sheet, 9, bass, (0, 0, 0), h=1.85, rot=face)
    return info


def pose_musico(key, i, n):
    U.reset()
    ph = math.tau * i / n
    s, c = math.sin(ph), math.cos(ph)
    B = U.PIV['Bacino']
    B.location.z = 0.95 - 0.012 * (1 - c)            # molleggia a tempo
    for side, k in (('S', 1), ('D', -1)):
        U.R(f'Anca{side}', x=d(3 * k)); U.R(f'Ginocchio{side}', y=d(4 + 5 * (1 - c)))
    if key == 'sax':
        U.R('Schiena', y=d(-8 + 10 * s))                 # si piega avanti e indietro col fraseggio
        U.R('Testa', y=d(-6 * s))
        U.R('SpallaD', x=d(-12), y=d(-38)); U.R('GomitoD', y=d(-88 + 6 * s))
        U.R('SpallaS', x=d(12), y=d(-48)); U.R('GomitoS', y=d(-82 - 6 * s))
    elif key == 'cantante':
        B.rotation_euler = (d(5 * s), 0, d(6 * s))      # ondeggia
        U.R('Testa', x=d(-6 * s), y=d(4))
        U.R('SpallaD', x=d(-6), y=d(-52)); U.R('GomitoD', y=d(-62))   # mano sull'asta
        U.R('SpallaS', x=d(55 + 15 * s), y=d(-35 - 20 * c)); U.R('GomitoS', y=d(-20))  # braccio teatrale
    else:
        U.PIV['Contrabbasso'].rotation_euler = (d(-4 + 2 * s), d(-6), d(10))
        U.R('Schiena', y=d(4), z=d(10))
        U.R('Testa', x=d(-8 * s), z=d(12))
        U.R('SpallaS', x=d(35), y=d(-115)); U.R('GomitoS', y=d(-40))    # mano sul manico
        pl = 1 if (i % 2) == 0 else -1
        U.R('SpallaD', x=d(-8), y=d(-30 + 6 * pl)); U.R('GomitoD', y=d(-58 + 10 * pl))  # pizzica le corde
    bpy.context.view_layer.update()


def run(keys):
    import glb_export as GX
    out = {}
    for key in keys:
        if key == 'palco':
            build_palco()
            out['p_palco'] = GX.export('p_palco', U.COLL, None, {'kind': 'prop', 'top': []})
            continue
        build_musico(key)
        anims = {'idle': 8}
        GX.bake_anims(list(U.PIV.values()), anims, lambda a, i, n: pose_musico(key, i, n))
        pose_musico(key, 0, 8)
        out['p_musico_' + key] = GX.export('p_musico_' + key, U.COLL, anims, {'kind': 'prop', 'top': []})
    GX.write_index()
    return {'ok': True, 'out': {k: bool(v) for k, v in out.items()}}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or ['palco', 'sax', 'cantante', 'basso']
    print('@@JSON@@' + json.dumps(run(keys)))
