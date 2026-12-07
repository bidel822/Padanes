"""Dettagli a terra dei livelli (tombini, foglie, pozzanghere, volantini...), tre per zona, modellati in Blender.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/decal.py -- [varianti...] [--preview]
  python tools/pack_sprites.py --dst assets/oggetti p_dec_resid_0 ...
Stessa camera e scala di tools/props.py. Vengono dipinti una volta sola sul pavimento della stanza (js/draw.js).
"""
import json, math, random, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, torus, lin, d  # noqa: E402
from props import box, cylz, cylx, rod, disk, text, alpha, M, P, R  # noqa: E402


def flat(name, rx, ry, col, z=0.005, a=1.0, rough=0.6, metal=0.0):
    m = P(name, col, rough=rough, metal=metal)
    return disk(name, rx, ry, z + 0.04, alpha(m, a) if a < 1 else m)


def sheet(name, w, h, col, x, y, rz, z=0.01):
    box(name, (w, h, 0.01), P(f'Carta {col}', col, rough=0.8), (x, y, z), rot=(0, 0, d(rz)), bevel=0.0)


def leaves(rnd, n, cols, spread=0.7):
    for k in range(n):
        p = pivot(f'Foglia{k}', R(), (rnd.uniform(-spread, spread), rnd.uniform(-spread * 0.6, spread * 0.6), 0.01 + k * 0.002))
        p.rotation_euler = (0, 0, rnd.uniform(0, 6.3))
        ellipsoid(f'Foglia{k}m', (0.07, 0.04, 0.008), P(f'Foglia {k % len(cols)}', cols[k % len(cols)], rough=0.7), p, segs=6)


def manhole(grate=False):
    cylz('Tombino', 0.42, 0.03, P('Ghisa', '#2e2e32', metal=0.7, rough=0.5))
    torus('Bordo', 0.42, 0.03, P('Ghisa', '#2e2e32', metal=0.7, rough=0.5), R(), (0, 0, 0.03))
    if grate:
        for k in range(7):
            box(f'Fessura{k}', (0.6 - abs(k - 3) * 0.1, 0.04, 0.02), P('Buio', '#050505'), (0, -0.3 + k * 0.1, 0.035), bevel=0.0)
    else:
        for k in range(5):
            torus(f'Anello{k}', 0.08 + k * 0.07, 0.012, P('Ghisa', '#3a3a40', metal=0.7, rough=0.4), R(), (0, 0, 0.035))
        text('Scritta', 'PEGOGNAGA', 0.07, P('Ghisa chiara', '#55555a', metal=0.6), (0, -0.0, 0.04), rot=(0, 0, 0))


def m_dec(v):
    zone, k = v.rsplit('_', 1)
    k = int(k)
    rnd = random.Random(hash(v) % 1000)
    if zone == 'resid':
        if k == 0:
            manhole()
        elif k == 1:
            leaves(rnd, 40, ['#a8642a', '#c8902a', '#7a4a1a', '#d8b040'])
        else:
            flat('Olio', 0.55, 0.38, '#0c0c10', a=0.75, rough=0.05, metal=0.4)
            for j in range(3):
                sheet(f'Giornale{j}', 0.38, 0.28, '#e8e4d8', rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 90), 0.01 + j * 0.003)
    elif zone == 'piazza':
        if k == 0:
            manhole(grate=True)
        elif k == 1:
            flat('Sabbia', 0.6, 0.4, '#c8a870', rough=0.9)
            box('Sacco', (0.5, 0.32, 0.12), P('Sacco cemento', '#d8d0c0', rough=0.85), (0.15, 0.05, 0.06), rot=(0, 0, d(20)), bevel=0.05)
            text('Cemento', 'CEMENTO', 0.06, P('Rosso scritta', '#c01010'), (0.15, 0.05, 0.125), rot=(0, 0, d(20)))
        else:
            for j in range(9):
                box(f'Mattone{j}', (0.22, 0.11, 0.07), P('Mattone', '#a8482a', rough=0.8), (rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), 0.035 + (j % 3) * 0.02), rot=(0, 0, d(rnd.uniform(0, 180))), bevel=0.01)
    elif zone == 'florida':
        if k == 0:
            # campana disegnata col gesso
            g = P('Gesso', '#f4f0e8', rough=0.9)
            for j, (x, y) in enumerate([(0, -0.6), (0, -0.3), (-0.16, 0), (0.16, 0), (0, 0.3), (-0.16, 0.6), (0.16, 0.6)]):
                for s in (-1, 1):
                    box(f'Riga{j}{s}', (0.3, 0.02, 0.005), g, (x, y + s * 0.14, 0.004), bevel=0.0)
                    box(f'Lato{j}{s}', (0.02, 0.3, 0.005), g, (x + s * 0.14, y, 0.004), bevel=0.0)
                text(f'N{j}', str(j + 1), 0.12, g, (x, y, 0.005), rot=(0, 0, 0))
        elif k == 1:
            ellipsoid('Palla', (0.12, 0.12, 0.12), P('Palla rossa', '#e83a3a', rough=0.3), R(), (-0.3, 0, 0.12))
            loft('Secchiello', [(0, 0.08, 0.08, 0), (0.16, 0.11, 0.11, 0)], P('Secchiello', '#3a8ae8', rough=0.4), R(), (0.25, 0.1, 0))
            box('Paletta', (0.25, 0.06, 0.02), P('Paletta', '#ffd23a'), (0.1, -0.2, 0.01), rot=(0, 0, d(30)))
        else:
            flat('Aiuola', 0.55, 0.4, '#3a2a1a', rough=0.9)
            for j in range(14):
                x, y = rnd.uniform(-0.45, 0.45), rnd.uniform(-0.3, 0.3)
                rod(f'Stelo{j}', (x, y, 0), (x, y, 0.18), 0.008, P('Stelo', '#3a8a2a'))
                ellipsoid(f'Fiore{j}', (0.05, 0.05, 0.03), P(f'Fiore {j % 3}', ['#ff5a9a', '#ffe14a', '#d070ff'][j % 3], rough=0.5), R(), (x, y, 0.19), segs=8)
    elif zone == 'sanlorenzo':
        if k == 0:
            flat('Pozza', 0.6, 0.4, '#1a3a3a', a=0.8, rough=0.05)
            for j in range(3):
                ellipsoid(f'Ninfea{j}', (0.12, 0.1, 0.01), P('Ninfea', '#3a8a3a', rough=0.5), R(), (rnd.uniform(-0.35, 0.35), rnd.uniform(-0.2, 0.2), 0.015), segs=10)
                if j == 1:
                    ellipsoid('Fiore ninfea', (0.04, 0.04, 0.03), P('Fiore ninfea', '#ffb0d0'), R(), (0, 0, 0.03), segs=8)
        elif k == 1:
            for j in range(5):
                ellipsoid(f'Sasso{j}', (rnd.uniform(0.1, 0.2), rnd.uniform(0.08, 0.15), rnd.uniform(0.05, 0.1)), P('Sasso', '#7a7a70', rough=0.8), R(), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.25, 0.25), 0.03), segs=10)
                ellipsoid(f'Muschio{j}', (0.08, 0.06, 0.02), P('Muschio', '#4a7a2a', rough=0.9), R(), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.25, 0.25), 0.07), segs=8)
        else:
            # rete da pesca abbandonata con un pesce
            net = P('Rete', '#c8b890', rough=0.8)
            for j in range(7):
                rod(f'ReteA{j}', (-0.45 + j * 0.15, -0.35, 0.01), (-0.3 + j * 0.12, 0.35, 0.01), 0.006, net)
                rod(f'ReteB{j}', (-0.5, -0.3 + j * 0.1, 0.012), (0.5, -0.25 + j * 0.09, 0.012), 0.006, net)
            ellipsoid('Pesce', (0.2, 0.07, 0.05), P('Pesce', '#9ab8c8', metal=0.4, rough=0.3), R(), (0.15, 0, 0.05), segs=12)
    elif zone == 'caseificio':
        if k == 0:
            flat('Siero', 0.55, 0.38, '#e8e4b0', a=0.85, rough=0.1)
        elif k == 1:
            manhole(grate=True)
        else:
            leaves(rnd, 50, ['#e8d070', '#d8b850', '#c8a040'], 0.6)  # paglia
    elif zone == 'super':
        if k == 0:
            for j in range(6):
                sheet(f'Volantino{j}', 0.3, 0.42, ['#ffe14a', '#ff3a3a', '#f4f4f4'][j % 3], rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 180), 0.01 + j * 0.003)
            text('Offerta', '-50%', 0.1, P('Rosso scritta', '#c01010'), (0, 0, 0.03), rot=(0, 0, d(10)))
        elif k == 1:
            flat('Latte', 0.5, 0.33, '#f4f4ec', a=0.9, rough=0.1)
            box('Cartone', (0.12, 0.08, 0.24), P('Cartone latte', '#3a8ae8'), (0.3, 0.1, 0.04), rot=(d(90), 0, d(30)), bevel=0.01)
        else:
            for j in range(8):
                ellipsoid(f'Frutto{j}', (0.07, 0.07, 0.05), P(f'Frutto {j % 3}', ['#e83a2a', '#f0a020', '#8ac03a'][j % 3], rough=0.4), R(), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.25, 0.25), 0.04), segs=10)
    elif zone == 'piscina':
        if k == 0:
            box('Asciugamano', (0.6, 1.1, 0.02), P('Asciugamano', '#ff6a3a', rough=0.9), (0, 0, 0.01), rot=(0, 0, d(15)), bevel=0.0)
            for j in range(4):
                box(f'Riga{j}', (0.6, 0.06, 0.021), P('Riga bianca', '#f4f4f4'), (0, -0.35 + j * 0.23, 0.012), rot=(0, 0, d(15)), bevel=0.0)
        elif k == 1:
            for s in (1, -1):
                box(f'Ciabatta{s}', (0.12, 0.28, 0.03), P('Ciabatta', '#3ad0ff', rough=0.4), (0.1 * s, 0.03 * s, 0.015), rot=(0, 0, d(20 * s)), bevel=0.04)
            flat('Pozza', 0.45, 0.3, '#5ab8d8', a=0.6, rough=0.05)
        else:
            box('Tavoletta', (0.35, 0.55, 0.05), P('Tavoletta', '#ffd23a', rough=0.5), (0, 0, 0.025), rot=(0, 0, d(-25)), bevel=0.08)
    elif zone == 'sagra':
        if k == 0:
            for j in range(5):
                cylz(f'Piatto{j}', 0.12, 0.01, P('Piatto carta', '#f4f4ec'), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.25, 0.25), 0.0))
                cylz(f'Bicchiere{j}', 0.04, 0.02, P('Bicchiere', '#e83a3a'), (rnd.uniform(-0.4, 0.4), rnd.uniform(-0.25, 0.25), 0.0))
        elif k == 1:
            for j in range(60):
                box(f'Coriandolo{j}', (0.03, 0.03, 0.004), P(f'Coriandolo {j % 4}', ['#ff5ad0', '#5ad0ff', '#ffe14a', '#7aff7a'][j % 4]), (rnd.uniform(-0.6, 0.6), rnd.uniform(-0.4, 0.4), 0.004), rot=(0, 0, rnd.uniform(0, 3)), bevel=0.0)
        else:
            flat('Vino', 0.45, 0.3, '#5a1028', a=0.8, rough=0.05)
            cylx('Bottiglia', 0.05, 0.32, P('Vetro vino', '#2a1018', rough=0.1), (0.2, 0.05, 0.05))
    elif zone == 'comune':
        if k == 0:
            for j in range(7):
                sheet(f'Foglio{j}', 0.24, 0.32, '#f0ece0', rnd.uniform(-0.5, 0.5), rnd.uniform(-0.3, 0.3), rnd.uniform(0, 180), 0.01 + j * 0.003)
            cylz('Timbro', 0.05, 0.1, P('Timbro', '#5a3a1a'), (0.3, -0.1, 0.03))
        elif k == 1:
            for s, col in enumerate(['#1a9a4a', '#f4f4f4', '#d81a2a']):
                box(f'Bandiera{s}', (0.3, 0.6, 0.01), P(f'Bandiera {col}', col, rough=0.8), (-0.3 + s * 0.3, 0, 0.01), rot=(0, 0, d(10)), bevel=0.0)
        else:
            flat('Inchiostro', 0.4, 0.28, '#0a0a3a', a=0.85, rough=0.05)
    else:  # porcilaia
        if k == 0:
            leaves(rnd, 50, ['#c8a040', '#a88a30', '#d8b860'], 0.6)
        elif k == 1:
            for j in range(8):
                for s in (-1, 1):
                    ellipsoid(f'Impronta{j}{s}', (0.03, 0.045, 0.01), P('Fango scuro', '#1a120a'), R(), (-0.5 + j * 0.14 + s * 0.035, 0.1 * math.sin(j) , 0.004), segs=6)
        else:
            loft('Secchio', [(0, 0.12, 0.12, 0), (0.25, 0.15, 0.15, 0)], P('Secchio', '#8a8a90', metal=0.6, rough=0.4), R(), (0, 0, 0.12), rot=(d(90), 0, d(30)))
            flat('Brodaglia', 0.45, 0.3, '#5a6a2a', a=0.85, rough=0.1)


ZONES = ['resid', 'piazza', 'florida', 'sanlorenzo', 'caseificio', 'super', 'piscina', 'sagra', 'comune', 'porcilaia']
VARIANTS = [f'{z}_{k}' for z in ZONES for k in range(3)]
PR.BUILDERS['dec'] = (m_dec, VARIANTS)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    vs = [a for a in argv if not a.startswith('--')]
    if vs:
        PR.BUILDERS['dec'] = (m_dec, vs)
    print('@@JSON@@' + json.dumps(PR.run(['dec'], preview='--preview' in argv)))
