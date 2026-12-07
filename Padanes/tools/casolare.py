"""Casolare padano: abitazione a due piani + fienile con archi in mattoni, tetti a coppi, pozzo, aia.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/casolare.py -- --render
Scrive art/casolare.blend (e art/casolare_render.png con --render). Unità: metri.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.normpath(os.path.join(HERE, '..', 'art'))
TEX = os.path.join(ART, 'textures')
P = math.radians(25)  # pendenza dei tetti

# ------------------------------------------------------------------ materiali
def img_node(nt, folder, stem, y, mapping, srgb=False):
    for ext in ('.jpg', '.png'):
        p = os.path.join(TEX, folder, stem + ext)
        if os.path.exists(p):
            n = nt.nodes.new('ShaderNodeTexImage'); n.location = (-700, y)
            n.image = bpy.data.images.load(p, check_existing=True)
            n.image.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'
            nt.links.new(mapping.outputs['Vector'], n.inputs['Vector'])
            return n


def pbr(nt, folder, tile, y0=0, tint=None, rot=0.0, rough_mul=1.0):
    """Sotto-rete PBR da una cartella di texture; restituisce il nodo Principled."""
    L = nt.links
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.location = (-1200, y0)
    mp = nt.nodes.new('ShaderNodeMapping'); mp.location = (-1000, y0)
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1)
    mp.inputs['Rotation'].default_value = (0, 0, rot)
    L.new(uv.outputs['UV'], mp.inputs['Vector'])
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (-200, y0)
    col = img_node(nt, folder, 'color', y0 + 300, mp, srgb=True)
    ao = img_node(nt, folder, 'ao', y0 + 50, mp)
    c = col.outputs['Color'] if col else None
    if col and ao:
        m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'
        m.inputs['Factor'].default_value = 0.85; m.location = (-450, y0 + 250)
        L.new(c, m.inputs['A']); L.new(ao.outputs['Color'], m.inputs['B']); c = m.outputs['Result']
    if c is not None and tint:
        m = nt.nodes.new('ShaderNodeMix'); m.data_type = 'RGBA'; m.blend_type = 'MULTIPLY'
        m.inputs['Factor'].default_value = 1.0; m.location = (-320, y0 + 250)
        m.inputs['B'].default_value = (*tint, 1)
        L.new(c, m.inputs['A']); c = m.outputs['Result']
    if c is not None:
        L.new(c, b.inputs['Base Color'])
    r = img_node(nt, folder, 'roughness', y0 - 200, mp)
    if r:
        if rough_mul != 1.0:
            mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul
            L.new(r.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], b.inputs['Roughness'])
        else:
            L.new(r.outputs['Color'], b.inputs['Roughness'])
    n = img_node(nt, folder, 'normal', y0 - 450, mp)
    if n:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-400, y0 - 450)
        L.new(n.outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], b.inputs['Normal'])
    return b


def new_mat(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            nt.nodes.remove(n)
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    out.location = (500, 0)
    return m, nt, out


def mat_simple(name, folder, tile, **kw):
    m, nt, out = new_mat(name)
    b = pbr(nt, folder, tile, **kw)
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m


def mat_intonaco():
    """Intonaco ocra scrostato: lascia vedere i mattoni a chiazze e nello zoccolo in basso."""
    m, nt, out = new_mat('Intonaco scrostato')
    L = nt.links
    plaster = pbr(nt, 'polyhaven_painted_plaster_wall', 2.0, y0=900, tint=(1.0, 0.80, 0.55))
    brick = pbr(nt, 'polyhaven_red_brick', 1.4, y0=-900)
    geo = nt.nodes.new('ShaderNodeNewGeometry'); geo.location = (-1400, -2000)
    noise = nt.nodes.new('ShaderNodeTexNoise'); noise.location = (-1100, -2000)
    noise.inputs['Scale'].default_value = 0.55; noise.inputs['Detail'].default_value = 8
    noise.inputs['Roughness'].default_value = 0.65
    L.new(geo.outputs['Position'], noise.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.location = (-900, -2000)
    ramp.color_ramp.elements[0].position = 0.56; ramp.color_ramp.elements[1].position = 0.59
    L.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-1100, -2300)
    L.new(geo.outputs['Position'], sep.inputs['Vector'])
    lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 0.55
    lt.location = (-900, -2300)
    L.new(sep.outputs['Z'], lt.inputs[0])
    mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.location = (-600, -2100)
    L.new(ramp.outputs['Color'], mx.inputs[0]); L.new(lt.outputs[0], mx.inputs[1])
    mix = nt.nodes.new('ShaderNodeMixShader'); mix.location = (200, 0)
    L.new(mx.outputs[0], mix.inputs['Fac'])
    L.new(plaster.outputs['BSDF'], mix.inputs[1]); L.new(brick.outputs['BSDF'], mix.inputs[2])
    L.new(mix.outputs['Shader'], out.inputs['Surface'])
    return m


def mat_vetro():
    m, nt, out = new_mat('Vetro scuro')
    b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (0.01, 0.012, 0.015, 1)
    b.inputs['Roughness'].default_value = 0.3
    nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
    return m


def materials():
    return {
        'intonaco': mat_intonaco(),
        'mattoni': mat_simple('Mattoni', 'polyhaven_red_brick', 1.4),
        'coppi': mat_simple('Coppi vecchi', 'ambientcg_RoofingTiles014B', 2.9),
        'coppi_muschio': mat_simple('Coppi fienile', 'ambientcg_RoofingTiles014A', 2.9, tint=(0.92, 0.95, 0.80)),
        'legno': mat_simple('Legno porta', 'polyhaven_weathered_brown_planks', 1.8, rot=math.pi / 2),
        'persiane': mat_simple('Persiane verdi', 'polyhaven_weathered_brown_planks', 1.2,
                               rot=math.pi / 2, tint=(0.35, 0.62, 0.40)),
        'travi': mat_simple('Travi', 'polyhaven_weathered_brown_planks', 1.8),
        'pietra': mat_simple('Pietra davanzali', 'polyhaven_concrete_floor_worn_001', 3.0),
        'vetro': mat_vetro(),
        'terra': mat_simple('Terreno', 'polyhaven_forrest_ground_01', 2.0),
        'aia': mat_simple('Aia', 'ambientcg_Ground110', 2.1),
    }


# ------------------------------------------------------------------ geometria
COLL = None


def link(ob):
    COLL.objects.link(ob)
    return ob


def box_uv(me):
    """Proiezione cubica in metri (coordinate locali): le texture restano in scala reale."""
    bm = bmesh.new(); bm.from_mesh(me)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 0:
                l[uvl].uv = (co.y * (1 if n.x > 0 else -1), co.z)
            elif ax == 1:
                l[uvl].uv = (co.x * (-1 if n.y > 0 else 1), co.z)
            else:
                l[uvl].uv = (co.x, co.y)
    bm.to_mesh(me); bm.free()


def from_bm(name, bm, mat, mats=None, uv=True, loc=None, rot=None):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume(signed=True) < 0:  # parti specchiate: normali verso l'esterno
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if uv:
        box_uv(me)
    for m in (mats or [mat]):
        if m is not None:
            me.materials.append(m)
    ob = link(bpy.data.objects.new(name, me))
    if rot is not None or loc is not None:
        M = Matrix.Translation(Vector(loc or (0, 0, 0)))
        if rot is not None:
            M = M @ rot
        me.transform(M)  # trasformazione applicata alla mesh (scala/rotazione = 1)
        me.update()
    return ob


def box(name, lo, hi, mat, **kw):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((lo[0] + hi[0]) / 2 + v.co.x * (hi[0] - lo[0]),
                       (lo[1] + hi[1]) / 2 + v.co.y * (hi[1] - lo[1]),
                       (lo[2] + hi[2]) / 2 + v.co.z * (hi[2] - lo[2])))
    return from_bm(name, bm, mat, **kw)


def cyl(name, r, h, mat, segs=24, axis='Z', loc=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r2 if r2 is not None else r, depth=h)
    rot = {'Z': Matrix.Identity(4), 'X': Matrix.Rotation(math.pi / 2, 4, 'Y'), 'Y': Matrix.Rotation(math.pi / 2, 4, 'X')}[axis]
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    return from_bm(name, bm, mat, loc=loc)


def prism(name, x0, x1, d, eave, ridge, mat, mats=None, z0=0.0):
    """Corpo di fabbrica con timpani: profilo (rettangolo + triangolo) estruso lungo X."""
    bm = bmesh.new()
    prof = [(-d, z0), (d, z0), (d, eave), (0, ridge), (-d, eave)]
    vs = [bm.verts.new((x0, y, z)) for y, z in prof]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]:
        v.co.x = x1
    return from_bm(name, bm, mat, mats=mats, uv=False)


def boolean(target, cutters, op='DIFFERENCE'):
    """Applica booleane esatte senza operatori (adatto al background)."""
    for c in cutters:
        md = target.modifiers.new('cut', 'BOOLEAN'); md.operation = op; md.solver = 'EXACT'; md.object = c
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(target.evaluated_get(dg))
    old = target.data
    target.modifiers.clear(); target.data = me
    bpy.data.meshes.remove(old)
    for i in reversed(range(len(me.materials))):
        if me.materials[i] is None:
            me.materials.pop(index=i)
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bm.to_mesh(me); bm.free()
    for c in cutters:
        bpy.data.meshes.remove(c.data)


def roof(name, x0, x1, d, eave, mat, oh=0.6, oh_x=(0.5, 0.5), t=0.18):
    """Due falde a coppi + colmo. Sotto-falda alla quota della linea di gronda del muro."""
    L = (d + oh) / math.cos(P)
    zr = eave + d * math.tan(P)
    parts = []
    for s in (1, -1):
        lo = (x0 - oh_x[0], 0 if s > 0 else -L, 0)
        hi = (x1 + oh_x[1], L if s > 0 else 0, t)
        ob = box(f'{name} falda', lo, hi, mat, rot=Matrix.Rotation(-s * P, 4, 'X'), loc=(0, 0, zr))
        parts.append(ob)
    cap = cyl(f'{name} colmo', 0.16, (x1 + oh_x[1]) - (x0 - oh_x[0]) - 0.07, mat, segs=12, axis='X',
              loc=((x0 - oh_x[0] + x1 + oh_x[1]) / 2 + 0.013, 0, zr + t / math.cos(P) - 0.02))
    box_uv(cap.data)
    parts.append(cap)
    return parts, zr


def window_cutters(spec):
    """spec: lista (lato, centro, base, larghezza, altezza). Restituisce i volumi da sottrarre."""
    cs = []
    for side, c, z0, w, h in spec:
        if side == 'front':
            lo, hi = (c - w / 2, -4.6, z0), (c + w / 2, -3.78, z0 + h)
        elif side == 'back':
            lo, hi = (c - w / 2, 3.78, z0), (c + w / 2, 4.6, z0 + h)
        else:  # timpano ovest (x = -6)
            lo, hi = (-6.6, c - w / 2, z0), (-5.78, c + w / 2, z0 + h)
        ob = box('cutter', lo, hi, None, uv=False)
        cs.append(ob)
    return cs


def classify_recesses(ob, spec, idx_glass, idx_door):
    """Fondo delle nicchie: vetro per le finestre, legno per la porta."""
    me = ob.data
    for p in me.polygons:
        c, n = p.center, p.normal
        for side, cc, z0, w, h in spec:
            if not (z0 - 0.01 < c.z < z0 + h + 0.01):
                continue
            if side == 'front':
                hit = n.y < -0.9 and abs(c.y + 3.78) < 0.01 and abs(c.x - cc) < w / 2
            elif side == 'back':
                hit = n.y > 0.9 and abs(c.y - 3.78) < 0.01 and abs(c.x - cc) < w / 2
            else:
                hit = n.x < -0.9 and abs(c.x + 5.78) < 0.01 and abs(c.y - cc) < w / 2
            if hit:
                p.material_index = idx_door if h > 2.0 else idx_glass


def window_dressing(spec, M):
    """Davanzali in pietra, croce del telaio e persiane verdi aperte."""
    out = []
    for i, (side, c, z0, w, h) in enumerate(spec):
        door = h > 2.0
        # sistema locale: u lungo il muro, n verso l'esterno
        if side == 'front':
            T = lambda u, nn, z: (c + u, -3.95 - nn, z)  # noqa: E731  (muro a y=-4)
        elif side == 'back':
            T = lambda u, nn, z: (c - u, 3.95 + nn, z)  # noqa: E731
        else:
            T = lambda u, nn, z: (-5.95 - nn, c - u, z)  # noqa: E731

        def lbox(name, u0, u1, n0, n1, z_0, z_1, mat):
            a, b = T(u0, n0, z_0), T(u1, n1, z_1)
            return box(name, tuple(map(min, a, b)), tuple(map(max, a, b)), mat)

        if not door:
            out.append(lbox(f'davanzale {i}', -w / 2 - 0.1, w / 2 + 0.1, -0.15, 0.1, z0 - 0.08, z0 + 0.025, M['pietra']))
            # telaio a croce (affonda nel fondo della nicchia)
            out.append(lbox(f'telaio v {i}', -0.03, 0.03, -0.25, -0.12, z0 - 0.02, z0 + h + 0.02, M['travi']))
            out.append(lbox(f'telaio o {i}', -w / 2 - 0.02, w / 2 + 0.02, -0.25, -0.12, z0 + h * 0.62, z0 + h * 0.62 + 0.06, M['travi']))
        # architrave in mattoni sopra l'apertura
        out.append(lbox(f'architrave {i}', -w / 2 - 0.12, w / 2 + 0.12, -0.10, 0.03, z0 + h - 0.025, z0 + h + 0.18, M['mattoni']))
        # persiane: due ante aperte, incernierate ai lati, 12° staccate dal muro
        if not door:
            for s in (-1, 1):
                bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
                lw = w / 2
                for v in bm.verts:  # anta in coordinate locali (u verso l'esterno dal cardine)
                    v.co = Vector(((v.co.x + 0.5) * lw * s, (v.co.y) * 0.04, z0 + (v.co.z + 0.5) * h))
                ang = math.radians(12) * s
                R = Matrix.Rotation(-ang, 4, 'Z')
                bmesh.ops.transform(bm, matrix=R, verts=bm.verts)
                hinge = Vector(T(s * (w / 2 + 0.02), 0.0, 0))
                base = {'front': Matrix.Identity(4), 'back': Matrix.Rotation(math.pi, 4, 'Z'),
                        'west': Matrix.Rotation(-math.pi / 2, 4, 'Z')}[side]
                for v in bm.verts:
                    v.co = (base @ Vector((v.co.x, v.co.y - 0.04, v.co.z))) + Vector((hinge.x, hinge.y, 0))
                ob = from_bm(f'persiana {i}{"sd"[s > 0]}', bm, M['persiane'])
                out.append(ob)
    return out


def build():
    global COLL
    scn = bpy.context.scene
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    COLL = bpy.data.collections.new('Casolare'); scn.collection.children.link(COLL)
    M = materials()

    # --- abitazione: 12 x 8 m, gronda a 6.6 m
    E = 6.6; d = 4.0
    house = prism('Casa', -6, 6, d, E + 0.08, E + d * math.tan(P) + 0.08, None,
                  mats=[M['intonaco'], M['vetro'], M['legno']], z0=-0.08)
    spec = [('front', -1.0, 0.06, 1.3, 2.45)]
    spec += [('front', x, 0.95, 1.0, 1.45) for x in (-4.2, 2.0, 4.3)]
    spec += [('front', x, 4.0, 1.0, 1.4) for x in (-4.2, -1.0, 2.0, 4.3)]
    spec += [('back', x, 0.95, 0.9, 1.3) for x in (-3.5, 3.0)]
    spec += [('back', x, 4.0, 0.9, 1.3) for x in (-3.5, 0.0, 3.0)]
    spec += [('west', y, 4.0, 0.9, 1.3) for y in (-1.6, 1.6)] + [('west', 0.0, 0.95, 0.9, 1.3)]
    boolean(house, window_cutters(spec))
    classify_recesses(house, spec, 1, 2)
    box_uv(house.data)
    deco = window_dressing(spec, M)
    # cornice di gronda in mattoni e zoccolo
    roofs, zr = roof('Tetto casa', -6, 6, d, E, M['coppi'])
    chim = box('Camino', (-3.4, 1.2, 6.5), (-2.6, 2.0, zr + 1.3), M['mattoni'])
    chim_cap = box('Cappello camino', (-3.6, 1.0, zr + 1.27), (-2.4, 2.2, zr + 1.42), M['pietra'])

    # --- fienile: 9 x 8 m, gronda 6.0 m, tre archi sul fronte, cavo dentro
    EB = 6.0
    db = d - 0.03
    barn = prism('Fienile', 5.8, 15.0, db, EB + 0.08, EB + db * math.tan(P) + 0.08, M['mattoni'], z0=-0.04)
    cut = [box('cutter', (6.45, -3.55, -1), (14.55, 3.55, 5.4), None, uv=False)]
    w, r = 2.3, 1.15
    for cx in (7.675, 10.5, 13.325):
        cut.append(box('cutter', (cx - r, -4.6, -1), (cx + r, -3.4, 3.0), None, uv=False))
        cut.append(cyl('cutter', r, 1.2, None, segs=32, axis='Y', loc=(cx, -4.0, 3.0)))
        cut.append(box('cutter', (cx - 0.55, -4.6, 4.6), (cx + 0.55, -3.4, 5.5), None, uv=False))  # finestre del fieno
    cut.append(box('cutter', (14.4, -1.3, -1), (15.6, 1.3, 2.8), None, uv=False))  # portone est
    cut.append(cyl('cutter', 1.3, 1.2, None, segs=32, axis='X', loc=(15.0, 0, 2.8)))
    boolean(barn, cut)
    box_uv(barn.data)
    box('Pavimento fienile', (6.3, -3.75, -0.1), (14.7, 3.75, 0.02), M['aia'])
    loft = box('Soppalco', (6.3, -3.7, 4.3), (14.7, 3.7, 4.42), M['travi'])
    barn_roof, _ = roof('Tetto fienile', 5.8, 15.0, db, EB, M['coppi_muschio'], oh_x=(-0.05, 0.6))

    # --- pozzo
    well = cyl('Pozzo', 0.75, 0.95, M['mattoni'], segs=28, loc=(-9.5, -9.0, 0.425))
    boolean(well, [cyl('cutter', 0.55, 1.2, None, segs=28, loc=(-9.5, -9.0, 0.65))])
    box_uv(well.data)
    posts = [box(f'Pozzo palo {s}', (-9.5 + s * 0.7 - 0.07, -9.07, -0.09), (-9.5 + s * 0.7 + 0.07, -8.93, 2.2), M['travi']) for s in (-1, 1)]
    beam = cyl('Pozzo rullo', 0.08, 1.6, M['travi'], segs=12, axis='X', loc=(-9.5, -9.0, 1.9))
    box_uv(beam.data)

    # --- terreno e aia
    ground = box('Terreno', (-4000, -4000, -0.2), (4000, 4000, 0.0), M['terra'])
    aia = box('Aia', (-13, -14, -0.1), (16, -3.9, 0.03), M['aia'])

    return M


# ------------------------------------------------------------------ luce e camera
def stage(res=(1600, 900)):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Cielo'); scn.world = w
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    sky = nt.nodes.new('ShaderNodeTexSky')
    for t in ('NISHITA', 'MULTIPLE_SCATTERING', 'SINGLE_SCATTERING', 'PREETHAM'):
        try:
            sky.sky_type = t; break
        except TypeError:
            continue
    try:
        sky.sun_elevation = math.radians(28); sky.sun_rotation = math.radians(215)
    except AttributeError:
        pass
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.2
    sun = bpy.data.lights.new('Sole', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.9, 0.78)
    so = bpy.data.objects.new('Sole', sun); scn.collection.objects.link(so)
    so.rotation_euler = (math.radians(62), 0, math.radians(-35))
    cam = bpy.data.cameras.new('Camera'); cam.lens = 32
    co = bpy.data.objects.new('Camera', cam); scn.collection.objects.link(co)
    co.location = (-17.0, -27.0, 7.5)
    target = Vector((3.0, 0.0, 3.6))
    co.rotation_euler = (target - co.location).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = co
    scn.render.engine = 'BLENDER_EEVEE'
    scn.render.resolution_x, scn.render.resolution_y = res
    try:
        scn.view_settings.view_transform = 'AgX'
        scn.view_settings.look = 'AgX - Medium High Contrast'
    except TypeError:
        pass
    scn.view_settings.exposure = -0.9


def run(render=False, out=None):
    M = build()
    stage()
    blend = os.path.join(ART, 'casolare.blend')
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile()
    info = {'ok': True, 'blend': blend, 'objects': len(COLL.objects),
            'tris': sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in COLL.objects if o.type == 'MESH')}
    if render:
        p = out or os.path.join(ART, 'casolare_render.png')
        bpy.context.scene.render.filepath = p
        bpy.ops.render.render(write_still=True)
        info['render'] = p
    return info


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    print('@@JSON@@' + json.dumps(run(render='--render' in argv)))
