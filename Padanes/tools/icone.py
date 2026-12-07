"""Icone 3D dei potenziamenti, dei benefattori e delle ricompense di Padanes.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/icone.py -- [chiavi...] [--preview]
Chiavi: i_<id potenziamento> (25), i_pat_<icona benefattore> (7), i_r_<ricompensa> (6).
Ogni oggetto è centrato nell'origine e inquadrato da una camera ortogonale 30° dall'alto, in un quadrato
di 224 px. Fotogrammi in art/sprites_tmp/<chiave>/, poi: python tools/pack_sprites.py --dst assets/icone i_...
"""
import bpy, json, math, os, random, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, torus, plain, cloth, lin, d  # noqa: E402
from props import box, cylz, cylx, cyly, rod, text, alpha, fan, M  # noqa: E402

PX = 256 if '--big' in sys.argv else 224
P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
E = lambda name, col, s=2.5: plain(name, lin(col), emit=lin(col), strength=s, rough=0.3)  # noqa: E731
R = lambda: U.PIV['Radice']  # noqa: E731


def gold():
    return P('Oro', '#ffc83a', metal=0.95, rough=0.25)


def brass():
    return P('Ottone', '#d8a840', metal=0.9, rough=0.3)


def red():
    return P('Rosso lucido', '#d81a2a', rough=0.25)


def puff(name, x, y, z, r, mat):
    ellipsoid(name, (r, r, r * 0.85), mat, R(), (x, y, z), segs=14)


def shoe(name, x, z, col, rot=0):
    p = pivot(name, R(), (x, 0, z)); p.rotation_euler = (0, rot, 0)
    m = P(f'Scarpa {col}', col, rough=0.5)
    loft(f'{name} tomaia', [(0, 0.16, 0.12, 0), (0.12, 0.15, 0.12, -0.02), (0.22, 0.1, 0.09, -0.08)], m, p)
    ellipsoid(f'{name} punta', (0.2, 0.12, 0.1), m, p, (0.12, 0, 0.06))
    PR.box(f'{name} suola', (0.5, 0.25, 0.05), P('Suola', '#f4f4f4', rough=0.6), (0.05, 0, 0.0), parent=p, bevel=0.02)
    for k in range(3):
        PR.box(f'{name} lacci{k}', (0.02, 0.18, 0.015), P('Lacci', '#ffffff'), (0.02 + k * 0.06, 0, 0.13 - k * 0.012), parent=p, bevel=0.005)
    return p


# ------------------------------------------------------------------ potenziamenti
def i_meleeDmg():
    st = P('Acciaio lucido', '#c8ccd4', metal=0.95, rough=0.15)
    p = pivot('Badile', R()); p.rotation_euler = (0, d(-35), 0)
    PR.box('Lama', (0.55, 0.05, 0.62), st, (0, 0, 0.25), parent=p, bevel=0.06)
    PR.box('Filo', (0.56, 0.06, 0.03), E('Filo', '#ffffff', 3.0), (0, 0, -0.06), parent=p, bevel=0.01)
    PR.cylz('Manico', 0.045, 1.0, M('wood'), (0, 0, 0.5), parent=p)
    PR.box('Impugnatura', (0.3, 0.07, 0.07), M('wood'), (0, 0, 1.5), parent=p, bevel=0.03)
    for k in range(4):
        ellipsoid(f'Scintilla{k}', (0.03, 0.03, 0.03), E('Scintilla', '#fff0a0', 8), R(), (0.35 + k * 0.08, -0.1, -0.1 + k * 0.12), segs=6)


def i_rangedDmg():
    for k, (x, rz) in enumerate(((-0.28, 8), (0.0, 0), (0.28, -8))):
        p = pivot(f'Cartuccia{k}', R(), (x, 0, 0)); p.rotation_euler = (0, d(rz), 0)
        PR.cylz(f'Corpo{k}', 0.12, 0.62, P('Plastica cartuccia', '#c81a1a', rough=0.35), (0, 0, 0.12), parent=p)
        PR.cylz(f'Fondello{k}', 0.13, 0.14, brass(), (0, 0, 0), parent=p)
        PR.cylz(f'Chiusura{k}', 0.1, 0.02, P('Chiusura', '#8a1010'), (0, 0, 0.74), parent=p)


def i_maxHp():
    PR.cylz('Piatto', 0.75, 0.05, M('white'), (0, 0, 0))
    torus('Bordo piatto', 0.72, 0.04, M('white'), R(), (0, 0, 0.06))
    pasta = P('Pasta fresca', '#f0c860', rough=0.45, sss=0.2)
    for k, (x, y, a) in enumerate([(-0.25, -0.15, 20), (0.2, -0.2, -30), (0.0, 0.2, 60), (0.32, 0.18, 10), (-0.3, 0.25, -50)]):
        ellipsoid(f'Tortello{k}', (0.2, 0.14, 0.07), pasta, R(), (x, y, 0.12), rot=(0, 0, d(a)))
        torus(f'Orlo{k}', 0.15, 0.03, pasta, R(), (x, y, 0.1), rot=(0, 0, d(a)), sc=(1.35, 0.95, 0.6))
    for k in range(3):
        ellipsoid(f'Salvia{k}', (0.12, 0.05, 0.015), P('Salvia', '#6a8a4a', rough=0.6), R(), (-0.1 + k * 0.12, 0.0, 0.22), rot=(0, 0, d(40 * k)))
    ellipsoid('Burro', (0.25, 0.2, 0.02), P('Burro fuso', '#ffe080', rough=0.1), R(), (0.05, 0.0, 0.17))


def i_regen():
    loft('Scodella', [(0, 0.25, 0.25, 0), (0.08, 0.45, 0.45, 0), (0.35, 0.62, 0.62, 0)], P('Ceramica', '#f4efe4', rough=0.25), R())
    torus('Decoro', 0.6, 0.02, P('Blu ceramica', '#2a5aa8'), R(), (0, 0, 0.3))
    PR.disk('Brodo', 0.57, 0.57, 0.37, P('Brodo', '#d8a840', rough=0.05))
    for k in range(6):
        a = k * math.tau / 6
        torus(f'Cappelletto{k}', 0.06, 0.035, P('Pasta fresca', '#f0c860', rough=0.45), R(), (0.3 * math.cos(a), 0.3 * math.sin(a), 0.38))
    vap = alpha(P('Vapore', '#ffffff', rough=1.0), 0.45)
    for k in range(4):
        puff(f'Vapore{k}', -0.15 + 0.1 * k, 0, 0.6 + k * 0.18, 0.15 - k * 0.015, vap)


def i_lifesteal():
    dough = P('Gnocco fritto', '#e8b860', rough=0.5)
    for k, (x, y) in enumerate([(-0.3, 0), (0.25, -0.12), (0.05, 0.28)]):
        ellipsoid(f'Gnocco{k}', (0.32, 0.26, 0.17), dough, R(), (x, y, 0.15), rot=(0, 0, d(30 * k)))
        for j in range(3):
            ellipsoid(f'Bolla{k}{j}', (0.06, 0.06, 0.04), P('Doratura', '#c88a30'), R(), (x - 0.1 + j * 0.1, y, 0.3), segs=8)
    for k in range(2):
        PR.cylz(f'Salame{k}', 0.2, 0.03, P('Salame', '#b83a3a', rough=0.5), (0.35 - k * 0.15, 0.25, 0.32 + k * 0.03))
        for j in range(5):
            ellipsoid(f'Grasso{k}{j}', (0.02, 0.02, 0.01), P('Grasso', '#f4e0e0'), R(), (0.35 - k * 0.15 + 0.12 * math.cos(j * 1.3), 0.25 + 0.12 * math.sin(j * 1.3), 0.35 + k * 0.03), segs=6)


def i_speed():
    shoe('Scarpa', 0, 0, '#3a8aff', rot=d(-10))
    for s in (1, -1):
        p = pivot(f'Ala{s}', R(), (-0.2, 0.14 * s, 0.15)); p.rotation_euler = (d(-20 * s), d(-20), 0)
        for k in range(4):
            ellipsoid(f'Piuma{s}{k}', (0.06, 0.02, 0.2 - k * 0.03), M('white'), p, (-0.08 * k, 0, 0.15 + k * 0.03), rot=(0, d(-20 - 15 * k), 0), segs=8)
    for k in range(3):
        rod(f'Scia{k}', (-0.4, 0, 0.05 + k * 0.1), (-0.8, 0, 0.05 + k * 0.1), 0.012, E('Scia', '#9adcff', 3))


def i_dashCharge():
    blu = P('Blu schivata', '#3ab0ff', rough=0.3)
    for k in range(2):
        for s in (1, -1):
            p = pivot(f'Freccia{k}{s}', R(), (-0.2 + k * 0.35, 0, 0)); p.rotation_euler = (0, d(45 * s), 0)
            PR.box(f'Braccio{k}{s}', (0.45, 0.16, 0.12), blu, (0.2, 0, 0), parent=p, bevel=0.04)


def i_dashBomb():
    PR.cylz('Fumogeno', 0.16, 0.5, P('Fumogeno', '#5a6a5a', metal=0.5, rough=0.4), (0, 0, 0))
    PR.cylz('Tappo', 0.1, 0.1, P('Tappo', '#2a2a2a'), (0, 0, 0.5))
    torus('Anello', 0.06, 0.012, M('steel'), R(), (0.12, 0, 0.58), rot=(d(90), 0, 0))
    PR.box('Etichetta', (0.02, 0.2, 0.15), P('Giallo', '#ffd23a'), (0, -0.16, 0.25), rot=(0, 0, d(90)), bevel=0.003)
    fog = alpha(P('Nebbia', '#c8d0d8', rough=1.0), 0.6)
    for k in range(6):
        puff(f'Nube{k}', -0.3 + 0.12 * k, 0.05 * math.sin(k), 0.65 + 0.1 * math.sin(k * 1.7) + 0.05 * k, 0.18 + 0.03 * k, fog)


def i_defense():
    m = P('Filtro', '#3a4a3a', metal=0.6, rough=0.35)
    PR.cylz('Filtro', 0.4, 0.45, m, (0, 0, 0))
    for z in (0.08, 0.37):
        torus(f'Nervatura{z}', 0.4, 0.03, m, R(), (0, 0, z))
    PR.cylz('Attacco', 0.15, 0.15, brass(), (0, 0, 0.45))
    PR.disk('Griglia', 0.33, 0.33, 0.46, P('Griglia', '#1a1a1a', metal=0.7))
    PR.box('Bollino', (0.3, 0.01, 0.12), E('Bollino', '#7fffd8', 2.5), (0, -0.41, 0.22), bevel=0.003)
    for k in range(5):
        ellipsoid(f'Riflesso{k}', (0.025, 0.025, 0.025), E('Scintilla', '#fff0a0', 8), R(), (0.45, -0.1, 0.1 + k * 0.1), segs=6)


def i_thorns():
    m = P('Tuta', '#5a6a8a', rough=0.6)
    ellipsoid('Spallaccio', (0.55, 0.45, 0.3), m, R(), (0, 0, 0.2))
    st = P('Spine', '#d8dce4', metal=0.9, rough=0.2)
    for k in range(10):
        a = k * math.tau / 10
        p = pivot(f'Spina{k}', R(), (0.4 * math.cos(a), 0.32 * math.sin(a), 0.3)); p.rotation_euler = (d(-50) * math.sin(a), d(50) * math.cos(a), 0)
        tube(f'Spina{k}', 0.06, 0.0, 0.3, st, p, down=False)
    tube('Spina centrale', 0.08, 0.0, 0.45, st, R(), (0, 0, 0.45), down=False)


def i_multishot():
    st = P('Brunito', '#2a2c34', metal=0.85, rough=0.3)
    p = pivot('Doppietta', R()); p.rotation_euler = (0, d(-20), d(15))
    for y in (0.07, -0.07):
        PR.cylx(f'Canna{y}', 0.085, 1.3, st, (-0.5, y * 1.2, 0.3), parent=p)
        PR.cyly(f'Bocca{y}', 0.045, 0.01, P('Bocca', '#000000'), (0.8, y - 0.005, 0.3), parent=p) if False else None
    PR.box('Calcio', (0.6, 0.12, 0.22), P('Noce', '#6a3a1a', rough=0.4), (-0.75, 0, 0.22), rot=(0, d(15), 0), parent=p, bevel=0.04)
    for k in range(2):
        ellipsoid(f'Vampa{k}', (0.16, 0.1, 0.1), E('Vampa', '#ff9a20', 2.5), p, (0.95, (0.07 - k * 0.14) * 1.2, 0.3), segs=10)
        ellipsoid(f'Nucleo{k}', (0.08, 0.06, 0.06), E('Nucleo', '#ffe070', 3), p, (0.9, (0.07 - k * 0.14) * 1.2, 0.3), segs=8)


def i_pierce():
    st = P('Punta', '#c8ccd4', metal=0.95, rough=0.2)
    p = pivot('Trapano', R()); p.rotation_euler = (0, d(-60), 0)
    for k in range(12):
        ellipsoid(f'Spira{k}', (0.26 - k * 0.016, 0.08, 0.06), st, p, (0, 0, 0.08 * k), rot=(0, 0, d(40 * k)), segs=10)
    PR.cylz('Anima', 0.08, 0.9, st, (0, 0, 0), r2=0.04, parent=p)
    tube('Punta', 0.08, 0.0, 0.3, st, p, (0, 0, 0.9), down=False)
    PR.cylz('Mandrino', 0.18, 0.3, P('Nero', '#1a1a1a', metal=0.5), (0, 0, -0.3), parent=p)
    for k in range(3):
        rod(f'Scia{k}', (-0.6, -0.2, 0.0 + k * 0.15), (-1.0, -0.2, -0.2 + k * 0.15), 0.015, E('Scia', '#9adcff', 2))


def i_ammo():
    PR.box('Scatola', (0.9, 0.55, 0.45), P('Cassetta verde', '#4a5a2a', metal=0.4, rough=0.5), (0, 0, 0.22), bevel=0.04)
    PR.box('Coperchio', (0.92, 0.57, 0.06), P('Cassetta verde', '#4a5a2a', metal=0.4, rough=0.5), (-0.1, 0.0, 0.6), rot=(0, d(-35), 0), bevel=0.02)
    for k in range(6):
        PR.cylz(f'Proiettile{k}', 0.06, 0.25, brass(), (-0.3 + k * 0.12, 0, 0.42))
        tube(f'Ogiva{k}', 0.06, 0.0, 0.1, P('Rame', '#c07040', metal=0.9, rough=0.3), R(), (-0.3 + k * 0.12, 0, 0.67), down=False)
    text('Scritta', 'CAL. 12', 0.12, P('Giallo stampa', '#ffd23a'), (0, -0.285, 0.25))


def i_atkSpeed():
    glass_ = alpha(P('Vetro calice', '#e8f0f4', rough=0.03), 0.4)
    PR.cylz('Base', 0.28, 0.03, glass_, (0, 0, 0))
    PR.cylz('Stelo', 0.03, 0.5, glass_, (0, 0, 0.03))
    loft('Coppa', [(0.5, 0.05, 0.05, 0), (0.6, 0.28, 0.28, 0), (0.95, 0.34, 0.34, 0), (1.1, 0.3, 0.3, 0)], glass_, R())
    loft('Vino', [(0.52, 0.04, 0.04, 0), (0.6, 0.26, 0.26, 0), (0.88, 0.32, 0.32, 0)], P('Lambrusco', '#8a1040', rough=0.05, sss=0.2), R())
    rnd = random.Random(2)
    for k in range(14):
        ellipsoid(f'Bollicina{k}', (0.025, 0.025, 0.025), P('Spuma', '#ffc0d8', rough=0.2), R(), (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0.9 + rnd.uniform(0, 0.45)), segs=6)


def i_burn():
    g = P('Vetro bottiglia', '#2a1018', rough=0.08)
    loft('Bottiglia', [(0, 0.22, 0.22, 0), (0.6, 0.22, 0.22, 0), (0.78, 0.08, 0.08, 0), (1.0, 0.07, 0.07, 0)], g, R())
    PR.box('Etichetta', (0.02, 0.3, 0.22), P('Etichetta', '#f4e8c8'), (0, -0.21, 0.32), rot=(0, 0, d(90)), bevel=0.003)
    PR.cylz('Straccio', 0.05, 0.2, P('Straccio', '#d8c8a0', rough=1.0), (0, 0, 1.0))
    for k, (s, c, st) in enumerate(((0.2, '#e8301a', 1.5), (0.14, '#ff8a1a', 2.0), (0.08, '#ffd84a', 2.5))):
        ellipsoid(f'Fiamma{k}', (s, s, s * 1.2), E(f'Fiamma{k}', c, st), R(), (0, -0.02 * k, 1.28 + k * 0.03), segs=12)
        tube(f'Lingua{k}', s, 0.0, s * 3.2, E(f'Fiamma{k}', c, st), R(), (0, -0.02 * k, 1.3 + k * 0.03), down=False)


def i_crit():
    p = pivot('Cornetto', R(), (0.1, 0, 0.1)); p.rotation_euler = (0, d(-20), 0)
    secs = []
    for k in range(10):
        t = k / 9
        secs.append((t * 0.9, 0.16 * (1 - t) + 0.01, 0.16 * (1 - t) + 0.01, 0.25 * t * t))
    loft('Corno', secs, P('Corallo', '#e8101a', rough=0.15), p)
    torus('Anellino', 0.06, 0.015, gold(), p, (0, 0, -0.03), rot=(d(90), 0, 0))
    hs = pivot('Ferro', R(), (-0.35, 0.1, 0.35)); hs.rotation_euler = (d(90), 0, 0)
    for k in range(19):
        a = d(-40 + k * 14)
        ellipsoid(f'Ferro{k}', (0.09, 0.07, 0.07), P('Ferro', '#9aa0aa', metal=0.9, rough=0.3), hs, (0.3 * math.cos(a), 0.3 * math.sin(a), 0), segs=10)
    for k in range(5):
        ellipsoid(f'Stella{k}', (0.04, 0.04, 0.04), E('Stella', '#ffe14a', 8), R(), (0.4 * math.cos(k * 1.3), -0.2, 0.5 + 0.35 * math.sin(k * 1.3)), segs=6)


def i_execute():
    p = pivot('Mannaia', R()); p.rotation_euler = (0, d(25), 0)
    PR.box('Lama', (0.6, 0.04, 0.45), P('Lama', '#c8ccd4', metal=0.95, rough=0.2), (0.05, 0, 0.55), parent=p, bevel=0.03)
    PR.box('Filo', (0.6, 0.05, 0.04), E('Filo rosso', '#ff3030', 4), (0.05, 0, 0.32), parent=p, bevel=0.01)
    PR.cylx('Manico', 0.05, 0.5, P('Manico nero', '#1a1a1a', rough=0.4), (-0.75, 0, 0.7), parent=p)
    ellipsoid('Teschio', (0.22, 0.2, 0.2), P('Osso', '#ece4d0', rough=0.5), R(), (-0.25, 0, 0.18))
    for s in (1, -1):
        ellipsoid(f'Orbita{s}', (0.06, 0.03, 0.06), P('Nero', '#050505'), R(), (-0.17 + 0.08 * s, -0.18, 0.2), segs=8)


def i_firstStrike():
    for s in (1, -1):
        PR.cyly(f'Tubo{s}', 0.13, 0.5, P('Binocolo', '#2a2a2a', rough=0.5), (0.17 * s, -0.25, 0.2))
        PR.cyly(f'Lente{s}', 0.11, 0.02, E('Lente', '#7fffd8', 3), (0.17 * s, -0.27, 0.2))
    PR.box('Ponte', (0.15, 0.2, 0.1), P('Binocolo', '#2a2a2a', rough=0.5), (0, 0, 0.25), bevel=0.03)
    PR.box('Ghiera', (0.06, 0.06, 0.08), brass(), (0, 0, 0.35), bevel=0.02)


def i_dashStrike():
    hat = P('Feltro nero', '#1a1a20', rough=0.8)
    p = pivot('Cappello', R()); p.rotation_euler = (d(-10), 0, d(-20))
    ellipsoid('Tesa', (0.55, 0.45, 0.04), hat, p, (0, 0, 0.1))
    ellipsoid('Cupola', (0.32, 0.28, 0.2), hat, p, (0, 0, 0.2))
    ellipsoid('Coccarda', (0.07, 0.07, 0.03), P('Coccarda', '#d81a2a'), p, (0.1, -0.27, 0.22), rot=(d(80), 0, 0), segs=10)
    green = P('Piume', '#1a3a2a', rough=0.7)
    for k in range(9):
        q = pivot(f'Piuma{k}', p, (0.2, 0.1, 0.25)); q.rotation_euler = (d(-20 + 6 * k), d(60 - 4 * k), 0)
        ellipsoid(f'Piuma{k}', (0.06, 0.03, 0.4), green, q, (0, 0, 0.35), segs=8)


def i_lastStand():
    m = P('Cuore', '#d81a3a', rough=0.25, sss=0.2)
    for s in (1, -1):
        ellipsoid(f'Lobo{s}', (0.3, 0.25, 0.3), m, R(), (0.2 * s, 0, 0.55))
    p = pivot('Punta', R(), (0, 0, 0.35)); p.rotation_euler = (0, d(180), 0)
    tube('Punta', 0.42, 0.0, 0.45, m, p, sx=1.0, sy=0.6, down=False)
    PR.box('Cerotto', (0.55, 0.27, 0.12), P('Cerotto', '#f0d8b8', rough=0.8), (0, -0.12, 0.5), rot=(d(90), d(30), 0), bevel=0.04)
    PR.box('Cerotto2', (0.55, 0.27, 0.12), P('Cerotto', '#f0d8b8', rough=0.8), (0, -0.13, 0.5), rot=(d(90), d(-30), 0), bevel=0.04)


def i_shield():
    p = pivot('Scudo', R(), (0, 0, 0.55)); p.rotation_euler = (d(80), 0, 0)
    PR.cylz('Ottagono', 0.6, 0.06, P('Rosso stop', '#c8101a', rough=0.35, metal=0.3), (0, 0, 0), parent=p) if False else None
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, segments=8, radius=0.62)
    f = list(bm.faces)[0]
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, 0.06), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    U.finish('Cartello', bm, P('Rosso stop', '#c8101a', rough=0.35, metal=0.3), p, (0, 0, 0), (0, 0, d(22.5)), smooth=False)
    torus('Bordo', 0.56, 0.025, M('white'), p, (0, 0, 0.07), sc=(1, 1, 1))
    text('Stop', 'STOP', 0.3, M('white'), (0, 0, 0.075), rot=(0, 0, 0), parent=p)
    for k in range(8):
        a = k * math.tau / 8 + d(22.5)
        ellipsoid(f'Rivetto{k}', (0.03, 0.03, 0.02), M('steel'), p, (0.48 * math.cos(a), 0.48 * math.sin(a), 0.075), segs=6)
    for k in range(3):
        PR.box(f'Ammaccatura{k}', (0.12, 0.01, 0.02), P('Graffio', '#ffd0d0'), (0.2 - k * 0.15, -0.07, 0.4 + 0.1 * k), rot=(0, d(30 * k), 0), bevel=0.003)


def i_poisonCloud():
    cu = P('Rame verde', '#3aa08a', metal=0.6, rough=0.4)
    PR.cylz('Pompa', 0.28, 0.7, cu, (0, 0, 0))
    ellipsoid('Cupola', (0.28, 0.28, 0.12), cu, R(), (0, 0, 0.7))
    rod('Lancia', (0.15, 0, 0.55), (0.65, -0.1, 0.9), 0.025, brass())
    cloud = alpha(P('Verderame', '#40e0b0', emit=lin('#30c090'), strength=1.0, rough=1.0), 0.65)
    for k in range(6):
        puff(f'Nube{k}', 0.6 + 0.12 * k, -0.1, 0.95 + 0.1 * math.sin(k * 1.4), 0.12 + 0.03 * k, cloud)


def i_freeze():
    ice = alpha(P('Ghiaccio', '#bfefff', emit=lin('#9adcff'), strength=0.8, rough=0.05), 0.85)
    for k in range(6):
        p = pivot(f'Braccio{k}', R(), (0, 0, 0.6)); p.rotation_euler = (0, d(k * 60), 0)
        tube(f'Raggio{k}', 0.07, 0.03, 0.6, ice, p, down=False, sy=0.5)
        for j, z in enumerate((0.25, 0.42)):
            for s in (1, -1):
                q = pivot(f'Ramo{k}{j}{s}', p, (0, 0, z)); q.rotation_euler = (0, d(50 * s), 0)
                tube(f'Ramo{k}{j}{s}', 0.045, 0.015, 0.22 - 0.06 * j, ice, q, down=False, sy=0.5)
    ellipsoid('Cuore cristallo', (0.16, 0.08, 0.16), ice, R(), (0, 0, 0.6), segs=6)


def i_orbit():
    gl = alpha(P('Vetro barattolo', '#e0f0e8', rough=0.03), 0.3)
    loft('Barattolo', [(0, 0.3, 0.3, 0), (0.7, 0.32, 0.32, 0), (0.82, 0.22, 0.22, 0)], gl, R())
    PR.cylz('Coperchio', 0.24, 0.1, P('Coperchio', '#c8a040', metal=0.8, rough=0.3), (0, 0, 0.82))
    rnd = random.Random(4)
    for k in range(9):
        ellipsoid(f'Lucciola{k}', (0.04, 0.04, 0.04), E('Lucciola', '#d8ff6a', 12), R(), (rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), rnd.uniform(0.15, 0.65)), segs=6)
    for k in range(4):
        a = k * math.tau / 4
        ellipsoid(f'Fuori{k}', (0.035, 0.035, 0.035), E('Lucciola', '#d8ff6a', 12), R(), (0.55 * math.cos(a), 0.55 * math.sin(a), 0.5 + 0.2 * math.sin(a * 2)), segs=6)


def i_chain():
    PR.box('Batteria', (0.8, 0.45, 0.5), P('Batteria', '#1a1a20', rough=0.4), (0, 0, 0.25), bevel=0.04)
    PR.box('Fascia', (0.82, 0.47, 0.12), P('Batteria rossa', '#d82a2a', rough=0.4), (0, 0, 0.32), bevel=0.02)
    for x, c in ((-0.25, '#d82a2a'), (0.25, '#222222')):
        PR.cylz(f'Polo{x}', 0.06, 0.1, P(f'Polo {c}', c, metal=0.6), (x, 0, 0.5))
    pts = [(-0.25, 0.6), (-0.05, 0.85), (-0.2, 0.9), (0.05, 1.2), (-0.1, 1.25), (0.2, 1.6)]
    bolt = E('Fulmine', '#9ad8ff', 10)
    for k in range(len(pts) - 1):
        rod(f'Fulmine{k}', (pts[k][0], -0.1, pts[k][1]), (pts[k + 1][0], -0.1, pts[k + 1][1]), 0.03, bolt)
    text('Volt', '12V', 0.15, M('white'), (0, -0.235, 0.15))


def i_curdBurst():
    st = P('Acciaio spino', '#c8ccd4', metal=0.9, rough=0.25)
    p = pivot('Spino', R(), (0, 0, 0)); p.rotation_euler = (0, d(-25), 0)
    PR.cylz('Asta', 0.035, 1.0, M('wood'), (0, 0, 0.4), parent=p)
    for k in range(5):
        a = k * math.tau / 5
        rod(f'Filo{k}', (0, 0, 0.0), (0.18 * math.cos(a), 0.18 * math.sin(a), 0.2), 0.02, st, parent=p)
        rod(f'Filo2{k}', (0.18 * math.cos(a), 0.18 * math.sin(a), 0.2), (0, 0, 0.42), 0.02, st, parent=p)
    cag = P('Cagliata', '#fff4d8', rough=0.7)
    for k in range(6):
        a = k * math.tau / 6
        ellipsoid(f'Grumo{k}', (0.09, 0.08, 0.07), cag, R(), (0.5 * math.cos(a), 0.3 * math.sin(a), 0.2 + 0.25 * math.sin(a)), segs=10)


def i_whey():
    PR.disk('Pozza', 0.7, 0.5, 0.03, alpha(P('Siero', '#e8f0c0', emit=lin('#c8e090'), strength=0.6, rough=0.05), 0.85))
    for k in range(3):
        torus(f'Onda{k}', 0.2 + k * 0.15, 0.012, P('Riflesso siero', '#ffffff'), R(), (0, 0, 0.04), sc=(1.3, 0.95, 1))
    PR.cylz('Bidone', 0.2, 0.55, M('steel'), (0.15, 0.1, 0.03))
    PR.cylz('Collo', 0.12, 0.15, M('steel'), (0.15, 0.1, 0.58))
    for k in range(3):
        ellipsoid(f'Goccia{k}', (0.05, 0.05, 0.08), P('Siero', '#e8f0c0', rough=0.05), R(), (-0.15 - 0.12 * k, -0.1, 0.55 - 0.15 * k), segs=8)


def i_aged():
    rind = P('Crosta', '#c8901a', rough=0.6)
    PR.cylz('Forma', 0.55, 0.45, rind, (0, 0, 0))
    PR.disk('Faccia', 0.53, 0.53, 0.46, P('Pasta stagionata', '#f0d080', rough=0.7))
    text('Marchio', 'PR', 0.22, P('Marchio', '#7a4a10'), (0, -0.56, 0.22))
    for k in range(3):
        PR.box(f'Tacca{k}', (0.02, 0.12, 0.35), P('Tacca', '#7a4a10'), (0.25 * (k - 1), 0, 0.47), rot=(0, 0, d(90)), bevel=0.005) if False else None
    p = pivot('Clessidra', R(), (0.55, -0.2, 0.0))
    PR.box('Base', (0.28, 0.28, 0.05), M('wood'), (0, 0, 0.025), parent=p, bevel=0.01)
    PR.box('Cima', (0.28, 0.28, 0.05), M('wood'), (0, 0, 0.6), parent=p, bevel=0.01)
    gl = alpha(P('Vetro', '#e8f4f0', rough=0.03), 0.4)
    loft('Ampolla', [(0.05, 0.11, 0.11, 0), (0.3, 0.02, 0.02, 0), (0.575, 0.11, 0.11, 0)], gl, p, n=14)
    loft('Sabbia', [(0.05, 0.1, 0.1, 0), (0.15, 0.06, 0.06, 0)], P('Sabbia', '#e8c060'), p)


def i_tempo():
    m = P('Metronomo', '#7a3a1a', rough=0.35)
    loft('Corpo', [(0, 0.35, 0.22, 0), (0.9, 0.08, 0.08, 0)], m, R(), n=4, rot=(0, 0, d(45)))
    PR.box('Quadrante', (0.3, 0.02, 0.5), P('Avorio', '#f4e8c8'), (0, -0.14, 0.4), bevel=0.005)
    p = pivot('Asta', R(), (0, -0.17, 0.12)); p.rotation_euler = (0, d(-22), 0)
    PR.box('Pendolo', (0.03, 0.02, 0.8), gold(), (0, 0, 0.4), parent=p, bevel=0.005)
    PR.box('Peso', (0.1, 0.05, 0.08), gold(), (0, 0, 0.55), parent=p, bevel=0.01)
    for k, (x, z) in enumerate(((0.45, 0.8), (0.6, 0.45))):
        ellipsoid(f'Nota{k}', (0.08, 0.05, 0.06), E('Nota', '#ff6ad0', 2), R(), (x, 0, z), rot=(0, d(-25), 0), segs=10)
        PR.box(f'Gambo{k}', (0.02, 0.02, 0.22), E('Nota', '#ff6ad0', 2), (x + 0.07, 0, z + 0.11), bevel=0.005)


def i_confetti():
    p = pivot('Cono', R(), (0, 0, 0)); p.rotation_euler = (0, d(35), 0)
    tube('Cono', 0.04, 0.22, 0.7, P('Cartone festa', '#ff6ad0', rough=0.5), p, down=False)
    for k in range(4):
        torus(f'Striscia{k}', 0.07 + 0.04 * k, 0.012, P('Oro carta', '#ffd23a'), p, (0, 0, 0.12 + 0.15 * k))
    rnd = random.Random(7)
    cols = ['#ff4a6a', '#4ad0ff', '#ffe14a', '#8cff8a', '#c08aff']
    for k in range(22):
        c = cols[k % 5]
        PR.box(f'Coriandolo{k}', (0.06, 0.06, 0.008), P(f'Coriandolo {c}', c, rough=0.4), (0.45 + rnd.uniform(-0.2, 0.45), rnd.uniform(-0.2, 0.2), 0.6 + rnd.uniform(-0.2, 0.5)),
               rot=(rnd.uniform(0, 3), rnd.uniform(0, 3), rnd.uniform(0, 3)), bevel=0.002)


def i_brindisi():
    glass_ = alpha(P('Vetro calice', '#e8f0f4', rough=0.03), 0.4)
    for s in (1, -1):
        p = pivot(f'Calice{s}', R(), (0.25 * s, 0, 0)); p.rotation_euler = (0, d(-14 * s), 0)
        PR.cylz(f'Base{s}', 0.18, 0.025, glass_, (0, 0, 0), parent=p)
        PR.cylz(f'Stelo{s}', 0.025, 0.4, glass_, (0, 0, 0.025), parent=p)
        loft(f'Coppa{s}', [(0.42, 0.04, 0.04, 0), (0.5, 0.18, 0.18, 0), (0.85, 0.2, 0.2, 0)], glass_, p)
        loft(f'Vino{s}', [(0.44, 0.03, 0.03, 0), (0.5, 0.16, 0.16, 0), (0.72, 0.18, 0.18, 0)], P('Lambrusco', '#8a1040', rough=0.05), p)
    for k in range(6):
        a = k * math.tau / 6
        PR.box(f'Raggio{k}', (0.03, 0.01, 0.12), E('Brillio', '#ffe14a', 2.5), (0.0 + 0.1 * math.cos(a), -0.05, 1.05 + 0.15 * math.sin(a)), rot=(0, -a + d(90), 0), bevel=0.004)


# ------------------------------------------------------------------ benefattori
def p_heart():
    m = P('Cuore nonna', '#ff6b8b', rough=0.25, sss=0.2)
    for s in (1, -1):
        ellipsoid(f'Lobo{s}', (0.3, 0.25, 0.3), m, R(), (0.2 * s, 0, 0.55))
    p = pivot('Punta', R(), (0, 0, 0.35)); p.rotation_euler = (0, d(180), 0)
    tube('Punta', 0.42, 0.0, 0.45, m, p, sx=1.0, sy=0.6, down=False)


def p_gear():
    m = P('Ingranaggio', '#ff9a2a', metal=0.8, rough=0.3)
    p = pivot('Ruota', R(), (0, 0, 0.5)); p.rotation_euler = (d(80), 0, 0)
    PR.cylz('Disco', 0.45, 0.15, m, (0, 0, -0.075), parent=p)
    for k in range(10):
        a = k * math.tau / 10
        PR.box(f'Dente{k}', (0.16, 0.14, 0.15), m, (0.52 * math.cos(a), 0.52 * math.sin(a), 0), rot=(0, 0, a), parent=p, bevel=0.02)
    PR.cylz('Foro', 0.15, 0.17, P('Foro', '#3a2010'), (0, 0, -0.085), parent=p)


def p_cross():
    m = P('Croce', '#7ee0ff', metal=0.3, rough=0.25)
    PR.box('Asta', (0.22, 0.16, 1.1), m, (0, 0, 0.55), bevel=0.04)
    PR.box('Braccio', (0.75, 0.16, 0.22), m, (0, 0, 0.72), bevel=0.04)
    ellipsoid('Gemma', (0.07, 0.04, 0.07), E('Gemma', '#ffffff', 5), R(), (0, -0.09, 0.72), segs=10)


def p_bottle():
    g = P('Vetro Lambrusco', '#5a1028', rough=0.06)
    loft('Bottiglia', [(0, 0.22, 0.22, 0), (0.62, 0.22, 0.22, 0), (0.8, 0.08, 0.08, 0), (1.05, 0.07, 0.07, 0)], g, R())
    PR.cylz('Capsula', 0.075, 0.12, P('Capsula', '#c03a6a', metal=0.6), (0, 0, 1.0))
    PR.box('Etichetta', (0.02, 0.32, 0.25), P('Etichetta', '#f4e8c8'), (0, -0.21, 0.32), rot=(0, 0, d(90)), bevel=0.003)


def p_flask():
    gl = alpha(P('Vetro beuta', '#e8f4f0', rough=0.03), 0.4)
    loft('Beuta', [(0, 0.45, 0.45, 0), (0.1, 0.45, 0.45, 0), (0.6, 0.1, 0.1, 0), (0.95, 0.1, 0.1, 0)], gl, R())
    loft('Liquido', [(0.02, 0.42, 0.42, 0), (0.1, 0.42, 0.42, 0), (0.35, 0.26, 0.26, 0)], E('Liquido verde', '#8cff8a', 2.5), R())
    PR.cylz('Tappo', 0.11, 0.1, P('Sughero', '#a07a4a', rough=0.8), (0, 0, 0.95))
    for k in range(4):
        ellipsoid(f'Bolla{k}', (0.04, 0.04, 0.04), E('Liquido verde', '#8cff8a', 2.5), R(), (0.05 * math.sin(k), 0, 1.15 + k * 0.12), segs=6)


def p_cheese():
    rind = cloth('Crosta grana', 'polyhaven_concrete_floor_worn_001', 0.6, (1.25, 0.85, 0.35))
    p = pivot('Spicchio', R())
    import bmesh
    bm = bmesh.new()
    pts = [(0, 0)] + [(0.7 * math.cos(a), 0.7 * math.sin(a)) for a in [d(-25 + 50 * k / 8) for k in range(9)]]
    vs = [bm.verts.new((x, y, 0)) for x, y in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, 0.42), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    U.finish('Spicchio', bm, P('Pasta grana', '#f0d080', rough=0.7), p, (-0.3, 0, 0), (0, 0, d(-60)), smooth=False)
    tube('Crosta', 0.71, 0.71, 0.42, rind, p, (-0.3, 0, 0), down=False) if False else None
    for k in range(6):
        ellipsoid(f'Cristallo{k}', (0.03, 0.03, 0.02), P('Cristalli', '#fff8e0'), R(), (-0.1 + 0.08 * k, -0.1 - 0.05 * k, 0.43), segs=6)


def p_note():
    m = P('Nota', '#ff6ad0', rough=0.2, metal=0.3)
    p = pivot('Nota', R(), (0, 0, 0)); p.rotation_euler = (0, 0, d(-20))
    for k, x in enumerate((-0.3, 0.3)):
        ellipsoid(f'Testa{k}', (0.2, 0.14, 0.15), m, p, (x, 0, 0.15 + 0.15 * k), rot=(0, d(-25), 0))
        PR.box(f'Gambo{k}', (0.06, 0.06, 0.75), m, (x + 0.17, 0, 0.55 + 0.15 * k), parent=p, bevel=0.02)
    PR.box('Travatura', (0.66, 0.08, 0.14), m, (0.17, 0, 1.0), rot=(0, d(-14), 0), parent=p, bevel=0.03)


# ------------------------------------------------------------------ ricompense
def r_boon():
    """Il Calice di Villa Angeli: coppa d'oro con il siero luminoso e le gemme dei benefattori."""
    g = gold()
    loft('Calice', [(0.0, 0.34, 0.34, 0), (0.05, 0.32, 0.32, 0), (0.1, 0.12, 0.12, 0), (0.35, 0.07, 0.07, 0), (0.42, 0.13, 0.13, 0),
                    (0.48, 0.08, 0.08, 0), (0.6, 0.24, 0.24, 0), (0.85, 0.36, 0.36, 0), (1.0, 0.4, 0.4, 0)], g, R())
    torus('Nodo', 0.12, 0.035, g, R(), (0, 0, 0.42))
    torus('Orlo', 0.4, 0.035, g, R(), (0, 0, 1.0))
    torus('Fascia', 0.3, 0.025, brass(), R(), (0, 0, 0.72))
    ellipsoid('Siero', (0.37, 0.37, 0.06), E('Siero', '#7fffd8', 4), R(), (0, 0, 0.95), segs=20)
    cols = ['#ff6b8b', '#ff9a2a', '#7ee0ff', '#c03a6a', '#8cff8a']
    for k in range(5):
        a = k * math.tau / 5 - math.pi / 2
        ellipsoid(f'Gemma{k}', (0.06, 0.04, 0.07), E(f'Gemma {cols[k]}', cols[k], 2.5), R(), (0.31 * math.cos(a), 0.31 * math.sin(a), 0.78), segs=10)
    for s_ in (1, -1):
        pts = [(s_ * (0.33 + 0.16 * math.sin(t / 8 * math.pi)), 0, 0.62 + 0.28 * t / 8) for t in range(9)]
        for k in range(8):
            PR.rod(f'Manico{s_}{k}', pts[k], pts[k + 1], 0.035, g)
    for k in range(6):
        a = k * math.tau / 6
        ellipsoid(f'Scintilla{k}', (0.03, 0.03, 0.03), E('Scintilla', '#fff6b0', 8), R(), (0.5 * math.cos(a), 0.5 * math.sin(a), 1.15 + 0.12 * math.sin(k * 2)), segs=6)


def r_besi():
    """Sacco di juta pieno di Bèsi, con le monete che ne escono."""
    jute = P('Juta', '#b8894a', rough=0.95)
    loft('Sacco', [(0.0, 0.28, 0.24, 0), (0.08, 0.4, 0.36, 0), (0.4, 0.44, 0.4, 0), (0.7, 0.3, 0.28, 0), (0.82, 0.14, 0.13, 0), (0.86, 0.15, 0.14, 0), (1.0, 0.24, 0.2, 0)], jute, R())
    torus('Corda', 0.15, 0.03, P('Corda', '#6a4a24', rough=0.9), R(), (0, 0, 0.84))
    text('Marchio', 'B', 0.34, P('Inchiostro', '#3a1a08', rough=0.8), (0, -0.425, 0.42), extrude=0.01)
    for k in range(6):
        PR.cylz(f'Moneta{k}', 0.13, 0.04, gold(), (0.05 * math.sin(k * 1.7), 0.03 * math.cos(k), 0.95 + k * 0.035))
    for k, (x, y, rx) in enumerate([(-0.45, -0.25, 0), (-0.55, 0.05, 30), (0.5, -0.3, 60), (0.38, -0.45, 0)]):
        p = pivot(f'Moneta terra{k}', R(), (x, y, 0.03)); p.rotation_euler = (d(rx), 0, d(k * 40))
        PR.cylz(f'Moneta terra{k}m', 0.13, 0.04, gold(), (0, 0, -0.02), parent=p)


def r_cure():
    PR.cylz('Piatto', 0.7, 0.05, M('white'), (0, 0, 0))
    torus('Bordo piatto', 0.67, 0.04, M('white'), R(), (0, 0, 0.06))
    ellipsoid('Pure', (0.45, 0.35, 0.14), P('Purè', '#f0e4b8', rough=0.6), R(), (0.05, 0.1, 0.12))
    p = pivot('Cotechino', R(), (-0.05, -0.15, 0.18)); p.rotation_euler = (0, 0, d(10))
    for k in range(4):
        PR.cylx(f'Fetta{k}', 0.13, 0.06, P('Cotechino', '#c8607a', rough=0.45), (-0.3 + k * 0.16, 0, 0.0), parent=p)
        for j in range(4):
            ellipsoid(f'Lardo{k}{j}', (0.005, 0.02, 0.02), P('Lardo', '#f8c8d0'), p, (-0.3 + k * 0.16 + 0.065, 0.06 * math.cos(j * 1.6), 0.06 * math.sin(j * 1.6)), segs=6)
    for k in range(5):
        ellipsoid(f'Lenticchia{k}', (0.05, 0.05, 0.02), P('Lenticchie', '#7a5a30'), R(), (0.35 + 0.06 * math.cos(k), -0.25 + 0.06 * math.sin(k), 0.08), segs=6)


def r_boss():
    """Teschio con la corona di ferro e gli occhi rossi: il boss della zona."""
    bone = P('Osso', '#ece4d0', rough=0.5)
    ellipsoid('Cranio', (0.4, 0.38, 0.38), bone, R(), (0, 0, 0.55))
    PR.box('Mascella', (0.42, 0.3, 0.2), bone, (0, -0.05, 0.22), bevel=0.06)
    for s in (1, -1):
        ellipsoid(f'Orbita{s}', (0.12, 0.06, 0.12), P('Nero', '#050505'), R(), (0.15 * s, -0.34, 0.55), segs=10)
        ellipsoid(f'Occhio{s}', (0.075, 0.04, 0.075), E('Occhio rosso', '#ff2a2a', 14), R(), (0.15 * s, -0.355, 0.55), segs=10)
    for k in range(5):
        PR.box(f'Dente{k}', (0.06, 0.03, 0.08), M('white'), (-0.14 + k * 0.07, -0.21, 0.27), bevel=0.01)
    tube('Naso', 0.05, 0.0, 0.1, P('Nero', '#050505'), R(), (0, -0.36, 0.4), down=False)
    iron = P('Ferro corona', '#3a3a44', metal=0.85, rough=0.35)
    torus('Corona', 0.33, 0.05, iron, R(), (0, 0, 0.84))
    for k in range(7):
        a = k * math.tau / 7 - math.pi / 2
        loft(f'Punta{k}', [(0, 0.06, 0.06, 0), (0.24, 0.005, 0.005, 0)], iron, R(), (0.33 * math.cos(a), 0.33 * math.sin(a), 0.86))
        ellipsoid(f'Rubino{k}', (0.035, 0.035, 0.035), E('Rubino', '#ff3a3a', 3), R(), (0.36 * math.cos(a), 0.36 * math.sin(a), 0.84), segs=8)
    for s in (1, -1):
        PR.rod(f'Crepa{s}', (0.08 * s, -0.36, 0.78), (0.16 * s, -0.33, 0.68), 0.012, P('Nero', '#050505'))


def cartello(txt, col):
    """Cartello stradale di legno a freccia su un palo, con la scritta."""
    wood = PR.M('wood') if hasattr(PR, 'M') else P('Legno', '#8a5a30')
    PR.cylz('Palo', 0.06, 1.3, P('Palo', '#6a4224', rough=0.8), (0, 0.06, 0))
    PR.cylz('Base', 0.22, 0.08, P('Zolla', '#4a6a2a', rough=0.9), (0, 0.06, 0))
    import bmesh
    bm = bmesh.new()
    pts = [(-0.6, 0.85), (0.4, 0.85), (0.68, 1.06), (0.4, 1.27), (-0.6, 1.27)]
    vs = [bm.verts.new((x, 0, z)) for x, z in pts]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0.07, 0), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    U.finish('Tavola', bm, P(f'Tavola {col}', col, rough=0.55), R(), (0, -0.04, 0), (0, 0, 0), smooth=False)
    text('Scritta', txt, 0.2 if len(txt) < 7 else 0.15, P('Bianco scritta', '#fff8e0', rough=0.5), (0.02, -0.05, 1.06), extrude=0.008)
    for x in (-0.5, 0.3):
        PR.cylz(f'Chiodo{x}', 0.02, 0.02, M('steel'), (x, -0.05, 1.2), parent=None)


def r_next():
    cartello('AVANTI', '#1a6a3a')
    ellipsoid('Lucciola', (0.05, 0.05, 0.05), E('Lucciola', '#ffe14a', 8), R(), (0.55, -0.1, 1.45), segs=8)


def r_start():
    cartello('PARTI!', '#a8281e')
    p = pivot('Maschera', R(), (-0.25, -0.12, 0.55)); p.rotation_euler = (d(-10), 0, d(10))
    ellipsoid('Maschera corpo', (0.17, 0.1, 0.15), P('Gomma maschera', '#2a2a30', rough=0.6), p, (0, 0, 0), segs=12)
    for s in (1, -1):
        ellipsoid(f'Lente{s}', (0.06, 0.03, 0.06), E('Lente', '#7fffd8', 2), p, (0.08 * s, -0.08, 0.04), segs=8)
    tube('Filtro', 0.07, 0.07, 0.1, P('Filtro', '#6a7a5a', rough=0.5), p, (0, -0.12, -0.07), rot=(d(90), 0, 0), down=False)


def r_antidoto():
    gl = alpha(P('Vetro fiala', '#e8fff0', rough=0.03), 0.35)
    loft('Fiala', [(0, 0.22, 0.22, 0), (0.75, 0.22, 0.22, 0), (0.85, 0.12, 0.12, 0), (1.0, 0.12, 0.12, 0)], gl, R())
    loft('Antidoto', [(0.02, 0.2, 0.2, 0), (0.6, 0.2, 0.2, 0)], E('Antidoto', '#60ff90', 4), R())
    PR.cylz('Tappo', 0.14, 0.14, M('steel'), (0, 0, 1.0))
    PR.box('Etichetta', (0.02, 0.26, 0.16), M('white'), (0, -0.215, 0.35), rot=(0, 0, d(90)), bevel=0.003)
    PR.box('Croce1', (0.02, 0.1, 0.03), red(), (0, -0.23, 0.35), rot=(0, 0, d(90)), bevel=0.002)
    PR.box('Croce2', (0.02, 0.03, 0.1), red(), (0, -0.23, 0.35), rot=(0, 0, d(90)), bevel=0.002)


ICONS = {f'i_{k[2:]}': f for k, f in list(globals().items()) if k.startswith('i_') and callable(f)}
ICONS.update({f'i_pat_{k[2:]}': f for k, f in list(globals().items()) if k.startswith('p_') and callable(f)})
ICONS.update({f'i_r_{k[2:]}': f for k, f in list(globals().items()) if k.startswith('r_') and callable(f)})
ANIM = {k: 12 for k in ICONS if k.startswith('i_r_')}
SWAY = 0.75  # oscillazione (rad) delle icone ricompensa: si vedono in 3D senza mostrare il retro


def frame(scn, co, key=''):
    pts = []
    root = U.PIV['Radice']
    angs = [SWAY * math.sin(math.tau * i / 12) for i in range(12)] if key in ANIM else [root.rotation_euler.z]
    for a in angs:
        root.rotation_euler.z = a
        bpy.context.view_layer.update()
        for o in U.COLL.objects:
            if o.type in ('MESH', 'FONT'):
                pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    root.rotation_euler.z = 0
    bpy.context.view_layer.update()
    ctr = sum(pts, Vector()) / len(pts)
    el = math.radians(28)
    co.location = ctr + Vector((0, -math.cos(el), math.sin(el))) * 30
    co.rotation_euler = (ctr - co.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.context.view_layer.update()
    inv = co.matrix_world.inverted()
    cs = [inv @ p for p in pts]
    cx = (max(c.x for c in cs) + min(c.x for c in cs)) / 2
    cy = (max(c.y for c in cs) + min(c.y for c in cs)) / 2
    co.location = co.matrix_world @ Vector((cx, cy, 0))
    ext = max(max(c.x for c in cs) - min(c.x for c in cs), max(c.y for c in cs) - min(c.y for c in cs))
    co.data.ortho_scale = ext * 1.12
    scn.render.resolution_x = scn.render.resolution_y = PX


def run(keys, preview=False):
    out = {}
    for key in keys:
        U.clear()
        co = U.stage()
        pivot('Radice')
        ICONS[key]()
        scn = bpy.context.scene
        scn.render.line_thickness = 1.2
        bpy.context.view_layer.update()
        frame(scn, co, key)
        n = ANIM.get(key, 1)
        if preview:
            scn.render.film_transparent = False
            scn.render.filepath = os.path.join(U.ART, 'anteprime', key + '.png')
            bpy.ops.render.render(write_still=True)
        else:
            for i in range(n):
                if key in ANIM:
                    U.PIV['Radice'].rotation_euler.z = SWAY * math.sin(math.tau * i / n)
                bpy.context.view_layer.update()
                scn.render.filepath = os.path.join(U.OUT, key, f'idle_{i}.png')
                bpy.ops.render.render(write_still=True)
            c = world_to_camera_view(scn, co, Vector((0, 0, 0)))
            json.dump({'feet': [round(c.x * PX, 1), round((1 - c.y) * PX, 1)], 'ppm': 1, 'anims': {'idle': n}},
                      open(os.path.join(U.OUT, key, 'meta.json'), 'w'))
        out[key] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in U.COLL.objects if o.type == 'MESH')
    return {'ok': True, 'n': len(out), 'tris': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(ICONS)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv)))
