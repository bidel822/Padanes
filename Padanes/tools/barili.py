"""Barili esplosivi dei livelli, uno per ambientazione, modellati in Blender come gli altri oggetti di scena.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/barili.py -- [varianti...] [--preview]
  python tools/pack_sprites.py --dst assets/oggetti p_barile_bidone p_barile_gpl ...
Stessa camera e scala di tools/props.py. Ingombro di gioco: cerchio r 17 (circa 1 m di diametro).
"""
import json, math, random, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, torus, lin, d  # noqa: E402
from props import box, cylz, cylx, cyly, rod, disk, text, alpha, M, P, T, R  # noqa: E402


def hazard(name, x, y, z, s=0.22, rot=0):
    """Rombo di pericolo giallo con la fiamma, appoggiato sul fronte (-y)."""
    box(name, (s, 0.02, s), P('Giallo pericolo', '#f4c010', rough=0.5), (x, y, z), rot=(0, d(45), rot), bevel=0.005)
    text(name + 'F', '!', s * 0.9, P('Nero etichetta', '#111111'), (x, y - 0.015, z - 0.01))


def drum(col, ribs=True, rust=0.0, r=0.3, h=0.88, seed=1):
    """Fusto da 200 litri con cerchiature e tappo."""
    paint = P(f'Vernice fusto {col}', col, metal=0.45, rough=0.35)
    cylz('Fusto', r, h, paint, (0, 0, 0))
    for z in (0.02, h * 0.33, h * 0.66, h - 0.02):
        torus(f'Cerchio{z:.2f}', r + 0.008, 0.012, paint, R(), (0, 0, z))
    disk('Coperchio', r - 0.02, r - 0.02, h + 0.002, P('Coperchio', col, metal=0.5, rough=0.45))
    cylz('Tappo', 0.04, 0.03, M('steel'), (r * 0.5, 0.05, h))
    rnd = random.Random(seed)
    for k in range(int(rust * 8)):
        ellipsoid(f'Ruggine{k}', (rnd.uniform(0.06, 0.14), 0.02, rnd.uniform(0.05, 0.12)), M('rust'), R(),
                  (rnd.uniform(-0.2, 0.2), -r + 0.005, rnd.uniform(0.08, h - 0.1)), segs=8)
    return paint


def m_barile(v):
    if v == 'bidone':
        # fusto rosso di carburante, un po' ammaccato, chiazza di gasolio a terra
        drum('#c8281e', rust=0.4, seed=2)
        box('Etichetta', (0.36, 0.01, 0.2), P('Etichetta bianca', '#ece8dc', rough=0.7), (0, -0.305, 0.55))
        text('Scritta', 'INFIAMMABILE', 0.05, P('Rosso scritta', '#b01010'), (0, -0.318, 0.55))
        hazard('Rombo', 0, -0.31, 0.3)
        disk('Chiazza', 0.5, 0.32, 0.003, alpha(P('Gasolio', '#0a0a0c', rough=0.05, metal=0.3), 0.7))
    elif v == 'gpl':
        # bombola del gas arancione con collare e valvola
        o = P('Arancio bombola', '#ec7a1a', metal=0.3, rough=0.3)
        cylz('Piede', 0.24, 0.08, P('Piede', '#3a3a3a', metal=0.5), (0, 0, 0))
        loft('Corpo', [(0.06, 0.2, 0.2, 0), (0.12, 0.27, 0.27, 0), (0.7, 0.27, 0.27, 0), (0.82, 0.2, 0.2, 0), (0.88, 0.08, 0.08, 0)], o, R(), (0, 0, 0))
        cylz('Collare', 0.12, 0.16, o, (0, 0, 0.86))
        cylz('Valvola', 0.035, 0.1, P('Ottone', '#c8a040', metal=0.9, rough=0.3), (0, 0, 0.88))
        box('Etichetta', (0.22, 0.01, 0.16), P('Etichetta bianca', '#f0ece0'), (0, -0.27, 0.45))
        text('Scritta', 'GPL', 0.1, P('Nero etichetta', '#111111'), (0, -0.282, 0.45))
        hazard('Rombo', 0, -0.27, 0.68, s=0.12)
    elif v == 'tanica':
        # tre taniche della benzina ammucchiate
        red = P('Rosso tanica', '#d02018', metal=0.2, rough=0.35)
        for k, (x, y, rz, z) in enumerate([(-0.33, 0.02, 10, 0), (0.0, 0.14, -4, 0), (0.33, 0.0, -12, 0)]):
            p = pivot(f'Tanica{k}', R(), (x, y, z)); p.rotation_euler = (0, 0, d(rz))
            box(f'Corpo{k}', (0.3, 0.16, 0.45), red, (0, 0, 0.225), bevel=0.03, parent=p)
            box(f'Maniglia{k}', (0.16, 0.05, 0.05), red, (-0.04, 0, 0.47), bevel=0.02, parent=p)
            cylz(f'Becco{k}', 0.03, 0.08, P('Tappo giallo', '#f0c020'), (0.1, 0, 0.44), parent=p)
            if True:
                text(f'Scritta{k}', 'BENZINA', 0.045, P('Bianco scritta', '#ffffff'), (0, -0.085, 0.22), parent=p)
        disk('Chiazza', 0.55, 0.35, 0.003, alpha(P('Benzina', '#2a1a30', rough=0.02, metal=0.4), 0.55))
    elif v == 'cloro':
        # fusto di plastica blu del cloro della piscina, con teschio
        blue = P('Plastica blu', '#1a5ab8', rough=0.4)
        loft('Fusto', [(0, 0.27, 0.27, 0), (0.05, 0.3, 0.3, 0), (0.85, 0.3, 0.3, 0), (0.9, 0.26, 0.26, 0)], blue, R(), (0, 0, 0))
        for z in (0.3, 0.6):
            torus(f'Nervatura{z}', 0.303, 0.015, blue, R(), (0, 0, z))
        disk('Coperchio', 0.25, 0.25, 0.901, blue)
        cylz('Tappo', 0.05, 0.04, P('Tappo bianco', '#f0f0f0'), (0.12, 0, 0.9))
        box('Etichetta', (0.34, 0.01, 0.24), P('Etichetta bianca', '#f4f4f0'), (0, -0.3, 0.46))
        text('Scritta', 'CLORO', 0.08, P('Blu scritta', '#0a2a6a'), (0, -0.312, 0.52))
        hazard('Rombo', 0, -0.312, 0.4, s=0.1)
        for k in range(3):
            ellipsoid(f'Polvere{k}', (0.12, 0.08, 0.02), P('Polvere cloro', '#e8f4f0', rough=0.9), R(), (-0.25 + k * 0.25, -0.35, 0.01), segs=8)
    elif v == 'fuochi':
        # cassa di legno piena di fuochi d'artificio con le micce
        wood = M('wood')
        box('Cassa', (0.8, 0.55, 0.45), wood, (0, 0, 0.225), bevel=0.02)
        for x in (-0.4, 0.4):
            box(f'Listello{x}', (0.04, 0.57, 0.47), P('Legno scuro', '#5a3a1a', rough=0.8), (x, 0, 0.225), bevel=0.01)
        text('Scritta', 'BOTTI!', 0.11, P('Rosso scritta', '#c01010'), (0, -0.28, 0.24))
        rnd = random.Random(5)
        cols = ['#d81a2a', '#1a7ad8', '#f0c020', '#1aa04a', '#e05ab0']
        for k in range(9):
            x, y = -0.28 + (k % 3) * 0.28 + rnd.uniform(-0.04, 0.04), -0.15 + (k // 3) * 0.15
            hgt = rnd.uniform(0.25, 0.5)
            cylz(f'Razzo{k}', 0.045, hgt, P(f'Carta {k % 5}', cols[k % 5], rough=0.6), (x, y, 0.4))
            loft(f'Punta{k}', [(0, 0.05, 0.05, 0), (0.1, 0.005, 0.005, 0)], P('Punta', '#e8e0d0'), R(), (x, y, 0.4 + hgt))
            rod(f'Miccia{k}', (x, y - 0.04, 0.42), (x + rnd.uniform(-0.06, 0.06), y - 0.12, 0.36), 0.006, P('Miccia', '#3a2a1a'))
    elif v == 'biogas':
        # fusto verde corroso dei liquami, gonfio, con liquame che cola
        drum('#3a6a2a', rust=1.0, seed=7)
        ellipsoid('Rigonfiamento', (0.25, 0.25, 0.08), P('Coperchio gonfio', '#3a6a2a', metal=0.4, rough=0.5), R(), (0, 0, 0.88), segs=16)
        slime = P('Liquame', '#7ac02a', emit=lin('#7ac02a'), strength=0.6, rough=0.15)
        for k, (x, z, h) in enumerate([(-0.12, 0.6, 0.35), (0.1, 0.75, 0.5)]):
            ellipsoid(f'Colata{k}', (0.05, 0.02, h / 2), slime, R(), (x, -0.302, z - h / 2), segs=8)
        disk('Pozza', 0.45, 0.3, 0.003, alpha(slime, 0.8))
        text('Scritta', 'BIOGAS', 0.07, P('Bianco scritta', '#e8e8d8'), (0, -0.312, 0.42))
        hazard('Rombo', 0, -0.31, 0.2, s=0.14)


VARIANTS = ['bidone', 'gpl', 'tanica', 'cloro', 'fuochi', 'biogas']
PR.BUILDERS['barile'] = (m_barile, VARIANTS)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    vs = [a for a in argv if not a.startswith('--')]
    if vs:
        PR.BUILDERS['barile'] = (m_barile, vs)
    print('@@JSON@@' + json.dumps(PR.run(['barile'], preview='--preview' in argv, glb='--glb' in argv)))
