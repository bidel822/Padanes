"""Creature (mostri non umanoidi) di Padanes: modelli, pose e fotogrammi per il gioco.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/creature.py -- [chiavi...] [--preview]
Chiavi = tipi nemico di js/data.js (cane, piccione, ...). Fotogrammi in art/sprites_tmp/<chiave>/,
poi tools/pack_sprites.py. Misure in metri (1 m = 35 unità di gioco). Guardano verso +X.
"""
import bmesh, bpy, json, math, os, sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import umanoidi as U  # noqa: E402
from umanoidi import pivot, ellipsoid, loft, tube, rbox, torus, plain, cloth, lin, d  # noqa: E402
from atlas import X, Y, Z  # noqa: E402

P = lambda name, col, **kw: plain(name, lin(col), **kw)  # noqa: E731
EYE = lambda: plain('Occhi zombi', (0.05, 0.04, 0), emit=lin('#ffe14a'), strength=10.0)  # noqa: E731
RED = lambda: plain('Occhi rossi', (0.1, 0, 0), emit=lin('#ff3030'), strength=8.0)  # noqa: E731


def eyes(parent, x, y, z, r=0.022, mat=None):
    for sy in (y, -y):
        ellipsoid(f'Occhio{sy}', (r, r, r), mat or EYE(), parent, (x, sy, z), segs=10)


def legs4(body, fur, pos, length, r=0.045, foot=None):
    for i, (x, y) in enumerate(pos):
        p = pivot(f'Zampa{i}', body, (x, y, 0))
        tube(f'Zampa{i}', r, r * 0.8, length, fur, p)
        if foot:
            ellipsoid(f'Piede{i}', (r * 1.3, r, r * 0.6), foot, p, (0.01, 0, -length))


# ------------------------------------------------------------------ modelli
# ------------------------------------------------------------------ cane su misura (sagome della tavola cane)
CK, CX0, CG = 0.0017, 270.0, 770.0     # corpo: m per pixel, colonna del centro, riga del suolo (riquadro 3)
ZB = 0.42                              # perno Corpo
KH, JX, JY = 0.00115, 600.0, 215.0       # testa: m per pixel, giuntura col collo nel profilo
BELLY = [(30, 470), (45, 500), (60, 520), (100, 585), (160, 605), (230, 600), (300, 575), (360, 570), (420, 560), (470, 540), (500, 500)]
CMAP = {}      # nome mesh -> (perno di riferimento, funzione(punto, normale) -> (px, py))
GAMBE = {}     # nome gamba -> (polilinea a riposo nel riferimento Radice, ruolo sagoma, lato)


def _maschera(S):
    import numpy as np
    rows = S['rows']; y0 = rows[0][0]
    m = np.zeros((rows[-1][0] - y0 + 1, 1024), bool)
    for y, runs in rows:
        for a, b in runs:
            m[y - y0, a:b + 1] = True
    return m, y0


def _colonne(S, x0, x1, step, gap=3, outer=False):
    """Per colonna: prima riga piena e fine del tratto continuo (o ultima riga piena)."""
    import numpy as np
    m, y0 = _maschera(S)
    H = m.shape[0]
    X, T, B = [], [], []
    for x in range(x0, x1 + 1, step):
        idx = np.where(m[:, x])[0]
        if not len(idx):
            continue
        t = int(idx[0])
        if outer:
            b = int(idx[-1])
        else:
            b = t
            while b + 1 < H and m[b + 1:min(H, b + 1 + gap), x].any():
                b += 1
        X.append(x); T.append(t + y0); B.append(b + y0)
    return np.array(X, float), np.array(T, float), np.array(B, float)


def _run_lato(runs, mid, lato):
    """Il tratto della riga dal lato voluto del riquadro (lato -1 = sinistra, +1 = destra)."""
    best = None
    for a, b in runs:
        a2, b2 = (a, min(b, mid)) if lato < 0 else (max(a, mid), b)
        if b2 - a2 < 3:
            continue
        if best is None or (b2 - a2) > (best[1] - best[0]):
            best = (a2, b2)
    return best


def loftx(name, secs, mat, parent, n=24):
    """Anelli lungo X: secs = [(x, ry, rz, zc), ...], chiusi."""
    bm = bmesh.new()
    rings = []
    for x, ry, rz, zc in secs:
        rings.append([bm.verts.new((x, max(ry, 0.003) * math.cos(2 * math.pi * i / n), zc + max(rz, 0.003) * math.sin(2 * math.pi * i / n))) for i in range(n)])
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return U.finish(name, bm, mat, parent, (0, 0, 0), (0, 0, 0))


def _chiudi(secs, dx):
    """Estremi arrotondati: due anelli piu' piccoli oltre il primo e l'ultimo."""
    a, b = secs[0], secs[-1]
    s = 1 if b[0] > a[0] else -1
    pre = [(a[0] - s * dx * f, a[1] * k, a[2] * k, a[3]) for f, k in ((1.0, 0.55), (0.5, 0.85))]
    post = [(b[0] + s * dx * f, b[1] * k, b[2] * k, b[3]) for f, k in ((0.5, 0.85), (1.0, 0.55))]
    return pre + secs + post


def m_cane():
    import numpy as np
    sag = U.sagome('cane')
    mat = P('Pelo cane', '#6a5a40')
    root = U.PIV['Radice']
    b = pivot('Corpo', root, (0, 0, ZB))
    # ---- corpo: sagoma del fianco, pancia tagliata sopra le zampe
    X, T, B = _colonne(sag['corpo_s'], 42, 496, 6)
    T = U._liscia(T, 5); B = U._liscia(B, 5)
    bx, by = zip(*BELLY)
    B = np.minimum(B, np.interp(X, bx, by))
    T = T + 3; B = B - 2
    h = (B - T) * CK
    secs = [(float((CX0 - x) * CK), float(np.clip(0.36 * hh, 0.045, 0.1)), float(hh / 2), float((CG - (t + bb) / 2) * CK - ZB))
            for x, t, bb, hh in zip(X, T, B, h)]
    loftx('Tronco', _chiudi(secs, 0.03), mat, b, n=28)
    sx, st, sb = X.copy(), T.copy(), B.copy()
    zc_arr = np.array([s[3] for s in secs]); rz_arr = np.array([s[2] for s in secs]); ry_arr = np.array([s[1] for s in secs])
    D = sag['corpo_d']['box']; S3 = sag['corpo_s']['box']
    fx = (D[2] - D[0]) / (S3[2] - S3[0]); fy = (D[3] - D[1]) / (S3[3] - S3[1])

    def m_corpo(p, n):
        px = float(np.clip(CX0 - p.x / CK, sx[0], sx[-1]))
        zc, rz, ry = (float(np.interp(px, sx, a)) for a in (zc_arr, rz_arr, ry_arr))
        t, bb = float(np.interp(px, sx, st)), float(np.interp(px, sx, sb))
        th = abs(math.atan2(abs(p.y) / ry, (p.z - zc) / rz))
        py = t + th / math.pi * (bb - t)
        if n.y >= 0:
            return px, py
        return D[0] + (px - S3[0]) * fx, D[1] + (py - S3[1]) * fy
    CMAP['Tronco'] = ('Corpo', None, m_corpo)    # ruota del lato per faccia: vedi texture_cane
    # ---- testa: profilo lungo X, larghezza dalla vista di fronte
    h = pivot('Testa', b, ((CX0 - 92) * CK, 0, (CG - 432) * CK - ZB))
    fF = sag['head_f']; fP = sag['head_p']; fB = sag['head_b']
    skull = 97.0
    Xp, Tp, Bp = _colonne(fP, 356, 650, 6, outer=True)
    Tp = np.maximum(U._liscia(Tp, 5), skull); Bp = np.minimum(U._liscia(Bp, 7), 300.0)
    yF = np.array([q[0] for q in fF['rows']], float)
    wF = np.array([q[1][-1][1] - q[1][0][0] for q in fF['rows']], float)
    cF = float(np.mean([(q[1][0][0] + q[1][-1][1]) / 2 for q in fF['rows'] if q[0] > 110]))
    cB = float(np.mean([(q[1][0][0] + q[1][-1][1]) / 2 for q in fB['rows'] if q[0] > 110]))
    fy0, fyh, py0, pyh = fF['rows'][0][0], fF['rows'][-1][0] - fF['rows'][0][0], fP['rows'][0][0], fP['rows'][-1][0] - fP['rows'][0][0]
    by0, byh = fB['rows'][0][0], fB['rows'][-1][0] - fB['rows'][0][0]
    rowF = lambda r: fy0 + (r - py0) * fyh / pyh  # noqa: E731
    rowB = lambda r: by0 + (r - py0) * byh / pyh  # noqa: E731
    hs = []
    for x, t, bb in zip(Xp, Tp, Bp):
        rz = (bb - t) / 2 * KH
        tt = (x - Xp[0]) / (Xp[-1] - Xp[0])
        ry = min(float(np.interp(rowF((t + bb) / 2), yF, wF)) / 2 * KH * 0.85, rz * (0.85 + 0.45 * tt))
        hs.append((float((JX - x) * KH), ry, rz, float((JY - (t + bb) / 2) * KH)))
    loftx('Cranio', _chiudi(hs, 0.012), mat, h, n=26)

    def m_testa(p, n):
        r = JY - p.z / KH
        if n.x > 0.55:
            return cF + p.y / KH, rowF(r)
        if n.x < -0.6:
            return cB - p.y / KH, rowB(r)
        return JX - p.x / KH, r
    CMAP['Cranio'] = ('Testa', m_testa, None)
    # ---- orecchie dalla vista di fronte (sopra il cranio), inclinate come nel profilo
    for s, sg in (('S', 1), ('D', -1)):
        ring = []
        # bordo interno dell'orecchio dove si vede staccato, poi prolungato lungo il cranio fino alla base
        sep = [(y, (runs[-1][0] if sg > 0 else runs[0][1])) for y, runs in fF['rows'] if len(runs) >= 2 and y > 55]
        fit = np.polyfit([q[0] for q in sep], [q[1] for q in sep], 1) if len(sep) >= 4 else None
        for y, runs in fF['rows']:
            if y > 128:
                break
            u = list(runs[-1] if sg > 0 else runs[0])
            if len(runs) < 2 and fit is not None:      # sotto la separazione: esterno della sagoma, interno prolungato
                inner = float(np.polyval(fit, y))
                u = [inner, runs[-1][1]] if sg > 0 else [runs[0][0], inner]
                if sg > 0:
                    u[0] = max(u[0], cF + 18)
                else:
                    u[1] = min(u[1], cF - 18)
            c = (u[0] + u[1]) / 2
            if (c - cF) * sg < 25 or u[1] - u[0] < 2:
                continue
            pr = [q for yy, q in fP['rows'] if yy == int(round(py0 + (y - fy0) * pyh / fyh))]
            pc = float(np.mean([(a + bq) / 2 for a, bq in pr[0]])) if pr else 520.0
            w = (u[1] - u[0]) / 2 * KH
            ring.append((float((JY - (py0 + (y - fy0) * pyh / fyh)) * KH), w * 0.6, w * 1.1, float((JX - pc) * KH), float((c - cF) * KH)))
        if len(ring) >= 3:
            arr = np.array(ring)
            for j in (1, 2, 3, 4):
                arr[:, j] = U._liscia(U._liscia(arr[:, j], 5), 5)
            tap = np.clip(np.linspace(0.15, 1.6, len(arr)), 0, 1) ** 0.7   # punta a cono (prima riga = punta)
            arr[:, 1] *= tap; arr[:, 2] *= tap
            ring = [tuple(float(v) for v in r) for r in arr[::2]]
            U.loft2(f'Orecchio{s}', list(reversed(ring)), mat, h, n=12)

    def m_orecchio(p, n):
        r = JY - p.z / KH
        if n.x >= 0:
            return cF + p.y / KH, rowF(r)
        return cB - p.y / KH, rowB(r)
    CMAP['OrecchioS'] = CMAP['OrecchioD'] = ('Testa', m_orecchio, None)
    # ---- zampe: catene di perni, segmenti inclinati, punte dei piedi a terra
    bpy.context.view_layer.update()
    for s, sg in (('S', 1), ('D', -1)):
        for kind, x, z, segs, role in (
                ('A', (CX0 - 172) * CK, 0.44, [('Omero', 'SpallaA', 0.21, 0.046, 0.04, 14), ('Avambraccio', 'GomitoA', 0.18, 0.036, 0.03, 0), ('Metacarpo', 'PolsoA', 0.05, 0.028, 0.027, -12)], 'zampe_a'),
                ('P', (CX0 - 418) * CK, 0.46, [('Femore', 'AncaP', 0.2, 0.052, 0.042, -25), ('Tibia', 'GinocchioP', 0.2, 0.038, 0.028, 38), ('Metatarso', 'GarrettoP', 0.115, 0.027, 0.025, -6)], 'zampe_p')):
            par, loc = b, (x, 0.062 * sg, z - ZB)
            pts = []
            for j, (mesh, piv, L, r1, r2, a) in enumerate(segs):
                pv = pivot(f'{piv}{s}', par, loc)
                if j:      # raccordo all'articolazione: segue il segmento sotto
                    U.ellipsoid(f'Giunto{kind}{j}{s}', (r1 * 1.05, r1 * 1.05, r1 * 1.15), mat, pv, segs=12)
                U.tube(f'{mesh}{s}', r1, r2, L, mat, pv, rot=(0, d(a), 0))
                loc = (-L * math.sin(d(a)), 0, -L * math.cos(d(a)))
                par = pv
            U.ellipsoid(f'Piede{kind}{s}', (0.045, 0.032, 0.024), mat, par, (loc[0] + 0.022, loc[1], loc[2] + 0.018), segs=14)
            bpy.context.view_layer.update()
            GAMBE[f'{kind}{s}'] = (role, sg)
    # ---- coda pendente all'indietro
    t = pivot('Coda', b, ((CX0 - 488) * CK, 0, (CG - 452) * CK - ZB))
    U.tube('CodaPelo', 0.034, 0.012, 0.32, mat, t, rot=(0, d(32), 0))


def _uv_cane(o, Mx, fn, side=None):
    import atlas
    Nx = Mx.to_3x3().inverted().transposed()
    bm = bmesh.new(); bm.from_mesh(o.data)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = (Nx @ f.normal).normalized()
        f.material_index = 0
        uv = [fn(Mx @ l.vert.co, n, f) for l in f.loops]
        for l, (px, py) in zip(f.loops, uv):
            l[uvl].uv = (px / atlas.PX, 1.0 - py / atlas.PX)
    bm.to_mesh(o.data); bm.free()


def texture_cane():
    import numpy as np
    import atlas
    mat = atlas.material('cane')
    sag = U.sagome('cane')
    root = U.PIV['Radice']
    meshes = {o.name.split('.')[0]: o for o in U.COLL.objects if o.type == 'MESH'}
    for nm, (ref, fh, fc) in CMAP.items():
        o = meshes.get(nm)
        if not o:
            continue
        R0 = U.PIV[ref] if ref in U.PIV else root
        Mx = R0.matrix_world.inverted() @ o.matrix_world
        if fc:      # corpo: lato scelto per faccia (dal centro della faccia), niente facce stirate tra le due tavole
            def fn(p, n, f, Mx=Mx, fc=fc):
                c = Mx @ f.calc_center_median()
                return fc(p, Vector((0, 1 if c.y >= 0 else -1, 0)))
        else:
            fn = lambda p, n, f, fh=fh: fh(p, n)  # noqa: E731
        _uv_cane(o, Mx, fn)
        o.data.materials.clear(); o.data.materials.append(mat)
    # zampe: altezza (a riposo) -> riga della sagoma, giro attorno alla zampa -> larghezza del tratto
    for leg, (role, sg) in GAMBE.items():
        kind, s = leg[0], leg[1]
        S = sag[role]; bx = S['box']; mid = (bx[0] + bx[2]) / 2
        rows = {y: r for y, r in S['rows']}
        ys = sorted(rows)
        lato = sg if kind == 'A' else -sg          # anteriori viste di fronte, posteriori da dietro
        names = (['Omero', 'Avambraccio', 'Metacarpo', 'PiedeA'] if kind == 'A' else ['Femore', 'Tibia', 'Metatarso', 'PiedeP'])
        objs = [meshes[f'{nm}{s}'] for nm in names + [f'Giunto{kind}1', f'Giunto{kind}2'] if f'{nm}{s}' in meshes]
        piv = [U.PIV[f'{p}{s}'] for p in (('SpallaA', 'GomitoA', 'PolsoA') if kind == 'A' else ('AncaP', 'GinocchioP', 'GarrettoP'))]
        axis = [root.matrix_world.inverted() @ pv.matrix_world.translation for pv in piv]
        axis.append(Vector((axis[-1].x + 0.02, axis[-1].y, 0.0)))
        az = [a.z for a in axis][::-1]
        ax_x = [a.x for a in axis][::-1]; ax_y = [a.y for a in axis][::-1]
        ztop = axis[0].z + 0.04
        fwd = 1.0 if kind == 'A' else -1.0
        tab = {}
        for y in ys:
            u = _run_lato(rows[y], mid, -1 if lato < 0 else 1)
            if u:
                tab[y] = u
        ty = np.array(sorted(tab), float)
        ta = np.array([tab[y][0] for y in sorted(tab)], float); tb = np.array([tab[y][1] for y in sorted(tab)], float)

        def fl(p, n, f, ztop=ztop, az=az, ax_x=ax_x, ax_y=ax_y, fwd=fwd, ty=ty, ta=ta, tb=tb):
            cz = max(0.0, min(ztop, p.z))
            cx, cy = float(np.interp(cz, az, ax_x)), float(np.interp(cz, az, ax_y))
            ph = math.atan2((p.y - cy) * fwd, (p.x - cx) * fwd)
            row = ty[0] + (1 - cz / ztop) * (ty[-1] - ty[0])
            a, bq = float(np.interp(row, ty, ta)), float(np.interp(row, ty, tb))
            return (a + bq) / 2 + ph / math.pi * (bq - a) / 2 * 0.92, row
        for o in objs:
            Mx = root.matrix_world.inverted() @ o.matrix_world
            Nx = Mx.to_3x3().inverted().transposed()
            bm = bmesh.new(); bm.from_mesh(o.data)
            uvl = bm.loops.layers.uv.verify()
            for f in bm.faces:
                f.material_index = 0
                P_ = [Mx @ l.vert.co for l in f.loops]
                uv = [fl(p, None, None) for p in P_]
                xs = [u[0] for u in uv]
                if max(xs) - min(xs) > 0.6 * (tb.max() - ta.min()) / 2:   # faccia sulla cucitura dietro: tutta da una parte
                    cc = sum(P_, Vector()) / len(P_)
                    cu = fl(cc, None, None)[0]
                    mid_ = (min(xs) + max(xs)) / 2
                    side = cu >= mid_
                    uv = [(x if (x >= mid_) == side else (2 * mid_ - x), y) for x, y in uv]
                for l, (px, py) in zip(f.loops, uv):
                    l[uvl].uv = (px / atlas.PX, 1.0 - py / atlas.PX)
            bm.to_mesh(o.data); bm.free()
            o.data.materials.clear(); o.data.materials.append(mat)
    # coda: lungo la coda -> righe, giro -> larghezza
    o = meshes.get('CodaPelo')
    if o:
        S = sag['coda']
        best = [(y, max(r, key=lambda u: u[1] - u[0])) for y, r in S['rows']]
        ty = np.array([y for y, _ in best], float); ta = np.array([u[0] for _, u in best], float); tb = np.array([u[1] for _, u in best], float)
        ta, tb = U._liscia(ta, 5), U._liscia(tb, 5)
        a = d(32); dv = Vector((-math.sin(a), 0, -math.cos(a))); e = Vector((math.cos(a), 0, -math.sin(a)))
        Mx = U.PIV['Coda'].matrix_world.inverted() @ o.matrix_world

        def ft(p, n, f):
            sl = max(0.0, min(0.32, p.dot(dv)))
            q = p - dv * sl
            ph = math.atan2(q.y, -q.dot(e))
            row = ty[0] + sl / 0.32 * (ty[-1] - ty[0])
            aa, bb = float(np.interp(row, ty, ta)), float(np.interp(row, ty, tb))
            return (aa + bb) / 2 + ph / math.pi * (bb - aa) / 2 * 0.9, row
        _uv_cane(o, Mx, ft)
        o.data.materials.clear(); o.data.materials.append(mat)


def m_piccione():
    U.PIV['Radice'].scale = (2.0, 2.0, 2.0)
    g = P('Piume', '#8a8a9a', rough=0.8)
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.2))
    ellipsoid('Corpo', (0.16, 0.09, 0.1), g, b)
    h = pivot('Testa', b, (0.13, 0, 0.1))
    ellipsoid('Testa', (0.06, 0.055, 0.06), P('Piume collo', '#5a7a6a', rough=0.5), h)
    tube('Becco', 0.015, 0.003, 0.05, P('Becco', '#e8b040'), h, (0.05, 0, -0.005), rot=(0, d(90), 0), down=False)
    eyes(h, 0.04, 0.03, 0.015, r=0.012, mat=RED())
    for s, sy in (('S', 0.07), ('D', -0.07)):
        w = pivot(f'Ala{s}', b, (0.02, sy, 0.05))
        rbox(f'Ala{s}', (0.2, 0.18, 0.02), P('Ali', '#6a6a7c', rough=0.8), w, (-0.02, 0.09 if sy > 0 else -0.09, 0), bevel=0.01)
    rbox('Coda', (0.12, 0.08, 0.02), g, b, (-0.17, 0, 0.0), rot=(0, d(-10), 0), bevel=0.01)


def m_palloncino():
    b0 = pivot('Corpo', U.PIV['Radice'], (0, 0, 1.0))
    b = bpy.data.objects.new('Gira', None); U.COLL.objects.link(b); b.parent = b0; b.rotation_euler = (0, 0, d(-55))
    ellipsoid('Pallone', (0.4, 0.4, 0.47), P('Pallone', '#ff4f8a', rough=0.15), b, segs=28)
    eyes(b, 0.37, 0.12, 0.08, r=0.05, mat=P('Occhi pallone', '#1a0a10', rough=0.3))
    ellipsoid('Bocca', (0.03, 0.12, 0.05), P('Bocca', '#1a0a10'), b, (0.38, 0, -0.12))
    ellipsoid('Nodo', (0.04, 0.04, 0.05), P('Pallone', '#ff4f8a', rough=0.15), b, (0, 0, -0.49))
    tube('Filo', 0.006, 0.006, 0.5, P('Filo', '#dddddd'), b, (0, 0, -0.52))


def m_cavallino():
    root = U.PIV['Radice']
    m = P('Molla', '#aaaaaa', metal=0.9, rough=0.3)
    for i in range(6):
        torus(f'Spira{i}', 0.09, 0.015, m, root, (0, 0, 0.05 + i * 0.07))
    b = pivot('Corpo', root, (0, 0, 0.6))
    blu = P('Cavallino', '#3ac0ff', rough=0.3)
    ellipsoid('Corpo', (0.42, 0.15, 0.17), blu, b)
    h = pivot('Testa', b, (0.38, 0, 0.25))
    ellipsoid('Testa', (0.13, 0.1, 0.2), blu, h, rot=(0, d(25), 0))
    rbox('Maniglia', (0.03, 0.3, 0.03), P('Maniglia', '#ffd23a'), h, (-0.05, 0, 0.0), bevel=0.01)
    rbox('Criniera', (0.2, 0.04, 0.08), P('Criniera', '#ffd23a'), h, (-0.08, 0, 0.12), rot=(0, d(25), 0), bevel=0.02)
    eyes(h, 0.08, 0.06, 0.08)
    # bimbo zombi in sella
    rider = pivot('Cavaliere', b, (-0.02, 0, 0.1))
    ellipsoid('Busto bimbo', (0.1, 0.12, 0.17), P('Maglia bimbo', '#ff8a3a', rough=0.7), rider, (0, 0, 0.17))
    hd = pivot('Testa bimbo', rider, (0.02, 0, 0.42))
    ellipsoid('Testa bimbo', (0.09, 0.085, 0.1), U.plain('Pelle #9ab884', lin('#9ab884'), rough=0.55, sss=0.15), hd)
    eyes(hd, 0.08, 0.03, 0.02, r=0.014)
    for sy in (0.12, -0.12):
        tube(f'Braccio bimbo{sy}', 0.03, 0.025, 0.25, U.plain('Pelle #9ab884', lin('#9ab884')), rider, (0.02, sy, 0.28), rot=(0, d(-70), 0))


def m_nutria():
    fur = cloth('Pelo nutria', 'polyhaven_knitted_fleece', 0.15, (1.2, 0.85, 0.55))
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.2))
    ellipsoid('Corpo', (0.32, 0.18, 0.18), fur, b)
    legs4(b, P('Zampe', '#2a2020'), [(0.18, 0.12), (0.18, -0.12), (-0.18, 0.12), (-0.18, -0.12)], 0.14, r=0.035)
    h = pivot('Testa', b, (0.3, 0, 0.06))
    ellipsoid('Testa', (0.13, 0.11, 0.1), fur, h)
    for sy in (0.015, -0.015):
        rbox(f'Dente{sy}', (0.012, 0.025, 0.05), P('Denti arancio', '#ff8a1a', rough=0.3), h, (0.12, sy, -0.06), bevel=0.004)
    eyes(h, 0.08, 0.06, 0.04, r=0.018)
    t = pivot('Coda', b, (-0.3, 0, -0.05))
    tube('Coda', 0.035, 0.012, 0.45, P('Coda nutria', '#6a5040', rough=0.6), t, rot=(0, d(-100), 0))


def m_insetto(body_col, wing_col, size=1.0, mosquito=True):
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.3 * size))
    k = size
    dark = P(f'Insetto {body_col}', body_col, rough=0.35)
    ellipsoid('Addome', (0.2 * k, 0.09 * k, 0.08 * k), dark, b, (-0.17 * k, 0, 0.02 * k), rot=(0, d(-15), 0))
    ellipsoid('Torace', (0.1 * k, 0.09 * k, 0.09 * k), dark, b)
    h = pivot('Testa', b, (0.11 * k, 0, 0.02 * k))
    ellipsoid('Testa', (0.06 * k, 0.07 * k, 0.06 * k), dark, h)
    eyes(h, 0.03 * k, 0.045 * k, 0.02 * k, r=0.04 * k if not mosquito else 0.025 * k, mat=RED())
    if mosquito:
        tube('Proboscide', 0.008, 0.003, 0.22, P('Proboscide', '#555555'), h, (0.05, 0, -0.02), rot=(0, d(110), 0), down=False)
        for i in range(3):
            ellipsoid(f'Banda{i}', (0.025, 0.092, 0.082), P('Bande', '#e8e8e8'), b, (-0.1 - i * 0.07, 0, 0.02), segs=12)
    wing = plain(f'Ali {wing_col}', lin(wing_col), rough=0.1, emit=lin(wing_col), strength=0.15)
    for s, sy in (('S', 1), ('D', -1)):
        w = pivot(f'Ala{s}', b, (0, 0.05 * sy * k, 0.07 * k))
        ellipsoid(f'Ala{s}', (0.16 * k, 0.07 * k, 0.008), wing, w, (-0.1 * k, 0.05 * sy * k, 0.0), rot=(0, 0, d(-25 * sy)))
    for i in range(3):
        for sy in (1, -1):
            tube(f'Zampa{i}{sy}', 0.006, 0.004, 0.25 * k, dark, b, (0.04 - i * 0.05, 0.05 * sy, -0.05), rot=(d(25 * sy), d(-15 + i * 15), 0))


def m_zanzara():
    m_insetto('#2a2a2a', '#c8e8ff', 2.4, True)


def m_moscone():
    m_insetto('#1a2a1a', '#d8e8ff', 2.0, False)


def m_carrello():
    root = U.PIV['Radice']
    b = pivot('Corpo', root, (0, 0, 0))
    wire = P('Grata', '#c8d0d8', metal=0.6, rough=0.3)
    # cesto a griglia: bordi + sbarre
    for z in (0.35, 0.85):
        rbox(f'Bordo{z}', (0.7, 0.45, 0.02), wire, b, (0, 0, z), bevel=0.005)
    for i in range(8):
        rbox(f'Sbarra{i}', (0.012, 0.45, 0.5), wire, b, (-0.33 + i * 0.094, 0, 0.6), bevel=0.003)
    for sy in (0.22, -0.22):
        rbox(f'Fianco{sy}', (0.7, 0.012, 0.5), wire, b, (0, sy, 0.6), bevel=0.003)
    rbox('Fondo', (0.7, 0.45, 0.012), wire, b, (0, 0, 0.36), bevel=0.003)
    tube('Maniglia', 0.025, 0.025, 0.5, P('Maniglia rossa', '#d02a2a', rough=0.4), b, (-0.42, 0, 0.95), rot=(d(90), 0, 0), down=False)
    for x in (-0.28, 0.28):
        for sy in (0.18, -0.18):
            tube(f'Ruota{x}{sy}', 0.06, 0.06, 0.03, P('Gomma', '#222222'), b, (x, sy, 0.06), rot=(d(90), 0, 0), down=False)
        tube(f'Gamba{x}', 0.012, 0.012, 0.32, wire, b, (x, 0, 0.06), down=False)
    # teste di lattuga zombi dentro
    for i, (x, y) in enumerate([(-0.1, 0.05), (0.14, -0.06)]):
        h = pivot(f'Lattuga{i}', b, (x, y, 0.9))
        ellipsoid(f'Lattuga{i}', (0.16, 0.15, 0.12), P('Lattuga', '#7ad04a', rough=0.7), h)
        eyes(h, 0.12, 0.05, 0.03, r=0.022)


def m_papera():
    y = P('Gomma gialla', '#ffd21a', rough=0.25)
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.3))
    ellipsoid('Corpo', (0.42, 0.3, 0.27), y, b, segs=24)
    ellipsoid('Coda', (0.12, 0.12, 0.12), y, b, (-0.38, 0, 0.15))
    h = pivot('Testa', b, (0.27, 0, 0.35))
    ellipsoid('Testa', (0.2, 0.19, 0.19), y, h, segs=24)
    ellipsoid('Becco', (0.13, 0.11, 0.05), P('Becco gomma', '#ff7a1a', rough=0.3), h, (0.2, 0, -0.04))
    for sy in (0.09, -0.09):
        ellipsoid(f'Occhio{sy}', (0.04, 0.04, 0.05), P('Nero lucido', '#0a0a0a', rough=0.1), h, (0.13, sy, 0.06), segs=12)
    for sy in (0.25, -0.25):
        ellipsoid(f'Ala{sy}', (0.2, 0.06, 0.12), P('Ala gialla', '#f0c010', rough=0.3), b, (-0.02, sy, 0.05))


def m_forma():
    root = U.PIV['Radice']
    w = pivot('Ruota', root, (0, 0, 0.45))
    rind = P('Crosta formaggio', '#d8a840', rough=0.6)
    tube('Forma', 0.45, 0.45, 0.32, rind, w, (0, 0.16, 0), rot=(d(90), 0, 0), down=True)
    for sy in (0.165, -0.165):
        tube(f'Faccia{sy}', 0.36, 0.36, 0.01, P('Pasta formaggio', '#f0d080', rough=0.6), w, (0, sy, 0), rot=(d(90), 0, 0), down=False)
    for i in range(6):
        a = i * math.tau / 6
        ellipsoid(f'Marchio{i}', (0.04, 0.012, 0.04), P('Marchio', '#96641e'), w, (math.cos(a) * 0.24, -0.172, math.sin(a) * 0.24), segs=10)
    face = pivot('Faccia', root, (0, -0.18, 0.5))
    for sx in (-0.1, 0.1):
        ellipsoid(f'OcchioF{sx}', (0.035, 0.02, 0.035), EYE(), face, (sx, 0, 0.05), segs=10)
    rbox('BoccaF', (0.18, 0.015, 0.04), P('Bocca', '#5a2a1a'), face, (0, 0, -0.1), bevel=0.005)


def m_mucca():
    hide = P('Pelle mucca', '#efe9de', rough=0.7)
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.85))
    ellipsoid('Corpo', (0.62, 0.27, 0.3), hide, b, segs=24)
    spot = P('Macchie', '#1e1e1e', rough=0.8)
    for i, (x, z, r) in enumerate([(-0.25, 0.12, 0.17), (0.18, 0.18, 0.13), (-0.05, -0.05, 0.12), (0.35, 0.0, 0.1)]):
        ellipsoid(f'Macchia{i}', (r, 0.275, r * 0.8), spot, b, (x, 0, z))
    legs4(b, hide, [(0.4, 0.15), (0.4, -0.15), (-0.42, 0.15), (-0.42, -0.15)], 0.8, r=0.07, foot=P('Zoccoli', '#2a2a2a'))
    ellipsoid('Mammella', (0.13, 0.12, 0.08), P('Rosa', '#ffb0c0', rough=0.5), b, (-0.15, 0, -0.28))
    h = pivot('Testa', b, (0.65, 0, 0.2))
    ellipsoid('Testa', (0.2, 0.15, 0.16), hide, h, rot=(0, d(25), 0))
    ellipsoid('Muso', (0.1, 0.13, 0.09), P('Rosa', '#ffb0c0', rough=0.5), h, (0.15, 0, -0.1))
    for sy in (0.1, -0.1):
        tube(f'Corno{sy}', 0.025, 0.008, 0.16, P('Corna', '#e8e0c0', rough=0.4), h, (-0.02, sy, 0.13), rot=(d(-30 if sy > 0 else 30), d(-20), 0), down=False)
    eyes(h, 0.08, 0.1, 0.05, r=0.025)
    t = pivot('Coda', b, (-0.6, 0, 0.15))
    tube('Coda', 0.02, 0.015, 0.5, hide, t, rot=(0, d(-20), 0))
    ellipsoid('Piaga', (0.08, 0.06, 0.06), P('Marcio', '#3a5a1e', rough=0.8), b, (0.05, -0.25, 0.12))


def m_medusa():
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.6))
    gel = plain('Gelatina', lin('#c878ff'), rough=0.1, emit=lin('#b05aff'), strength=1.2)
    loft('Campana', [(0, 0.38, 0.38, 0), (0.15, 0.36, 0.36, 0), (0.3, 0.26, 0.26, 0), (0.4, 0.1, 0.1, 0)], gel, b)
    eyes(b, 0.3, 0.1, 0.15, r=0.03)
    for i in range(7):
        a = i * math.tau / 7
        t = pivot(f'Tentacolo{i}', b, (math.cos(a) * 0.22, math.sin(a) * 0.22, 0))
        tube(f'Tentacolo{i}', 0.03, 0.008, 0.55, plain('Tentacoli', lin('#e8a0ff'), rough=0.2, emit=lin('#e8a0ff'), strength=0.8), t)


def m_faldone():
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.75))
    rbox('Faldone', (0.62, 0.18, 0.8), P('Cartone blu', '#2a4a8a', rough=0.6), b, (0, 0, 0.0), bevel=0.02)
    rbox('Etichetta', (0.38, 0.01, 0.28), P('Carta', '#f4efe0', rough=0.8), b, (0, -0.095, 0.15), bevel=0.003)
    ellipsoid('Anello', (0.02, 0.05, 0.05), P('Metallo', '#555555', metal=0.9, rough=0.3), b, (0, -0.095, -0.18))
    for i in range(3):
        rbox(f'Foglio{i}', (0.22, 0.01, 0.3), P('Carta', '#f4efe0', rough=0.8), b, (-0.18 + i * 0.18, 0.02, 0.5), rot=(0, d(-12 + i * 12), 0), bevel=0.002)
    for sx in (0.14, -0.14):
        ellipsoid(f'Occhio{sx}', (0.03, 0.03, 0.03), EYE(), b, (sx, -0.1, -0.02), segs=10)
    for s, sy in (('S', 0.15), ('D', -0.15)):
        p = pivot(f'Gamba{s}', b, (0, sy, -0.4))
        tube(f'Gamba{s}', 0.02, 0.015, 0.36, P('Nero', '#222222'), p)
        ellipsoid(f'Scarpa{s}', (0.08, 0.04, 0.03), P('Nero', '#222222'), p, (0.03, 0, -0.36))


def m_porcellino():
    pink = P('Pelle maiale', '#e8a0a8', rough=0.5, sss=0.2)
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.3))
    ellipsoid('Corpo', (0.32, 0.2, 0.19), pink, b)
    legs4(b, pink, [(0.18, 0.11), (0.18, -0.11), (-0.18, 0.11), (-0.18, -0.11)], 0.24, r=0.045, foot=P('Zoccoli', '#6a3a40'))
    h = pivot('Testa', b, (0.3, 0, 0.1))
    ellipsoid('Testa', (0.15, 0.14, 0.13), pink, h)
    tube('Grugno', 0.06, 0.06, 0.06, P('Grugno', '#d08088', rough=0.5), h, (0.12, 0, -0.02), rot=(0, d(90), 0), down=False)
    for sy in (0.08, -0.08):
        ellipsoid(f'Orecchio{sy}', (0.05, 0.03, 0.07), P('Grugno', '#d08088'), h, (0.0, sy, 0.13), rot=(0, d(-25), 0))
    eyes(h, 0.11, 0.06, 0.05, r=0.018)
    torus('Codino', 0.04, 0.012, pink, b, (-0.33, 0, 0.1), rot=(d(90), 0, 0))
    glow = plain('Bolle tossiche', lin('#8ce646'), emit=lin('#8ce646'), strength=2.0)
    for i, (x, sy, z) in enumerate([(-0.1, -0.18, 0.08), (0.08, -0.19, -0.02)]):
        ellipsoid(f'Bolla{i}', (0.04, 0.03, 0.04), glow, b, (x, sy, z), segs=10)


def m_scartoffia():
    b = pivot('Corpo', U.PIV['Radice'], (0, 0, 0.45))
    rbox('Foglio', (0.5, 0.012, 0.65), P('Carta', '#f4efe0', rough=0.8), b, rot=(0, d(5), 0), bevel=0.003)
    for i in range(4):
        rbox(f'Riga{i}', (0.34, 0.002, 0.012), P('Inchiostro', '#888888'), b, (0, -0.008, 0.18 - i * 0.08), bevel=0.001)
    torus('Timbro', 0.08, 0.012, P('Timbro rosso', '#d02a2a'), b, (0.05, -0.01, -0.18), rot=(d(90), 0, 0))
    for sx in (0.08, -0.08):
        ellipsoid(f'Occhio{sx}', (0.03, 0.03, 0.03), EYE(), b, (sx, -0.015, 0.05), segs=10)


def m_ciclista():
    spec = dict(kind='zombie', skin='#93a17c', shirt='#2bb673', pants='#2a2a3a', hat='helmet')
    U.build(spec)
    root = U.PIV['Radice']
    red = P('Telaio bici', '#2e5a36', rough=0.45, metal=0.4)
    tyre = P('Gomma', '#222222', rough=0.7)
    for x in (-0.5, 0.5):
        torus(f'Ruota{x}', 0.3, 0.025, tyre, root, (x, 0, 0.33), rot=(d(90), 0, 0))
        tube(f'Mozzo{x}', 0.04, 0.04, 0.05, red, root, (x, 0.025, 0.33), rot=(d(90), 0, 0), down=False)
    tube('Canna', 0.022, 0.022, 0.75, red, root, (-0.4, 0, 0.62), rot=(0, d(95), 0), down=False)
    tube('Piantone', 0.022, 0.022, 0.5, red, root, (-0.05, 0, 0.33), rot=(0, d(-15), 0), down=False)
    tube('Forcella', 0.02, 0.02, 0.55, red, root, (0.5, 0, 0.33), rot=(0, d(-20), 0), down=False)
    tube('Fodero', 0.018, 0.018, 0.48, red, root, (-0.5, 0, 0.33), rot=(0, d(70), 0), down=False)
    rbox('Sella', (0.18, 0.08, 0.04), P('Sella', '#111111'), root, (-0.15, 0, 0.82), bevel=0.015)
    tube('Manubrio', 0.015, 0.015, 0.42, P('Cromo', '#cccccc', metal=0.9, rough=0.2), root, (0.32, 0.21, 0.98), rot=(d(90), 0, 0), down=True)
    U.PIV['Bacino'].location = (-0.15, 0, 0.88)


def m_cavallino_full():
    m_cavallino()


BUILDERS = {
    'cane': (m_cane, 'dog'), 'piccione': (m_piccione, 'fly'), 'ciclista': (m_ciclista, 'pedal'),
    'palloncino': (m_palloncino, 'float'), 'cavallino': (m_cavallino, 'bounce'), 'nutria': (m_nutria, 'walk4'),
    'zanzara': (m_zanzara, 'buzz'), 'carrello': (m_carrello, 'roll'), 'papera': (m_papera, 'waddle'),
    'forma': (m_forma, 'wheel'), 'moscone': (m_moscone, 'buzz'), 'mucca': (m_mucca, 'walk4'),
    'medusa': (m_medusa, 'float'), 'faldone': (m_faldone, 'walk2'), 'porcellino': (m_porcellino, 'walk4'),
    'scartoffia': (m_scartoffia, 'flutter'),
}
ANIMS = {'move': 8, 'windup': 2}


def R(name, x=0.0, y=0.0, z=0.0):
    if name in U.PIV:
        U.PIV[name].rotation_euler = (x, y, z)


def pose(style, anim, i, n):
    for e in U.PIV.values():
        e.rotation_euler = (0, 0, 0)
    ph = math.tau * i / n
    s, c = math.sin(ph), math.cos(ph)
    w = anim == 'windup'
    root = U.PIV['Radice']
    root.location = (0, 0, 0)
    if style == 'dog':
        dog_pose(anim, i, n, ph, root)
        return
    if style == 'walk4':
        for k, sg in ((0, 1), (1, -1), (2, -1), (3, 1)):
            R(f'Zampa{k}', y=d(28 * s * sg) if not w else d(-20 if k < 2 else 25))
        R('Corpo', y=d(4 * c) if not w else d(10)); R('Coda', y=d(-130 + 25 * s), z=d(20 * c))
        R('Testa', y=d(-8 if w else 3 * s))
    elif style == 'walk2':
        R('GambaS', y=d(30 * s)); R('GambaD', y=d(-30 * s)); R('Corpo', x=d(5 * c), y=d(15 if w else 0))
    elif style in ('fly', 'buzz'):
        a = (35 if style == 'fly' else 35) * math.sin(ph * (1 if style == 'fly' else 2))
        R('AlaS', x=d(-a)); R('AlaD', x=d(a)); R('Corpo', y=d(15 if w else 0))
    elif style == 'float':
        root.location.z = 0.04 * s
        if 'Tentacolo0' in U.PIV:
            for k in range(7):
                R(f'Tentacolo{k}', x=d(12 * math.sin(ph + k)), y=d(12 * math.cos(ph + k)))
        R('Corpo', y=d(8 * s if not w else -12))
    elif style == 'bounce':
        root.location.z = 0.12 * abs(s) if not w else 0.0
        R('Corpo', y=d(10 * c))
    elif style == 'roll':
        R('Corpo', x=d(2 * s), y=d(-8 if w else 0))
    elif style == 'waddle':
        R('Corpo', x=d(8 * s), y=d(-5 if w else 0)); R('Testa', y=d(10 if w else 2 * c))
    elif style == 'wheel':
        R('Ruota', y=d(-360 * i / n))
    elif style == 'flutter':
        R('Corpo', x=d(20 * s), y=d(10 * c), z=d(8 * s))
    elif style == 'pedal':
        U.PIV['Bacino'].location = (-0.15, 0, 0.88)
        R('Schiena', y=d(35)); R('Testa', y=d(-30))
        for side, k in (('S', 1), ('D', -1)):
            R(f'Anca{side}', y=d(-70 + 25 * math.sin(ph + (0 if k > 0 else math.pi))))
            R(f'Ginocchio{side}', y=d(80 - 25 * math.sin(ph + (0 if k > 0 else math.pi))))
            R(f'Spalla{side}', x=d(6 * k), y=d(-70)); R(f'Gomito{side}', y=d(-10))


def dog_pose(anim, i, n, ph, root):
    """Trotto: diagonali in coppia, zampa in volo piegata (gomito e carpo, ginocchio e garretto),
    corpo che scende quando le zampe d'appoggio sono inclinate, testa e coda che seguono il passo."""
    if anim == 'windup':
        k = (i + 1) / n
        root.location.z = -0.05 * k
        R('Corpo', y=d(-7 * k)); R('Testa', y=d(14 * k)); R('Coda', y=d(-25 * k))
        for s in 'SD':
            R(f'SpallaA{s}', y=d(-12 * k)); R(f'GomitoA{s}', y=d(-10 * k)); R(f'PolsoA{s}', y=d(8 * k))
            R(f'AncaP{s}', y=d(-22 * k)); R(f'GinocchioP{s}', y=d(30 * k)); R(f'GarrettoP{s}', y=d(-18 * k))
        return
    A_F, A_H, L = 26.0, 24.0, 0.44
    for s, off in (('S', 0.0), ('D', math.pi)):
        for kind, extra in (('A', 0.0), ('P', math.pi)):
            f = ph + off + extra
            sw = -math.sin(f)
            lift = max(0.0, math.cos(f)) ** 2
            if kind == 'A':
                R(f'SpallaA{s}', y=d(A_F * sw - 6 * lift)); R(f'GomitoA{s}', y=d(-28 * lift)); R(f'PolsoA{s}', y=d(75 * lift))
            else:
                R(f'AncaP{s}', y=d(A_H * sw - 8 * lift)); R(f'GinocchioP{s}', y=d(30 * lift)); R(f'GarrettoP{s}', y=d(-38 * lift))
    root.location.z = -L * (1 - math.cos(d(A_F * math.sin(ph)))) + 0.006 * math.cos(2 * ph)
    R('Corpo', x=d(2.5 * math.sin(ph)), y=d(1.5 * math.sin(2 * ph)))
    R('Testa', y=d(4 + 4 * math.sin(2 * ph + 0.6)), z=d(4 * math.sin(ph)))
    R('Coda', y=d(-6 * math.cos(2 * ph)), z=d(20 * math.sin(ph)))


# ------------------------------------------------------------------ tavole texture (art/texture_zombi)
H = lambda i: (i, 0, 0, 0.5, 1)  # noqa: E731  meta' sinistra di un riquadro
K = lambda i: (i, 0.5, 0, 1, 1)  # noqa: E731  meta' destra
TEX = {
    'cane': ('cane', ('Occhio', 'Piaga'), [
        dict(objs=('Testa', 'Muso', 'Orecchio'), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Corpo',), mode='side', L=(3, 0, 0, 1, 0.62), R=(4, 0, 0, 1, 0.62), lh=True, rh=True),
        dict(objs=('Zampa',), mode='limb', box=[H(5), K(5), H(6), K(6)]),
        dict(objs=('Coda',), mode='limb', box=7)]),
    'nutria': ('nutria_zanzara', ('Occhio',), [
        dict(objs=('Testa',), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Corpo',), mode='topbot', top=(8, 0.12, 0, 0.9, 1), bot=(5, 0.1, 0, 0.62, 1), dir='L'),
        dict(objs=('Zampa',), mode='limb', box=[3, 4, 6, 7]),
        dict(objs=('Coda',), mode='limb', box=9, dir='R')]),
    'zanzara': ('nutria_zanzara', ('Occhio', 'Banda'), [
        dict(objs=('Testa',), mode='head', f=10, p=11, b=10, left=True),
        dict(objs=('Proboscide',), mode='limb', box=16),
        dict(objs=('Torace', 'Addome'), mode='topbot', top=(12, 0.13, 0.22, 0.37, 1), bot=(12, 0.63, 0.22, 0.87, 1), dir='U'),
        dict(objs=('AlaS', 'AlaD'), mode='planar', box=13, right=-X, up=Y, stretch=True),
        dict(objs=('Zampa',), mode='limb', box=[H(15), K(15)])]),
    'moscone': ('moscone', ('Occhio',), [
        dict(objs=('Testa',), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Torace', 'Addome'), mode='topbot', top=(3, 0.12, 0.18, 1, 0.82), bot=(4, 0.12, 0.18, 1, 0.82), dir='L'),
        dict(objs=('AlaS', 'AlaD'), mode='planar', box=5, right=-X, up=Y, stretch=True),
        dict(objs=('Zampa',), mode='limb', box=[6, 7, 8])]),
    'piccione': ('piccione', ('Occhio',), [
        dict(objs=('Testa',), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Corpo', 'Coda'), mode='topbot', top=(3, 0.14, 0, 1, 1), bot=(4, 0.14, 0, 1, 1), dir='L'),
        dict(objs=('AlaS', 'AlaD'), mode='planar', box=5, right=-X, up=Y, stretch=True)]),
    'palloncino': ('palloncino', ('Occhio', 'Bocca'), [
        dict(objs=('Pallone', 'Nodo'), mode='head', f=4, p=0, b=1, frame='Gira', fthr=0.05)]),
    'cavallino': ('cavallino', ('Occhio',), [
        dict(objs=('Corpo', 'Testa', 'Criniera'), mode='side', L=(0, 0, 0, 1, 0.62), R=(1, 0, 0, 1, 0.62), lh=True, rh=False),
        dict(objs=('Testa bimbo',), mode='head', sheet='bimbo', f=0, p=1, b=2, left=True),
        dict(objs=('Busto bimbo',), mode='fb', sheet='bimbo', f=3, b=4),
        dict(objs=('Braccio bimbo',), mode='limb', sheet='bimbo', box=10)]),
    'papera': ('papera', ('Occhio',), [
        dict(objs=('Testa', 'Becco'), mode='head', f=0, p=1, b=2, left=False),
        dict(objs=('Corpo', 'Coda'), mode='topbot', top=(3, 0.1, 0, 1, 1), bot=(4, 0.1, 0, 1, 1), dir='L'),
        dict(objs=('Ala',), mode='side', L=5, R=6, lh=False, rh=True, stretch=True)]),
    'forma': ('forma', ('Marchio',), [
        dict(objs=('Forma',), mode='wrap', box=5, axis=Y),
        dict(objs=('Faccia0', 'Faccia-'), mode='disc', pos=0, neg=2, axis=Y, stretch=True)]),
    'mucca': ('mucca', ('Occhio', 'Macchia', 'Piaga'), [
        dict(objs=('Testa', 'Muso'), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Corpo',), mode='side', L=(3, 0, 0, 1, 0.66), R=(4, 0, 0, 1, 0.66), lh=True, rh=False),
        dict(objs=('Mammella',), mode='planar', box=13, right=Y, up=X, stretch=True),
        dict(objs=('Zampa',), mode='limb', box=[H(5), K(5), 6, 7]),
        dict(objs=('Coda',), mode='limb', box=8)]),
    'medusa': ('medusa', ('Occhio',), [
        dict(objs=('Campana',), mode='dome', top=0, side=1, bot=2, glow=0.5),
        dict(objs=('Tentacolo',), mode='limb', box=[3, 4, 5, 6, 7, 8, 9], glow=0.4)]),
    'porcellino': ('porcellino', ('Occhio',), [
        dict(objs=('Testa', 'Grugno', 'Orecchio'), mode='head', f=0, p=1, b=2, left=True),
        dict(objs=('Corpo',), mode='side', L=(4, 0, 0, 1, 0.68), R=(4, 0, 0, 1, 0.68), lh=True, rh=True),
        dict(objs=('Zampa',), mode='limb', box=[7, 8, 9, 10])]),
    'faldone': ('scartoffia_faldone', ('Etichetta', 'Anello'), [
        dict(objs=('Faldone',), mode='cube', faces={'-y': 0, '+y': 0, 'x': 1, 'z': 1}, stretch=True),
        dict(objs=('Foglio',), mode='planar', box=3, right=X, up=Z, stretch=True)]),
    'scartoffia': ('scartoffia_faldone', ('Riga', 'Timbro'), [
        dict(objs=('Foglio',), mode='cube', faces={'-y': 3, '+y': 4, 'x': 3, 'z': 3}, stretch=True)]),
}


def texture(key):
    """Tavola della creatura sulle sue parti (posa di riposo)."""
    import atlas
    for e in U.PIV.values():
        e.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    if key == 'ciclista':
        atlas.apply('ciclista', U.COLL)
        return
    if key == 'cane':
        texture_cane()
        return
    if key not in TEX:
        return
    sheet, drop, rules = TEX[key]
    if not os.path.exists(os.path.join(atlas.SRC, 'pronte', sheet + '.png')):
        return
    ns = dict(X=atlas.X, Y=atlas.Y, Z=atlas.Z)
    atlas.apply_rules(sheet, U.COLL, rules, drop=drop)


def run(keys, preview=False, glb=False):
    out = {}
    for key in keys:
        fn, style = BUILDERS[key]
        U.clear()
        co = U.stage()
        pivot('Radice')
        if key == 'ciclista':
            U.PIV.clear()
            for ob in list(U.COLL.objects):
                bpy.data.objects.remove(ob)
        fn()
        if glb:
            import glb_export as GX
            texture(key)
            GX.bake_anims(list(U.PIV.values()), ANIMS, lambda a, i, n: pose(style, a, i, n))
            pose(style, 'move', 0, 8)
            out[key] = GX.export(key, U.COLL, ANIMS, {'kind': 'creature', 'style': style})
            continue
        scn = bpy.context.scene
        if preview:
            pose(style, 'move', 1, 8)
            r = scn.render
            r.resolution_x = r.resolution_y = 500; r.film_transparent = False; co.data.ortho_scale = 2.4
            r.filepath = os.path.join(U.ART, 'anteprime', key + '.png')
            bpy.ops.render.render(write_still=True)
            r.resolution_x = r.resolution_y = U.PX; r.film_transparent = True; co.data.ortho_scale = U.ORTHO
        else:
            for anim, n in ANIMS.items():
                for i in range(n):
                    pose(style, anim, i, n)
                    bpy.context.view_layer.update()
                    scn.render.filepath = os.path.join(U.OUT, key, f'{anim}_{i}.png')
                    bpy.ops.render.render(write_still=True)
            feet = world_to_camera_view(scn, co, Vector((0, 0, 0)))
            meta = {'feet': [round(feet.x * U.PX, 1), round((1 - feet.y) * U.PX, 1)], 'ppm': round(U.PX / U.ORTHO, 2), 'anims': ANIMS}
            json.dump(meta, open(os.path.join(U.OUT, key, 'meta.json'), 'w'))
        out[key] = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in U.COLL.objects if o.type == 'MESH')
    if glb:
        import glb_export as GX
        GX.write_index()
    return {'ok': True, 'tris': out}


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    keys = [a for a in argv if not a.startswith('--')] or list(BUILDERS)
    print('@@JSON@@' + json.dumps(run(keys, preview='--preview' in argv, glb='--glb' in argv)))
