"""Tazza in ceramica su tavolo di legno - scena + render Cycles.

Uso: blender -b --factory-startup --python-exit-code 1 -P build_scene.py -- <out_dir> [samples]
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else os.path.dirname(__file__))
SAMPLES = int(argv[1]) if len(argv) > 1 else 256
os.makedirs(OUT, exist_ok=True)

# ---------- pulizia ----------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene
coll = scene.collection


def link(ob):
    coll.objects.link(ob)
    return ob


def principled(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# ---------- materiali ----------
def mat_ceramic(name, color, rough=0.12):
    m = bpy.data.materials.new(name)
    p = principled(m)
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = 0.6
    p.inputs["Coat Roughness"].default_value = 0.04
    return m


def mat_coffee():
    m = bpy.data.materials.new("M_Coffee")
    p = principled(m)
    p.inputs["Base Color"].default_value = (0.045, 0.018, 0.007, 1)
    p.inputs["Roughness"].default_value = 0.04
    return m


def mat_wood():
    m = bpy.data.materials.new("M_Wood")
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    p = principled(m)
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.5, 9.0, 9.0)  # venature lungo X
    noise = N.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 6.0
    wave = N.new("ShaderNodeTexWave")
    wave.wave_type = "RINGS"
    wave.inputs["Scale"].default_value = 2.5
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Roughness"].default_value = 0.6
    fine = N.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 120.0
    fine.inputs["Detail"].default_value = 2.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.075, 0.032, 0.012, 1)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.26, 0.12, 0.045, 1)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.25
    rough = N.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.38
    rough.inputs["To Max"].default_value = 0.6
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.001
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    L.new(mp.outputs["Vector"], noise.inputs["Vector"])
    L.new(noise.outputs["Color"], wave.inputs["Vector"])
    L.new(mp.outputs["Vector"], fine.inputs["Vector"])
    L.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    L.new(ramp.outputs["Color"], mix.inputs["A"])
    L.new(fine.outputs["Color"], mix.inputs["B"])
    L.new(mix.outputs["Result"], p.inputs["Base Color"])
    L.new(wave.outputs["Fac"], rough.inputs["Value"])
    L.new(rough.outputs["Result"], p.inputs["Roughness"])
    L.new(wave.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], p.inputs["Normal"])
    p.inputs["Coat Weight"].default_value = 0.15
    p.inputs["Coat Roughness"].default_value = 0.2
    return m


def mat_wall():
    m = bpy.data.materials.new("M_Wall")
    p = principled(m)
    p.inputs["Base Color"].default_value = (0.62, 0.58, 0.52, 1)
    p.inputs["Roughness"].default_value = 0.9
    return m


M_GLAZE = mat_ceramic("M_Ceramic_Glaze", (0.025, 0.10, 0.15))   # smalto blu-petrolio
M_INNER = mat_ceramic("M_Ceramic_Inner", (0.80, 0.77, 0.70))   # interno panna
M_COFFEE, M_WOOD, M_WALL = mat_coffee(), mat_wood(), mat_wall()

# ---------- tazza (profilo rivoluzionato) ----------
R, T, H, BASE = 0.042, 0.0055, 0.095, 0.008  # metri


def arc(cx, cz, r, a0, a1, n):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cz + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


ri = R - T
inner = [(0.0, BASE), (ri - 0.008, BASE)] + arc(ri - 0.008, BASE + 0.008, 0.008, 270, 360, 6)[1:]
inner += [(ri, H - T / 2)]
rim = arc(R - T / 2, H - T / 2, T / 2, 180, 0, 8)[1:]
outer = [(R, 0.007)] + arc(R - 0.007, 0.007, 0.007, 0, -90, 6)[1:] + [(0.012, 0.0), (0.0, 0.0)]
profile = inner + rim + outer
n_inner = len(inner) + len(rim) // 2  # vertici del profilo che guardano dentro

bm = bmesh.new()
vs = [bm.verts.new((r, 0.0, z)) for r, z in profile]
edges = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
bmesh.ops.spin(bm, geom=vs + edges, cent=(0, 0, 0), axis=(0, 0, 1),
               angle=2 * math.pi, steps=96, use_duplicate=False)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:  # interno = facce con centro dentro il raggio interno e sopra il fondo
    c = f.calc_center_median()
    rr = math.hypot(c.x, c.y)
    f.material_index = 1 if (rr < ri + 0.0002 and c.z > BASE - 1e-4) else 0
    f.smooth = True
me = bpy.data.meshes.new("SM_Mug")
bm.to_mesh(me)
bm.free()
me.materials.append(M_GLAZE)
me.materials.append(M_INNER)
mug = link(bpy.data.objects.new("SM_Mug", me))

# manico: mezzo toro ellittico nel piano XZ
bm = bmesh.new()
MAJ, MIN, SEG, RSEG = 0.027, 0.0058, 48, 16
rings = []
for i in range(SEG + 1):
    a = -math.pi / 2 + math.pi * i / SEG
    cx, cz = math.cos(a) * MAJ * 0.85, math.sin(a) * MAJ
    tang = Vector((-math.sin(a) * MAJ * 0.85, 0, math.cos(a) * MAJ)).normalized()
    nrm = Vector((tang.z, 0, -tang.x))
    ring = []
    for j in range(RSEG):
        b = 2 * math.pi * j / RSEG
        off = nrm * math.cos(b) * MIN + Vector((0, 1, 0)) * math.sin(b) * MIN * 0.8
        ring.append(bm.verts.new((cx + off.x, off.y, cz + off.z)))
    rings.append(ring)
for i in range(SEG):
    for j in range(RSEG):
        f = bm.faces.new((rings[i][j], rings[i][(j + 1) % RSEG],
                          rings[i + 1][(j + 1) % RSEG], rings[i + 1][j]))
        f.smooth = True
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
hm = bpy.data.meshes.new("SM_Mug_Handle")
bm.to_mesh(hm)
bm.free()
hm.materials.append(M_GLAZE)
handle = link(bpy.data.objects.new("SM_Mug_Handle", hm))
handle.location = (R - 0.0025, 0, H * 0.52)
handle.parent = mug

# caffè
bm = bmesh.new()
bmesh.ops.create_circle(bm, cap_ends=True, segments=96, radius=ri - 0.0003)
cm = bpy.data.meshes.new("SM_Coffee")
bm.to_mesh(cm)
bm.free()
cm.materials.append(M_COFFEE)
coffee = link(bpy.data.objects.new("SM_Coffee", cm))
coffee.location = (0, 0, H * 0.84)
coffee.parent = mug

mug.rotation_euler = (0, 0, math.radians(-35))

# ---------- tavolo ----------
def box(name, size, loc, mat, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    m = bpy.data.meshes.new(name)
    bm.to_mesh(m)
    bm.free()
    m.materials.append(mat)
    ob = link(bpy.data.objects.new(name, m))
    ob.location = loc
    if bevel:
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width, bv.segments, bv.limit_method = bevel, 3, "ANGLE"
        bv.harden_normals = True
        m.shade_smooth()
    return ob


top = box("SM_Table_Top", (1.6, 1.0, 0.04), (0, 0.15, -0.02), M_WOOD, bevel=0.004)
for sx in (-1, 1):
    for sy in (-1, 1):
        box(f"SM_Table_Leg_{sx}{sy}", (0.06, 0.06, 0.72), (sx * 0.72, 0.15 + sy * 0.42, -0.4), M_WOOD, 0.003)
wall = box("SM_Wall", (4.0, 0.05, 2.5), (0, 1.4, 0.4), M_WALL)
floor = box("SM_Floor", (4.0, 4.0, 0.02), (0, 0.5, -0.77), M_WALL)

# ---------- luci ----------
def area(name, loc, target, size, power, color):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape, ld.size, ld.energy, ld.color = "DISK", size, power, color
    ob = link(bpy.data.objects.new(name, ld))
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


area("L_Key_Window", (-1.0, -0.35, 0.75), (0, 0, 0.05), 1.2, 160, (1.0, 0.93, 0.84))
area("L_Rim", (0.55, 0.9, 0.45), (0, 0, 0.06), 0.4, 35, (1.0, 0.85, 0.7))

world = bpy.data.worlds.new("W_Interior")
scene.world = world
wn = world.node_tree.nodes
bg = next(n for n in wn if n.type == "BACKGROUND")
hdri_dir = bpy.utils.system_resource("DATAFILES", path="studiolights/world")
hdri = os.path.join(hdri_dir, "interior.exr")
if os.path.exists(hdri):
    env = wn.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(hdri)
    world.node_tree.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.5
else:
    bg.inputs["Color"].default_value = (0.5, 0.48, 0.45, 1)
    bg.inputs["Strength"].default_value = 0.4

# ---------- camera ----------
cd = bpy.data.cameras.new("CAM_Hero")
cd.lens = 75
cam = link(bpy.data.objects.new("CAM_Hero", cd))
cam.location = (0.12, -0.6, 0.29)
focus = Vector((0, 0, 0.05))
cam.rotation_euler = (focus - cam.location).to_track_quat("-Z", "Y").to_euler()
cd.dof.use_dof = True
cd.dof.focus_distance = (focus - cam.location).length - 0.03
cd.dof.aperture_fstop = 4.0
scene.camera = cam

# ---------- render ----------
scene.render.engine = "CYCLES"
cy = scene.cycles
device = "CPU"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == backend
                cy.device, device = "GPU", backend
                break
        except TypeError:
            continue
except Exception as e:
    print("GPU setup failed:", e)
cy.samples = SAMPLES
cy.use_adaptive_sampling = True
cy.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = -0.9
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except TypeError:
    pass
scene.render.image_settings.file_format = "PNG"

png = os.path.join(OUT, "tazza_render.png")
blend = os.path.join(OUT, "tazza_scena.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
scene.render.filepath = png
bpy.ops.render.render(write_still=True)

dg = bpy.context.evaluated_depsgraph_get()
tris = 0
for ob in scene.objects:
    if ob.type == "MESH":
        e = ob.evaluated_get(dg)
        m = e.to_mesh()
        m.calc_loop_triangles()
        tris += len(m.loop_triangles)
        e.to_mesh_clear()
print("@@JSON@@" + json.dumps({
    "ok": True, "device": device, "samples": SAMPLES, "tris": tris,
    "mug_dims_m": [round(v, 4) for v in mug.dimensions],
    "png": png, "blend": blend,
}))
