"""Boss di Padanes in Blender: modelli, pose e fotogrammi.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/boss.py -- [id...] [--preview]
Chiavi sprite = boss_<id>. Fotogrammi in art/sprites_tmp/boss_<id>/, poi tools/pack_sprites.py.
I boss umanoidi riusano il manichino di umanoidi.py (in scala, alti come i vecchi disegni a r=34)
e ci aggiungono i loro oggetti; gli oggetti in mano stanno su "prese" che mantengono l'angolo voluto.
La giostra e il polpo sono modelli a parte. Guardano verso +X (il polpo verso la camera).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, rbox, torus, plain, cloth, lin, d, finish  # noqa: E402

P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
PPM = U.PX / U.ORTHO
HUM = {'idle': 4, 'walk': 8, 'windup': 2}
GRIPS = []  # (pivot, funzione(anim, i, n) -> gradi rispetto al mondo)


def grip(name, hand, fn):
    g = pivot(name, U.PIV[hand])
    GRIPS.append((g, fn))
    return g


def gold():
    return P('Oro', '#ffd54a', metal=0.9, rough=0.3)


def eye_mat():
    return plain('Occhi zombi', (0.05, 0.04, 0), emit=lin('#ffe14a'), strength=10.0)


def set_eyes(red):
    m = eye_mat()
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Emission Color'].default_value = (*lin('#ff2a2a' if red else '#ffe14a'), 1)


def glasses(H, col='#222222', rect=False):
    m = P(f'Montatura {col}', col, rough=0.3)
    for sy in (0.036, -0.036):
        torus(f'Lente{sy}', 0.026, 0.0055, m, H, (0.103, sy, 0.03), rot=(0, d(90), 0), sc=(1.25 if rect else 1, 1, 0.85 if rect else 1))
    rbox('Ponte', (0.006, 0.02, 0.006), m, H, (0.105, 0, 0.032), bevel=0.002)


def human(spec, scale):
    spec = dict(kind='zombie', anims=HUM, **spec)
    M = U.build(spec)
    U.PIV['Radice'].scale = (scale, scale, scale)
    return M


def hand_meshes(side):
    return [o for o in U.COLL.objects if o.type == 'MESH' and o.parent is U.PIV[f'Mano{side}']]


# ------------------------------------------------------------------ boss umanoidi
def b_poliziotto():
    M = human(dict(skin='#7f9a70', shirt='#2a3a6a', pants='#1a2440'), 1.55)
    H, Ch = U.PIV['Testa'], U.PIV['Petto']
    cape = pivot('Mantello', Ch, (-0.13, 0, 0.04))
    loft('Mantello', [(-1.0, 0.035, 0.34, -0.1), (-0.55, 0.035, 0.29, -0.05), (-0.15, 0.04, 0.22, 0), (0.0, 0.05, 0.17, 0.02)],
         cloth('Mantello rosso', 'polyhaven_rough_linen', 0.3, (1.1, 0.04, 0.06)), cape)
    ellipsoid('Stella', (0.012, 0.035, 0.035), gold(), Ch, (0.165, 0.07, -0.1), segs=10)
    torus('Cinturone', 0.158, 0.024, P('Cuoio nero', '#111111', rough=0.4), U.PIV['Bacino'], (0, 0, 0.04), sc=(0.98, 1.08, 1))
    navy = cloth('Panno blu', 'polyhaven_rough_linen', 0.3, (0.06, 0.08, 0.2))
    ellipsoid('Cupola berretto', (0.125, 0.118, 0.05), navy, H, (0.0, 0, 0.1))
    tube('Fascia berretto', 0.103, 0.103, 0.05, P('Nero lucido', '#0d0d0d', rough=0.25), H, (0, 0, 0.06), down=False)
    rbox('Visiera', (0.09, 0.15, 0.012), P('Nero lucido', '#0d0d0d', rough=0.25), H, (0.1, 0, 0.065), rot=(0, d(-10), 0), bevel=0.005)
    ellipsoid('Fregio', (0.008, 0.02, 0.02), gold(), H, (0.104, 0, 0.09), segs=10)
    rbox('Occhiali da sole', (0.025, 0.175, 0.035), P('Nero specchio', '#050505', rough=0.08, metal=0.3), H, (0.098, 0, 0.026), bevel=0.008)
    rbox('Riflesso', (0.004, 0.03, 0.006), P('Riflesso rosso', '#ff2a2a', emit=lin('#ff2a2a'), strength=6.0), H, (0.112, -0.045, 0.034), bevel=0.001)
    g = grip('Presa manganello', 'ManoD', lambda a, i, n: -105 if a == 'windup' else -55)
    tube('Manganello', 0.022, 0.02, 0.55, P('Manganello', '#1a1a1a', rough=0.35), g, (-0.05, 0, 0), rot=(0, d(90), 0), down=False)
    tube('Impugnatura', 0.024, 0.024, 0.12, P('Gomma', '#333333', rough=0.8), g, (0.12, 0, 0), rot=(0, d(90), 0), down=False)

    def arms(a, i, n, s):
        if a == 'windup':
            U.R('SpallaD', x=d(-10), y=d(-160 - 10 * i)); U.R('GomitoD', y=d(-30))
        else:
            U.R('SpallaD', x=d(-10), y=d(-40 + 6 * s)); U.R('GomitoD', y=d(-55))
        U.R('Mantello', y=d(10 + (18 if a == 'walk' else 4) * abs(s)))
    return arms


def b_umarell():
    M = human(dict(skin='#c9b39a', shirt='#c8b890', pants='#5a5040'), 1.47)
    H, Sc = U.PIV['Testa'], U.PIV['Schiena']
    coat = M['shirt']
    ellipsoid('Pancia', (0.2, 0.2, 0.24), coat, Sc, (0.05, 0, 0.18))
    loft('Giaccone', [(-0.4, 0.21, 0.23, 0.01), (-0.15, 0.2, 0.22, 0.02), (0.06, 0.17, 0.19, 0.0)], coat, U.PIV['Falde'])
    for z in (0.06, 0.18, 0.3):
        ellipsoid(f'Bottone{z}', (0.012, 0.016, 0.016), P('Bottoni', '#5a4030'), Sc, (0.245 - abs(z - 0.18) * 0.2, 0, z), segs=8)
    glasses(H)
    ellipsoid('Naso', (0.035, 0.026, 0.03), M['skin'], H, (0.11, 0, 0.0))
    ellipsoid('Baffi', (0.025, 0.052, 0.013), P('Baffi bianchi', '#e8e8e4', rough=0.9), H, (0.1, 0, -0.035))
    tweed = cloth('Tweed', 'polyhaven_fabric_pattern_07', 0.2, (0.42, 0.34, 0.26))
    ellipsoid('Coppola', (0.12, 0.112, 0.048), tweed, H, (0.015, 0, 0.085), rot=(0, d(-8), 0))
    rbox('Visiera coppola', (0.07, 0.12, 0.012), tweed, H, (0.115, 0, 0.068), rot=(0, d(-14), 0), bevel=0.005)
    g = grip('Presa bastone', 'ManoS', lambda a, i, n: 80)
    tube('Bastone', 0.014, 0.014, 0.82, P('Legno bastone', '#5a3a20', rough=0.5), g, rot=(0, d(90), 0), down=False)
    torus('Manico bastone', 0.04, 0.012, P('Legno bastone', '#5a3a20', rough=0.5), g, (0, 0, 0.035), rot=(d(90), 0, 0))

    def arms(a, i, n, s):
        U.R('Schiena', y=d(9)); U.R('Testa', y=d(-10))
        U.R('SpallaS', x=d(14), y=d(32)); U.R('GomitoS', y=d(-60))
        if a == 'windup':
            U.R('SpallaD', x=d(-8), y=d(-115 - 8 * i)); U.R('GomitoD', y=d(-10))
        else:
            U.R('SpallaD', x=d(-14), y=d(32)); U.R('GomitoD', y=d(-60))
    return arms


def b_guardiaforesta():
    M = human(dict(skin='#86a07a', shirt='#4a6a34', pants='#3a4a2a'), 1.5)
    H, Ch = U.PIV['Testa'], U.PIV['Petto']
    rbox('Distintivo', (0.01, 0.05, 0.05), gold(), Ch, (0.165, 0.07, -0.09), bevel=0.006)
    torus('Cinturone', 0.158, 0.024, P('Cuoio', '#3a2a1a', rough=0.5), U.PIV['Bacino'], (0, 0, 0.04), sc=(0.98, 1.08, 1))
    for k in range(5):
        tube(f'Cartuccia{k}', 0.011, 0.011, 0.05, P('Cartucce', '#c03a2a', rough=0.4), U.PIV['Bacino'], (0.12, -0.11 + k * 0.05, 0.02), down=False)
    ellipsoid('Baffi', (0.028, 0.06, 0.016), P('Baffoni', '#3a2a1a', rough=0.9), H, (0.1, 0, -0.035))
    felt = cloth('Feltro', 'polyhaven_rough_linen', 0.3, (0.32, 0.24, 0.12))
    tube('Tesa ranger', 0.2, 0.2, 0.014, felt, H, (0, 0, 0.07), down=False)
    tube('Cupola ranger', 0.1, 0.085, 0.1, felt, H, (0, 0, 0.08), down=False)
    torus('Nastro', 0.098, 0.012, P('Nastro verde', '#3a8a3a'), H, (0, 0, 0.1))
    g = grip('Presa fucile', 'ManoD', lambda a, i, n: -12 if a == 'windup' else -2)
    wood = P('Calcio', '#4a2a1a', rough=0.5)
    rbox('Calcio', (0.32, 0.04, 0.07), wood, g, (-0.18, 0, -0.02), rot=(0, d(-8), 0), bevel=0.012)
    steel = plain('Acciaio', (0.2, 0.2, 0.22), metal=0.9, rough=0.35)
    for sy in (0.012, -0.012):
        tube(f'Canna{sy}', 0.013, 0.013, 0.62, steel, g, (0.0, sy, 0.02), rot=(0, d(90), 0), down=False)
    rbox('Astina', (0.22, 0.035, 0.03), wood, g, (0.12, 0, 0.0), bevel=0.008)

    def arms(a, i, n, s):
        U.R('SpallaD', x=d(-6), y=d(-50)); U.R('GomitoD', y=d(-45))
        U.R('SpallaS', x=d(-22), y=d(-78)); U.R('GomitoS', y=d(-18))
        if a == 'windup':
            U.R('Testa', y=d(8)); U.R('Schiena', y=d(4))
    return arms


def b_pescatorone():
    """Il Pescatorone del lago di San Lorenzo: stivaloni a salopette, gilet pieno di tasche, cappello con le esche,
    barbone, cesta dei pesci al fianco e una canna enorme con un luccio appeso al filo."""
    M = human(dict(skin='#7e9a70', shirt='#c8b88a', pants='#4a5a32'), 1.55)
    H, Ch, Hp = U.PIV['Testa'], U.PIV['Petto'], U.PIV['Bacino']
    rubber = P('Gomma salopette', '#4a5a32', rough=0.45)
    loft('Salopette', [(-0.05, 0.17, 0.2, 0), (0.2, 0.165, 0.19, 0), (0.33, 0.15, 0.17, 0.01)], rubber, Ch, (0, 0, -0.33))
    vest = cloth('Gilet pesca', 'polyhaven_rough_linen', 0.3, (0.55, 0.62, 0.35))
    loft('Gilet', [(-0.25, 0.185, 0.215, 0), (0.08, 0.18, 0.205, 0), (0.17, 0.12, 0.15, 0)], vest, Ch, (0, 0, -0.05))
    for k, (y, z) in enumerate([(0.08, -0.08), (-0.08, -0.08), (0.08, -0.2), (-0.08, -0.2), (0.1, 0.03)]):
        rbox(f'Tasca{k}', (0.02, 0.07, 0.07), P('Tasca', '#6a7040', rough=0.8), Ch, (0.19, y, z), bevel=0.008)
    beard = P('Barbone', '#b8b0a0', rough=0.95)
    ellipsoid('Barba', (0.07, 0.11, 0.1), beard, H, (0.07, 0, -0.08))
    ellipsoid('Baffoni', (0.03, 0.08, 0.02), beard, H, (0.11, 0, -0.03))
    ellipsoid('Naso', (0.03, 0.025, 0.03), P('Naso rosso', '#c86a5a', rough=0.6), H, (0.12, 0, 0.0))
    hat = P('Cappello pesca', '#7a7a4a', rough=0.8)
    tube('Cupola', 0.105, 0.112, 0.1, hat, H, (0, 0, 0.05), down=False)
    tube('Tesa', 0.19, 0.19, 0.014, hat, H, (0, 0, 0.05), down=False)
    for k in range(5):
        a = d(-60 + k * 30)
        ellipsoid(f'Esca{k}', (0.022, 0.01, 0.012), P(f'Esca {k % 3}', ['#ff3a2a', '#ffd21a', '#3ac0ff'][k % 3], metal=0.5, rough=0.3), H, (0.11 * math.cos(a), 0.11 * math.sin(a), 0.11))
    # cesta dei pesci al fianco
    wick = P('Vimini', '#a8783a', rough=0.85)
    rbox('Cesta', (0.2, 0.12, 0.2), wick, Hp, (-0.05, 0.2, -0.12), bevel=0.03)
    rbox('CoperchioCesta', (0.21, 0.13, 0.03), P('Vimini scuro', '#7a5a2a', rough=0.85), Hp, (-0.05, 0.2, -0.01), bevel=0.012)
    for k in range(2):
        ellipsoid(f'Coda{k}', (0.05, 0.012, 0.03), P('Pesce', '#8aa8b8', metal=0.5, rough=0.25), Hp, (-0.12 + k * 0.08, 0.2, 0.02), rot=(0, d(-40 + 30 * k), 0))
    # canna enorme: la presa tiene un angolo fisso nel mondo, il filo e il luccio pendono sempre verso il basso
    g = grip('Presa canna', 'ManoD', lambda a, i, n: -150 - 8 * i if a == 'windup' else -38 + (4 * math.sin(2 * math.pi * i / max(1, n)) if a == 'walk' else 0))
    tube('Manico', 0.035, 0.032, 0.4, P('Sughero', '#b8864a', rough=0.8), g, (-0.15, 0, 0), rot=(0, d(90), 0), down=False)
    tube('Canna', 0.03, 0.011, 1.25, P('Vetroresina', '#f0e6c0', rough=0.3), g, (0.24, 0, 0), rot=(0, d(90), 0), down=False)
    for k, x in enumerate((0.6, 0.95, 1.3)):
        tube(f'Anello{k}', 0.028, 0.024, 0.05, P('Fascia rossa', '#d82a2a'), g, (x, 0, 0), rot=(0, d(90), 0), down=False)
    tube('Mulinello', 0.07, 0.07, 0.07, P('Mulinello', '#2a2a30', metal=0.6, rough=0.3), g, (0.05, -0.035, -0.09), rot=(d(-90), 0, 0), down=False)
    tip = grip('Punta', 'ManoD', lambda a, i, n: 0)
    tip.parent = g; tip.location = (1.49, 0, 0)
    tube('Filo', 0.007, 0.007, 0.5, P('Filo', '#e8f0ff', rough=0.2), tip, (0, 0, 0), down=True)
    fish = P('Luccio', '#7a9a6a', metal=0.35, rough=0.35)
    ellipsoid('Luccio', (0.05, 0.035, 0.2), fish, tip, (0, 0, -0.68))
    ellipsoid('PanciaLuccio', (0.035, 0.03, 0.15), P('Pancia', '#e8e0c0', rough=0.4), tip, (0.018, 0, -0.68))
    loft('CodaLuccio', [(0, 0.01, 0.01, 0), (0.1, 0.08, 0.012, 0)], fish, tip, (0, 0, -0.97), rot=(0, 0, 0))
    ellipsoid('OcchioLuccio', (0.012, 0.012, 0.012), P('Occhio', '#ffffff', emit=lin('#ff3a2a'), strength=2), tip, (0.04, 0, -0.52))

    def arms(a, i, n, s):
        if a == 'windup':
            U.R('SpallaD', x=d(-10), y=d(-160 - 8 * i)); U.R('GomitoD', y=d(-40)); U.R('SpallaS', x=d(10), y=d(-125)); U.R('GomitoS', y=d(-50))
            U.R('Schiena', y=d(-12)); U.R('Testa', y=d(-6))
        else:
            U.R('SpallaD', x=d(-6), y=d(-55 + 3 * s)); U.R('GomitoD', y=d(-45)); U.R('SpallaS', x=d(8), y=d(-35)); U.R('GomitoS', y=d(-55))
    return arms


def b_cassiera():
    M = human(dict(skin='#90a882', shirt='#e8442a', pants='#2a2a34'), 1.49)
    H, Ch = U.PIV['Testa'], U.PIV['Petto']
    loft('Grembiule', [(-0.42, 0.21, 0.22, 0.01), (-0.1, 0.18, 0.2, 0.01), (0.06, 0.16, 0.18, 0)], M['shirt'], U.PIV['Falde'])
    rbox('Cartellino', (0.01, 0.075, 0.04), P('Cartellino', '#f4f4f4', rough=0.4), Ch, (0.168, 0.06, -0.09), bevel=0.004)
    rbox('Scritta', (0.002, 0.05, 0.008), P('Rosso scritta', '#e8442a'), Ch, (0.174, 0.06, -0.09), bevel=0.001)
    hair = cloth('Capelli biondi', 'polyhaven_knitted_fleece', 0.12, (1.3, 0.75, 0.2))
    for k in range(9):
        a = d(-100 + k * 25)
        ellipsoid(f'Ciocca{k}', (0.06, 0.045, 0.04), hair, H, (-0.02 + 0.09 * math.cos(a) * 0.6, 0.1 * math.sin(a), 0.03 + 0.06 * abs(math.cos(a))), rot=(d(20 * k), d(30), 0))
    ellipsoid('Calotta', (0.11, 0.105, 0.09), hair, H, (-0.015, 0, 0.05))
    ellipsoid('Chignon', (0.07, 0.065, 0.06), hair, H, (-0.07, 0, 0.14))
    tube('Matita', 0.006, 0.006, 0.16, P('Matita', '#ffd21a'), H, (-0.07, -0.08, 0.14), rot=(d(80), 0, 0), down=False)
    glasses(H, '#ff3aa0')
    ellipsoid('Rossetto', (0.015, 0.035, 0.01), P('Rossetto', '#c0204a', rough=0.3), H, (0.1, 0, -0.065))
    g = grip('Presa lettore', 'ManoD', lambda a, i, n: -25 if a == 'windup' else -5)
    rbox('Lettore', (0.16, 0.07, 0.07), P('Plastica nera', '#1a1a1a', rough=0.35), g, (0.06, 0, 0.03), bevel=0.02)
    rbox('Impugnatura lettore', (0.05, 0.05, 0.12), P('Plastica nera', '#1a1a1a', rough=0.35), g, (-0.01, 0, -0.03), rot=(0, d(-15), 0), bevel=0.015)
    rbox('Finestra laser', (0.01, 0.055, 0.05), P('Laser', '#ff2020', emit=lin('#ff2020'), strength=12.0), g, (0.142, 0, 0.03), bevel=0.004)

    def arms(a, i, n, s):
        if a == 'windup':
            U.R('SpallaD', x=d(-8), y=d(-100 - 8 * i)); U.R('GomitoD', y=d(-8))
        else:
            U.R('SpallaD', x=d(-8), y=d(-78 + 4 * s)); U.R('GomitoD', y=d(-10))
    return arms


def b_casaro():
    M = human(dict(skin='#8fa47e', shirt='#f8f6ee', pants='#e8e8e0', hat='chef', extra='apron'), 1.7)
    H = U.PIV['Testa']
    ellipsoid('Baffoni', (0.03, 0.075, 0.02), P('Baffi castani', '#6a4a2a', rough=0.9), H, (0.1, 0, -0.035), rot=(0, d(-10), 0))
    ellipsoid('Macchia siero', (0.05, 0.04, 0.05), P('Siero', '#dcc878', rough=0.4), U.PIV['Schiena'], (0.16, 0.03, 0.1))
    g = grip('Presa forma', 'ManoS', lambda a, i, n: 0)
    rind = cloth('Crosta grana', 'polyhaven_concrete_floor_worn_001', 0.6, (1.25, 0.85, 0.35))
    tube('Forma', 0.24, 0.24, 0.13, rind, g, (0.0, -0.08, -0.08), rot=(d(90), 0, 0), down=False)
    for sy in (-0.08, -0.215):
        tube(f'Faccia forma{sy}', 0.2, 0.2, 0.004, P('Pasta grana', '#f0d080', rough=0.7), g, (0.0, sy + (0.002 if sy < -0.1 else -0.002), -0.08), rot=(d(90), 0, 0), down=False)
    g2 = grip('Presa spino', 'ManoD', lambda a, i, n: -100 if a == 'windup' else -68)
    steel = plain('Acciaio spino', (0.55, 0.58, 0.62), metal=0.95, rough=0.25)
    tube('Manico spino', 0.02, 0.02, 0.45, P('Manico legno', '#8a5a30', rough=0.5), g2, (-0.1, 0, 0), rot=(0, d(90), 0), down=False)
    tube('Asta spino', 0.012, 0.012, 0.5, steel, g2, (0.34, 0, 0), rot=(0, d(90), 0), down=False)
    head = pivot('Testa spino', g2, (0.98, 0, 0))
    for k in range(5):
        torus(f'Filo{k}', 0.13, 0.007, steel, head, rot=(d(k * 36), 0, 0), sc=(1.7, 0.7, 1))

    def arms(a, i, n, s):
        U.R('SpallaS', x=d(10), y=d(18)); U.R('GomitoS', y=d(-75))
        if a == 'windup':
            U.R('SpallaD', x=d(-6), y=d(-150 - 10 * i)); U.R('GomitoD', y=d(-25))
            U.R('Testa spino', x=d(36 * i + 18))
        else:
            U.R('SpallaD', x=d(-6), y=d(-42 + 5 * s)); U.R('GomitoD', y=d(-45))
            U.R('Testa spino', x=d(9 * i))
    return arms


def b_liscio():
    suit = ('#b02a8a')
    M = human(dict(skin='#93a585', shirt=suit, pants='#1a1a2a'), 1.65)
    H, Ch = U.PIV['Testa'], U.PIV['Petto']
    seq = plain('Paillettes', lin('#b02a8a'), rough=0.18, metal=0.65)
    for ob in U.COLL.objects:
        if ob.type == 'MESH' and ob.data.materials and ob.data.materials[0] == M['shirt']:
            ob.data.materials[0] = seq
    white = P('Bianco lucido', '#f6f6f2', rough=0.25)
    for side in ('S', 'D'):
        for o in U.COLL.objects:
            if o.type == 'MESH' and o.parent is U.PIV[f'Caviglia{side}']:
                o.data.materials[0] = white
    rbox('Sparato', (0.012, 0.09, 0.16), white, Ch, (0.158, 0, -0.06), rot=(0, d(-8), 0), bevel=0.01)
    for sy in (0.028, -0.028):
        ellipsoid(f'Farfallino{sy}', (0.015, 0.03, 0.022), P('Nero raso', '#0a0a0a', rough=0.25), Ch, (0.16, sy, 0.03), segs=10)
    for k in range(10):
        a = d(k * 37)
        ellipsoid(f'Brillantino{k}', (0.008, 0.008, 0.008), P('Strass', '#ffffff', emit=lin('#ffffff'), strength=4.0), U.PIV['Schiena'],
                  (0.15 * math.cos(a), 0.17 * math.sin(a), 0.06 + 0.035 * k), segs=6)
    lacca = P('Brillantina', '#0d0d0d', rough=0.15)
    ellipsoid('Ciuffo', (0.14, 0.1, 0.06), lacca, H, (0.05, 0, 0.11), rot=(0, d(-18), 0))
    ellipsoid('Nuca', (0.1, 0.105, 0.1), lacca, H, (-0.025, 0, 0.035))
    for sy in (0.09, -0.09):
        rbox(f'Basetta{sy}', (0.03, 0.012, 0.07), lacca, H, (0.03, sy, -0.02), bevel=0.005)
    rbox('Sorriso', (0.01, 0.05, 0.014), P('Denti', '#f4f0e0', rough=0.3), H, (0.103, 0, -0.06), bevel=0.004)
    g = grip('Presa microfono', 'ManoD', lambda a, i, n: -30 if a == 'windup' else -65)
    tube('Microfono', 0.02, 0.016, 0.2, P('Nero opaco', '#1a1a1a', rough=0.5), g, (-0.06, 0, 0), rot=(0, d(90), 0), down=False)
    ellipsoid('Retina', (0.04, 0.04, 0.04), plain('Retina', (0.5, 0.5, 0.52), metal=0.9, rough=0.4), g, (0.17, 0, 0), segs=12)

    def arms(a, i, n, s):
        if a == 'windup':
            U.R('SpallaD', x=d(-40), y=d(-95)); U.R('GomitoD', y=d(-10))
            U.R('SpallaS', x=d(40), y=d(-95)); U.R('GomitoS', y=d(-10)); U.R('Testa', y=d(-15))
        else:
            U.R('SpallaD', x=d(-8), y=d(-60)); U.R('GomitoD', y=d(-75))
    return arms


def b_verro():
    """Il Verro Zero: un cinghiale zombi a quattro zampe, con le proporzioni della sua tavola
    (fianco, dorso, petto e groppa, testa fronte/profilo/retro, zampe con gli zoccoli)."""
    root = U.PIV['Radice']
    root.scale = (0.8, 0.8, 0.8)
    hide = P('Pelo verro', '#6a5a4a', rough=0.85)
    body = pivot('Corpo', root, (0, 0, 0.95))
    # tronco: anelli lungo X (groppa -> collo); il garrese e' piu' alto e massiccio della groppa
    loft('Tronco', [(-1.18, 0.06, 0.06, 0.04), (-1.1, 0.3, 0.27, 0.02), (-0.9, 0.44, 0.38, 0.0), (-0.5, 0.5, 0.43, 0.0),
                    (-0.1, 0.52, 0.45, -0.02), (0.3, 0.56, 0.45, -0.07), (0.62, 0.56, 0.42, -0.08), (0.88, 0.46, 0.34, -0.02),
                    (1.02, 0.34, 0.27, 0.03), (1.08, 0.12, 0.1, 0.05)], hide, body, rot=(0, d(90), 0), n=24)
    bristle = P('Setole', '#3a2e26', rough=0.9)
    for k in range(9):
        x = -0.7 + k * 0.19
        tube(f'Setola{k}', 0.035, 0.003, 0.16 + 0.06 * math.sin(k * 0.5), bristle, body, (x, 0, 0.48 + 0.07 * (x > 0) * x),
             rot=(0, d(-25), 0), down=False)
    # zampe: anca -> ginocchio -> zoccolo (davanti A, dietro P; S sinistra +Y, D destra -Y)
    hoof = P('Zoccoli', '#2a2220', rough=0.45)
    for fr, x in (('A', 0.66), ('P', -0.72)):
        for side, y in (('S', 0.25), ('D', -0.25)):
            hip = pivot(f'Anca{fr}{side}', body, (x, y, -0.24))
            tube(f'Coscia{fr}{side}', 0.17 if fr == 'P' else 0.16, 0.1, 0.38, hide, hip)
            knee = pivot(f'Ginocchio{fr}{side}', hip, (0, 0, -0.36))
            tube(f'Stinco{fr}{side}', 0.095, 0.07, 0.3, hide, knee)
            foot = pivot(f'Zoccolo{fr}{side}', knee, (0, 0, -0.3))
            ellipsoid(f'Unghia{fr}{side}', (0.085, 0.07, 0.05), hoof, foot, (0.02, 0, -0.02), segs=10)
    # testa: testone, grugno col disco, zanne ricurve, orecchie
    H = pivot('Testa', body, (1.02, 0, 0.2))
    ellipsoid('Testone', (0.44, 0.34, 0.38), hide, H, (0.24, 0, -0.04), rot=(0, d(22), 0))
    tube('Grugno', 0.18, 0.15, 0.36, hide, H, (0.46, 0, -0.2), rot=(0, d(102), 0), down=False)
    tube('Disco grugno', 0.15, 0.15, 0.03, hide, H, (0.81, 0, -0.27), rot=(0, d(102), 0), down=False)
    ivory = P('Zanne', '#efe6cc', rough=0.35)
    for sy in (0.1, -0.1):
        tube(f'Zanna{sy}', 0.04, 0.007, 0.28, ivory, H, (0.66, sy * 1.3, -0.32), rot=(d(-25 if sy > 0 else 25), d(-35), 0), down=False)
        ellipsoid(f'Orecchio{sy}', (0.06, 0.13, 0.18), hide, H, (0.02, sy * 2.6, 0.3), rot=(d(35 if sy > 0 else -35), d(-25), 0))
    # coda
    tail = pivot('Coda', body, (-1.12, 0, 0.12))
    tube('Codina', 0.035, 0.012, 0.42, hide, tail, rot=(0, d(-20), 0))


def quad_pose(anim, i, n):
    """Cinghiale: passo diagonale, respiro, e carica (testa bassa, scalpita)."""
    for e in U.PIV.values():
        e.rotation_euler = (0, 0, 0)
    ph = math.tau * i / max(1, n)
    s, c = math.sin(ph), math.cos(ph)
    B = U.PIV['Corpo']
    B.location = (0, 0, 0.95)
    legs = {'AS': 0.0, 'PD': 0.0, 'AD': math.pi, 'PS': math.pi}
    if anim == 'walk':
        B.location.z = 0.95 + 0.03 * abs(c)
        B.rotation_euler = (d(2 * s), d(1.5 * c), 0)
        for k, off in legs.items():
            sw = math.sin(ph + off)
            U.R(f'Anca{k}', y=d(-26 * sw))
            lift = max(0.0, math.cos(ph + off))
            U.R(f'Ginocchio{k}', y=d((28 if k[0] == 'A' else -28) * lift))
            U.R(f'Zoccolo{k}', y=d(10 * sw))
        U.R('Testa', y=d(4 * c)); U.R('Coda', x=d(18 * s))
    elif anim == 'idle':
        B.location.z = 0.95 - 0.012 * (1 - c)
        U.R('Testa', y=d(6 + 4 * s), z=d(5 * c)); U.R('Coda', x=d(25 * s))
    else:  # windup: si abbassa davanti, testa bassa e zanne avanti, zampa anteriore che scalpita
        B.location.z = 0.9
        B.rotation_euler = (0, d(7), 0)
        U.R('Testa', y=d(22 + 6 * i))
        U.R('AncaAS', y=d(-30 + 45 * i)); U.R('GinocchioAS', y=d(40 - 30 * i))
        U.R('AncaAD', y=d(12)); U.R('AncaPS', y=d(-12)); U.R('AncaPD', y=d(-12))
        U.R('Coda', y=d(-40))
    bpy.context.view_layer.update()


def b_sindaco():
    M = human(dict(skin='#93a585', shirt='#22243a', pants='#1a1a24'), 1.67)
    H, Ch, Sc = U.PIV['Testa'], U.PIV['Petto'], U.PIV['Schiena']
    rbox('Camicia', (0.012, 0.08, 0.15), P('Camicia bianca', '#f4f4f4', rough=0.5), Ch, (0.156, 0, -0.06), rot=(0, d(-8), 0), bevel=0.01)
    rbox('Cravatta', (0.012, 0.04, 0.2), P('Cravatta blu', '#2a3a8a', rough=0.35), Ch, (0.165, 0, -0.1), bevel=0.004)
    sash = pivot('Fascia', Sc, (0.0, 0, 0.24))
    sash.rotation_euler = (0, d(38), 0)
    for k, col in enumerate(('#1a9a4a', '#f4f4f4', '#d81a2a')):
        torus(f'Fascia{k}', 0.175, 0.022, P(f'Tricolore {col}', col, rough=0.6), sash, (0, 0, (k - 1) * 0.04), sc=(1.0, 1.2, 0.5))
    ellipsoid('Nappa', (0.03, 0.03, 0.05), gold(), Sc, (-0.05, -0.19, 0.04), segs=10)
    grey = cloth('Capelli grigi', 'polyhaven_knitted_fleece', 0.1, (0.7, 0.7, 0.7))
    ellipsoid('Capelli', (0.1, 0.103, 0.085), grey, H, (-0.025, 0, 0.06))
    glasses(H, '#111111', rect=True)
    g = grip('Presa antidoto', 'ManoD', lambda a, i, n: -10 if a == 'windup' else 0)
    tube('Fiala', 0.035, 0.035, 0.15, P('Antidoto', '#78ffa0', rough=0.05, emit=lin('#60ff90'), strength=4.0), g, (0.02, 0, 0.02), rot=(0, 0, 0), down=False)
    tube('Tappo', 0.02, 0.02, 0.03, P('Sughero', '#a07a4a', rough=0.8), g, (0.02, 0, 0.17), down=False)
    g2 = grip('Presa timbro', 'ManoS', lambda a, i, n: 90)
    rbox('Timbro', (0.11, 0.08, 0.05), P('Timbro', '#7a4a2a', rough=0.5), g2, (0.1, 0, 0), bevel=0.01)
    ellipsoid('Pomello timbro', (0.03, 0.03, 0.03), P('Timbro', '#7a4a2a', rough=0.5), g2, (0.02, 0, 0), segs=10)

    def arms(a, i, n, s):
        if a == 'windup':
            U.R('SpallaD', x=d(-8), y=d(-160 - 6 * i)); U.R('GomitoD', y=d(-15))
        else:
            U.R('SpallaD', x=d(-8), y=d(-62)); U.R('GomitoD', y=d(-42))
    return arms


def human_pose(arms, anim, i, n):
    U.reset()
    ph = 2 * math.pi * i / max(1, n)
    s, c = math.sin(ph), math.cos(ph)
    B = U.PIV['Bacino']
    if 'Fascia' in U.PIV:
        U.PIV['Fascia'].rotation_euler = (0, d(38), 0)
    if anim == 'walk':
        B.location.z = 0.95 + 0.018 * abs(c)
        U.R('Schiena', y=d(4))
        for side, k in (('S', 1), ('D', -1)):
            sw = s * k
            U.R(f'Anca{side}', y=d(-18 * sw))
            back = math.sin(ph + (0 if k > 0 else math.pi) - math.pi / 2)
            U.R(f'Ginocchio{side}', y=d(6 + 26 * max(0, back)))
            U.R(f'Spalla{side}', x=d(5 * k), y=d(22 * sw)); U.R(f'Gomito{side}', y=d(-20))
    elif anim == 'idle':
        B.location.z = 0.95 - 0.008 * (1 - s)
        U.R('Petto', y=d(2 * s))
        for side, k in (('S', 1), ('D', -1)):
            U.R(f'Spalla{side}', x=d(7 * k), y=d(-4)); U.R(f'Gomito{side}', y=d(-18))
            U.R(f'Anca{side}', x=d(3 * k), y=d(6 * k)); U.R(f'Ginocchio{side}', y=d(4))
    else:  # windup
        B.location.z = 0.92
        U.R('Schiena', y=d(-10 - 4 * i)); U.R('Testa', y=d(-8))
        U.R('AncaS', y=d(-22)); U.R('AncaD', y=d(18)); U.R('GinocchioS', y=d(18)); U.R('GinocchioD', y=d(8))
        for side, k in (('S', 1), ('D', -1)):
            U.R(f'Spalla{side}', x=d(10 * k), y=d(10)); U.R(f'Gomito{side}', y=d(-30))
    arms(anim, i, n, s)
    bpy.context.view_layer.update()
    for g, fn in GRIPS:
        tot, p = 0.0, g.parent
        while p is not None:
            tot += p.rotation_euler.y
            p = p.parent
        g.rotation_euler = (0, d(fn(anim, i, n)) - tot, 0)
    set_eyes(anim == 'windup')


# ------------------------------------------------------------------ giostra
def b_giostra():
    root = pivot('Giostra', U.PIV['Radice'])
    wood = cloth('Pedana', 'polyhaven_weathered_brown_planks', 0.6, (0.7, 0.45, 0.75))
    tube('Pedana', 2.0, 2.0, 0.2, wood, root, down=False)
    pink, yel = P('Rosa giostra', '#ff5fa8', rough=0.3), P('Giallo giostra', '#ffe14a', rough=0.3)
    for k in range(12):
        bm = bmesh.new()
        a0, a1, steps = k * math.tau / 12, (k + 1) * math.tau / 12, 6
        top = [bm.verts.new((0, 0, 0.21))] + [bm.verts.new((1.88 * math.cos(a0 + (a1 - a0) * j / steps), 1.88 * math.sin(a0 + (a1 - a0) * j / steps), 0.21)) for j in range(steps + 1)]
        f = bm.faces.new(top)
        r = bmesh.ops.extrude_face_region(bm, geom=[f])
        bmesh.ops.translate(bm, vec=(0, 0, -0.02), verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        finish(f'Spicchio{k}', bm, pink if k % 2 else yel, root, (0, 0, 0), (0, 0, 0), smooth=False)
    torus('Bordo', 2.0, 0.06, P('Bordo viola', '#5a3a5a', rough=0.4), root, (0, 0, 0.2))
    bulb = P('Lampadine', '#fff2c0', emit=lin('#ffe8a0'), strength=6.0)
    for k in range(24):
        a = k * math.tau / 24
        ellipsoid(f'Lampadina{k}', (0.045, 0.045, 0.045), bulb, root, (2.0 * math.cos(a), 2.0 * math.sin(a), 0.27), segs=8)
    tube('Palo', 0.11, 0.11, 2.05, plain('Ottone', lin('#d8c890'), metal=0.9, rough=0.25), root, (0, 0, 0.2), down=False)
    tube('Fusto decorato', 0.28, 0.22, 0.5, P('Fusto', '#ff3a6a', rough=0.35), root, (0, 0, 0.2), down=False)
    tube('Tetto', 0.95, 0.03, 0.6, P('Tetto giostra', '#ff3a6a', rough=0.35), root, (0, 0, 2.15), down=False)
    tube('Fregio', 0.97, 0.97, 0.24, P('Fregio giostra', '#ffe14a', rough=0.35), root, (0, 0, 1.93), down=False)
    for k in range(12):
        a = (k + 0.5) * math.tau / 12
        ellipsoid(f'Festone{k}', (0.13, 0.07, 0.08), yel if k % 2 else P('Azzurro', '#3ac0ff', rough=0.3), root, (0.9 * math.cos(a), 0.9 * math.sin(a), 2.12), rot=(0, 0, a + math.pi / 2))
    ellipsoid('Pomo', (0.09, 0.09, 0.09), gold(), root, (0, 0, 2.78), segs=12)


def giostra_pose(anim, i, n):
    U.PIV['Giostra'].rotation_euler = (0, 0, -d(60) * i / n)


# ------------------------------------------------------------------ polpo bagnino
def b_polpo():
    root = U.PIV['Radice']
    skin = P('Pelle polpo', '#e8583e', rough=0.35, sss=0.25)
    pale = P('Ventose', '#ffb0a0', rough=0.5)
    ellipsoid('Mantello', (0.82, 0.78, 0.95), skin, root, (0, 0.05, 1.45))
    ellipsoid('Busto', (0.72, 0.66, 0.42), skin, root, (0, 0, 0.5))
    for k in range(8):
        a = (k + 0.5) * math.tau / 8
        prev = pivot(f'Tentacolo{k}_0', root, (0.5 * math.cos(a), 0.5 * math.sin(a), 0.28))
        prev.rotation_euler = (0, 0, a)
        for j in range(6):
            r1, r2 = 0.2 * (1 - j / 6.6), 0.2 * (1 - (j + 1) / 6.6)
            seg = prev if j == 0 else pivot(f'Tentacolo{k}_{j}', prev, (0.36, 0, 0))
            tube(f'Segmento{k}_{j}', r1, r2 + 0.01, 0.38, skin, seg, rot=(0, d(90), 0), down=False)
            ellipsoid(f'Ventosa{k}_{j}', (0.04, 0.03, 0.015), pale, seg, (0.2, 0, r1 * 0.85), segs=8)
            prev = seg


def polpo_pose(anim, i, n):
    ph = math.tau * i / n
    up = anim == 'windup'
    U.PIV['Radice'].location = (0, 0, 0.03 * math.sin(ph))
    for k in range(8):
        a = (k + 0.5) * math.tau / 8
        for j in range(6):
            p = U.PIV[f'Tentacolo{k}_{j}']
            wav = math.sin(ph + k * 0.9 - j * 0.7)
            if j == 0:
                p.rotation_euler = (0, d(-35 if up else 18), a + d(10 * wav))
            else:
                p.rotation_euler = (0, d((-14 if up else -6) + 6 * wav), d(14 * wav))
    set_eyes(up)


# ------------------------------------------------------------------ elenco e render
BOSSES = {
    'pescatorone': ('f', b_pescatorone), 'poliziotto': ('h', b_poliziotto), 'umarell': ('h', b_umarell), 'guardiaforesta': ('h', b_guardiaforesta),
    'cassiera': ('h', b_cassiera), 'casaro': ('h', b_casaro), 'liscio': ('h', b_liscio), 'verro': ('q', b_verro),
    'sindaco': ('h', b_sindaco), 'giostra': ('g', b_giostra), 'polpo': ('p', b_polpo),
}
VIEW = {'f': (6.0, 1.9), 'h': (4.2, 1.45), 'q': (5.0, 1.0), 'g': (5.0, 1.1), 'p': (6.0, 0.8)}  # ortho (m), altezza del punto mirato
ANIMS = {'f': HUM, 'h': HUM, 'q': HUM, 'g': {'spin': 6}, 'p': {'idle': 8, 'windup': 2}}


# tavole (art/texture_zombi/pronte/boss_<chiave>.png): opzioni di atlas.apply per i boss umanoidi
BOSS_ATLAS = {
    'umarell': dict(drop_extra=('Bottone', 'Giaccone')),   # la tavola ha la giacca corta, non il cappotto
    'cassiera': dict(drop_extra=('Cartellino', 'Scritta', 'Rossetto', 'Lente', 'Ponte', 'Grembiule'), keep=('Matita',)),
    'casaro': dict(drop_extra=('Baffoni',), extra=('Grembiule',)),
    'sindaco': dict(drop_extra=('Camicia', 'Cravatta', 'Fascia', 'Nappa', 'Lente', 'Ponte')),
    'pescatorone': dict(drop_extra=('Tasca',), keep=('Esca',), extra=('Salopette', 'Gilet')),
    'poliziotto': dict(drop_extra=('Mantello', 'Stella')),
}


def texture_boss(key, kind):
    import atlas
    sk = 'boss_' + key
    if not os.path.exists(os.path.join(atlas.SRC, 'pronte', sk + '.png')):
        return
    for e in U.PIV.values():
        e.rotation_euler = (0, 0, 0)
    if 'Bacino' in U.PIV:
        U.PIV['Bacino'].location = (0, 0, 0.95)
    bpy.context.view_layer.update()
    if kind in ('h', 'f'):
        atlas.apply(sk, U.COLL, **BOSS_ATLAS.get(key, {}))
    elif kind == 'q':
        atlas.apply_rules(sk, U.COLL, [
            dict(objs=('Tronco',), mode='box6', stretch=True, faces={
                '-y': (3, 0.05, 0.1, 0.8, 0.7), '+y': (3, 0.8, 0.1, 0.05, 0.7),
                '+z': (4, 0.1, 0.2, 0.9, 0.95), '-z': (3, 0.25, 0.6, 0.7, 0.72),
                '+x': (5, 0.04, 0.02, 0.96, 0.6), '-x': (6, 0.04, 0.02, 0.96, 0.6)}),
            dict(objs=('Testone', 'Grugno', 'Disco grugno', 'Orecchio'), mode='head', f=0, p=1, b=2, left=True),
            dict(objs=('CosciaA',), mode='limb', box=[(7, 0, 0, 1, 0.5)], dir='D'),
            dict(objs=('CosciaP',), mode='limb', box=[(8, 0, 0, 1, 0.5)], dir='D'),
            dict(objs=('StincoA',), mode='limb', box=[(7, 0, 0.5, 1, 0.86)], dir='D'),
            dict(objs=('StincoP',), mode='limb', box=[(8, 0, 0.5, 1, 0.86)], dir='D'),
            dict(objs=('Codina',), mode='limb', box=15, dir='D'),
        ])
    elif kind == 'g':
        Z = atlas.Z
        atlas.apply_rules(sk, U.COLL, [
            dict(objs=('Tetto',), mode='wrap', box=(0, 0.04, 0.02, 0.96, 0.7), axis=Z),
            dict(objs=('Fregio',), mode='wrap', box=1, axis=Z),
            dict(objs=('Fusto decorato',), mode='wrap', box=2, axis=Z),
            dict(objs=('Pedana',), mode='wrap', box=5, axis=Z),
        ])
    elif kind == 'p':
        from mathutils import Matrix
        fr = bpy.data.objects.get('Fronte polpo') or bpy.data.objects.new('Fronte polpo', None)
        fr.matrix_world = Matrix.Rotation(-math.pi / 2, 4, 'Z')   # il polpo guarda verso -Y: +X locale = -Y
        atlas.apply_rules(sk, U.COLL, [
            dict(objs=('Mantello',), mode='head', f=0, p=1, b=2, left=False, frame='Fronte polpo'),
            dict(objs=('Busto',), mode='wrap', box=(3, 0.25, 0.0, 0.75, 0.3), axis=atlas.Z),
            # ogni tentacolo ha 6 segmenti: ognuno prende il suo pezzo di un tentacolo disegnato (radice in alto)
            dict(objs=('Segmento',), mode='limb', box=[(3, 0.37, 0.05 + 0.117 * j, 0.48, 0.167 + 0.117 * j) for j in range(6)], dir='U'),
        ])
        bpy.data.objects.remove(fr)


def aim(co, ortho, z):
    tgt = Vector((0, 0, z))
    co.location = tgt + Vector((0, -math.cos(U.ELEV), math.sin(U.ELEV))) * 20
    co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
    co.data.ortho_scale = ortho


def run(keys, preview=False, glb=False):
    out = {}
    for key in keys:
        kind, fn = BOSSES[key]
        U.clear(); GRIPS.clear()
        co = U.stage()
        if kind not in ('h', 'f'):
            pivot('Radice')
        arms = fn()
        ortho, z = VIEW[kind]
        px = round(ortho * PPM)
        scn = bpy.context.scene
        aim(co, ortho, z)
        anims = ANIMS[kind]

        def do_pose(anim, i, n):
            if kind in ('h', 'f'):
                human_pose(arms, anim, i, n)
            elif kind == 'q':
                quad_pose(anim, i, n)
            elif kind == 'g':
                giostra_pose(anim, i, n)
            else:
                polpo_pose(anim, i, n)
            bpy.context.view_layer.update()
        sk = 'boss_' + key
        if glb:
            import glb_export as GX
            texture_boss(key, kind)
            GX.bake_anims(list(U.PIV.values()), anims, lambda a, i, n: do_pose(a, i, n))
            do_pose(next(iter(anims)), 0, 8)
            out[key] = GX.export(sk, U.COLL, anims, {'kind': 'boss', 'bk': kind})
            continue
        if preview:
            do_pose('walk' if kind in ('h', 'f') else next(iter(anims)), 1, 8)
            r = scn.render
            r.resolution_x = r.resolution_y = 640; r.film_transparent = False
            r.filepath = os.path.join(U.ART, 'anteprime', sk + '.png')
            bpy.ops.render.render(write_still=True)
            r.film_transparent = True
        else:
            scn.render.resolution_x = scn.render.resolution_y = px
            for anim, n in anims.items():
                for i in range(n):
                    do_pose(anim, i, n)
                    scn.render.filepath = os.path.join(U.OUT, sk, f'{anim}_{i}.png')
                    bpy.ops.render.render(write_still=True)
            feet = world_to_camera_view(scn, co, Vector((0, 0, 0)))
            meta = {'feet': [round(feet.x * px, 1), round((1 - feet.y) * px, 1)], 'ppm': round(px / ortho, 2), 'anims': anims}
            json.dump(meta, open(os.path.join(U.OUT, sk, 'meta.json'), 'w'))
        out[key] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in U.COLL.objects if o.type == 'MESH')
    if glb:
        import glb_export as GX
        GX.write_index()
    return {'ok': True, 'tris': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(BOSSES)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv, glb='--glb' in argv)))
