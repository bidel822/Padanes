"""Oggetti di scena dei livelli di Padanes, modellati in Blender e renderizzati come sprite.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/props.py -- [chiavi...] [--preview]
Chiavi = tipi di PROPS in js/draw.js (car, hedge, ...). Ogni modello ha il centro dell'ingombro a terra
nell'origine; la camera è quella dei personaggi (sud, 35° dall'alto, 70,4 px per metro) e si adatta al modello.
Fotogrammi in art/sprites_tmp/p_<nome>/, poi: python tools/pack_sprites.py --dst assets/oggetti p_...
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, rbox, torus, plain, cloth, lin, d, finish  # noqa: E402

PPM = U.PX / U.ORTHO
SIN = math.sin(U.ELEV)
P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
T = lambda name, folder, tile, tint=(1, 1, 1): cloth(name, 'polyhaven_' + folder if not folder.startswith('ambientcg') else folder, tile, tint)  # noqa: E731
ROOT = None


def R():
    return U.PIV['Radice']


# ------------------------------------------------------------------ primitive comode (centro, misure intere)
def box(name, size, mat, loc, rot=(0, 0, 0), bevel=0.02, parent=None):
    return rbox(name, size, mat, parent or R(), loc, rot, bevel)


def cylz(name, r, h, mat, loc=(0, 0, 0), r2=None, parent=None):
    return tube(name, r, r if r2 is None else r2, h, mat, parent or R(), loc, down=False)


def cylx(name, r, length, mat, loc, parent=None):
    return tube(name, r, r, length, mat, parent or R(), loc, rot=(0, d(90), 0), down=False)


def cyly(name, r, length, mat, loc, parent=None):
    return tube(name, r, r, length, mat, parent or R(), loc, rot=(d(-90), 0, 0), down=False)


def rod(name, a, b, r, mat, parent=None):
    """Tubo dritto da a a b."""
    a, b = Vector(a), Vector(b)
    v = b - a
    rot = v.to_track_quat('Z', 'Y').to_euler()
    return tube(name, r, r, v.length, mat, parent or R(), tuple(a), rot=tuple(rot), down=False)


def fan(name, rim, center, mat, parent=None, n=None):
    """Poligono a ventaglio (centro + bordo), con un filo di spessore."""
    bm = bmesh.new()
    c = bm.verts.new(center)
    vs = [bm.verts.new(p) for p in rim]
    for i in range(len(vs) - 1):
        bm.faces.new((c, vs[i], vs[i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = finish(name, bm, mat, parent or R(), (0, 0, 0), (0, 0, 0), smooth=False)
    ob.modifiers.new('Spessore', 'SOLIDIFY').thickness = 0.02
    return ob


def disk(name, rx, ry, z, mat, parent=None, n=48):
    bm = bmesh.new()
    vs = [bm.verts.new((rx * math.cos(math.tau * i / n), ry * math.sin(math.tau * i / n), 0)) for i in range(n)]
    bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
    bmesh.ops.translate(bm, vec=(0, 0, -0.04), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, parent or R(), (0, 0, z), (0, 0, 0), smooth=False)


def text(name, body, size, mat, loc, rot=(d(90), 0, 0), parent=None, extrude=0.004):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body; cu.size = size; cu.extrude = extrude; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.materials.append(mat)
    ob = bpy.data.objects.new(name, cu); U.COLL.objects.link(ob)
    ob.parent = parent or R(); ob.location = loc; ob.rotation_euler = rot
    return ob


def alpha(m, a):
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Alpha'].default_value = a
    try:
        m.surface_render_method = 'BLENDED'
    except AttributeError:
        m.blend_method = 'BLEND'
    return m


def checker(name, c1, c2, scale):
    if name in U.MATS:
        return U.MATS[name]
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = scale
    ck.inputs['Color1'].default_value = (*lin(c1), 1); ck.inputs['Color2'].default_value = (*lin(c2), 1)
    nt.links.new(ck.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    U.MATS[name] = m
    return m


# ------------------------------------------------------------------ materiali condivisi
def M(k):
    return {
        'planks': lambda: T('Assi', 'weathered_brown_planks', 1.2),
        'wood': lambda: T('Legno', 'wood_table_worn', 0.8),
        'bark': lambda: T('Corteccia', 'bark_brown_02', 0.8),
        'leaf': lambda: T('Fogliame', 'leafy_grass', 0.9, (0.42, 0.95, 0.3)),
        'concrete': lambda: T('Cemento', 'concrete_floor_worn_001', 1.5),
        'plaster': lambda: T('Stucco', 'painted_plaster_wall', 1.2, (1.05, 1.0, 0.9)),
        'rust': lambda: T('Ruggine', 'green_metal_rust', 1.0, (0.55, 0.42, 0.38)),
        'plate': lambda: T('Lamiera', 'metal_plate', 1.0, (0.8, 0.82, 0.86)),
        'dark': lambda: P('Metallo scuro', '#2a2a34', metal=0.7, rough=0.4),
        'steel': lambda: plain('Acciaio', (0.45, 0.46, 0.48), metal=0.9, rough=0.3),
        'rubber': lambda: P('Gomma nera', '#151515', rough=0.8),
        'white': lambda: P('Bianco', '#f2f2ee', rough=0.4),
        'water': lambda: P('Acqua scura', '#123a4a', rough=0.04),
        'gold': lambda: P('Oro', '#ffd54a', metal=0.9, rough=0.3),
    }[k]()


# ------------------------------------------------------------------ modelli
CAR_COLS = ['#b03a2a', '#2a5ab0', '#d8d8d0', '#2a8a5a', '#d0a020', '#555a66']


def m_car(v):
    burnt = v == 'burnt'
    paint = M('rust') if burnt else P(f'Vernice {v}', v, metal=0.55, rough=0.22)
    glass = P('Vetro bruciato', '#050505', rough=0.9) if burnt else P('Vetro auto', '#1a2433', rough=0.05, metal=0.2)
    zw = 0.22 if burnt else 0.31
    box('Scocca', (3.5, 1.66, 0.6), paint, (0, 0, zw + 0.3), bevel=0.16)
    box('Abitacolo', (1.95, 1.5, 0.56), glass, (-0.18, 0, zw + 0.83), bevel=0.14)
    box('Tetto', (1.7, 1.46, 0.07), paint, (-0.22, 0, zw + 1.1), bevel=0.03)
    for x in (0.72, -1.08):
        box(f'Montante{x}', (0.1, 1.48, 0.5), paint, (x, 0, zw + 0.84), rot=(0, d(-28 if x > 0 else 20), 0), bevel=0.03)
    box('Montante centrale', (0.08, 1.51, 0.5), paint, (-0.22, 0, zw + 0.84), bevel=0.02)
    for x in (1.15, -1.15):
        for y in (0.76, -0.76):
            cyly(f'Ruota{x}{y}', 0.31, 0.24, M('rubber'), (x, y - 0.12, 0.31))
            cyly(f'Coppa{x}{y}', 0.17, 0.25, P('Cerchio', '#9a9a9e', metal=0.8, rough=0.3), (x, y - 0.125, 0.31))
    for y in (0.55, -0.55):
        ellipsoid(f'Faro{y}', (0.04, 0.2, 0.08), P('Fari spenti', '#2a2a2a') if burnt else P('Fari', '#fff2c0', emit=lin('#ffe9a0'), strength=4.0), R(), (1.74, y, zw + 0.42), segs=12)
        ellipsoid(f'Stop{y}', (0.04, 0.16, 0.07), P('Stop', '#901010', emit=lin('#ff2020'), strength=0.0 if burnt else 1.5), R(), (-1.74, y, zw + 0.45), segs=12)
    for x in (1.78, -1.78):
        box(f'Paraurti{x}', (0.14, 1.72, 0.18), P('Paraurti', '#2a2a2a', rough=0.6), (x, 0, zw + 0.12), bevel=0.05)
    box('Targa', (0.02, 0.4, 0.1), P('Targa', '#f4f4f4'), (1.86, -0.25, zw + 0.14), bevel=0.005)
    if burnt:
        for k in range(5):
            ellipsoid(f'Fuliggine{k}', (0.5, 0.4, 0.06), P('Fuliggine', '#0a0806', rough=1.0), R(), (-0.8 + k * 0.4, -0.2 + 0.1 * k, zw + 0.62), segs=10)


def m_hedge(v):
    L = 8.4 if v == 'long' else 4.2
    leaf = M('leaf')
    box('Siepe', (L, 0.9, 0.85), leaf, (0, 0, 0.43), bevel=0.25)
    rnd = random.Random(3)
    n = int(L / 0.42)
    for k in range(n):
        ellipsoid(f'Ciuffo{k}', (0.32, 0.4, 0.28), leaf, R(), (-L / 2 + 0.25 + k * (L - 0.5) / (n - 1), rnd.uniform(-0.15, 0.15), 0.86 + rnd.uniform(-0.04, 0.06)), segs=12)


def m_bin(v):
    g = T('Cassonetto', 'green_metal_rust', 0.8, (0.45, 0.75, 0.5))
    box('Cassonetto', (1.5, 1.05, 1.15), g, (0, 0, 0.66), bevel=0.06)
    box('Coperchio', (1.58, 1.12, 0.09), P('Plastica verde', '#24503a', rough=0.5), (0, 0.02, 1.27), rot=(d(-4), 0, 0), bevel=0.03)
    box('Adesivo', (0.5, 0.01, 0.3), P('Adesivo', '#e8e8e0'), (0.25, -0.53, 0.85), bevel=0.004)
    box('Freccia', (0.18, 0.012, 0.18), P('Verde riciclo', '#2a8a3a'), (0.25, -0.535, 0.85), rot=(0, d(45), 0), bevel=0.004)
    for x in (0.6, -0.6):
        for y in (0.4, -0.4):
            cyly(f'Ruota{x}{y}', 0.07, 0.06, M('rubber'), (x, y - 0.03, 0.07))


def m_tree(v):
    bark, leaf = M('bark'), M('leaf')
    cylz('Tronco', 0.3, 2.4, bark, (0, 0, -0.05), r2=0.2)
    for k, (dx, dy, h) in enumerate([(0.5, 0.2, 2.6), (-0.6, -0.1, 2.7), (0.1, -0.5, 2.9)]):
        rod(f'Ramo{k}', (0, 0, 1.9), (dx, dy, h), 0.08, bark)
    rnd = random.Random(7)
    ellipsoid('Chioma', (1.6, 1.5, 1.3), leaf, R(), (0, 0.1, 2.9))
    for k in range(9):
        a = k * math.tau / 9
        ellipsoid(f'Fronda{k}', (0.85, 0.85, 0.75), leaf, R(), (1.25 * math.cos(a), 1.1 * math.sin(a) + 0.1, 2.75 + rnd.uniform(-0.25, 0.45)), segs=16)
    ellipsoid('Cima', (1.0, 0.95, 0.8), leaf, R(), (0.1, 0.1, 3.85))
    return {'p_tree': ['Tronco', 'Ramo'], 'p_tree_top': ['Chioma', 'Fronda', 'Cima']}


def m_lamp(v):
    dk = M('dark')
    cylz('Base', 0.15, 0.45, dk, (0, 0, 0), r2=0.1)
    cylz('Palo', 0.07, 3.3, dk, (0, 0, 0.4), r2=0.055)
    torus('Anello', 0.07, 0.02, dk, R(), (0, 0, 0.45))
    cylz('Cappello', 0.28, 0.25, dk, (0, 0, 3.75), r2=0.04)
    cylz('Collare', 0.12, 0.1, dk, (0, 0, 3.66), r2=0.1)
    ellipsoid('Lampada', (0.19, 0.19, 0.17), P('Luce lampione', '#fff0c8', emit=lin('#ffd890'), strength=9.0), R(), (0, 0, 3.72), segs=16)


def m_cone(v):
    o = P('Arancio', '#ff6a1a', rough=0.45)
    box('Base cono', (0.46, 0.46, 0.05), P('Base nera', '#1a1a1a', rough=0.7), (0, 0, 0.025), bevel=0.02)
    cylz('Cono', 0.2, 0.72, o, (0, 0, 0.04), r2=0.025)
    cylz('Banda', 0.13, 0.12, M('white'), (0, 0, 0.3), r2=0.105)
    cylz('Banda2', 0.088, 0.08, M('white'), (0, 0, 0.5), r2=0.072)


def m_barrier(v):
    red, wh = P('Rosso barriera', '#d81818', rough=0.4), M('white')
    for k in range(8):
        box(f'Tratto{k}', (0.43, 0.07, 0.26), red if k % 2 else wh, (-1.5 + k * 0.43, 0, 0.88), bevel=0.01)
    for x in (1.3, -1.3):
        for s in (1, -1):
            rod(f'Gamba{x}{s}', (x, 0.35 * s, 0), (x, 0.03 * s, 0.9), 0.03, M('steel'))
        box(f'Piede{x}', (0.12, 0.8, 0.05), P('Grigio scuro', '#444444'), (x, 0, 0.025), bevel=0.01)


def m_bench(v):
    pl, ir = M('planks'), P('Ghisa', '#1e1e22', metal=0.6, rough=0.5)
    for k, y in enumerate((-0.2, -0.04, 0.12)):
        box(f'Seduta{k}', (2.6, 0.13, 0.045), pl, (0, y, 0.46), bevel=0.012)
    for k, z in enumerate((0.66, 0.84)):
        box(f'Schienale{k}', (2.6, 0.045, 0.13), pl, (0, 0.27 + k * 0.03, z), rot=(d(-12), 0, 0), bevel=0.012)
    for x in (1.1, -1.1, 0):
        box(f'Fianco{x}', (0.07, 0.5, 0.07), ir, (x, -0.02, 0.43), bevel=0.01)
        rod(f'GambaA{x}', (x, -0.22, 0), (x, -0.18, 0.43), 0.035, ir)
        rod(f'GambaB{x}', (x, 0.2, 0), (x, 0.24, 0.92), 0.035, ir)


def m_scaffold(v):
    st = P('Tubi', '#8a9aa0', metal=0.8, rough=0.35)
    xs, ys, zs = (-1.8, 0, 1.8), (-0.7, 0.7), (0.05, 2.0, 3.95)
    for x in xs:
        for y in ys:
            cylz(f'Montante{x}{y}', 0.035, 4.2, st, (x, y, 0))
    for z in zs:
        for y in ys:
            cylx(f'Corrente{z}{y}', 0.03, 3.7, st, (-1.85, y, z))
        for x in xs:
            cyly(f'Traverso{z}{x}', 0.03, 1.5, st, (x, -0.75, z))
    rod('Diagonale', (-1.8, -0.72, 0.1), (1.8, -0.72, 3.9), 0.03, st)
    for z in (2.04, 3.99):
        box(f'Tavolato{z}', (3.7, 1.3, 0.05), M('planks'), (0, 0, z), bevel=0.01)
    box('Rete', (3.7, 0.01, 4.1), alpha(P('Rete blu', '#2a5ac0', rough=0.8), 0.55), (0, 0.76, 2.05), bevel=0.001)
    box('Secchio', (0.3, 0.3, 0.35), P('Secchio', '#ff8a1a', rough=0.5), (0.9, -0.4, 2.25), bevel=0.04)
    box('Sacco', (0.5, 0.35, 0.25), P('Sacco cemento', '#c8c0a8', rough=0.9), (-1.0, 0.2, 0.15), bevel=0.08)


def m_table(v):
    lin_ = T('Tovaglia', 'rough_linen', 0.3, (1.5, 1.5, 1.45))
    cylz('Piano', 0.62, 0.05, lin_, (0, 0, 0.72))
    cylz('Gamba', 0.045, 0.72, M('steel'), (0, 0, 0))
    cylz('Base', 0.28, 0.03, M('steel'), (0, 0, 0))
    red = P('Plastica rossa', '#b83838', rough=0.4)
    for k in range(3):
        a = k * 2.1
        c = pivot(f'Sedia{k}', R(), (math.cos(a) * 0.95, math.sin(a) * 0.95, 0))
        c.rotation_euler = (0, 0, a)
        box(f'SeduraS{k}', (0.42, 0.42, 0.04), red, (0, 0, 0.45), parent=c, bevel=0.02)
        box(f'Schien{k}', (0.04, 0.42, 0.4), red, (0.2, 0, 0.68), rot=(0, d(-8), 0), parent=c, bevel=0.02)
        for x in (0.17, -0.17):
            for y in (0.17, -0.17):
                cylz(f'Gamba{k}{x}{y}', 0.015, 0.45, red, (x, y, 0), parent=c)
    cylz('Bicchiere', 0.04, 0.12, alpha(P('Vetro', '#d0e8f0', rough=0.05), 0.5), (0.2, 0.1, 0.77))
    cylz('Posacenere', 0.08, 0.03, M('steel'), (-0.2, -0.1, 0.77))


def m_slide(v):
    blue, yel = P('Blu gioco', '#3a7ad0', rough=0.45), P('Giallo scivolo', '#ffd23a', rough=0.25)
    for x in (0.45, -0.45):
        for y in (1.1, 1.9):
            cylz(f'Palo{x}{y}', 0.055, 2.5, blue, (x, y, 0))
    box('Piattaforma', (1.0, 0.9, 0.08), M('planks'), (0, 1.5, 1.6), bevel=0.02)
    box('Tetto', (1.2, 1.1, 0.06), P('Rosso gioco', '#d04040', rough=0.4), (0, 1.5, 2.5), bevel=0.02)
    for k in range(5):
        cylx(f'Piolo{k}', 0.025, 0.9, blue, (-0.45, 2.0, 0.3 + k * 0.3))
    ang = math.atan2(1.5, 2.9)
    sl = pivot('Scivolo', R(), (0, 1.05, 1.62)); sl.rotation_euler = (ang, 0, 0)
    box('Pista', (0.62, 3.3, 0.04), yel, (0, -1.65, 0), parent=sl, bevel=0.01)
    for x in (0.33, -0.33):
        box(f'Sponda{x}', (0.05, 3.3, 0.16), yel, (x, -1.65, 0.07), parent=sl, bevel=0.015)
    box('Uscita', (0.62, 0.4, 0.04), yel, (0, -1.9, 0.12), bevel=0.01)


def m_swing(v):
    red = P('Rosso altalena', '#d04040', metal=0.4, rough=0.4)
    for x in (2.0, -2.0):
        for y in (0.55, -0.55):
            rod(f'Gamba{x}{y}', (x * 1.03, y, 0), (x, 0, 2.4), 0.05, red)
    cylx('Trave', 0.055, 4.1, red, (-2.05, 0, 2.4))
    for k, x in enumerate((-0.75, 0.75)):
        s = pivot(f'Seggiolino{k}', R(), (x, 0, 2.38))
        for dx in (0.2, -0.2):
            cylz(f'Catena{k}{dx}', 0.008, 1.9, M('steel'), (dx, 0, -1.9), parent=s)
        box(f'Sedile{k}', (0.48, 0.2, 0.04), M('rubber'), (0, 0, -1.9), parent=s, bevel=0.015)


def swing_pose(i, n):
    for k in range(2):
        U.PIV[f'Seggiolino{k}'].rotation_euler = (d(16 * math.sin(math.tau * i / n + k * 2.2)), 0, 0)


def m_sandbox(v):
    W, D = 160 / 35, 110 / 35 / SIN
    pl = M('planks')
    for y in (D / 2 - 0.12, -D / 2 + 0.12):
        box(f'Bordo{y}', (W, 0.24, 0.28), pl, (0, y, 0.14), bevel=0.02)
    for x in (W / 2 - 0.12, -W / 2 + 0.12):
        box(f'Lato{x}', (0.24, D - 0.48, 0.28), pl, (x, 0, 0.14), bevel=0.02)
    sand = T('Sabbia', 'ambientcg_Gravel043', 0.5, (1.45, 1.2, 0.75))
    box('Sabbia', (W - 0.46, D - 0.46, 0.18), sand, (0, 0, 0.09), bevel=0.01)
    ellipsoid('Mucchio', (0.6, 0.5, 0.15), sand, R(), (-0.9, 0.4, 0.17))
    cylz('Secchiello', 0.16, 0.25, P('Rosso secchiello', '#ff3a3a', rough=0.4), (0.9, -0.3, 0.17), r2=0.2)
    box('Paletta', (0.08, 0.35, 0.02), P('Blu paletta', '#3a7aff'), (0.55, -0.6, 0.2), rot=(0, 0, d(30)), bevel=0.005)
    ellipsoid('Formina', (0.12, 0.12, 0.06), P('Giallo formina', '#ffd23a'), R(), (-0.3, -0.8, 0.19), segs=12)


def m_pond(v):
    rx, ry = 130 / 35, 130 * 0.85 / 35 / SIN
    disk('Fango', rx + 0.6, ry + 0.6, 0.02, T('Fango', 'brown_mud_leaves_01', 1.0))
    disk('Acqua', rx, ry, 0.05, M('water'))
    rnd = random.Random(11)
    for k in range(44):
        a = k * math.tau / 44 + rnd.uniform(-0.04, 0.04)
        s = rnd.uniform(0.16, 0.3)
        ellipsoid(f'Sasso{k}', (s, s * 0.8, s * 0.5), P('Sasso', rnd.choice(['#6a665e', '#7a756a', '#5a564e']), rough=0.85), R(),
                  ((rx + 0.12) * math.cos(a), (ry + 0.12) * math.sin(a), 0.05), rot=(0, 0, a), segs=10)
    for k in range(6):
        x, y = rnd.uniform(-rx * 0.6, rx * 0.6), rnd.uniform(-ry * 0.2, ry * 0.6)
        ellipsoid(f'Ninfea{k}', (0.32, 0.3, 0.02), P('Ninfea', '#3a8a3a', rough=0.5), R(), (x, y, 0.06), segs=12)
        if k % 2:
            ellipsoid(f'Fiore{k}', (0.08, 0.08, 0.06), P('Fiore ninfea', '#ffd0e0', rough=0.5), R(), (x + 0.1, y, 0.1), segs=8)


def m_reeds(v):
    g, br = P('Canna', '#7a9a3a', rough=0.7), P('Pannocchia', '#5a3a1a', rough=0.9)
    rnd = random.Random(5)
    for k in range(10):
        x, y = rnd.uniform(-0.3, 0.3), rnd.uniform(-0.25, 0.25)
        h = rnd.uniform(0.9, 1.35)
        rod(f'Stelo{k}', (x, y, 0), (x + rnd.uniform(-0.12, 0.12), y, h), 0.012, g)
        if k % 2:
            ellipsoid(f'Spiga{k}', (0.03, 0.03, 0.1), br, R(), (x + 0.0, y, h - 0.05), segs=8)
        else:
            box(f'Foglia{k}', (0.04, 0.01, h * 0.7), g, (x, y, h * 0.35), rot=(0, d(rnd.uniform(-20, 20)), 0), bevel=0.003)


def m_log(v):
    cylx('Tronco', 0.38, 3.3, M('bark'), (-1.65, 0, 0.36))
    for x in (1.66, -1.66):
        cylx(f'Taglio{x}', 0.35, 0.02, T('Legno chiaro', 'wood_table_worn', 0.3, (1.5, 1.25, 0.9)), (x - 0.01, 0, 0.36))
    rod('Moncone', (0.4, 0, 0.6), (0.6, -0.1, 0.95), 0.08, M('bark'))
    for k in range(3):
        ellipsoid(f'Muschio{k}', (0.3, 0.2, 0.06), P('Muschio', '#4a7a2a', rough=0.9), R(), (-1.0 + k * 0.9, 0.05, 0.72), segs=10)


def m_shelf(v):
    rnd = random.Random(int(v))
    W = 6.4
    pl = M('plate')
    box('Fondo', (W, 0.05, 2.0), pl, (0, 0.42, 1.0), bevel=0.01)
    box('Zoccolo', (W, 0.9, 0.16), P('Zoccolo', '#8a8e98', metal=0.5, rough=0.4), (0, 0, 0.08), bevel=0.02)
    for x in (-W / 2, 0, W / 2):
        box(f'Montante{x}', (0.06, 0.9, 2.0), pl, (x, 0, 1.0), bevel=0.01)
    cols = ['#e83a3a', '#3a7ae8', '#ffd23a', '#3ac06a', '#ff8a2a', '#f4f4f4', '#8a3ac0']
    for r, z in enumerate((0.16, 0.7, 1.24)):
        box(f'Ripiano{r}', (W, 0.85, 0.03), pl, (0, 0, z + 0.015), bevel=0.005)
        box(f'Prezzi{r}', (W, 0.01, 0.05), P('Cartellini', '#fff8c0'), (0, -0.43, z + 0.03), bevel=0.002)
        x = -W / 2 + 0.12
        while x < W / 2 - 0.25:
            w = rnd.uniform(0.18, 0.32)
            if rnd.random() > 0.18:
                h = rnd.uniform(0.22, 0.42)
                if rnd.random() < 0.3:
                    cylz(f'Bottiglia{r}{x:.2f}', w * 0.35, h * 1.2, P(f'Bottiglia {r}', rnd.choice(['#2a8a3a', '#c8e8f8', '#e83a3a']), rough=0.15), (x + w / 2, -0.15, z + 0.03))
                else:
                    box(f'Scatola{r}{x:.2f}', (w * 0.9, 0.5, h), P(f'Prodotto {rnd.randrange(7)}', rnd.choice(cols), rough=0.5), (x + w / 2, -0.1, z + 0.03 + h / 2), bevel=0.01)
            x += w
    box('Insegna', (1.2, 0.03, 0.3), P('Offerta', '#ffd23a', emit=lin('#ffd23a'), strength=0.6), (1.4, 0.38, 2.15), bevel=0.01)


def m_freezer(v):
    box('Freezer', (4.2, 1.05, 0.88), P('Smalto bianco', '#e8eef4', rough=0.3), (0, 0, 0.44), bevel=0.06)
    box('Fascia', (4.21, 1.06, 0.12), P('Blu freezer', '#2a6ac0', rough=0.4), (0, 0, 0.2), bevel=0.03)
    box('Interno', (4.0, 0.88, 0.04), P('Ghiaccio', '#9ad8f0', emit=lin('#9ad8f0'), strength=0.6, rough=0.2), (0, 0, 0.86), bevel=0.01)
    rnd = random.Random(2)
    for k in range(14):
        box(f'Gelato{k}', (0.32, 0.22, 0.1), P(f'Confezione {k % 4}', ['#ff5fa8', '#ffd23a', '#3a7ae8', '#f4f4f4'][k % 4], rough=0.5), (-1.85 + k * 0.28, rnd.uniform(-0.25, 0.25), 0.86), rot=(0, 0, d(rnd.uniform(-20, 20))), bevel=0.02)
    box('Vetro', (4.05, 0.9, 0.02), alpha(P('Vetro freezer', '#c8ecff', rough=0.05), 0.35), (0, 0, 0.93), bevel=0.005)
    for x in (-1.0, 1.0):
        box(f'Maniglia{x}', (0.5, 0.04, 0.03), M('steel'), (x, -0.4, 0.95), bevel=0.01)


def m_pallet(v):
    pl = M('planks')
    for k in range(5):
        box(f'Doga{k}', (1.6, 0.26, 0.03), pl, (0, -0.64 + k * 0.32, 0.15), bevel=0.005)
    for y in (-0.65, 0, 0.65):
        box(f'Morale{y}', (1.6, 0.12, 0.12), pl, (0, y, 0.07), bevel=0.01)
    pack = P('Fardello', '#bfe4f4', rough=0.12)
    for i in (-0.4, 0.4):
        for j in (-0.4, 0.4):
            for k in range(3):
                box(f'Pacco{i}{j}{k}', (0.76, 0.76, 0.32), pack, (i, j, 0.33 + k * 0.33), bevel=0.04)
                if j < 0:
                    box(f'Etichetta{i}{k}', (0.5, 0.01, 0.12), P('Etichetta acqua', '#2a6ac0'), (i, -0.785, 0.33 + k * 0.33), bevel=0.002)
    text('Scritta', 'ACQUA', 0.16, P('Bianco', '#ffffff'), (0.4, -0.8, 0.98))


def m_checkout(v):
    box('Banco', (3.8, 0.8, 0.85), P('Banco cassa', '#3a3a44', rough=0.5), (0, 0, 0.425), bevel=0.04)
    box('Nastro', (2.4, 0.5, 0.03), M('rubber'), (-0.55, 0, 0.865), bevel=0.01)
    box('Divisorio', (0.5, 0.05, 0.05), P('Divisorio', '#ffd23a'), (-0.2, 0.05, 0.9), rot=(0, 0, d(80)), bevel=0.01)
    box('Scanner', (0.4, 0.45, 0.04), P('Vetro scanner', '#300808', emit=lin('#ff2020'), strength=1.5, rough=0.1), (1.0, 0, 0.87), bevel=0.01)
    box('Registratore', (0.5, 0.45, 0.25), P('Registratore', '#555560', rough=0.4), (1.5, 0.05, 0.98), bevel=0.04)
    sc = pivot('Monitor', R(), (1.5, 0.1, 1.15)); sc.rotation_euler = (d(-20), 0, 0)
    box('Schermo', (0.45, 0.05, 0.3), P('Plastica nera', '#1a1a1a', rough=0.35), (0, 0, 0.15), parent=sc, bevel=0.02)
    box('Display', (0.36, 0.01, 0.2), P('Display verde', '#103010', emit=lin('#5aff7a'), strength=3.0), (0, -0.03, 0.15), parent=sc, bevel=0.003)
    cylz('Paletto', 0.03, 1.4, M('steel'), (1.75, -0.35, 0))
    box('Numero', (0.35, 0.05, 0.25), P('Numero cassa', '#e8442a', emit=lin('#e8442a'), strength=0.5), (1.75, -0.35, 1.5), bevel=0.03)
    text('Num', '4', 0.2, P('Bianco', '#ffffff'), (1.75, -0.38, 1.5))


def m_pool(v):
    big = v == 'boss'
    W, D = (760 if big else 520) / 35, (380 if big else 230) / 35 / SIN
    B = 14 / 35
    deck = T('Bordo piscina', 'ambientcg_Tiles132A', 0.5, (1.6, 1.6, 1.6))
    for y in (D / 2 + B / 2 / SIN, -D / 2 - B / 2):
        box(f'Bordo{y:.1f}', (W + 2 * B, B / SIN if y > 0 else B, 0.12), deck, (0, y, 0.06), bevel=0.02)
    for x in (W / 2 + B / 2, -W / 2 - B / 2):
        box(f'Bordo{x:.1f}', (B, D, 0.12), deck, (x, 0, 0.06), bevel=0.02)
    tiles = T('Piastrelle piscina', 'ambientcg_Tiles132A', 0.5, (0.8, 1.05, 1.2))
    box('Vasca', (W, D, 0.04), tiles, (0, 0, -0.6), bevel=0.0)
    box('Parete nord', (W, 0.04, 0.68), tiles, (0, D / 2 - 0.02, -0.26), bevel=0.0)
    box('Acqua', (W, D, 0.02), alpha(P('Acqua piscina', '#2ab0d8', rough=0.03, emit=lin('#1a8ab0'), strength=0.3), 0.72), (0, 0, -0.04), bevel=0.0)
    rw, rr_ = P('Galleggiante bianco', '#f4f4f4', rough=0.3), P('Galleggiante rosso', '#ff3a3a', rough=0.3)
    for k in range(1, 4):
        y = -D / 2 + D * k / 4
        n = int(W / 0.3)
        for j in range(n):
            ellipsoid(f'Corsia{k}_{j}', (0.12, 0.07, 0.07), rr_ if (j // 4) % 2 else rw, R(), (-W / 2 + 0.15 + j * (W - 0.3) / (n - 1), y, -0.01), segs=6)
    for x in (W / 2 - 1.0, -W / 2 + 1.0):
        for s in (0.25, -0.25):
            rod(f'Scaletta{x}{s}', (x + s, D / 2 + 0.25, 0.9), (x + s, D / 2 - 0.15, -0.4), 0.025, M('steel'))
    if big:
        cylz('Trampolino base', 0.3, 0.5, M('white'), (0, D / 2 + 0.6, 0))
        box('Trampolino', (0.5, 2.0, 0.08), P('Trampolino', '#3a7ad0'), (0, D / 2 - 0.3, 0.55), bevel=0.02)


def m_chair(v):
    wh = M('white')
    for x in (0.4, -0.4):
        for y in (0.35, -0.35):
            rod(f'Gamba{x}{y}', (x * 1.4, y * 1.4, 0), (x, y, 2.6), 0.04, wh)
    for z in (0.7, 1.3, 1.9):
        cylx(f'Piolo{z}', 0.03, 1.0 + (2.6 - z) * 0.3, wh, (-0.5 - (2.6 - z) * 0.15, -0.35 - (2.6 - z) * 0.15, z))
    box('Seduta', (0.9, 0.8, 0.1), P('Rosso bagnino', '#e81a2a', rough=0.35), (0, 0, 2.65), bevel=0.03)
    box('Schienale', (0.9, 0.08, 0.75), wh, (0, 0.38, 3.05), rot=(d(-10), 0, 0), bevel=0.03)
    box('Cartello', (0.7, 0.03, 0.35), P('Rosso bagnino', '#e81a2a', rough=0.35), (0, -0.48, 1.5), bevel=0.02)
    text('Scritta', 'BAGNINO', 0.12, P('Bianco', '#ffffff'), (0, -0.5, 1.5))


def m_deckchair(v):
    L = 2.0
    wh, bl = M('white'), P('Azzurro lettino', '#3ab0e8', rough=0.6)
    for x in (0.55, -0.55):
        cyly(f'Telaio{x}', 0.03, L, wh, (x, -L / 2, 0.38))
        for y in (-0.85, 0.3):
            cylz(f'Piede{x}{y}', 0.025, 0.38, wh, (x, y, 0))
    for k in range(9):
        box(f'Tela{k}', (1.08, 0.16, 0.02), bl if k % 2 else wh, (0, -L / 2 + 0.1 + k * 0.155, 0.4), bevel=0.005)
    bk = pivot('Schienale', R(), (0, 0.42, 0.4)); bk.rotation_euler = (d(40), 0, 0)
    for k in range(4):
        box(f'Tela schienale{k}', (1.08, 0.16, 0.02), wh if k % 2 else bl, (0, 0.08 + k * 0.155, 0), parent=bk, bevel=0.005)
    ellipsoid('Asciugamano', (0.35, 0.3, 0.04), P('Asciugamano', '#ffd23a', rough=0.9), R(), (0.0, -0.4, 0.43), segs=10)


def m_umbrella(v):
    cylz('Asta', 0.035, 2.7, M('white'), (0, 0, 0))
    cylz('Base', 0.25, 0.08, P('Base ombrellone', '#7a7a7a'), (0, 0, 0))
    for k in range(8):
        a0, a1 = k * math.tau / 8, (k + 1) * math.tau / 8
        rim = [(2.0 * math.cos(a0 + (a1 - a0) * j / 6), 2.0 * math.sin(a0 + (a1 - a0) * j / 6), 2.35) for j in range(7)]
        fan(f'Spicchio{k}', rim, (0, 0, 2.85), P('Rosso ombrellone', '#ff4a3a', rough=0.6) if k % 2 else P('Panna ombrellone', '#f8f4e8', rough=0.6))
    ellipsoid('Puntale', (0.06, 0.06, 0.08), M('white'), R(), (0, 0, 2.92), segs=8)
    return {'p_umbrella': ['Asta', 'Base'], 'p_umbrella_top': ['Spicchio', 'Puntale']}


def m_desk(v):
    wd = M('wood')
    box('Piano', (2.4, 1.0, 0.06), wd, (0, 0, 0.75), bevel=0.02)
    for x in (1.1, -1.1):
        box(f'Fianco{x}', (0.06, 0.95, 0.72), wd, (x, 0, 0.36), bevel=0.01)
    box('Cassettiera', (0.6, 0.9, 0.68), wd, (0.75, 0, 0.36), bevel=0.02)
    for k in range(3):
        box(f'Cassetto{k}', (0.5, 0.02, 0.18), P('Fronte cassetto', '#5a3820', rough=0.5), (0.75, -0.46, 0.15 + k * 0.22), bevel=0.01)
    rnd = random.Random(4)
    for k in range(4):
        h = rnd.uniform(0.08, 0.35)
        box(f'Pratiche{k}', (0.32, 0.25, h), P('Carta', '#f4efe0', rough=0.9), (-0.95 + k * 0.12, -0.1 + rnd.uniform(-0.1, 0.1), 0.78 + h / 2), rot=(0, 0, d(rnd.uniform(-10, 10))), bevel=0.01)
    box('Monitor', (0.5, 0.45, 0.42), P('Plastica beige', '#d8d8c8', rough=0.5), (0.5, 0.1, 1.0), bevel=0.05)
    box('Schermo', (0.4, 0.02, 0.3), P('Schermo', '#102a50', emit=lin('#3a7ad0'), strength=2.5), (0.5, -0.13, 1.02), bevel=0.01)
    box('Tastiera', (0.45, 0.16, 0.03), P('Plastica beige', '#d8d8c8', rough=0.5), (0.45, -0.32, 0.79), bevel=0.01)
    box('Telefono', (0.2, 0.16, 0.07), P('Telefono', '#8a2a2a', rough=0.4), (-0.3, -0.3, 0.81), bevel=0.02)
    box('Timbro', (0.08, 0.06, 0.1), P('Timbro', '#7a4a2a'), (0.0, -0.3, 0.83), bevel=0.01)


def m_cabinet(v):
    g = T('Archivio', 'metal_plate', 0.8, (0.6, 0.65, 0.7))
    for x in (0.42, -0.42):
        box(f'Archivio{x}', (0.8, 0.65, 1.4), g, (x, 0, 0.7), bevel=0.02)
        for k in range(4):
            box(f'Cassetto{x}{k}', (0.72, 0.02, 0.3), g, (x, -0.33, 0.2 + k * 0.34), bevel=0.01)
            box(f'Maniglia{x}{k}', (0.2, 0.03, 0.03), M('steel'), (x, -0.35, 0.28 + k * 0.34), bevel=0.008)
            box(f'Etichetta{x}{k}', (0.12, 0.01, 0.05), P('Etichetta', '#f4efe0'), (x, -0.345, 0.2 + k * 0.34), bevel=0.003)
    box('Faldone sopra', (0.35, 0.1, 0.3), P('Faldone', '#3a5a9a', rough=0.6), (0.3, 0, 1.55), rot=(0, d(10), 0), bevel=0.01)
    box('Pila carte', (0.4, 0.3, 0.12), P('Carta', '#f4efe0', rough=0.9), (-0.4, 0, 1.46), bevel=0.01)


def m_column(v):
    pl = M('plaster')
    box('Plinto', (1.85, 1.85, 0.35), pl, (0, 0, 0.175), bevel=0.03)
    cylz('Toro', 0.82, 0.18, pl, (0, 0, 0.35), r2=0.76)
    bm = bmesh.new()
    N, H = 48, 4.4
    rings = []
    for z in (0, H):
        rr = 0.72 if z == 0 else 0.64
        rings.append([bm.verts.new((rr * (1 - 0.035 * (i % 2)) * math.cos(math.tau * i / N), rr * (1 - 0.035 * (i % 2)) * math.sin(math.tau * i / N), z)) for i in range(N)])
    for i in range(N):
        bm.faces.new((rings[0][i], rings[0][(i + 1) % N], rings[1][(i + 1) % N], rings[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    finish('Fusto', bm, pl, R(), (0, 0, 0.53), (0, 0, 0), smooth=False)
    cylz('Echino', 0.66, 0.28, pl, (0, 0, 4.93), r2=0.85)
    box('Abaco', (1.85, 1.85, 0.25), pl, (0, 0, 5.33), bevel=0.03)


def m_plant(v):
    cylz('Vaso', 0.38, 0.6, T('Terracotta', 'ceramic_roof_01', 0.5, (1.1, 0.75, 0.55)), (0, 0, 0), r2=0.3) if False else \
        cylz('Vaso', 0.3, 0.6, P('Terracotta', '#a0502a', rough=0.8), (0, 0, 0), r2=0.4)
    torus('Orlo', 0.4, 0.04, P('Terracotta', '#a0502a', rough=0.8), R(), (0, 0, 0.6))
    cylz('Terra', 0.37, 0.02, P('Terriccio', '#3a2a1a', rough=1.0), (0, 0, 0.56))
    g = P('Foglie lucide', '#3a8a3a', rough=0.35)
    rnd = random.Random(9)
    for k in range(11):
        a = k * math.tau / 11
        tilt = rnd.uniform(25, 55)
        p = pivot(f'Foglia{k}', R(), (0.05 * math.cos(a), 0.05 * math.sin(a), 0.58)); p.rotation_euler = (0, d(tilt), a)
        ellipsoid(f'Foglia{k}', (0.06, 0.13, 0.5), g, p, (0, 0, 0.45), segs=10)


def lathe(name, prof, mat, n=40, wave=None, phase=0.0, smooth=True, closed=True):
    """Solido di rivoluzione dal profilo [(r, z), ...]; i raggi ~0 si chiudono in un punto.
    wave(a, j) -> fattore del raggio all'angolo a sull'anello j (orli smerlati)."""
    bm = bmesh.new()
    rings = []
    for j, (r, z) in enumerate(prof):
        ring = []
        for i in range(n):
            a = math.tau * i / n + phase
            k = wave(a, j) if wave else 1.0
            ring.append(bm.verts.new((r * k * math.cos(a), r * k * math.sin(a), z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, R(), (0, 0, 0), (0, 0, 0), smooth=smooth)


def uv_cyl(ob, z0, z1, rep=3.0):
    """UV per l'acqua che cade: u lungo il giro (rep ripetizioni), v dall'alto (0) al basso (1)."""
    me = ob.data
    uvl = me.uv_layers.active or me.uv_layers.new()
    for poly in me.polygons:
        us = []
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            us.append((math.atan2(co.y, co.x) / math.tau + 0.5) * rep)
        lo = min(us)
        for li, u in zip(poly.loop_indices, us):
            co = me.vertices[me.loops[li].vertex_index].co
            if u - lo > rep * 0.5:
                u -= rep               # faccia sulla cucitura: niente giro all'indietro
            uvl.data[li].uv = (u, (z1 - co.z) / max(1e-4, z1 - z0))


def curtain(name, r0, z0, r1, z1, mat, n=48, k=12, bulge=0.5):
    """Velo d'acqua che cade dall'orlo (r0, z0) fino a (r1, z1): si allarga subito e poi scende quasi dritto."""
    prof = [(r0 + (r1 - r0) * (t ** bulge), z0 + (z1 - z0) * t * t * 0.35 + (z1 - z0) * t * 0.65) for t in (i / k for i in range(k + 1))]
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n), z)) for i in range(n)] for r, z in prof]
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    ob = finish(name, bm, mat, R(), (0, 0, 0), (0, 0, 0))
    uv_cyl(ob, min(z0, z1), max(z0, z1), rep=4.0)
    return ob


def arc(name, a, b, h, r, mat, k=14, n=10):
    """Getto ad arco da a a b con freccia h (tubo che segue la parabola), UV v lungo il getto."""
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, t) + Vector((0, 0, 4 * h * t * (1 - t))) for t in (i / k for i in range(k + 1))]
    bm = bmesh.new()
    rings = []
    for j, p in enumerate(pts):
        tg = (pts[min(j + 1, k)] - pts[max(j - 1, 0)]).normalized()
        s = tg.cross(Vector((0, 0, 1)))
        s = s.normalized() if s.length > 1e-4 else Vector((1, 0, 0))
        u = s.cross(tg).normalized()
        rr = r * (0.7 + 0.6 * j / k)
        rings.append([bm.verts.new(p + (s * math.cos(math.tau * i / n) + u * math.sin(math.tau * i / n)) * rr) for i in range(n)])
    for A, B in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    ob = finish(name, bm, mat, R(), (0, 0, 0), (0, 0, 0))
    me = ob.data
    uvl = me.uv_layers.active
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            j, i = divmod(vi, n)
            uvl.data[li].uv = (i / n, j / k)
    return ob


def m_fountain(v):
    """Fontana di Villa Angeli: vasca ottagonale con specchiature, due coppe smerlate su balaustri, zampillo
    a ombrello, quattro delfini che sputano nella vasca; muschio, foglie e monetine. I materiali 'Acqua*',
    'Cascata*', 'Getto*' e 'Schiuma*' in gioco diventano shader animati (view3d.gd, _fontana)."""
    rnd = random.Random(11)
    stone = T('Pietra fontana', 'concrete_floor_worn_001', 0.7, (1.12, 1.06, 0.96))
    dark = T('Pietra scura', 'concrete_floor_worn_001', 0.9, (0.78, 0.76, 0.7))
    moss = P('Muschio', '#3e5626', rough=0.95)
    ph = math.tau / 16                        # una faccia dell'ottagono verso la camera
    # gradino e vasca ottagonali
    lathe('Gradino', [(0.001, 0), (2.5, 0), (2.5, 0.06), (2.44, 0.09), (0.001, 0.09)], dark, n=8, phase=ph, smooth=False)
    lathe('Vasca', [(0.001, 0.09), (2.22, 0.09), (2.22, 0.16), (2.18, 0.2), (2.18, 0.56), (2.3, 0.6), (2.3, 0.72), (1.9, 0.72),
                    (1.9, 0.62), (1.95, 0.58), (1.95, 0.14), (0.001, 0.14)], stone, n=8, phase=ph, smooth=False)
    ap = math.cos(math.pi / 8) * 2.18        # apotema del fianco
    for i in range(8):
        a = ph + math.tau * i / 8 + math.pi / 8
        side = 2 * 2.18 * math.sin(math.pi / 8)
        box(f'Specchiatura{i}', (0.03, side * 0.72, 0.24), dark, (math.cos(a) * (ap + 0.012), math.sin(a) * (ap + 0.012), 0.38),
            rot=(0, 0, a), bevel=0.012)
        for sz in (0.18, 0.62):
            pass
    # muschio sulla base e sull'orlo
    for i in range(14):
        a = rnd.uniform(0, math.tau)
        rr = rnd.uniform(0.06, 0.16)
        ellipsoid(f'Muschio{i}', (rr * 1.6, rr, 0.035), moss, R(), (math.cos(a) * 2.2, math.sin(a) * 2.2, 0.16 if i % 2 else 0.72),
                  rot=(0, 0, a + math.pi / 2), segs=10)
    # fondo, monetine e acqua della vasca
    lathe('Fondo vasca', [(0.001, 0.15), (1.94, 0.15), (1.94, 0.16), (0.001, 0.16)], P('Fondo muschioso', '#24301e', rough=0.9), n=8, phase=ph, smooth=False)
    gold = P('Monetine', '#c8a040', metal=0.8, rough=0.35)
    for i in range(9):
        a, rr = rnd.uniform(0, math.tau), rnd.uniform(1.35, 1.85)
        cylz(f'Moneta{i}', 0.035, 0.006, gold, (math.cos(a) * rr, math.sin(a) * rr, 0.16))
    lathe('Acqua vasca', [(0.001, 0.56), (1.93, 0.56)], P('Acqua vasca', '#1f4a52', rough=0.05), n=8, phase=ph, smooth=False)
    # foglie che galleggiano
    for i in range(7):
        a, rr = rnd.uniform(0, math.tau), rnd.uniform(1.45, 1.85)
        col = rnd.choice(['#6a5a22', '#4a6a24', '#7a4a1a'])
        ellipsoid(f'Foglia{i}', (0.07, 0.04, 0.006), P(f'Foglia {col}', col, rough=0.8), R(), (math.cos(a) * rr, math.sin(a) * rr, 0.566),
                  rot=(0, 0, rnd.uniform(0, math.tau)), segs=8)
    # balaustro centrale e coppa grande smerlata
    lathe('Piedistallo', [(0.001, 0.14), (0.62, 0.14), (0.62, 0.3), (0.5, 0.36), (0.32, 0.44), (0.22, 0.6), (0.2, 0.95), (0.3, 1.1),
                          (0.28, 1.18), (0.16, 1.3), (0.2, 1.36), (0.001, 1.38)], stone, n=32)
    sc = lambda a, j: 1.0 + (0.035 * math.cos(8 * a) if j >= 3 else 0.0)  # noqa: E731  orlo a otto lobi
    lathe('Coppa grande', [(0.001, 1.3), (0.26, 1.33), (0.62, 1.42), (0.96, 1.53), (1.08, 1.6), (1.1, 1.67), (1.02, 1.68), (0.92, 1.62),
                           (0.5, 1.57), (0.001, 1.56)], stone, n=64, wave=sc)
    for i in range(8):        # gocciolatoi sotto i lobi
        a = math.tau * i / 8
        ellipsoid(f'Gocciolatoio{i}', (0.06, 0.05, 0.05), stone, R(), (math.cos(a) * 1.13, math.sin(a) * 1.13, 1.6), segs=10)
    lathe('Acqua coppa', [(0.001, 1.64), (1.0, 1.64)], P('Acqua coppa', '#25525a', rough=0.05), n=48)
    # secondo balaustro, coppa piccola, pigna e zampillo
    lathe('Stelo', [(0.001, 1.56), (0.17, 1.57), (0.12, 1.75), (0.19, 1.9), (0.1, 2.05), (0.15, 2.18), (0.001, 2.2)], stone, n=24)
    lathe('Coppa piccola', [(0.001, 2.15), (0.12, 2.17), (0.35, 2.27), (0.53, 2.36), (0.56, 2.43), (0.5, 2.44), (0.3, 2.37),
                            (0.001, 2.35)], stone, n=48, wave=lambda a, j: 1.0 + (0.04 * math.cos(6 * a) if j >= 3 else 0.0))
    lathe('Acqua coppina', [(0.001, 2.4), (0.49, 2.4)], P('Acqua coppina', '#25525a', rough=0.05), n=32)
    lathe('Vasetto', [(0.001, 2.38), (0.07, 2.39), (0.05, 2.46), (0.09, 2.5), (0.001, 2.52)], stone, n=16)
    ellipsoid('Pigna', (0.08, 0.08, 0.13), stone, R(), (0, 0, 2.62), segs=12)
    # acqua che cade (velo dall'orlo delle coppe, ombrello dello zampillo) e schiuma dove arriva
    cas = P('Cascata', '#cfefff', rough=0.05)
    lathe('Getto zampillo', [(0.025, 2.7), (0.012, 3.02), (0.001, 3.04)], P('Getto zampillo', '#d8f4ff', rough=0.05), n=12)
    curtain('Cascata ombrello', 0.03, 3.02, 0.47, 2.41, cas, n=40, k=10, bulge=0.45)
    curtain('Cascata coppa piccola', 0.565, 2.43, 0.66, 1.65, cas, n=48)
    curtain('Cascata coppa grande', 1.115, 1.66, 1.3, 0.57, cas, n=64)
    foam = P('Schiuma', '#ffffff', rough=0.3)
    torus('Schiuma vasca', 1.3, 0.06, foam, R(), (0, 0, 0.57), sc=(1, 1, 0.4))
    torus('Schiuma coppa', 0.66, 0.035, foam, R(), (0, 0, 1.65), sc=(1, 1, 0.4))
    torus('Schiuma coppina', 0.46, 0.025, foam, R(), (0, 0, 2.41), sc=(1, 1, 0.4))
    # quattro delfini sull'orlo che sputano verso il centro
    for i in range(4):
        a = math.tau * i / 4 + math.pi / 4
        ca, sa = math.cos(a), math.sin(a)
        p = pivot(f'Delfino{i}', R(), (ca * 2.02, sa * 2.02, 0.74)); p.rotation_euler = (0, 0, a + math.pi)
        ellipsoid(f'Delfino{i}', (0.16, 0.09, 0.1), stone, p, (0.02, 0, 0.1), rot=(0, d(-20), 0), segs=14)
        ellipsoid(f'Muso delfino{i}', (0.08, 0.05, 0.045), stone, p, (0.16, 0, 0.06), rot=(0, d(-10), 0), segs=10)
        tube(f'Coda delfino{i}', 0.05, 0.02, 0.2, stone, p, (-0.12, 0, 0.12), rot=(0, d(-35), 0), down=False)
        ellipsoid(f'Pinna delfino{i}', (0.08, 0.012, 0.05), stone, p, (-0.26, 0, 0.3), rot=(0, d(20), 0), segs=8)
        arc(f'Getto delfino{i}', (ca * 1.8, sa * 1.8, 0.82), (ca * 1.42, sa * 1.42, 0.57), 0.22, 0.022,
            P('Getto delfino', '#d8f4ff', rough=0.05))
        torus(f'Schiuma delfino{i}', 0.08, 0.025, foam, R(), (ca * 1.42, sa * 1.42, 0.57), sc=(1, 1, 0.4))


def m_torch(v):
    cylz('Palo', 0.06, 1.9, M('wood'), (0, 0, 0), r2=0.05)
    cylz('Braciere', 0.12, 0.22, P('Ferro', '#2a2420', metal=0.7, rough=0.5), (0, 0, 1.88), r2=0.22)
    ellipsoid('Braci', (0.18, 0.18, 0.08), P('Braci', '#401000', emit=lin('#ff7a1a'), strength=12.0), R(), (0, 0, 2.1), segs=12)
    for k in range(3):
        rod(f'Legaccio{k}', (0, 0, 0.3 + k * 0.5), (0, 0, 0.34 + k * 0.5), 0.07, P('Corda', '#8a6a3a', rough=0.9))


def m_rack(v):
    wd = T('Legno scuro', 'wood_table_worn', 0.8, (0.6, 0.45, 0.35))
    box('Pannello', (2.4, 0.12, 2.5), wd, (0, 0.2, 1.25), bevel=0.02)
    for x in (1.2, -1.2):
        box(f'Montante{x}', (0.12, 0.2, 2.6), wd, (x, 0.18, 1.3), bevel=0.02)
    box('Cimasa', (2.6, 0.25, 0.12), wd, (0, 0.18, 2.6), bevel=0.02)
    box('Mensola', (2.4, 0.2, 0.06), wd, (0, 0.05, 2.1), bevel=0.01)
    st, hd = M('steel'), M('wood')
    # forcone
    cylz('Manico forcone', 0.025, 1.6, hd, (-0.7, 0.0, 0.15))
    box('Testa forcone', (0.36, 0.04, 0.05), st, (-0.7, 0.0, 1.78), bevel=0.01)
    for k in range(4):
        cylz(f'Rebbio{k}', 0.012, 0.42, st, (-0.84 + k * 0.093, 0.0, 1.8), r2=0.004)
    # falce
    cylz('Manico falce', 0.025, 1.8, hd, (0.05, 0.0, 0.1))
    box('Lama falce', (0.9, 0.02, 0.1), st, (0.4, 0.0, 1.85), rot=(0, d(-12), 0), bevel=0.01)
    # badile
    cylz('Manico badile', 0.025, 1.3, hd, (0.75, 0.0, 0.65))
    box('Pala', (0.3, 0.03, 0.4), st, (0.75, 0.0, 0.45), bevel=0.04)
    for k in range(3):
        cylz(f'Barattolo{k}', 0.07, 0.15, P(f'Barattolo {k}', ['#c03a2a', '#3a7a3a', '#d0a020'][k], rough=0.4), (-0.6 + k * 0.5, 0.05, 2.13))


def m_shopdesk(v):
    wd = M('wood')
    box('Bancone', (4.2, 0.9, 1.0), M('planks'), (0, 0, 0.5), bevel=0.03)
    box('Piano', (4.4, 1.05, 0.08), wd, (0, 0, 1.04), bevel=0.02)
    for k in range(5):
        for j in range(1 + k % 3):
            cylz(f'Moneta{k}{j}', 0.08, 0.02, M('gold'), (-1.6 + k * 0.25, -0.2 + (k % 2) * 0.15, 1.08 + j * 0.022))
    box('Cassa', (0.6, 0.5, 0.35), P('Ottone', '#b89a50', metal=0.8, rough=0.35), (1.2, 0.05, 1.25), bevel=0.04)
    box('Display', (0.4, 0.02, 0.12), P('Display verde', '#103010', emit=lin('#5aff7a'), strength=3.0), (1.2, -0.21, 1.38), bevel=0.01)
    cylz('Barattolo', 0.18, 0.35, alpha(P('Vetro', '#d0e8f0', rough=0.05), 0.4), (0.2, 0.1, 1.08))
    rnd = random.Random(1)
    for k in range(8):
        ellipsoid(f'Caramella{k}', (0.05, 0.05, 0.05), P(f'Caramella {k % 3}', ['#ff5fa8', '#ffd23a', '#3ac06a'][k % 3], rough=0.2), R(), (0.2 + rnd.uniform(-0.1, 0.1), 0.1 + rnd.uniform(-0.1, 0.1), 1.14 + k * 0.03), segs=8)
    ellipsoid('Campanello', (0.08, 0.08, 0.06), M('gold'), R(), (-0.6, -0.25, 1.1), segs=12)


def m_wheelrack(v):
    rnd = random.Random(int(v) + 20)
    wd = M('planks')
    for x in (-2.9, -1.0, 1.0, 2.9):
        box(f'Montante{x}', (0.12, 0.9, 2.9), wd, (x, 0, 1.45), bevel=0.02)
    rind = T('Crosta grana', 'concrete_floor_worn_001', 0.6, (1.25, 0.85, 0.35))
    for r, z in enumerate((0.35, 1.25, 2.15)):
        box(f'Ripiano{r}', (6.0, 0.85, 0.05), wd, (0, 0, z), bevel=0.01)
        for k in range(8):
            if rnd.random() < 0.15:
                continue
            cylz(f'Forma{r}{k}', 0.32, 0.24, rind, (-2.6 + k * 0.74, 0, z + 0.025))
    text('Marchio', 'PARMIGIANO REGGIANO', 0.12, P('Marchio', '#5a3a1a'), (0, -0.44, 2.8))
    box('Tabella', (2.4, 0.04, 0.2), P('Tabella', '#f0e4c0'), (0, -0.42, 2.8), bevel=0.01)


def m_vat(v):
    cu = P('Rame', '#c0703a', metal=0.9, rough=0.3)
    loft('Caldaia', [(0.0, 0.5, 0.5, 0), (0.35, 1.2, 1.2, 0), (0.9, 1.5, 1.5, 0), (1.35, 1.55, 1.55, 0)], cu, R(), (0, 0, 0.1))
    torus('Bordo', 1.55, 0.06, cu, R(), (0, 0, 1.45))
    disk('Latte', 1.5, 1.5, 1.47, P('Latte', '#f4ecd0', rough=0.3, sss=0.3))
    cylz('Basamento', 0.65, 0.15, P('Mattone', '#7a4a32', rough=0.8), (0, 0, 0))
    ellipsoid('Cagliata', (0.4, 0.35, 0.05), P('Cagliata', '#fff4c8', rough=0.5), R(), (0.3, 0.2, 1.48), segs=12)
    rod('Spino appoggiato', (1.3, -0.4, 1.4), (1.6, -0.9, 2.3), 0.015, M('steel'))


def m_milkcan(v):
    al = P('Alluminio', '#c8ccd4', metal=0.85, rough=0.3)
    loft('Bidone', [(0, 0.27, 0.27, 0), (0.65, 0.27, 0.27, 0), (0.85, 0.14, 0.14, 0), (1.05, 0.13, 0.13, 0)], al, R())
    cylz('Coperchio', 0.15, 0.08, al, (0, 0, 1.03))
    cylz('Pomello', 0.04, 0.05, al, (0, 0, 1.1))
    for y in (0.27, -0.27):
        torus(f'Maniglia{y}', 0.07, 0.015, al, R(), (0, y, 0.8), rot=(d(90), 0, 0))
    torus('Cerchio', 0.275, 0.015, P('Alluminio scuro', '#8a8e98', metal=0.8), R(), (0, 0, 0.4))


def m_wheel(v):
    rind = T('Crosta grana', 'concrete_floor_worn_001', 0.6, (1.25, 0.85, 0.35))
    cylz('Forma', 0.75, 0.42, rind, (0, 0, 0))
    torus('Scalzo', 0.74, 0.04, rind, R(), (0, 0, 0.21), sc=(1, 1, 2.0))
    disk('Piatto', 0.72, 0.72, 0.425, P('Piatto grana', '#e8c878', rough=0.7))
    text('Puntini', 'PARMIGIANO REGGIANO', 0.075, P('Marchio', '#8a5a2a'), (0, -0.755, 0.21), rot=(d(90), 0, 0), extrude=0.003)


SIGNS = ['TORTELLI', 'GNOCCO FRITTO', 'LAMBRUSCO']


def m_stand(v):
    pl = M('planks')
    box('Banco', (4.8, 0.9, 1.0), pl, (0, 0.1, 0.5), bevel=0.03)
    box('Tovaglia', (5.0, 1.05, 0.04), T('Tovaglia', 'rough_linen', 0.3, (1.5, 1.5, 1.45)), (0, 0.1, 1.02), bevel=0.01)
    food = {'TORTELLI': ('#f0d080', 0.09), 'GNOCCO FRITTO': ('#e8c070', 0.13), 'LAMBRUSCO': ('#4a1a2a', 0.0)}[SIGNS[int(v)]]
    for k in range(6):
        x = -2.0 + k * 0.8
        cylz(f'Piatto{k}', 0.22, 0.02, M('white'), (x, 0.0, 1.04))
        if food[1]:
            for j in range(4):
                ellipsoid(f'Cibo{k}{j}', (food[1], food[1] * 0.7, food[1] * 0.4), P('Cibo', food[0], rough=0.5), R(), (x + 0.08 * math.cos(j * 1.6), 0.08 * math.sin(j * 1.6), 1.08), segs=8)
        else:
            cylz(f'Bottiglia{k}', 0.05, 0.3, P('Vetro scuro vino', '#2a1018', rough=0.1), (x, 0.0, 1.06))
            cylz(f'Collo{k}', 0.02, 0.1, P('Vetro scuro vino', '#2a1018', rough=0.1), (x, 0.0, 1.36))
    for x in (2.35, -2.35):
        for y in (-0.5, 0.6):
            cylz(f'Palo{x}{y}', 0.05, 2.9, M('wood'), (x, y, 0))
    red, wh = P('Rosso tenda', '#d81a2a', rough=0.6), P('Bianco tenda', '#f4f4f4', rough=0.6)
    for k in range(8):
        box(f'Telo{k}', (0.6, 1.4, 0.03), red if k % 2 else wh, (-2.1 + k * 0.6, 0.05, 2.95), rot=(d(-12), 0, 0), bevel=0.005)
        rim = [(-2.4 + k * 0.6, -0.65, 2.82), (-2.1 + k * 0.6, -0.65, 2.45), (-1.8 + k * 0.6, -0.65, 2.82)]
        fan(f'Mantovana{k}', rim[::2], rim[1], red if k % 2 else wh)
    box('Insegna', (3.0, 0.06, 0.5), P('Verde insegna', '#1a7a3a', rough=0.5), (0, -0.7, 3.3), bevel=0.03)
    text('Scritta', SIGNS[int(v)], 0.3, P('Bianco', '#ffffff'), (0, -0.74, 3.3))


def m_longtable(v):
    cloth_ = checker('Tovaglia quadri', '#c82a2a', '#f4f0e8', 18.0)
    box('Tavolo', (5.6, 0.95, 0.05), cloth_, (0, 0, 0.76), bevel=0.01)
    box('Gonna', (5.62, 0.97, 0.25), cloth_, (0, 0, 0.63), bevel=0.01)
    for x in (2.5, -2.5):
        cylz(f'Gamba{x}', 0.04, 0.5, M('steel'), (x, 0, 0))
    for y in (0.85, -0.85):
        box(f'Panca{y}', (5.4, 0.3, 0.05), M('planks'), (0, y, 0.45), bevel=0.01)
        for x in (2.4, -2.4):
            box(f'GambaPanca{x}{y}', (0.05, 0.28, 0.44), M('steel'), (x, y, 0.22), bevel=0.005)
    for k in range(7):
        x = -2.4 + k * 0.8
        for y in (-0.25, 0.25):
            cylz(f'Piatto{k}{y}', 0.16, 0.015, M('white'), (x, y, 0.785))
        if k % 2:
            cylz(f'Bottiglia{k}', 0.045, 0.28, P('Vetro scuro vino', '#2a1018', rough=0.1), (x + 0.3, 0, 0.785))
            cylz(f'Collo{k}', 0.018, 0.1, P('Vetro scuro vino', '#2a1018', rough=0.1), (x + 0.3, 0, 1.06))
        else:
            cylz(f'Bicchiere{k}', 0.035, 0.1, P('Lambrusco', '#6a1a3a', rough=0.05), (x + 0.3, 0.1, 0.785))


def m_speaker(v):
    blk = P('Cassa nera', '#16161a', rough=0.6)
    box('Cassa', (1.4, 1.0, 2.5), blk, (0, 0, 1.25), bevel=0.04)
    for k, (z, r) in enumerate(((0.55, 0.45), (1.55, 0.45))):
        cyly(f'Woofer{k}', r, 0.05, P('Cono', '#333336', rough=0.7), (0, -0.53, z))
        cyly(f'Cupola{k}', r * 0.3, 0.07, P('Cupola', '#4a4a50', rough=0.4, metal=0.3), (0, -0.55, z))
    box('Tromba', (0.7, 0.08, 0.3), P('Tromba', '#2a2a30', rough=0.4), (0, -0.52, 2.2), bevel=0.03)
    for x in (0.7, -0.7):
        box(f'Angolare{x}', (0.06, 1.02, 2.52), M('steel'), (x, 0, 1.25), bevel=0.01)
    box('Led', (0.1, 0.02, 0.04), P('Led blu', '#0a0a30', emit=lin('#3a7aff'), strength=8.0), (0.5, -0.51, 2.38), bevel=0.005)


def m_crate(v):
    pl = M('planks')
    box('Cassa', (1.5, 1.2, 1.2), T('Assi chiare', 'weathered_brown_planks', 1.2, (1.3, 1.1, 0.85)), (0, 0, 0.6), bevel=0.02)
    dk = T('Assi scure', 'weathered_brown_planks', 1.2, (0.7, 0.55, 0.45))
    for z in (0.08, 1.12):
        box(f'Fascia{z}', (1.54, 1.24, 0.14), dk, (0, 0, z), bevel=0.01)
    for x in (0.7, -0.7):
        box(f'Spigolo{x}', (0.14, 1.24, 1.2), dk, (x, 0, 0.6), bevel=0.01)
    box('Diagonale', (1.6, 0.04, 0.14), dk, (0, -0.61, 0.6), rot=(0, d(-33), 0), bevel=0.01)
    text('Scritta', 'FRAGILE', 0.14, P('Rosso stampato', '#a02020', rough=0.9), (0.25, -0.635, 0.85))
    del pl


# ------------------------------------------------------------------ elenco: tipo -> (builder, varianti, animazione)
BUILDERS = {
    'car': (m_car, CAR_COLS + ['burnt']), 'hedge': (m_hedge, ['', 'long']), 'bin': (m_bin, ['']), 'tree': (m_tree, ['']),
    'lamp': (m_lamp, ['']), 'cone': (m_cone, ['']), 'barrier': (m_barrier, ['']), 'bench': (m_bench, ['']),
    'scaffold': (m_scaffold, ['']), 'table': (m_table, ['']), 'slide': (m_slide, ['']), 'swing': (m_swing, ['']),
    'sandbox': (m_sandbox, ['']), 'pond': (m_pond, ['']), 'reeds': (m_reeds, ['']), 'log': (m_log, ['']),
    'shelf': (m_shelf, ['0', '1']), 'freezer': (m_freezer, ['']), 'pallet': (m_pallet, ['']), 'checkout': (m_checkout, ['']),
    'pool': (m_pool, ['', 'boss']), 'chair': (m_chair, ['']), 'deckchair': (m_deckchair, ['']), 'umbrella': (m_umbrella, ['']),
    'desk': (m_desk, ['']), 'cabinet': (m_cabinet, ['']), 'column': (m_column, ['']), 'plant': (m_plant, ['']),
    'fountain': (m_fountain, ['']), 'torch': (m_torch, ['']), 'rack': (m_rack, ['']), 'shopdesk': (m_shopdesk, ['']),
    'wheelrack': (m_wheelrack, ['0', '1']), 'vat': (m_vat, ['']), 'milkcan': (m_milkcan, ['']), 'wheel': (m_wheel, ['']),
    'stand': (m_stand, ['0', '1', '2']), 'longtable': (m_longtable, ['']), 'speaker': (m_speaker, ['']), 'crate': (m_crate, ['']),
}
ANIM = {'swing': 6}


def vkey(t, v):
    if t == 'car':
        return 'p_car_burnt' if v == 'burnt' else f'p_car_{CAR_COLS.index(v)}'
    return f'p_{t}' + (f'_{v}' if v else '')


def frame(scn, co, objs):
    """Inquadra gli oggetti con la camera a 35°: ortho e risoluzione al ppm fisso."""
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type in ('MESH', 'FONT'):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    pts.append(Vector((0, 0, 0)))
    ctr = sum(pts, Vector()) / len(pts)
    co.location = ctr + Vector((0, -math.cos(U.ELEV), math.sin(U.ELEV))) * 60
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    co.data.clip_end = 200
    bpy.context.view_layer.update()
    inv = co.matrix_world.inverted()
    cs = [inv @ p for p in pts]
    cx = (max(c.x for c in cs) + min(c.x for c in cs)) / 2
    cy = (max(c.y for c in cs) + min(c.y for c in cs)) / 2
    co.location = co.matrix_world @ Vector((cx, cy, 0))
    bpy.context.view_layer.update()
    w = (max(c.x for c in cs) - min(c.x for c in cs)) + 0.25
    h = (max(c.y for c in cs) - min(c.y for c in cs)) + 0.25
    rx, ry = math.ceil(w * PPM), math.ceil(h * PPM)
    scn.render.resolution_x, scn.render.resolution_y = rx, ry
    co.data.ortho_scale = max(rx, ry) / PPM
    del dg
    return rx, ry


def run(keys, preview=False, glb=False):
    out = {}
    for t in keys:
        fn, variants = BUILDERS[t]
        for v in variants:
            U.clear()
            co = U.stage()
            pivot('Radice')
            layers = fn(v) or {vkey(t, v): None}
            if glb:
                import glb_export as GX
                base = next(k for k in layers if not k.endswith('_top'))
                top = [p for k, ps in layers.items() if k.endswith('_top') for p in (ps or [])]
                n = ANIM.get(t, 0)
                anims = {'idle': n} if n else None
                if anims:
                    GX.bake_anims(list(U.PIV.values()), anims, lambda a, i, n: swing_pose(i, n))
                out[base] = GX.export(base, U.COLL, anims, {'kind': 'prop', 'top': top})
                continue
            scn = bpy.context.scene
            allobjs = [o for o in U.COLL.objects]
            for key, pref in layers.items():
                for o in allobjs:
                    vis = pref is None or any(o.name.startswith(p) for p in pref) or (o.parent and o.parent.type == 'EMPTY' and o.parent.name != 'Radice' and any(o.parent.name.startswith(p) for p in pref))
                    o.hide_render = not vis
                shown = [o for o in allobjs if not o.hide_render]
                rx, ry = frame(scn, co, shown)
                n = ANIM.get(t, 1)
                if preview:
                    scn.render.film_transparent = False
                    scn.render.filepath = os.path.join(U.ART, 'anteprime', key + '.png')
                    bpy.ops.render.render(write_still=True)
                    scn.render.film_transparent = True
                else:
                    for i in range(n):
                        if t == 'swing':
                            swing_pose(i, n)
                        bpy.context.view_layer.update()
                        scn.render.filepath = os.path.join(U.OUT, key, f'idle_{i}.png')
                        bpy.ops.render.render(write_still=True)
                    feet = world_to_camera_view(scn, co, Vector((0, 0, 0)))
                    meta = {'feet': [round(feet.x * rx, 1), round((1 - feet.y) * ry, 1)], 'ppm': round(PPM, 2), 'anims': {'idle': n}}
                    json.dump(meta, open(os.path.join(U.OUT, key, 'meta.json'), 'w'))
                out[key] = [rx, ry]
    if glb:
        import glb_export as GX
        GX.write_index()
    return {'ok': True, 'sizes': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(BUILDERS)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv, glb='--glb' in argv)))
