"""Sprite del casolare per il rifugio del gioco (vista frontale dall'alto di 12°, sera, contorni a china).

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py --blend art/casolare.blend tools/casolare_sprite.py
Scrive img/casolare.webp (sfondo trasparente) e img/casolare.json (punti di aggancio in pixel).
Non salva il .blend.
"""
import bpy, json, math, os, random
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.normpath(os.path.join(HERE, '..', 'img'))
PPM = 80  # pixel per metro nel render (nel gioco si disegna a metà: 40 px/m)
TILT = math.radians(12)


def lit_windows(scn):
    """Accende metà delle finestre con una luce calda."""
    m = bpy.data.materials.new('Finestra accesa')
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (1.0, 0.62, 0.25, 1)
    b.inputs['Emission Color'].default_value = (1.0, 0.62, 0.25, 1)
    b.inputs['Emission Strength'].default_value = 1.6
    casa = bpy.data.objects['Casa']
    casa.data.materials.append(m)
    idx = len(casa.data.materials) - 1
    rnd = random.Random(7)
    groups = {}
    for p in casa.data.polygons:
        if p.material_index == 1:  # vetro
            key = (round(p.center.x, 0), round(p.center.y, 0), round(p.center.z, 0))
            groups.setdefault(key, []).append(p)
    for i, (k, ps) in enumerate(sorted(groups.items())):
        if rnd.random() < 0.55:
            for p in ps:
                p.material_index = idx


def lights(scn):
    for ob in list(bpy.data.objects):
        if ob.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(ob)
    w = scn.world.node_tree
    bg = next(n for n in w.nodes if n.type == 'BACKGROUND')
    for l in list(bg.inputs['Color'].links):
        w.links.remove(l)
    bg.inputs['Color'].default_value = (0.18, 0.2, 0.42, 1)  # cielo serale bluastro
    bg.inputs['Strength'].default_value = 0.6
    sun = bpy.data.lights.new('Tramonto', 'SUN'); sun.energy = 2.2; sun.color = (1.0, 0.62, 0.38)
    so = bpy.data.objects.new('Tramonto', sun); scn.collection.objects.link(so)
    so.rotation_euler = (math.radians(70), 0, math.radians(-50))
    moon = bpy.data.lights.new('Luna', 'SUN'); moon.energy = 0.6; moon.color = (0.55, 0.65, 1.0)
    mo = bpy.data.objects.new('Luna', moon); scn.collection.objects.link(mo)
    mo.rotation_euler = (math.radians(50), 0, math.radians(40))
    # lanterna dentro l'arco centrale del fienile (il portale "PARTI")
    lamp = bpy.data.lights.new('Lanterna', 'POINT'); lamp.energy = 600; lamp.color = (1.0, 0.7, 0.35)
    lamp.shadow_soft_size = 0.3
    lo = bpy.data.objects.new('Lanterna', lamp); scn.collection.objects.link(lo); lo.location = (10.5, -2.2, 3.2)


def camera(scn, x0, x1, z1, depth=8.6):
    cam = bpy.data.cameras.new('Sprite'); cam.type = 'ORTHO'
    co = bpy.data.objects.new('Sprite', cam); scn.collection.objects.link(co)
    co.rotation_euler = (math.pi / 2 - TILT, 0, 0)
    w = x1 - x0
    h = z1 * math.cos(TILT) + depth * math.sin(TILT) + 0.6
    cam.ortho_scale = max(w, h)
    zc = (z1 * math.cos(TILT) - 0.3 + depth * math.sin(TILT)) / 2
    # centro dell'inquadratura sul piano verticale del fronte (y = -4)
    fwd = Vector((0, math.cos(TILT), -math.sin(TILT)))
    up = Vector((0, math.sin(TILT), math.cos(TILT)))
    center = Vector(((x0 + x1) / 2, -4.0, 0)) + up * zc
    co.location = center - fwd * 60
    cam.clip_end = 200
    scn.camera = co
    scn.render.resolution_x = int(w * PPM)
    scn.render.resolution_y = int(h * PPM)
    if h > w:
        cam.sensor_fit = 'VERTICAL'
    else:
        cam.sensor_fit = 'HORIZONTAL'
    return co


def run():
    scn = bpy.context.scene
    for n in ('Terreno', 'Aia'):
        bpy.data.objects[n].hide_render = True
    for ob in bpy.data.objects:
        if ob.name.startswith('Pozzo'):
            ob.hide_render = True
    lit_windows(scn)
    lights(scn)
    co = camera(scn, -6.9, 15.9, 9.95)
    r = scn.render
    r.engine = 'BLENDER_EEVEE'
    r.film_transparent = True
    r.use_freestyle = True
    r.line_thickness_mode = 'ABSOLUTE'; r.line_thickness = 3.0
    vl = scn.view_layers[0]
    vl.use_freestyle = True
    ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new('Contorni')
    ls.select_by_visibility = True
    ls.select_silhouette = True; ls.select_border = True; ls.select_crease = True
    ls.linestyle.color = (0.078, 0.043, 0.086)
    ls.linestyle.thickness = 3.2
    scn.view_settings.exposure = 0.25
    os.makedirs(OUTDIR, exist_ok=True)
    png = os.path.join(OUTDIR, 'casolare_full.png')
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    r.filepath = png
    bpy.ops.render.render(write_still=True)

    W, H = r.resolution_x, r.resolution_y
    def px(p):
        v = world_to_camera_view(scn, co, Vector(p))
        return [round(v.x * W, 1), round((1 - v.y) * H, 1)]
    anchors = {'arco': px((10.5, -4.0, 0.0)), 'arco_top': px((10.5, -4.0, 4.15)),
               'insegna': px((0.6, -4.0, 3.25)), 'base_sx': px((-6.0, -4.0, 0.0)), 'base_dx': px((15.0, -4.0, 0.0))}
    return {'ok': True, 'png': png, 'size': [W, H], 'ppm': PPM, 'anchors': anchors}


if __name__ == '__main__':
    print('@@JSON@@' + json.dumps(run()))
