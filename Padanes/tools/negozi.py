"""Botteghe di Villa Angeli (l'hub): piccoli negozi con tettoia, bancone e insegna, modellati in Blender.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/negozi.py -- [varianti...] [--preview]
  python tools/pack_sprites.py --dst assets/oggetti p_negozio_armeria p_negozio_tiro p_negozio_bottega
Stessa camera e scala di tools/props.py. Ingombro di gioco: rettangolo 150 x 60 (circa 4,3 x 3 m).
"""
import json, math, random, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, torus, lin, d  # noqa: E402
from props import box, cylz, cylx, cyly, rod, disk, text, fan, M, P, T, R  # noqa: E402

W, DEP = 4.2, 1.8  # larghezza e profondità del chiosco (m)
SIGN = {'armeria': ("L'ARMERIA DI TULLIO", '#7a1a12', '#ffe9a0'),
        'tiro': ('TIRO A SEGNO', '#14406a', '#ffe14a'),
        'bottega': ('BOTTEGA DI NONNA INES', '#1a5a2a', '#fff4d8')}
AWN = {'armeria': ('#b8281e', '#f0e6d0'), 'tiro': ('#1a5ab8', '#f4f0e0'), 'bottega': ('#2a8a3a', '#f6f0dc')}


def shell(v):
    """Chiosco aperto visto dall'alto: parete di fondo con la merce, tettoia corta, bancone e insegna in cima."""
    wall = M('plaster')
    wood = M('wood')
    yb = DEP / 2 - 0.08
    box('Parete fondo', (W, 0.15, 2.6), wall, (0, yb, 1.3), bevel=0.02)
    box('Zoccolo fondo', (W, 0.17, 0.4), P('Zoccolo', '#8a6a4a', rough=0.8), (0, yb, 0.2), bevel=0.01)
    for s in (1, -1):
        box(f'Fianco{s}', (0.12, DEP, 1.1), wood, (s * (W / 2 - 0.06), 0, 0.55), bevel=0.02)
        box(f'Montante{s}', (0.18, 0.18, 2.9), wood, (s * (W / 2 - 0.09), yb - 0.05, 1.45), bevel=0.02)
    box('Pavimento', (W, DEP, 0.06), M('planks'), (0, 0, 0.03), bevel=0.01)
    # tettoia corta a strisce, appesa sopra la parete di fondo
    a, b = AWN[v]
    ca, cb = P(f'Tenda {a}', a, rough=0.65), P(f'Tenda {b}', b, rough=0.65)
    n = 9
    sw = W / n
    for k in range(n):
        x = -W / 2 + sw / 2 + k * sw
        box(f'Telo{k}', (sw, 0.75, 0.03), ca if k % 2 else cb, (x, yb - 0.33, 2.62), rot=(d(-28), 0, 0), bevel=0.004)
        rim = [(x - sw / 2, yb - 0.66, 2.44), (x, yb - 0.66, 2.24), (x + sw / 2, yb - 0.66, 2.44)]
        fan(f'Mantovana{k}', rim[::2], rim[1], ca if k % 2 else cb)
    # bancone
    box('Bancone', (W - 0.3, 0.55, 0.95), wood, (0, -DEP / 2 + 0.35, 0.475), bevel=0.03)
    box('Piano', (W - 0.2, 0.68, 0.06), P('Piano bancone', '#6a4024', rough=0.45), (0, -DEP / 2 + 0.35, 0.98), bevel=0.015)
    a2 = P(f'Fascia {a}', a, rough=0.6)
    box('Fascia bancone', (W - 0.3, 0.02, 0.25), a2, (0, -DEP / 2 + 0.07, 0.7), bevel=0.005)
    # insegna sul colmo
    name, bg, fg = SIGN[v]
    zs = 3.05
    box('Cornice', (W * 0.92, 0.08, 0.66), P('Cornice oro', '#d8b048', metal=0.8, rough=0.3), (0, yb, zs), bevel=0.03)
    box('Insegna', (W * 0.88, 0.1, 0.56), P(f'Insegna {bg}', bg, rough=0.5), (0, yb - 0.02, zs), bevel=0.02)
    size = 0.3 if len(name) < 16 else 0.25
    text('Scritta', name, size, P(f'Scritta {fg}', fg, emit=lin(fg), strength=2.5), (0, yb - 0.08, zs), extrude=0.012)
    # lanterne
    for s in (1, -1):
        cylz(f'Lanterna{s}', 0.08, 0.2, P('Lanterna', '#ffcf6a', emit=lin('#ffb040'), strength=5), (s * (W / 2 - 0.1), yb - 0.25, 2.15))
        cylz(f'Lanterna cappello{s}', 0.11, 0.05, M('dark'), (s * (W / 2 - 0.1), yb - 0.25, 2.35))


def tool(name, x, z, kind, scale=1.0):
    """Arma appesa alla parete di fondo."""
    y = DEP / 2 - 0.2
    wood = P('Manico', '#8a5a30', rough=0.6)
    steel = M('steel')
    s = scale
    if kind == 'badile':
        rod(name + 'Manico', (x, y, z - 0.6 * s), (x, y, z + 0.5 * s), 0.025, wood)
        box(name + 'Lama', (0.3 * s, 0.03, 0.36 * s), steel, (x, y, z - 0.75 * s), bevel=0.03)
    elif kind == 'forcone':
        rod(name + 'Manico', (x, y, z - 0.4 * s), (x, y, z + 0.6 * s), 0.025, wood)
        box(name + 'Traversa', (0.32 * s, 0.03, 0.04), steel, (x, y, z - 0.42 * s))
        for k in range(4):
            rod(name + f'Rebbio{k}', (x - 0.14 * s + k * 0.093 * s, y, z - 0.42 * s), (x - 0.14 * s + k * 0.093 * s, y, z - 0.82 * s), 0.012, steel)
    elif kind == 'falce':
        rod(name + 'Manico', (x, y, z - 0.6 * s), (x + 0.1 * s, y, z + 0.6 * s), 0.025, wood)
        pts = [(x + 0.1 * s + 0.5 * s * math.sin(t / 10 * 2.2), y, z + 0.6 * s - 0.2 * s * (1 - math.cos(t / 10 * 2.2)) - 0.05 * s * t / 10) for t in range(11)]
        for k in range(10):
            rod(name + f'Lama{k}', pts[k], pts[k + 1], 0.03 * s * (1 - k / 14), steel)
    elif kind == 'mannaia':
        rod(name + 'Manico', (x, y, z - 0.35 * s), (x, y, z), 0.03, wood)
        box(name + 'Lama', (0.3 * s, 0.03, 0.22 * s), steel, (x + 0.08 * s, y, z + 0.1 * s), bevel=0.01)
    elif kind == 'remo':
        rod(name + 'Manico', (x, y, z - 0.2 * s), (x, y, z + 0.7 * s), 0.025, wood)
        ellipsoid(name + 'Pala', (0.13 * s, 0.02, 0.32 * s), wood, R(), (x, y, z - 0.45 * s), segs=12)
    elif kind == 'mestolo':
        rod(name + 'Manico', (x, y, z - 0.2 * s), (x, y, z + 0.5 * s), 0.02, wood)
        ellipsoid(name + 'Coppa', (0.13 * s, 0.05, 0.11 * s), wood, R(), (x, y - 0.03, z - 0.3 * s), segs=12)


def m_negozio(v):
    shell(v)
    rnd = random.Random({'armeria': 1, 'tiro': 2, 'bottega': 3}[v])
    y = DEP / 2 - 0.2
    if v == 'armeria':
        # rastrelliera con gli attrezzi da mischia, un ceppo con la mannaia e una motosega sul bancone
        box('Rastrelliera', (W - 0.6, 0.06, 0.1), M('wood'), (0, y + 0.03, 2.1), bevel=0.01)
        for k, kind in enumerate(['badile', 'forcone', 'falce', 'remo', 'mestolo', 'badile']):
            tool(f'Attrezzo{k}', -1.55 + k * 0.62, 1.55, kind)
        cylz('Ceppo', 0.28, 0.3, M('bark'), (1.2, -DEP / 2 + 0.35, 1.06))
        tool('Mannaia banco', 1.2, 1.6, 'mannaia', 1.0)
        box('Motosega corpo', (0.42, 0.22, 0.24), P('Arancio motosega', '#e8641a', rough=0.4), (-0.9, -DEP / 2 + 0.35, 1.18), bevel=0.04)
        box('Motosega barra', (0.55, 0.04, 0.1), M('steel'), (-0.45, -DEP / 2 + 0.35, 1.15), bevel=0.02)
        box('Cartello prezzi', (0.5, 0.03, 0.35), P('Lavagna', '#1a2a1a', rough=0.9), (0.2, -DEP / 2 + 0.2, 1.25), rot=(d(-10), 0, 0), bevel=0.01)
        text('Prezzi', 'SCEGLI!', 0.09, P('Gesso', '#f0f0e0'), (0.2, -DEP / 2 + 0.17, 1.26))
    elif v == 'tiro':
        # bersagli rotondi sul fondo, fionde e balestre sul bancone, file di cotechini da lancio
        for k, x in enumerate((-1.3, 0.0, 1.3)):
            for j, (rr, col) in enumerate([(0.42, '#f4f0e0'), (0.32, '#d81a2a'), (0.22, '#f4f0e0'), (0.11, '#d81a2a')]):
                cyly(f'Bersaglio{k}_{j}', rr, 0.04 + j * 0.01, P(f'Bersaglio {col}', col, rough=0.6), (x, y - j * 0.012, 1.85))
            for t in range(2):
                rod(f'Freccia{k}{t}', (x + rnd.uniform(-0.2, 0.2), y - 0.05, 1.85 + rnd.uniform(-0.2, 0.2)), (x + rnd.uniform(-0.1, 0.1), y - 0.45, 1.95), 0.012, P('Asta', '#8a5a30'))
        # fionda
        wood = P('Manico', '#8a5a30', rough=0.6)
        fx = -1.0
        rod('Fionda manico', (fx, -DEP / 2 + 0.35, 1.06), (fx, -DEP / 2 + 0.35, 1.3), 0.03, wood)
        for s in (1, -1):
            rod(f'Fionda forca{s}', (fx, -DEP / 2 + 0.35, 1.3), (fx + 0.12 * s, -DEP / 2 + 0.35, 1.5), 0.025, wood)
        rod('Elastico', (fx - 0.12, -DEP / 2 + 0.43, 1.5), (fx + 0.12, -DEP / 2 + 0.43, 1.5), 0.01, P('Gomma rossa', '#c81a1a'))
        # balestra
        bx = 0.2
        box('Balestra fusto', (0.7, 0.08, 0.07), wood, (bx, -DEP / 2 + 0.35, 1.12), bevel=0.01)
        rod('Balestra arco', (bx + 0.3, -DEP / 2 + 0.2, 1.14), (bx + 0.3, -DEP / 2 + 0.7, 1.14), 0.02, M('steel'))
        # cotechini impilati
        for k in range(5):
            cylx(f'Cotechino{k}', 0.06, 0.32, P('Cotechino', '#a03a4a', rough=0.45), (1.15 + (k % 3) * 0.14 - (k // 3) * 0.07, -DEP / 2 + 0.35, 1.12 + (k // 3) * 0.11))
        # doppietta appesa
        rod('Doppietta canna', (-1.9, y, 1.2), (-1.9, y, 2.2), 0.03, M('dark'))
        box('Doppietta calcio', (0.12, 0.05, 0.35), wood, (-1.9, y, 1.05), bevel=0.03)
    else:
        # scaffali con forme di formaggio, vasetti, salami appesi, bilancia sul bancone
        shelf = M('wood')
        for z in (1.4, 1.9):
            box(f'Mensola{z}', (W - 0.6, 0.35, 0.05), shelf, (0, y - 0.1, z), bevel=0.01)
            for k in range(7):
                x = -1.6 + k * 0.53
                if (k + int(z * 10)) % 3 == 0:
                    cylz(f'Forma{z}{k}', 0.2, 0.16, P('Crosta grana', '#e0b050', rough=0.6), (x, y - 0.1, z + 0.025))
                else:
                    col = rnd.choice(['#c8302a', '#e8a020', '#7a2a5a', '#3a7a2a'])
                    cylz(f'Vasetto{z}{k}', 0.08, 0.2, P(f'Marmellata {col}', col, rough=0.15), (x, y - 0.1, z + 0.025))
                    cylz(f'Coperchio{z}{k}', 0.085, 0.04, P('Quadretti', '#e0e0d8'), (x, y - 0.1, z + 0.225))
        for k in range(6):
            x = -1.5 + k * 0.6
            rod(f'Spago{k}', (x, -DEP / 2 + 0.2, 2.6), (x, -DEP / 2 + 0.2, 2.35), 0.006, P('Spago', '#d8c8a0'))
            ellipsoid(f'Salame{k}', (0.07, 0.07, 0.22), P('Salame', '#8a3a2a', rough=0.55), R(), (x, -DEP / 2 + 0.2, 2.15), segs=10)
        cylz('Bilancia base', 0.18, 0.12, P('Bilancia', '#c8c8c0', metal=0.6, rough=0.3), (1.2, -DEP / 2 + 0.35, 1.06))
        cylz('Bilancia piatto', 0.24, 0.03, M('steel'), (1.2, -DEP / 2 + 0.35, 1.2))
        ellipsoid('Pane', (0.25, 0.14, 0.1), P('Pane', '#d89a4a', rough=0.7), R(), (-0.9, -DEP / 2 + 0.35, 1.12), segs=12)
        cylz('Forma banco', 0.3, 0.22, P('Crosta grana', '#e0b050', rough=0.6), (0.1, -DEP / 2 + 0.35, 1.06))
        box('Spicchio', (0.2, 0.1, 0.16), P('Pasta grana', '#f8e8a8', rough=0.7), (0.45, -DEP / 2 + 0.3, 1.14), rot=(0, 0, d(30)), bevel=0.01)


VARIANTS = ['armeria', 'tiro', 'bottega']
PR.BUILDERS['negozio'] = (m_negozio, VARIANTS)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    vs = [a for a in argv if not a.startswith('--')]
    if vs:
        PR.BUILDERS['negozio'] = (m_negozio, vs)
    print('@@JSON@@' + json.dumps(PR.run(['negozio'], preview='--preview' in argv, glb='--glb' in argv)))
