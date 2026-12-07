"""Facciate delle zone di Padanes (il muro nord di ogni stanza), modellate in Blender.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/facciate.py -- [id...] [--preview]
Ogni facciata copre le x di gioco da -60 a 1660 (1 m = 35 unità) e da 10 unità sotto la linea di terra
fino a 300 sopra; la camera guarda verso nord, inclinata di 12° come quella del casolare.
Esce assets/facciate/<id>.webp a 1,5 pixel per unità (2580 x 465). Insegne, luci animate, orologio e
bandiera restano disegnati dal gioco sopra l'immagine.
"""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, tube, plain, cloth, lin, d, finish  # noqa: E402
from props import box, cylz, cylx, cyly, rod, text, alpha, M  # noqa: E402

UPM, S = 35.0, 1.5             # unità per metro, pixel per unità
X0, X1, V0, V1 = -60, 1660, -10, 300
TILT = math.radians(12)
P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
g = lambda u: u / UPM  # noqa: E731  unità di gioco -> metri
TMP = os.path.join(U.ART, 'facciate_tmp')
DST = os.path.join(os.path.dirname(U.ART), 'assets', 'facciate')


def plaster(col, k=1.25):
    c = lin(col)
    return cloth(f'Intonaco {col}', 'polyhaven_painted_plaster_wall', 1.5, tuple(min(1.6, x * k / 0.7) for x in c))


def coppi():
    return cloth('Coppi', 'ambientcg_RoofingTiles014A', 1.2, (1.0, 1.0, 1.0))


def glass(lit, col='#ffd27a', strength=1.6):
    if lit:
        return P(f'Finestra accesa {col}', '#2a1a08', emit=lin(col), strength=strength, rough=0.3)
    return P('Vetro scuro', '#10141c', rough=0.08, metal=0.2)


def window(x, z, w, h, lit=False, shut=None, frame='#e8e0d0', sill=True, col='#ffd27a'):
    """Finestra sulla facciata (muro frontale a y=0): x, z = angolo in basso a sinistra, in metri."""
    fm = P(f'Telaio {frame}', frame, rough=0.5)
    box(f'Vetro{x:.1f}_{z:.1f}', (w, 0.04, h), glass(lit, col), (x + w / 2, -0.03, z + h / 2), bevel=0.005)
    for dx in (0, w):
        box(f'Stipite{x:.1f}_{z:.1f}_{dx}', (0.07, 0.08, h + 0.07), fm, (x + dx, -0.05, z + h / 2), bevel=0.01)
    box(f'Architrave{x:.1f}_{z:.1f}', (w + 0.14, 0.09, 0.08), fm, (x + w / 2, -0.05, z + h + 0.02), bevel=0.01)
    box(f'Croce{x:.1f}_{z:.1f}', (0.04, 0.06, h), fm, (x + w / 2, -0.06, z + h / 2), bevel=0.005)
    if sill:
        box(f'Davanzale{x:.1f}_{z:.1f}', (w + 0.24, 0.18, 0.06), P('Pietra davanzale', '#d8d0c0', rough=0.7), (x + w / 2, -0.09, z - 0.04), bevel=0.01)
    if shut:
        sm = P(f'Persiana {shut}', shut, rough=0.6)
        for s in (-1, 1):
            p = (x - w / 4 - 0.04) if s < 0 else (x + w + w / 4 + 0.04)
            box(f'Persiana{x:.1f}_{z:.1f}_{s}', (w / 2, 0.05, h + 0.04), sm, (p, -0.07, z + h / 2), bevel=0.008)
            for k in range(int(h / 0.12)):
                box(f'Lamella{x:.1f}_{z:.1f}_{s}_{k}', (w / 2 - 0.06, 0.02, 0.02), sm, (p, -0.1, z + 0.1 + k * 0.12), bevel=0.003)


def wall(name, x0, x1, z0, z1, mat, depth=6.0):
    return box(name, (x1 - x0, depth, z1 - z0), mat, ((x0 + x1) / 2, depth / 2, (z0 + z1) / 2), bevel=0.02)


def extrude_profile(name, pts, y0, y1, mat):
    """Profilo nel piano X-Z (lista di (x, z)) estruso lungo Y."""
    bm = bmesh.new()
    vs = [bm.verts.new((x, y0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, y1 - y0, 0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(name, bm, mat, U.PIV['Radice'], (0, 0, 0), (0, 0, 0), smooth=False)


def gable_house(name, x0, x1, eave, rise, mat, depth=6.0, oh=0.35):
    xm, w = (x0 + x1) / 2, x1 - x0
    extrude_profile(name, [(x0, 0), (x1, 0), (x1, eave), (xm, eave + rise), (x0, eave)], 0, depth, mat)
    a = math.atan2(rise, w / 2)
    L = (w / 2 + oh) / math.cos(a)
    for s in (-1, 1):
        cx = xm + s * L / 2 * math.cos(a)
        cz = eave + rise - L / 2 * math.sin(a) + 0.1
        box(f'{name} falda{s}', (L, depth + 2 * oh, 0.14), coppi(), (cx, depth / 2, cz), rot=(0, s * a, 0), bevel=0.02)
    box(f'{name} colmo', (0.3, depth + 2 * oh, 0.18), coppi(), (xm, depth / 2, eave + rise + 0.12), bevel=0.06)


def arch_profile(x0, x1, zs, zt, n=14):
    r = (x1 - x0) / 2
    xm = (x0 + x1) / 2
    pts = [(x0, zs), (x0, zt), (x1, zt), (x1, zs)]
    pts += [(xm + r * math.cos(math.pi * k / n), zs + r * math.sin(math.pi * k / n)) for k in range(1, n)]
    return pts


def tree_at(name, x, y, s=1.0, leaf=None):
    leaf = leaf or M('leaf')
    cylz(f'{name} tronco', 0.25 * s, 2.2 * s, M('bark'), (x, y, 0), r2=0.18 * s)
    rnd = random.Random(int(x * 10))
    ellipsoid(f'{name} chioma', (1.5 * s, 1.3 * s, 1.3 * s), leaf, U.PIV['Radice'], (x, y, 2.9 * s))
    for k in range(6):
        a = k * math.tau / 6
        ellipsoid(f'{name} fronda{k}', (0.8 * s, 0.8 * s, 0.7 * s), leaf, U.PIV['Radice'], (x + 1.1 * s * math.cos(a), y + 0.8 * s * math.sin(a), (2.7 + rnd.uniform(-0.2, 0.5)) * s), segs=14)


# ------------------------------------------------------------------ zone
def f_resid():
    cols = ['#d8b890', '#c89a8a', '#b8c8a0', '#e0d0b0']
    for i in range(7):
        x0 = g(20 + i * 230); x1 = x0 + g(200)
        eave = g(120 + (i % 3) * 20) + 2.4
        gable_house(f'Casa{i}', x0, x1, eave, 1.7, plaster(cols[i % 4]))
        box(f'Zoccolo{i}', (x1 - x0, 0.06, 0.6), P('Zoccolo', '#7a6e62', rough=0.8), ((x0 + x1) / 2, -0.03, 0.3), bevel=0.01)
        w = x1 - x0
        for k in range(2):
            window(x0 + w * (0.18 + k * 0.48), eave - 1.9, 1.0, 1.3, lit=(i + k) % 3 == 0, shut=['#3a6a3a', '#7a4a2a'][i % 2])
        if i % 2:
            box(f'Garage{i}', (w * 0.62, 0.06, 2.1), cloth('Basculante', 'polyhaven_metal_plate', 0.8, (0.7, 0.68, 0.62)), ((x0 + x1) / 2, -0.03, 1.05), bevel=0.01)
            for k in range(9):
                box(f'Nervatura{i}_{k}', (w * 0.62, 0.02, 0.03), P('Nervatura', '#8a8478'), ((x0 + x1) / 2, -0.07, 0.15 + k * 0.22), bevel=0.004)
        else:
            box(f'Porta{i}', (1.0, 0.06, 2.1), M('wood'), (x0 + w * 0.3, -0.03, 1.05), bevel=0.02)
            window(x0 + w * 0.62, 0.9, 1.0, 1.2, lit=i % 4 == 0, shut='#3a6a3a')
            ellipsoid(f'Lampada{i}', (0.08, 0.08, 0.1), P('Lampada portone', '#fff0c0', emit=lin('#ffd890'), strength=6.0), U.PIV['Radice'], (x0 + w * 0.3 + 0.75, -0.12, 2.3), segs=10)
        if i < 6:
            gx0 = x1; gx1 = g(20 + (i + 1) * 230)
            box(f'Muretto{i}', (gx1 - gx0, 0.3, 1.0), cloth('Mattoni', 'polyhaven_red_brick', 1.0, (1, 1, 1)), ((gx0 + gx1) / 2, 0.8, 0.5), bevel=0.01)
            tree_at(f'Albero{i}', (gx0 + gx1) / 2, 3.0, 0.8)
    box('Fondale', (g(X1 - X0), 0.2, 3.0), plaster('#5a4a5a'), (g(800), 9.0, 1.5), bevel=0.01)


def f_piazza():
    upper = plaster('#d8a87a')
    wall('Palazzo', g(-60), g(1660), 4.5, 11.0, upper)
    box('Cornicione', (g(1720), 0.5, 0.3), P('Cornicione', '#c89a6a', rough=0.7), (g(800), -0.1, 4.35), bevel=0.03)
    box('Gronda', (g(1720), 0.9, 0.25), M('wood'), (g(800), -0.3, 9.4), bevel=0.03)
    box('Fondo portico', (g(1720), 0.2, 4.5), plaster('#6a4a3a'), (g(800), 3.0, 2.25), bevel=0.01)
    box('Soffitto portico', (g(1720), 3.2, 0.15), plaster('#c8a07a'), (g(800), 1.5, 4.25), bevel=0.01)
    pav = cloth('Pavimento portico', 'polyhaven_cobblestone_floor_04', 1.0, (1.0, 0.85, 0.8))
    box('Pavimento portico', (g(1720), 3.2, 0.06), pav, (g(800), 1.5, 0.03), bevel=0.005)
    rnd = random.Random(3)
    for i in range(12):
        x = g(20 + i * 135)
        extrude_profile(f'Arco{i}', arch_profile(x, x + g(110), g(80) * 1.0 + 0.4, 4.5), 0, 0.5, upper)
        box(f'Pilastro{i}', (g(25), 0.5, 4.5), upper, (x + g(122.5), 0.25, 2.25), bevel=0.02)
        if i == 0:
            box('Pilastro iniziale', (g(80), 0.5, 4.5), upper, (x - g(40), 0.25, 2.25), bevel=0.02)
        # vetrina in fondo al portico
        lit = rnd.random() < 0.5
        box(f'Vetrina{i}', (g(80), 0.05, 2.2), glass(lit, '#ffe0a0', 1.2), (x + g(55), 2.85, 1.3), bevel=0.01)
        box(f'Porta negozio{i}', (0.9, 0.05, 2.2), M('wood'), (x + g(55) + 1.0, 2.84, 1.1), bevel=0.01)
        for k in range(2):
            window(x + g(20) + k * 1.9, 5.6, 0.9, 1.5, lit=rnd.random() < 0.3, shut='#4a6a3a', sill=True)
            window(x + g(20) + k * 1.9, 8.0, 0.9, 1.1, lit=rnd.random() < 0.2, shut='#4a6a3a', sill=True)
    for k, x in enumerate((g(300), g(1000))):
        rod(f'Lampione{k}', (x, -0.2, 3.4), (x, -0.6, 3.4), 0.03, M('dark'))
        ellipsoid(f'Lanterna{k}', (0.14, 0.14, 0.2), P('Lanterna', '#fff0c0', emit=lin('#ffd890'), strength=6.0), U.PIV['Radice'], (x, -0.7, 3.2), segs=10)


def f_parco(dark):
    leaf = cloth('Fogliame scuro' if dark else 'Fogliame parco', 'polyhaven_leafy_grass', 0.9, (0.3, 0.6, 0.3) if dark else (0.42, 0.95, 0.3))
    rnd = random.Random(5 if dark else 6)
    for i in range(16):
        tree_at(f'Albero{i}', g(-40 + i * 110) + rnd.uniform(-0.6, 0.6), rnd.uniform(3.0, 7.0), rnd.uniform(0.9, 1.3), leaf)
    for i in range(30):
        ellipsoid(f'Cespuglio{i}', (1.2, 0.9, 0.8), leaf, U.PIV['Radice'], (g(-40 + i * 60) + rnd.uniform(-0.3, 0.3), 1.6, 0.5), segs=14)
    st = P('Ferro recinzione', '#3a3a44', metal=0.6, rough=0.45)
    for x in range(0, 1661, 30):
        box(f'Sbarra{x}', (0.05, 0.05, 1.75), st, (g(x), 0.3, 0.875), bevel=0.005)
        ellipsoid(f'Punta{x}', (0.04, 0.04, 0.07), st, U.PIV['Radice'], (g(x), 0.3, 1.78), segs=6)
    for z in (0.15, 1.55):
        box(f'Corrente{z}', (g(1720), 0.05, 0.06), st, (g(800), 0.3, z), bevel=0.005)
    if dark:
        box('Lago', (g(1720), 3.0, 0.05), P('Acqua lago', '#0e2a38', rough=0.05), (g(800), 8.5, 0.05), bevel=0.0)
        for i in range(40):
            x = g(-40 + i * 44) + rnd.uniform(-0.3, 0.3)
            for k in range(4):
                rod(f'Canna{i}_{k}', (x + k * 0.08, 1.0, 0), (x + k * 0.08 + rnd.uniform(-0.1, 0.1), 1.0, rnd.uniform(1.0, 1.6)), 0.015, P('Canna', '#6a8a3a', rough=0.7))
    else:
        cols = ['#ff5fa8', '#ffe14a', '#3ac0ff', '#7aff7a']
        for x in range(0, 1660, 160):
            rod(f'Asta{x}', (g(x), 0.6, 0), (g(x), 0.6, 3.4), 0.04, P('Asta', '#d8d8e8', metal=0.6))
        for j in range(100):
            x = g(j * 16.6)
            sag = 0.4 * math.sin(math.pi * ((j * 16.6) % 160) / 160)
            PR.fan(f'Bandierina{j}', [(x - 0.12, 0.58, 3.3 - sag), (x + 0.12, 0.58, 3.3 - sag)], (x, 0.58, 2.95 - sag), P(f'Bandierina {cols[j % 4]}', cols[j % 4], rough=0.6))
        # tetto della giostra in lontananza
        cylz('Giostra lontana', 2.5, 1.4, P('Tetto giostra', '#ff3a6a', rough=0.4), (g(1200), 7.0, 3.0), r2=0.1)
        cylz('Palo giostra', 0.15, 3.0, P('Ottone', '#d8c890', metal=0.8), (g(1200), 7.0, 0))


def f_super(boss):
    pan = P('Pannelli bianchi', '#dfe3e8', rough=0.45, metal=0.1)
    wall('Supermercato', g(-60), g(1660), 0, 7.0, pan)
    box('Fascia rossa', (g(1720), 0.1, 0.8), P('Rosso insegna', '#d8202a' if boss else '#e8202a', rough=0.4), (g(800), -0.05, 6.1), bevel=0.01)
    box('Pensilina', (g(1720), 1.4, 0.2), P('Pensilina', '#c8ccd4', metal=0.5, rough=0.35), (g(800), -0.5, 3.6), bevel=0.03)
    for x in range(0, 1661, 80):
        box(f'Giunto{x}', (0.04, 0.04, 7.0), P('Giunto', '#9aa0aa'), (g(x), -0.02, 3.5), bevel=0.005)
    for xc in (200, 1400):
        x = g(xc)
        box(f'Ingresso{xc}', (g(140), 0.08, g(120)), P('Telaio porte', '#1a2a3a', metal=0.6, rough=0.4), (x, -0.04, g(60)), bevel=0.02)
        for s in (-1, 1):
            box(f'Anta{xc}{s}', (g(60), 0.04, g(112)), alpha(P('Vetro porta', '#a8d8ff', emit=lin('#e8f4ff'), strength=0.6, rough=0.05), 0.75), (x + s * g(33), -0.09, g(58)), bevel=0.005)
    for k, xc in enumerate(range(380, 1240, 170)):
        box(f'Vetrina{k}', (g(130), 0.05, 1.8), glass(True, '#e8f4ff', 0.9), (g(xc), -0.03, 1.4), bevel=0.01)
        box(f'Manifesto{k}', (g(90), 0.02, 1.2), P(f'Manifesto {k % 3}', ['#ffe14a', '#ff5fa8', '#3ac06a'][k % 3], rough=0.6), (g(xc), -0.06, 1.4), bevel=0.003)
    cart = P('Carrello', '#c8ccd4', metal=0.8, rough=0.3)
    for k in range(5):
        x = g(520) + k * 0.35
        box(f'Carrello{k}', (0.8, 0.5, 0.45), alpha(cart, 0.9), (x, 0.4, 0.75), bevel=0.04)
        cylx(f'Maniglia carrello{k}', 0.02, 0.5, P('Maniglia rossa', '#d8202a'), (x - 0.25, 0.15, 1.0))


def f_piscina():
    tiles = cloth('Piastrelle facciata', 'ambientcg_Tiles132A', 0.6, (1.4, 1.6, 1.7))
    wall('Piscina coperta', g(-60), g(1660), 0, 6.5, tiles)
    box('Tetto piano', (g(1720), 6.5, 0.4), P('Tetto bianco', '#e8ecf0', rough=0.6), (g(800), 3.0, 6.7), bevel=0.04)
    for i in range(6):
        x = g(80 + i * 260)
        box(f'Vetrata{i}', (g(160), 0.05, g(80)), P('Vetrata blu', '#0a2a3a', emit=lin('#3ab0e8'), strength=1.2, rough=0.1), (x + g(80), -0.03, g(110)), bevel=0.01)
        for k in range(1, 4):
            box(f'Montante{i}_{k}', (0.06, 0.07, g(80)), M('white'), (x + g(40 * k), -0.06, g(110)), bevel=0.005)
        box(f'Cornice{i}', (g(166), 0.09, 0.08), M('white'), (x + g(80), -0.05, g(150) + 0.04), bevel=0.01)
    for k, xc in enumerate((300, 1300)):
        U.torus(f'Salvagente{k}', 0.32, 0.09, P('Salvagente', '#ff3a2a', rough=0.4), U.PIV['Radice'], (g(xc), -0.12, 1.3), rot=(d(90), 0, 0))
    box('Scivolo', (0.8, 3.0, 0.1), P('Scivolo acqua', '#3ac0ff', rough=0.3), (g(1520), 3.0, 5.0), rot=(d(25), 0, 0), bevel=0.03)


def f_caseificio():
    cream = plaster('#e8d8a8')
    wall('Caseificio', g(60), g(1540), 0, 5.6, cream)
    wall('Ali', g(-60), g(60), 0, 4.0, plaster('#c8b888'))
    wall('Ali2', g(1540), g(1660), 0, 4.0, plaster('#c8b888'))
    box('Tetto', (g(1560), 7.0, 0.3), coppi(), (g(800), 3.0, 6.1), rot=(d(-10), 0, 0), bevel=0.04)
    box('Fascia', (g(1480), 0.08, 0.7), P('Fascia rossa', '#a03a2a', rough=0.6), (g(800), -0.04, 5.2), bevel=0.01)
    for i in range(9):
        x = 140 + i * 160
        if abs(x + 30 - 800) < 200:
            continue
        window(g(x), 1.6, g(60), g(80), lit=i % 3 != 1, shut=None, frame='#5a6a7a', col='#fff0c0')
    box('Portone', (g(260), 0.06, 3.4), M('planks'), (g(800), -0.03, 1.7), bevel=0.02)
    rind = cloth('Crosta grana', 'polyhaven_concrete_floor_worn_001', 0.6, (1.25, 0.85, 0.35))
    for i in range(6):
        cylz(f'Forma{i}', 0.36, 0.26, rind, (g(800 - 90 + (i % 3) * 90), 0.5, (i // 3) * 0.27))
    for k, xc in enumerate((300, 340, 1250)):
        cylz(f'Bidone{k}', 0.25, 0.65, P('Alluminio', '#c8ccd4', metal=0.85, rough=0.3), (g(xc), 0.5, 0), r2=0.25)
        cylz(f'Collo bidone{k}', 0.25, 0.25, P('Alluminio', '#c8ccd4', metal=0.85, rough=0.3), (g(xc), 0.5, 0.65), r2=0.13)


def f_sagra():
    box('Notte', (g(1720), 0.2, 9.0), P('Notte', '#2a1030', rough=1.0), (g(800), 14.0, 4.5), bevel=0.0)
    pl = M('planks')
    box('Palco', (g(600), 5.0, 1.2), pl, (g(800), 4.0, 0.6), bevel=0.03)
    box('Fondale palco', (g(560), 0.2, 4.2), P('Velluto', '#4a0a2a', rough=0.9), (g(800), 6.4, 3.3), bevel=0.01)
    st = P('Traliccio', '#b8b8c0', metal=0.8, rough=0.35)
    for x in (g(500), g(1100)):
        for y in (1.7, 6.3):
            cylz(f'Torre{x}{y}', 0.08, 6.0, st, (x, y, 0))
    cylx('Trave alta', 0.1, g(600), st, (g(500), 1.7, 6.0))
    cylx('Trave alta2', 0.1, g(600), st, (g(500), 6.3, 6.0))
    for k in range(6):
        cylz(f'Faro{k}', 0.12, 0.25, P('Faro', '#1a1a1a', metal=0.5), (g(560 + k * 96), 1.7, 5.6), r2=0.16)
    for x in (g(470), g(1130)):
        box(f'Cassa{x}', (1.3, 1.0, 2.4), P('Cassa nera', '#16161a', rough=0.6), (x, 2.0, 1.2 + 1.2), bevel=0.04)
        cyly(f'Woofer{x}', 0.4, 0.05, P('Cono', '#333336', rough=0.7), (x, 1.47, 1.9))
    tent = P('Tendone', '#f4f0e8', rough=0.7)
    for k, xc in enumerate((150, 350, 1250, 1450)):
        x = g(xc)
        box(f'Gazebo{k}', (5.0, 4.0, 0.1), tent, (x, 4.0, 2.6), bevel=0.02)
        PR.fan(f'Tetto gazebo{k}', [(x - 2.6, 1.9, 2.6), (x + 2.6, 1.9, 2.6), (x + 2.6, 6.1, 2.6), (x - 2.6, 6.1, 2.6), (x - 2.6, 1.9, 2.6)], (x, 4.0, 3.7), tent)
        for dx in (-2.4, 2.4):
            cylz(f'Gamba gazebo{k}{dx}', 0.04, 2.6, st, (x + dx, 2.1, 0))
        box(f'Bancone gazebo{k}', (4.4, 0.8, 0.9), pl, (x, 2.6, 0.45), bevel=0.02)
        for j in range(4):
            box(f'Tavolata{k}{j}', (1.0, 0.6, 0.05), PR.checker('Tovaglia quadri', '#c82a2a', '#f4f0e8', 18.0), (x - 1.5 + j, 2.6, 0.92), bevel=0.005)


def f_porcilaia():
    pl = cloth('Assi porcilaia', 'polyhaven_weathered_brown_planks', 1.2, (0.75, 0.6, 0.45))
    wall('Porcilaia', g(-60), g(1660), 0, 5.5, pl)
    for z in (1.0, 3.5):
        box(f'Trave{z}', (g(1720), 0.15, 0.25), M('wood'), (g(800), -0.08, z), bevel=0.02)
    box('Tetto lamiera', (g(1720), 6.5, 0.12), cloth('Lamiera ruggine', 'polyhaven_green_metal_rust', 1.0, (0.7, 0.45, 0.3)), (g(800), 3.0, 5.8), rot=(d(-12), 0, 0), bevel=0.02)
    for xc in (300, 800, 1300):
        x = g(xc)
        box(f'Recinto{xc}', (g(140), 0.05, g(120)), P('Buio stalla', '#0a0805', rough=1.0), (x, -0.03, g(120) / 2 + 0.3), bevel=0.01)
        for k in range(5):
            box(f'Asse cancello{xc}_{k}', (g(140), 0.08, 0.12), M('planks'), (x, -0.08, 0.5 + k * 0.6), bevel=0.01)
        rod(f'Diagonale{xc}', (x - g(66), -0.1, 0.5), (x + g(66), -0.1, 2.9), 0.05, M('wood'))
    rnd = random.Random(8)
    for k in range(20):
        ellipsoid(f'Fieno{k}', (0.6, 0.4, 0.3), P('Fieno', '#c8a850', rough=1.0), U.PIV['Radice'], (g(rnd.uniform(0, 1600)), 0.4, 0.15), segs=10)
    box('Cartello', (2.2, 0.06, 0.8), P('Cartello verde', '#5a7a2a'), (g(560), -0.06, 4.2), bevel=0.02)


def f_comune():
    stone = plaster('#d8c8a8')
    wall('Municipio', g(-60), g(1660), 0, 8.5, stone)
    box('Basamento', (g(1720), 0.3, 1.0), cloth('Bugnato', 'polyhaven_concrete_floor_worn_001', 0.8, (1.0, 0.95, 0.85)), (g(800), -0.1, 0.5), bevel=0.02)
    for i in range(9):
        x = g(60 + i * 190) + g(20)
        cylz(f'Colonna{i}', 0.42, 4.6, PR.M('plaster'), (x, -0.2, 0.0), r2=0.38)
        box(f'Capitello{i}', (1.1, 0.9, 0.3), PR.M('plaster'), (x, -0.2, 4.7), bevel=0.03)
        box(f'Base colonna{i}', (1.1, 0.9, 0.25), PR.M('plaster'), (x, -0.2, 0.12), bevel=0.03)
        if i < 8:
            xw = x + g(95)
            window(xw - 0.6, 1.5, 1.2, 2.4, lit=i % 3 == 0, shut=None, frame='#8a7a5a', col='#ffe8a8')
            window(xw - 0.5, 5.6, 1.0, 1.6, lit=i % 4 == 1, shut=None, frame='#8a7a5a', col='#ffe8a8')
    box('Trabeazione', (g(1720), 0.9, 0.6), PR.M('plaster'), (g(800), -0.15, 5.1), bevel=0.03)
    extrude_profile('Timpano', [(g(300), 8.5), (g(1300), 8.5), (g(800), 10.6)], -0.3, 0.5, PR.M('plaster'))
    cyly('Orologio', 0.65, 0.08, P('Quadrante', '#f4f0e0', rough=0.4), (g(800), -0.4, 9.2))
    U.torus('Cornice orologio', 0.65, 0.05, P('Oro', '#c8a040', metal=0.8, rough=0.35), U.PIV['Radice'], (g(800), -0.42, 9.2), rot=(d(90), 0, 0))
    box('Balcone', (g(300), 1.0, 0.15), PR.M('plaster'), (g(800), -0.5, 4.9), bevel=0.03)
    for k in range(13):
        cylz(f'Balaustra{k}', 0.06, 0.8, PR.M('plaster'), (g(650) + k * g(300) / 12, -0.9, 5.0), r2=0.05)


ZONES = {'resid': f_resid, 'piazza': f_piazza, 'florida': lambda: f_parco(False), 'sanlorenzo': lambda: f_parco(True),
         'super': lambda: f_super(False), 'super_boss': lambda: f_super(True), 'piscina': f_piscina, 'caseificio': f_caseificio,
         'sagra': f_sagra, 'porcilaia': f_porcilaia, 'comune': f_comune}


def camera(co, scn):
    xc = g((X0 + X1) / 2)
    vc = g((V0 + V1) / 2)
    fwd = Vector((0, math.cos(TILT), -math.sin(TILT)))
    up = Vector((0, math.sin(TILT), math.cos(TILT)))
    ctr = Vector((xc, 0, 0)) + up * vc
    co.location = ctr - fwd * 80
    co.rotation_euler = fwd.to_track_quat('-Z', 'Y').to_euler()
    co.data.ortho_scale = g(X1 - X0)
    co.data.clip_end = 300
    scn.render.resolution_x = round((X1 - X0) * S)
    scn.render.resolution_y = round((V1 - V0) * S)


def run(keys, preview=False, glb=False):
    out = {}
    os.makedirs(TMP, exist_ok=True); os.makedirs(DST, exist_ok=True)
    for key in keys:
        U.clear()
        co = U.stage()
        pivot('Radice')
        ZONES[key]()
        if glb:
            import glb_export as GX
            out[key] = GX.export('f_' + key, U.COLL, None, {'kind': 'facade'})
            continue
        scn = bpy.context.scene
        camera(co, scn)
        for l in [o for o in scn.objects if o.type == 'LIGHT']:
            l.data.energy *= 0.85
        scn.render.film_transparent = True
        scn.render.filepath = os.path.join(TMP, key + '.png')
        bpy.ops.render.render(write_still=True)
        out[key] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in U.COLL.objects if o.type == 'MESH')
    if glb:
        import glb_export as GX
        GX.write_index()
    return {'ok': True, 'tris': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(ZONES)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv, glb='--glb' in argv)))
