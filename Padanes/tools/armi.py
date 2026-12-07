"""Armi di Padanes modellate in Blender e renderizzate di profilo, come sprite da ruotare in gioco.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/armi.py -- [id...]
Ogni arma punta verso +x con l'impugnatura nell'origine ("piedi" dello sprite = punto da cui ruota);
+z è il "sopra" (y negativa sul canvas). Le misure sono in unità di gioco (35 per metro), come in
drawHeldWeapon (js/draw.js). Camera laterale quasi in piano, 4 px per unità.
Fotogrammi in art/sprites_tmp/w_<id>/, poi: python tools/pack_sprites.py --dst assets/armi w_...
"""
import bpy, json, math, os, random, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, torus, plain, lin, d  # noqa: E402
from props import box, rod, alpha, M  # noqa: E402

PXU = 4.0               # pixel per unità di gioco
PPM = PXU * 35          # pixel per metro
ELEV = math.radians(14)  # camera appena sopra l'orizzonte
P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
E = lambda name, col, s=2.0: plain(name, lin(col), emit=lin(col), strength=s, rough=0.3)  # noqa: E731
R = lambda: U.PIV['Radice']  # noqa: E731


def steel():
    return P('Acciaio', '#d0d8e2', metal=0.55, rough=0.28)


def wood():
    return P('Legno manico', '#8a5a2a', rough=0.55)


def handle(x0, x1, r=1.9, mat=None, name='Manico'):
    """Manico cilindrico lungo x."""
    return rod(name, (x0, 0, 0), (x1, 0, 0), r, mat or wood())


def grip_wrap(x0, x1, r=2.3, col='#2a2a30'):
    for k in range(int((x1 - x0) / 2.2)):
        torus(f'Nastro{k}', r - 0.3, 0.45, P('Nastro', col, rough=0.8), R(), (x0 + 1 + k * 2.2, 0, 0), rot=(0, d(90), 0))


def plate(name, pts, th, mat, y=0.0, smooth=False):
    """Lastra piana nel piano xz (punti (x, z)), spessa th lungo y."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new((x, -th / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, th, 0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return U.finish(name, bm, mat, R(), (0, y, 0), (0, 0, 0), smooth=smooth)


# ------------------------------------------------------------------ mischia
def w_badile():
    handle(-3, 34)
    box('Impugnatura', (3, 6, 9), wood(), (-4, 0, 0), bevel=1.2)
    tube('Gorbia', 2.4, 3.4, 6, P('Ferro scuro', '#5a5e66', metal=0.8, rough=0.4), R(), (30, 0, 0), rot=(0, d(90), 0), down=False)
    plate('Pala', [(35, -9), (50, -8), (55, -3), (55.5, 0), (55, 3), (50, 8), (35, 9)], 1.4, steel())
    plate('Filo', [(53, -6.5), (55.6, -2.5), (56, 0), (55.6, 2.5), (53, 6.5), (54.5, 0)], 1.6, P('Filo lucido', '#e8eef6', metal=1.0, rough=0.08))
    for k in range(3):
        box(f'Ruggine{k}', (2.5, 1.6, 1.6), P('Ruggine', '#8a4a20', rough=0.9), (38 + k * 4, 0, -6 + k * 5), bevel=0.4)


def w_forcone():
    handle(-6, 44, 1.8)
    tube('Gorbia', 2.2, 3, 5, P('Ferro scuro', '#5a5e66', metal=0.8, rough=0.4), R(), (40, 0, 0), rot=(0, d(90), 0), down=False)
    rod('Traversa', (45, 0, -8.6), (45, 0, 8.6), 1.3, steel())
    for zz in (-8, 0, 8):
        rod(f'Rebbio{zz}', (45, 0, zz), (58, 0, zz * 1.05), 1.15, steel())
        tube(f'Punta{zz}', 1.15, 0.1, 4, steel(), R(), (58, 0, zz * 1.05), rot=(0, d(90), 0), down=False)


def w_falce():
    handle(-4, 42, 1.8, P('Legno scuro', '#5a3a24', rough=0.6))
    rod('Maniglia', (12, 0, 0), (12, 0, -7), 1.4, P('Legno scuro', '#5a3a24', rough=0.6))
    # lama curva: dal codolo (40, 0) verso l'alto e all'indietro fino a (18, 34)
    pts_out, pts_in = [], []
    for k in range(13):
        t = k / 12
        ox = (1 - t) ** 2 * 40 + 2 * (1 - t) * t * 54 + t * t * 18
        oz = (1 - t) ** 2 * 0 + 2 * (1 - t) * t * 22 + t * t * 34
        ix = (1 - t) ** 2 * 35 + 2 * (1 - t) * t * 44 + t * t * 18
        iz = (1 - t) ** 2 * 0 + 2 * (1 - t) * t * 18 + t * t * 34
        pts_out.append((ox, oz)); pts_in.append((ix, iz))
    plate('Lama', pts_out + list(reversed(pts_in[1:-1])), 1.0, P('Lama falce', '#d0d8e4', metal=0.6, rough=0.22))
    plate('Filo', [(x + 0.6, z) for x, z in pts_out[2:11]] + [(x - 0.8, z) for x, z in reversed(pts_out[2:11])], 1.2,
          P('Filo lucido', '#f4f8ff', metal=1.0, rough=0.06))
    box('Ghiera', (4, 4, 4), P('Ferro scuro', '#5a5e66', metal=0.8), (39, 0, 0), bevel=0.8)


def w_mestolo():
    handle(-4, 36, 1.5, steel())
    ellipsoid('Pomello', (2.2, 2.2, 2.2), steel(), R(), (-4, 0, 0), segs=12)
    loft('Coppa', [(-5, 3, 3, 0), (-2, 9, 8, 0), (2, 11, 9.5, 0), (3.5, 11, 9.5, 0)], P('Rame', '#c87a4a', metal=0.9, rough=0.3), R(), (45, 0, 0), rot=(0, d(-90), 0))
    loft('Polenta', [(2.6, 9.8, 8.5, 0), (3.6, 9.8, 8.5, 0)], P('Polenta', '#ffcc33', rough=0.5), R(), (45, 0, 0), rot=(0, d(-90), 0))
    tube('Collo', 1.5, 1.2, 8, steel(), R(), (35, 0, 0), rot=(0, d(80), 0), down=False)


def w_motosega(frame=0):
    org = P('Plastica arancio', '#e8601a', rough=0.4)
    box('Motore', (22, 13, 16), org, (3, 0, 0), bevel=2.5)
    box('Coperchio', (12, 13.5, 6), P('Plastica nera', '#222226', rough=0.5), (0, 0, 7), bevel=1.5)
    rod('Maniglia', (-2, 0, 9), (10, 0, 11), 1.6, P('Plastica nera', '#222226', rough=0.5))
    box('Avviamento', (4, 4, 4), P('Plastica nera', '#222226'), (-8, 0, 2), bevel=1)
    box('Barra', (42, 2.5, 9), P('Barra', '#9aa4ae', metal=0.85, rough=0.3), (35, 0, 0), bevel=1.2)
    ellipsoid('Punta barra', (4.5, 1.25, 4.5), P('Barra', '#9aa4ae', metal=0.85, rough=0.3), R(), (56, 0, 0), segs=14)
    ch = P('Catena', '#3a3a40', metal=0.8, rough=0.35)
    for k in range(18):
        x = 16 + k * 2.3 + (1.15 if frame % 2 else 0)
        for zz in (5.2, -5.2):
            box(f'Dente{k}{zz}', (1.4, 3, 1.8), ch, (x, 0, zz), rot=(0, d(18 if zz > 0 else -18), 0), bevel=0.25)
    text = PR.text('Marca', 'TULLIO', 3.2, P('Scritta', '#ffffff'), (4, -6.6, -2))


def w_spino(frame=0):
    handle(-4, 34, 1.6, steel())
    box('Impugnatura', (12, 4, 4), wood(), (2, 0, 0), bevel=1.5)
    wire = P('Filo spino', '#d8e0e8', metal=0.95, rough=0.15)
    for k in range(5):
        a = d(k * 36) + frame * d(18)
        torus(f'Spira{k}', 6.5, 0.45, wire, R(), (46, 0, 0), rot=(a, 0, 0), sc=(1.9, 1, 1))
    ellipsoid('Nodo', (2, 2, 2), steel(), R(), (34, 0, 0), segs=10)
    for k in range(4):
        ellipsoid(f'Cagliata{k}', (1.6, 1.4, 1.3), P('Cagliata', '#fff4d8', rough=0.7), R(), (44 + k * 3, 1, -3 + (k % 2) * 6), segs=8)


def w_fisarmonica():
    red = P('Celluloide rossa', '#d02a6a', rough=0.25)
    box('Cassa sinistra', (12, 14, 26), red, (12, 0, 0), bevel=1.5)
    box('Cassa destra', (12, 14, 26), red, (46, 0, 0), bevel=1.5)
    for k in range(9):
        box(f'Mantice{k}', (2.0, 13, 24), P('Mantice chiaro' if k % 2 else 'Mantice scuro', '#e8e0d0' if k % 2 else '#2a2a30', rough=0.7), (19.5 + k * 2.4, 0, 0), bevel=0.3)
    for k in range(5):
        box(f'Tasto{k}', (7, 1, 3.2), M('white'), (12, -7.2, 9 - k * 4.4), bevel=0.4)
        if k < 4:
            box(f'Tasto nero{k}', (5, 1.2, 1.8), P('Nero', '#111111'), (11, -7.6, 6.8 - k * 4.4), bevel=0.3)
    for k in range(6):
        ellipsoid(f'Bottone{k}', (1.1, 0.6, 1.1), P('Madreperla', '#f4f0ff', rough=0.15), R(), (46 + (k % 2) * 3 - 1.5, -7.2, 8 - k * 3.2), segs=8)
    for x in (12, 46):
        box(f'Bordo{x}', (12.4, 14.4, 1.6), P('Cromo', '#e0e4ea', metal=1.0, rough=0.12), (x, 0, 13), bevel=0.5)
    box('Cinghia', (3, 2, 30), P('Cuoio', '#6a3a1a', rough=0.7), (6, 7, 0), bevel=0.6)


def w_mannaia():
    handle(-5, 26, 2.2, P('Manico nero', '#2a1a12', rough=0.45))
    for x in (2, 14):
        ellipsoid(f'Rivetto{x}', (0.9, 2.5, 0.9), P('Ottone', '#d8a840', metal=0.9), R(), (x, 0, 0), segs=8)
    plate('Lama', [(22, -3), (50, -3), (53, 2), (52, 24), (24, 25), (22, 18)], 1.6, P('Lama mannaia', '#d8e0e8', metal=0.55, rough=0.25))
    plate('Filo', [(49.5, -3.2), (53.6, 2), (52.6, 24.2), (51.6, 24), (52.4, 2), (49, -2.6)], 1.8, P('Filo lucido', '#f4f8ff', metal=1.0, rough=0.06))
    ellipsoid('Foro', (2.6, 1.0, 2.6), P('Foro', '#151518'), R(), (29, 0, 21), segs=12)
    blood = P('Sangue', '#9a0a1a', rough=0.15)
    for k, (x, z, r) in enumerate(((42, 9, 3.0), (45, 13, 2.0), (39, 6, 1.6), (47, 8, 1.4), (43, 16, 1.1))):
        ellipsoid(f'Sangue{k}', (r, 1.1, r * 0.8), blood, R(), (x, 0, z), segs=10)


def w_remo():
    handle(-10, 46, 1.8, P('Legno remo', '#9a6a3a', rough=0.5))
    box('Impugnatura', (7, 4.4, 4.4), P('Legno scuro', '#5a3a24'), (-9, 0, 0), bevel=1.6)
    pts = [(44, 0)] + [(58 + 16 * math.cos(a), 7.5 * math.sin(a)) for a in [d(-170 + 340 * k / 20) for k in range(21)]]
    plate('Pala', [(44, -1.5)] + pts[1:] + [(44, 1.5)], 1.6, P('Legno remo', '#b87a44', rough=0.45), smooth=False)
    rod('Costola', (44, 0, 0), (72, 0, 0), 1.2, P('Legno scuro', '#8a5a2a'))
    box('Fascia', (3, 3.6, 15.4), P('Vernice', '#2a6ab0', rough=0.4), (64, 0, 0), bevel=0.4)


# ------------------------------------------------------------------ distanza
def w_fionda():
    wd = P('Legno fionda', '#6a4a2a', rough=0.5)
    rod('Impugnatura', (2, 0, 0), (17, 0, 0), 2.0, wd)
    grip_wrap(3, 13, 2.4, '#8a2a1a')
    for s in (1, -1):
        rod(f'Ramo{s}', (16, 0, 0), (24, 0, 7.5 * s), 1.6, wd)
        ellipsoid(f'Nodo{s}', (1.8, 1.8, 1.8), wd, R(), (24, 0, 7.5 * s), segs=10)
        rod(f'Elastico{s}', (24, 0, 7.5 * s), (9, 0, 1.8 * s), 0.55, P('Elastico', '#d84a2a', rough=0.5))
    ellipsoid('Tasca', (2.2, 1.6, 3), P('Cuoio', '#6a3a1a', rough=0.7), R(), (8.5, 0, 0), segs=10)
    ellipsoid('Sasso', (2, 2, 1.8), P('Sasso', '#a8a298', rough=0.9), R(), (8, -0.6, 0), segs=10)


def w_sparachiodi():
    yel = P('Plastica gialla', '#e0b020', rough=0.4)
    box('Corpo', (22, 8, 9), yel, (15, 0, 0), bevel=2)
    box('Impugnatura', (6, 7, 12), P('Gomma nera', '#2a2a2e', rough=0.7), (10, 0, -8), rot=(0, d(-12), 0), bevel=1.5)
    box('Grilletto', (1.5, 2, 4), P('Rosso', '#c81a1a'), (14, 0, -6), bevel=0.4)
    box('Caricatore', (16, 3, 4), P('Acciaio', '#9aa4ae', metal=0.85), (22, 0, -6.5), bevel=0.6)
    for k in range(7):
        rod(f'Chiodo{k}', (16 + k * 2, 0, -8.8), (16 + k * 2, 0, -4.6), 0.35, steel())
    tube('Ugello', 2.6, 1.8, 6, P('Acciaio', '#9aa4ae', metal=0.85), R(), (26, 0, 1), rot=(0, d(90), 0), down=False)
    box('Batteria', (6, 8.4, 5), P('Plastica nera', '#222226'), (6, 0, -14), rot=(0, d(-12), 0), bevel=1)
    PR.text('Marca', 'NAIL', 2.6, P('Scritta', '#1a1a1a'), (15, -4.2, 1))


def w_cotechini():
    br = P('Lamiera bruna', '#7a5a3a', metal=0.5, rough=0.5)
    tube('Canna', 6.5, 6.5, 20, br, R(), (1, 0, 0), rot=(0, d(90), 0), down=False)
    torus('Bocca', 6.3, 1.1, P('Ferro scuro', '#4a4038', metal=0.7), R(), (21, 0, 0), rot=(0, d(90), 0))
    torus('Fascia', 6.6, 0.8, P('Ferro scuro', '#4a4038', metal=0.7), R(), (6, 0, 0), rot=(0, d(90), 0))
    box('Impugnatura', (5, 5, 10), wood(), (8, 0, -9), rot=(0, d(-15), 0), bevel=1.5)
    loft('Cotechino', [(-6, 4.2, 4.2, 0), (0, 5, 5, 0), (7, 4.6, 4.6, 0), (9, 2, 2, 0)], P('Cotechino', '#d06a7a', rough=0.45, sss=0.2), R(), (19, 0, 0), rot=(0, d(90), 0))
    rod('Spago', (27.5, 0, 0), (29.5, 0, 1.5), 0.4, P('Spago', '#e8d8b0'))
    for k in range(4):
        ellipsoid(f'Lardello{k}', (0.6, 0.5, 0.6), P('Lardo', '#f8c8d0'), R(), (20 + k * 2, -4.6, -1 + (k % 2) * 2), segs=6)


def w_balestra():
    wd = P('Legno balestra', '#6a4a2a', rough=0.5)
    box('Teniere', (32, 4, 5), wd, (14, 0, 0), bevel=1.2)
    box('Calcio', (10, 4.4, 9), wd, (-1, 0, -3), rot=(0, d(-10), 0), bevel=1.5)
    box('Staffa', (2, 2, 6), P('Ferro scuro', '#4a4a52', metal=0.8), (31, 0, 0), bevel=0.4)
    bow = P('Arco', '#5a3a20', rough=0.45)
    pts = [(22 + 8 * (1 - (z / 14) ** 2), z) for z in [-14 + 28 * k / 14 for k in range(15)]]
    for k in range(len(pts) - 1):
        rod(f'Arco{k}', (pts[k][0], 0, pts[k][1]), (pts[k + 1][0], 0, pts[k + 1][1]), 1.3 - 0.5 * abs(pts[k][1]) / 14, bow)
    for s in (1, -1):
        rod(f'Corda{s}', (22, 0, 14 * s), (6, 0, 0), 0.35, P('Corda', '#eeeeee'))
    rod('Dardo', (6, -2.6, 0), (32, -2.6, 0), 0.6, wood())
    tube('Punta dardo', 1.0, 0.1, 3, steel(), R(), (32, -2.6, 0), rot=(0, d(90), 0), down=False)
    for s in (1, -1):
        plate(f'Impennatura{s}', [(6, 0), (10, 0), (8, 2.2 * s)], 0.3, P('Penna', '#c8ffb0'), y=-2.6)


def w_lanciaforme():
    br = P('Legno botte', '#7a5430', rough=0.55)
    box('Culla', (26, 12, 12), br, (12, 0, 0), bevel=2)
    for x in (4, 20):
        box(f'Cerchio{x}', (1.5, 12.6, 12.6), P('Ferro scuro', '#4a4a52', metal=0.8), (x, 0, 0), bevel=0.5)
    box('Impugnatura', (5, 5, 10), wood(), (8, 0, -9), rot=(0, d(-15), 0), bevel=1.5)
    p = pivot('Forma', R(), (32, 0, 0)); p.rotation_euler = (d(90), 0, 0)
    tube('Forma', 12, 12, 9, P('Crosta grana', '#d8a840', rough=0.6), p, (0, 0, -4.5), down=False)
    PR.disk('Faccia', 11, 11, 4.6, P('Pasta grana', '#f0d080', rough=0.7), parent=p)
    PR.text('Marchio', 'PR', 6, P('Marchio', '#8a5a10'), (0, 0, 4.7), rot=(0, 0, 0), parent=p)


def w_tromba():
    au = P('Ottone tromba', '#e8c040', metal=0.95, rough=0.2)
    tube('Bocchino', 1.2, 2.0, 5, au, R(), (-1, 0, 0), rot=(0, d(90), 0), down=False)
    rod('Canna', (3, 0, 0), (27, 0, 0), 2.2, au)
    rod('Canna bassa', (6, 0, -5), (22, 0, -5), 1.8, au)
    torus('Curva', 2.5, 1.8, au, R(), (5.5, 0, -2.5), rot=(d(90), 0, 0), sc=(1, 1, 1))
    tube('Campana', 2.4, 10, 13, au, R(), (26, 0, 0), rot=(0, d(90), 0), down=False)
    torus('Bordo campana', 9.6, 0.7, au, R(), (39, 0, 0), rot=(0, d(90), 0))
    for k in range(3):
        tube(f'Pistone{k}', 1.6, 1.6, 7, au, R(), (11 + k * 4.5, 0, -6), down=False)
        ellipsoid(f'Tasto{k}', (2, 2, 1.0), P('Madreperla', '#f4f0ff', rough=0.15), R(), (11 + k * 4.5, 0, 1.5), segs=10)
    for k in range(2):
        ellipsoid(f'Nota{k}', (1.6, 0.6, 1.2), E('Nota', '#ff8ae0', 2), R(), (42 + k * 4, 0, 6 + k * 4), rot=(0, d(-25), 0), segs=8)


def w_verderame():
    cu = P('Rame verde', '#3a8a5a', metal=0.65, rough=0.4)
    ellipsoid('Serbatoio', (8, 8, 8.5), cu, R(), (5, 0, 4), segs=18)
    torus('Cerchio', 7.8, 0.6, P('Ottone', '#d8a840', metal=0.9), R(), (5, 0, 4), rot=(d(90), 0, 0))
    tube('Tappo', 2.2, 2.2, 2.5, P('Ottone', '#d8a840', metal=0.9), R(), (5, 0, 12), down=False)
    rod('Leva', (5, 0, 14), (-4, 0, 18), 0.8, P('Ferro scuro', '#4a4a52', metal=0.8))
    rod('Lancia', (8, 0, 0), (30, 0, 0), 1.4, P('Lancia', '#888c92', metal=0.85, rough=0.3))
    tube('Ugello', 1.8, 2.8, 5, P('Ottone', '#d8a840', metal=0.9), R(), (28, 0, 0), rot=(0, d(90), 0), down=False)
    for k in range(4):
        ellipsoid(f'Goccia{k}', (0.9, 0.9, 1.2), E('Verderame', '#5affc8', 1.5), R(), (6 + k * 1.5, -8.2, 1 - k * 2.2), segs=8)


def w_doppietta():
    wd = P('Noce', '#6a3a1a', rough=0.4)
    plate('Calcio', [(-6, -8), (2, -4), (14, -2.5), (18, 3), (2, 3), (-6, 0)], 4.2, wd)
    box('Bascula', (6, 4.6, 6), P('Bascula', '#8a8e96', metal=0.9, rough=0.25), (17, 0, 0.5), bevel=1)
    for k in range(4):
        torus(f'Incisione{k}', 1.2, 0.2, P('Oro', '#ffc83a', metal=0.95, rough=0.25), R(), (16 + k % 2 * 2, -2.4, k // 2 * 2), rot=(d(90), 0, 0))
    bl = P('Brunito', '#2a2c34', metal=0.85, rough=0.3)
    for zz in (2.0, -1.4):
        rod(f'Canna{zz}', (19, 0, zz), (40, 0, zz), 1.7, bl)
        torus(f'Volata{zz}', 1.4, 0.35, bl, R(), (40, 0, zz), rot=(0, d(90), 0))
    box('Astina', (12, 3.8, 2.5), wd, (26, 0, -3.8), bevel=0.8)
    box('Grilletto', (1.2, 1.5, 3.5), P('Ottone', '#d8a840', metal=0.9), (12, 0, -4.5), bevel=0.3)
    torus('Ponticello', 2.4, 0.4, P('Ferro scuro', '#4a4a52', metal=0.8), R(), (12, 0, -4.8), rot=(d(90), 0, 0))


BUILD = {k[2:]: f for k, f in list(globals().items()) if k.startswith('w_') and callable(f)}
ANIM = {'motosega': 2, 'spino': 4}


def frame(scn, co):
    pts = []
    for o in U.COLL.objects:
        if o.type in ('MESH', 'FONT'):
            pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    pts.append(Vector((0, 0, 0)))
    ctr = sum(pts, Vector()) / len(pts)
    co.location = ctr + Vector((0, -math.cos(ELEV), math.sin(ELEV))) * 30
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    inv = co.matrix_world.inverted()
    cs = [inv @ p for p in pts]
    cx = (max(c.x for c in cs) + min(c.x for c in cs)) / 2
    cy = (max(c.y for c in cs) + min(c.y for c in cs)) / 2
    co.location = co.matrix_world @ Vector((cx, cy, 0))
    bpy.context.view_layer.update()
    w = (max(c.x for c in cs) - min(c.x for c in cs)) + 0.06
    h = (max(c.y for c in cs) - min(c.y for c in cs)) + 0.06
    rx, ry = math.ceil(w * PPM), math.ceil(h * PPM)
    scn.render.resolution_x, scn.render.resolution_y = rx, ry
    co.data.ortho_scale = max(rx, ry) / PPM
    return rx, ry


def run(keys, glb=False):
    out = {}
    if glb:
        import glb_export as GX
        for k in keys:
            U.clear(); U.stage()
            root = pivot('Radice')
            root.scale = (1 / 35, 1 / 35, 1 / 35)
            BUILD[k](0) if ANIM.get(k, 1) > 1 else BUILD[k]()
            bpy.context.view_layer.update()
            out['w_' + k] = GX.export('w_' + k, U.COLL, None, {'kind': 'weapon'})
        GX.write_index()
        return {'ok': True, 'glb': out}
    for k in keys:
        n = ANIM.get(k, 1)
        for i in range(n):
            U.clear()
            co = U.stage()
            root = pivot('Radice')
            root.scale = (1 / 35, 1 / 35, 1 / 35)
            BUILD[k](i) if n > 1 else BUILD[k]()
            scn = bpy.context.scene
            scn.render.line_thickness = 1.1
            bpy.context.view_layer.update()
            if i == 0:
                rx, ry = frame(scn, co)
                cam = (co.location.copy(), co.rotation_euler.copy(), co.data.ortho_scale)
            else:
                co.location, co.rotation_euler, co.data.ortho_scale = cam
                scn.render.resolution_x, scn.render.resolution_y = rx, ry
                bpy.context.view_layer.update()
            key = 'w_' + k
            scn.render.filepath = os.path.join(U.OUT, key, f'idle_{i}.png')
            bpy.ops.render.render(write_still=True)
            if i == 0:
                g = world_to_camera_view(scn, co, Vector((0, 0, 0)))
                json.dump({'feet': [round(g.x * rx, 1), round((1 - g.y) * ry, 1)], 'ppm': PPM, 'anims': {'idle': n}},
                          open(os.path.join(U.OUT, key, 'meta.json'), 'w'))
            out[key] = [rx, ry]
    return {'ok': True, 'sizes': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(BUILD)
    print('@@JSON@@' + json.dumps(run(keys, glb='--glb' in argv)))
