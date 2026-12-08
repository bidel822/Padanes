"""Anteprima dei personaggi vivi (tools/personaggi_vivi.py) da 4 lati, senza esportare.
  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/anteprima_personaggi.py -- <cartella> [chiavi...]
Scrive <cartella>/<chiave>_<0..3>.png (fronte, retro, profilo, tre quarti).
"""
import bpy, json, math, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personaggi_vivi as PV  # noqa: E402
import umanoidi as U  # noqa: E402

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, keys = argv[0], argv[1:] or list(PV.VIVI)
os.makedirs(OUT, exist_ok=True)
for key in keys:
    v, co = PV.build(key)
    r = bpy.context.scene.render
    r.resolution_x = r.resolution_y = 900; r.film_transparent = False
    co.data.ortho_scale = 2.3
    root = U.PIV['Radice']
    for i, ang in enumerate((-90, 90, 0, -45)):
        root.rotation_euler = (0, 0, math.radians(ang))
        bpy.context.view_layer.update()
        r.filepath = os.path.join(OUT, f'{key}_{i}.png')
        bpy.ops.render.render(write_still=True)
print('@@JSON@@' + json.dumps({'ok': True}))
