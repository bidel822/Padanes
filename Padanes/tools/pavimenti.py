"""Piastrelle di pavimento senza giunte per Padanes, renderizzate in Blender con la camera di gioco (35°).

  python ~/.claude/skills/blender-core/scripts/run_in_blender.py tools/pavimenti.py
La camera inquadra esattamente un numero intero di ripetizioni della texture, quindi l'immagine si ripete
senza giunte. Il pavimento del gioco è a 35 unità per metro in orizzontale e 35·sin35° in profondità.
Uscita: art/pavimenti_tmp/<nome>.png; poi tools/pavimenti_post.py regola i colori e scrive assets/pavimenti/*.webp.
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import casolare as K  # noqa: E402
import umanoidi as U  # noqa: E402

OUT = os.path.join(K.ART, 'pavimenti_tmp')
UPM = 35  # unità di gioco (pixel del pavimento) per metro
# nome: (cartella texture, metri per ripetizione, tinta, ripetizioni nell'immagine)
TILES = {
    'asfalto': ('polyhaven_asphalt_02', 3.0, (0.85, 0.85, 0.9), 2),
    'marciapiede': ('polyhaven_concrete_floor_worn_001', 2.0, (1.0, 0.95, 0.9), 3),
    'prato': ('polyhaven_leafy_grass', 2.0, (0.6, 0.9, 0.5), 3),
    'erba': ('polyhaven_aerial_grass_rock', 4.0, (0.7, 0.9, 0.6), 2),
    'piastrelle_caseificio': ('polyhaven_floor_tiles_06', 1.5, (1.05, 1.0, 0.9), 4),
    'parquet': ('polyhaven_herringbone_parquet', 1.5, (1.0, 0.85, 0.7), 4),
    'fango': ('polyhaven_brown_mud_leaves_01', 2.5, (0.85, 0.75, 0.6), 3),
    'ciottoli': ('polyhaven_cobblestone_floor_04', 2.0, (1.0, 0.88, 0.82), 3),
    'terrazzo': ('ambientcg_Terrazzo013', 2.0, (1.0, 1.0, 1.0), 3),
    'piastrelle_piscina': ('ambientcg_Tiles132A', 1.0, (0.9, 1.05, 1.15), 6),
    'marmo_chiaro': ('ambientcg_Terrazzo013', 2.0, (1.1, 1.0, 0.85), 3),
    'marmo_scuro': ('ambientcg_Terrazzo013', 2.0, (0.5, 0.2, 0.17), 3),
    'ghiaia': ('ambientcg_Gravel043', 1.5, (1.0, 0.92, 0.8), 4),
    'gomma': ('ambientcg_Rubber004', 1.0, (1.0, 1.0, 1.0), 6),
}


def run():
    out = {}
    os.makedirs(OUT, exist_ok=True)
    for name, (folder, tile, tint, n) in TILES.items():
        U.clear()
        co = U.stage()
        scn = bpy.context.scene
        scn.render.use_freestyle = False
        scn.render.film_transparent = False
        L = tile * n
        bm = bmesh.new()
        bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=L * 2)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        K.box_uv(me)
        me.materials.append(K.mat_simple(name, folder, tile, tint=tint))
        ob = bpy.data.objects.new(name, me); U.COLL.objects.link(ob)
        tgt = Vector((0, 0, 0))
        co.location = tgt + Vector((0, -math.cos(U.ELEV), math.sin(U.ELEV))) * 20
        co.rotation_euler = (tgt - co.location).to_track_quat('-Z', 'Y').to_euler()
        rx, ry = round(L * UPM), round(L * UPM * math.sin(U.ELEV))
        scn.render.resolution_x, scn.render.resolution_y = rx, ry
        co.data.ortho_scale = L
        scn.render.filepath = os.path.join(OUT, name + '.png')
        bpy.ops.render.render(write_still=True)
        out[name] = [rx, ry]
    return {'ok': True, 'tiles': out}


if __name__ == '__main__':
    print('@@JSON@@' + json.dumps(run()))
