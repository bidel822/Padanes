"""Esporta il casolare di Villa Angeli (tools/casolare.py) come godot/assets/modelli/casolare.glb.

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/casolare_glb.py
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import casolare as K  # noqa: E402
import glb_export as GX  # noqa: E402

import bpy  # noqa: E402

K.build()
# via terreno, aia e pozzo davanti alla casa: in gioco il suolo è di Terrain3D e il cortile è l'arena
for o in list(K.COLL.all_objects):
    if o.type == 'MESH' and (max(o.dimensions) > 60 or o.name == 'Aia' or o.name.startswith('Pozzo')):
        print('rimosso', o.name, tuple(round(v) for v in o.dimensions))
        bpy.data.objects.remove(o)
size = GX.export('casolare', K.COLL, None, {'kind': 'facade'})
GX.write_index()
print('@@JSON@@' + json.dumps({'ok': True, 'casolare': size}))
