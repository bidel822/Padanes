"""Cornici 3D delle stanze di Padanes: quello che sta intorno al pavimento (muri, siepi, barricate,
strade e stanze vicine), modellato in Blender per dare profondità ai livelli.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/cornici.py -- [zona...] [--fast]

Coordinate di gioco: la stanza va da (0, 0) a (1600, 1000), 1 m = 35 unità. Gli oggetti hanno misure reali
ma sono *posizionati* con la y di terra allungata di 1/sin(35°): con la camera a 35° (quella degli oggetti
di scena) il terreno torna 1:1 con il pavimento del gioco e le altezze salgono come negli sprite.
Esce, a 0,8 pixel per unità:
  assets/cornici/<zona>.webp         tutta la cornice + ombre e occlusione sul pavimento (dentro la stanza è trasparente)
  assets/cornici/<zona>_fronte.webp  solo gli oggetti del lato sud, da disegnare sopra i personaggi
Immagine: x di gioco da XA a XB, y di schermo da YA a YB.
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, plain, cloth, lin, d  # noqa: E402
from props import box, cylz, rod, M  # noqa: E402

UPM, S = 35.0, 0.8
E = math.radians(35)
SE, CE = math.sin(E), math.cos(E)
XA, XB, YA, YB = -560, 2160, -340, 1240
RW, RH = 1600, 1000
FRONT_Y, FRONT_V = 975, 860       # oggetti con il bordo nord oltre FRONT_Y vanno nello strato davanti; ritaglio da FRONT_V
GATE = (720, 880)                 # varco d'ingresso nel muro sud
DST = os.path.join(os.path.dirname(U.ART), 'assets', 'cornici')
TMP = os.path.join(U.ART, 'cornici_tmp')
PAV = os.path.join(os.path.dirname(U.ART), 'assets', 'pavimenti')
P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731


def gx(x):
    return x / UPM


def gy(y):
    return -y / (UPM * SE)


def R():
    return U.PIV['Radice']


# ------------------------------------------------------------------ posa di modelli
N = [0]
SPOTS = []


def place(fn, x, y, rot=0.0, s=1.0, arg=None):
    """Costruisce fn() sotto un perno messo in (x, y) di gioco, ruotato di rot gradi."""
    N[0] += 1
    p = pivot(f'I{N[0]}', None, (gx(x), gy(y), 0))
    p.rotation_euler = (0, 0, math.radians(rot)); p.scale = (s, s, s)
    old = U.PIV['Radice']; U.PIV['Radice'] = p
    try:
        fn(arg) if arg is not None else fn()
    finally:
        U.PIV['Radice'] = old
    SPOTS.append((x, y))
    return p


def prop(kind, v=''):
    fn = PR.BUILDERS[kind][0]
    return lambda *_: fn(v)


def free(x, y, r):
    return all(math.hypot(x - a, y - b) > r for a, b in SPOTS)


def scatter(rng, items, n, regions, mind=110, rot=(0, 360)):
    """items = [(builder, peso)], regions = [(x0, y0, x1, y1)]."""
    tot = sum(w for _, w in items)
    tries = 0
    while n > 0 and tries < 400:
        tries += 1
        x0, y0, x1, y1 = rng.choice(regions)
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        if not free(x, y, mind):
            continue
        k = rng.uniform(0, tot)
        for fn, w in items:
            k -= w
            if k <= 0:
                break
        place(fn, x, y, rng.uniform(*rot) if isinstance(rot, tuple) else rot)
        n -= 1


# ------------------------------------------------------------------ materiali
def pav(name, tint=(1, 1, 1), rough=0.85):
    """Lo stesso motivo del pavimento di gioco (assets/pavimenti), ripetuto in unità di gioco."""
    key = f'Pav {name} {tint}'
    if key in U.MATS:
        return U.MATS[key]
    m = bpy.data.materials.new(key)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    im = nt.nodes.new('ShaderNodeTexImage')
    im.image = bpy.data.images.load(os.path.join(PAV, name + '.webp'), check_existing=True)
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mix.inputs['Factor'].default_value = 1.0
    mix.inputs['B'].default_value = (*tint, 1)
    nt.links.new(im.outputs['Color'], mix.inputs['A'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.18; nz.inputs['Detail'].default_value = 4
    geo = nt.nodes.new('ShaderNodeNewGeometry'); nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    rmp = nt.nodes.new('ShaderNodeMapRange'); rmp.inputs['To Min'].default_value = 0.72; rmp.inputs['To Max'].default_value = 1.08
    rmp.inputs['From Min'].default_value = 0.35; rmp.inputs['From Max'].default_value = 0.65
    nt.links.new(nz.outputs['Fac'], rmp.inputs['Value'])
    mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
    nt.links.new(mix.outputs['Result'], mul.inputs['A']); nt.links.new(rmp.outputs['Result'], mul.inputs['B'])
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    m['tile'] = im.image.size[:]
    U.MATS[key] = m
    return m


def ground(name, x0, y0, x1, y1, mat, z=0.0, color=None):
    """Rettangolo di terreno in coordinate di gioco; UV = motivo del pavimento alla stessa scala del gioco."""
    tw, th = mat.get('tile', (100, 100))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((gx(x), gy(y), z)) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    f = bm.faces.new(vs)
    for lp in f.loops:
        X, Y = lp.vert.co.x * UPM, -lp.vert.co.y * UPM * SE
        lp[uv].uv = (X / tw, 1 - Y / th)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); U.COLL.objects.link(ob); ob.parent = R()
    return ob


def ink():
    return P('Taglio muro', '#16121a', rough=0.9)


# ------------------------------------------------------------------ segmenti (muri, siepi, recinzioni)
def segment(x0, y0, x1, y1):
    """Perno al centro del segmento di gioco, asse locale x lungo il segmento; ritorna (perno, lunghezza in m)."""
    a, b = Vector((gx(x0), gy(y0))), Vector((gx(x1), gy(y1)))
    c, v = (a + b) / 2, b - a
    N[0] += 1
    p = pivot(f'S{N[0]}', None, (c.x, c.y, 0))
    p.rotation_euler = (0, 0, math.atan2(v.y, v.x))
    return p, v.length


def build_on(p, fn, L):
    old = U.PIV['Radice']; U.PIV['Radice'] = p
    try:
        fn(L)
    finally:
        U.PIV['Radice'] = old


def run_wall(x0, y0, x1, y1, kind, **kw):
    p, L = segment(x0, y0, x1, y1)
    build_on(p, lambda L: WALLS[kind](L, random.Random(int(x0 * 7 + y0 * 3 + x1)), **kw), L)
    return p


def w_brick(L, rng, h=1.0, hedge=False, fence=False, cap='#cfc6b4', mat=None):
    box('Muretto', (L, 0.32, h), mat or M_('brick'), (0, 0, h / 2), bevel=0.02)
    box('Copertina', (L + 0.06, 0.42, 0.08), P(f'Copertina {cap}', cap, rough=0.7), (0, 0, h + 0.04), bevel=0.02)
    n = max(1, int(L / 3.2))
    for k in range(n + 1):
        x = -L / 2 + k * L / n
        box(f'Pilastrino{k}', (0.42, 0.44, h + 0.22), mat or M_('brick'), (x, 0, (h + 0.22) / 2), bevel=0.02)
        box(f'Cappello{k}', (0.5, 0.52, 0.08), P(f'Copertina {cap}', cap, rough=0.7), (x, 0, h + 0.26), bevel=0.02)
    if hedge:
        leaf = M('leaf')
        box('Siepe', (L, 0.75, 0.9), leaf, (0, -0.55, 0.45), bevel=0.22)
        for k in range(int(L / 0.45)):
            ellipsoid(f'Ciuffo{k}', (0.32, 0.38, 0.26), leaf, R(), (-L / 2 + 0.25 + k * 0.45, -0.55 + rng.uniform(-0.1, 0.1), 0.88 + rng.uniform(-0.05, 0.08)), segs=10)
    if fence:
        ir = P('Ferro verde', '#2a4a34', metal=0.6, rough=0.45)
        for k in range(int(L / 0.16)):
            cylz(f'Sbarra{k}', 0.014, 0.85, ir, (-L / 2 + 0.08 + k * 0.16, 0, h + 0.08))
        for z in (h + 0.2, h + 0.86):
            box(f'Corrente{z:.2f}', (L, 0.04, 0.04), ir, (0, 0, z), bevel=0.005)


def w_hedge(L, rng, h=1.2, w=0.9):
    leaf = M('leaf')
    box('Siepe', (L, w, h), leaf, (0, 0, h / 2), bevel=0.3)
    for k in range(int(L / 0.42)):
        ellipsoid(f'Ciuffo{k}', (0.34, 0.42, 0.3), leaf, R(), (-L / 2 + 0.22 + k * 0.42, rng.uniform(-0.15, 0.15), h + rng.uniform(-0.08, 0.06)), segs=10)
        if rng.random() < 0.5:
            ellipsoid(f'Lato{k}', (0.3, 0.2, 0.3), leaf, R(), (-L / 2 + 0.22 + k * 0.42, -w / 2, rng.uniform(0.3, h - 0.2)), segs=8)


def w_iron(L, rng, h=1.5, col='#1e2a22'):
    ir = P(f'Ferro {col}', col, metal=0.6, rough=0.45)
    box('Cordolo', (L, 0.3, 0.3), M('concrete'), (0, 0, 0.15), bevel=0.02)
    for k in range(int(L / 0.14)):
        x = -L / 2 + 0.07 + k * 0.14
        cylz(f'Sbarra{k}', 0.012, h, ir, (x, 0, 0.3))
        cylz(f'Punta{k}', 0.025, 0.07, P('Punta dorata', '#b89a40', metal=0.8, rough=0.3), (x, 0, 0.3 + h), r2=0.001)
    for z in (0.45, h + 0.15):
        box(f'Corrente{z:.2f}', (L, 0.05, 0.05), ir, (0, 0, z), bevel=0.005)
    for k in range(int(L / 2.5) + 1):
        box(f'Palo{k}', (0.1, 0.1, h + 0.4), ir, (-L / 2 + k * L / max(1, int(L / 2.5)), 0, 0.3 + (h + 0.1) / 2), bevel=0.01)


def w_site(L, rng):
    """Recinzione da cantiere: pannelli di rete su piedi di cemento, telo arancio."""
    mesh = P('Rete cantiere', '#a8b0b4', metal=0.7, rough=0.4)
    n = max(1, round(L / 3.4)); pw = L / n
    for k in range(n):
        x = -L / 2 + pw * (k + 0.5)
        for s in (-1, 1):
            cylz(f'Tubo{k}{s}', 0.025, 2.0, mesh, (x + s * pw / 2 * 0.97, 0, 0.12))
            box(f'Piede{k}{s}', (0.6, 0.22, 0.14), M('concrete'), (x + s * pw / 2 * 0.97, 0, 0.07), bevel=0.02)
        for z in (0.14, 2.1):
            box(f'Telaio{k}{z}', (pw * 0.97, 0.04, 0.04), mesh, (x, 0, z), bevel=0.005)
        for j in range(int(pw / 0.2)):
            box(f'Filo{k}_{j}', (0.012, 0.012, 1.95), mesh, (x - pw / 2 + 0.1 + j * 0.2, 0, 1.12), bevel=0.002)
        if rng.random() < 0.7:
            box(f'Telo{k}', (pw * 0.9, 0.02, 0.9), P('Telo arancio', '#e8601a', rough=0.7), (x, -0.03, 0.95 + rng.uniform(-0.1, 0.3)), bevel=0.005)


def w_wood(L, rng, h=1.2, col='#6a5034'):
    pl = cloth(f'Assi {col}', 'polyhaven_weathered_brown_planks', 1.0, tuple(1.3 * c / max(lin(col)) * 0.6 for c in lin(col)))
    for k in range(int(L / 2.0) + 1):
        box(f'Palo{k}', (0.16, 0.16, h + 0.2), pl, (-L / 2 + k * L / max(1, int(L / 2.0)), 0, (h + 0.2) / 2), bevel=0.02)
    for z in (0.3, h * 0.62, h):
        box(f'Asse{z:.2f}', (L, 0.06, 0.2), pl, (0, -0.1, z), rot=(0, d(rng.uniform(-0.6, 0.6)), 0), bevel=0.01)


def w_inner(L, rng, h=2.6, lower='#e8eef0', upper='#d8d0c0', band=1.3, tiles=True):
    """Muro interno in sezione (come in uno spaccato): rivestimento in basso, intonaco sopra, taglio scuro in cima."""
    low = cloth(f'Rivestimento {lower}', 'polyhaven_floor_tiles_06', 0.5, tuple(1.4 * c for c in lin(lower))) if tiles else P(f'Zoccolo {lower}', lower, rough=0.5)
    box('Basso', (L, 0.36, band), low, (0, 0, band / 2), bevel=0.01)
    box('Alto', (L, 0.32, h - band), cloth(f'Intonaco {upper}', 'polyhaven_painted_plaster_wall', 1.3, tuple(1.4 * c for c in lin(upper))), (0, 0, band + (h - band) / 2), bevel=0.01)
    box('Taglio', (L + 0.02, 0.4, 0.06), ink(), (0, 0, h + 0.03), bevel=0.005)


def w_balustrade(L, rng, col='#d8ccb4'):
    st = cloth(f'Pietra {col}', 'polyhaven_concrete_floor_worn_001', 0.9, tuple(1.3 * c for c in lin(col)))
    box('Zoccolo', (L, 0.5, 0.2), st, (0, 0, 0.1), bevel=0.03)
    box('Corrimano', (L, 0.42, 0.14), st, (0, 0, 0.95), bevel=0.04)
    for k in range(int(L / 0.34)):
        cylz(f'Balaustro{k}', 0.09, 0.75, st, (-L / 2 + 0.17 + k * 0.34, 0, 0.2), r2=0.06)
    for k in range(int(L / 3.0) + 1):
        box(f'Pilastro{k}', (0.5, 0.55, 1.15), st, (-L / 2 + k * L / max(1, int(L / 3.0)), 0, 0.575), bevel=0.03)


def w_bags(L, rng, rows=3):
    bag = P('Sacchi', '#a8905e', rough=0.95)
    for r in range(rows):
        n = int(L / 0.62)
        for k in range(n - r):
            x = -L / 2 + 0.31 + k * 0.62 + r * 0.31
            ellipsoid(f'Sacco{r}_{k}', (0.33, 0.24, 0.14), bag, R(), (x, rng.uniform(-0.03, 0.03), 0.13 + r * 0.24), rot=(0, 0, d(rng.uniform(-6, 6))), segs=12)


def w_reeds(L, rng):
    st = P('Canna', '#8a8a4a', rough=0.8)
    tip = P('Pennacchio', '#6a4a2a', rough=0.9)
    for k in range(int(L * 9)):
        x, y = rng.uniform(-L / 2, L / 2), rng.uniform(-0.6, 0.6)
        h = rng.uniform(1.4, 2.3)
        rod(f'Canna{k}', (x, y, 0), (x + rng.uniform(-0.25, 0.25), y + rng.uniform(-0.15, 0.15), h), 0.016, st)
        if k % 3 == 0:
            ellipsoid(f'Spiga{k}', (0.04, 0.04, 0.13), tip, R(), (x, y, h - 0.05), segs=8)


WALLS = {'mattoni': w_brick, 'siepe': w_hedge, 'ferro': w_iron, 'cantiere': w_site, 'legno': w_wood,
         'interno': w_inner, 'balaustra': w_balustrade, 'sacchi': w_bags, 'canne': w_reeds}


def M_(k):
    return {'brick': lambda: cloth('Mattoni', 'polyhaven_red_brick', 1.0, (1.05, 0.95, 0.9))}[k]()


def ring(kind, gap=True, side_x=(-28, 1628), bottom_y=1028, **kw):
    """Muri sui tre lati: sinistra, destra e sud (con il varco d'ingresso)."""
    run_wall(side_x[0], -10, side_x[0], bottom_y, kind, **kw)
    run_wall(side_x[1], bottom_y, side_x[1], -10, kind, **kw)   # verso opposto: il lato locale -y resta fuori
    if gap:
        run_wall(side_x[0], bottom_y, GATE[0], bottom_y, kind, **kw)
        run_wall(GATE[1], bottom_y, side_x[1], bottom_y, kind, **kw)
    else:
        run_wall(side_x[0], bottom_y, side_x[1], bottom_y, kind, **kw)


def gate_posts(col='#cfc6b4', h=1.5, mat=None):
    for x in GATE:
        place(lambda: (box('Pilastro', (0.6, 0.6, h), mat or M_('brick'), (0, 0, h / 2), bevel=0.03),
                       box('Cappello', (0.72, 0.72, 0.1), P(f'Copertina {col}', col, rough=0.7), (0, 0, h + 0.05), bevel=0.02),
                       ellipsoid('Boccia', (0.17, 0.17, 0.17), P(f'Copertina {col}', col, rough=0.7), R(), (0, 0, h + 0.25), segs=12)), x, 1028)


# ------------------------------------------------------------------ oggetti di contorno
def sandbags_pile():
    w_bags(2.4, random.Random(N[0]), rows=3)


def pallet_stack():
    rng = random.Random(N[0])
    for k in range(rng.randint(2, 5)):
        N[0] += 1
        p = pivot(f'Bancale{N[0]}', R(), (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), k * 0.16))
        p.rotation_euler = (0, 0, d(rng.uniform(-12, 12)))
        old = U.PIV['Radice']; U.PIV['Radice'] = p
        PR.m_pallet('')
        U.PIV['Radice'] = old


def crates():
    rng = random.Random(N[0])
    PR.m_crate('')
    if rng.random() < 0.6:
        N[0] += 1
        p = pivot(f'Cassa{N[0]}', R(), (rng.uniform(-0.2, 0.2), 0.1, 1.22)); p.rotation_euler = (0, 0, d(rng.uniform(-25, 25)))
        old = U.PIV['Radice']; U.PIV['Radice'] = p; PR.m_crate(''); U.PIV['Radice'] = old


def tires():
    rub = M('rubber')
    rng = random.Random(N[0])
    for k in range(rng.randint(2, 4)):
        U.torus(f'Gomma{k}', 0.3, 0.12, rub, R(), (rng.uniform(-0.05, 0.05), 0, 0.12 + k * 0.23))


def barrel():
    rng = random.Random(N[0])
    col = rng.choice(['#2a5a8a', '#8a2a2a', '#4a6a2a', '#c87a1a'])
    cylz('Fusto', 0.3, 0.9, cloth(f'Fusto {col}', 'polyhaven_green_metal_rust', 0.6, tuple(1.4 * c for c in lin(col))), (0, 0, 0))
    for z in (0.3, 0.6):
        U.torus(f'Cerchio{z}', 0.305, 0.02, M('dark'), R(), (0, 0, z))
    if rng.random() < 0.4:
        ellipsoid('Fiamma', (0.2, 0.2, 0.35), P('Fuoco', '#ff8a2a', emit=lin('#ff8a2a'), strength=8), R(), (0, 0, 1.05), segs=10)


def bush():
    rng = random.Random(N[0])
    leaf = M('leaf')
    for k in range(rng.randint(3, 6)):
        ellipsoid(f'Cespo{k}', (rng.uniform(0.4, 0.7), rng.uniform(0.4, 0.7), rng.uniform(0.35, 0.6)), leaf, R(),
                  (rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), rng.uniform(0.25, 0.5)), segs=12)


def tree(s=1.0):
    return lambda: PR.m_tree('')


def poplar():
    rng = random.Random(N[0])
    cylz('Tronco', 0.18, 2.0, M('bark'), (0, 0, 0), r2=0.12)
    leaf = cloth('Pioppo', 'polyhaven_leafy_grass', 0.9, (0.3, 0.7, 0.28))
    ellipsoid('Chioma', (0.9, 0.85, 3.2), leaf, R(), (0, 0, 4.2), segs=16)
    for k in range(5):
        ellipsoid(f'Fronda{k}', (0.6, 0.6, 1.2), leaf, R(), (rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), rng.uniform(2.6, 6.0)), segs=12)


def house(w=8.0, dep=7.0, col='#d8b890', rot_roof=False):
    """Casetta vista dal retro: muri intonacati, tetto a capanna di coppi, finestre e grondaia."""
    rng = random.Random(N[0])
    eave = rng.uniform(5.2, 6.4)
    pl = cloth(f'Intonaco {col}', 'polyhaven_painted_plaster_wall', 1.5, tuple(min(1.6, x * 1.25 / 0.7) for x in lin(col)))
    box('Corpo', (w, dep, eave), pl, (0, 0, eave / 2), bevel=0.03)
    rise = 1.8
    a = math.atan2(rise, dep / 2)
    Ls = (dep / 2 + 0.45) / math.cos(a)
    tiles = cloth('Coppi', 'ambientcg_RoofingTiles014A', 1.2, (1.0, 1.0, 1.0))
    for s in (-1, 1):
        box(f'Falda{s}', (w + 0.7, Ls, 0.16), tiles, (0, s * Ls / 2 * math.cos(a), eave + rise - Ls / 2 * math.sin(a) + 0.1), rot=(-s * a, 0, 0), bevel=0.02)
    box('Colmo', (w + 0.7, 0.32, 0.2), tiles, (0, 0, eave + rise + 0.12), bevel=0.06)
    for sx in (-1, 1):
        bm = bmesh.new()
        vs = [bm.verts.new((sx * w / 2, y, z)) for y, z in ((-dep / 2, eave), (dep / 2, eave), (0, eave + rise))]
        bm.faces.new(vs if sx > 0 else list(reversed(vs)))
        U.finish(f'Timpano{sx}', bm, pl, R(), (0, 0, 0), (0, 0, 0), smooth=False)
    glass_on = P('Finestra accesa', '#2a1a08', emit=lin('#ffd27a'), strength=2.0)
    glass_off = P('Vetro scuro', '#10141c', rough=0.08, metal=0.2)
    shut = P(f'Persiana {rng.randrange(2)}', ['#3a6a3a', '#7a4a2a'][rng.randrange(2)], rough=0.6)
    for k in range(2):
        for fl in (1.2, 3.8):
            x = -w / 2 + w * (0.27 + k * 0.46)
            lit = rng.random() < 0.3
            box(f'Vetro{k}{fl}', (1.0, 0.05, 1.3), glass_on if lit else glass_off, (x, -dep / 2 - 0.02, fl + 0.65), bevel=0.01)
            for s in (-1, 1):
                box(f'Persiana{k}{fl}{s}', (0.5, 0.05, 1.34), shut, (x + s * 0.78, -dep / 2 - 0.04, fl + 0.65), bevel=0.01)
            box(f'Davanzale{k}{fl}', (1.24, 0.2, 0.06), P('Pietra davanzale', '#d8d0c0', rough=0.7), (x, -dep / 2 - 0.1, fl - 0.04), bevel=0.01)
    box('Zoccolo', (w + 0.02, dep + 0.02, 0.6), P('Zoccolo', '#7a6e62', rough=0.8), (0, 0, 0.3), bevel=0.01)
    cylz('Pluviale', 0.06, eave, P('Rame', '#a8683a', metal=0.7, rough=0.4), (w / 2 - 0.15, -dep / 2 - 0.12, 0))


def block(w=10.0, dep=8.0, h=9.0, col='#c8a07a', arcade=False):
    """Palazzo da centro storico: tetto a padiglione basso, finestre con persiane, portico opzionale."""
    rng = random.Random(N[0])
    pl = cloth(f'Intonaco {col}', 'polyhaven_painted_plaster_wall', 1.5, tuple(min(1.6, x * 1.25 / 0.7) for x in lin(col)))
    box('Corpo', (w, dep, h), pl, (0, 0, h / 2), bevel=0.03)
    tiles = cloth('Coppi', 'ambientcg_RoofingTiles014A', 1.2, (1.0, 1.0, 1.0))
    box('Tetto', (w + 0.8, dep + 0.8, 0.5), tiles, (0, 0, h + 0.25), bevel=0.3)
    box('Tetto2', (w - 1.5, dep - 1.5, 0.6), tiles, (0, 0, h + 0.75), bevel=0.3)
    box('Cornicione', (w + 0.5, dep + 0.5, 0.25), P('Cornicione', '#e8dcc0', rough=0.7), (0, 0, h - 0.1), bevel=0.04)
    glass_on = P('Finestra accesa', '#2a1a08', emit=lin('#ffd27a'), strength=2.0)
    glass_off = P('Vetro scuro', '#10141c', rough=0.08, metal=0.2)
    shut = P('Persiana verde', '#3a5a3a', rough=0.6)
    n = max(2, int(w / 2.4))
    for fl in ([3.6, 6.4] if h > 8 else [3.2]):
        for k in range(n):
            x = -w / 2 + w * (k + 0.5) / n
            lit = rng.random() < 0.25
            box(f'Vetro{k}{fl}', (0.9, 0.05, 1.5), glass_on if lit else glass_off, (x, -dep / 2 - 0.02, fl + 0.75), bevel=0.01)
            for s in (-1, 1):
                box(f'Persiana{k}{fl}{s}', (0.45, 0.05, 1.52), shut, (x + s * 0.7, -dep / 2 - 0.04, fl + 0.75), bevel=0.01)
    if arcade:
        for k in range(n + 1):
            x = -w / 2 + w * k / n
            box(f'Pilastro{k}', (0.5, 0.5, 2.8), pl, (x, -dep / 2 - 1.5, 1.4), bevel=0.03)
        box('Portico', (w, 3.2, 0.4), pl, (0, -dep / 2 - 1.5, 3.0), bevel=0.03)


def string_lights(x0, y0, x1, y1, h=4.2):
    """Fila di lampadine colorate tra due pali."""
    pole = P('Palo legno', '#5a4030', rough=0.8)
    for x, y in ((x0, y0), (x1, y1)):
        place(lambda: cylz('Palo', 0.08, h, pole, (0, 0, 0)), x, y)
    a, b = Vector((gx(x0), gy(y0), h)), Vector((gx(x1), gy(y1), h))
    n = int((b - a).length / 0.6)
    cols = ['#ff6ad0', '#8ad8ff', '#ffe14a', '#7aff7a']
    prev = a
    for k in range(1, n + 1):
        t = k / n
        p = a.lerp(b, t); p.z -= math.sin(math.pi * t) * 0.9
        rod(f'Filo{N[0]}_{k}', tuple(prev), tuple(p), 0.008, P('Filo', '#111111'))
        c = cols[k % 4]
        ellipsoid(f'Lampadina{N[0]}_{k}', (0.07, 0.07, 0.09), P(f'Lampadina {c}', c, emit=lin(c), strength=12), R(), (p.x, p.y, p.z - 0.1), segs=8)
        prev = p
    N[0] += 1


def bleachers(L=8.0, steps=4):
    seat = P('Gradino', '#d8dce4', rough=0.6)
    cols = ['#2a7ac0', '#e8e8e8', '#c83a3a']
    for k in range(steps):
        box(f'Gradone{k}', (L, 0.9, 0.45 * (k + 1)), seat, (0, k * 0.9, 0.225 * (k + 1)), bevel=0.02)
        for j in range(int(L / 0.55)):
            box(f'Seggiolino{k}_{j}', (0.42, 0.4, 0.08), P(f'Seggiolino {cols[k % 3]}', cols[k % 3], rough=0.4), (-L / 2 + 0.3 + j * 0.55, k * 0.9 - 0.1, 0.45 * (k + 1) + 0.06), bevel=0.02)


def lockers(n=6):
    for k in range(n):
        col = ['#3a8ac0', '#2a6a9a'][k % 2]
        box(f'Armadietto{k}', (0.5, 0.5, 1.9), P(f'Lamiera {col}', col, metal=0.5, rough=0.35), (-n * 0.26 + k * 0.52, 0, 0.95), bevel=0.01)
        for z in (0.6, 1.5):
            box(f'Feritoie{k}{z}', (0.3, 0.02, 0.12), P('Feritoia', '#16202a'), (-n * 0.26 + k * 0.52, -0.26, z), bevel=0.003)


def hay():
    rng = random.Random(N[0])
    st = cloth('Paglia', 'polyhaven_rough_linen', 0.25, (1.5, 1.2, 0.55))
    for k in range(rng.randint(1, 3)):
        box(f'Balla{k}', (1.2, 0.6, 0.5), st, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0.25 + k * 0.5), rot=(0, 0, d(rng.uniform(-15, 15))), bevel=0.06)


def stall(col='#c83a3a'):
    pl = M('planks')
    box('Banco', (2.6, 1.0, 1.0), pl, (0, 0, 0.5), bevel=0.03)
    for x in (-1.25, 1.25):
        for y in (-0.45, 0.45):
            cylz(f'Palo{x}{y}', 0.04, 2.4, M('dark'), (x, y, 0))
    cloth_m = P(f'Telo {col}', col, rough=0.7)
    for k in range(6):
        box(f'Tendone{k}', (2.8 / 6, 1.3, 0.05), cloth_m if k % 2 else M('white'), (-1.4 + 2.8 / 12 + k * 2.8 / 6, 0, 2.45), rot=(d(10), 0, 0), bevel=0.01)


def pen(L=6.0):
    w_wood(L, random.Random(N[0]), h=1.0, col='#5a4228')


def pig_trough():
    box('Mangiatoia', (2.0, 0.6, 0.4), M('planks'), (0, 0, 0.2), bevel=0.03)
    box('Brodaglia', (1.8, 0.45, 0.04), P('Brodaglia', '#6a7a2a', rough=0.3), (0, 0, 0.38), bevel=0.01)


def straw():
    st = cloth('Paglia', 'polyhaven_rough_linen', 0.25, (1.5, 1.2, 0.55))
    rng = random.Random(N[0])
    for k in range(5):
        ellipsoid(f'Paglia{k}', (rng.uniform(0.5, 0.9), rng.uniform(0.4, 0.7), 0.2), st, R(), (rng.uniform(-0.6, 0.6), rng.uniform(-0.4, 0.4), 0.08), segs=10)


def cart():
    mesh = P('Carrello', '#b8bcc4', metal=0.8, rough=0.3)
    box('Cesto', (0.95, 0.55, 0.5), alpha(P('Rete carrello', '#b8bcc4', metal=0.8, rough=0.3), 0.6), (0, 0, 0.75), bevel=0.02)
    box('Fondo', (0.95, 0.55, 0.03), mesh, (0, 0, 0.5), bevel=0.01)
    rod('Maniglia', (-0.5, -0.3, 1.05), (-0.5, 0.3, 1.05), 0.02, P('Maniglia rossa', '#d82020'))
    for x in (-0.4, 0.4):
        for y in (-0.22, 0.22):
            rod(f'Gamba{x}{y}', (x, y, 0.08), (x * 0.9, y, 0.5), 0.015, mesh)
            ellipsoid(f'Ruota{x}{y}', (0.05, 0.02, 0.05), M('rubber'), R(), (x, y, 0.05), segs=8)


def alpha(m, a):
    return PR.alpha(m, a)


def water(x0, y0, x1, y1):
    ground('Acqua', x0, y0, x1, y1, P('Acqua lago', '#1a3a3a', rough=0.05, metal=0.1), z=-0.15)


# ------------------------------------------------------------------ zone
SIDES = [(-540, -20, -60, 1000), (1660, -20, 2140, 1000)]
SIDE_NEAR = [(-260, 40, -80, 980), (1680, 40, 1860, 980)]
BOTTOM = [(-540, 1080, 680, 1400), (920, 1080, 2140, 1400)]
BOTTOM_NEAR = [(-60, 1090, 660, 1220), (940, 1090, 1660, 1220)]
CORNERS = [(-540, -340, -80, -40), (1680, -340, 2140, -40)]


def outer(mat):
    """Terreno sotto tutta la cornice (la stanza lo copre con il proprio pavimento)."""
    ground('Suolo', XA - 100, YA - 300, XB + 100, 1700, mat, z=-0.02)


def z_resid(rng):
    outer(pav('prato', (0.8, 0.85, 0.8)))
    for x0, x1 in ((XA - 100, -40), (1640, XB + 100)):
        ground('Strada', x0, 170, x1, 850, pav('asfalto'), z=0.0)
        ground('Marciapiede N', x0, -60, x1, 170, pav('marciapiede'), z=0.06)
        ground('Marciapiede S', x0, 850, x1, 1000, pav('marciapiede'), z=0.06)
    ground('Vialetto', GATE[0], 1000, GATE[1], 1700, pav('marciapiede'), z=0.03)
    # muretti con siepe sui marciapiedi, barricata sulla strada
    for sx in (-28, 1628):
        a, b = ((-10, 170), (850, 1028)) if sx < 0 else ((170, -10), (1028, 850))
        run_wall(sx, a[0], sx, a[1], 'mattoni', hedge=True)
        run_wall(sx, b[0], sx, b[1], 'mattoni', hedge=True)
        run_wall(sx - 10, 190, sx - 10, 830, 'sacchi')
        place(prop('car', 'burnt'), sx - 70 if sx < 0 else sx + 70, 330, 75 if sx < 0 else -70)
        place(prop('barrier'), sx - 60 if sx < 0 else sx + 60, 560, 90)
        place(prop('car', '#2a5ab0' if sx < 0 else '#d0a020'), sx - 80 if sx < 0 else sx + 80, 730, 100 if sx < 0 else -95)
        for y in (480, 640):
            place(prop('cone'), sx - 30 if sx < 0 else sx + 30, y + rng.uniform(-20, 20))
        place(pallet_stack, sx - 40 if sx < 0 else sx + 40, 440, rng.uniform(0, 90))
        place(barrel, sx - 130 if sx < 0 else sx + 130, 600)
    run_wall(-28, 1028, GATE[0], 1028, 'mattoni', hedge=True)
    run_wall(GATE[1], 1028, 1628, 1028, 'mattoni', hedge=True)
    gate_posts()
    for x in (-200, 1800):
        for y in (40, 920):
            place(prop('lamp'), x, y)
    scatter(rng, [(prop('car', c), 1) for c in PR.CAR_COLS] + [(prop('car', 'burnt'), 1)], 4, [(-520, 260, -220, 760), (1820, 260, 2120, 760)], mind=150, rot=(80, 100))
    scatter(rng, [(prop('bin'), 2), (bush, 2), (prop('tree'), 2)], 6, [(-520, -40, -120, 140), (1720, -40, 2120, 140), (-520, 880, -120, 990), (1720, 880, 2120, 990)], mind=120, rot=(-10, 10))
    for k, x in enumerate((-300, 300, 1300, 1900)):
        run_wall(x - 230, 1180, x + 230, 1180, 'legno', h=1.0, col='#8a6a48')
    scatter(rng, [(prop('tree'), 4), (bush, 3), (prop('bin'), 1), (prop('car', '#d8d8d0'), 1)], 14, BOTTOM_NEAR + BOTTOM, mind=130, rot=(-15, 15))
    for x in (-320, 1920):
        place(lambda: house(9.0, 8.0, '#c8a890'), x, -170)


def z_piazza(rng):
    outer(pav('ciottoli', (0.85, 0.85, 0.85)))
    ring('cantiere')
    gate_posts('#d8ccb4', 1.2, cloth('Pietra', 'polyhaven_concrete_floor_worn_001', 0.9, (1.2, 1.1, 0.95)))
    for sx, s in ((-28, -1), (1628, 1)):
        for y in (180, 520, 860):
            place(prop('scaffold'), sx + s * 150, y, 90)
        for y in (330, 700):
            place(prop('cone'), sx + s * 40, y)
        place(prop('barrier'), sx + s * 60, 420, 90)
        place(pallet_stack, sx + s * 70, 600)
        place(sandbags_pile, sx + s * 60, 950, 90)
    for x, c in ((-330, '#c8a07a'), (1930, '#d8b08a')):
        place(lambda: block(12, 9, 10, c, arcade=True), x, 520, 90 if x < 0 else -90)
        place(lambda: block(10, 9, 9, '#b88a6a'), x, -150)
    for k, x in enumerate((-300, 200, 640, 960, 1400, 1900)):
        place(lambda: block(11, 8, 6, ['#c89a6a', '#d8b890', '#b87a5a'][k % 3], arcade=True), x, 1440)
    scatter(rng, [(prop('table'), 2), (prop('bench'), 1), (prop('lamp'), 1), (barrel, 1)], 8, BOTTOM_NEAR, mind=140, rot=(-20, 20))
    scatter(rng, [(prop('table'), 2), (prop('cone'), 1), (crates, 1)], 4, [(-200, 60, -110, 940), (1710, 60, 1800, 940)], mind=140)


def z_parco(rng, lake):
    outer(pav('erba' if lake else 'prato', (0.85, 0.9, 0.85)))
    if lake:
        water(XA - 100, 1110, XB + 100, 1700)
        run_wall(-30, -10, -30, 1020, 'canne'); run_wall(1630, -10, 1630, 1020, 'canne')
        run_wall(-30, 1040, GATE[0] - 20, 1040, 'canne'); run_wall(GATE[1] + 20, 1040, 1630, 1040, 'canne')
        # pontile verso il lago
        place(lambda: [box(f'Asse{k}', (0.35, 2.4, 0.08), M('planks'), (-1.6 + k * 0.4, 0, 0.12), bevel=0.01) for k in range(9)]
              + [cylz(f'Palo{k}', 0.1, 0.9, M('planks'), (x, y, -0.6)) for k, (x, y) in enumerate(((-1.6, -1.1), (1.6, -1.1), (-1.6, 1.1), (1.6, 1.1)))], 800, 1150)
        place(lambda: PR.m_log(''), 400, 1080, 10)
        place(lambda: PR.m_log(''), 1250, 1085, -20)
        scatter(rng, [(lambda: w_reeds(2.0, random.Random(N[0])), 2), (prop('log'), 1)], 8, [(-520, 1150, 2120, 1350)], mind=160, rot=(0, 0))
        scatter(rng, [(prop('tree'), 3), (poplar, 2), (bush, 3), (prop('reeds'), 2)], 22, SIDES + CORNERS, mind=120, rot=(-20, 20))
    else:
        ring('ferro', col='#2a5a3a')
        gate_posts('#e0d8c0', 1.8)
        for sx, s in ((-28, -1), (1628, 1)):
            run_wall(sx + s * 70, -10, sx + s * 70, 1000, 'siepe')
        scatter(rng, [(prop('slide'), 1), (prop('swing'), 1), (prop('bench'), 2), (prop('lamp'), 1)], 6, [(-520, 100, -220, 940), (1820, 100, 2120, 940)], mind=230, rot=(80, 100))
        scatter(rng, [(prop('tree'), 4), (poplar, 1), (bush, 3)], 14, SIDES + CORNERS, mind=130, rot=(-20, 20))
        scatter(rng, [(prop('tree'), 3), (bush, 3), (prop('bench'), 1), (prop('lamp'), 1)], 12, BOTTOM_NEAR + BOTTOM, mind=140, rot=(-10, 10))
    for x in (-200, 1800):
        place(prop('lamp'), x, 980)


def z_caseificio(rng):
    outer(pav('piastrelle_caseificio', (0.9, 0.9, 0.88)))
    ring('interno', lower='#e8e4d8', upper='#d8cbb0')
    gate_posts('#a03a2a', 2.2, P('Stipite', '#c8c0b0', rough=0.6))
    for sx, s in ((-28, -1), (1628, 1)):
        for k, y in enumerate((150, 430, 710)):
            place(prop('wheelrack', str(k % 2)), sx + s * 230, y)
        for y in (260, 560, 820):
            place(prop('vat'), sx + s * 420, y)
        scatter(rng, [(prop('milkcan'), 3), (prop('wheel'), 2), (crates, 1)], 5, [(sx + s * 60 - 40, 60, sx + s * 60 + 40, 960)], mind=110)
    for k, x in enumerate((-260, 260, 560, 1040, 1340, 1860)):
        place(prop('vat'), x, 1250)
    scatter(rng, [(prop('milkcan'), 3), (prop('wheel'), 2)], 8, BOTTOM_NEAR, mind=100)


def z_super(rng, boss=False):
    outer(pav('terrazzo', (0.9, 0.9, 0.92)))
    ring('interno', lower='#c8ccd4', upper='#e8ecf0', tiles=False)
    gate_posts('#d82020', 2.2, P('Stipite rosso', '#d82020', rough=0.5))
    for sx, s in ((-28, -1), (1628, 1)):
        for k, y in enumerate((120, 360, 600, 840)):
            place(prop('shelf', str(k % 2)), sx + s * 260, y)
        scatter(rng, [(cart, 3), (prop('pallet'), 1), (crates, 1)], 5, [(sx + s * 70 - 30, 60, sx + s * 70 + 30, 960)], mind=120)
    for x in (-260, 240, 520, 1080, 1360, 1860):
        place(prop('checkout'), x, 1200)
    scatter(rng, [(cart, 3), (prop('pallet'), 1)], 6, BOTTOM_NEAR, mind=110)


def z_piscina(rng):
    outer(pav('piastrelle_piscina', (0.9, 0.95, 1.0)))
    ring('interno', lower='#bfe6f0', upper='#e8f0f0', band=1.6)
    gate_posts('#1a7ab0', 2.2, P('Stipite blu', '#1a7ab0', rough=0.4))
    for sx, s in ((-28, -1), (1628, 1)):
        for y in (260, 720):
            place(lambda: bleachers(9.0, 4), sx + s * 230, y, -90 if s < 0 else 90)
        place(lambda: lockers(8), sx + s * 60, 520, -90 if s < 0 else 90)
        scatter(rng, [(prop('plant'), 2), (prop('chair'), 1)], 3, [(sx + s * 60 - 20, 60, sx + s * 60 + 20, 980)], mind=140)
    scatter(rng, [(prop('deckchair'), 3), (prop('umbrella'), 2), (prop('plant'), 1)], 12, BOTTOM_NEAR + BOTTOM, mind=130, rot=(-20, 20))


def z_sagra(rng):
    outer(pav('ghiaia', (0.85, 0.82, 0.8)))
    ring('legno', col='#7a5a3a')
    gate_posts('#ffe14a', 2.0, M('planks'))
    string_lights(GATE[0], 1028, GATE[1], 1028, 3.6)
    for sx, s in ((-28, -1), (1628, 1)):
        for k, y in enumerate((160, 520, 880)):
            place(lambda: stall(['#c83a3a', '#2a7ac0', '#e8a82a'][k]), sx + s * 230, y, -90 if s < 0 else 90)
        string_lights(sx + s * 110, 40, sx + s * 110, 980)
        scatter(rng, [(hay, 2), (prop('longtable'), 2), (prop('speaker'), 1), (barrel, 1)], 6, [(sx + s * 90 - 40, 60, sx + s * 90 + 40, 960), (sx + s * 400 - 80, 60, sx + s * 400 + 80, 960)], mind=150, rot=(80, 100))
    scatter(rng, [(prop('longtable'), 3), (hay, 1), (prop('stand', '0'), 1), (prop('stand', '1'), 1)], 8, BOTTOM_NEAR + BOTTOM, mind=170, rot=(-5, 5))
    scatter(rng, [(prop('tree'), 2), (poplar, 2)], 6, CORNERS, mind=150)


def z_comune(rng):
    outer(pav('marmo_chiaro', (0.85, 0.82, 0.78)))
    ring('interno', lower='#8a3a2a', upper='#e0d4b8', tiles=False, band=1.0)
    gate_posts('#d8a82a', 2.4, P('Stipite marmo', '#e8dcc0', rough=0.4))
    for sx, s in ((-28, -1), (1628, 1)):
        for y in (180, 520, 860):
            place(prop('desk'), sx + s * 200, y, -90 if s < 0 else 90)
            place(prop('cabinet'), sx + s * 60, y + 120, -90 if s < 0 else 90)
            place(prop('plant'), sx + s * 60, y - 60)
        for y in (330, 700):
            place(prop('column'), sx + s * 420, y)
    for x in (-300, 200, 560, 1040, 1400, 1900):
        place(prop('bench'), x, 1180)
    scatter(rng, [(prop('plant'), 2), (prop('cabinet'), 1), (prop('desk'), 1)], 6, BOTTOM_NEAR, mind=160, rot=(-5, 5))


def z_porcilaia(rng):
    outer(pav('fango', (0.85, 0.85, 0.8)))
    ring('legno', col='#5a4228')
    gate_posts('#c8ff5a', 1.6, M('planks'))
    for sx, s in ((-28, -1), (1628, 1)):
        for y in (240, 620):
            run_wall(sx + s * 240, y - 160, sx + s * 240, y + 160, 'legno', h=1.0, col='#5a4228')
            run_wall(sx + s * 60, y + 170, sx + s * 240, y + 170, 'legno', h=1.0, col='#5a4228')
            place(pig_trough, sx + s * 150, y, 90)
            place(straw, sx + s * 120, y - 80)
        scatter(rng, [(crates, 2), (prop('log'), 1), (barrel, 1), (hay, 2)], 6, [(sx + s * 380 - 80, 60, sx + s * 380 + 80, 960)], mind=150)
    scatter(rng, [(crates, 2), (hay, 2), (straw, 1), (prop('torch'), 1)], 10, BOTTOM_NEAR + BOTTOM, mind=130)


def z_villa(rng):
    outer(pav('prato', (0.85, 0.9, 0.82)))
    for sx in (-28, 1628):
        run_wall(sx, -10, sx, 1028, 'siepe', h=1.4, w=1.1)
    run_wall(-28, 1028, GATE[0], 1028, 'siepe', h=1.4, w=1.1)
    run_wall(GATE[1], 1028, 1628, 1028, 'siepe', h=1.4, w=1.1)
    gate_posts('#e0d0b0', 1.8, cloth('Mattoni', 'polyhaven_red_brick', 1.0, (1.05, 0.95, 0.9)))
    scatter(rng, [(prop('tree'), 3), (poplar, 2), (bush, 2), (hay, 1), (prop('torch'), 1)], 22, SIDES + CORNERS + BOTTOM, mind=130, rot=(-20, 20))


ZONES = {'resid': z_resid, 'piazza': z_piazza, 'florida': lambda r: z_parco(r, False), 'sanlorenzo': lambda r: z_parco(r, True),
         'caseificio': z_caseificio, 'super': z_super, 'piscina': z_piscina, 'sagra': z_sagra, 'comune': z_comune,
         'porcilaia': z_porcilaia, 'villa': z_villa}


# ------------------------------------------------------------------ scena e render
def scene_setup(fast):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Cielo'); scn.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (0.55, 0.6, 0.75, 1); bg.inputs['Strength'].default_value = 0.45
    sun = bpy.data.lights.new('Luna', 'SUN'); sun.energy = 2.2; sun.angle = d(14); sun.color = (1.0, 0.95, 0.88)
    so = bpy.data.objects.new('Luna', sun); scn.collection.objects.link(so)
    so.rotation_euler = (d(38), 0, d(-125))   # da sud-ovest: le ombre di muro ovest e muro sud cadono nella stanza
    cam = bpy.data.cameras.new('Cornice'); cam.type = 'ORTHO'
    co = bpy.data.objects.new('Cornice', cam); scn.collection.objects.link(co); scn.camera = co
    fwd = Vector((0, CE, -SE)); up = Vector((0, SE, CE))
    xc = gx((XA + XB) / 2); vc = -((YA + YB) / 2) / UPM
    co.location = Vector((xc, 0, 0)) + up * vc - fwd * 150
    co.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    cam.ortho_scale = (XB - XA) / UPM; cam.clip_end = 400
    r = scn.render
    r.resolution_x = round((XB - XA) * S); r.resolution_y = round((YB - YA) * S); r.resolution_percentage = 100
    r.engine = 'CYCLES'
    scn.cycles.samples = 24 if fast else 96
    scn.cycles.use_denoising = True
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA'):
            try:
                prefs.compute_device_type = t; prefs.get_devices()
                for dv in prefs.devices:
                    dv.use = True
                scn.cycles.device = 'GPU'
                break
            except TypeError:
                continue
    except Exception:
        pass
    r.film_transparent = True
    scn.view_settings.view_transform = 'Standard'
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    return scn, co


def interior():
    """Pavimento della stanza: cattura solo le ombre; più un muro nord invisibile che fa ombra in alto."""
    bm = bmesh.new()
    vs = [bm.verts.new((gx(x), gy(y), 0.001)) for x, y in ((0, RH), (RW, RH), (RW, 0), (0, 0))]
    bm.faces.new(vs)
    me = bpy.data.meshes.new('Stanza'); bm.to_mesh(me); bm.free()
    me.materials.append(P('Pavimento stanza', '#808080', rough=1.0))
    ob = bpy.data.objects.new('Stanza', me); U.COLL.objects.link(ob)
    ob.is_shadow_catcher = True
    nord = box('Facciata ombra', (gx(RW + 120), 6.0, 9.0), P('Ombra', '#404040'), (gx(RW / 2), gy(-10) + 3.0, 4.5), bevel=0.0)
    nord.visible_camera = False
    return ob


def northmost_game_y(o):
    ys = [(o.matrix_world @ Vector(c)).y for c in o.bound_box]
    return -max(ys) * UPM * SE


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def run(keys, fast=False):
    out = {}
    os.makedirs(TMP, exist_ok=True)
    for key in keys:
        U.clear(); N[0] = 0; SPOTS.clear()
        scn, co = scene_setup(fast)
        pivot('Radice')
        ZONES[key](random.Random(hash(key) % 1000 + 7))
        catcher = interior()
        bpy.context.view_layer.update()
        render(os.path.join(TMP, key + '.png'))
        # strato davanti: solo ciò che sta a sud del bordo della stanza
        meshes = [o for o in U.COLL.objects if o.type in ('MESH', 'FONT')]
        catcher.hide_render = True
        n_front = 0
        for o in meshes:
            if o is catcher:
                continue
            front = northmost_game_y(o) > FRONT_Y and o.name != 'Suolo' and not o.name.startswith(('Strada', 'Marciapiede', 'Vialetto', 'Acqua'))
            o.visible_camera = front
            n_front += front
        r = scn.render
        r.use_border = True; r.use_crop_to_border = False
        r.border_min_x, r.border_max_x = 0.0, 1.0
        r.border_min_y, r.border_max_y = 0.0, (YB - FRONT_V) / (YB - YA) + 0.01
        render(os.path.join(TMP, key + '_fronte.png'))
        r.use_border = False
        out[key] = {'objs': len(meshes), 'front': n_front,
                    'tris': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in meshes if o.type == 'MESH')}
    return {'ok': True, 'zones': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(ZONES)
    print('@@JSON@@' + json.dumps(run(keys, fast='--fast' in argv)))
