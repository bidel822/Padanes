"""Esportazione GLB dei modelli di Padanes per la versione Godot.

Usato da umanoidi.py, creature.py, boss.py e props.py con l'opzione --glb:
  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/umanoidi.py -- --glb [chiavi...]
Ogni modello finisce in godot/assets/modelli/<chiave>.glb con:
  - i perni (empty) come nodi, le parti rigide come mesh figlie;
  - ogni animazione (idle, run, walk, ...) cotta dai fotogrammi di posa in una traccia NLA,
    che il glTF esporta come animazione con lo stesso nome (FPP fotogrammi Blender per posa);
  - materiali semplificati per il glTF: texture colore x tinta, rugosità, normal map, 256 px.
Un indice godot/assets/modelli/index.json raccoglie animazioni, pose e strati per chiave.
"""
import bpy, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
DST = os.path.normpath(os.path.join(HERE, '..', 'godot', 'assets', 'modelli'))
FPP = 4          # fotogrammi Blender tra una posa e la successiva
TEX_PX = 256
_resized = set()


# ------------------------------------------------------------------ materiali
def _upstream(node, sock_name):
    s = node.inputs.get(sock_name)
    return s.links[0].from_node if s is not None and s.is_linked else None


def _walk(node, seen=None):
    """Tutti i nodi a monte di node."""
    seen = seen if seen is not None else set()
    for s in node.inputs:
        for l in s.links:
            n = l.from_node
            if n.name not in seen:
                seen.add(n.name)
                yield n
                yield from _walk(n, seen)


def _img_role(n):
    p = (n.image.filepath if n.image else '').lower().replace('\\', '/')
    stem = os.path.splitext(os.path.basename(p))[0]
    return stem


def _shrink(img):
    if img is None:
        return
    if img.size[0] > TEX_PX:
        img.scale(TEX_PX, TEX_PX)


def simplify_material(m):
    """Riscrive la rete del materiale in una forma che l'esportatore glTF capisce per intero."""
    if m is None:
        return
    if m.get('_atlas'):
        return  # tavole texture degli zombi: restano a piena risoluzione
    nt = m.node_tree
    if m.get('_glb'):
        for n in nt.nodes:
            if n.type == 'TEX_IMAGE':
                _shrink(n.image)
        return
    m['_glb'] = True
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return
    L = nt.links
    base_in = bsdf.inputs['Base Color']
    imgs = [n for n in _walk(bsdf) if n.type == 'TEX_IMAGE' and n.image]
    col = next((n for n in imgs if _img_role(n) == 'color'), None)
    rough = next((n for n in imgs if _img_role(n) == 'roughness'), None)
    # tinta: il nodo Mix MULTIPLY con B costante sulla catena del colore
    tint = (1.0, 1.0, 1.0)
    if base_in.is_linked:
        for n in _walk(bsdf):
            if n.type == 'MIX' and n.blend_type == 'MULTIPLY' and not n.inputs['B'].is_linked and n.data_type == 'RGBA':
                t = n.inputs['B'].default_value
                tint = (tint[0] * t[0], tint[1] * t[1], tint[2] * t[2])
            elif n.type == 'TEX_CHECKER':
                a, b = n.inputs['Color1'].default_value, n.inputs['Color2'].default_value
                tint = tuple((a[i] + b[i]) / 2 for i in range(3))
    mapping = next((n for n in _walk(bsdf) if n.type == 'MAPPING'), None)
    for l in list(base_in.links):
        L.remove(l)
    if col is not None:
        _shrink(col.image)
        # glTF: colore = texture x fattore; i valori di tinta > 1 si conservano schiarendo il fattore
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
        mx.inputs['Factor'].default_value = 1.0
        mx.inputs['B'].default_value = (*(min(1.0, c * 0.92) for c in tint), 1.0)
        L.new(col.outputs['Color'], mx.inputs['A']); L.new(mx.outputs['Result'], base_in)
        if mapping is not None and not col.inputs['Vector'].is_linked:
            L.new(mapping.outputs['Vector'], col.inputs['Vector'])
    elif tint != (1.0, 1.0, 1.0):
        base_in.default_value = (*tint, 1.0)
    if rough is not None:
        _shrink(rough.image)
        ri = bsdf.inputs['Roughness']
        for l in list(ri.links):
            L.remove(l)
        L.new(rough.outputs['Color'], ri)
    nrm = _upstream(bsdf, 'Normal')
    if nrm is not None and nrm.type == 'NORMAL_MAP':
        ni = _upstream(nrm, 'Color')
        if ni is not None and ni.type == 'TEX_IMAGE':
            _shrink(ni.image)
    elif nrm is not None:
        for l in list(bsdf.inputs['Normal'].links):
            L.remove(l)
    # niente subsurface nel glTF di base: un po' di rugosità in più al suo posto
    if 'Subsurface Weight' in bsdf.inputs:
        bsdf.inputs['Subsurface Weight'].default_value = 0.0


# ------------------------------------------------------------------ animazioni
CYCLIC = {'idle', 'walk', 'run', 'move', 'spin', 'down'}


def _fcurves(act):
    out = []
    for layer in getattr(act, 'layers', []):
        for strip in layer.strips:
            for cb in getattr(strip, 'channelbags', []):
                out.extend(cb.fcurves)
    if not out and hasattr(act, 'fcurves'):
        out = list(act.fcurves)
    return out


def bake_anims(pivots, anims, pose_fn):
    """pivots: lista di oggetti empty; anims: {nome: n_pose}; pose_fn(nome, i, n) mette in posa.
    Ogni animazione diventa una traccia NLA col proprio nome su ogni perno (l'esportatore le unisce)."""
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'BEZIER'
    bpy.context.preferences.edit.keyframe_new_handle_type = 'AUTO'
    scn = bpy.context.scene
    for name, n in anims.items():
        # i cicli (camminata, corsa, attesa...) tornano alla prima posa; le azioni (carica, colpo,
        # scatto) finiscono sull'ultima e l� restano
        frames = [(i, 1 + i * FPP) for i in range(n)]
        if name in CYCLIC:
            # i cicli si cuociono fotogramma per fotogramma (fase continua) con interpolazione lineare:
            # le maniglie di Bézier ai capi del ciclo farebbero rallentare il passo a ogni giro
            frames = [(f / FPP, 1 + f) for f in range(n * FPP + 1)]
        for i, f in frames:
            pose_fn(name, i, n)
            bpy.context.view_layer.update()
            for ob in pivots:
                ob.keyframe_insert('location', frame=f)
                ob.keyframe_insert('rotation_euler', frame=f)
        for ob in pivots:
            ad = ob.animation_data
            act = ad.action
            act.name = f'{name}|{ob.name}'
            if name in CYCLIC:
                for fc in _fcurves(act):
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR'
            tr = ad.nla_tracks.new(); tr.name = name
            st = tr.strips.new(name, 1, act)
            try:
                st.action_slot = ad.action_slot
            except (AttributeError, TypeError):
                pass
            ad.action = None
    scn.frame_start = 1
    scn.frame_end = 1 + max(anims.values()) * FPP


# ------------------------------------------------------------------ esportazione
_INDEX = {}


def fix_first_samples(path):
    """L'esportatore glTF (modo NLA_TRACKS) scrive nel primo campione di ogni traccia la posa rimasta
    dall'animazione precedente: un sobbalzo a ogni giro del ciclo. Qui lo si sostituisce: nei cicli con
    l'ultimo campione (che è la stessa posa d'inizio), nelle azioni col secondo."""
    import struct
    with open(path, 'rb') as f:
        data = bytearray(f.read())
    jl = struct.unpack_from('<I', data, 12)[0]
    J = json.loads(bytes(data[20:20 + jl]))
    bin0 = 20 + jl + 8
    comps = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
    done = set()
    for an in J.get('animations', []):
        cyc = an.get('name') in CYCLIC
        for smp in an['samplers']:
            ai = smp['output']
            if ai in done:
                continue
            done.add(ai)
            acc = J['accessors'][ai]
            if acc.get('componentType') != 5126 or acc['count'] < 3:
                continue
            bv = J['bufferViews'][acc['bufferView']]
            n = comps[acc['type']]
            stride = bv.get('byteStride', 4 * n)
            off = bin0 + bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
            src = off + stride * ((acc['count'] - 1) if cyc else 1)
            data[off:off + 4 * n] = data[src:src + 4 * n]
    with open(path, 'wb') as f:
        f.write(bytes(data))


def export(key, coll, anims=None, extra=None):
    os.makedirs(DST, exist_ok=True)
    # testi e curve non passano nel glTF: diventano mesh con lo stesso genitore e la stessa posizione
    dg = bpy.context.evaluated_depsgraph_get()
    for o in [o for o in coll.all_objects if o.type in ('FONT', 'CURVE')]:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        n = bpy.data.objects.new(o.name + '_m', me)
        coll.objects.link(n)
        n.parent = o.parent; n.matrix_parent_inverse = o.matrix_parent_inverse.copy()
        n.location, n.rotation_euler, n.scale = o.location.copy(), o.rotation_euler.copy(), o.scale.copy()
        bpy.data.objects.remove(o)
    objs = list(coll.all_objects)
    for o in objs:
        if o.type == 'MESH':
            for m in o.data.materials:
                simplify_material(m)
    for o in bpy.context.view_layer.objects:
        o.select_set(o in objs)
    path = os.path.join(DST, key + '.glb')
    kw = dict(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
              export_cameras=False, export_lights=False, export_image_format='WEBP', export_animations=bool(anims))
    if anims:
        kw.update(export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_frame_step=1, export_frame_range=True, export_anim_slide_to_zero=True,
                  export_optimize_animation_size=True)
    with bpy.context.temp_override(selected_objects=objs, active_object=objs[0]):
        bpy.ops.export_scene.gltf(**kw)
    if anims:
        fix_first_samples(path)
    info = {'anims': {k: v for k, v in (anims or {}).items()}, 'fpp': FPP}
    # ingombro in metri (assi di Blender: x avanti/destra, y nord, z su) per adattare le collisioni
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ v.co for o in objs if o.type == 'MESH' for v in o.data.vertices]
    if pts:
        info['bbox'] = [round(min(p.x for p in pts), 3), round(min(p.y for p in pts), 3), round(min(p.z for p in pts), 3),
                        round(max(p.x for p in pts), 3), round(max(p.y for p in pts), 3), round(max(p.z for p in pts), 3)]
    if extra:
        info.update(extra)
    _INDEX[key] = info
    return os.path.getsize(path)


def write_index():
    p = os.path.join(DST, 'index.json')
    data = {}
    if os.path.exists(p):
        with open(p) as f:
            data = json.load(f)
    data.update(_INDEX)
    with open(p, 'w') as f:
        json.dump(data, f, indent=1, sort_keys=True)
    _INDEX.clear()
