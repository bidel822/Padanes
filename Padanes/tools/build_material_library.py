"""Crea art/padanes_materials.blend: un materiale PBR per ogni cartella in art/textures,
segnato come asset (trascinabile dall'Asset Browser di Blender).

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/build_material_library.py
"""
import json, os
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.normpath(os.path.join(HERE, '..', 'art'))
TEX = os.path.join(ART, 'textures')
OUT = os.path.join(ART, 'padanes_materials.blend')


def pretty(folder):
    src, _, name = folder.partition('_')
    return name.replace('_', ' ').title(), src


def find(d, stem):
    for ext in ('.jpg', '.png'):
        p = os.path.join(d, stem + ext)
        if os.path.exists(p):
            return p


def build(folder):
    d = os.path.join(TEX, folder)
    name, src = pretty(folder)
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    L = nt.links
    coord = nt.nodes.new('ShaderNodeTexCoord'); coord.location = (-1300, 0)
    mapn = nt.nodes.new('ShaderNodeMapping'); mapn.location = (-1100, 0)
    L.new(coord.outputs['UV'], mapn.inputs['Vector'])

    def img(stem, y, non_color=True):
        p = find(d, stem)
        if not p:
            return None
        n = nt.nodes.new('ShaderNodeTexImage'); n.location = (-800, y)
        n.image = bpy.data.images.load(p, check_existing=True)
        n.image.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        n.label = stem
        L.new(mapn.outputs['Vector'], n.inputs['Vector'])
        return n

    col = img('color', 400, non_color=False)
    ao = img('ao', 120)
    if col and ao:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
        mix.location = (-450, 300); mix.inputs['Factor'].default_value = 0.8
        L.new(col.outputs['Color'], mix.inputs['A']); L.new(ao.outputs['Color'], mix.inputs['B'])
        L.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    elif col:
        L.new(col.outputs['Color'], bsdf.inputs['Base Color'])
    r = img('roughness', -160)
    if r:
        L.new(r.outputs['Color'], bsdf.inputs['Roughness'])
    m = img('metalness', -440)
    if m:
        L.new(m.outputs['Color'], bsdf.inputs['Metallic'])
    nrm = img('normal', -720)
    if nrm:
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.location = (-450, -720)
        L.new(nrm.outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], bsdf.inputs['Normal'])
    h = img('height', -1000)
    if h:
        disp = nt.nodes.new('ShaderNodeDisplacement'); disp.location = (-100, -1000)
        disp.inputs['Scale'].default_value = 0.02
        L.new(h.outputs['Color'], disp.inputs['Height'])
        out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
        L.new(disp.outputs['Displacement'], out.inputs['Displacement'])
        try:
            mat.displacement_method = 'BUMP'
        except (AttributeError, TypeError):
            pass

    mat.asset_mark()
    mat.asset_data.description = f'CC0 da {"Poly Haven" if src == "polyhaven" else "ambientCG"} ({folder})'
    mat.asset_data.tags.new(src)
    # anteprima dall'immagine colore (funziona anche senza interfaccia)
    if col:
        im = col.image
        s = 128
        w, hgt = im.size
        px = list(im.pixels[:]) if w * hgt <= 1024 * 1024 * 4 else []
        if px:
            prev = mat.preview_ensure()
            prev.image_size = (s, s)
            buf = []
            for y in range(s):
                sy = int(y * hgt / s)
                for x in range(s):
                    i = (sy * w + int(x * w / s)) * 4
                    buf += px[i:i + 3] + [1.0]
            prev.image_pixels_float = buf
    return {'material': mat.name, 'maps': sorted(os.listdir(d))}


def run():
    done = [build(f) for f in sorted(os.listdir(TEX)) if os.path.isdir(os.path.join(TEX, f))]
    # tieni solo i materiali (via la scena di default)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=OUT)
    return {'ok': True, 'file': OUT, 'size': os.path.getsize(OUT), 'materials': done}


if __name__ == '__main__':
    print('@@JSON@@' + json.dumps(run()))
