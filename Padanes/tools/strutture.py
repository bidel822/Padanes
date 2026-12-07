"""Strutture grandi dei livelli (al centro delle stanze e sparse), modellate in Blender come gli oggetti di scena.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/strutture.py -- [chiavi...] [--preview]
  python tools/pack_sprites.py --dst assets/oggetti p_bus p_edicola ...
Stessa camera e stessa scala di tools/props.py (35° dall'alto, origine = centro dell'ingombro a terra).
Gli ingombri di gioco (PROPS in js/draw.js): larghezza = metri x 35, profondità = metri x 35 x sin 35°.
Le chiavi con una parte "_top" (chioma) vengono disegnate sopra i personaggi e sfumano quando ci passi sotto.
"""
import json, math, random, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
import props as PR  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, torus, lin, d  # noqa: E402
from props import box, cylz, cylx, cyly, rod, disk, text, alpha, M, P, T, R  # noqa: E402


def stone(tint=(1.1, 1.05, 0.95)):
    return T('Pietra chiara', 'concrete_floor_worn_001', 0.8, tint)


def bronze():
    return P('Bronzo', '#6a7a5a', metal=0.85, rough=0.45)


# ------------------------------------------------------------------ quartieri / piazza
def m_bus(v):
    """Autobus di linea arancione abbandonato: vetri rotti, una gomma a terra, porte aperte."""
    paint = P('Arancio autobus', '#e8782a', metal=0.35, rough=0.4)
    glass = P('Vetro autobus', '#16202c', rough=0.06, metal=0.3)
    L, W, H = 9.2, 2.5, 2.9
    rot = pivot('Inclinato', R(), (0, 0, 0)); rot.rotation_euler = (d(2.5), 0, 0)
    box('Carrozzeria', (L, W, H - 0.5), paint, (0, 0, 0.45 + (H - 0.5) / 2), bevel=0.18, parent=rot)
    box('Tetto', (L - 0.4, W - 0.3, 0.12), P('Tetto bianco', '#e8e8e0', rough=0.5), (0, 0, H + 0.02), bevel=0.05, parent=rot)
    box('Fascia', (L + 0.02, W + 0.02, 0.22), P('Fascia blu', '#2a4a8a', rough=0.4), (0, 0, 1.2), bevel=0.04, parent=rot)
    rnd = random.Random(4)
    for k in range(7):
        x = -L / 2 + 0.9 + k * 1.15
        broken = k in (2, 5)
        box(f'Finestrino{k}', (1.0, 0.04, 0.95), P('Vetro rotto', '#05070a', rough=0.9) if broken else glass, (x, -W / 2 - 0.01, 1.95), bevel=0.02, parent=rot)
        if broken:
            for j in range(4):
                box(f'Scheggia{k}{j}', (0.15, 0.02, 0.25), alpha(P('Scheggia', '#a8c8d8', rough=0.05), 0.6), (x + rnd.uniform(-0.35, 0.35), -W / 2 - 0.03, 1.95 + rnd.uniform(-0.3, 0.3)), rot=(0, d(rnd.uniform(-40, 40)), 0), parent=rot)
    box('Parabrezza', (0.05, W - 0.3, 1.3), glass, (L / 2 + 0.01, 0, 1.85), bevel=0.02, parent=rot)
    box('Insegna linea', (0.06, 1.4, 0.3), P('Display', '#1a1a1a', emit=lin('#ffa020'), strength=1.2), (L / 2 + 0.02, 0, 2.7), parent=rot)
    text('Linea', 'GUASTO', 0.2, P('Led', '#ffa020', emit=lin('#ffa020'), strength=3), (L / 2 + 0.07, 0, 2.7), rot=(d(90), 0, d(90)), parent=rot)
    for k, x in enumerate((-2.2, 2.6)):
        box(f'Porta{k}', (1.1, 0.05, 2.0), P('Porta aperta', '#0a0a0c', rough=0.9), (x, -W / 2 - 0.02, 1.45), parent=rot)
    for x in (-3.0, 3.0):
        for y in (W / 2 - 0.25, -W / 2 + 0.25):
            flat = x > 0 and y < 0
            cyly(f'Ruota{x}{y}', 0.5, 0.34, M('rubber'), (x, y - 0.17, 0.42 if flat else 0.5), parent=rot)
            cyly(f'Mozzo{x}{y}', 0.22, 0.35, P('Cerchio', '#9a9a9e', metal=0.8, rough=0.3), (x, y - 0.175, 0.42 if flat else 0.5), parent=rot)
    for k in range(6):
        ellipsoid(f'Ruggine{k}', (rnd.uniform(0.3, 0.6), 0.03, rnd.uniform(0.15, 0.3)), M('rust'), rot, (rnd.uniform(-4, 4), -W / 2 - 0.01, rnd.uniform(0.6, 1.0)), segs=10)
    for k in range(3):
        ellipsoid(f'Graffito{k}', (0.5, 0.02, 0.25), P(f'Spray {k}', ['#3ac06a', '#ff5fa8', '#3a7ae8'][k], rough=0.6), rot, (-3 + k * 2.4, -W / 2 - 0.03, 1.0), segs=10)


def m_edicola(v):
    """Edicola di quartiere: chiosco verde con tettoia, giornali e riviste appesi."""
    green = P('Verde edicola', '#2a5a3a', metal=0.3, rough=0.45)
    box('Chiosco', (3.6, 2.2, 2.4), green, (0, 0, 1.2), bevel=0.05)
    box('Tettoia', (4.2, 2.9, 0.15), green, (0, -0.25, 2.62), rot=(d(-6), 0, 0), bevel=0.04)
    box('Insegna', (2.4, 0.08, 0.38), P('Insegna edicola', '#f4efe0', emit=lin('#f4efe0'), strength=0.3), (0, -1.16, 2.25), bevel=0.02)
    text('Scritta', 'EDICOLA', 0.26, P('Rosso stampato', '#a02020', rough=0.9), (0, -1.21, 2.25))
    box('Banco', (2.6, 0.5, 0.9), green, (0, -1.3, 0.45), bevel=0.03)
    box('Saracinesca', (2.6, 0.03, 1.2), P('Bocca scura', '#121418'), (0, -1.11, 1.55))
    rnd = random.Random(3)
    cols = ['#e83a3a', '#3a7ae8', '#ffd23a', '#f4f4f4', '#ff8a2a', '#3ac06a']
    for k in range(8):
        box(f'Giornale{k}', (0.28, 0.36, 0.02), P(f'Copertina {k % 6}', cols[k % 6], rough=0.7), (-1.1 + k * 0.31, -1.3, 0.92), rot=(d(rnd.uniform(-10, 10)), 0, d(rnd.uniform(-15, 15))), bevel=0.003)
    for side in (-1, 1):
        for r in range(3):
            for c in range(2):
                box(f'Rivista{side}{r}{c}', (0.02, 0.3, 0.4), P(f'Copertina {(r + c) % 6}', cols[(r + c + side) % 6], rough=0.7), (side * 1.82, -0.5 + c * 0.35, 0.7 + r * 0.5), bevel=0.003)


def m_monumento(v):
    """Monumento al Patriota: basamento a gradini, piedistallo con targa, statua di bronzo con il braccio alzato."""
    st = stone()
    box('Gradino1', (3.6, 3.6, 0.3), st, (0, 0, 0.15), bevel=0.03)
    box('Gradino2', (2.9, 2.9, 0.3), st, (0, 0, 0.45), bevel=0.03)
    box('Piedistallo', (1.8, 1.8, 2.0), stone((1.2, 1.15, 1.05)), (0, 0, 1.6), bevel=0.04)
    box('Cornice', (2.1, 2.1, 0.22), st, (0, 0, 2.7), bevel=0.04)
    box('Targa', (1.0, 0.05, 0.45), bronze(), (0, -0.92, 1.7), bevel=0.02)
    text('Scritta', 'AL PATRIOTA' if v != 'sindaco' else 'AL PRIMO SINDACO', 0.11 if v != 'sindaco' else 0.08, P('Lettere oro', '#e8c060', metal=0.8, rough=0.3), (0, -0.96, 1.7))
    for k in range(3):
        ellipsoid(f'Corona{k}', (0.22, 0.12, 0.2), M('leaf'), R(), (-0.35 + k * 0.35, -1.05, 0.75), segs=10)
    br = bronze()
    sp = pivot('Statua', R(), (0, 0, 2.82))
    loft('Statua gambe', [(0, 0.38, 0.22, 0), (0.9, 0.34, 0.2, 0)], br, sp)
    loft('Statua cappotto', [(0.5, 0.48, 0.3, 0), (1.0, 0.36, 0.24, 0), (1.55, 0.42, 0.26, 0), (1.75, 0.2, 0.18, 0)], br, sp)
    ellipsoid('Statua testa', (0.16, 0.17, 0.21), br, sp, (0, 0, 1.98), segs=14)
    ellipsoid('Statua barba', (0.13, 0.1, 0.12), br, sp, (0, -0.07, 1.86), segs=10)
    cylz('Statua cappello', 0.22, 0.05, br, (0, 0, 2.13), parent=sp)
    cylz('Statua cupola', 0.13, 0.18, br, (0, 0, 2.16), r2=0.11, parent=sp)
    rod('Statua braccio alzato', (0.35, 0, 1.55), (0.6, -0.15, 2.25), 0.08, br, parent=sp)
    rod('Statua spada', (0.62, -0.16, 2.2), (0.75, -0.25, 3.0), 0.035, P('Bronzo chiaro', '#8a9a72', metal=0.9, rough=0.3), parent=sp)
    rod('Statua braccio', (-0.36, 0, 1.55), (-0.42, -0.1, 0.95), 0.08, br, parent=sp)
    ellipsoid('Piccione', (0.07, 0.11, 0.07), P('Piccione', '#8a8a96', rough=0.7), sp, (0, 0.02, 2.36), segs=8)
    return {'p_monumento' + ('_' + v if v else ''): ['Gradino', 'Piedistallo', 'Cornice', 'Targa', 'Scritta', 'Corona'],
            'p_monumento' + ('_' + v if v else '') + '_top': ['Statua', 'Piccione']}


def m_fontanella(v):
    """Fontanella di ghisa verde con il getto d'acqua e la grata."""
    g = P('Ghisa verde', '#2a5a3a', metal=0.6, rough=0.4)
    box('Grata', (0.7, 0.5, 0.04), P('Grata', '#222224', metal=0.7), (0, -0.15, 0.02), bevel=0.01)
    cylz('Base', 0.22, 0.25, g, (0, 0, 0), r2=0.18)
    cylz('Fusto', 0.15, 1.1, g, (0, 0, 0.25), r2=0.13)
    ellipsoid('Testa drago', (0.12, 0.2, 0.1), g, R(), (0, -0.12, 1.15), segs=12)
    cylz('Cappello', 0.2, 0.12, g, (0, 0, 1.35), r2=0.08)
    ellipsoid('Pomello', (0.07, 0.07, 0.07), g, R(), (0, 0, 1.52), segs=10)
    rod('Getto', (0, -0.3, 1.12), (0, -0.4, 0.05), 0.018, alpha(P('Getto acqua', '#c8ecff', rough=0.05, emit=lin('#a0e0ff'), strength=0.5), 0.6))


def m_fioriera(v):
    """Fioriera di marmo lunga con gerani rossi e bianchi."""
    st = stone((1.25, 1.2, 1.12))
    box('Vaso', (4.0, 1.0, 0.7), st, (0, 0, 0.35), bevel=0.06)
    box('Bordo', (4.15, 1.12, 0.1), st, (0, 0, 0.72), bevel=0.04)
    box('Terra', (3.85, 0.85, 0.05), P('Terriccio', '#3a2a1a', rough=1.0), (0, 0, 0.74))
    rnd = random.Random(8)
    leaf = M('leaf')
    for k in range(16):
        x, y = rnd.uniform(-1.8, 1.8), rnd.uniform(-0.3, 0.3)
        ellipsoid(f'Foglie{k}', (0.26, 0.22, 0.2), leaf, R(), (x, y, 0.88), segs=10)
        c = rnd.choice(['#d81a2a', '#f4f0f0', '#ff5a8a'])
        for j in range(3):
            ellipsoid(f'Fiore{k}{j}', (0.06, 0.06, 0.05), P(f'Geranio {c}', c, rough=0.6), R(), (x + rnd.uniform(-0.15, 0.15), y + rnd.uniform(-0.12, 0.12), 1.05 + rnd.uniform(0, 0.08)), segs=8)


# ------------------------------------------------------------------ parchi
def m_gazebo(v):
    """Gazebo ottagonale di ferro battuto con tetto a cupola di lamiera verde."""
    ir = P('Ferro bianco', '#e8e4d8', metal=0.5, rough=0.4)
    roof = P('Lamiera verde', '#3a6a4a', metal=0.5, rough=0.45)
    st = stone()
    cylz('Pedana', 2.5, 0.3, st, (0, 0, 0))
    disk('Pavimento', 2.4, 2.4, 0.31, P('Legno pedana', '#8a6a48', rough=0.7))
    cylz('Gradino', 0.9, 0.15, st, (0, -2.5, 0))
    for k in range(8):
        a = k * math.tau / 8 + math.tau / 16
        x, y = 2.25 * math.cos(a), 2.25 * math.sin(a)
        cylz(f'Colonnina{k}', 0.07, 2.7, ir, (x, y, 0.3))
        b = (k + 1) * math.tau / 8 + math.tau / 16
        if not (k == 5):
            rod(f'Ringhiera{k}', (x, y, 1.15), (2.25 * math.cos(b), 2.25 * math.sin(b), 1.15), 0.03, ir)
            for j in range(1, 6):
                t = j / 6
                px, py = x + (2.25 * math.cos(b) - x) * t, y + (2.25 * math.sin(b) - y) * t
                cylz(f'Balaustro{k}{j}', 0.015, 0.8, ir, (px, py, 0.35))
        rod(f'Arco{k}', (x, y, 2.9), (2.25 * math.cos(b), 2.25 * math.sin(b), 2.9), 0.04, ir)
    loft('Cupola', [(0, 2.75, 2.75, 0), (0.3, 2.3, 2.3, 0), (0.9, 1.2, 1.2, 0), (1.3, 0.3, 0.3, 0), (1.35, 0.05, 0.05, 0)], roof, R(), (0, 0, 2.95), n=8)
    torus('Gronda', 2.7, 0.05, ir, R(), (0, 0, 2.97))
    cylz('Pinnacolo', 0.05, 0.6, ir, (0, 0, 4.25))
    ellipsoid('Pomo', (0.1, 0.1, 0.1), P('Oro', '#ffd54a', metal=0.9, rough=0.3), R(), (0, 0, 4.9), segs=10)
    for k in range(8):
        a = k * math.tau / 8
        ellipsoid(f'Lanterna{k}', (0.08, 0.08, 0.1), P('Lanterna gazebo', '#fff0c8', emit=lin('#ffd890'), strength=6), R(), (2.5 * math.cos(a), 2.5 * math.sin(a), 2.8), segs=8)
    return {'p_gazebo': ['Pedana', 'Pavimento', 'Gradino', 'Colonnina', 'Ringhiera', 'Balaustro'],
            'p_gazebo_top': ['Arco', 'Cupola', 'Gronda', 'Pinnacolo', 'Pomo', 'Lanterna']}


def m_roccia(v):
    """Massi coperti di muschio."""
    rnd = random.Random(5 + len(v))
    rock = T('Roccia', 'aerial_grass_rock', 0.9, (0.9, 0.9, 0.85))
    moss = P('Muschio', '#3a5a2a', rough=0.9)
    for k in range(4):
        r = rnd.uniform(0.45, 0.85) if k else 0.95
        x, y = (0, 0) if k == 0 else (rnd.uniform(-0.8, 0.8), rnd.uniform(-0.5, 0.5))
        ellipsoid(f'Masso{k}', (r * 1.1, r, r * 0.75), rock, R(), (x, y, r * 0.45), rot=(d(rnd.uniform(-10, 10)), 0, d(rnd.uniform(0, 90))), segs=9)
        ellipsoid(f'Muschio{k}', (r * 0.7, r * 0.6, r * 0.2), moss, R(), (x, y + 0.1, r * 0.95), segs=10)
    for k in range(5):
        ellipsoid(f'Ciuffo{k}', (0.2, 0.2, 0.15), M('leaf'), R(), (rnd.uniform(-1.1, 1.1), rnd.uniform(-0.7, 0.2), 0.08), segs=8)


def m_capanno(v):
    """Capanno da pesca di assi con tetto di lamiera ondulata, canne da pesca e una rete appesa."""
    pl = M('planks')
    box('Pareti', (3.8, 2.4, 2.2), pl, (0, 0, 1.1), bevel=0.03)
    for s in (-1, 1):
        box(f'Falda{s}', (4.3, 1.6, 0.08), M('rust'), (0, s * 0.68, 2.55), rot=(d(-22 * s), 0, 0), bevel=0.02)
    box('Porta', (0.85, 0.05, 1.8), P('Legno scuro', '#3a2a1a', rough=0.8), (0.9, -1.22, 0.95), bevel=0.02)
    box('Finestrella', (0.6, 0.05, 0.5), P('Vetro sporco', '#2a3a3a', rough=0.3), (-0.9, -1.22, 1.5), bevel=0.01)
    box('Pontile', (4.2, 1.0, 0.12), pl, (0, -1.8, 0.2), bevel=0.02)
    for x in (-1.9, 1.9):
        cylz(f'Paletto{x}', 0.08, 0.3, pl, (x, -2.2, 0))
    for k in range(3):
        rod(f'Canna{k}', (-1.6 + k * 0.25, -1.5, 0.25), (-1.4 + k * 0.6, -2.6, 2.2), 0.012, P('Canna da pesca', '#2a2a2a'))
    box('Rete', (1.3, 0.03, 1.0), alpha(P('Rete', '#c8c0a0', rough=0.9), 0.55), (1.95 if False else -0.2, -1.24, 1.35))
    cylz('Secchio', 0.18, 0.3, P('Secchio', '#3a7ab0', rough=0.5), (1.6, -1.8, 0.26), r2=0.22)


# ------------------------------------------------------------------ caseificio / supermercato / piscina
def m_pressa(v):
    """Banco di formatura: tavolo d'acciaio con forme fresche nelle fascere e le presse a vite."""
    st = M('steel')
    box('Piano', (4.0, 1.4, 0.08), st, (0, 0, 0.9), bevel=0.02)
    for x in (-1.85, 1.85):
        for y in (-0.6, 0.6):
            cylz(f'Gamba{x}{y}', 0.05, 0.9, st, (x, y, 0))
    box('Bordo', (4.0, 0.05, 0.12), st, (0, -0.7, 0.98), bevel=0.01)
    cheese = P('Formaggio fresco', '#f4e8c0', rough=0.6)
    for k, x in enumerate((-1.4, -0.47, 0.47, 1.4)):
        cylz(f'Fascera{k}', 0.38, 0.28, P('Fascera', '#c8c0b0', rough=0.5), (x, 0, 0.94))
        disk(f'Forma{k}', 0.34, 0.34, 1.24, cheese)
        cylz(f'Tavoletta{k}', 0.35, 0.05, M('wood'), (x, 0, 1.25))
        cylz(f'Vite{k}', 0.03, 1.1, st, (x, 0, 1.3))
        cylx(f'Traversa{k}', 0.04, 0.9, st, (x - 0.45, 0, 2.35))
        for y in (-0.45, 0.45):
            rod(f'Montante{k}{y}', (x - 0.45 if y < 0 else x + 0.45, 0, 0.98), (x - 0.45 if y < 0 else x + 0.45, 0, 2.37), 0.03, st)
    for k in range(3):
        cylz(f'Siero{k}', 0.18, 0.04, P('Siero', '#e8e0b0', rough=0.1), (-1.0 + k, 0.9, 0.0))


def m_piramide(v):
    """Piramide promozionale di barattoli di pomodoro con il cartello OFFERTA."""
    can = P('Latta pomodoro', '#d82a1a', metal=0.3, rough=0.4)
    lab = P('Etichetta', '#f4e8c0', rough=0.6)
    for layer in range(5):
        n = 5 - layer
        for i in range(n):
            for j in range(n):
                x = (i - (n - 1) / 2) * 0.27; y = (j - (n - 1) / 2) * 0.27; z = layer * 0.24
                cylz(f'Barattolo{layer}{i}{j}', 0.12, 0.22, can, (x, y, z))
                if j == 0:
                    cylz(f'Etichetta{layer}{i}', 0.122, 0.08, lab, (x, y, z + 0.07))
    box('Pedana', (1.6, 1.6, 0.06), P('Pedana', '#3a3a44'), (0, 0, -0.03), bevel=0.01)
    cylz('Asta', 0.025, 1.9, M('steel'), (0.75, 0.6, 0))
    box('Cartello', (0.9, 0.04, 0.55), P('Cartello giallo', '#ffd23a', emit=lin('#ffd23a'), strength=0.4), (0.75, 0.58, 2.0), bevel=0.02)
    text('Offerta', 'OFFERTA', 0.17, P('Rosso stampato', '#a02020', rough=0.9), (0.75, 0.55, 2.08))
    text('Prezzo', '3x2', 0.2, P('Rosso stampato', '#a02020', rough=0.9), (0.75, 0.55, 1.88))


def m_bagnino(v):
    """Seggiolone del bagnino con salvagente e ombrellone."""
    wh = M('white')
    for x in (-0.5, 0.5):
        for y in (-0.45, 0.45):
            rod(f'Gamba{x}{y}', (x * 1.3, y * 1.4, 0), (x, y, 1.9), 0.05, wh)
    for z in (0.6, 1.2):
        box(f'Piolo{z}', (1.1, 0.05, 0.05), wh, (0, -0.48 - (1.9 - z) * 0.05, z), bevel=0.01)
    box('Seduta', (1.1, 0.95, 0.1), P('Rosso bagnino', '#d82020', rough=0.5), (0, 0, 1.95), bevel=0.02)
    box('Schienale', (1.1, 0.1, 0.8), P('Rosso bagnino', '#d82020', rough=0.5), (0, 0.45, 2.4), bevel=0.02)
    text('Scritta', 'SALVATAGGIO', 0.09, wh, (0, 0.39, 2.45))
    torus('Salvagente', 0.3, 0.09, P('Salvagente', '#ff5a1a', rough=0.5), R(), (0.62, -0.1, 1.3), rot=(d(90), 0, d(90)))
    cylz('Asta ombrellone', 0.025, 1.9, wh, (-0.5, 0.45, 1.95))
    loft('Ombrellone', [(0, 1.2, 1.2, 0), (0.35, 0.05, 0.05, 0)], P('Ombrellone giallo', '#ffd23a', rough=0.6), R(), (-0.5, 0.45, 3.65), n=10)


# ------------------------------------------------------------------ sagra / porcilaia
def m_botti(v):
    """Catasta di botti di Lambrusco con il rubinetto e i bicchieri."""
    wood = T('Doghe', 'wood_table_worn', 0.6, (1.0, 0.75, 0.55))
    hoop = P('Cerchio botte', '#2a2420', metal=0.7, rough=0.5)

    def barrel(name, x, y, z):
        loft(name, [(-0.55, 0.38, 0.38, 0), (-0.3, 0.46, 0.46, 0), (0, 0.5, 0.5, 0), (0.3, 0.46, 0.46, 0), (0.55, 0.38, 0.38, 0)], wood, R(), (x, y, z), rot=(d(90), 0, 0))
        for s in (-0.42, 0.42):
            torus(f'{name}c{s}', 0.45, 0.025, hoop, R(), (x, y + s, z), rot=(d(90), 0, 0))
        disk(f'{name}fondo', 0.37, 0.37, 0, P('Fondo botte', '#6a4428', rough=0.8))
    for k, x in enumerate((-1.05, 0, 1.05)):
        barrel(f'Botte{k}', x, 0, 0.52)
    barrel('Botte3', -0.52, 0.05, 1.42)
    barrel('Botte4', 0.52, 0.05, 1.42)
    for k in range(3):
        rod(f'Rubinetto{k}', (-1.05 + k * 1.05, -0.56, 0.4), (-1.05 + k * 1.05, -0.7, 0.4), 0.03, P('Ottone', '#c8a040', metal=0.8, rough=0.3))
    for k in range(4):
        cylz(f'Zeppa{k}', 0.12, 0.15, M('planks'), (-1.5 + k, 0, 0))
    box('Cartello', (1.2, 0.04, 0.4), M('planks'), (0, -0.4, 2.15), bevel=0.02)
    text('Lambrusco', 'LAMBRUSCO', 0.15, P('Vino', '#7a1a2a', rough=0.7), (0, -0.43, 2.15))


def m_cuccagna(v):
    """Albero della cuccagna: palo unto con la ruota dei premi (salami, forme, prosciutti)."""
    cylz('Base', 0.5, 0.3, M('planks'), (0, 0, 0), r2=0.45)
    cylz('Palo', 0.14, 7.2, P('Palo unto', '#8a6a40', rough=0.15), (0, 0, 0.3), r2=0.09)
    for k in range(6):
        ellipsoid(f'Grasso{k}', (0.16, 0.16, 0.2), P('Sego', '#e8d8a0', rough=0.1), R(), (0, 0, 1.0 + k * 0.9), segs=10)
    torus('Ruota', 1.1, 0.05, M('wood'), R(), (0, 0, 7.4))
    for k in range(6):
        a = k * math.tau / 6
        rod(f'Raggio{k}', (0, 0, 7.4), (1.1 * math.cos(a), 1.1 * math.sin(a), 7.4), 0.03, M('wood'))
    prizes = [('Salame', '#8a3a2a', (0.09, 0.09, 0.35)), ('Prosciutto', '#c8706a', (0.2, 0.14, 0.32)), ('Forma', '#e8c060', (0.25, 0.25, 0.12)), ('Fiasco', '#2a6a2a', (0.12, 0.12, 0.25))]
    for k in range(10):
        a = k * math.tau / 10
        nm, col, r = prizes[k % 4]
        rod(f'Spago{k}', (1.05 * math.cos(a), 1.05 * math.sin(a), 7.4), (1.05 * math.cos(a), 1.05 * math.sin(a), 6.9), 0.008, P('Spago', '#c8b080'))
        ellipsoid(f'Premio{k}', r, P(nm, col, rough=0.6), R(), (1.05 * math.cos(a), 1.05 * math.sin(a), 6.85 - r[2]), segs=10)
    for k in range(8):
        a = k * math.tau / 8
        rod(f'Nastro{k}', (0, 0, 7.6), (0.3 * math.cos(a), 0.3 * math.sin(a), 6.9), 0.01, P(f'Nastro {k % 3}', ['#d81a2a', '#f4f4f4', '#1a9a4a'][k % 3]))
    ellipsoid('Bandierina', (0.2, 0.02, 0.12), P('Bandierina', '#d81a2a'), R(), (0.2, 0, 7.9), segs=8)
    return {'p_cuccagna': ['Base', 'Palo', 'Grasso'],
            'p_cuccagna_top': ['Ruota', 'Raggio', 'Spago', 'Premio', 'Nastro', 'Bandierina']}


def m_silos(v):
    """Silo del mangime di lamiera su quattro gambe, con la tramoggia e la scala."""
    pl = P('Lamiera silo', '#b8c0c8', metal=0.6, rough=0.35)
    st = M('steel')
    for x in (-1.0, 1.0):
        for y in (-1.0, 1.0):
            cylz(f'Gamba{x}{y}', 0.08, 2.3, st, (x, y, 0))
    loft('Tramoggia', [(1.4, 0.2, 0.2, 0), (2.4, 1.5, 1.5, 0)], pl, R(), (0, 0, 0))
    cylz('Corpo', 1.5, 4.5, pl, (0, 0, 2.4))
    for z in (3.4, 4.6, 5.8):
        torus(f'Fascia{z}', 1.51, 0.03, st, R(), (0, 0, z))
    loft('Cappello', [(0, 1.55, 1.55, 0), (0.9, 0.2, 0.2, 0)], pl, R(), (0, 0, 6.9))
    for k in range(18):
        rod(f'Piolo{k}', (-0.25, -1.55, 0.8 + k * 0.36), (0.25, -1.55, 0.8 + k * 0.36), 0.02, st)
    for x in (-0.25, 0.25):
        rod(f'Montante{x}', (x, -1.55, 0.6), (x, -1.55, 7.2), 0.025, st)
    cylz('Bocchetta', 0.15, 0.6, st, (0, 0, 0.9))
    for k in range(4):
        ellipsoid(f'Mangime{k}', (0.5, 0.4, 0.12), P('Mangime', '#a8884a', rough=0.95), R(), (0.3 * k - 0.4, -0.2, 0.05), segs=8)
    for k in range(3):
        ellipsoid(f'Ruggine{k}', (0.5, 0.05, 0.6), M('rust'), R(), (-0.5 + k * 0.5, -1.47, 3.0 + k * 1.1), segs=8)


NEW = {'bus': (m_bus, ['']), 'edicola': (m_edicola, ['']), 'monumento': (m_monumento, ['', 'sindaco']),
       'fontanella': (m_fontanella, ['']), 'fioriera': (m_fioriera, ['']), 'gazebo': (m_gazebo, ['']), 'roccia': (m_roccia, ['']),
       'capanno': (m_capanno, ['']), 'pressa': (m_pressa, ['']), 'piramide': (m_piramide, ['']), 'bagnino': (m_bagnino, ['']),
       'botti': (m_botti, ['']), 'cuccagna': (m_cuccagna, ['']), 'silos': (m_silos, [''])}
PR.BUILDERS.update(NEW)

if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(NEW)
    print('@@JSON@@' + json.dumps(PR.run(keys, preview='--preview' in argv, glb='--glb' in argv)))
